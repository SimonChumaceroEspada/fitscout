from app.limits import RateLimiter


def test_limiter_blocks_after_limit(monkeypatch):
    monkeypatch.setenv("RATE_LIMIT_PER_MIN", "2")
    limiter = RateLimiter()
    assert limiter.allow("1.2.3.4") is True
    assert limiter.allow("1.2.3.4") is True
    assert limiter.allow("1.2.3.4") is False


def test_limiter_separates_keys(monkeypatch):
    monkeypatch.setenv("RATE_LIMIT_PER_MIN", "1")
    limiter = RateLimiter()
    assert limiter.allow("1.2.3.4") is True
    assert limiter.allow("5.6.7.8") is True
    assert limiter.allow("1.2.3.4") is False


def test_limiter_off_with_zero(monkeypatch):
    monkeypatch.setenv("RATE_LIMIT_PER_MIN", "0")
    limiter = RateLimiter()
    for _ in range(50):
        assert limiter.allow("1.2.3.4") is True


def test_limiter_reset(monkeypatch):
    monkeypatch.setenv("RATE_LIMIT_PER_MIN", "1")
    limiter = RateLimiter()
    assert limiter.allow("1.2.3.4") is True
    assert limiter.allow("1.2.3.4") is False
    limiter.reset()
    assert limiter.allow("1.2.3.4") is True


def _request(xff=None):
    from starlette.requests import Request

    headers = []
    if xff is not None:
        headers.append((b"x-forwarded-for", xff.encode()))
    scope = {
        "type": "http",
        "method": "POST",
        "path": "/analyze",
        "headers": headers,
        "client": ("127.0.0.1", 1234),
        "scheme": "http",
        "query_string": b"",
        "server": ("testserver", 80),
    }
    return Request(scope)


def test_client_key_ignores_forwarded_for_by_default(monkeypatch):
    from app.main import client_key

    monkeypatch.setenv("TRUST_PROXY", "0")
    assert client_key(_request("203.0.113.9")) == "127.0.0.1"


def test_client_key_uses_first_forwarded_for_behind_proxy(monkeypatch):
    from app.main import client_key

    monkeypatch.setenv("TRUST_PROXY", "1")
    request = _request("203.0.113.9, 172.18.0.2")
    assert client_key(request) == "203.0.113.9"


def test_client_key_falls_back_without_forwarded_for(monkeypatch):
    from app.main import client_key

    monkeypatch.setenv("TRUST_PROXY", "1")
    assert client_key(_request()) == "127.0.0.1"


def test_limiter_bad_env_uses_default(monkeypatch):
    monkeypatch.setenv("RATE_LIMIT_PER_MIN", "not-a-number")
    limiter = RateLimiter()
    for _ in range(15):
        assert limiter.allow("1.2.3.4") is True
    assert limiter.allow("1.2.3.4") is False
