"""
Test: ProcessingConfig default construction and resolved dtype info.

This test ensures that the default-constructed ProcessingConfig:
- Contains the expected sub-config values
- Correctly resolves dtype info for input, processing, and output
- Produces valid casting and buffer type specifiers

Note: This is not a unit test framework file — it is intended as a
lightweight test stub for manual or CI-time verification.
"""

from nailon.configs import ProcessingConfig


def test_processing_config_defaults():
	cfg = ProcessingConfig()

	# ── Check default values of top-level sub-configs ────────────────────────
	# These defaults are defined in each respective sub-config class.

	assert cfg.sample.rate == 16000, "Default sample rate should be 16000"
	assert cfg.buffer.size == 8, "Default buffer size should be 8"
	assert cfg.source.type == "wave", "Default source type should be 'wave'"

	# ── Check resolved dtype information structure ───────────────────────────
	# Should contain keys for all three dtype roles used in the pipeline.
	info = cfg.resolved_info

	for role in ("input", "processing", "output"):
		assert role in info, f"Missing dtype role: {role}"

	# ── Check specific expected resolution output ────────────────────────────
	# These assumptions are based on default dtypes: input/output = i16, processing = f32

	assert info["input"]["buffer"] == 'h', "Expected 'h' array type for input (int16)"
	assert info["input"]["cast"] == int, "Expected cast function 'int' for input"

	assert info["processing"]["cast"](-1.23) == float(-1.23), "Processing cast mismatch for float"

	# If additional checking of numpy dtypes or subtypes is needed, add below.


if __name__ == "__main__":
	test_processing_config_defaults()
	print("✓ ProcessingConfig defaults passed.")
