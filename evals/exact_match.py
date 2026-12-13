import argparse
import re
import sys
from pathlib import Path

from pypdf import PdfReader

TERMS = {
    "niuro": {
        "3+ years shipping production web apps": ["production", "web app"],
        "Solid backend skills": ["backend", "NestJS", "Node.js", "PostgreSQL", "RESTful APIs"],
        "Hands-on AI features (LLMs or computer vision)": ["LLM", "computer vision", "RAG"],
        "Web app performance (latency, reliability, observability)": [
            "performance",
            "latency",
            "observability",
            "reliability",
        ],
        "Evaluation/testing practices": ["evals", "golden set", "LLM-as-judge", "testing"],
    },
    "crostai": {
        "Deploy and maintain apps in dev/staging/production": ["deploy", "staging", "production"],
        "CI/CD pipelines and rollback": ["CI/CD", "pipeline", "rollback"],
        "Containers, networking, DNS, SSL, secrets": ["Docker", "networking", "DNS", "SSL", "secrets"],
        "Monitoring, logging, alerts, backups": ["monitoring", "logging", "alerts", "backups"],
        "Linux servers and self-hosted services": ["Linux", "servers", "self-hosted"],
    },
    "accounting": {
        "Financial reporting and IFRS": ["IFRS", "financial reporting"],
        "CPA certification": ["CPA"],
        "Monthly close and tax compliance": ["monthly close", "tax compliance"],
        "Advanced Excel and ERP": ["advanced Excel", "ERP"],
        "Lead a team of accountants": ["accountants"],
    },
}


def extract(path: Path) -> str:
    reader = PdfReader(str(path))
    return "\n".join((page.extract_text() or "") for page in reader.pages)


def found_terms(text: str, terms: list[str]) -> list[str]:
    text_lower = text.lower()
    found = []
    for term in terms:
        pattern = r"\b" + re.escape(term.lower()) + r"\b"
        if re.search(pattern, text_lower):
            found.append(term)
    return found


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--cv", required=True)
    parser.add_argument("--set", choices=TERMS.keys(), required=True)
    args = parser.parse_args()

    cv_text = extract(Path(args.cv))
    total = 0
    covered = 0
    print(f"Exact word-boundary baseline | CV: {args.cv}")
    for req, terms in TERMS[args.set].items():
        total += 1
        found = found_terms(cv_text, terms)
        if found:
            covered += 1
        status = "COVERED" if found else "GAP"
        print(f"{status:8} {req}")
        print(f"         found: {', '.join(found) if found else '-'}")
    print(f"\nCoverage: {covered}/{total} = {covered / total:.2f}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
