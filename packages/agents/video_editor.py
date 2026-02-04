from __future__ import annotations

from pathlib import Path
from typing import Any

from ..core.config import WORK_DIR, OUTPUT_DIR, FFMPEG_BIN
from ..core.models import ClipOutput
from ..core.utils import run_cmd, safe_filename, ensure_parent
from .base import BaseAgent


class VideoEditorAgent(BaseAgent):
    def __init__(self):
        super().__init__("video_editor")

    def run(self, state: dict[str, Any]) -> dict[str, Any]:
        video_path = Path(state["video_path"])
        candidates = state["candidates"]
        stories = state["stories"]
        outputs = []
        for idx, cand in enumerate(candidates):
            story = stories[idx]
            clip_id = f"clip-{idx + 1}"
            clip_path = OUTPUT_DIR / f"{safe_filename(story.title)}.mp4"
            srt_path = WORK_DIR / f"{clip_id}.srt"
            self._write_srt(state["transcript"], cand.start, cand.end, srt_path)
            self._cut_and_style(video_path, cand.start, cand.end, srt_path, story.title, clip_path)
            outputs.append(
                ClipOutput(
                    clip_id=clip_id,
                    video_path=str(clip_path),
                    story=story,
                    metadata={"start": cand.start, "end": cand.end, "score": cand.score},
                )
            )
        state["outputs"] = outputs
        return state

    def _cut_and_style(
        self, video_path: Path, start: float, end: float, srt_path: Path, title: str, output_path: Path
    ) -> None:
        ensure_parent(output_path)
        duration = max(0.1, end - start)
        vf = (
            "scale=1080:1920:force_original_aspect_ratio=increase,"
            "crop=1080:1920,"
            "drawbox=x=0:y=0:w=1080:h=180:color=black@0.55:t=fill,"
            f"drawtext=text='{self._escape_text(title)}':x=40:y=50:fontsize=48:fontcolor=white,"
            "subtitles='{}'".format(str(srt_path).replace("\\", "\\\\"))
        )
        cmd = [
            FFMPEG_BIN,
            "-y",
            "-ss",
            str(start),
            "-t",
            str(duration),
            "-i",
            str(video_path),
            "-vf",
            vf,
            "-c:v",
            "libx264",
            "-preset",
            "fast",
            "-crf",
            "20",
            "-c:a",
            "aac",
            "-b:a",
            "192k",
            str(output_path),
        ]
        run_cmd(cmd)

    def _write_srt(self, transcript, start: float, end: float, srt_path: Path) -> None:
        lines = []
        idx = 1
        for seg in transcript:
            if seg.start >= start and seg.end <= end:
                lines.append(str(idx))
                lines.append(f"{self._fmt_time(seg.start - start)} --> {self._fmt_time(seg.end - start)}")
                lines.append(seg.text.strip())
                lines.append("")
                idx += 1
        ensure_parent(srt_path)
        srt_path.write_text("\n".join(lines), encoding="utf-8")

    def _fmt_time(self, seconds: float) -> str:
        ms = int((seconds % 1) * 1000)
        total = int(seconds)
        s = total % 60
        m = (total // 60) % 60
        h = total // 3600
        return f"{h:02}:{m:02}:{s:02},{ms:03}"

    def _escape_text(self, text: str) -> str:
        return text.replace("'", "\\'")
