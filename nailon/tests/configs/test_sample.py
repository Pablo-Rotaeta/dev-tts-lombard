"""
Test: SampleConfig defaults, overrides, and build-time validation.

This test ensures that SampleConfig:
- Provides expected default values
- Accepts explicit keyword overrides
- Enforces keyword-only construction (no positional args)
- Validates dtype strings and rate at construction time

Style:
	Standalone script (no framework). Run as:
		python -m nailon.tests.test_sample_config
	or:
		python nailon/tests/test_sample_config.py
"""

from nailon.configs import SampleConfig, ConfigError


def test_sample_config_defaults_and_overrides():
	# ── Defaults ───────────────────────────────────────────────────────────
	cfg = SampleConfig()
	assert cfg.rate == 16000, "Default sample rate should be 16000"
	assert cfg.input_dtype == "i16", "Default input_dtype should be 'i16'"
	assert cfg.output_dtype == "f64", "Default output_dtype should be 'f64'"

	# ── Keyword-only overrides ─────────────────────────────────────────────
	cfg2 = SampleConfig(rate=8000, input_dtype="i8", output_dtype="f32")
	assert cfg2.rate == 8000, "Custom rate not set correctly"
	assert cfg2.input_dtype == "i8", "Custom input_dtype not set correctly"
	assert cfg2.output_dtype == "f32", "Custom output_dtype not set correctly"


def test_sample_config_validation_errors():
	# ── Rate must be positive int ──────────────────────────────────────────
	try:
		SampleConfig(rate=0)
		assert False, "rate=0 must raise ConfigError"
	except ConfigError:
		pass

	try:
		SampleConfig(rate=-1)
		assert False, "negative rate must raise ConfigError"
	except ConfigError:
		pass

	# ── Dtype labels must be from the documented sets ──────────────────────
	try:
		SampleConfig(input_dtype="x99")
		assert False, "unsupported input dtype must raise ConfigError"
	except ConfigError:
		pass

	try:
		SampleConfig(output_dtype="q16")
		assert False, "unsupported output dtype must raise ConfigError"
	except ConfigError:
		pass


def test_keyword_only_enforced():
	# Positional construction should fail (kw_only=True).
	try:
		SampleConfig(48000, "i16", "f64")  # type: ignore[positional-only]
		assert False, "positional construction must raise TypeError"
	except TypeError:
		pass


if __name__ == "__main__":
	test_sample_config_defaults_and_overrides()
	test_sample_config_validation_errors()
	test_keyword_only_enforced()
	print("OK: SampleConfig defaults, overrides, keyword-only, and validation")
