from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Optional


@dataclass
class TranscriptSegment:
    start: float
    end: float
    text: str
    avg_logprob: Optional[float] = None
    no_speech_prob: Optional[float] = None


@dataclass
class ClipCandidate:
    start: float
    end: float
    score: float
    reason: str


@dataclass
class StoryPackage:
    hook: str
    caption: str
    hashtags: List[str]
    title: str


@dataclass
class ClipOutput:
    clip_id: str
    video_path: str
    story: StoryPackage
    metadata: dict = field(default_factory=dict)


@dataclass
class JobRequest:
    video_url: str
    max_clips: int = 3
    min_duration: float = 15.0
    max_duration: float = 60.0


@dataclass
class JobResult:
    job_id: str
    status: str
    outputs: List[ClipOutput] = field(default_factory=list)
    errors: List[str] = field(default_factory=list)
