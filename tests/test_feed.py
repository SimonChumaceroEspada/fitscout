from app.feed import load_feed, parse_markdown

MD = """# X-Ray Auto Hunt - 2026-01-01
## 1. ATS Directos (Ashby / Greenhouse / Lever / Workable)
- **AI Engineer** | https://example.com/ats
- [err q]: boom
## 2. Hacker News Who Is Hiring (Algolia API)
Thread: Who is hiring (id=1)
- [2026-01-01] https://news.ycombinator.com/item?id=1 :: We are hiring an AI engineer remote.
## 3. LinkedIn Posts (Founders & Recruiters)
- **Hiring: Full-Stack Developer** | https://linkedin.com/posts/1
"""


def test_parse_markdown():
    items = parse_markdown(MD, "2026-01-01")
    assert len(items) == 3
    assert items[0].title == "AI Engineer"
    assert items[0].url == "https://example.com/ats"
    assert items[0].source == "ATS"
    assert items[1].source == "HN"
    assert "AI engineer" in items[1].snippet
    assert items[2].source == "LinkedIn"


def test_load_feed_empty(tmp_path):
    result = load_feed([tmp_path])
    assert result.items == []
    assert result.message == "hunter had no results today"


def test_load_feed_latest(tmp_path):
    path = tmp_path / "xray-auto-2026-01-01.md"
    path.write_text(MD, encoding="utf-8")
    result = load_feed([tmp_path])
    assert result.date == "2026-01-01"
    assert len(result.items) == 3
    assert result.message == ""
