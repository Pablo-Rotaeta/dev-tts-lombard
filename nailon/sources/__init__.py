# nailon/sources/__init__.py
"""
`sources/` — Sample-by-sample input providers for Nailon.

Public contract
---------------
Each source implements:
	- pull() -> int
	- done() -> bool
	- close() -> None

Notes
-----
* No asyncio inside sources; an optional event sink can be injected by the orchestrator.
* Constructors raise ConfigError for build-time issues; hot-loop violations raise InvariantError.
"""

from .interface import SampleSource
from .generated import GeneratedSource
from .wave import WaveSource

# Soundfile is optional; provide a helpful placeholder if import fails.
try:
	from .soundfile import SoundfileSource  # type: ignore
except Exception as e:  # ModuleNotFoundError / ImportError / other import-time failures
	_soundfile_import_error = e

	class SoundfileSource:  # type: ignore
		"""
		Placeholder for the optional Soundfile-based source.

		Install the `soundfile` package (and libsndfile) to use this source,
		or use WaveSource instead.
		"""
		def __init__(self, *args, **kwargs):
			raise ImportError(
				"SoundfileSource requires the optional 'soundfile' package; "
				"install it (and libsndfile) or use WaveSource instead."
			) from _soundfile_import_error

__all__ = [
	"SampleSource",
	"GeneratedSource",
	"WaveSource",
	"SoundfileSource",
]
