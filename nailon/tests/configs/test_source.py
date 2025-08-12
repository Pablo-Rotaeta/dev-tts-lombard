"""
Test: SourceConfig defaults, overrides, and build-time validation.

Objectives:
	- Verify defaults are well-formed for the *declared* source type
	- Verify keyword-only overrides for file-based and generated sources
	- Verify validation rejects unsupported/ill-formed configurations

Style:
	Standalone script (no test framework). Run as:
		python -m nailon.tests.test_source_config
	or:
		python nailon/tests/test_source_config.py
"""

from nailon.configs import SourceConfig, ConfigError


def test_defaults_envelope():
	"""Defaults illustrate a file-based envelope (no I/O performed here)."""
	cfg = SourceConfig()

	# Accepted source kinds in this codebase
	assert cfg.type in {"wave", "soundfile", "generated"}, f"Unexpected source type: {cfg.type!r}"

	if cfg.type in {"wave", "soundfile"}:
		# For file-based types, only structural checks apply here
		assert isinstance(cfg.input_filename, str) and cfg.input_filename, "input_filename must be a non-empty string"
	else:
		# For generated defaults (not the current default), freq/amplitude would be relevant
		assert cfg.signal in {"sine", "noise"}, f"Unexpected generated signal: {cfg.signal!r}"

	# max_samples contract: None or positive int
	assert (cfg.max_samples is None) or (isinstance(cfg.max_samples, int) and cfg.max_samples > 0), \
		"max_samples must be None or a positive int"


def test_generated_ok_configs():
	"""Generated sine/noise with valid parameters should construct."""
	# Sine: freq > 0, amplitude > 0
	cfg_sine = SourceConfig(type="generated", signal="sine", freq=440.0, amplitude=12000, max_samples=8000)
	assert cfg_sine.type == "generated" and cfg_sine.signal == "sine"
	assert cfg_sine.freq > 0 and isinstance(cfg_sine.amplitude, int) and cfg_sine.amplitude > 0
	assert cfg_sine.max_samples == 8000

	# Noise: amplitude > 0; freq irrelevant
	cfg_noise = SourceConfig(type="generated", signal="noise", amplitude=5000, max_samples=1000)
	assert cfg_noise.signal == "noise"
	assert isinstance(cfg_noise.amplitude, int) and cfg_noise.amplitude > 0
	assert cfg_noise.max_samples == 1000


def test_wave_ok_config():
	"""Wave file config should accept a non-empty filename."""
	cfg = SourceConfig(type="wave", input_filename="example.wav")
	assert cfg.type == "wave" and isinstance(cfg.input_filename, str) and cfg.input_filename


def test_expected_validation_errors():
	"""Invalid shapes/values must raise ConfigError (or TypeError for kw-only)."""
	# Unsupported source type
	try:
		SourceConfig(type="live")
		assert False, "unsupported source type must raise"
	except ConfigError:
		pass

	# Keyword-only enforced
	try:
		SourceConfig("wave")  # type: ignore[positional-only]
		assert False, "positional construction must raise TypeError"
	except TypeError:
		pass

	# File-based with empty filename
	try:
		SourceConfig(type="wave", input_filename="")
		assert False, "empty filename must raise for file-based sources"
	except ConfigError:
		pass

	# Generated with unsupported signal
	try:
		SourceConfig(type="generated", signal="triangle", amplitude=1000)
		assert False, "unsupported generated signal must raise"
	except ConfigError:
		pass

	# Sine with non-positive frequency
	try:
		SourceConfig(type="generated", signal="sine", freq=0, amplitude=1)
		assert False, "freq<=0 must raise for sine"
	except ConfigError:
		pass

	# Non-positive amplitude
	try:
		SourceConfig(type="generated", signal="noise", amplitude=0)
		assert False, "non-positive amplitude must raise"
	except ConfigError:
		pass

	# max_samples must be None or positive int
	try:
		SourceConfig(type="generated", signal="noise", amplitude=1, max_samples=0)
		assert False, "max_samples=0 must raise"
	except ConfigError:
		pass
	try:
		SourceConfig(type="generated", signal="noise", amplitude=1, max_samples=-5)
		assert False, "negative max_samples must raise"
	except ConfigError:
		pass
	try:
		SourceConfig(type="generated", signal="noise", amplitude=1, max_samples=3.14)  # type: ignore[arg-type]
		assert False, "non-int max_samples must raise"
	except ConfigError:
		pass


if __name__ == "__main__":
	test_defaults_envelope()
	test_generated_ok_configs()
	test_wave_ok_config()
	test_expected_validation_errors()
	print("OK: SourceConfig defaults, overrides, and validation")
