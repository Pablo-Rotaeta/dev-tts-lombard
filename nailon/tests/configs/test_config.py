from nailon.configs.config import ProcessingConfig

def test_processing_config_defaults():
	cfg = ProcessingConfig()

	# Basic field defaults
	if cfg.sample.rate != 16000:
		raise ValueError("Default sample rate should be 16000")
	if cfg.buffer.size != 8:
		raise ValueError("Default buffer size should be 8")
	if cfg.source.type != "wave":
		raise ValueError("Default source type should be 'wave'")

	# Resolved buffer/cast info
	info = cfg.resolved_info

	# Check that expected keys exist
	for key in ("input", "processing", "output"):
		if key not in info:
			raise ValueError(f"Missing dtype role: {key}")

	# Check expected backend/casting types
	if info["input"]["buffer"] != 'h':
		raise ValueError("Input buffer type should be 'h' (int16 for array)")
	if info["processing"]["cast"](-1.23) != float(-1.23):
		raise ValueError("Processing cast did not match float conversion")
