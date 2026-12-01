"""Step 5 checks (offline): agent wiring, round bookkeeping and the instructions' state placeholders."""

import re
import sys
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))   # Assignment 3/, for direct runs

import pytest
from google.adk.agents import LlmAgent, LoopAgent

import agents
import canvas_tools as ct
import vision


@pytest.fixture
def state(tmp_path):
    canvas = ct.new_canvas(tmp_path / "canvas.png")
    return {ct.CANVAS_KEY: str(canvas), "run_dir": str(tmp_path), vision.ROUND_KEY: 0, "score_history": ""}


@pytest.fixture
def studio(monkeypatch):
    for k, v in {"LEHMUS_MODEL": "m", "LEHMUS_BASE_URL": "http://localhost", "LEHMUS_API_KEY": "x"}.items():
        monkeypatch.setenv(k, v)
    return agents.build_studio(3)


# ------------------------------------------------------------------ wiring: ADK-native orchestration
def test_studio_is_a_loop_of_painter_then_critic(studio):
    assert isinstance(studio, LoopAgent) and studio.max_iterations == 3
    painter, critic = studio.sub_agents
    assert isinstance(painter, LlmAgent) and painter.name == "painter"
    assert isinstance(critic, LlmAgent) and critic.name == "critic"


def test_tools_and_context_settings(studio):
    painter, critic = studio.sub_agents
    assert [t.__name__ for t in painter.tools] == [f.__name__ for f in ct.PAINTER_TOOLS]
    assert [getattr(t, "__name__", getattr(t, "name", None)) for t in critic.tools] == ["exit_loop"]
    assert painter.include_contents == critic.include_contents == "none"
    assert critic.output_key == "critique"


def test_default_cap_is_30(monkeypatch):
    for k in ("LEHMUS_MODEL", "LEHMUS_BASE_URL", "LEHMUS_API_KEY"):
        monkeypatch.setenv(k, "x")
    assert agents.build_studio().max_iterations == 30 == agents.MAX_ROUNDS


# ------------------------------------------------------------------ instructions
PLACEHOLDER = re.compile(r"(?<![\$\{\\]){+[^{}]*}+")    # the pattern ADK 2.14.1 uses to find placeholders


def test_painter_placeholders():
    assert set(PLACEHOLDER.findall(agents.PAINTER_INSTRUCTION)) == {"{subject}", "{critique?}"}


def test_critic_placeholders():
    assert set(PLACEHOLDER.findall(agents.CRITIC_INSTRUCTION)) == {
        "{subject}", "{round}", "{critique?}", "{score_history?}", "{progress_note?}"}


@pytest.mark.parametrize("text", [agents.PAINTER_INSTRUCTION, agents.CRITIC_INSTRUCTION])
def test_instructions_have_role_and_example(text):
    for section in ("ROLE", "SUBJECT", "EXAMPLE"):
        assert section in text
    assert "AI" in text and "not a human" in text


def test_critic_output_format_matches_brief():
    # brief: "what works well, what should be changed, and specific suggestions for the next iteration"
    for item in ("WHAT WORKS:", "WHAT TO CHANGE:", "NEXT STEPS:", "DECISION:", "exit_loop"):
        assert item in agents.CRITIC_INSTRUCTION


# ------------------------------------------------------------------ round bookkeeping
def test_painter_turn_resets_ops_and_saves_round_images(state, tmp_path):
    ctx = SimpleNamespace(state=state)
    state[ct.OPS_KEY] = 9
    agents.start_painter_turn(ctx)
    assert state[ct.OPS_KEY] == 0
    agents.finish_painter_turn(ctx)
    agents.finish_painter_turn(ctx)
    assert state[vision.ROUND_KEY] == 2
    assert (tmp_path / "round_001.png").exists() and (tmp_path / "round_002.png").exists()


def test_record_scores_builds_history(state):
    ctx = SimpleNamespace(state=state)
    state[vision.ROUND_KEY] = 1
    state["critique"] = state["critic_reply"] = "SCORES: fidelity=2, composition=3, colour=3, detail=2, progress=3\n...\nDECISION: CONTINUE"
    state["critique_round"] = state[vision.ROUND_KEY]   # this round's reply had text
    agents.record_scores(ctx)
    state[vision.ROUND_KEY] = 2
    state["critique"] = state["critic_reply"] = "free text without the format"
    state["critique_round"] = state[vision.ROUND_KEY]   # this round's reply had text
    agents.record_scores(ctx)
    assert state["score_history"].splitlines() == [
        "round 1: fidelity=2, composition=3, colour=3, detail=2, progress=3 | decision=CONTINUE",
        "round 2: no SCORES line found | decision=missing",
    ]


def test_critic_does_not_know_the_round_budget():
    # In testing the Critic gave all 5s and stopped in "round 30 of at most 30".
    assert "30" not in agents.CRITIC_INSTRUCTION


def test_subject_has_a_layout_in_words_without_coordinates():
    # exact coordinates made the Critic move correct objects to match numbers (testing, 2026-12-01)
    import re
    assert "Layout:" in agents.SUBJECT and "draw_" not in agents.SUBJECT
    assert not re.search(r"[xy]\s*=\s*\d|\(\s*\d+\s*,\s*\d+\s*\)", agents.SUBJECT)


