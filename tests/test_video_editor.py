from packages.agents.video_editor import VideoEditorAgent


def test_fmt_time():
    agent = VideoEditorAgent()
    assert agent._fmt_time(0.0) == "00:00:00,000"
    assert agent._fmt_time(1.234) == "00:00:01,234"
    assert agent._fmt_time(61.5) == "00:01:01,500"


def test_escape_text():
    agent = VideoEditorAgent()
    assert agent._escape_text("it's ok") == "it\\'s ok"
