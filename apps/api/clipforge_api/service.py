from __future__ import annotations

import uuid
from fastapi import BackgroundTasks

from packages.agents import OrchestratorAgent
from packages.core.models import JobRequest, ClipOutput
from packages.core.storage import save_job, load_job


orchestrator = OrchestratorAgent()


def submit_job(payload, background_tasks: BackgroundTasks):
    job_id = uuid.uuid4().hex
    job = {"job_id": job_id, "status": "queued", "outputs": [], "errors": []}
    save_job(job_id, job)
    background_tasks.add_task(_run_job, job_id, payload)
    return job


def _run_job(job_id: str, payload) -> None:
    try:
        save_job(job_id, {"job_id": job_id, "status": "running", "outputs": [], "errors": []})
        request = JobRequest(**payload.dict())
        state = orchestrator.run(request)
        outputs = state.get("validated_outputs") or state.get("outputs") or []
        errors = []
        if state.get("rejections"):
            errors.append(f"Rejected clips: {state['rejections']}")
        job = {
            "job_id": job_id,
            "status": "completed" if outputs else "failed",
            "outputs": [serialize_output(o) for o in outputs],
            "errors": errors,
        }
        save_job(job_id, job)
    except Exception as exc:
        save_job(
            job_id,
            {"job_id": job_id, "status": "failed", "outputs": [], "errors": [str(exc)]},
        )


def get_job_status(job_id: str):
    return load_job(job_id)


def serialize_output(output: ClipOutput) -> dict:
    return {
        "clip_id": output.clip_id,
        "video_path": output.video_path,
        "story": {
            "hook": output.story.hook,
            "caption": output.story.caption,
            "hashtags": output.story.hashtags,
            "title": output.story.title,
        },
        "metadata": output.metadata,
    }
