from nailon.configs.interface import FeatureConfig

def test_feature_config_window_sizes():
	cfg = FeatureConfig()
	if not all(isinstance(w, int) and w > 0 for w in cfg.window_sizes):
		raise ValueError("All window sizes must be positive integers")
