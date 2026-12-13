from app.matching import MatchResult
from app.report import band_label, build_bullets, build_outreach


def covered(text: str, evidence: str) -> MatchResult:
    return MatchResult(text=text, status="covered", evidence=evidence)


def test_band_label():
    assert band_label(8) == "Strong fit"
    assert band_label(5) == "Worth a stretch"
    assert band_label(2) == "Not a fit"


def test_outreach_uses_company_and_covered_requirements():
    results = [
        covered("Shipping production web apps", "Shipped a web app."),
        covered("Solid backend skills", "NestJS."),
    ]
    outreach = build_outreach("Niuro", results)
    assert outreach.startswith("Hi Niuro team,")
    assert "Shipping production web apps" in outreach
    assert outreach.count(".") == 2
    assert "\u2014" not in outreach


def test_outreach_without_company():
    outreach = build_outreach("", [covered("Python", "Python.")])
    assert outreach.startswith("Hi, I can show proof for Python.")
    assert "\u2014" not in outreach


def test_outreach_removes_em_dash():
    outreach = build_outreach(
        "A\u2014B", [covered("C\u2014D", "e")]
    )
    assert "\u2014" not in outreach
    assert "A-B" in outreach
    assert "C-D" in outreach


def test_bullets_cover_lead_and_review():
    results = [
        covered("One", "a"),
        covered("Two", "b"),
        MatchResult(text="Three", status="partial", evidence="c"),
        covered("Four", "d"),
    ]
    bullets = build_bullets(results)
    assert bullets[0] == "Lead with One."
    assert bullets[1] == "Lead with Two."
    assert bullets[2].startswith("Add a proof line for Three")
    assert len(bullets) == 3


def test_bullets_when_nothing_is_covered():
    results = [MatchResult(text="One", status="gap")]
    assert build_bullets(results) == [
        "Add proof for the core requirements before you apply."
    ]
