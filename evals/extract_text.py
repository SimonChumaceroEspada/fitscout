import argparse
import sys
from pathlib import Path

from pypdf import PdfReader


def extract(path: Path) -> str:
    reader = PdfReader(str(path))
    return "\n".join((page.extract_text() or "") for page in reader.pages)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("paths", nargs="+")
    parser.add_argument("--limit", type=int, default=0)
    args = parser.parse_args()
    for raw in args.paths:
        path = Path(raw)
        text = extract(path)
        print(f"===== {path} ({len(text)} chars) =====")
        print(text[: args.limit] if args.limit else text)
        print()


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
