from __future__ import annotations

from typing import Any

from ..core.models import ClipOutput
from .base import BaseAgent


class UXGuardianAgent(BaseAgent):
    def __init__(self):
        super().__init__("ux_guardian")

    def run(self, state: dict[str, Any]) -> dict[str, Any]:
        outputs = state.get("outputs", [])
        transcript = state.get("transcript", [])
        validated = []
        rejections = []

        for output in outputs:
            verdict, reasons = self._validate(output, transcript)
            if verdict:
                validated.append(output)
            else:
                rejections.append({"clip_id": output.clip_id, "reasons": reasons})

        state["validated_outputs"] = validated
        state["rejections"] = rejections
        state["approved"] = len(rejections) == 0
        return state

    def _validate(self, output: ClipOutput, transcript) -> tuple[bool, list[str]]:
        reasons = []
        meta = output.metadata
        duration = float(meta.get("end", 0.0)) - float(meta.get("start", 0.0))
        if duration < 12:
            reasons.append("Clip too short for narrative clarity")
        if duration > 70:
            reasons.append("Clip too long for short-form content")
        words = output.story.caption.split()
        if duration > 0:
            wps = len(words) / duration
            if wps > 4.5:
                reasons.append("Captions too dense to read")
        if len(output.story.hashtags) > 8:
            reasons.append("Too many hashtags")
        return len(reasons) == 0, reasons
