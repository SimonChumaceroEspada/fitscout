import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from pypdf import PdfReader

from app.matching import coverage, match_requirements, score_results
from app.parser import parse_jd


def extract(path: Path) -> str:
    reader = PdfReader(str(path))
    return "\n".join((page.extract_text() or "") for page in reader.pages)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--cv", required=True)
    parser.add_argument("--jd", required=True)
    parser.add_argument("--window", type=int, default=5)
    args = parser.parse_args()

    cv_text = extract(Path(args.cv))
    jd_text = extract(Path(args.jd))
    requirements, provider = parse_jd(jd_text, cv_text)
    results = match_requirements(cv_text, requirements, window=args.window)
    print(
        f"Parser: {provider} | requirements: {len(requirements)}"
        f" | window: {args.window}"
    )
    for result in results:
        print(f"{result.status.upper():9} {result.text}")
        if result.evidence:
            print(f"          evidence: {result.evidence[:200]}")
        if result.missing:
            print(f"          missing: {result.missing}")
    if results:
        print(
            f"\nCoverage: {coverage(results):.2f}"
            f" | score: {score_results(results)}/10"
        )
    else:
        print("\nCoverage: 0.00 | score: 0/10")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
