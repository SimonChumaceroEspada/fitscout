from collections import Counter
from dataclasses import dataclass, field
from datetime import datetime, timezone
import html
import re

import httpx

from app.cv import CVProfile, parse_cv
from app.matching import term_matches

HIMALAYAS_URL = "https://himalayas.app/jobs/api/search"
REMOTIVE_URL = "https://remotive.com/api/remote-jobs"
REMOTEOK_URL = "https://remoteok.com/api"
GETONBOARD_URL = "https://www.getonbrd.com/api/v0/search/jobs"
GETONBOARD_COMPANY_URL = "https://www.getonbrd.com/api/v0/companies/{company_id}"

ROLE_WORDS = (
    "engineer", "developer", "scientist", "analyst", "designer", "nurse",
    "teacher", "accountant", "manager", "consultant", "technician",
    "therapist", "pharmacist", "lawyer", "writer", "marketer", "sales",
    "operations", "support", "administrator", "coordinator", "specialist",
    "recruiter", "electrician", "mechanic", "chef", "physiotherapist",
    "social worker", "paralegal", "banker", "broker", "architect",
)

STOPWORDS = {
    "about", "above", "after", "again", "also", "and", "are", "as", "at",
    "be", "been", "before", "between", "bolivia", "candidate", "can",
    "company", "contact", "core", "curriculum", "cv", "data", "de", "del",
    "education", "email", "experience", "for", "from", "have", "here",
    "in", "including", "information", "la", "las", "linkedin", "los",
    "más", "name", "of", "on", "or", "personal", "phone", "profile",
    "projects", "remote", "resume", "skills", "summary", "the", "to",
    "tools", "university", "using", "with", "work", "ya", "años",
}


@dataclass
class FinderJob:
    title: str
    company: str = ""
    location: str = ""
    salary: str = ""
    url: str = ""
    source: str = ""
    date: str = ""
    snippet: str = ""
    description: str = ""
    tags: list[str] = field(default_factory=list)


@dataclass
class FinderResult:
    queries: list[str] = field(default_factory=list)
    items: list[FinderJob] = field(default_factory=list)
    errors: dict[str, str] = field(default_factory=dict)


def _clean(text: str) -> str:
    return text.replace("\u2014", "-").replace("\u2013", "-")


def _html_to_text(value: object, limit: int = 6000) -> str:
    raw = str(value or "")
    raw = re.sub(r"(?is)<(script|style).*?>.*?</\1>", " ", raw)
    raw = re.sub(r"<[^>]+>", " ", raw)
    text = re.sub(r"\s+", " ", html.unescape(raw)).strip()
    return text[:limit]


def _headline(text: str, profile: CVProfile) -> str:
    candidates: list[str] = []
    for raw in text.splitlines()[:24]:
        line = re.sub(r"^[\s\u2022\-\u2013\u2014]+", "", raw).strip()
        if len(line) < 12 or len(line) > 120:
            continue
        lowered = line.lower()
        if "@" in line or "http" in lowered:
            continue
        if sum(character.isdigit() for character in line) >= 6:
            continue
        segments = [
            part.strip()
            for part in re.split(r"[|·]", line)
            if 12 <= len(part.strip()) <= 90
        ]
        for segment in segments or [line]:
            lowered_segment = segment.lower()
            if lowered_segment.startswith(
                (
                    "core skills",
                    "skills",
                    "technical skills",
                    "technologies",
                    "tools",
                )
            ):
                continue
            if segment.count(",") > 2:
                continue
            candidates.append(segment)
    best = ""
    best_score = -1
    for candidate in candidates:
        lowered = candidate.lower()
        score = sum(3 for word in ROLE_WORDS if word in lowered)
        score += sum(
            2 for skill in profile.skills if term_matches(candidate, skill)
        )
        if score > best_score:
            best_score = score
            best = candidate
    if best:
        return best
    return candidates[0] if candidates else ""


def _frequent_terms(text: str) -> list[str]:
    words = re.findall(
        r"[A-Za-zÁÉÍÓÚÜÑ][A-Za-zÁÉÍÓÚÜÑ0-9+#.]{2,}", text[:12000].lower()
    )
    counts = Counter(word for word in words if word not in STOPWORDS)
    return [word for word, _count in counts.most_common(14)]


def build_queries(
    cv_text: str, profile: CVProfile | None = None
) -> list[str]:
    text = _clean(cv_text)
    profile = profile or parse_cv(text)
    headline = _headline(text, profile)
    skill_terms = list(profile.skills[:6])
    frequent = _frequent_terms(text)
    raw = [
        headline,
        " ".join(dict.fromkeys([headline, *skill_terms[:3]])).strip(),
        " ".join(skill_terms[:5]),
        " ".join(frequent[:6]),
        f"{headline} {' '.join(skill_terms[:2])}".strip(),
    ]
    queries: list[str] = []
    for item in raw:
        query = re.sub(r"\s+", " ", item).strip()[:140]
        if query and query not in queries:
            queries.append(query)
    return queries[:3]


