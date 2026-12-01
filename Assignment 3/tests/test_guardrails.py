"""Stop guardrail (rules that come with exit_loop), repair of a text-written exit_loop call, the Painter's
turn ending at the operation limit, the change cap, the Critic's context after a refusal, run outputs."""

import sys
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))   # Assignment 3/, for direct runs

import pytest
from google.adk.models.llm_request import LlmRequest
from google.adk.models.llm_response import LlmResponse
from google.genai import types

import agents
import canvas_tools as ct
import logging_utils
import vision

EXIT = SimpleNamespace(name="exit_loop")
FULL = ("SEEN: cottage=present at (60, 140)\nCHECKS: 1=yes; 2=yes; 3=yes; 4=yes; 5=yes; 6=yes\n"
        "SCORES: fidelity=5, composition=5, colour=4, detail=4, progress=5\n"
        "WHAT WORKS:\n- clean\nWHAT TO CHANGE:\n- the sun edge is slightly uneven\nDECISION: STOP")
NO_FLAWS = ("SEEN: cottage=present at (60, 140)\nSCORES: fidelity=5, composition=5, colour=5, detail=5, progress=5\n"
            "WHAT WORKS:\n- all elements present\nDECISION: STOP")    # the round-4 reply seen in testing


def tool_ctx(reply: str | None, rnd: int = 4):
    state = {ct.ROUND_KEY: rnd}
    if reply is not None:
        state.update(critic_reply=reply, critique_round=rnd)
    return SimpleNamespace(state=state, actions=SimpleNamespace(escalate=False, skip_summarization=False))


# ------------------------------------------------------------------ stop guardrail
def test_stop_with_full_format_runs_exit_loop():
    assert agents.check_before_exit(EXIT, {}, tool_ctx(FULL)) is None


@pytest.mark.parametrize("reply, rnd, reason", [
    (NO_FLAWS, 4, "full format"),
    (FULL.replace("DECISION: STOP", "DECISION: CONTINUE"), 4, "DECISION: CONTINUE"),
    (FULL, 2, "only from round 3"),
    (None, 4, "full format"),                                  # bare exit_loop without text
])
def test_stop_breaking_a_rule_is_refused_with_reason(reply, rnd, reason):
    refusal = agents.check_before_exit(EXIT, {}, tool_ctx(reply, rnd))
    assert refusal["result"].startswith("exit_loop was NOT executed") and reason in refusal["result"]


def test_at_most_two_refusals_per_round():
    ctx = tool_ctx(NO_FLAWS)
    assert agents.check_before_exit(EXIT, {}, ctx) is not None
    assert agents.check_before_exit(EXIT, {}, ctx) is not None
    assert agents.check_before_exit(EXIT, {}, ctx) is None    # third request in the round: let it run


def test_last_rounds_text_does_not_count():
    ctx = tool_ctx(FULL)
    ctx.state["critique_round"] = 3                            # text is from the previous round
    assert agents.check_before_exit(EXIT, {}, ctx) is not None


def test_guard_ignores_other_tools():
    assert agents.check_before_exit(SimpleNamespace(name="draw_line"), {}, tool_ctx(None)) is None


def test_refused_exit_is_not_recorded_as_stop():
    ctx = tool_ctx(NO_FLAWS)                                   # escalate stays False after a refusal
    agents.note_exit_call(EXIT, {}, ctx, {"result": "exit_loop was NOT executed: ..."})
    assert "exit_called_round" not in ctx.state


# ------------------------------------------------------------------ repair of "call:exit_loop{}" written as text
def response(*parts):
    return LlmResponse(content=types.Content(role="model", parts=list(parts)))


def test_text_written_exit_call_becomes_structured():
    cb = SimpleNamespace(state={ct.ROUND_KEY: 4})
    r = response(types.Part(text=FULL + "\ncall:exit_loop{}"))
    out = agents.note_critic_text(cb, r)
    calls = [p.function_call for p in out.content.parts if p.function_call]
    assert len(calls) == 1 and calls[0].name == "exit_loop"
    assert "call:exit_loop" not in cb.state["critic_reply"] and cb.state["repaired_exit_calls"] == 1


def test_real_call_is_left_alone():
    cb = SimpleNamespace(state={ct.ROUND_KEY: 4})
    r = response(types.Part(text=FULL), types.Part(function_call=types.FunctionCall(name="exit_loop", args={})))
    assert agents.note_critic_text(cb, r) is None and "repaired_exit_calls" not in cb.state


def test_plain_stop_text_is_not_turned_into_a_call():
    cb = SimpleNamespace(state={ct.ROUND_KEY: 4})
    assert agents.note_critic_text(cb, response(types.Part(text=FULL))) is None   # deciding STOP is not calling


# ------------------------------------------------------------------ Painter tools: limit ends the turn, change cap
def painter_ctx(tmp_path, rnd=1):
    path = ct.new_canvas(tmp_path / "c.png")
    return SimpleNamespace(state={ct.CANVAS_KEY: str(path), ct.ROUND_KEY: rnd},
                           actions=SimpleNamespace(skip_summarization=False))


def test_operation_limit_ends_the_painter_turn(tmp_path):
    ctx = painter_ctx(tmp_path)
    for i in range(ct.MAX_OPS):
        ct.draw_rectangle(i, 0, i, 5, "red", True, ctx)
    assert ctx.actions.skip_summarization is False
    assert ct.draw_rectangle(50, 50, 60, 60, "red", True, ctx) == ct.LIMIT_MSG
    assert ctx.actions.skip_summarization is True


