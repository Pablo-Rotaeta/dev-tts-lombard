# nailon/demos/configs_source.py
"""
Demo: SourceConfig usage (keyword-only, validated at build-time)

Purpose
-------
Show how to construct and inspect SourceConfig for:
	- file-based sources ("wave", "soundfile")
	- generated sources ("sine", "noise")
and why we validate only what can be known at config time.

Notes
-----
This is a *demo/guide*, not canonical logic. Actual I/O (opening files,
reading devices) belongs in the concrete source implementations, not in
the config class. The coordinator/builder decides which source to
instantiate based on this declarative envelope.
"""

from nailon.configs import SourceConfig, ConfigError


def explain(cfg: SourceConfig) -> None:
	"""Print a compact summary and intent behind each field."""
	print("SourceConfig:")
	print(f"  type:           {cfg.type!r}")
	print(f"  input_filename: {cfg.input_filename!r}")
	print(f"  signal:         {cfg.signal!r}")
	print(f"  freq:           {cfg.freq!r}")
	print(f"  amplitude:      {cfg.amplitude!r}")
	print(f"  max_samples:    {cfg.max_samples!r}")

	if cfg.type in {"wave", "soundfile"}:
		print("  meaning: file-based source; 'input_filename' must name the file.")
		print("           actual file checks happen when the source is constructed.")
	else:
		print("  meaning: generated source; 'signal' selects the generator.")
		if cfg.signal == "sine":
			print("           'freq' is sine frequency in Hz; 'amplitude' is peak level.")
		else:
			print("           'amplitude' controls the generator's scale.")

	if cfg.max_samples is None:
		print("  length: unlimited (until EOF or external stop).")
	else:
		print(f"  length: capped at {cfg.max_samples} samples.")
	print()


def demo_defaults() -> None:
	"""Defaults illustrate the general envelope."""
	print("== Default envelope (file-based, wave) ==")
	cfg = SourceConfig()  # keyword-only; validated in __post_init__
	explain(cfg)


def demo_generated_sine() -> None:
	"""Generated sine: shows signal-specific fields."""
	print("== Generated sine (440 Hz) ==")
	cfg = SourceConfig(type="generated", signal="sine", freq=440.0, amplitude=12000, max_samples=8000)
	explain(cfg)


def demo_generated_noise() -> None:
	"""Generated noise: frequency is irrelevant here."""
	print("== Generated noise ==")
	cfg = SourceConfig(type="generated", signal="noise", amplitude=8000, max_samples=4000)
	explain(cfg)


def demo_wave_file() -> None:
	"""Wave file: only input_filename matters at config time."""
	print("== Wave file (filename only at config time) ==")
	cfg = SourceConfig(type="wave", input_filename="example.wav")
	explain(cfg)


def demo_expected_validation_errors() -> None:
	"""Show a couple of expected failures (build-time validation)."""
	print("== Expected validation errors ==")
	try:
		SourceConfig(type="generated", signal="sine", freq=0, amplitude=1)
		print("  ERROR: freq=0 should have raised (sine requires freq>0)")
	except ConfigError as e:
		print("  ok:", e)

	try:
		SourceConfig(type="wave", input_filename="")
		print("  ERROR: empty filename should have raised for file-based source")
	except ConfigError as e:
		print("  ok:", e)
	print()


def main() -> None:
	demo_defaults()
	demo_generated_sine()
	demo_generated_noise()
	demo_wave_file()
	demo_expected_validation_errors()


if __name__ == "__main__":
	main()
