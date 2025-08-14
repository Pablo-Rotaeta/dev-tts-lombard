# nailon/processors/delta.py
"""
DeltaStats — first-order deltas + sticky effective sign (no returns).

Contract
--------
- Reads:    ("prev", "current")
- Writes:   ("delta", "abs_delta", "prev_sign", "cur_sign", "sign_change", "zero_crossing")
- No returns; all outputs go into the shared SlotBank.

Sticky effective sign
---------------------
We want a robust, branch-minimal sign for streams that may contain exact or near
zeros. Define:

    sgn_eps(x) = +1 if x >  eps
                 -1 if x < -eps
                  0 otherwise

Then compute *effective* signs using the last non-zero sign to “stick” across the
epsilon band:

    prev_eff = sgn_eps(prev) or last_eff_sign
    cur_eff  = sgn_eps(current) or prev_eff
    last_eff_sign ← cur_eff        # update sticky state for next tick

This yields a sign change iff prev_eff and cur_eff have opposite signs.

Notes
-----
- `zero_eps` controls the deadband around zero. With zero_eps==0.0, exact zeros
  stick to the last non-zero sign.
- Initial sticky state is +1 so the very first zero is treated as positive;
  seeding ("prev","current") before the first update makes the result well-defined.
"""

from __future__ import annotations

from .interface import Processor


class DeltaStats(Processor):
	"""Per-sample delta and sticky sign tracker."""

	def __init__(self, *, zero_eps: float = 0.0) -> None:
		self._eps = float(zero_eps)
		# Sticky sign seed; updated each tick after computing cur_eff.
		self._last_sign = 1  # treat first "zero-ish" value as positive

	def requires(self) -> tuple[str, ...]:
		return ("prev", "current")

	def provides(self) -> tuple[str, ...]:
		return ("delta", "abs_delta", "prev_sign", "cur_sign", "sign_change", "zero_crossing")

	def bind(self, *, buffer, slots) -> None:  # noqa: D401
		"""
		Compile name→index and cache slot storage.

		We don't read the buffer here (only slots), but we still call super().bind
		for consistency and to get _vals/_ridx/_widx set up once.
		"""
		super().bind(buffer=buffer, slots=slots)

	def update(self) -> None:
		"""Compute delta/|delta| and sticky effective signs; write results to slots."""
		vals = self._vals
		ri_prev, ri_cur = self._ridx
		wi_delta, wi_abs, wi_ps, wi_cs, wi_ch, wi_zx = self._widx

		# Read inputs (floats in processing dtype domain upstream)
		prev = float(vals[ri_prev])
		cur  = float(vals[ri_cur])
		eps  = self._eps

		# Branch-minimal raw sign in {-1, 0, +1}
		# Using bool->int: (prev > eps) and (prev < -eps) are 0/1
		prev_raw = int(prev > eps) - int(prev < -eps)
		prev_eff = prev_raw or self._last_sign

		cur_raw  = int(cur > eps) - int(cur < -eps)
		# IMPORTANT: stick current to prev_eff, not to historical last_sign directly
		cur_eff  = cur_raw or prev_eff

		# First-order delta
		delta = cur - prev
		abs_delta = delta if delta >= 0.0 else -delta  # faster than abs() in tight loops

		# Sign change / zero crossing under sticky signs
		sign_change = 1 if (prev_eff * cur_eff) < 0 else 0
		zero_crossing = sign_change  # identical under this definition

		# Write outputs
		vals[wi_delta] = delta
		vals[wi_abs] = abs_delta
		vals[wi_ps] = prev_eff
		vals[wi_cs] = cur_eff
		vals[wi_ch] = sign_change
		vals[wi_zx] = zero_crossing

		# Update sticky state for the next tick
		self._last_sign = cur_eff
