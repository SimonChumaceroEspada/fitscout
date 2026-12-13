import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.matching import Requirement, match_requirements, score_results

GOLDEN_PATH = Path(__file__).resolve().parent / "golden.json"

BANDS = {
    "niuro": ("fit", 7, 10),
    "clearpoint": ("fit", 7, 10),
    "dualentry": ("fit", 7, 10),
    "crostai": ("stretch", 4, 6),
    "accounting": ("no-fit", 0, 3),
}

DEFAULT_CV = (
    "D:/Hermes/Job1/career-ops-nuevo/postulaciones/2026-11-01/sapling/"
    "cv-enviado.pdf"
)


def retriever_for(cv_text: str, use_embeddings: bool):
    if not use_embeddings:
        return None
    from app.retrieval import CVRetriever

    return CVRetriever(cv_text)


def run_real(args: argparse.Namespace) -> None:
    from evals.exact_window import GROUPS, extract

    cv_path = Path(args.cv)
    if not cv_path.exists():
        print(f"CV not found: {cv_path}")
        raise SystemExit(2)
    cv_text = extract(cv_path)
    retriever = retriever_for(cv_text, args.embeddings)
    mode = "embeddings" if retriever else "all-lines"
    failures = 0
    print(
        f"Real pairs | {len(BANDS)} pairs | window={args.window}"
        f" | retrieval={mode} | CV: {cv_path}"
    )
    for name, (band, low, high) in BANDS.items():
        requirements = [
            Requirement(text=req_text, groups=groups)
            for req_text, groups in GROUPS[name].items()
        ]
        results = match_requirements(
            cv_text,
            requirements,
            window=args.window,
            retriever=retriever,
        )
        score = score_results(results)
        covered = sum(
            1 for result in results if result.status == "covered"
        )
        partial = sum(
            1 for result in results if result.status == "partial"
        )
        ok = low <= score <= high
        if not ok:
            failures += 1
        print(
            f"{name:12} {score:2d}/10  covered={covered}/{len(results)}"
            f" partial={partial}  band={band:7} expected={low}-{high}"
            f"  {'PASS' if ok else 'FAIL'}"
        )
    if failures:
        print(f"\n{failures} real pair(s) failed.")
        raise SystemExit(1)
    print(f"\nAll {len(BANDS)} real pairs passed.")


def run_golden(args: argparse.Namespace) -> None:
    data = json.loads(GOLDEN_PATH.read_text(encoding="utf-8"))
    pairs = data["pairs"]
    cv_text = data["cv"]
    retriever = retriever_for(cv_text, args.embeddings)
    mode = "embeddings" if retriever else "all-lines"
    failures = 0
    print(
        f"Golden set | {len(pairs)} pairs | window={args.window}"
        f" | retrieval={mode} | {GOLDEN_PATH}"
    )
    for pair in pairs:
        requirements = [
            Requirement(text=req_text, groups=groups)
            for req_text, groups in pair["requirements"].items()
        ]
        results = match_requirements(
            cv_text,
            requirements,
            window=args.window,
            retriever=retriever,
        )
        score = score_results(results)
        covered = sum(
            1 for result in results if result.status == "covered"
        )
        partial = sum(
            1 for result in results if result.status == "partial"
        )
        low = int(pair["min_score"])
        high = int(pair["max_score"])
        ok = low <= score <= high
        if not ok:
            failures += 1
        print(
            f"{pair['name']:28} {score:2d}/10"
            f"  covered={covered}/{len(results)} partial={partial}"
            f"  expected={low}-{high} ({pair['expected_band']})"
            f"  {'PASS' if ok else 'FAIL'}"
        )
    if failures:
        print(f"\n{failures} golden pair(s) failed.")
        raise SystemExit(1)
    print(f"\nAll {len(pairs)} golden pairs passed.")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--real",
        action="store_true",
        help="Run the 5 real PDF pairs instead of the 20-pair golden set.",
    )
    parser.add_argument("--cv", default=DEFAULT_CV)
    parser.add_argument("--window", type=int, default=5)
    parser.add_argument("--embeddings", action="store_true")
    args = parser.parse_args()
    if args.real:
        run_real(args)
    else:
        run_golden(args)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
