import inspect

from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import START, StateGraph
from langgraph.graph.state import CompiledStateGraph

from app.graph import MAX_ITERATIONS, build_graph, compile_graph


def test_graph_contract_uses_real_langgraph_stategraph():
    builder = build_graph()
    assert isinstance(builder, StateGraph)
    assert isinstance(MAX_ITERATIONS, int) and MAX_ITERATIONS >= 1

    expected_nodes = {"parse_cv", "parse_jd", "web_research", "match", "judge", "report"}
    assert expected_nodes.issubset(set(builder.nodes.keys()))

    # Fan-out from START to parse_cv, parse_jd and web_research, fan-in to match
    assert (START, "parse_cv") in builder.edges
    assert (START, "parse_jd") in builder.edges
    assert (START, "web_research") in builder.edges
    assert ("parse_cv", "match") in builder.edges
    assert ("parse_jd", "match") in builder.edges
    assert ("web_research", "match") in builder.edges

    # Conditional routing must be wired on match (needs_review -> judge / report)
    assert "match" in builder.branches

    compiled = compile_graph(checkpointer=MemorySaver())
    assert isinstance(compiled, CompiledStateGraph)
    assert "checkpointer" in inspect.signature(compile_graph).parameters


def test_graph_skips_judge_when_no_review_needed(monkeypatch):
    monkeypatch.setenv("USE_EMBEDDINGS", "0")
    monkeypatch.setenv("JUDGE_PARTIALS", "1")
    monkeypatch.setenv("GROQ_API_KEY", "test-key")
    monkeypatch.setattr(
        "app.parser.parse_jd",
        lambda jd, cv: ([], "offline"),
    )

    def fail_judge(*args, **kwargs):
        raise AssertionError("judge node should not run when no requirements/partials")

    monkeypatch.setattr("app.judge.llm.judge_partial", fail_judge)

    graph = compile_graph(checkpointer=MemorySaver())
    result = graph.invoke(
        {
            "cv_text": "Built Python and FastAPI services.",
            "jd_text": "Need Python.",
            "company": "Acme",
            "role": "Backend Engineer",
        },
        config={"configurable": {"thread_id": "t-skip-judge"}},
    )

    assert result["judge"] == "off"
    assert result["score"] == 0
    assert result["band"] == "Not a fit"


def test_graph_routes_needs_review_to_judge(monkeypatch):
    from app.matching import Requirement

    monkeypatch.setenv("USE_EMBEDDINGS", "0")
    monkeypatch.setenv("JUDGE_PARTIALS", "1")
    monkeypatch.setenv("GROQ_API_KEY", "test-key")
    monkeypatch.setattr(
        "app.graph.parse_jd",
        lambda jd, cv: (
            [Requirement(text="Python backend", groups=[["python"], ["fastapi"]])],
            "offline",
        ),
    )

    judge_calls = []

    def fake_judge(req_text, evidence, api_key, model):
        judge_calls.append(req_text)
        return {
            "verdict": "covered",
            "evidence_quote": "Python services",
            "reason": "exact match",
        }

    monkeypatch.setattr("app.judge.llm.judge_partial", fake_judge)

    graph = compile_graph(checkpointer=MemorySaver())
    result = graph.invoke(
        {
            "cv_text": (
                "Built Python services for 3 years.\n"
                "Line 1 unrelated experience.\n"
                "Line 2 unrelated experience.\n"
                "Line 3 unrelated experience.\n"
                "Line 4 unrelated experience.\n"
                "Line 5 unrelated experience.\n"
                "Used FastAPI on a side project."
            ),
            "jd_text": "Python backend with FastAPI.",
            "company": "Acme",
            "role": "Backend Engineer",
        },
        config={"configurable": {"thread_id": "t-needs-review"}},
    )

    assert len(judge_calls) == 1
    assert result["judge"].startswith("groq:")
    assert result["score"] == 10
    assert result["results"][0].status == "covered"


def test_graph_bounds_judge_loop_with_max_iterations(monkeypatch):
    from app.matching import Requirement

    monkeypatch.setenv("USE_EMBEDDINGS", "0")
    monkeypatch.setenv("JUDGE_PARTIALS", "1")
    monkeypatch.setenv("GROQ_API_KEY", "test-key")
    monkeypatch.setattr(
        "app.graph.parse_jd",
        lambda jd, cv: (
            [Requirement(text="Python backend", groups=[["python"], ["fastapi"]])],
            "offline",
        ),
    )

    judge_calls = []

    def inconclusive_judge(req_text, evidence, api_key, model):
        judge_calls.append(req_text)
        return {
            "verdict": "partial",
            "evidence_quote": evidence,
            "reason": "still unclear",
        }

    monkeypatch.setattr("app.judge.llm.judge_partial", inconclusive_judge)

    graph = compile_graph(checkpointer=MemorySaver())
    result = graph.invoke(
        {
            "cv_text": (
                "Built Python services for 3 years.\n"
                "Line 1 unrelated experience.\n"
                "Line 2 unrelated experience.\n"
                "Line 3 unrelated experience.\n"
                "Line 4 unrelated experience.\n"
                "Line 5 unrelated experience.\n"
                "Used FastAPI on a side project."
            ),
            "jd_text": "Python backend with FastAPI.",
            "company": "Acme",
            "role": "Backend Engineer",
        },
        config={"configurable": {"thread_id": "t-max-iter"}},
    )

    assert len(judge_calls) <= MAX_ITERATIONS
    assert result["iterations"] <= MAX_ITERATIONS
    assert result["needs_review"] is True or result["results"][0].status == "partial"


def test_graph_persists_checkpoint_by_thread_id(monkeypatch):
    monkeypatch.setenv("USE_EMBEDDINGS", "0")
    monkeypatch.setenv("JUDGE_PARTIALS", "0")
    monkeypatch.setattr(
        "app.graph.parse_jd",
        lambda jd, cv: ([], "offline"),
    )

    saver = MemorySaver()
    graph = compile_graph(checkpointer=saver)
    config = {"configurable": {"thread_id": "t-checkpoint-1"}}

    graph.invoke(
        {
            "cv_text": "Python developer.",
            "jd_text": "Python role.",
            "company": "Acme",
            "role": "Dev",
        },
        config=config,
    )

    snapshot = graph.get_state(config)
    assert snapshot.values["company"] == "Acme"
    assert snapshot.config["configurable"]["thread_id"] == "t-checkpoint-1"
