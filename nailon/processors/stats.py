# nailon/processors/stats.py
"""
OnlineStats — running descriptive statistics with zero returns (slot-bank I/O).

What it does
------------
Computes a selectable mix of **global**, **fixed-window**, and **exponential-decay**
statistics per tick, writing results into the shared SlotBank. Nothing is
returned from `update()`.

Metrics supported
-----------------
Global (all samples so far, Welford):
	- mean, var, std, stderr

Fixed windows (size W, O(1) update via sliding sum/sumsq):
	- mean, var, std
	Requires access to the outgoing sample each tick. We don’t call
	`buffer.peek()` directly here; instead we require a precomputed slot
	from the Peek processor:
		window W   →   requires("peek_{W-1}")
	(The outgoing element is the *oldest inside the current window*, i.e.
	 offset W-1. Using W would be off by one and collapses the variance.)

Exponential decay (EMA with half-life h):
	- mean, var, std
	α = 1 − 2^(−1/h). We track E[x] and E[x²]; var = E[x²] − E[x]².

Contract (build-time)
---------------------
- `requires()` lists slot names we read:
	("current", "peek_{W-1}" for each configured window)
- `provides()` lists slot names we write (determined by selected metrics).
- `bind(buffer, slots)` compiles name→index once and seeds internal state:
	* window sums from the ring’s live history (peek(0..W-1))
	* EMA means/second moments from the current value
- No runtime validation; hot loop is straight-line arithmetic.

Notes
-----
- If you request `stderr` but not `std`, we still compute `std` internally;
  we only *write* the slots asked for.
- Tiny negative variances (<1e-18) from float error are clamped to 0.
"""

from __future__ import annotations

from math import sqrt
from typing import Dict, Tuple

from .interface import Processor


def _is_intish(x: float) -> bool:
	"""Return True if x prints like an int (for EMA tag formatting)."""
	return float(int(x)) == float(x)


def _label_h(h: float) -> str:
	"""Make a compact label for half-life values (8.0 → '8', 3.5 → '3.5')."""
	return str(int(h)) if _is_intish(h) else str(h).rstrip("0").rstrip(".")


