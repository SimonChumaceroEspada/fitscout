import time
from io import BytesIO

import pytest
from fastapi.testclient import TestClient
from pypdf import PdfWriter

from app.main import app, db_ok
from app.matching import MatchResult, Requirement

client = TestClient(app)


@pytest.fixture(autouse=True)
def clear_overrides():
    yield
    app.dependency_overrides.clear()


@pytest.fixture(autouse=True)
def no_embeddings(monkeypatch):
    monkeypatch.setenv("USE_EMBEDDINGS", "0")
    monkeypatch.setenv("RATE_LIMIT_PER_MIN", "1000")


def test_health_ok():
    app.dependency_overrides[db_ok] = lambda: True
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "db": "ok"}


def test_health_reports_db_down():
    app.dependency_overrides[db_ok] = lambda: False
    response = client.get("/health")
    assert response.status_code == 503
    assert response.json() == {"status": "degraded", "db": "down"}


def test_analyze_scores_requirements(monkeypatch):
    def fake_parse(jd_text, cv_text):
        return [
            Requirement(text="Solid backend skills", groups=[["NestJS"]]),
            Requirement(text="CPA certification", groups=[["CPA"]]),
        ], "offline"

    monkeypatch.setattr("app.main.parse_jd", fake_parse)
    response = client.post(
        "/analyze",
        json={
            "cv_text": "Built RESTful APIs with NestJS and PostgreSQL.",
            "jd_text": "Requirements: backend and CPA.",
        },
    )
    assert response.status_code == 200
    body = response.json()
    assert body["score"] == 5
    assert body["coverage"] == 0.5
    assert body["provider"] == "offline"
    assert body["scorer"] == "exact-word-boundary"
    assert len(body["requirements"]) == 2
    assert body["requirements"][0]["status"] == "covered"
    assert body["requirements"][1]["status"] == "gap"
    assert body["band"] == "Worth a stretch"
    assert body["outreach"].startswith(
        "Hi, I can show proof for Solid backend skills."
    )
    assert body["bullets"] == ["Lead with Solid backend skills."]


def test_analyze_returns_cv_profile(monkeypatch):
    monkeypatch.setattr(
        "app.main.parse_jd",
        lambda jd_text, cv_text: (
            [Requirement(text="Python", groups=[["Python"]])],
            "offline",
        ),
    )
    response = client.post(
        "/analyze",
        json={
            "cv_text": "Python and FastAPI. 2024 - 2026.",
            "jd_text": "Requirements: Python",
        },
    )
    assert response.status_code == 200
    body = response.json()
    assert "Python" in body["cv_skills"]
    assert "FastAPI" in body["cv_skills"]
    assert body["cv_years"] == ["2024 - 2026"]
    assert body["retrieval"] == "all-lines"
    assert body["band"] == "Strong fit"
    assert body["outreach"].startswith(
        "Hi, I can show proof for Python."
    )
    assert body["bullets"] == ["Lead with Python."]


