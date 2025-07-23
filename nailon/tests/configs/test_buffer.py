from nailon.configs.interface import BufferConfig

def test_buffer_config_defaults():
	cfg = BufferConfig()
	if cfg.size <= 0:
		raise ValueError("Buffer size must be positive")
	if cfg.backend not in ("array", "numpy"):
		raise ValueError("Unexpected buffer backend")
	if cfg.processing_dtype not in ("f32", "f64"):
		raise ValueError("Unexpected processing dtype")
