from dataclasses import dataclass
from io import BytesIO
import re

from pypdf import PdfReader

from app.matching import term_matches

SKILL_LEXICON = (
    "RAG",
    "Hybrid retrieval",
    "LLM reranking",
    "Evals",
    "Golden sets",
    "LLM-as-judge",
    "vLLM",
    "Local LLM deployment",
    "NVIDIA DGX Spark",
    "Computer Vision",
    "Object detection",
    "Claude Code",
    "OpenCode",
    "Vue.js",
    "React",
    "Next.js",
    "TypeScript",
    "JavaScript",
    "PrimeVue",
    "HTML5",
    "CSS3",
    "Python",
    "FastAPI",
    "Flask",
    "Django",
    "Node.js",
    "NestJS",
    "PostgreSQL",
    "Qdrant",
    "Redis",
    "RESTful APIs",
    "GraphQL",
    "gRPC",
    ".NET 8",
    "Docker",
    "Kubernetes",
    "Terraform",
    "CI/CD",
    "Linux",
    "Git",
    "GitHub",
    "GitLab",
    "Render",
    "Vercel",
    "Supabase",
    "Swagger",
    "Jira",
    "Scrum",
    "Agile",
    "BM25",
    "RRF",
    "AI",
    "LLM",
    "SQL",
    "AWS",
    "GCP",
    "Azure",
    "Pandas",
    "NumPy",
    "PyTorch",
    "TensorFlow",
    "scikit-learn",
)

YEAR_RANGE = re.compile(r"\b(20\d{2})\s*-\s*(20\d{2})\b")
YEAR = re.compile(r"\b(20\d{2})\b")
EXPERIENCE = re.compile(r"\b\d+\+?\s*(?:years?|yrs?)\b", re.IGNORECASE)


@dataclass
class CVProfile:
    skills: list[str]
    years: list[str]


def _clean(text: str) -> str:
    return text.replace("\u2014", "-").replace("\u2013", "-")


def _parse_years(text: str) -> list[str]:
    ranges = [
        f"{start} - {end}" for start, end in YEAR_RANGE.findall(text)
    ]
    experience = [match.group(0) for match in EXPERIENCE.finditer(text)]
    singles = [
        year
        for year in YEAR.findall(text)
        if not any(year in item for item in ranges)
    ]
    return list(dict.fromkeys(experience + ranges + singles))


def parse_cv(cv_text: str) -> CVProfile:
    text = _clean(cv_text)
    skills = [
        skill for skill in SKILL_LEXICON if term_matches(text, skill)
    ]
    return CVProfile(skills=skills, years=_parse_years(text))


def extract_pdf_text(data: bytes) -> str:
    try:
        reader = PdfReader(BytesIO(data))
        text = "\n".join(
            (page.extract_text() or "") for page in reader.pages
        )
    except Exception as exc:
        raise ValueError(
            "Could not read that PDF. Paste the CV text instead."
        ) from exc
    if not text.strip():
        raise ValueError(
            "That PDF has no readable text. Paste the CV text instead."
        )
    return text
