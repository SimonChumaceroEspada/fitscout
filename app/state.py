from typing import TypedDict

from app.cv import CVProfile
from app.matching import MatchResult, Requirement


class PipelineState(TypedDict, total=False):
    cv_text: str
    jd_text: str
    company: str
    role: str
    company_url: str
    cv_profile: CVProfile
    requirements: list[Requirement]
    research: dict[str, object]
    provider: str
    results: list[MatchResult]
    score: int
    coverage: float
    band: str
    outreach: str
    bullets: list[str]
    judge: str
    retrieval: str
    note: str
    needs_review: bool
    iterations: int
