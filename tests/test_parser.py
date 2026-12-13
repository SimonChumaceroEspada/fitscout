from app.llm import LLMError
from app.matching import Requirement
from app.parser import offline_parse_jd, parse_jd

CV = (
    "Built RESTful APIs with NestJS and PostgreSQL. "
    "Shipped a web application to production."
)


def test_offline_parser_excludes_benefits():
    jd = "Requirements:\nPython\nBenefits\nFree lunch and gym"
    requirements = offline_parse_jd(jd, CV)
    texts = [requirement.text for requirement in requirements]
    assert "Python" in texts
    assert not any("Free lunch" in text for text in texts)


def test_offline_parser_finds_requirements():
    jd = (
        "Requirements:\n"
        "3+ years of experience shipping production web apps\n"
        "Solid backend skills"
    )
    requirements = offline_parse_jd(jd, CV)
    assert len(requirements) == 2
    assert requirements[0].text.startswith("3+ years")
    assert requirements[1].text == "Solid backend skills"


def test_parse_jd_falls_back_without_key(monkeypatch):
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    requirements, provider = parse_jd("Requirements:\nPython", CV)
    assert provider == "offline"
    assert requirements


def test_parse_jd_uses_groq_when_key_present(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "test")
    monkeypatch.setenv("GROQ_MODEL", "openai/gpt-oss-120b")

    def fake_parse(jd_text, cv_text, api_key, model):
        return [Requirement(text="Python", groups=[["Python"]])]

    monkeypatch.setattr("app.parser.llm.parse_jd", fake_parse)
    requirements, provider = parse_jd("Requirements:\nPython", CV)
    assert provider == "groq:openai/gpt-oss-120b"
    assert requirements[0].text == "Python"


def test_parse_jd_uses_fallback_model(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "test")
    monkeypatch.setenv("GROQ_MODEL", "primary")
    monkeypatch.setenv("GROQ_FALLBACK_MODEL", "fallback")
    calls = []

    def fake_parse(jd_text, cv_text, api_key, model):
        calls.append(model)
        if model == "primary":
            raise LLMError("rate limited")
        return [Requirement(text="Python", groups=[["Python"]])]

    monkeypatch.setattr("app.parser.llm.parse_jd", fake_parse)
    requirements, provider = parse_jd("Requirements:\nPython", CV)
    assert provider == "groq:fallback"
    assert calls == ["primary", "fallback"]
    assert requirements[0].text == "Python"


def test_parse_jd_falls_back_on_llm_error(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "test")

    def fake_parse(jd_text, cv_text, api_key, model):
        raise LLMError("boom")

    monkeypatch.setattr("app.parser.llm.parse_jd", fake_parse)
    requirements, provider = parse_jd("Requirements:\nPython", CV)
    assert provider == "offline"
    assert requirements
