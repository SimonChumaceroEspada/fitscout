import json
import re

import httpx

from app.matching import Requirement, term_matches
from app.terms import SYNONYMS

GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"
DEFAULT_MODEL = "openai/gpt-oss-120b"

PARSER_SCHEMA = {
    "type": "object",
    "properties": {
        "requirements": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "text": {"type": "string"},
                    "checks": {
                        "type": "array",
                        "items": {
                            "type": "array",
                            "items": {"type": "string"},
                        },
                    },
                    "must_have": {"type": "boolean"},
                    "source_quote": {"type": "string"},
                },
                "required": ["text", "checks", "must_have", "source_quote"],
                "additionalProperties": False,
            },
        }
    },
    "required": ["requirements"],
    "additionalProperties": False,
}

JUDGE_SCHEMA = {
    "type": "object",
    "properties": {
        "verdict": {
            "type": "string",
            "enum": ["covered", "partial", "gap"],
        },
        "evidence_quote": {"type": "string"},
        "reason": {"type": "string"},
    },
    "required": ["verdict", "evidence_quote", "reason"],
    "additionalProperties": False,
}

PARSER_SYSTEM = """You are a strict job requirement extractor for FitScout.
Return JSON that matches the schema. No markdown. No extra text.

You see the JOB DESCRIPTION and the CV.

Rules:
- Use only words from the job description or the CV.
- Extract 5 to 10 hard, checkable requirements.
- Each requirement text is a short quote or close paraphrase from the JD.
- source_quote is an exact substring of the JD.
- checks is a list of atomic term groups. Each group is a list of synonyms or alternatives. A CV must contain at least one term from each group to prove the requirement.
- Put alternatives for the same concept in one group. Example: performance, latency, reliability, observability are one group.
- Use separate groups for distinct must-haves. Example: Docker, DNS, SSL, secrets are separate groups.
- Use the CV vocabulary when it is a valid synonym. Example: if the JD says "web apps" and the CV says "web application", include both.
- Prefer atomic terms over full phrases. Avoid phrases like "AI features"; use AI, LLM, RAG, computer vision.
- Do not check years of experience literally. Check the skill or domain terms instead.
- Skip soft skills: communication, collaboration, comfort, ownership, teamwork, stakeholder management, small teams, execution speed, user needs, and similar.
- must_have is true for required items, false for nice-to-have.
- Exclude perks, benefits, salary, equity, vacation, insurance, remote work policy, company description, and application instructions.
- No em-dash. Use a hyphen if needed."""

JUDGE_SYSTEM = """You are a strict evidence judge for FitScout.
Given a job requirement and one CV evidence line, decide if the CV line proves the requirement.
Return JSON that matches the schema. No markdown. No extra text.

Rules:
- covered: the CV line explicitly proves the requirement.
- partial: the CV line has related words but does not prove the full requirement.
- gap: the CV line does not prove the requirement.
- evidence_quote must be an exact substring of the CV evidence line. Use an empty string for gap.
- Do not invent. No em-dash. Use a hyphen if needed."""


YEAR_PATTERN = re.compile(r"^\d+\+?\s*(years?|yrs?)$", re.IGNORECASE)

SOFT_TERMS = (
    "communication",
    "collaboration",
    "comfort",
    "ownership",
    "teamwork",
    "stakeholder",
    "stakeholders",
    "small teams",
    "execution speed",
    "user needs",
    "enjoy",
)


class LLMError(Exception):
    pass


def _clean_text(text: str) -> str:
    return text.replace("\u2014", "-").replace("\u2013", "-")


