# nailon/configs/types.py
"""
Shared type aliases and lightweight protocols for Nailon.

This module is intentionally dependency-free and import-light.
"""

from __future__ import annotations

from typing import Tuple, Protocol, TYPE_CHECKING

# ── Aliases ──────────────────────────────────────────────────────────────────

WindowSizes = Tuple[int, ...]
"""Immutable sequence of window lengths (in samples or ticks).

Why tuple?
	- Tuples are smaller than lists and faster to iterate (micro benefit).
	- Immutable by default → reduces accidental mutation in runtime code.
Where used?
	- Currently `FeatureConfig.window_sizes`, but exposed here to encourage
	  reuse by processors or builders that share the same contract.
"""

# ── Protocols ────────────────────────────────────────────────────────────────
# Note: use a forward reference to avoid circular import with feedback.py.

if TYPE_CHECKING:
	from .feedback import Feedback  # only for type checking

class EventSink(Protocol):
	"""
	Minimal sink interface injected by the orchestrator.

	Components call `emit(Feedback)` at build/startup time to report
	non-fatal notes (INFO/WARNING/etc.). Implementations are free to ship
	these over MQTT, log them, or drop them.
	"""
	def emit(self, fb: "Feedback") -> None: ...
