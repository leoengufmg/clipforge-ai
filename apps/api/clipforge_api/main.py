from __future__ import annotations

from fastapi import FastAPI, BackgroundTasks, HTTPException

from .schemas import JobRequestSchema, JobStatusSchema
from .service import submit_job, get_job_status

app = FastAPI(title="ClipForge AI", version="0.1.0")


@app.post("/v1/jobs", response_model=JobStatusSchema)
async def create_job(payload: JobRequestSchema, background_tasks: BackgroundTasks):
    job = submit_job(payload, background_tasks)
    return job


@app.get("/v1/jobs/{job_id}", response_model=JobStatusSchema)
async def fetch_job(job_id: str):
    job = get_job_status(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return job
