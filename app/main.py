import logging
import os
import threading
import time
from collections.abc import Callable
from dataclasses import asdict
from pathlib import Path
from uuid import uuid4

from fastapi import (
    Depends,
    FastAPI,
    File,
    Form,
    HTTPException,
    Request,
    Response,
    UploadFile,
    status,
)
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, field_validator

from app import llm
from app.config import load_env
from app.cv import extract_pdf_text, parse_cv
from app.db import check_db
from app.feed import load_feed
from app.finder import search_jobs
from app.judge import judge_results
from app.limits import limiter
from app.matching import coverage, match_requirements, score_results
from app.parser import parse_jd
from app.report import band_label, build_bullets, build_outreach
from app.retrieval import CVRetriever
from app.state import PipelineState

load_env()

logger = logging.getLogger(__name__)

BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"

MAX_CV_BYTES = 5 * 1024 * 1024
MAX_CV_CHARS = 30000
MAX_JD_CHARS = 60000
JOB_TTL_SECONDS = 3600

JOBS: dict[str, dict] = {}
JOBS_LOCK = threading.Lock()

app = FastAPI(title="FitScout API", version="0.2.0")


class AnalyzeRequest(BaseModel):
    cv_text: str = Field(min_length=1, max_length=MAX_CV_CHARS)
    jd_text: str = Field(min_length=1, max_length=MAX_JD_CHARS)
    company: str = Field(default="", max_length=200)
    role: str = Field(default="", max_length=200)

    @field_validator("cv_text", "jd_text")
    @classmethod
    def not_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("text must not be blank")
        return value


class RequirementResult(BaseModel):
    text: str
    status: str
    evidence: str | None = None
    missing: list[list[str]] = Field(default_factory=list)


class AnalyzeResponse(BaseModel):
    score: int
    coverage: float
    band: str
    company: str = ""
    role: str = ""
    provider: str
    scorer: str = "exact-word-boundary"
    judge: str = "off"
    retrieval: str = "all-lines"
    cv_skills: list[str] = Field(default_factory=list)
    cv_years: list[str] = Field(default_factory=list)
    outreach: str = ""
    bullets: list[str] = Field(default_factory=list)
    requirements: list[RequirementResult]
    note: str


def db_ok() -> bool:
    return check_db()


def judge_enabled() -> bool:
    return os.getenv("JUDGE_PARTIALS", "").strip().lower() in {
        "1",
        "true",
        "yes",
    }


def use_embeddings() -> bool:
    value = os.getenv("USE_EMBEDDINGS", "1").strip().lower()
    return value not in {"0", "false", "no"}


def _trust_proxy() -> bool:
    value = os.getenv("TRUST_PROXY", "0").strip().lower()
    return value in {"1", "true", "yes"}


def client_key(request: Request) -> str:
    """Client IP. Behind Caddy, trust the first X-Forwarded-For value."""
    if _trust_proxy():
        forwarded = request.headers.get("x-forwarded-for", "")
        if forwarded:
            return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


def limited(request: Request) -> None:
    if not limiter.allow(client_key(request)):
        raise HTTPException(
            status_code=429,
            detail="Too many requests. Wait a minute and try again.",
            headers={"Retry-After": "60"},
        )


def _response(state: PipelineState) -> AnalyzeResponse:
    return AnalyzeResponse(
        score=state["score"],
        coverage=round(state["coverage"], 2),
        band=state["band"],
        company=state["company"],
        role=state["role"],
        provider=state["provider"],
        judge=state["judge"],
        retrieval=state["retrieval"],
        cv_skills=state["cv_profile"].skills,
        cv_years=state["cv_profile"].years,
        outreach=state["outreach"],
        bullets=state["bullets"],
        requirements=[
            RequirementResult(
                text=result.text,
                status=result.status,
                evidence=result.evidence,
                missing=result.missing,
            )
            for result in state["results"]
        ],
        note=state["note"],
    )


