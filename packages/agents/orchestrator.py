from __future__ import annotations

from typing import Any

from langgraph.graph import StateGraph, END

from ..core.config import MAX_REGEN_ATTEMPTS
from ..core.models import JobRequest
from .live_analyzer import LiveAnalyzerAgent
from .storytelling import StorytellingAgent
from .video_editor import VideoEditorAgent
from .ux_guardian import UXGuardianAgent


class OrchestratorAgent:
    def __init__(self):
        self.live = LiveAnalyzerAgent()
        self.story = StorytellingAgent()
        self.video = VideoEditorAgent()
        self.ux = UXGuardianAgent()
        self.graph = self._build_graph()

    def _build_graph(self):
        graph = StateGraph(dict)
        graph.add_node("live_analyzer", self.live.run)
        graph.add_node("storytelling", self.story.run)
        graph.add_node("video_editor", self.video.run)
        graph.add_node("ux_guardian", self.ux.run)

        graph.set_entry_point("live_analyzer")
        graph.add_edge("live_analyzer", "storytelling")
        graph.add_edge("storytelling", "video_editor")
        graph.add_edge("video_editor", "ux_guardian")

        def route_after_ux(state: dict[str, Any]) -> str:
            attempts = state.get("attempts", 0)
            approved = state.get("approved", False)
            if approved:
                return END
            if attempts < MAX_REGEN_ATTEMPTS:
                state["attempts"] = attempts + 1
                return "storytelling"
            return END

        graph.add_conditional_edges("ux_guardian", route_after_ux)
        return graph.compile()

    def run(self, request: JobRequest) -> dict[str, Any]:
        initial_state = {"request": request, "attempts": 0}
        return self.graph.invoke(initial_state)
