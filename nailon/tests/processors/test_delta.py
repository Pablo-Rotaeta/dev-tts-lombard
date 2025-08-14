# nailon/tests/processors/test_delta.py
"""
Test: DeltaStats (sticky effective sign, no returns).

Covers:
  - Slot compilation (requires/provides)
  - Bind once, seed once, then tight loop updates
  - Sticky effective sign across zeros (zero_eps=0.0 and >0)
  - delta, abs_delta, prev_sign, cur_sign, sign_change, zero_crossing

Style:
  Standalone script (no framework). Run as:
      python -m nailon.tests.processors.test_delta
  or:
      python nailon/tests/processors/test_delta.py
"""

from __future__ import annotations

from nailon.processors import compile_slots
from nailon.processors.delta import DeltaStats


def _eff_sign_sequence(values: list[float], eps: float) -> list[int]:
	"""
	Reference sticky effective sign for assertions.

	Rules:
	  - sgn(x) = +1 if x > eps; -1 if x < -eps; 0 otherwise
	  - sticky: if sgn(x) == 0, reuse last_nonzero_sign
	  - initial last_nonzero_sign = +1 (matches processor default seeding)
	Returns list of effective signs for each x in values.
	"""
	last = 1
	out: list[int] = []
	for x in values:
		if x > eps:
			s = 1
			last = 1
		elif x < -eps:
			s = -1
			last = -1
		else:
			s = last
		out.append(s)
	return out


def test_delta_stats_plain() -> None:
	"""
	Plain path (zero_eps=0.0) with an integer sequence that crosses zero,
	including a run of zeros to force sticky behaviour.
	"""
	# Sequence crafted so first prev > 0 (avoids dependency on internal prime).
	seq = [1, 2, 0, 0, -1, -2, 0, 3]
	eps = 0.0

	# One processor, compiler builds SlotBank from seeds + provides.
	proc = DeltaStats(zero_eps=eps)
	slots, ordered = compile_slots(processors=[proc], seeds=("current", "prev"))

	# Bind once. Processor doesn't read the buffer, so we can pass None.
	for p in ordered:
		p.bind(buffer=None, slots=slots)

	idx = slots.index
	vals = slots.values

	# Sticky effective signs for expectations
	eff = _eff_sign_sequence(seq, eps)

	# Iterate pairs (prev, cur)
	for i in range(1, len(seq)):
		prev = float(seq[i - 1])
		cur = float(seq[i])

		# Seed inputs for this tick
		vals[idx["prev"]] = prev
		vals[idx["current"]] = cur

		# Update
		for p in ordered:
			p.update()

		# Expectations
		exp_delta = cur - prev
		exp_abs = abs(exp_delta)
		exp_prev_s = eff[i - 1]
		exp_cur_s = eff[i]
		exp_change = 1 if (exp_prev_s * exp_cur_s) < 0 else 0
		exp_zero_x = exp_change  # by construction of sticky sign

		# Assertions (exact equality for these paths)
		assert vals[idx["delta"]] == exp_delta, f"delta mismatch at i={i}"
		assert vals[idx["abs_delta"]] == exp_abs, f"abs_delta mismatch at i={i}"
		assert vals[idx["prev_sign"]] == exp_prev_s, f"prev_sign mismatch at i={i}"
		assert vals[idx["cur_sign"]] == exp_cur_s, f"cur_sign mismatch at i={i}"
		assert vals[idx["sign_change"]] == exp_change, f"sign_change mismatch at i={i}"
		assert vals[idx["zero_crossing"]] == exp_zero_x, f"zero_crossing mismatch at i={i}"


def test_delta_stats_with_epsilon() -> None:
	"""
	Epsilon-tolerant path: small magnitudes are treated as zero and stick to the last
	non-zero sign. Ensures identical semantics to the plain path, but with eps>0.
	"""
	# Values around zero with small magnitudes that should be treated as "zero"
	seq = [0.20, 0.05, 0.00, -0.03, -0.20, 0.01, -0.15, 0.12]
	eps = 0.10

	proc = DeltaStats(zero_eps=eps)
	slots, ordered = compile_slots(processors=[proc], seeds=("current", "prev"))

	for p in ordered:
		p.bind(buffer=None, slots=slots)

	idx = slots.index
	vals = slots.values
	eff = _eff_sign_sequence(seq, eps)

	for i in range(1, len(seq)):
		prev = float(seq[i - 1])
		cur = float(seq[i])

		vals[idx["prev"]] = prev
		vals[idx["current"]] = cur

		for p in ordered:
			p.update()

		exp_delta = cur - prev
		exp_abs = abs(exp_delta)
		exp_prev_s = eff[i - 1]
		exp_cur_s = eff[i]
		exp_change = 1 if (exp_prev_s * exp_cur_s) < 0 else 0
		exp_zero_x = exp_change

		assert vals[idx["delta"]] == exp_delta, f"[eps] delta mismatch at i={i}"
		assert vals[idx["abs_delta"]] == exp_abs, f"[eps] abs_delta mismatch at i={i}"
		assert vals[idx["prev_sign"]] == exp_prev_s, f"[eps] prev_sign mismatch at i={i}"
		assert vals[idx["cur_sign"]] == exp_cur_s, f"[eps] cur_sign mismatch at i={i}"
		assert vals[idx["sign_change"]] == exp_change, f"[eps] sign_change mismatch at i={i}"
		assert vals[idx["zero_crossing"]] == exp_zero_x, f"[eps] zero_crossing mismatch at i={i}"


if __name__ == "__main__":
	test_delta_stats_plain()
	test_delta_stats_with_epsilon()
	print("OK: DeltaStats sticky-sign semantics (plain & epsilon)")
