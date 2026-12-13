import argparse
import re
import sys
from pathlib import Path

import numpy as np
from fastembed import TextEmbedding
from pypdf import PdfReader

REQUIREMENTS = {
    "niuro": [
        "3+ years of experience shipping production web apps",
        "Solid backend skills",
        "Hands-on experience shipping AI features such as LLMs or computer vision",
        "Experience improving web app performance (latency, reliability, observability) in production",
        "Track record of shipping AI-enabled features with strong evaluation/testing practices",
    ],
    "crostai": [
        "Deploy and maintain client applications across development, staging, and production environments",
        "Build and improve CI/CD pipelines, deployment automation, and rollback procedures",
        "Manage containers, databases, networking, DNS, SSL certificates, secrets, and access controls",
        "Set up monitoring, logging, alerts, backups, and tested recovery procedures",
        "Maintain internal Linux servers, development environments, and self-hosted services",
    ],
    "accounting": [
        "5+ years of experience in financial reporting and IFRS",
        "CPA certification required",
        "Own monthly close and tax compliance",
        "Advanced Excel and ERP systems",
        "Lead a team of accountants",
    ],
}


def extract(path: Path) -> str:
    reader = PdfReader(str(path))
    return "\n".join((page.extract_text() or "") for page in reader.pages)


def cv_lines(text: str) -> list[str]:
    lines = []
    for raw in text.splitlines():
        line = re.sub(r"^[\s\u2022\-\u2013\u2014]+", "", raw).strip()
        if len(line) < 25 or len(line) > 300:
            continue
        if line.isupper():
            continue
        lines.append(line)
    return lines


def normalize(matrix: np.ndarray) -> np.ndarray:
    norms = np.linalg.norm(matrix, axis=1, keepdims=True)
    norms[norms == 0] = 1
    return matrix / norms


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--cv", required=True)
    parser.add_argument("--set", choices=REQUIREMENTS.keys(), required=True)
    parser.add_argument("--tau", type=float, default=0.55)
    args = parser.parse_args()

    cv_text = extract(Path(args.cv))
    lines = cv_lines(cv_text)
    reqs = REQUIREMENTS[args.set]

    model = TextEmbedding(model_name="BAAI/bge-small-en-v1.5")
    cv_vecs = normalize(np.array(list(model.embed(lines))))
    req_vecs = normalize(np.array(list(model.embed(reqs))))
    sims = req_vecs @ cv_vecs.T

    print(f"CV lines: {len(lines)} | Requirements: {len(reqs)} | Model: bge-small-en-v1.5")
    for i, req in enumerate(reqs):
        order = np.argsort(sims[i])[::-1][:3]
        print(f"\nREQ: {req}")
        for j in order:
            print(f"  {sims[i][j]:.3f}  {lines[j][:120]}")

    print(f"\nCoverage at tau:")
    for tau in (0.40, 0.45, 0.50, 0.55, 0.60, 0.65):
        covered = sum(1 for i in range(len(reqs)) if sims[i].max() >= tau)
        print(f"  tau {tau:.2f}: {covered}/{len(reqs)} = {covered / len(reqs):.2f}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
