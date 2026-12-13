import os
import re

from app import llm
from app.config import load_env
from app.matching import Requirement, term_matches
from app.terms import SYNONYMS

load_env()

REQUIREMENT_HEADER = re.compile(
    r"^(requirements?|qualifications?|must have|what you.ll need|what we.re looking for|skills|about you)\b",
    re.IGNORECASE,
)
BENEFIT_HEADER = re.compile(
    r"^(benefits?|perks?|what we offer|compensation|salary|why you.ll thrive|we offer)\b",
    re.IGNORECASE,
)
DESIRABLE_HEADER = re.compile(
    r"^(desirable|nice to have|bonus|plus)\b",
    re.IGNORECASE,
)
OTHER_HEADER = re.compile(
    r"^(responsibilities|what you.ll do|key responsibilities|the role|about|how we work|our team|meet the|apply|share|report)\b",
    re.IGNORECASE,
)

SKIP_PREFIXES = (
    "we're looking",
    "we are looking",
    "how we work",
    "success means",
    "you'll",
    "you will",
    "our environment",
    "we value",
    "apply",
    "send cv",
    "share",
    "report",
    "about ",
)

REQUIREMENT_KEYWORDS = (
    "experience",
    "knowledge",
    "proficient",
    "familiar",
    "degree",
    "years",
    "ability",
    "skills",
    "hands-on",
    "background",
    "strong",
    "solid",
    "must",
    "required",
)

STOPWORDS = {
    "a",
    "an",
    "the",
    "and",
    "or",
    "of",
    "to",
    "in",
    "on",
    "for",
    "with",
    "as",
    "at",
    "by",
    "from",
    "is",
    "are",
    "be",
    "been",
    "being",
    "this",
    "that",
    "these",
    "those",
    "you",
    "your",
    "we",
    "our",
    "us",
    "they",
    "their",
    "it",
    "its",
    "will",
    "would",
    "can",
    "could",
    "should",
    "must",
    "may",
    "might",
    "have",
    "has",
    "had",
    "do",
    "does",
    "did",
    "not",
    "no",
    "but",
    "if",
    "then",
    "than",
    "so",
    "such",
    "more",
    "most",
    "other",
    "into",
    "across",
    "within",
    "while",
    "where",
    "when",
    "what",
    "who",
    "how",
    "why",
    "all",
    "any",
    "both",
    "each",
    "few",
    "some",
    "only",
    "very",
    "just",
    "also",
    "well",
    "new",
    "experience",
    "experienced",
    "years",
    "year",
    "strong",
    "solid",
    "hands-on",
    "knowledge",
    "ability",
    "skills",
    "skill",
    "proficient",
    "proficiency",
    "familiar",
    "familiarity",
    "background",
    "proven",
    "track",
    "record",
    "excellent",
    "good",
    "great",
    "plus",
    "required",
    "requirements",
    "responsibilities",
    "role",
    "work",
    "working",
    "team",
    "teams",
    "company",
    "product",
    "products",
    "build",
    "building",
    "built",
    "ship",
    "shipping",
    "shipped",
    "develop",
    "developing",
    "developed",
    "design",
    "designing",
    "designed",
    "maintain",
    "maintaining",
    "maintained",
    "improve",
    "improving",
    "improved",
    "help",
    "helping",
    "lead",
    "leading",
    "own",
    "owning",
    "end",
    "end-to-end",
    "etc",
    "using",
    "use",
    "used",
    "include",
    "includes",
    "including",
    "nice",
    "feature",
    "features",
    "comfort",
    "stack",
    "partnering",
    "stakeholders",
    "clarify",
    "user",
    "needs",
    "prior",
    "small",
    "ownership",
    "execution",
    "speed",
    "matter",
    "practices",
    "enabled",
}

def _section(line: str) -> str | None:
    lower = line.lower().strip()
    if BENEFIT_HEADER.match(lower):
        return "benefits"
    if DESIRABLE_HEADER.match(lower):
        return "desirable"
    if REQUIREMENT_HEADER.match(lower):
        return "requirements"
    if OTHER_HEADER.match(lower):
        return "other"
    return None