def _request_json(url, params=None, client=None):
    headers = {"User-Agent": "FitScout/0.2 job-finder"}
    if client is not None:
        response = client.get(url, params=params, headers=headers, timeout=20)
    else:
        with httpx.Client(timeout=20, headers=headers) as own:
            response = own.get(url, params=params)
    response.raise_for_status()
    return response.json()


def _salary_text(min_value=None, max_value=None, currency="", period=""):
    def amount(value):
        if value in (None, "", 0, "0"):
            return ""
        try:
            number = float(value)
        except (TypeError, ValueError):
            return str(value)
        return str(int(number) if number.is_integer() else number)

    low = amount(min_value)
    high = amount(max_value)
    values = [part for part in (low, high) if part]
    if not values:
        return ""
    joined = f"{values[0]} - {values[-1]}" if len(values) > 1 else values[0]
    prefix = f"{currency} ".strip()
    suffix = ""
    if period:
        suffix = f" / {period}"
    return f"{prefix}{joined}{suffix}".strip()


def _date_from_epoch(value) -> str:
    try:
        return datetime.fromtimestamp(
            float(value), tz=timezone.utc
        ).strftime("%Y-%m-%d")
    except (TypeError, ValueError, OSError, OverflowError):
        return ""


def _date_text(value: object) -> str:
    text = str(value or "").strip()
    return text[:10]


def _query_terms(queries: list[str]) -> set[str]:
    terms: set[str] = set()
    for query in queries:
        for word in re.findall(r"[a-z0-9][a-z0-9+#.]{2,}", query.lower()):
            if word not in STOPWORDS:
                terms.add(word)
    return terms


def _relevance(job: FinderJob, terms: set[str]) -> int:
    haystack = " ".join(
        [
            job.title,
            job.company,
            job.location,
            job.snippet,
            job.description[:800],
        ]
    ).lower()
    return sum(1 for term in terms if term_matches(haystack, term))


def _tags_for(job: FinderJob, skills: list[str]) -> list[str]:
    haystack = " ".join(
        [
            job.title,
            job.company,
            job.location,
            job.snippet,
            job.description[:800],
        ]
    )
    return [skill for skill in skills if term_matches(haystack, skill)][:5]


def search_himalayas(
    query: str,
    country: str = "BO",
    worldwide: bool = True,
    client=None,
) -> list[FinderJob]:
    params = {"q": query, "page": 1, "sort": "recent"}
    code = (country or "").upper()
    if code and code != "WW":
        params["country"] = code
    elif worldwide:
        params["worldwide"] = "true"
    data = _request_json(HIMALAYAS_URL, params=params, client=client)
    jobs = data.get("jobs", []) if isinstance(data, dict) else data
    results = []
    for job in jobs or []:
        if not isinstance(job, dict):
            continue
        description = _html_to_text(job.get("description"), 6000)
        snippet = _html_to_text(job.get("excerpt"), 320)
        locations = job.get("locationRestrictions") or []
        if isinstance(locations, list):
            location = ", ".join(str(item) for item in locations if str(item))
        else:
            location = str(locations or "")
        if not location:
            location = "Worldwide"
        results.append(
            FinderJob(
                title=str(job.get("title") or "").strip(),
                company=str(job.get("companyName") or "").strip(),
                location=location,
                salary=_salary_text(
                    job.get("minSalary"),
                    job.get("maxSalary"),
                    str(job.get("currency") or ""),
                    str(job.get("salaryPeriod") or ""),
                ),
                url=str(
                    job.get("applicationLink") or job.get("url") or ""
                ).strip(),
                source="Himalayas",
                date=_date_from_epoch(job.get("pubDate")),
                snippet=snippet or description[:320],
                description=description,
            )
        )
    return [job for job in results if job.title and job.url]


def search_remotive(query: str, client=None) -> list[FinderJob]:
    data = _request_json(
        REMOTIVE_URL,
        params={"search": query, "limit": 50},
        client=client,
    )
    jobs = data.get("jobs", []) if isinstance(data, dict) else []
    results = []
    for job in jobs or []:
        if not isinstance(job, dict):
            continue
        description = _html_to_text(job.get("description"), 6000)
        results.append(
            FinderJob(
                title=str(job.get("title") or "").strip(),
                company=str(job.get("company_name") or "").strip(),
                location=str(
                    job.get("candidate_required_location") or ""
                ).strip(),
                salary=str(job.get("salary") or "").strip(),
                url=str(job.get("url") or "").strip(),
                source="Remotive",
                date=_date_text(job.get("publication_date")),
                snippet=description[:320],
                description=description,
            )
        )
    return [job for job in results if job.title and job.url]


