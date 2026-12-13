import httpx

from app.finder import build_queries, search_jobs

TECH_CV = """Sample Candidate
Full-Stack AI Engineer
Core skills: Python, TypeScript, React, Node.js, PostgreSQL, Docker, RAG, Evals.
2024 - 2026
Shipped a custom web app to production. Built a bilingual RAG service with evals."""

NURSE_CV = """Ana Example
Registered Nurse
Skills: patient care, triage, EMR, BLS.
2022 - 2026
Cared for patients in a hospital emergency unit."""


def handler(request: httpx.Request) -> httpx.Response:
    host = request.url.host
    path = request.url.path
    if host == "himalayas.app":
        return httpx.Response(
            200,
            json={
                "jobs": [
                    {
                        "title": "Python Backend Engineer",
                        "companyName": "Acme",
                        "locationRestrictions": ["Bolivia"],
                        "minSalary": 2000,
                        "maxSalary": 3500,
                        "currency": "USD",
                        "salaryPeriod": "monthly",
                        "pubDate": 1796083200,
                        "applicationLink": "https://himalayas.example/jobs/1",
                        "excerpt": "Build APIs with Python",
                        "description": "<p>Build APIs with <strong>Python</strong> and PostgreSQL.</p>",
                    }
                ]
            },
        )
    if host == "remotive.com":
        return httpx.Response(
            200,
            json={
                "jobs": [
                    {
                        "title": "Full-Stack Developer",
                        "company_name": "Beta",
                        "candidate_required_location": "Worldwide",
                        "salary": "$2,000 - $3,000",
                        "publication_date": "2026-12-10",
                        "url": "https://remotive.example/jobs/1",
                        "description": "<p>React and TypeScript.</p>",
                    }
                ]
            },
        )
    if host == "remoteok.com":
        return httpx.Response(
            200,
            json=[
                {"legal": "skip me"},
                {
                    "position": "Python Engineer",
                    "company": "Gamma",
                    "location": "Worldwide",
                    "tags": ["python"],
                    "salary_min": 2000,
                    "salary_max": 3000,
                    "date": "2026-12-10T00:00:00Z",
                    "url": "https://remoteok.example/1",
                    "description": "Python APIs",
                },
                {
                    "position": "Sales Manager",
                    "company": "Other",
                    "location": "New York",
                    "tags": ["sales"],
                    "date": "2026-12-10T00:00:00Z",
                    "url": "https://remoteok.example/2",
                    "description": "Sell things",
                },
            ],
        )
    if host == "www.getonbrd.com" and path == "/api/v0/search/jobs":
        return httpx.Response(
            200,
            json={
                "data": [
                    {
                        "id": "python-dev-acme-remote",
                        "attributes": {
                            "title": "Python Developer",
                            "remote_modality": "fully_remote",
                            "countries": ["Remote"],
                            "published_at": 1796083200,
                            "min_salary": 2000,
                            "max_salary": 3000,
                            "company": {"data": {"id": "c1"}},
                        },
                    }
                ]
            },
        )
    if host == "www.getonbrd.com" and path == "/api/v0/companies/c1":
        return httpx.Response(
            200,
            json={"data": {"attributes": {"name": "Acme"}}},
        )
    return httpx.Response(404, json={})


def test_build_queries_tech():
    queries = build_queries(TECH_CV)
    joined = " ".join(queries).lower()
    assert "full-stack ai" in joined
    assert "python" in joined
    assert len(queries) <= 3


def test_build_queries_non_tech():
    queries = build_queries(NURSE_CV)
    joined = " ".join(queries).lower()
    assert "nurse" in joined
    assert "patient" in joined or "triage" in joined


def test_search_jobs_normalizes_providers():
    client = httpx.Client(transport=httpx.MockTransport(handler))
    result = search_jobs(TECH_CV, country="BO", client=client)
    titles = {item.title for item in result.items}
    assert result.errors == {}
    assert "Python Backend Engineer" in titles
    assert "Full-Stack Developer" in titles
    assert "Python Engineer" in titles
    assert "Python Developer" in titles
    assert "Sales Manager" not in titles
    himalayas = next(
        item for item in result.items if item.source == "Himalayas"
    )
    assert himalayas.company == "Acme"
    assert "Python" in himalayas.description


def test_search_jobs_keeps_other_sources_on_error():
    def failing(request: httpx.Request) -> httpx.Response:
        if request.url.host == "remotive.com":
            return httpx.Response(500, json={})
        return handler(request)

    client = httpx.Client(transport=httpx.MockTransport(failing))
    result = search_jobs(TECH_CV, country="BO", client=client)
    assert "remotive" in result.errors
    assert result.items
