# nailon/processors/delta.py
"""
DeltaStats — per-sample delta/sign/zero-crossing features (no returns).

Purpose
-------
Compute small delta-based features early so downstream processors can reuse them.

Sign-change semantics
---------------------
We treat "0 as positive" **for sign-change only**. That is:
	- (-) → 0 and 0 → (-)   count as sign changes
	- (+) ↔ 0               do *not* count as sign changes
Zero-crossing still flags transitions to/from 0 and through 0 in the usual way.

Slots
-----
requires(): ("current", "prev")
provides(): (
	"delta", "abs_delta", "delta_sign",
	"cur_sign", "prev_sign",
	"sign_change", "zero_crossing", "is_identical",
)
"""

from __future__ import annotations

from typing import Tuple
from .interface import Processor


class DeltaStats(Processor):
	def __init__(self, *, zero_eps: float = 0.0, identical_eps: float = 0.0) -> None:
		self._z = float(zero_eps)
		self._e = float(identical_eps)

	def requires(self) -> Tuple[str, ...]:
		return ("current", "prev")

	def provides(self) -> Tuple[str, ...]:
		return (
			"delta",
			"abs_delta",
			"delta_sign",
			"cur_sign",
			"prev_sign",
			"sign_change",
			"zero_crossing",
			"is_identical",
		)

	def history_depth_hint(self) -> int:
		return 1

	def bind(self, *, buffer, slots) -> None:
		super().bind(buffer=buffer, slots=slots)
		r = self._ridx
		w = self._widx
		self._r0, self._r1 = r[0], r[1]
		(self._w_delta,
		 self._w_abs_delta,
		 self._w_delta_sign,
		 self._w_cur_sign,
		 self._w_prev_sign,
		 self._w_sign_change,
		 self._w_zero_cross,
		 self._w_identical) = w

		if self._z == 0.0 and self._e == 0.0:
			self.update = self._update_fast  # type: ignore[method-assign]
		else:
			self.update = self._update_eps   # type: ignore[method-assign]

	def update(self) -> None:
		raise NotImplementedError

	def _update_fast(self) -> None:
		vals = self._vals
		cur = vals[self._r0]
		pre = vals[self._r1]

		d = cur - pre
		vals[self._w_delta] = d
		vals[self._w_abs_delta] = -d if d < 0.0 else d

		# delta_sign
		if d > 0.0:
			ds = 1
		elif d < 0.0:
			ds = -1
		else:
			ds = 0
		vals[self._w_delta_sign] = ds

		# cur_sign, prev_sign in {-1,0,+1}
		if cur > 0.0:
			cs = 1
		elif cur < 0.0:
			cs = -1
		else:
			cs = 0
		if pre > 0.0:
			ps = 1
		elif pre < 0.0:
			ps = -1
		else:
			ps = 0
		vals[self._w_cur_sign] = cs
		vals[self._w_prev_sign] = ps

		# Treat zero as positive *for sign-change only*:
		# sign change iff one is negative and the other is non-negative
		vals[self._w_sign_change] = ((cs < 0) != (ps < 0))

		# Zero-crossing: includes transitions to/from 0 (unchanged)
		vals[self._w_zero_cross] = (cs * ps < 0) or ((cs == 0) != (ps == 0))

		# identical (exact)
		vals[self._w_identical] = (d == 0.0)

	def _update_eps(self) -> None:
		vals = self._vals
		cur = vals[self._r0]
		pre = vals[self._r1]
		z = self._z
		e = self._e

		d = cur - pre
		vals[self._w_delta] = d
		ad = -d if d < 0.0 else d
		vals[self._w_abs_delta] = ad

		# delta_sign (exact sign of delta; eps not applied here)
		if d > 0.0:
			ds = 1
		elif d < 0.0:
			ds = -1
		else:
			ds = 0
		vals[self._w_delta_sign] = ds

		# eps-aware sign(x)
		if cur >  z:
			cs = 1
		elif cur < -z:
			cs = -1
		else:
			cs = 0
		if pre >  z:
			ps = 1
		elif pre < -z:
			ps = -1
		else:
			ps = 0
		vals[self._w_cur_sign] = cs
		vals[self._w_prev_sign] = ps

		# Zero treated as positive for sign-change only
		vals[self._w_sign_change] = ((cs < 0) != (ps < 0))

		# Zero-crossing unchanged (still includes to/from 0)
		vals[self._w_zero_cross] = (cs * ps < 0) or ((cs == 0) != (ps == 0))

		# eps-aware identical
		vals[self._w_identical] = (ad <= e)
