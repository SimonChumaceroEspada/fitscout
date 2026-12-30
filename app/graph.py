import os
from typing import Literal

from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph

from app import llm
from app import parser as jd_parser
from app.cv import parse_cv
from app.db import get_checkpointer
from app.judge import judge_results
from app.matching import coverage, match_requirements, score_results
from app.report import band_label, build_bullets, build_outreach
from app.research import research_company
from app.retrieval import CVRetriever
from app.state import PipelineState

MAX_ITERATIONS = 2


def parse_jd(jd_text: str, cv_text: str):
    return jd_parser.parse_jd(jd_text, cv_text)


def _judge_enabled() -> bool:
    return os.getenv("JUDGE_PARTIALS", "").strip().lower() in {
        "1",
        "true",
        "yes",
    }


def _use_embeddings() -> bool:
    value = os.getenv("USE_EMBEDDINGS", "1").strip().lower()
    return value not in {"0", "false", "no"}


def parse_cv_node(state: PipelineState) -> dict:
    return {"cv_profile": parse_cv(state["cv_text"])}


def web_research_node(state: PipelineState) -> dict:
    return {
        "research": research_company(
            state.get("company_url", ""), state.get("company", "")
        )
    }


def _make_parse_jd_node(parse_jd_fn):
    def parse_jd_node(state: PipelineState) -> dict:
        fn = parse_jd_fn or parse_jd
        requirements, provider = fn(state["jd_text"], state["cv_text"])
        return {"requirements": requirements, "provider": provider}

    return parse_jd_node


def match_node(state: PipelineState) -> dict:
    requirements = state.get("requirements") or []
    if not requirements:
        return {
            "results": [],
            "score": 0,
            "coverage": 0.0,
            "retrieval": "all-lines",
            "judge": "off",
            "needs_review": False,
            "iterations": 0,
        }

    retrieval = "all-lines"
    retriever = None
    if _use_embeddings():
        try:
            retriever = CVRetriever(state["cv_text"])
            retrieval = "embeddings"
        except Exception:
            retriever = None

    results = match_requirements(
        state["cv_text"], requirements, retriever=retriever
    )
    score = score_results(results)
    cov = coverage(results)
    has_partials = any(
        result.status == "partial" and result.evidence for result in results
    )
    can_judge = _judge_enabled() and bool(os.getenv("GROQ_API_KEY", "").strip())

    return {
        "results": results,
        "score": score,
        "coverage": cov,
        "retrieval": retrieval,
        "judge": "off",
        "needs_review": has_partials and can_judge,
        "iterations": 0,
    }


def route_after_match(state: PipelineState) -> Literal["judge", "report"]:
    if state.get("needs_review") and state.get("iterations", 0) < MAX_ITERATIONS:
        return "judge"
    return "report"


def _make_judge_node(judge_fn):
    def judge_node(state: PipelineState) -> dict:
        iterations = state.get("iterations", 0) + 1
        api_key = os.getenv("GROQ_API_KEY", "").strip()
        model = (
            os.getenv("GROQ_MODEL", llm.DEFAULT_MODEL).strip()
            or llm.DEFAULT_MODEL
        )
        fallback_model = os.getenv(
            "GROQ_FALLBACK_MODEL", "openai/gpt-oss-20b"
        ).strip()

        fn = judge_fn or judge_results
        results = fn(state["results"], api_key, model, fallback_model)
        score = score_results(results)
        cov = coverage(results)
        has_partials = any(
            result.status == "partial" and result.evidence for result in results
        )

        return {
            "results": results,
            "score": score,
            "coverage": cov,
            "judge": f"groq:{model}",
            "needs_review": has_partials,
            "iterations": iterations,
        }

    return judge_node


def route_after_judge(state: PipelineState) -> Literal["judge", "report"]:
    if state.get("needs_review") and state.get("iterations", 0) < MAX_ITERATIONS:
        return "judge"
    return "report"


def report_node(state: PipelineState) -> dict:
    requirements = state.get("requirements") or []
    if not requirements:
        return {
            "band": "Not a fit",
            "outreach": "",
            "bullets": [],
            "note": "No requirements found in the job description.",
        }

    score = state["score"]
    band = band_label(score)
    outreach = build_outreach(state.get("company", ""), state["results"])
    bullets = build_bullets(state["results"])
    api_key = os.getenv("GROQ_API_KEY", "").strip()
    note = "Scored with exact word-boundary checks."
    if state.get("provider") == "offline":
        if api_key:
            note = "Groq unavailable or rate limited. Using offline parser."
        else:
            note = (
                "Offline heuristic parser. Add GROQ_API_KEY for better "
                "requirement extraction."
            )

    return {
        "band": band,
        "outreach": outreach,
        "bullets": bullets,
        "note": note,
    }


def build_graph(parse_jd_fn=None, judge_fn=None) -> StateGraph:
    builder = StateGraph(PipelineState)
    builder.add_node("parse_cv", parse_cv_node)
    builder.add_node("parse_jd", _make_parse_jd_node(parse_jd_fn))
    builder.add_node("web_research", web_research_node)
    builder.add_node("match", match_node)
    builder.add_node("judge", _make_judge_node(judge_fn))
    builder.add_node("report", report_node)

    builder.add_edge(START, "parse_cv")
    builder.add_edge(START, "parse_jd")
    builder.add_edge(START, "web_research")
    builder.add_edge("parse_cv", "match")
    builder.add_edge("parse_jd", "match")
    builder.add_edge("web_research", "match")
    builder.add_conditional_edges(
        "match",
        route_after_match,
        {"judge": "judge", "report": "report"},
    )
    builder.add_conditional_edges(
        "judge",
        route_after_judge,
        {"judge": "judge", "report": "report"},
    )
    builder.add_edge("report", END)
    return builder


def compile_graph(
    checkpointer: BaseCheckpointSaver | None = None,
    parse_jd_fn=None,
    judge_fn=None,
) -> CompiledStateGraph:
    saver = checkpointer if checkpointer is not None else get_checkpointer()
    return build_graph(parse_jd_fn=parse_jd_fn, judge_fn=judge_fn).compile(
        checkpointer=saver
    )
