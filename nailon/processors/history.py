# nailon/processors/history.py
"""
HistoryView — read-only, peek-capable view over an in-memory history.

Purpose
-------
Used during *prefill* passes for transformed rings: processors that expect a
buffer-like interface (not just raw arrays) can read a history-only view with
peek semantics identical to SampleBuffer.peek():

	peek(0) == newest
	peek(k) == k steps back (0 <= k < len(history))

Design
------
- Stores a copy/reference to values oldest→newest.
- Provides len(), iteration (oldest→newest), and peek().
- Out-of-bounds is a fatal build-time error and raises InvariantError.
"""

from __future__ import annotations

from typing import Iterable, Iterator, Sequence

from nailon.configs.errors import InvariantError


class HistoryView:
	"""Tiny read-only adapter with SampleBuffer-like peek semantics."""

	def __init__(self, history: Sequence[float] | Iterable[float]):
		# Accept any iterable, materialise once in the builder path.
		self._data = list(history)  # oldest → newest

	def __len__(self) -> int:
		return len(self._data)

	def __iter__(self) -> Iterator[float]:
		return iter(self._data)

	def peek(self, offset: int = 0) -> float:
		"""
		Return the value `offset` steps before newest (0=newest).

		Raises:
			InvariantError for negative or out-of-range offsets.
		"""
		n = len(self._data)
		if offset < 0 or offset >= n:
			raise InvariantError(
                message=f"HistoryView.peek offset {offset} out of bounds (0–{n-1})",
                component="HistoryView",
                context={"offset": offset, "size": n},
            )
		return self._data[-1 - offset]