def test_analyze_handles_no_requirements(monkeypatch):
    monkeypatch.setattr("app.main.parse_jd", lambda jd_text, cv_text: ([], "offline"))
    response = client.post(
        "/analyze",
        json={"cv_text": "Python and SQL.", "jd_text": "We need Python."},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["score"] == 0
    assert body["requirements"] == []
    assert "No requirements" in body["note"]
    assert body["band"] == "Not a fit"
    assert body["outreach"] == ""
    assert body["bullets"] == []


def test_analyze_uses_offline_parser(monkeypatch):
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    response = client.post(
        "/analyze",
        json={
            "cv_text": "Built RESTful APIs with NestJS and PostgreSQL.",
            "jd_text": "Requirements:\nSolid backend skills",
        },
    )
    assert response.status_code == 200
    body = response.json()
    assert body["provider"] == "offline"
    assert body["score"] == 10
    assert body["requirements"][0]["status"] == "covered"
    assert body["band"] == "Strong fit"
    assert body["outreach"].startswith("Hi, I can show proof for")


def test_analyze_rejects_blank_text():
    response = client.post(
        "/analyze",
        json={"cv_text": "   ", "jd_text": "We need Python."},
    )
    assert response.status_code == 422


def test_analyze_rate_limited(monkeypatch):
    from app.limits import limiter

    monkeypatch.setenv("RATE_LIMIT_PER_MIN", "1")
    monkeypatch.setattr(
        "app.main.parse_jd",
        lambda jd_text, cv_text: (
            [Requirement(text="Python", groups=[["Python"]])],
            "offline",
        ),
    )
    limiter.reset()
    payload = {
        "cv_text": "Python developer.",
        "jd_text": "We need Python.",
    }
    first = client.post("/analyze", json=payload)
    second = client.post("/analyze", json=payload)
    limiter.reset()
    assert first.status_code == 200
    assert second.status_code == 429
    assert second.json()["detail"].startswith("Too many requests")


def test_analyze_uses_judge_when_enabled(monkeypatch):
    monkeypatch.setenv("JUDGE_PARTIALS", "1")
    monkeypatch.setenv("GROQ_API_KEY", "test")
    monkeypatch.setenv("GROQ_MODEL", "openai/gpt-oss-120b")

    def fake_parse(jd_text, cv_text):
        return [
            Requirement(
                text="NestJS and web application",
                groups=[["NestJS"], ["web application"]],
            )
        ], "groq:test"

    def fake_judge(results, api_key, model, fallback_model=None):
        return [
            MatchResult(
                text=results[0].text,
                status="covered",
                evidence="NestJS",
            )
        ]

    monkeypatch.setattr("app.main.parse_jd", fake_parse)
    monkeypatch.setattr("app.main.judge_results", fake_judge)
    cv_text = "\n".join(
        [
            "Built RESTful APIs with NestJS.",
            "filler one",
            "filler two",
            "filler three",
            "filler four",
            "filler five",
            "Shipped a web application.",
        ]
    )
    response = client.post(
        "/analyze",
        json={
            "cv_text": cv_text,
            "jd_text": "Requirements: NestJS and web application.",
        },
    )
    assert response.status_code == 200
    body = response.json()
    assert body["judge"] == "groq:openai/gpt-oss-120b"
    assert body["score"] == 10
    assert body["requirements"][0]["status"] == "covered"
    assert body["band"] == "Strong fit"


def test_analyze_jobs_reports_real_steps(monkeypatch):
    def fake_parse(jd_text, cv_text):
        return [
            Requirement(text="NestJS", groups=[["NestJS"]])
        ], "offline"

    monkeypatch.setattr("app.main.parse_jd", fake_parse)
    response = client.post(
        "/analyze/jobs",
        data={
            "cv_text": "Built RESTful APIs with NestJS and PostgreSQL.",
            "jd_text": "Requirements: NestJS",
            "company": "Niuro",
            "role": "Engineer",
        },
    )
    assert response.status_code == 200
    job_id = response.json()["job_id"]
    job = {}
    for _ in range(100):
        job = client.get(f"/analyze/jobs/{job_id}").json()
        if job["status"] in {"done", "error"}:
            break
        time.sleep(0.02)
    assert job["status"] == "done"
    assert [step["key"] for step in job["steps"]] == [
        "upload",
        "parse",
        "match",
        "report",
        "done",
    ]
    assert all(step["status"] == "done" for step in job["steps"])
    assert job["result"]["score"] == 10
    assert job["result"]["company"] == "Niuro"
    assert job["result"]["role"] == "Engineer"
    assert job["result"]["outreach"].startswith("Hi Niuro team,")


def test_analyze_jobs_rejects_empty_input():
    response = client.post(
        "/analyze/jobs",
        data={"cv_text": "", "jd_text": "Requirements: Python"},
    )
    assert response.status_code == 400
    assert "CV" in response.json()["detail"]


def test_analyze_jobs_unknown_id():
    response = client.get("/analyze/jobs/missing")
    assert response.status_code == 404


def test_analyze_jobs_rejects_blank_pdf():
    writer = PdfWriter()
    writer.add_blank_page(width=72, height=72)
    buffer = BytesIO()
    writer.write(buffer)
    response = client.post(
        "/analyze/jobs",
        data={"jd_text": "Requirements: Python"},
        files={
            "cv_file": (
                "cv.pdf",
                buffer.getvalue(),
                "application/pdf",
            )
        },
    )
    assert response.status_code == 400
    assert "readable text" in response.json()["detail"]


def test_index_serves_ui():
    response = client.get("/")
    assert response.status_code == 200
    assert "See if you really fit a job" in response.text
    assert 'id="hero-scanner"' in response.text
    assert 'id="lang-toggle"' in response.text
    assert 'id="score-donut"' in response.text
    assert 'id="score-stacked"' in response.text
    assert 'id="langgraph-dag"' in response.text
    assert 'id="company-url"' in response.text
    assert 'id="research-block"' in response.text
    assert "app.js?v=15" in response.text


def test_analyze_includes_company_research(monkeypatch):
    monkeypatch.setattr(
        "app.main.parse_jd",
        lambda jd_text, cv_text: (
            [Requirement(text="Python", groups=[["Python"]])],
            "offline",
        ),
    )
    monkeypatch.setattr(
        "app.graph.research_company",
        lambda company_url, company="": {
            "status": "ok",
            "url": company_url,
            "company": company,
            "salary_signals": ["$140,000 USD"],
            "stack_signals": ["Python", "Docker"],
        },
    )
    response = client.post(
        "/analyze",
        json={
            "cv_text": "Python and Docker.",
            "jd_text": "Requirements: Python",
            "company": "Acme",
            "company_url": "https://acme.example/careers",
        },
    )
    assert response.status_code == 200
    body = response.json()
    assert body["research"]["status"] == "ok"
    assert body["research"]["salary_signals"] == ["$140,000 USD"]
    assert body["research"]["stack_signals"] == ["Python", "Docker"]


def test_static_assets():
    assert client.get("/static/styles.css").status_code == 200
    assert client.get("/static/app.js").status_code == 200


def test_finder_jobs_returns_items(monkeypatch):
    from app.finder import FinderJob, FinderResult

    monkeypatch.setattr(
        "app.main.search_jobs",
        lambda cv_text, country="BO", worldwide=True, max_results=30: FinderResult(
            queries=["Python"],
            items=[
                FinderJob(
                    title="Python Developer",
                    company="Acme",
                    url="https://example.com/job",
                    source="Himalayas",
                )
            ],
        ),
    )
    response = client.post(
        "/finder/jobs",
        data={
            "cv_text": "Python developer",
            "country": "BO",
            "worldwide": "true",
            "max_results": "5",
        },
    )
    assert response.status_code == 200
    body = response.json()
    assert body["queries"] == ["Python"]
    assert body["items"][0]["title"] == "Python Developer"
    assert body["items"][0]["source"] == "Himalayas"


def test_feed_returns_hunter_items(monkeypatch):
    from app.feed import FeedItem, FeedResult

    monkeypatch.setattr(
        "app.main.load_feed",
        lambda: FeedResult(
            date="2026-01-01",
            items=[
                FeedItem(
                    title="AI Engineer",
                    url="https://example.com",
                    source="ATS",
                )
            ],
        ),
    )
    response = client.get("/feed")
    assert response.status_code == 200
    body = response.json()
    assert body["date"] == "2026-01-01"
    assert body["items"][0]["title"] == "AI Engineer"
    assert body["items"][0]["source"] == "ATS"
