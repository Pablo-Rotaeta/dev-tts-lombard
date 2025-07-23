from nailon.configs.interface import SampleConfig

def test_sample_config_fields():
	cfg = SampleConfig()
	if cfg.rate <= 0:
		raise ValueError("Sample rate must be positive")
	if cfg.input_dtype not in ("i8", "i16", "i32", "f32", "f64"):
		raise ValueError("Unexpected input dtype")
	if cfg.output_dtype not in ("i8", "i16", "i32", "f32", "f64"):
		raise ValueError("Unexpected input dtype")
