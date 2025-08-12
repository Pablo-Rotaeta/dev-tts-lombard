# nailon/configs/buffer.py
"""
BufferConfig — ring buffer backend and processing dtype.

Design goals:
	- Keep the runtime hot path branch-free: all decisions are made here.
	- Avoid hidden dependencies: "array" is the baseline; "numpy" is optional.
	- Make numeric semantics explicit: processing dtype is set here.

Why validate here?
	These are local constraints that do not depend on other components.
"""

from dataclasses import dataclass

_ALLOWED_BACKENDS = {"array", "numpy"}
_ALLOWED_PROC_DTYPES = {"f32", "f64"}


@dataclass(kw_only=True, slots=True)
class BufferConfig:
	"""
	Ring buffer configuration (validated once at build-time).

	Attributes:
		size: Buffer length in samples (must be > 0).
		backend: "array" (minimal deps) or "numpy" (optional vector ops).
		processing_dtype: Internal dtype seen by processors ("f32" or "f64").

	Notes:
		Normalisation/scaling from input dtype to processing dtype occurs
		inside the buffer implementation, not here.
	"""
	size: int = 8
	backend: str = "array"
	processing_dtype: str = "f64"

	def __post_init__(self) -> None:
		# -- why: zero/negative sizes cannot yield a valid sliding history
		if not isinstance(self.size, int) or self.size <= 0:
			raise ValueError(f"BufferConfig.size must be a positive int, got {self.size!r}")

		# -- why: keep accepted backends explicit; prevents silent fallbacks
		if self.backend not in _ALLOWED_BACKENDS:
			raise ValueError(f"BufferConfig.backend unsupported: {self.backend!r}")

		# -- why: only floats are permitted as processing dtype today
		if self.processing_dtype not in _ALLOWED_PROC_DTYPES:
			raise ValueError(f"BufferConfig.processing_dtype unsupported: {self.processing_dtype!r}")

	def __str__(self) -> str:
		return (
			f"BufferConfig(size={self.size}, "
			f"backend='{self.backend}', processing_dtype='{self.processing_dtype}')"
		)
