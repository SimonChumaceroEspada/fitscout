from app.matching import MatchResult


def _clean(text: str) -> str:
    return text.replace("\u2014", "-").replace("\u2013", "-")


def band_label(score: int) -> str:
    if score >= 7:
        return "Strong fit"
    if score >= 4:
        return "Worth a stretch"
    return "Not a fit"


def build_outreach(company: str, results: list[MatchResult]) -> str:
    covered = [
        result.text for result in results if result.status == "covered"
    ][:2]
    greeting = f"Hi {company} team," if company else "Hi,"
    if not covered:
        return _clean(
            f"{greeting} I would like to be considered for this role. "
            "I would love to help with this work."
        )
    proof = " and ".join(covered)
    return _clean(
        f"{greeting} I can show proof for {proof}. "
        "I would love to help with this work."
    )


def build_bullets(results: list[MatchResult]) -> list[str]:
    covered = [
        result for result in results if result.status == "covered"
    ]
    partial = [
        result for result in results if result.status == "partial"
    ]
    bullets = [
        f"Lead with {result.text}." for result in covered[:2]
    ]
    bullets += [
        f"Add a proof line for {result.text} before you apply."
        for result in partial[:1]
    ]
    if len(bullets) < 2:
        bullets += [
            f"Call out {result.text}." for result in covered[2:4]
        ]
    if not bullets:
        return [
            "Add proof for the core requirements before you apply."
        ]
    return [_clean(bullet) for bullet in bullets[:3]]