def _merge_lines(text: str) -> list[str]:
    lines = []
    for raw in text.splitlines():
        line = re.sub(r"^[\s\u2022\-\u2013\u2014]+", "", raw).strip()
        if not line:
            continue
        if (
            lines
            and line[:1].islower()
            and not lines[-1].endswith((".", ":", ";", "!", "?"))
        ):
            lines[-1] += " " + line
        else:
            lines.append(line)
    return lines


def _tokens(text: str) -> list[str]:
    raw = re.findall(r"[A-Za-z0-9+#./-]+", text.lower())
    return [token for token in raw if len(token) >= 2 and token not in STOPWORDS]


def _offline_requirement(
    line: str, section: str, jd_text: str, cv_text: str
) -> Requirement | None:
    cleaned = re.sub(
        r"\(([^)]*)\)",
        lambda match: "(" + match.group(1).replace(",", " ") + ")",
        line,
    )
    parts = re.split(
        r",|;|\band\b|\bor\b|\bsuch as\b|\bincluding\b",
        cleaned,
        flags=re.IGNORECASE,
    )
    groups = []
    for part in parts:
        part = part.strip(" .:-")
        if not part:
            continue
        part_groups = []
        matched_keys = []
        for key, synonyms in SYNONYMS.items():
            if term_matches(part, key):
                matched_keys.append(key)
                allowed = [
                    synonym
                    for synonym in synonyms
                    if term_matches(jd_text, synonym) or term_matches(cv_text, synonym)
                ]
                if allowed:
                    part_groups.append(allowed)
        tokens = _tokens(part)
        if matched_keys:
            tokens = [
                token
                for token in tokens
                if not any(term_matches(token, key) for key in matched_keys)
            ]
        if tokens:
            part_groups.append(tokens)
        groups.extend(part_groups)

    unique = []
    seen = set()
    for group in groups:
        key = tuple(sorted(term.lower() for term in group))
        if key not in seen:
            seen.add(key)
            unique.append(group)
    if not unique:
        return None
    return Requirement(
        text=line,
        groups=unique,
        must_have=section != "desirable",
    )


def offline_parse_jd(jd_text: str, cv_text: str) -> list[Requirement]:
    lines = _merge_lines(jd_text)
    section = None
    requirements = []
    for line in lines:
        header = _section(line)
        if header:
            section = header
            continue
        if section == "benefits":
            continue
        if section in ("requirements", "desirable"):
            lower = line.lower().replace("\u2019", "'")
            if lower.startswith(SKIP_PREFIXES):
                continue
            requirement = _offline_requirement(line, section, jd_text, cv_text)
            if requirement:
                requirements.append(requirement)

    if not requirements:
        for line in lines:
            lower = line.lower()
            if any(keyword in lower for keyword in REQUIREMENT_KEYWORDS) and not any(
                marker in lower
                for marker in (
                    "benefit",
                    "salary",
                    "equity",
                    "vacation",
                    "insurance",
                    "perk",
                    "compensation",
                )
            ):
                requirement = _offline_requirement(
                    line, "requirements", jd_text, cv_text
                )
                if requirement:
                    requirements.append(requirement)

    unique = []
    seen = set()
    for requirement in requirements:
        key = requirement.text.lower()
        if key not in seen:
            seen.add(key)
            unique.append(requirement)
    return unique[:15]


def parse_jd(jd_text: str, cv_text: str) -> tuple[list[Requirement], str]:
    api_key = os.getenv("GROQ_API_KEY", "").strip()
    model = os.getenv("GROQ_MODEL", llm.DEFAULT_MODEL).strip() or llm.DEFAULT_MODEL
    fallback_model = os.getenv("GROQ_FALLBACK_MODEL", "openai/gpt-oss-20b").strip()
    candidates = [model]
    if fallback_model and fallback_model != model:
        candidates.append(fallback_model)
    if api_key:
        for candidate in candidates:
            try:
                requirements = llm.parse_jd(jd_text, cv_text, api_key, candidate)
                if requirements:
                    return requirements, f"groq:{candidate}"
            except llm.LLMError:
                continue
    return offline_parse_jd(jd_text, cv_text), "offline"
