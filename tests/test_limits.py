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


def test_limiter_bad_env_uses_default(monkeypatch):
    monkeypatch.setenv("RATE_LIMIT_PER_MIN", "not-a-number")
    limiter = RateLimiter()
    for _ in range(15):
        assert limiter.allow("1.2.3.4") is True
    assert limiter.allow("1.2.3.4") is False
