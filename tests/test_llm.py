import httpx
import pytest

from app.llm import (
    LLMError,
    PARSER_SCHEMA,
    _build_judgement,
    _build_requirements,
    _post_groq,
)


def test_build_requirements_drops_terms_not_in_jd_or_cv():
    payload = {
        "requirements": [
            {
                "text": "Backend skills",
                "checks": [["backend", "Kubernetes"]],
                "must_have": True,
                "source_quote": "Solid backend skills",
            }
        ]
    }
    requirements = _build_requirements(payload, "Solid backend skills", "")
    assert len(requirements) == 1
    assert requirements[0].groups == [["backend"]]


def test_build_requirements_allows_cv_terms():
    payload = {
        "requirements": [
            {
                "text": "Backend skills",
                "checks": [["NestJS"]],
                "must_have": True,
                "source_quote": "Solid backend skills",
            }
        ]
    }
    requirements = _build_requirements(
        payload, "Solid backend skills", "Built APIs with NestJS"
    )
    assert requirements[0].groups == [["NestJS"]]


def test_build_requirements_drops_year_only_group():
    payload = {
        "requirements": [
            {
                "text": "3+ years shipping web apps",
                "checks": [["3+ years"], ["web apps"]],
                "must_have": True,
                "source_quote": "3+ years shipping web apps",
            }
        ]
    }
    requirements = _build_requirements(
        payload, "3+ years shipping web apps", "Built a web application"
    )
    assert len(requirements) == 1
    assert "web application" in requirements[0].groups[0]


def test_build_requirements_skips_soft_skills():
    payload = {
        "requirements": [
            {
                "text": "Strong communication and collaboration are essential",
                "checks": [["communication"], ["collaboration"]],
                "must_have": True,
                "source_quote": "Strong communication and collaboration are essential",
            }
        ]
    }
    with pytest.raises(LLMError):
        _build_requirements(
            payload,
            "Strong communication and collaboration are essential",
            "Cross-cultural communication",
        )


def test_build_requirements_rejects_bad_quote():
    payload = {
        "requirements": [
            {
                "text": "Backend skills",
                "checks": [["backend"]],
                "must_have": True,
                "source_quote": "Not in the JD",
            }
        ]
    }
    with pytest.raises(LLMError):
        _build_requirements(payload, "Solid backend skills", "")


def test_build_judgement_rejects_quote_not_in_evidence():
    payload = {
        "verdict": "covered",
        "evidence_quote": "Kubernetes",
        "reason": "x",
    }
    with pytest.raises(LLMError):
        _build_judgement(payload, "Built NestJS services")


def test_build_judgement_accepts_exact_quote():
    payload = {
        "verdict": "covered",
        "evidence_quote": "Built NestJS services",
        "reason": "x",
    }
    result = _build_judgement(payload, "Built NestJS services")
    assert result["verdict"] == "covered"


def test_post_groq_parses_content():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={"choices": [{"message": {"content": '{"requirements": []}'}}]},
        )

    client = httpx.Client(transport=httpx.MockTransport(handler))
    payload = _post_groq(
        [{"role": "user", "content": "x"}],
        PARSER_SCHEMA,
        "test-key",
        "openai/gpt-oss-120b",
        client,
    )
    assert payload == {"requirements": []}
    client.close()


def test_post_groq_raises_on_rate_limit():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(429, json={"error": "rate limited"})

    client = httpx.Client(transport=httpx.MockTransport(handler))
    with pytest.raises(LLMError):
        _post_groq(
            [{"role": "user", "content": "x"}],
            PARSER_SCHEMA,
            "test-key",
            "openai/gpt-oss-120b",
            client,
        )
    client.close()
