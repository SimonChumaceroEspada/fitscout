from dataclasses import dataclass, field
import os
from pathlib import Path
import re


def _dirs() -> list[Path]:
    return [
        Path(
            os.getenv(
                "XRAY_DIR",
                "D:/Hermes/Job1/career-ops-nuevo/data",
            )
        ),
        Path(
            os.getenv(
                "XRAY_FUENTES_DIR",
                "D:/Hermes/Job1/career-ops-nuevo/fuentes",
            )
        ),
    ]


@dataclass
class FeedItem:
    title: str
    url: str
    source: str
    date: str = ""
    snippet: str = ""


@dataclass
class FeedResult:
    date: str = ""
    items: list[FeedItem] = field(default_factory=list)
    message: str = ""


def _source(line: str) -> str:
    if "ATS" in line:
        return "ATS"
    if "Hacker News" in line:
        return "HN"
    if "LinkedIn" in line:
        return "LinkedIn"
    return ""


def parse_markdown(text: str, date: str) -> list[FeedItem]:
    items: list[FeedItem] = []
    source = ""
    for raw in text.splitlines():
        line = raw.strip()
        if line.startswith("## "):
            source = _source(line)
            continue
        if not line.startswith("- ") or line.startswith("- [err"):
            continue
        body = line[2:].strip()
        if body.startswith("["):
            match = re.match(
                r"\[([^\]]+)\]\s+(\S+)\s+::\s*(.*)", body
            )
            if not match:
                continue
            item_date, url, snippet = match.groups()
            items.append(
                FeedItem(
                    title=(snippet[:80] or url).strip(),
                    url=url.strip(),
                    source=source or "HN",
                    date=item_date.strip(),
                    snippet=snippet.strip(),
                )
            )
            continue
        if " | " not in body:
            continue
        title, url = body.split(" | ", 1)
        title = title.strip().strip("*").strip()
        url = url.strip()
        if not url.startswith("http"):
            continue
        items.append(
            FeedItem(
                title=title or url,
                url=url,
                source=source or "Web",
                date=date,
            )
        )
    return items


def _latest_file(dirs: list[Path]) -> Path | None:
    files: list[Path] = []
    for directory in dirs:
        if directory.exists():
            files.extend(directory.glob("xray-auto-*.md"))
    if not files:
        return None
    return sorted(files)[-1]


def load_feed(dirs: list[Path] | None = None) -> FeedResult:
    path = _latest_file(_dirs() if dirs is None else dirs)
    if path is None:
        return FeedResult(message="hunter had no results today")
    text = path.read_text(encoding="utf-8", errors="replace")
    date = path.stem.replace("xray-auto-", "")
    items = parse_markdown(text, date)
    if not items:
        return FeedResult(
            date=date, message="hunter had no results today"
        )
    return FeedResult(date=date, items=items)