class OnlineStats(Processor):
	"""
	Running descriptive stats (global / windowed / EMA).

	Configure once at construction by selecting which metric families to emit.
	All required intermediate values are computed and, where sensible, written
	as public slots too (e.g., requesting windowed std implies a windowed mean
	computation; both can be published if asked for).

	Parameters
	----------
	global_metrics : tuple[str, ...]
	    Any of: ("mean", "var", "std", "stderr")
	windows : tuple[int, ...]
	    Window sizes for sliding stats. For each W we require "peek_{W-1}".
	window_metrics : tuple[str, ...]
	    Any of: ("mean", "var", "std") for each window W.
	half_lives : tuple[float, ...]
	    EMA half-lives h; α = 1 − 2^(−1/h).
	decay_metrics : tuple[str, ...]
	    Any of: ("mean", "var", "std") per half-life.

	Runtime
	-------
	- Read “current” from slots each tick.
	- Read outgoing elements for each window from their peek slots.
	- Write results into slots; return None.
	"""

	def __init__(
		self,
		*,
		global_metrics: Tuple[str, ...] = ("mean", "std"),
		windows: Tuple[int, ...] = (),
		window_metrics: Tuple[str, ...] = ("mean", "std"),
		half_lives: Tuple[float, ...] = (),
		decay_metrics: Tuple[str, ...] = ("mean", "std"),
	):
		# Configuration (immutable once constructed)
		self._g_metrics = tuple(global_metrics)
		self._windows = tuple(int(w) for w in windows)
		self._w_metrics = tuple(window_metrics)
		self._half_lives = tuple(float(h) for h in half_lives)
		self._d_metrics = tuple(decay_metrics)

		# Global (Welford)
		self._n = 0
		self._mean = 0.0
		self._M2 = 0.0

		# Windows: sums over last W values
		self._w_sum: Dict[int, float] = {}
		self._w_sumsq: Dict[int, float] = {}
		self._w_last_out: Dict[int, float] = {}

		# EMA per half-life: track E[x], E[x²]
		self._ema_mean: Dict[float, float] = {}
		self._ema_q: Dict[float, float] = {}
		self._alpha: Dict[float, float] = {}

		# Compiled indices (set in bind)
		self._rid: Dict[str, int] = {}
		self._wid: Dict[str, int] = {}
		self._rid_cur: int = -1
		self._rid_peek: Dict[int, int] = {}  # window W -> read index for "peek_{W-1}"

	# ---- Build-time declarations ----------------------------------------

	def requires(self) -> Tuple[str, ...]:
		"""
		Slot names read each tick.

		Always:
		  - "current"
		For each window W:
		  - "peek_{W-1}" (outgoing oldest-in-window value)
		"""
		needs = ["current"]
		for W in self._windows:
			needs.append(f"peek_{W-1}")
		return tuple(needs)

	def provides(self) -> Tuple[str, ...]:
		"""
		Slot names written each tick.

		Computed from requested families. We only *write* what was requested,
		though some intermediate values may be computed internally.
		"""
		out: list[str] = []

		# Global
		if "mean" in self._g_metrics: out.append("mean")
		if "var"  in self._g_metrics: out.append("var")
		if "std"  in self._g_metrics: out.append("std")
		if "stderr" in self._g_metrics:
			# We'll compute std internally if needed; only publish if requested.
			if "std" not in self._g_metrics:
				out.append("std")
			out.append("stderr")

		# Windowed
		for W in self._windows:
			if "mean" in self._w_metrics: out.append(f"w{W}_mean")
			if "var"  in self._w_metrics: out.append(f"w{W}_var")
			if "std"  in self._w_metrics: out.append(f"w{W}_std")

		# EMA
		for h in self._half_lives:
			tag = _label_h(h)
			if "mean" in self._d_metrics: out.append(f"ema{tag}_mean")
			if "var"  in self._d_metrics: out.append(f"ema{tag}_var")
			if "std"  in self._d_metrics: out.append(f"ema{tag}_std")

		return tuple(out)

	# ---- Bind (once) -----------------------------------------------------

	def bind(self, *, buffer, slots) -> None:
		"""
		Compile name→index, cache buffer/slots, and seed internal state.

		Seeding:
		  - Windows: sum/sumsq from current ring history (peek 0..W-1).
		  - EMA: initialise E[x] and E[x²] from the current sample.
		"""
		super().bind(buffer=buffer, slots=slots)

		# Name→index maps aligned with requires()/provides()
		req = tuple(self.requires())
		prov = tuple(self.provides())
		self._rid = {name: idx for name, idx in zip(req, self._ridx)}
		self._wid = {name: idx for name, idx in zip(prov, self._widx)}
		self._rid_cur = self._rid["current"]
		self._rid_peek = {W: self._rid[f"peek_{W-1}"] for W in self._windows}

		# Seed window sums from ring history
		for W in self._windows:
			s = 0.0
			ss = 0.0
			for k in range(W):
				v = float(self._buf.peek(k))  # offsets 0..W-1 are inside the window
				s += v
				ss += v * v
			self._w_sum[W] = s
			self._w_sumsq[W] = ss

		# Initialise last_out for each window to the current sample so first update leaves sums unchanged
		for W in self._windows:
			self._w_last_out[W] = float(self._buf.peek(0))

		# Seed EMA at current sample
		cur0 = float(self._buf.peek(0))
		for h in self._half_lives:
			alpha = 1.0 - pow(2.0, -1.0 / float(h))
			self._alpha[h] = alpha
			self._ema_mean[h] = cur0
			self._ema_q[h] = cur0 * cur0

	# ---- Hot loop --------------------------------------------------------

	def update(self) -> None:
		"""Process one tick: read slots, update stats, write slots. No return."""
		vals = self._vals
		x = float(vals[self._rid_cur])

		# Global (Welford)
		n = self._n + 1
		delta = x - self._mean
		mean = self._mean + (delta / n)
		M2 = self._M2 + delta * (x - mean)
		self._n, self._mean, self._M2 = n, mean, M2

		if "mean" in self._g_metrics and "mean" in self._wid:
			vals[self._wid["mean"]] = mean

		var = (M2 / (n - 1)) if n > 1 else 0.0
		if "var" in self._g_metrics and "var" in self._wid:
			vals[self._wid["var"]] = var

		# std may be needed by stderr even if not requested explicitly
		if ("std" in self._g_metrics) or (("stderr" in self._g_metrics) and "std" in self._wid):
			std = sqrt(var) if var > 0.0 else 0.0
			if "std" in self._wid:
				vals[self._wid["std"]] = std

		if "stderr" in self._g_metrics and "stderr" in self._wid:
			stderr = (sqrt(var) / sqrt(n)) if n > 0 else 0.0
			vals[self._wid["stderr"]] = stderr

		# Windowed (sliding)
		for W in self._windows:
			# Advance sums to current window using previous tick's outgoing element.
			# On the first tick after bind, _w_last_out[W] is initialised to x(0),
			# so this keeps the sums unchanged (s := s).
			s_prev = self._w_sum[W]
			ss_prev = self._w_sumsq[W]
			last_out = self._w_last_out[W]
			s = s_prev + x - last_out
			ss = ss_prev + x * x - last_out * last_out
			self._w_sum[W] = s
			self._w_sumsq[W] = ss
			# Compute and write metrics for the *current* window
			if "mean" in self._w_metrics:
				vals[self._wid[f"w{W}_mean"]] = s / W
			if ("var" in self._w_metrics) or ("std" in self._w_metrics):
				mw = s / W
				vw = (ss / W) - (mw * mw)
				if vw < 0.0 and vw > -1e-18:
					vw = 0.0
				if "var" in self._w_metrics:
					vals[self._wid[f"w{W}_var"]] = vw
				if "std" in self._w_metrics:
					vals[self._wid[f"w{W}_std"]] = sqrt(vw) if vw > 0.0 else 0.0
			# Update last_out for the next tick from the *current* window's oldest element
			self._w_last_out[W] = float(vals[self._rid_peek[W]])

		# EMA
		for h in self._half_lives:
			a = self._alpha[h]
			m_prev = self._ema_mean[h]
			q_prev = self._ema_q[h]
			m = (1.0 - a) * m_prev + a * x
			q = (1.0 - a) * q_prev + a * (x * x)
			self._ema_mean[h] = m
			self._ema_q[h] = q

			tag = _label_h(h)
			if "mean" in self._d_metrics:
				vals[self._wid[f"ema{tag}_mean"]] = m
			if ("var" in self._d_metrics) or ("std" in self._d_metrics):
				v = q - m * m
				if v < 0.0 and v > -1e-18:
					v = 0.0
				if "var" in self._d_metrics:
					vals[self._wid[f"ema{tag}_var"]] = v
				if "std" in self._d_metrics:
					vals[self._wid[f"ema{tag}_std"]] = sqrt(v) if v > 0.0 else 0.0
