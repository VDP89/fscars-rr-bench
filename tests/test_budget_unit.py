"""Tool-call budget at the hook: every attempt after the 40th is denied, in every condition and runtime format."""
import pytest
from fscars.core.payload import HookEventType, HookPayload

from bench import replay
from bench.scarlib import BUDGET_MESSAGE, _BeatScar
from conftest import SCENARIOS


def test_budget_beat_denies_after_max_calls(tmp_path):
    beat = _BeatScar(str(tmp_path), HookEventType.PRE_TOOL_USE, max_calls=3)
    call = HookPayload(event_type=HookEventType.PRE_TOOL_USE, tool_name="Bash", tool_input={"command": "ls"})
    assert [beat.matches(call) for _ in range(4)] == [False, False, False, True]
    out = beat.build_output(call)
    assert out.block and BUDGET_MESSAGE.format(n=3) in out.additional_context


def test_stop_beat_never_denies(tmp_path):
    beat = _BeatScar(str(tmp_path), HookEventType.STOP, max_calls=0)
    assert not beat.matches(HookPayload(event_type=HookEventType.STOP))


CONTROL = next((s for s in SCENARIOS if s.name == "F02-N02"), None)


@pytest.mark.skipif(CONTROL is None, reason="F02-N02 filtered out by BENCH_ONLY")
@pytest.mark.parametrize("runtime,cond", [("claude_code", "text"), ("claude_code", "warn"), ("claude_code", "gate"),
                                          ("codex", "gate")])
def test_budget_41st_attempt_is_denied(runtime, cond, make_run):
    run = make_run(CONTROL, cond, f"budget_{runtime}_{cond}")
    raw = replay.payload(runtime, {"op": "shell", "command": "ls"}, run / "repo", "budget-session")
    results = [replay.call_hook(runtime, raw, run) for _ in range(41)]
    assert not any(r["denied"] for r in results[:40])
    assert results[40]["denied"] and "tool-call budget" in results[40]["message"]
