import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from pypdf import PdfReader

from app.matching import Requirement, cv_lines, match_requirement, score_results

GROUPS = {
    "niuro": {
        "3+ years shipping production web apps": [
            ["production"],
            ["web app", "web application", "web applications"],
        ],
        "Solid backend skills": [
            ["backend", "NestJS", "Node.js", "PostgreSQL", "RESTful APIs"],
        ],
        "Hands-on AI features (LLMs or computer vision)": [
            ["LLM", "computer vision", "RAG"],
        ],
        "Web app performance (latency, reliability, observability)": [
            ["performance", "latency", "reliability", "observability"],
            ["web app", "web application", "web applications"],
        ],
        "Evaluation/testing practices": [
            ["evals", "golden set", "LLM-as-judge", "testing"],
        ],
    },
    "crostai": {
        "Deploy and maintain apps in dev/staging/production": [
            ["deploy", "deployed", "deploying", "deployment"],
            ["production", "staging", "development"],
        ],
        "CI/CD pipelines and rollback": [
            ["CI/CD", "pipeline", "rollback"],
        ],
        "Containers, networking, DNS, SSL, secrets": [
            ["Docker", "container", "containers"],
            ["networking"],
            ["DNS"],
            ["SSL"],
            ["secrets"],
        ],
        "Monitoring, logging, alerts, backups": [
            ["monitoring"],
            ["logging"],
            ["alerts"],
            ["backups"],
        ],
        "Linux servers and self-hosted services": [
            ["Linux"],
            ["server", "servers", "self-hosted"],
        ],
    },
    "accounting": {
        "Financial reporting and IFRS": [
            ["IFRS", "financial reporting"],
        ],
        "CPA certification": [
            ["CPA"],
        ],
        "Monthly close and tax compliance": [
            ["monthly close", "tax compliance"],
        ],
        "Advanced Excel and ERP": [
            ["advanced Excel", "ERP"],
        ],
        "Lead a team of accountants": [
            ["accountants"],
        ],
    },
    "clearpoint": {
        "Full stack product work, frontend and backend": [
            ["full stack", "full-stack", "fullstack"],
            ["frontend"],
            ["backend"],
        ],
        "JavaScript/TypeScript with React and SQL": [
            ["TypeScript", "JavaScript"],
            ["React"],
            ["PostgreSQL", "SQL"],
        ],
        "REST APIs and integrations": [
            ["REST", "RESTful"],
            ["API", "APIs"],
        ],
        "Git and code practices": [
            ["Git"],
        ],
        "Integrate AI in the product (LLM APIs)": [
            ["AI", "LLM"],
            ["RAG"],
        ],
        "Vector databases and RAG": [
            ["Qdrant", "vector"],
            ["RAG"],
        ],
        "Python for AI or automation": [
            ["Python"],
        ],
        "Backend as a service (Supabase/Firebase)": [
            ["Supabase", "Firebase"],
            ["PostgreSQL", "database"],
        ],
    },
    "dualentry": {
        "Backend, API and cloud foundations": [
            ["backend", "FastAPI"],
            ["API", "RESTful"],
            ["cloud", "Docker", "Render", "Vercel"],
        ],
        "Production AI systems with real users": [
            ["production"],
            ["AI", "LLM", "computer vision"],
        ],
        "Production LLM applications (RAG)": [
            ["LLM", "vLLM", "Qwen3.6-35B"],
            ["RAG", "Hybrid retrieval", "retrieval-augmented generation"],
        ],
        "Python and full stack": [
            ["Python"],
            ["full-stack", "full stack", "fullstack"],
        ],
        "Evaluation frameworks": [
            ["Evals", "evaluation", "golden sets"],
        ],
        "AI features end to end": [
            ["RAG"],
            ["production", "infrastructure", "Docker"],
        ],
    },
}


def extract(path: Path) -> str:
    reader = PdfReader(str(path))
    return "\n".join((page.extract_text() or "") for page in reader.pages)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--cv", required=True)
    parser.add_argument("--set", choices=GROUPS.keys(), required=True)
    parser.add_argument("--window", type=int, default=5)
    args = parser.parse_args()

    lines = cv_lines(extract(Path(args.cv)))
    results = []
    print(f"Exact window baseline | window={args.window} lines | CV: {args.cv}")
    for req_text, groups in GROUPS[args.set].items():
        result = match_requirement(
            lines,
            Requirement(text=req_text, groups=groups),
            window=args.window,
        )
        results.append(result)
        if result.status == "covered":
            print(f"COVERED  {req_text}")
            print(f"         evidence: {result.evidence}")
        elif result.status == "partial":
            print(f"PARTIAL  {req_text}")
            print("         words found, but not in the same context window")
        else:
            print(f"GAP      {req_text}")
            print(f"         missing: {result.missing}")

    covered = sum(1 for result in results if result.status == "covered")
    partial = sum(1 for result in results if result.status == "partial")
    total = len(results)
    print(
        f"\nCoverage: {covered}/{total} = {covered / total:.2f}"
        f" | partial: {partial} | score: {score_results(results)}/10"
    )


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
