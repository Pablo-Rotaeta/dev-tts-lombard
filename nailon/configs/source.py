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
from .errors import ConfigError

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
			raise ConfigError.unsupported_value(
				component="SourceConfig", field="type", value=self.type, allowed=sorted(_ALLOWED_SOURCE_TYPES)
			)

		# -- why: negative/zero caps are configuration mistakes
		if self.max_samples is not None:
			if not isinstance(self.max_samples, int):
				raise ConfigError(
					code="CONFIG/TYPE_ERROR",
					message="SourceConfig.max_samples must be an int or None",
					component="SourceConfig",
					field="max_samples",
					value=repr(self.max_samples),
					context={"expected": "positive int or None"},
				)
			if self.max_samples <= 0:
				raise ConfigError.out_of_range(
					component="SourceConfig", field="max_samples", value=self.max_samples, min=1
				)

		if self.type in {"wave", "soundfile"}:
			# -- why: defer filesystem checks; ensure the field is structurally valid
			if not isinstance(self.input_filename, str) or not self.input_filename:
				raise ConfigError(
					code="CONFIG/TYPE_ERROR",
					message="SourceConfig.input_filename must be a non-empty string for file sources",
					component="SourceConfig",
					field="input_filename",
					value=repr(self.input_filename),
					context={"expected": "non-empty str"},
				)
			return  # generated-only fields are irrelevant for file-based sources

		# generated source
		if self.signal not in _ALLOWED_SIGNALS:
			raise ConfigError.unsupported_value(
				component="SourceConfig", field="signal", value=self.signal, allowed=sorted(_ALLOWED_SIGNALS)
			)
		if self.signal == "sine":
			# -- why: sine with non-positive frequency is undefined
			if not isinstance(self.freq, (int, float)):
				raise ConfigError(
					code="CONFIG/TYPE_ERROR",
					message="SourceConfig.freq must be a number for 'sine'",
					component="SourceConfig",
					field="freq",
					value=repr(self.freq),
					context={"expected": "> 0"},
				)
			if self.freq <= 0:
				raise ConfigError.out_of_range(
					component="SourceConfig", field="freq", value=self.freq, min=0
				)
		# -- why: amplitude is an integer count in raw input dtype space
		if not isinstance(self.amplitude, int):
			raise ConfigError(
				code="CONFIG/TYPE_ERROR",
				message="SourceConfig.amplitude must be an int",
				component="SourceConfig",
				field="amplitude",
				value=repr(self.amplitude),
				context={"expected": "positive int"},
			)
		if self.amplitude <= 0:
			raise ConfigError.out_of_range(
				component="SourceConfig", field="amplitude", value=self.amplitude, min=1
			)