def test_change_cap_applies_to_shapes_after_round_one(tmp_path):
    ctx = painter_ctx(tmp_path, rnd=1)
    msg = ct.draw_rectangle(0, 90, 199, 140, "#00008B", True, ctx)          # the lake repaint seen in testing
    assert msg.startswith("Error:") and "at most 10%" in msg
    assert ct.draw_rectangle(30, 110, 90, 150, "#B22222", True, ctx).startswith("Drew")   # a cottage is fine


def test_no_cap_in_round_one(tmp_path):
    ctx = painter_ctx(tmp_path, rnd=0)
    assert ct.draw_rectangle(0, 0, 199, 199, "pink", True, ctx).startswith("Drew")


# ------------------------------------------------------------------ Critic context after a refusal
def test_critic_keeps_its_own_exit_loop_turn_after_refusal(tmp_path):
    path = ct.new_canvas(tmp_path / "c.png")
    cb = SimpleNamespace(state={ct.CANVAS_KEY: str(path), ct.ROUND_KEY: 1})
    call = types.Content(role="model", parts=[types.Part(text=NO_FLAWS),
                                              types.Part(function_call=types.FunctionCall(name="exit_loop", args={}))])
    resp = types.Content(role="user", parts=[types.Part(function_response=types.FunctionResponse(
        name="exit_loop", response={"result": "exit_loop was NOT executed: ..."}))])
    painter = types.Content(role="user", parts=[types.Part(text="For context: [painter] said: I drew a tree")])
    req = LlmRequest(contents=[painter, call, resp])
    vision.critic_sees_canvas(cb, req)
    assert len(req.contents) == 3 and req.contents[1] is call and req.contents[2] is resp
    assert "painter" not in " ".join(p.text or "" for c in req.contents for p in c.parts).lower()


# ------------------------------------------------------------------ outputs and subject
def test_contact_sheet(tmp_path):
    for r in range(3):
        ct.new_canvas(tmp_path / f"round_{r:03d}.png")
    assert logging_utils.make_contact_sheet(tmp_path, tile=50, per_row=6, gap=5).exists()


def test_subject_crowns_darker_than_grass_and_in_the_sky():
    assert "clearly darker than the grass" in agents.SUBJECT and "crowns in the sky" in agents.SUBJECT


def test_painter_blocks_in_first_and_critic_has_regression_check():
    assert "block in only the big masses" in agents.PAINTER_INSTRUCTION
    assert "REGRESSION CHECK" in agents.CRITIC_INSTRUCTION and "no target coordinates" in agents.CRITIC_INSTRUCTION


# ------------------------------------------------------------------ repeated NEXT STEPS (18-round deadlock in testing)
def test_repeated_next_steps_are_reported(tmp_path):
    reply = ("SEEN: x\nSCORES: fidelity=5, composition=5, colour=5, detail=1, progress=0\nWHAT TO CHANGE:\n- roof\n"
             "NEXT STEPS:\n1. Draw a filled #2F4F4F polygon with corners (20, 115), (60, 90), (100, 115).\n"
             "DECISION: CONTINUE")
    state = {ct.ROUND_KEY: 3, "critic_reply": reply, "critique_round": 3}
    ctx = SimpleNamespace(state=state)
    agents.record_scores(ctx)
    assert "same as last round" not in state["progress_note"]
    state.update({ct.ROUND_KEY: 4, "critique_round": 4})
    agents.record_scores(ctx)
    assert "same as last round" in state["progress_note"]


def test_stop_rule_no_longer_needs_detail():
    assert "detail is 3 or higher" not in agents.CRITIC_INSTRUCTION
    assert "simple flat shapes" in agents.CRITIC_INSTRUCTION



@pytest.mark.parametrize("tail", ["call:exit_loop{}", "exit_loop()", "`exit_loop()`", "exit_loop", "`exit_loop`"])
def test_text_call_variants_are_repaired(tail):
    cb = SimpleNamespace(state={ct.ROUND_KEY: 9})
    out = agents.note_critic_text(cb, response(types.Part(text=FULL + "\n" + tail)))
    assert out is not None and any(p.function_call and p.function_call.name == "exit_loop" for p in out.content.parts)


def test_prose_mention_is_not_a_call():
    cb = SimpleNamespace(state={ct.ROUND_KEY: 9})
    assert agents.note_critic_text(cb, response(types.Part(text=FULL + "\nI will call the exit_loop tool."))) is None


def test_what_to_change_none_is_accepted_for_stop():
    reply = FULL.replace("- the sun edge is slightly uneven", "- none")
    assert agents.check_before_exit(EXIT, {}, tool_ctx(reply)) is None
    missing = FULL.replace("WHAT TO CHANGE:\n- the sun edge is slightly uneven\n", "")
    assert agents.check_before_exit(EXIT, {}, tool_ctx(missing)) is not None


# ------------------------------------------------------------------ acceptance checks (2026-12-01)
def test_stop_with_a_failing_check_is_refused():
    reply = FULL.replace("1=yes", "1=no (the roof is shifted 10 px to the left)")
    refusal = agents.check_before_exit(EXIT, {}, tool_ctx(reply))
    assert refusal is not None and "check(s) 1" in refusal["result"]


def test_stop_without_checks_line_is_refused():
    reply = FULL.replace("CHECKS: 1=yes; 2=yes; 3=yes; 4=yes; 5=yes; 6=yes\n", "")
    assert "CHECKS line" in agents.check_before_exit(EXIT, {}, tool_ctx(reply))["result"]


def test_subject_has_acceptance_checks_and_half_set_sun():
    assert "Acceptance checks" in agents.SUBJECT and "half sunk" in agents.SUBJECT
    assert "Never STOP while a check is no" in agents.CRITIC_INSTRUCTION

if __name__ == "__main__":
    raise SystemExit(pytest.main([__file__, "-v", "-W", "ignore::pytest.PytestAssertRewriteWarning"]))