def build_analysis(
    cv_text: str,
    jd_text: str,
    company: str = "",
    role: str = "",
    progress: Callable[[str, str, str], None] | None = None,
) -> AnalyzeResponse:
    state: PipelineState = {
        "cv_text": cv_text,
        "jd_text": jd_text,
        "company": company.strip(),
        "role": role.strip(),
    }
    state["cv_profile"] = parse_cv(state["cv_text"])
    if progress:
        progress("parse", "active", "Parsing the job description")
    state["requirements"], state["provider"] = parse_jd(
        state["jd_text"], state["cv_text"]
    )
    if progress:
        progress(
            "parse",
            "done",
            f"{len(state['requirements'])} requirements found",
        )
    state["retrieval"] = "all-lines"
    state["judge"] = "off"
    if not state["requirements"]:
        state["results"] = []
        state["score"] = 0
        state["coverage"] = 0.0
        state["band"] = "Not a fit"
        state["outreach"] = ""
        state["bullets"] = []
        state["note"] = "No requirements found in the job description."
        return _response(state)

    if progress:
        progress("match", "active", "Checking CV lines for exact proof")
    retriever = None
    if use_embeddings():
        try:
            retriever = CVRetriever(state["cv_text"])
            state["retrieval"] = "embeddings"
        except Exception:
            retriever = None
    state["results"] = match_requirements(
        state["cv_text"], state["requirements"], retriever=retriever
    )
    state["score"] = score_results(state["results"])
    state["coverage"] = coverage(state["results"])
    covered = sum(
        1 for result in state["results"] if result.status == "covered"
    )
    if progress:
        progress(
            "match",
            "done",
            f"{state['score']}/10, {covered} of {len(state['results'])} covered",
        )
        progress("report", "active", "Building the outreach and the report")
    api_key = os.getenv("GROQ_API_KEY", "").strip()
    if judge_enabled() and api_key:
        model = (
            os.getenv("GROQ_MODEL", llm.DEFAULT_MODEL).strip()
            or llm.DEFAULT_MODEL
        )
        fallback_model = os.getenv(
            "GROQ_FALLBACK_MODEL", "openai/gpt-oss-20b"
        ).strip()
        state["results"] = judge_results(
            state["results"], api_key, model, fallback_model
        )
        state["score"] = score_results(state["results"])
        state["coverage"] = coverage(state["results"])
        state["judge"] = f"groq:{model}"
    state["band"] = band_label(state["score"])
    state["outreach"] = build_outreach(
        state["company"], state["results"]
    )
    state["bullets"] = build_bullets(state["results"])
    state["note"] = "Scored with exact word-boundary checks."
    if state["provider"] == "offline":
        if api_key:
            state["note"] = (
                "Groq unavailable or rate limited. Using offline parser."
            )
        else:
            state["note"] = (
                "Offline heuristic parser. Add GROQ_API_KEY for better "
                "requirement extraction."
            )
    if progress:
        progress("report", "done", "Report ready")
    return _response(state)


def initial_steps() -> list[dict[str, str]]:
    return [
        {
            "key": "upload",
            "label": "Upload CV",
            "status": "done",
            "detail": "CV received",
        },
        {
            "key": "parse",
            "label": "Parse",
            "status": "pending",
            "detail": "Waiting",
        },
        {
            "key": "match",
            "label": "Match",
            "status": "pending",
            "detail": "Waiting",
        },
        {
            "key": "report",
            "label": "Report",
            "status": "pending",
            "detail": "Waiting",
        },
        {
            "key": "done",
            "label": "Done",
            "status": "pending",
            "detail": "Waiting",
        },
    ]


def _prune_jobs() -> None:
    cutoff = time.time() - JOB_TTL_SECONDS
    with JOBS_LOCK:
        expired = [
            job_id
            for job_id, job in JOBS.items()
            if job["started"] < cutoff
        ]
        for job_id in expired:
            JOBS.pop(job_id, None)


def _set_step(
    job_id: str, key: str, step_status: str, detail: str
) -> None:
    with JOBS_LOCK:
        job = JOBS.get(job_id)
        if job is None:
            return
        for step in job["steps"]:
            if step["key"] == key:
                step["status"] = step_status
                step["detail"] = detail
        job["status"] = "running"


def run_job(
    job_id: str,
    cv_text: str,
    jd_text: str,
    company: str,
    role: str,
) -> None:
    def progress(key: str, step_status: str, detail: str) -> None:
        _set_step(job_id, key, step_status, detail)

    try:
        result = build_analysis(
            cv_text, jd_text, company, role, progress
        )
        with JOBS_LOCK:
            job = JOBS.get(job_id)
            if job is None:
                return
            for step in job["steps"]:
                step["status"] = "done"
                if step["key"] == "done":
                    step["detail"] = "Report ready"
            job["result"] = result.model_dump()
            job["status"] = "done"
    except Exception:
        logger.exception("analysis job failed")
        with JOBS_LOCK:
            job = JOBS.get(job_id)
            if job is None:
                return
            job["status"] = "error"
            job["error"] = "The analysis stopped. Try again."
            for step in job["steps"]:
                if step["status"] == "active":
                    step["status"] = "error"
                    step["detail"] = "Stopped."


