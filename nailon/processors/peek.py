# nailon/processors/peek.py
"""
Peek: precompute buffer values at fixed offsets into slots, once per tick.

Why not call buffer.peek(k)?
	Function calls dominate cost in CPython. This processor:
	- Reads the ring's storage directly (array/ndarray) with computed indices.
	- Uses a bitmask when buffer.size is power-of-two, else modulo.
	- Amortises overhead: one .update() writes many offsets.

Slots:
	provides: ("peek_<k1>", "peek_<k2>", ...)

Hint:
	history_depth_hint() returns max(offsets)+1 so the builder can right-size.
"""

from __future__ import annotations

from typing import Tuple
from .interface import Processor


class Peek(Processor):
	def __init__(self, offsets: Tuple[int, ...]):
		self._offs = tuple(int(k) for k in offsets)

	def requires(self) -> tuple[str, ...]:
		return ()  # buffer-only reader

	def provides(self) -> tuple[str, ...]:
		return tuple(f"peek_{k}" for k in self._offs)

	def history_depth_hint(self) -> int:
		return (max(self._offs) + 1) if self._offs else 0

	def bind(self, *, buffer, slots) -> None:
		super().bind(buffer=buffer, slots=slots)
		# Cache direct storage + ring metadata to avoid attribute lookups
		self._storage = buffer.buffer        # array.array or np.ndarray
		self._size = buffer.size
		self._head_idx_attr = "write_index"  # newest is write_index-1
		# Power-of-two optimisation (mask instead of %)
		sz = self._size
		self._mask = (sz - 1) if (sz & (sz - 1)) == 0 else None
		# Local copies to keep the tight loop lean
		self._widx_local = tuple(self._widx)
		self._offs_local = self._offs

	def update(self) -> None:
		storage = self._storage
		size = self._size
		mask = self._mask
		# newest element is at write_index - 1 (modulo size)
		head = getattr(self._buf, self._head_idx_attr) - 1
		vals = self._vals
		if mask is not None:
			for k, wi in zip(self._offs_local, self._widx_local):
				vals[wi] = storage[(head - k) & mask]
		else:
			for k, wi in zip(self._offs_local, self._widx_local):
				vals[wi] = storage[(head - k) % size]
