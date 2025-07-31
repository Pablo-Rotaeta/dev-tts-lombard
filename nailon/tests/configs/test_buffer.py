"""
Test: BufferConfig default values and field acceptance.

Ensures the BufferConfig provides valid defaults and accepts overrides.

This is a direct test script, not a framework test.
"""

from nailon.configs import BufferConfig


def test_buffer_config_defaults():
	cfg = BufferConfig()
	assert cfg.size > 0, "Buffer size must be positive"
	assert cfg.backend in ("array", "numpy"), "Unexpected backend"
	assert cfg.processing_dtype in ("f32", "f64"), "Unexpected dtype"

	cfg2 = BufferConfig(size=32, backend="numpy", processing_dtype="f32")
	assert cfg2.size == 32, "Override of size failed"
	assert cfg2.backend == "numpy", "Override of backend failed"
	assert cfg2.processing_dtype == "f32", "Override of dtype failed"


if __name__ == "__main__":
	test_buffer_config_defaults()
	print("BufferConfig test passed.")