def _normalize_ws(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def _contains_quote(haystack: str, needle: str) -> bool:
    return _normalize_ws(needle) in _normalize_ws(haystack)


def _post_groq(
    messages: list[dict[str, str]],
    schema: dict,
    api_key: str,
    model: str,
    client: httpx.Client | None = None,
) -> dict:
    payload = {
        "model": model,
        "messages": messages,
        "temperature": 0.0,
        "max_completion_tokens": 4096,
        "response_format": {
            "type": "json_schema",
            "json_schema": {
                "name": "fitscout_response",
                "strict": True,
                "schema": schema,
            },
        },
    }
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    own_client = client is None
    client = client or httpx.Client(timeout=30.0)
    try:
        response = client.post(GROQ_URL, headers=headers, json=payload)
        if response.status_code == 429:
            raise LLMError("groq rate limited")
        response.raise_for_status()
        data = response.json()
        content = data["choices"][0]["message"]["content"]
        if not content:
            raise LLMError("empty response")
        return json.loads(content)
    except (httpx.HTTPError, KeyError, IndexError, TypeError, json.JSONDecodeError) as exc:
        raise LLMError(f"groq call failed: {exc}") from exc
    finally:
        if own_client:
            client.close()


def _expand_terms(
    terms: list[str], jd_text: str, cv_text: str
) -> list[str]:
    expanded = []
    for term in terms:
        if term not in expanded:
            expanded.append(term)
        for key, synonyms in SYNONYMS.items():
            if term_matches(term, key):
                for synonym in synonyms:
                    if synonym in expanded:
                        continue
                    if term_matches(jd_text, synonym) or term_matches(cv_text, synonym):
                        expanded.append(synonym)
    return expanded


def _build_requirements(
    payload: dict, jd_text: str, cv_text: str
) -> list[Requirement]:
    items = payload.get("requirements")
    if not isinstance(items, list):
        raise LLMError("requirements must be a list")
    requirements = []
    for item in items:
        if not isinstance(item, dict):
            continue
        text = str(item.get("text", "")).strip()
        source_quote = str(item.get("source_quote", "")).strip()
        must_have = bool(item.get("must_have", True))
        checks = item.get("checks", [])
        if not text or not source_quote:
            continue
        if not _contains_quote(jd_text, source_quote):
            raise LLMError(f"source_quote not in JD: {source_quote[:80]}")
        if not isinstance(checks, list):
            continue
        if any(term_matches(text, soft) for soft in SOFT_TERMS):
            continue
        groups = []
        for group in checks:
            if not isinstance(group, list):
                continue
            terms = []
            for raw_term in group:
                term = str(raw_term).strip()
                if (
                    term
                    and term not in terms
                    and (
                        term_matches(jd_text, term)
                        or term_matches(cv_text, term)
                    )
                ):
                    terms.append(term)
            if not terms:
                continue
            if all(YEAR_PATTERN.match(term) for term in terms):
                continue
            groups.append(_expand_terms(terms, jd_text, cv_text))
        if not groups:
            continue
        requirements.append(
            Requirement(
                text=_clean_text(text),
                groups=groups,
                must_have=must_have,
            )
        )
    if not requirements:
        raise LLMError("no valid requirements")
    return requirements[:10]


def _build_judgement(payload: dict, evidence: str) -> dict:
    verdict = payload.get("verdict")
    quote = str(payload.get("evidence_quote", "")).strip()
    reason = _clean_text(str(payload.get("reason", "")).strip())
    if verdict not in {"covered", "partial", "gap"}:
        raise LLMError("invalid verdict")
    if verdict != "gap":
        if not quote or not _contains_quote(evidence, quote):
            raise LLMError("evidence_quote not in CV evidence")
    return {
        "verdict": verdict,
        "evidence_quote": quote,
        "reason": reason,
    }


def parse_jd(
    jd_text: str,
    cv_text: str,
    api_key: str,
    model: str = DEFAULT_MODEL,
    client: httpx.Client | None = None,
) -> list[Requirement]:
    messages = [
        {"role": "system", "content": PARSER_SYSTEM},
        {
            "role": "user",
            "content": f"JOB DESCRIPTION:\n{jd_text}\n\nCV:\n{cv_text}",
        },
    ]
    try:
        payload = _post_groq(messages, PARSER_SCHEMA, api_key, model, client)
        return _build_requirements(payload, jd_text, cv_text)
    except LLMError as first_error:
        retry_messages = messages + [
            {
                "role": "user",
                "content": (
                    f"Your previous answer was invalid: {first_error}. "
                    "Return JSON only and follow the rules."
                ),
            }
        ]
        payload = _post_groq(retry_messages, PARSER_SCHEMA, api_key, model, client)
        return _build_requirements(payload, jd_text, cv_text)


def judge_partial(
    requirement_text: str,
    evidence: str,
    api_key: str,
    model: str = DEFAULT_MODEL,
    client: httpx.Client | None = None,
) -> dict:
    messages = [
        {"role": "system", "content": JUDGE_SYSTEM},
        {
            "role": "user",
            "content": (
                f"REQUIREMENT:\n{requirement_text}\n\n"
                f"CANDIDATE CV EVIDENCE:\n{evidence}"
            ),
        },
    ]
    try:
        payload = _post_groq(messages, JUDGE_SCHEMA, api_key, model, client)
        return _build_judgement(payload, evidence)
    except LLMError as first_error:
        retry_messages = messages + [
            {
                "role": "user",
                "content": (
                    f"Your previous answer was invalid: {first_error}. "
                    "Return JSON only and follow the rules."
                ),
            }
        ]
        payload = _post_groq(retry_messages, JUDGE_SCHEMA, api_key, model, client)
        return _build_judgement(payload, evidence)
