from app.judge import judge_results
from app.llm import LLMError
from app.matching import MatchResult


def test_judge_upgrades_partial(monkeypatch):
    monkeypatch.setattr(
        "app.judge.llm.judge_partial",
        lambda *args, **kwargs: {
            "verdict": "covered",
            "evidence_quote": "NestJS",
            "reason": "x",
        },
    )
    results = [
        MatchResult(text="Backend", status="partial", evidence="Built NestJS services")
    ]
    judged = judge_results(results, "key", "model")
    assert judged[0].status == "covered"
    assert judged[0].evidence == "NestJS"


def test_judge_downgrades_partial(monkeypatch):
    monkeypatch.setattr(
        "app.judge.llm.judge_partial",
        lambda *args, **kwargs: {
            "verdict": "gap",
            "evidence_quote": "",
            "reason": "x",
        },
    )
    results = [MatchResult(text="Backend", status="partial", evidence="Built a UI")]
    judged = judge_results(results, "key", "model")
    assert judged[0].status == "gap"


def test_judge_leaves_covered_alone(monkeypatch):
    def fail(*args, **kwargs):
        raise AssertionError("should not judge covered")

    monkeypatch.setattr("app.judge.llm.judge_partial", fail)
    results = [MatchResult(text="Backend", status="covered", evidence="NestJS")]
    judged = judge_results(results, "key", "model")
    assert judged[0].status == "covered"


def test_judge_uses_fallback_model(monkeypatch):
    calls = []

    def fake_judge(requirement_text, evidence, api_key, model):
        calls.append(model)
        if model == "primary":
            raise LLMError("rate limited")
        return {"verdict": "covered", "evidence_quote": "NestJS", "reason": "x"}

    monkeypatch.setattr("app.judge.llm.judge_partial", fake_judge)
    results = [MatchResult(text="Backend", status="partial", evidence="Built NestJS")]
    judged = judge_results(results, "key", "primary", "fallback")
    assert judged[0].status == "covered"
    assert calls == ["primary", "fallback"]


def test_judge_keeps_partial_on_failure(monkeypatch):
    def fail(*args, **kwargs):
        raise LLMError("boom")

    monkeypatch.setattr("app.judge.llm.judge_partial", fail)
    results = [MatchResult(text="Backend", status="partial", evidence="Built a UI")]
    judged = judge_results(results, "key", "model")
    assert judged[0].status == "partial"
