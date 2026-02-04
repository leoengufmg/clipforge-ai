from __future__ import annotations

from typing import List, Optional
from pydantic import BaseModel, Field


class JobRequestSchema(BaseModel):
    video_url: str = Field(..., description="Public URL or local path")
    max_clips: int = Field(3, ge=1, le=10)
    min_duration: float = Field(15.0, ge=5.0, le=60.0)
    max_duration: float = Field(60.0, ge=10.0, le=120.0)


class StorySchema(BaseModel):
    hook: str
    caption: str
    hashtags: List[str]
    title: str


class ClipSchema(BaseModel):
    clip_id: str
    video_path: str
    story: StorySchema
    metadata: dict


class JobStatusSchema(BaseModel):
    job_id: str
    status: str
    outputs: List[ClipSchema] = []
    errors: List[str] = []
