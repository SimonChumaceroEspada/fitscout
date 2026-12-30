import re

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


def _strip_html(html: str) -> str:
    cleaned = _SCRIPT_STYLE_RE.sub(" ", html[:_MAX_HTML_CHARS])
    text = _TAG_RE.sub(" ", cleaned)
    return re.sub(r"\s+", " ", text).strip()


def research_company(company_url: str, company: str = "") -> dict:
    """Fetch a company or careers URL and extract salary and stack signals."""
    url = (company_url or "").strip()
    if not url or not url.startswith(("http://", "https://")):
        return {
            "status": "skipped",
            "url": "",
            "company": company.strip(),
            "salary_signals": [],
            "stack_signals": [],
        }

    try:
        response = httpx.get(url, timeout=5.0, follow_redirects=True)
        response.raise_for_status()
    except Exception:
        return {
            "status": "error",
            "url": url,
            "company": company.strip(),
            "salary_signals": [],
            "stack_signals": [],
        }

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
