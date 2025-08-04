"""
Test: SampleConfig defaults and field behaviour.

This test ensures that SampleConfig:
- Provides expected default values
- Accepts overrides via constructor
- Validates dtype strings (if/when validation is added)

This is a standalone test script — not a framework test.
"""

from nailon.configs import SampleConfig


def test_sample_config_defaults():
	# ── Check default field values ──────────────────────────────────────────
	cfg = SampleConfig()
	assert cfg.rate == 16000, "Default sample rate should be 16000"
	assert cfg.input_dtype == "i16", "Default input_dtype should be 'i16'"
	assert cfg.output_dtype == "f64", "Default output_dtype should be 'f64'"

	# ── Check override support ──────────────────────────────────────────────
	cfg2 = SampleConfig(rate=8000, input_dtype="i8", output_dtype="f32")
	assert cfg2.rate == 8000, "Custom rate not set correctly"
	assert cfg2.input_dtype == "i8", "Custom input_dtype not set correctly"
	assert cfg2.output_dtype == "f32", "Custom output_dtype not set correctly"


if __name__ == "__main__":
	test_sample_config_defaults()
	print("SampleConfig test passed.")
