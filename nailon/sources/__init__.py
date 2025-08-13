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
from .callback import CallbackSource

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

# Live capture is optional; provide a helpful placeholder if import fails.
try:
	from .live import LiveSource  # type: ignore
except Exception as e:  # ModuleNotFoundError / ImportError / PortAudio load errors
	_live_import_error = e

	class LiveSource:  # type: ignore
		def __init__(self, *args, **kwargs):
			import os
			hint = ""
			if os.path.exists("/.dockerenv") and not os.path.exists("/dev/snd"):
				hint = " (running in Docker without /dev/snd; live capture is unavailable)"
			raise ImportError(
				"LiveSource requires the optional 'sounddevice' package and the PortAudio runtime. "
				f"Details: {type(_live_import_error).__name__}: {_live_import_error}{hint}"
			) from _live_import_error
			detail = f"{type(_live_import_error).__name__}: {_live_import_error}"
			raise ImportError(
				"LiveSource requires the optional 'sounddevice' package and the PortAudio "
				"runtime library inside the container. Details: " + detail
			) from _live_import_error

__all__ = [
	"SampleSource",
	"GeneratedSource",
	"WaveSource",
	"SoundfileSource",
	"LiveSource",
	"CallbackSource",
]
