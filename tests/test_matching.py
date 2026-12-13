import pytest

from app.matching import (
    MatchResult,
    Requirement,
    coverage,
    cv_lines,
    match_requirement,
    match_requirements,
    score_results,
    term_matches,
)


def test_word_boundary_rejects_skilled():
    assert term_matches("I am skilled at Python.", "skill") is False


def test_term_matches_handles_dotnet():
    assert term_matches("Built .NET 8 services", ".NET 8") is True


def test_cv_lines_strips_bullets():
    assert cv_lines("\u2022 Built a production web app.") == [
        "Built a production web app."
    ]


def test_covered_when_terms_share_window():
    cv = "Built RESTful APIs with NestJS and PostgreSQL."
    req = Requirement(
        text="Solid backend skills",
        groups=[["backend", "NestJS", "PostgreSQL"]],
    )
    result = match_requirement(cv_lines(cv), req)
    assert result.status == "covered"
    assert "NestJS" in result.evidence


def test_partial_when_terms_are_far_apart():
    cv = "Built a web application for tourism.\nReduced latency in a RAG service."
    req = Requirement(
        text="Web app performance",
        groups=[["performance", "latency"], ["web app", "web application"]],
    )
    result = match_requirement(cv_lines(cv), req, window=1)
    assert result.status == "partial"
    assert result.evidence is not None


def test_gap_when_term_missing():
    cv = "Built a web application."
    req = Requirement(text="CPA certification", groups=[["CPA"]])
    result = match_requirement(cv_lines(cv), req)
    assert result.status == "gap"
    assert result.missing == [["CPA"]]


def test_score_and_coverage():
    results = [
        MatchResult(text="a", status="covered"),
        MatchResult(text="b", status="partial"),
        MatchResult(text="c", status="gap"),
    ]
    assert coverage(results) == pytest.approx(1 / 3)
    assert score_results(results) == 3


def test_empty_results():
    assert coverage([]) == 0.0
    assert score_results([]) == 0


def test_match_requirements():
    cv = "Built RESTful APIs with NestJS and PostgreSQL."
    reqs = [
        Requirement(text="Backend", groups=[["NestJS"]]),
        Requirement(text="CPA", groups=[["CPA"]]),
    ]
    results = match_requirements(cv, reqs)
    assert [result.status for result in results] == ["covered", "gap"]
