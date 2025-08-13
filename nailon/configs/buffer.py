# nailon/configs/buffer.py
"""
BufferConfig — ring buffer backend, processing dtype, and prefill policy.

Design goals:
	- Keep the runtime hot path branch-free: all decisions are made here.
	- Avoid hidden dependencies: "array" is the baseline; "numpy" is optional.
	- Make numeric semantics explicit: processing dtype is set here.
	- Declare how the buffer expects to be initialised (prefill policy).

Prefill policy:
	- "mirror"   : the buffer will pull from its source during construction and
	               create its own synthetic history (dual-inverted prefill).
	- "external" : during prefill the buffer will NOT pull; the coordinator must
	               provide a full fake history (size values, oldest→newest).
	               At runtime the buffer still pulls from its source (e.g., CallbackSource).

Validation happens once at construction; no checks in the hot loop.
"""

from dataclasses import dataclass
from .errors import ConfigError

_ALLOWED_BACKENDS      = {"array", "numpy"}
_ALLOWED_PROC_DTYPES   = {"f32", "f64"}
_ALLOWED_PREFILL_MODES = {"mirror", "external"}


@dataclass(kw_only=True, slots=True)
class BufferConfig:
	"""
	Ring buffer configuration (validated once at build-time).

	Attributes:
		size: Buffer length in samples (must be > 0).
		backend: "array" (minimal deps) or "numpy" (optional vector ops).
		processing_dtype: Internal dtype seen by processors ("f32" or "f64").
		prefill: "mirror" (self-prefill from source) or "external" (coordinator seeds).

	Notes:
		Normalisation/scaling from input dtype to processing dtype occurs
		inside the buffer implementation, not here.
	"""
	size: int = 8
	backend: str = "array"
	processing_dtype: str = "f64"
	prefill: str = "mirror"

	def __post_init__(self) -> None:
		# -- why: zero/negative sizes cannot yield a valid sliding history
		if not isinstance(self.size, int):
			raise ConfigError.type_error(
				component="BufferConfig",
				field="size",
				value=repr(self.size),
				expected="int > 0",
			)
		if self.size <= 0:
			raise ConfigError.out_of_range(
				component="BufferConfig",
				field="size",
				value=self.size,
				min=1,
			)

		# -- why: keep accepted backends explicit; prevents silent fallbacks
		if self.backend not in _ALLOWED_BACKENDS:
			raise ConfigError.unsupported_value(
				component="BufferConfig",
				field="backend",
				value=self.backend,
				allowed=sorted(_ALLOWED_BACKENDS),
			)

		# -- why: only floats are permitted as processing dtype today
		if self.processing_dtype not in _ALLOWED_PROC_DTYPES:
			raise ConfigError.unsupported_value(
				component="BufferConfig",
				field="processing_dtype",
				value=self.processing_dtype,
				allowed=sorted(_ALLOWED_PROC_DTYPES),
			)

		# -- why: construction-time declaration avoids accidental pull/seed mismatch
		if self.prefill not in _ALLOWED_PREFILL_MODES:
			raise ConfigError.unsupported_value(
				component="BufferConfig",
				field="prefill",
				value=self.prefill,
				allowed=sorted(_ALLOWED_PREFILL_MODES),
			)

	def __str__(self) -> str:
		return (
			f"BufferConfig(size={self.size}, backend='{self.backend}', "
			f"processing_dtype='{self.processing_dtype}', prefill='{self.prefill}')"
		)
