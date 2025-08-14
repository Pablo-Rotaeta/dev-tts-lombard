# nailon/tests/processors/test_delta.py
"""
Tests: DeltaStats processor (fast and eps-aware variants).
"""

from __future__ import annotations

from nailon.processors.delta import DeltaStats
from nailon.processors import compile_slots


class _DummyBuf:
	pass


def _run_delta(cur: float, prev: float, *, zero_eps: float = 0.0, identical_eps: float = 0.0):
	proc = DeltaStats(zero_eps=zero_eps, identical_eps=identical_eps)
	slots, ordered = compile_slots(processors=[proc], seeds=("current", "prev"))
	p = ordered[0]
	p.bind(buffer=_DummyBuf(), slots=slots)
	vals = slots.values
	idx = slots.index
	vals[idx["current"]] = cur
	vals[idx["prev"]] = prev
	p.update()
	return vals, idx


def test_fast_path_exact():
	# 0 → 0
	vals, idx = _run_delta(0.0, 0.0)
	assert vals[idx["delta"]] == 0.0
	assert vals[idx["delta_sign"]] == 0
	assert vals[idx["cur_sign"]] == 0 and vals[idx["prev_sign"]] == 0
	assert vals[idx["zero_crossing"]] is False
	assert vals[idx["sign_change"]] is False
	assert vals[idx["is_identical"]] is True

	# -1 → +2
	vals, idx = _run_delta(+2.0, -1.0)
	assert vals[idx["delta"]] == 3.0 and vals[idx["delta_sign"]] == 1
	assert vals[idx["cur_sign"]] == 1 and vals[idx["prev_sign"]] == -1
	assert vals[idx["zero_crossing"]] is True
	assert vals[idx["sign_change"]] is True
	assert vals[idx["is_identical"]] is False

	# +2 → -1
	vals, idx = _run_delta(-1.0, +2.0)
	assert vals[idx["delta"]] == -3.0 and vals[idx["delta_sign"]] == -1
	assert vals[idx["cur_sign"]] == -1 and vals[idx["prev_sign"]] == 1
	assert vals[idx["zero_crossing"]] is True
	assert vals[idx["sign_change"]] is True

	# -2 → -3 (no crossing)
	vals, idx = _run_delta(-3.0, -2.0)
	assert vals[idx["zero_crossing"]] is False
	assert vals[idx["sign_change"]] is False

	# Sign-change with zero treated as positive: -x → 0 and 0 → -x
	vals, idx = _run_delta(0.0, -0.5)
	assert vals[idx["cur_sign"]] == 0 and vals[idx["prev_sign"]] == -1
	assert vals[idx["sign_change"]] is True  # 0 counts as positive
	vals, idx = _run_delta(-0.5, 0.0)
	assert vals[idx["cur_sign"]] == -1 and vals[idx["prev_sign"]] == 0
	assert vals[idx["sign_change"]] is True  # 0 counts as positive


def test_eps_path():
	# Near-zero both sides: not a crossing; identical by epsilon
	vals, idx = _run_delta(+0.02, -0.02, zero_eps=0.1, identical_eps=0.05)
	assert vals[idx["cur_sign"]] == 0 and vals[idx["prev_sign"]] == 0
	assert vals[idx["zero_crossing"]] is False and vals[idx["sign_change"]] is False
	assert vals[idx["is_identical"]] is True

	# prev ~ 0, cur > 0: zero-crossing True, sign-change False (0 is "positive")
	vals, idx = _run_delta(+0.2, +0.05, zero_eps=0.1, identical_eps=0.05)
	assert vals[idx["cur_sign"]] == 1 and vals[idx["prev_sign"]] == 0
	assert vals[idx["zero_crossing"]] is True and vals[idx["sign_change"]] is False


if __name__ == "__main__":
	test_fast_path_exact()
	test_eps_path()
	print("OK: DeltaStats fast/eps behaviour with zero-as-positive sign-change")
