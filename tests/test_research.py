import httpx

from app.research import research_company


def _public_dns(host, port, *args, **kwargs):
    return [(2, 1, 6, "", ("93.184.216.34", 0))]


def test_research_skips_when_url_empty():
    result = research_company("")
    assert result["status"] == "skipped"
    assert result["salary_signals"] == []
    assert result["stack_signals"] == []


def test_research_skips_invalid_scheme():
    result = research_company("ftp://example.com")
    assert result["status"] == "skipped"


def test_research_blocks_aws_metadata_and_private_ips(monkeypatch):
    def fail_get(*args, **kwargs):
        raise AssertionError("httpx.get must not be called for blocked URLs")

    monkeypatch.setattr("app.research.httpx.get", fail_get)

    for url in (
        "http://169.254.169.254/latest/meta-data/",
        "http://127.0.0.1:8000/health",
        "http://10.0.0.5/secret",
        "http://192.168.1.1/admin",
    ):
        result = research_company(url)
        assert result["status"] == "blocked", f"Expected blocked for {url}"
        assert result["salary_signals"] == []
        assert result["stack_signals"] == []


def test_research_blocks_redirect_to_private_ip(monkeypatch):
    calls = []

    def fake_get(url, timeout=5.0, follow_redirects=False):
        calls.append(url)
        return httpx.Response(
            302,
            headers={"Location": "http://169.254.169.254/latest/meta-data/"},
            request=httpx.Request("GET", url),
        )

    monkeypatch.setattr("app.research.socket.getaddrinfo", _public_dns)
    monkeypatch.setattr("app.research.httpx.get", fake_get)

    result = research_company("https://acme.example/careers")
    assert result["status"] == "blocked"
    assert calls == ["https://acme.example/careers"]


def test_research_extracts_salary_and_stack_signals(monkeypatch):
    html = """
    <html>
      <head><title>Acme Careers</title></head>
      <body>
        <script>const x = 1;</script>
        <h1>Backend Engineer</h1>
        <p>Stack: Python, FastAPI, PostgreSQL and Docker.</p>
        <p>Compensation: $140,000 - $170,000 USD remote.</p>
      </body>
    </html>
    """

    def fake_get(url, timeout=5.0, follow_redirects=False):
        return httpx.Response(200, text=html, request=httpx.Request("GET", url))

    monkeypatch.setattr("app.research.socket.getaddrinfo", _public_dns)
    monkeypatch.setattr("app.research.httpx.get", fake_get)
    result = research_company("https://acme.example/careers", company="Acme")

    assert result["status"] == "ok"
    assert result["url"] == "https://acme.example/careers"
    assert any("$140,000" in s for s in result["salary_signals"])
    assert "Python" in result["stack_signals"]
    assert "FastAPI" in result["stack_signals"]


def test_research_degrades_gracefully_on_http_error(monkeypatch):
    def fail_get(url, timeout=5.0, follow_redirects=False):
        raise httpx.ConnectError("network down")

    monkeypatch.setattr("app.research.socket.getaddrinfo", _public_dns)
    monkeypatch.setattr("app.research.httpx.get", fail_get)
    result = research_company("https://acme.example/careers")

    assert result["status"] == "error"
    assert result["salary_signals"] == []
    assert result["stack_signals"] == []