def search_remoteok(query: str, client=None) -> list[FinderJob]:
    data = _request_json(REMOTEOK_URL, client=client)
    if not isinstance(data, list):
        return []
    terms = _query_terms([query])
    results = []
    for job in data:
        if not isinstance(job, dict) or not job.get("position"):
            continue
        description = _html_to_text(job.get("description"), 6000)
        tags = job.get("tags") or []
        candidate = FinderJob(
            title=str(job.get("position") or "").strip(),
            company=str(job.get("company") or "").strip(),
            location=str(job.get("location") or "").strip(),
            salary=_salary_text(
                job.get("salary_min"), job.get("salary_max"), "USD", "year"
            ),
            url=str(job.get("url") or job.get("apply_url") or "").strip(),
            source="RemoteOK",
            date=_date_text(job.get("date")),
            snippet=description[:320],
            description=description,
        )
        tag_text = " ".join(str(tag) for tag in tags if isinstance(tag, str))
        haystack = (
            f"{candidate.title} {candidate.company} {candidate.location} "
            f"{tag_text} {candidate.snippet}"
        )
        if terms and not any(term_matches(haystack, term) for term in terms):
            continue
        if candidate.title and candidate.url:
            results.append(candidate)
    return results


def _getonboard_title_matches(title: str, query: str) -> bool:
    return bool(_query_terms([query]) & _query_terms([title]))


def search_getonboard(
    query: str,
    country: str = "BO",
    client=None,
) -> list[FinderJob]:
    data = _request_json(
        GETONBOARD_URL,
        params={"query": query, "per_page": 50, "page": 1},
        client=client,
    )
    items = data.get("data", []) if isinstance(data, dict) else []
    results = []
    company_cache: dict[str, str] = {}
    wanted = {
        "remote",
        "worldwide",
        "anywhere",
        "global",
        "latin america",
        "latinoamérica",
        "bolivia",
        (country or "").upper(),
    }
    wanted.discard("")
    for item in items or []:
        if not isinstance(item, dict):
            continue
        attrs = item.get("attributes") or {}
        title = str(attrs.get("title") or "").strip()
        if not title or not _getonboard_title_matches(title, query):
            continue
        countries = attrs.get("countries") or []
        country_text = " ".join(str(part).lower() for part in countries)
        modality = str(attrs.get("remote_modality") or "").lower()
        if countries:
            allowed = {"remote", "bolivia", (country or "").lower()}
            allowed.discard("")
            if not any(
                part.lower() in allowed or part.lower() in country_text
                for part in countries
            ) and "remote" not in modality:
                continue
        slug = str(item.get("id") or "").strip()
        if not slug:
            continue
        company_ref = (attrs.get("company") or {}).get("data", {}) or {}
        company_id = str(company_ref.get("id") or "")
        company = company_cache.get(company_id, "")
        if company_id and not company:
            try:
                company_data = _request_json(
                    GETONBOARD_COMPANY_URL.format(company_id=company_id),
                    client=client,
                )
                company = str(
                    company_data.get("data", {})
                    .get("attributes", {})
                    .get("name")
                    or ""
                ).strip()
            except Exception:
                company = ""
            company_cache[company_id] = company or f"empresa-{company_id}"
            company = company_cache[company_id]
        elif not company:
            company = "?"
        results.append(
            FinderJob(
                title=title,
                company=company,
                location=", ".join(str(part) for part in countries),
                salary=_salary_text(
                    attrs.get("min_salary"),
                    attrs.get("max_salary"),
                    "USD",
                    "month",
                )
                or "Not published",
                url=f"https://www.getonbrd.com/jobs/{slug}",
                source="GetOnBoard",
                date=_date_from_epoch(attrs.get("published_at")),
            )
        )
    return results


def search_jobs(
    cv_text: str,
    country: str = "BO",
    worldwide: bool = True,
    max_results: int = 30,
    sources: list[str] | None = None,
    client=None,
) -> FinderResult:
    profile = parse_cv(cv_text)
    queries = build_queries(cv_text, profile)
    selected = [
        source.strip().lower()
        for source in (sources or ["himalayas", "remotive", "remoteok", "getonboard"])
        if source.strip()
    ]
    items: list[FinderJob] = []
    errors: dict[str, str] = {}
    for source in selected:
        found: list[FinderJob] = []
        try:
            for query in queries[:3 if source != "remoteok" else 1]:
                if source == "himalayas":
                    found.extend(
                        search_himalayas(
                            query,
                            country=country,
                            worldwide=worldwide,
                            client=client,
                        )
                    )
                elif source == "remotive":
                    found.extend(search_remotive(query, client=client))
                elif source == "remoteok":
                    found.extend(search_remoteok(query, client=client))
                elif source == "getonboard":
                    found.extend(
                        search_getonboard(
                            query, country=country, client=client
                        )
                    )
        except Exception as exc:
            errors[source] = str(exc)[:160] or exc.__class__.__name__
        items.extend(found)

    seen_urls: set[str] = set()
    unique: list[FinderJob] = []
    for job in items:
        key = job.url.lower() or f"{job.title.lower()}|{job.company.lower()}"
        if key in seen_urls:
            continue
        seen_urls.add(key)
        unique.append(job)
    terms = _query_terms(queries)
    for job in unique:
        job.tags = _tags_for(job, profile.skills)
    unique.sort(
        key=lambda job: (len(job.tags), _relevance(job, terms), job.date),
        reverse=True,
    )
    limit = max(1, min(int(max_results or 30), 60))
    return FinderResult(
        queries=queries, items=unique[:limit], errors=errors
    )
