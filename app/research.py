import ipaddress
import re
import socket
from urllib.parse import urljoin, urlparse

import httpx

from app.cv import parse_cv

_TAG_RE = re.compile(r"<[^>]+>")
_SCRIPT_STYLE_RE = re.compile(
    r"<(script|style)\b[^>]*>.*?</\1>", re.IGNORECASE | re.DOTALL
)
_SALARY_RE = re.compile(
    r"(?:\$\s?\d[\d,]*(?:\.\d+)?(?:\s?[kK])?(?:\s?-\s?\$?\s?\d[\d,]*(?:\.\d+)?(?:\s?[kK])?)?(?:\s*(?:USD|EUR|GBP|MXN|COP|ARS))?|"
    r"\b\d{2,3}\s?[kK]\s?(?:-\s?\d{2,3}\s?[kK])?\s?(?:USD|EUR)?\b)",
)
_MAX_HTML_CHARS = 200_000
_MAX_REDIRECTS = 3


def _strip_html(html: str) -> str:
    cleaned = _SCRIPT_STYLE_RE.sub(" ", html[:_MAX_HTML_CHARS])
    text = _TAG_RE.sub(" ", cleaned)
    return re.sub(r"\s+", " ", text).strip()


def _is_public_url(url: str) -> bool:
    parsed = urlparse(url)
    if parsed.scheme not in {"http", "https"} or not parsed.hostname:
        return False
    host = parsed.hostname.strip().lower()
    if host in {"localhost", "metadata.google.internal"}:
        return False
    try:
        ip = ipaddress.ip_address(host)
        return ip.is_global
    except ValueError:
        pass
    try:
        infos = socket.getaddrinfo(host, None)
    except OSError:
        return False
    if not infos:
        return False
    for info in infos:
        addr = info[4][0]
        try:
            if not ipaddress.ip_address(addr).is_global:
                return False
        except ValueError:
            return False
    return True


def _empty(status: str, url: str, company: str) -> dict:
    return {
        "status": status,
        "url": url,
        "company": company.strip(),
        "salary_signals": [],
        "stack_signals": [],
    }


def research_company(company_url: str, company: str = "") -> dict:
    """Fetch a public company/careers URL and extract salary and stack signals."""
    url = (company_url or "").strip()
    if not url or not url.startswith(("http://", "https://")):
        return _empty("skipped", "", company)

    current_url = url
    response = None
    for _ in range(_MAX_REDIRECTS + 1):
        if not _is_public_url(current_url):
            return _empty("blocked", url, company)
        try:
            response = httpx.get(
                current_url, timeout=5.0, follow_redirects=False
            )
        except Exception:
            return _empty("error", url, company)

        if response.is_redirect and response.headers.get("location"):
            current_url = urljoin(current_url, response.headers["location"])
            continue
        break

    if response is None or response.is_redirect:
        return _empty("blocked", url, company)

    try:
        response.raise_for_status()
    except Exception:
        return _empty("error", url, company)

    text = _strip_html(response.text)
    salary_signals = list(
        dict.fromkeys(
            match.group(0).strip() for match in _SALARY_RE.finditer(text)
        )
    )[:5]
    stack_signals = parse_cv(text).skills

    return {
        "status": "ok",
        "url": url,
        "company": company.strip(),
        "salary_signals": salary_signals,
        "stack_signals": stack_signals,
    }