@app.get("/health")
def health(response: Response, db: bool = Depends(db_ok)) -> dict[str, str]:
    if not db:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
        return {"status": "degraded", "db": "down"}
    return {"status": "ok", "db": "ok"}


@app.post("/analyze", response_model=AnalyzeResponse)
def analyze(
    payload: AnalyzeRequest, _rate: None = Depends(limited)
) -> AnalyzeResponse:
    return build_analysis(
        payload.cv_text,
        payload.jd_text,
        payload.company,
        payload.role,
    )


@app.post("/analyze/jobs")
async def create_job(
    cv_text: str = Form(""),
    jd_text: str = Form(""),
    company: str = Form(""),
    role: str = Form(""),
    cv_file: UploadFile | None = File(None),
    _rate: None = Depends(limited),
) -> dict[str, str]:
    jd = jd_text.strip()
    if not jd:
        raise HTTPException(400, "Paste a job description.")
    if len(jd) > MAX_JD_CHARS:
        raise HTTPException(400, "That job description is too long.")
    cv = cv_text.strip()
    if cv_file is not None and cv_file.filename:
        data = await cv_file.read()
        if len(data) > MAX_CV_BYTES:
            raise HTTPException(400, "That PDF is larger than 5 MB.")
        try:
            cv = extract_pdf_text(data)
        except ValueError as exc:
            raise HTTPException(400, str(exc)) from exc
    if not cv:
        raise HTTPException(400, "Add your CV as a PDF or paste the text.")
    if len(cv) > MAX_CV_CHARS:
        raise HTTPException(400, "That CV is too long for this demo.")
    _prune_jobs()
    job_id = uuid4().hex
    with JOBS_LOCK:
        JOBS[job_id] = {
            "status": "running",
            "steps": initial_steps(),
            "result": None,
            "error": None,
            "started": time.time(),
        }
    threading.Thread(
        target=run_job,
        args=(job_id, cv, jd, company.strip()[:200], role.strip()[:200]),
        daemon=True,
    ).start()
    return {"job_id": job_id}


@app.get("/analyze/jobs/{job_id}")
def get_job(job_id: str) -> dict:
    with JOBS_LOCK:
        job = JOBS.get(job_id)
        if job is None:
            raise HTTPException(404, "That analysis expired.")
        return {
            "status": job["status"],
            "steps": [dict(step) for step in job["steps"]],
            "result": job["result"],
            "error": job["error"],
        }


@app.get("/feed")
def feed() -> dict:
    return asdict(load_feed())


@app.post("/finder/jobs")
def finder_jobs(
    cv_text: str = Form(""),
    country: str = Form("BO"),
    worldwide: bool = Form(True),
    max_results: int = Form(30),
    cv_file: UploadFile | None = File(None),
    _rate: None = Depends(limited),
) -> dict:
    cv = cv_text.strip()
    if cv_file is not None and cv_file.filename:
        data = cv_file.file.read()
        if len(data) > MAX_CV_BYTES:
            raise HTTPException(400, "That PDF is larger than 5 MB.")
        try:
            cv = extract_pdf_text(data)
        except ValueError as exc:
            raise HTTPException(400, str(exc)) from exc
    if not cv:
        raise HTTPException(400, "Add your CV as a PDF or paste the text.")
    if len(cv) > MAX_CV_CHARS:
        raise HTTPException(400, "That CV is too long for this demo.")
    code = (country or "BO").strip().upper()
    if len(code) != 2:
        code = "BO"
    result = search_jobs(
        cv,
        country=code,
        worldwide=worldwide,
        max_results=max_results,
    )
    return asdict(result)


@app.get("/", include_in_schema=False)
def index() -> FileResponse:
    return FileResponse(
        STATIC_DIR / "index.html",
        media_type="text/html",
        headers={
            "Cache-Control": "no-cache, no-store, must-revalidate"
        },
    )


app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
