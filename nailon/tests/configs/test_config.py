# nailon/tests/test_configs_config.py

"""
Test: ProcessingConfig default construction and dtype resolution.

Verifies that:
- All subcomponents are present and correctly initialised
- Backend-specific dtype resolution works for input, processing, and output
- The cast functions behave as expected
"""

from nailon.configs import ProcessingConfig


def test_processing_config_defaults():
	cfg = ProcessingConfig()

	# ── Check presence and defaults of subcomponents ─────────────────────────
	assert cfg.sample.rate == 16000, "Sample rate default mismatch"
	assert cfg.buffer.size == 8, "Buffer size default mismatch"
	assert cfg.source.type == "wave", "Default source type should be 'wave'"

	# ── Validate dtype resolution via cfg.resolve() ──────────────────────────
	roles = {
		"input":      cfg.sample.input_dtype,
		"processing": cfg.buffer.processing_dtype,
		"output":     cfg.sample.output_dtype,
	}
	backend = cfg.buffer.backend

	for role, dtype in roles.items():
		typecode = cfg.resolve(dtype, backend, "typecode")
		cast_fn  = cfg.resolve(dtype, backend, "cast")
		subtype  = cfg.resolve(dtype, "soundfile", "subtype")

		assert isinstance(typecode, str), f"{role} typecode is not a string"
		assert callable(cast_fn), f"{role} cast is not callable"
		assert isinstance(subtype, str), f"{role} subtype is not a string"

		# Test cast function works without error
		result = cast_fn(-1.23)
		assert isinstance(result, (int, float)), f"{role} cast result has wrong type"

	print("ProcessingConfig defaults and dtype resolution passed.")


if __name__ == "__main__":
	test_processing_config_defaults()
