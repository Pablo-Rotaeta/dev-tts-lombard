from nailon.configs.interface import SourceConfig

def test_source_config_defaults():
	cfg = SourceConfig()
	if cfg.type not in ("wave", "soundfile", "generated", "live"):
		raise ValueError("Unsupported default source type")
	if cfg.signal not in ("sine", "noise"):
		raise ValueError("Unexpected default signal type")
	if cfg.freq <= 0:
		raise ValueError("Frequency must be positive")
	if cfg.amplitude <= 0:
		raise ValueError("Amplitude must be positive")
