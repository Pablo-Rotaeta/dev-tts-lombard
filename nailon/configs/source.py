# nailon/configs/source.py
"""
SourceConfig — input source selection and parameters.

Design goals:
	- Single declarative envelope to match the TOML/MQTT model.
	- Leaf source implementations ignore irrelevant fields.
	- Validate *only* what we can know from this envelope.

Why not open files here?
	- Keep config construction side-effect free. Actual I/O happens when the
	  coordinator instantiates the chosen source.
"""

from dataclasses import dataclass
from typing import Optional

_ALLOWED_SOURCE_TYPES = {"wave", "soundfile", "generated"}
_ALLOWED_SIGNALS = {"sine", "noise"}


@dataclass(kw_only=True, slots=True)
class SourceConfig:
	"""
	Input source configuration (validated once at build-time).

	Attributes:
		type: "wave" | "soundfile" | "generated".
		input_filename: Path for file-based sources (wave/soundfile).
		signal: For generated sources ("sine", "noise", ...).
		freq: Frequency in Hz (used by certain generated signals).
		amplitude: Peak amplitude before normalisation (generated).
		max_samples: Optional cap on output length; None for unlimited.

	Validation focuses on structural sanity, not capabilities of the runtime
	(e.g., file existence). Those checks belong in the source constructor.
	"""
	type: str = "wave"
	input_filename: str = "test_signal.wav"
	signal: str = "sine"
	freq: float = 440.0
	amplitude: int = 12000
	max_samples: Optional[int] = None

	def __post_init__(self) -> None:
		# -- why: keep the accepted set explicit and documented
		if self.type not in _ALLOWED_SOURCE_TYPES:
			raise ValueError(f"SourceConfig.type unsupported: {self.type!r}")

		# -- why: negative/zero caps are configuration mistakes
		if self.max_samples is not None:
			if not isinstance(self.max_samples, int) or self.max_samples <= 0:
				raise ValueError("SourceConfig.max_samples must be None or a positive int")

		if self.type in {"wave", "soundfile"}:
			# -- why: defer filesystem checks; ensure the field is structurally valid
			if not isinstance(self.input_filename, str) or not self.input_filename:
				raise ValueError("SourceConfig.input_filename must be a non-empty string for file sources")
			return  # generated-only fields are irrelevant for file-based sources

		# generated source
		if self.signal not in _ALLOWED_SIGNALS:
			raise ValueError(f"SourceConfig.signal unsupported for generated source: {self.signal!r}")
		if self.signal == "sine":
			# -- why: sine with non-positive frequency is undefined
			if not (isinstance(self.freq, (int, float)) and self.freq > 0):
				raise ValueError("SourceConfig.freq must be > 0 for 'sine'")
		# -- why: amplitude is an integer count in raw input dtype space
		if not isinstance(self.amplitude, int) or self.amplitude <= 0:
			raise ValueError("SourceConfig.amplitude must be a positive int")
