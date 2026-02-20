"""
FastAPI backend for AutoCode: topic/difficulty/quantity problem generation with progress.
"""

import threading
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from .problem_gen import (
    generate_problem_from_topic_one_call,
    get_unique_problem_dir,
    write_generated_problem,
)
from .topics import DIFFICULTIES, TOPIC_OPTIONS

# In-memory job store: job_id -> { status, log[], completeness, result[] }
jobs: Dict[str, Dict[str, Any]] = {}

app = FastAPI(title="AutoCode API")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])


class GenerateRequest(BaseModel):
    topic: str
    difficulty: str  # easy, medium, hard
    quantity: int  # number of problems to generate


class JobStatus(BaseModel):
    job_id: str
    status: str  # pending, running, completed, failed
    log: List[str]
    completeness: float  # 0.0 - 1.0
    quantity_requested: int
    quantity_generated: int = 0
    results: Optional[List[Dict[str, Any]]] = None


def run_job(job_id: str, topic: str, difficulty: str, quantity: int) -> None:
    """Background logic: generate `quantity` problems, update job log and completeness."""
    job = jobs[job_id]
    job["status"] = "running"
    job["log"] = []
    job["results"] = []
    out_base = Path(__file__).resolve().parent.parent / "generated"
    out_base.mkdir(parents=True, exist_ok=True)

    def make_progress_callback(problem_idx: int, total: int):
        def progress_callback(msg: str, pct: float):
            job["log"].append(f"Problem {problem_idx}/{total}: {msg}")
            base_per_problem = 1.0 / total if total else 1.0
            problem_done = len(job["results"])
            job["completeness"] = min(1.0, problem_done * base_per_problem + pct * base_per_problem)
        return progress_callback

    generated = 0
    results_to_write: List[tuple] = []  # (result, problem_dir) — write only after job completes to avoid triggering reload
    results_to_write_failed: List[tuple] = []  # failed dual-verification → store in ai_resilient_problems
    used_slugs: set = set()
    failed_base = Path(__file__).resolve().parent.parent / "ai_resilient_problems"
    used_slugs_failed: set = set()
    for i in range(quantity):
        job["log"].append(f"——— Problem {i + 1}/{quantity} ———")
        job["log"].append(f"Problem {i + 1}/{quantity}: Starting generation (topic + difficulty → one API call)...")
        try:
            result = generate_problem_from_topic_one_call(
                topic=topic,
                difficulty=difficulty,
                progress_callback=make_progress_callback(i + 1, quantity),
                do_translate=True,
            )
            if result and result.accepted:
                generated += 1
                job["log"].append(f"Problem {i + 1}/{quantity}: Passed dual-verification; will be written to generated/.")
                problem_dir, used_slugs = get_unique_problem_dir(out_base, result.problem_title or "problem", used_slugs)
                job["results"].append({
                    "statement": result.statement,
                    "input_format": result.input_format,
                    "output_format": result.output_format,
                    "constraints": result.constraints,
                    "sample_explanation": result.sample_explanation,
                    "test_cases_count": len(result.test_cases),
                    "solutions_by_lang": list(result.solutions_by_lang.keys()) if result.solutions_by_lang else ["cpp"],
                    "problem_title": result.problem_title or "problem",
                })
                results_to_write.append((result, problem_dir))
            elif result:
                # Store failed dual-verification in separate folder (AI resilient problems)
                problem_dir_failed, used_slugs_failed = get_unique_problem_dir(
                    failed_base, result.problem_title or "problem", used_slugs_failed
                )
                results_to_write_failed.append((result, problem_dir_failed))
                job["log"].append(f"Problem {i + 1}/{quantity}: Failed dual-verification (stored in ai_resilient_problems).")
            else:
                job["log"].append(f"Problem {i + 1}/{quantity}: Failed (no valid problem generated).")
        except Exception as e:
            job["log"].append(f"Problem {i + 1}/{quantity}: Error — {e!s}")
        job["quantity_generated"] = generated
        job["completeness"] = (i + 1) / quantity if quantity else 1.0

    job["status"] = "completed"
    job["completeness"] = 1.0
    job["output_dirs"] = []

    # Write all problem files only after job completes (avoids triggering uvicorn --reload mid-job)
    failed_base.mkdir(parents=True, exist_ok=True)
    for result, problem_dir in results_to_write:
        write_generated_problem(result, problem_dir)
        job["output_dirs"].append(str(problem_dir))
    for result, problem_dir in results_to_write_failed:
        write_generated_problem(result, problem_dir, update_master_sheet=False)


@app.get("/api")
def api_info():
    return {"message": "AutoCode API. Use /api/topics, /api/generate, /api/jobs/{id}"}


@app.get("/api/topics")
def get_topics():
    """Return topic dropdown structure and difficulties."""
    return {"topics": TOPIC_OPTIONS, "difficulties": DIFFICULTIES}


@app.post("/api/generate", response_model=JobStatus)
def start_generate(req: GenerateRequest):
    """Start async problem generation; returns job_id. Poll GET /api/jobs/{job_id} for progress."""
    if req.quantity < 1 or req.quantity > 10:
        raise HTTPException(400, "quantity must be 1-10")
    job_id = str(uuid.uuid4())
    jobs[job_id] = {
        "job_id": job_id,
        "status": "pending",
        "log": ["Queued..."],
        "completeness": 0.0,
        "quantity_requested": req.quantity,
        "quantity_generated": 0,
        "results": None,
        "output_dirs": [],
    }

    def run():
        try:
            run_job(job_id, req.topic, req.difficulty, req.quantity)
        except Exception as e:
            jobs[job_id]["status"] = "failed"
            jobs[job_id]["log"].append(f"Job failed: {e!s}")

    thread = threading.Thread(target=run)
    thread.daemon = True
    thread.start()
    return JobStatus(**jobs[job_id])


@app.get("/api/jobs/{job_id}", response_model=JobStatus)
def get_job(job_id: str):
    """Get job status, log, completeness, and results."""
    if job_id not in jobs:
        raise HTTPException(404, "Job not found")
    j = jobs[job_id]
    return JobStatus(
        job_id=j["job_id"],
        status=j["status"],
        log=j["log"],
        completeness=j["completeness"],
        quantity_requested=j["quantity_requested"],
        quantity_generated=j.get("quantity_generated", 0),
        results=j.get("results"),
    )


@app.get("/api/jobs/{job_id}/download")
def download_job(job_id: str):
    """Return paths to generated problem folders (one per question, named by question title)."""
    if job_id not in jobs:
        raise HTTPException(404, "Job not found")
    j = jobs[job_id]
    output_dirs = j.get("output_dirs") or []
    if not output_dirs:
        raise HTTPException(404, "Generated files not found")
    return {"paths": output_dirs, "message": "Each path is a folder (question name) containing statement.md, tests.zip, reference.*, etc."}


# Serve frontend last so /api routes take precedence
_frontend_dir = Path(__file__).resolve().parent.parent / "frontend"
if _frontend_dir.exists():
    app.mount("/", StaticFiles(directory=str(_frontend_dir), html=True), name="frontend")
