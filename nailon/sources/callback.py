# nailon/sources/callback.py
"""
CallbackSource — a SampleSource that computes the next sample on demand.

Intended use
------------
Orchestrator-backed, pull-only chaining. A downstream ring requests one sample
via hop(); the ring pulls from this source; we synchronously compute the next
transformed sample and return it. No runtime push anywhere in the chain.

Contract
--------
- next_fn(): () -> int | float
	Returns the next sample. May raise StopIteration to signal end-of-stream.
- done_fn(): () -> bool      (optional)
	Lightweight exhaustion check; if omitted, .done() returns False until
	next_fn() raises StopIteration at which point .done() becomes True.

Notes
-----
- We subclass SampleSource to keep uniform lifecycle (events, close-guard).
- If you want strict integer emission, cast in next_fn(); otherwise we cast here.
"""

from __future__ import annotations

from typing import Callable, Optional, Union

from nailon.configs import ProcessingConfig
from nailon.configs.types import EventSink
from nailon.configs.errors import InvariantError
from .interface import SampleSource


Number = Union[int, float]


class CallbackSource(SampleSource):
	"""
	A thin adapter that defers sample production to Python callables.

	Args:
		next_fn: () -> int|float
		done_fn: Optional[() -> bool]
		events:  Optional event sink (wired by orchestrator; forwarded to base)
	"""

	__slots__ = ("next_fn", "done_fn", "events", "_done")

	def __init__(self, cfg: ProcessingConfig, *, next_fn: Callable[[], Number],
	             done_fn: Optional[Callable[[], bool]] = None,
	             events: Optional[EventSink] = None) -> None:
		# Explicit base-init (avoid dataclass/super() shenanigans)
		SampleSource.__init__(self, cfg, events=events)
		self.next_fn = next_fn
		self.done_fn = done_fn
		self.events  = events
		self._done   = False  # flips to True after StopIteration is observed

	def pull(self) -> int:
		"""
		Return next sample; propagate StopIteration to signal EOS.

		Hot-loop invariant: calling after close() is a fatal error.
		"""
		self._guard_open()
		try:
			val = self.next_fn()
		except StopIteration:
			self._done = True
			raise
		# Enforce integer return to match the SampleSource contract.
		# (If you need float-through, set input_dtype accordingly and emit int here.)
		if isinstance(val, bool):
			return int(val)
		if isinstance(val, int):
			return val
		return int(val)

	def done(self) -> bool:
		"""True iff stream is exhausted (observed or signalled by done_fn)."""
		if self._done:
			return True
		if self.done_fn is not None:
			try:
				return bool(self.done_fn())
			except Exception:
				# Be conservative: if done_fn misbehaves, treat as not done
				return False
		return False

	def close(self) -> None:
		"""Idempotent; marks the source closed. Further pull() is an invariant breach."""
		if not self._closed:
			self._closed = True
