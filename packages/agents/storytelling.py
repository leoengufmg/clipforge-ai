from __future__ import annotations

import os
from typing import Any

from ..core.models import StoryPackage
from .base import BaseAgent


class StorytellingAgent(BaseAgent):
    def __init__(self):
        super().__init__("storytelling")

    def run(self, state: dict[str, Any]) -> dict[str, Any]:
        transcript = state["transcript"]
        candidates = state["candidates"]
        stories = []
        for idx, cand in enumerate(candidates, start=1):
            story = self._generate_story(transcript, cand, idx)
            stories.append(story)
        state["stories"] = stories
        return state

    def _generate_story(self, transcript, candidate, index: int) -> StoryPackage:
        base_text = self._extract_text(transcript, candidate.start, candidate.end)
        hook = f"{base_text.split('.')[0][:80]}..."
        caption = f"{base_text.strip()}"
        hashtags = ["#viral", "#shorts", "#reels", "#tiktok", "#creator"]
        title = f"Clip {index}: {hook[:50]}"

        if os.getenv("OPENAI_API_KEY"):
            try:
                from langchain_openai import ChatOpenAI  # type: ignore
                from langchain_core.messages import HumanMessage

                llm = ChatOpenAI(model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"))
                prompt = (
                    "Generate a viral hook, caption, and 5 hashtags for this clip. "
                    "Return JSON with keys hook, caption, hashtags.\n\n"
                    f"Transcript excerpt: {base_text}"
                )
                result = llm.invoke([HumanMessage(content=prompt)])
                content = getattr(result, "content", "")
                if content:
                    import json

                    data = json.loads(content)
                    hook = data.get("hook", hook)
                    caption = data.get("caption", caption)
                    hashtags = data.get("hashtags", hashtags)
            except Exception:
                pass

        return StoryPackage(hook=hook, caption=caption, hashtags=hashtags, title=title)

    def _extract_text(self, transcript, start: float, end: float) -> str:
        parts = [seg.text for seg in transcript if seg.start >= start and seg.end <= end]
        return " ".join(parts).strip() or "Unmissable moment."
