from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

from ..core.config import RAW_DIR, WHISPER_MODEL, FFPROBE_BIN
from ..core.models import TranscriptSegment, ClipCandidate
from ..core.utils import safe_filename
from .base import BaseAgent


class LiveAnalyzerAgent(BaseAgent):
    def __init__(self):
        super().__init__("live_analyzer")

    def run(self, state: dict[str, Any]) -> dict[str, Any]:
        request = state["request"]
        video_url = request.video_url
        local_path = self._download_video(video_url)
        transcript = self._transcribe(local_path)
        candidates = self._score_segments(transcript, request, local_path)
        state.update(
            {
                "video_path": str(local_path),
                "transcript": transcript,
                "candidates": candidates,
            }
        )
        return state

    def _download_video(self, video_url: str) -> Path:
        filename = safe_filename(Path(video_url).stem or "input") + ".mp4"
        output_path = RAW_DIR / filename
        if output_path.exists():
            return output_path

        if video_url.startswith("http"):
            try:
                import yt_dlp  # type: ignore

                ydl_opts = {
                    "outtmpl": str(output_path),
                    "format": "bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best",
                    "quiet": True,
                }
                with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                    ydl.download([video_url])
                return output_path
            except Exception:
                import requests

                response = requests.get(video_url, stream=True, timeout=60)
                response.raise_for_status()
                with output_path.open("wb") as f:
                    for chunk in response.iter_content(chunk_size=1024 * 1024):
                        if chunk:
                            f.write(chunk)
                return output_path
        else:
            local = Path(video_url)
            if not local.exists():
                raise FileNotFoundError(f"Video not found: {video_url}")
            return local

    def _transcribe(self, video_path: Path) -> list[TranscriptSegment]:
        try:
            import whisper  # type: ignore

            model = whisper.load_model(WHISPER_MODEL)
            result = model.transcribe(str(video_path), fp16=False)
            segments = []
            for seg in result.get("segments", []):
                segments.append(
                    TranscriptSegment(
                        start=float(seg.get("start", 0.0)),
                        end=float(seg.get("end", 0.0)),
                        text=seg.get("text", "").strip(),
                        avg_logprob=seg.get("avg_logprob"),
                        no_speech_prob=seg.get("no_speech_prob"),
                    )
                )
            return segments
        except Exception as exc:
            raise RuntimeError(f"Transcription failed: {exc}")

    def _probe_duration(self, video_path: Path) -> float:
        cmd = [
            FFPROBE_BIN,
            "-v",
            "error",
            "-show_entries",
            "format=duration",
            "-of",
            "json",
            str(video_path),
        ]
        result = os.popen(" ".join(cmd)).read()
        data = json.loads(result) if result else {}
        duration = float(data.get("format", {}).get("duration", 0.0))
        return duration

    def _score_segments(
        self, segments: list[TranscriptSegment], request, video_path: Path
    ) -> list[ClipCandidate]:
        keywords = ["wow", "insane", "unbelievable", "crazy", "secret", "hack", "best", "worst"]
        candidates = []
        for seg in segments:
            text_lower = seg.text.lower()
            score = 0.0
            score += sum(1.0 for kw in keywords if kw in text_lower)
            score += text_lower.count("!") * 0.5
            if seg.avg_logprob is not None:
                score += max(0.0, seg.avg_logprob + 1.0)
            if seg.no_speech_prob is not None:
                score -= seg.no_speech_prob

            if score > 0.5:
                candidates.append(
                    ClipCandidate(
                        start=seg.start,
                        end=seg.end,
                        score=score,
                        reason="High engagement language",
                    )
                )

        if not candidates and segments:
            for seg in segments[: min(5, len(segments))]:
                candidates.append(
                    ClipCandidate(
                        start=seg.start,
                        end=seg.end,
                        score=0.5,
                        reason="Default fallback segment",
                    )
                )

        candidates.sort(key=lambda c: c.score, reverse=True)
        max_clips = request.max_clips
        duration = self._probe_duration(video_path)
        windows = []
        for cand in candidates[: max_clips * 3]:
            start = max(0.0, cand.start - 5.0)
            end = min(duration, start + request.max_duration)
            if end - start < request.min_duration:
                end = min(duration, start + request.min_duration)
            windows.append(
                ClipCandidate(
                    start=start,
                    end=end,
                    score=cand.score,
                    reason=cand.reason,
                )
            )
            if len(windows) >= max_clips:
                break
        return windows
