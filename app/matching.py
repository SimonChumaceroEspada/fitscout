from dataclasses import dataclass, field
from typing import Protocol
import re


class Retriever(Protocol):
    def top_lines(self, requirement_text: str, k: int = 8) -> list[int]: ...


@dataclass
class Requirement:
    text: str
    groups: list[list[str]]
    must_have: bool = True


@dataclass
class MatchResult:
    text: str
    status: str
    evidence: str | None = None
    missing: list[list[str]] = field(default_factory=list)


def cv_lines(cv_text: str) -> list[str]:
    lines = []
    for raw in cv_text.splitlines():
        line = re.sub(r"^[\s\u2022\-\u2013\u2014]+", "", raw).strip()
        if len(line) >= 10:
            lines.append(line)
    return lines


def term_matches(text: str, term: str) -> bool:
    pattern = r"(?<![A-Za-z0-9])" + re.escape(term) + r"(?![A-Za-z0-9])"
    return re.search(pattern, text, flags=re.IGNORECASE) is not None


def group_found_anywhere(lines: list[str], group: list[str]) -> bool:
    return any(term_matches(line, term) for line in lines for term in group)


def window_matches(window: list[str], groups: list[list[str]]) -> bool:
    text = " ".join(window)
    return all(any(term_matches(text, term) for term in group) for group in groups)


def find_window(
    lines: list[str],
    groups: list[list[str]],
    size: int = 5,
    candidates: list[int] | None = None,
) -> list[str] | None:
    candidate_set = set(candidates) if candidates is not None else None
    for index in range(len(lines)):
        window = lines[index : index + size]
        if candidate_set is not None:
            window_indices = set(range(index, index + len(window)))
            if not candidate_set & window_indices:
                continue
        if window_matches(window, groups):
            return window
    return None


def best_window(
    lines: list[str], groups: list[list[str]], size: int = 5
) -> list[str] | None:
    best = None
    best_score = -1
    for index in range(len(lines)):
        window = lines[index : index + size]
        text = " ".join(window)
        score = sum(
            1
            for group in groups
            if any(term_matches(text, term) for term in group)
        )
        if score > best_score:
            best_score = score
            best = window
    return best


def match_requirement(
    lines: list[str],
    requirement: Requirement,
    window: int = 5,
    candidates: list[int] | None = None,
) -> MatchResult:
    evidence = find_window(
        lines, requirement.groups, window, candidates
    )
    if evidence:
        return MatchResult(
            text=requirement.text,
            status="covered",
            evidence=" ".join(evidence)[:300],
        )
    missing = [
        group
        for group in requirement.groups
        if not group_found_anywhere(lines, group)
    ]
    if missing:
        return MatchResult(text=requirement.text, status="gap", missing=missing)
    best = best_window(lines, requirement.groups, window)
    return MatchResult(
        text=requirement.text,
        status="partial",
        evidence=" ".join(best)[:300] if best else None,
    )


def match_requirements(
    cv_text: str,
    requirements: list[Requirement],
    window: int = 5,
    retriever: Retriever | None = None,
) -> list[MatchResult]:
    lines = cv_lines(cv_text)
    results = []
    for requirement in requirements:
        candidates = None
        if retriever is not None:
            candidate_set = set(
                retriever.top_lines(requirement.text, k=8)
            )
            for index, line in enumerate(lines):
                if any(
                    term_matches(line, term)
                    for group in requirement.groups
                    for term in group
                ):
                    candidate_set.add(index)
            candidates = sorted(candidate_set)
        results.append(
            match_requirement(lines, requirement, window, candidates)
        )
    return results


def coverage(results: list[MatchResult]) -> float:
    if not results:
        return 0.0
    covered = sum(1 for result in results if result.status == "covered")
    return covered / len(results)


def score_results(results: list[MatchResult]) -> int:
    return round(10 * coverage(results))