def test_progress_note():
    assert agents.progress_note([5, 6, 7]).startswith("Not enough")
    assert agents.progress_note([5, 6, 7, 8]) == "The scores are still improving."
    assert "NOT improved" in agents.progress_note([5, 9, 8, 9, 7])


def test_record_scores_sets_progress_note(state):
    ctx = SimpleNamespace(state=state)
    for r, total in enumerate([3, 9, 9, 8, 9], start=1):     # fidelity=total-2, composition=1, colour=1
        state[vision.ROUND_KEY] = r
        state["critique"] = state["critic_reply"] = f"SCORES: fidelity={total - 2}, composition=1, colour=1, detail=1, progress=3"
        state["critique_round"] = state[vision.ROUND_KEY]   # this round's reply had text
        agents.record_scores(ctx)
    assert state["quality_history"] == [3, 9, 9, 8, 9] and "NOT improved" in state["progress_note"]


def test_score_history_keeps_last_six(state):
    ctx = SimpleNamespace(state=state)
    for r in range(1, 10):
        state[vision.ROUND_KEY] = r
        state["critique"] = state["critic_reply"] = f"SCORES: fidelity={r % 5 + 1}\nDECISION: **STOP**"
        state["critique_round"] = state[vision.ROUND_KEY]   # this round's reply had text
        agents.record_scores(ctx)
    lines = state["score_history"].splitlines()
    assert len(lines) == 6 and lines[0].startswith("round 4:") and lines[-1].endswith("decision=STOP")


# ------------------------------------------------------------------ STOP written but exit_loop not called
def test_stop_without_exit_loop_is_reported_next_round(state):
    ctx = SimpleNamespace(state=state)
    state[vision.ROUND_KEY] = 3
    state["critique"] = state["critic_reply"] = "SCORES: fidelity=5, composition=5, colour=4, detail=4, progress=5\nDECISION: STOP"
    state["critique_round"] = state[vision.ROUND_KEY]   # this round's reply had text
    agents.record_scores(ctx)
    assert "did not call the exit_loop tool" in state["progress_note"]


def test_stop_with_exit_loop_gives_no_warning(state):
    ctx = SimpleNamespace(state=state)
    state[vision.ROUND_KEY] = 3
    agents.note_exit_call(SimpleNamespace(name="exit_loop"), {}, SimpleNamespace(state=state, actions=SimpleNamespace(escalate=True)), None)
    assert state["exit_called_round"] == 3
    state["critique"] = state["critic_reply"] = "SCORES: fidelity=5, composition=5, colour=4, detail=4, progress=5\nDECISION: STOP"
    state["critique_round"] = state[vision.ROUND_KEY]   # this round's reply had text
    agents.record_scores(ctx)
    assert "exit_loop" not in state["progress_note"]


def test_critic_has_after_tool_callback(studio):
    assert studio.sub_agents[1].after_tool_callback is agents.note_exit_call



def test_exit_without_text_is_not_rescored(state):
    ctx = SimpleNamespace(state=state)
    state[vision.ROUND_KEY] = 4
    state["critique"] = state["critic_reply"] = "SCORES: fidelity=5, composition=5, colour=4, detail=4, progress=5\nDECISION: CONTINUE"
    state["critique_round"] = state[vision.ROUND_KEY]   # this round's reply had text
    agents.record_scores(ctx)
    state[vision.ROUND_KEY] = 5                        # round 5: exit_loop only, no text (critique unchanged)
    agents.note_exit_call(SimpleNamespace(name="exit_loop"), {}, SimpleNamespace(state=state, actions=SimpleNamespace(escalate=True)), None)
    agents.record_scores(ctx)
    assert state["score_history"].splitlines()[-1] == "round 5: no new feedback text | decision=STOP (exit_loop only)"
    assert state["quality_history"] == [14]            # round 4 counted once, not twice


def test_note_critic_text_marks_round(state):
    from google.adk.models.llm_response import LlmResponse
    from google.genai import types
    ctx = SimpleNamespace(state=state)
    state[vision.ROUND_KEY] = 2
    agents.note_critic_text(ctx, LlmResponse(content=types.Content(role="model", parts=[
        types.Part(function_call=types.FunctionCall(name="exit_loop", args={}))])))
    assert "critique_round" not in state                   # a bare tool call is not feedback text
    agents.note_critic_text(ctx, LlmResponse(content=types.Content(role="model", parts=[types.Part(text="SEEN: ...")])))
    assert state["critique_round"] == 2


def test_both_agents_decode_deterministically(studio):
    for agent in studio.sub_agents:
        cfg = agent.generate_content_config
        assert cfg.temperature == 0.0 and cfg.seed == agents.SEED


def test_roles_critic_describes_painter_designs():
    assert "Do not write tool calls or exact corner coordinates" in agents.CRITIC_INSTRUCTION
    assert "you design the shapes and coordinates yourself" in agents.PAINTER_INSTRUCTION
    assert "Never add parts nobody asked for" in agents.PAINTER_INSTRUCTION


if __name__ == "__main__":
    raise SystemExit(pytest.main([__file__, "-v", "-W", "ignore::pytest.PytestAssertRewriteWarning"]))
