# nailon/tests/test_config.py
"""
Config validation smoke tests.

Style:
	- No external test framework; plain functions with assertions.
	- Each test raises on failure and prints a single success line when run
	  as `__main__`, matching the project's lightweight test standard.

Scope:
	These tests exercise only build-time validation; they do *not* touch any
	runtime code (sources, buffers, processors).
"""

def test_sample_config_ok():
	"""SampleConfig accepts common, valid values."""
	from nailon.configs import SampleConfig
	SampleConfig(rate=48000, input_dtype="i16", output_dtype="f64")

def test_sample_config_bad():
	"""SampleConfig rejects invalid rates and unsupported dtype labels."""
	from nailon.configs import SampleConfig, ConfigError
	try:
		SampleConfig(rate=0)
		assert False, "rate=0 must raise"
	except ConfigError:
		pass
	try:
		SampleConfig(input_dtype="x99")
		assert False, "unsupported input dtype must raise"
	except ConfigError:
		pass

def test_source_config_ok_generated():
	"""Generated source with sine parameters validates."""
	from nailon.configs import SourceConfig
	SourceConfig(type="generated", signal="sine", freq=440.0, amplitude=1000)

def test_source_config_ok_file():
	"""File-based source validates presence of filename."""
	from nailon.configs import SourceConfig
	SourceConfig(type="wave", input_filename="anything.wav")

def test_source_config_bad():
	"""SourceConfig rejects unknown types, empty filenames, invalid sine params."""
	from nailon.configs import SourceConfig, ConfigError
	for bad in ("weird",):
		try:
			SourceConfig(type=bad)
			assert False, "unsupported source type must raise"
		except ConfigError:
			pass
	try:
		SourceConfig(type="wave", input_filename="")
		assert False, "empty filename must raise"
	except ConfigError:
		pass
	try:
		SourceConfig(type="generated", signal="sine", freq=0, amplitude=1)
		assert False, "freq<=0 must raise for sine"
	except ConfigError:
		pass

def test_buffer_config_ok():
	"""BufferConfig validates size, backend, and processing dtype."""
	from nailon.configs import BufferConfig
	BufferConfig(size=8, backend="array", processing_dtype="f64")

def test_buffer_config_bad():
	"""BufferConfig rejects invalid sizes/backends/dtypes."""
	from nailon.configs import BufferConfig, ConfigError
	try:
		BufferConfig(size=0)
		assert False, "size=0 must raise"
	except ConfigError:
		pass
	try:
		BufferConfig(backend="torch")  # type: ignore[arg-type]
		assert False, "unsupported backend must raise"
	except ConfigError:
		pass
	try:
		BufferConfig(processing_dtype="i16")  # type: ignore[arg-type]
		assert False, "unsupported processing dtype must raise"
	except ConfigError:
		pass

def test_feature_config_ok_and_empty_allowed():
	"""FeatureConfig accepts empty and tuple inputs."""
	from nailon.configs import FeatureConfig
	FeatureConfig(window_sizes=())
	FeatureConfig(window_sizes=(256, 512))

def test_feature_config_bad_types():
	"""FeatureConfig rejects list inputs and non-positive entries."""
	from nailon.configs import FeatureConfig, ConfigError
	try:
		FeatureConfig(window_sizes=[2, 4, 8])  # type: ignore[arg-type]
		assert False, "list must raise (tuple-only)"
	except ConfigError:
		pass
	try:
		FeatureConfig(window_sizes=(0, 4))
		assert False, "non-positive must raise"
	except ConfigError:
		pass

def test_processing_config_ok():
	"""ProcessingConfig aggregates validated sub-configs and exposes resolver."""
	from nailon.configs import ProcessingConfig, SampleConfig, SourceConfig, BufferConfig, FeatureConfig
	cfg = ProcessingConfig(
		sample=SampleConfig(rate=16000, input_dtype="i16", output_dtype="f64"),
		source=SourceConfig(type="generated", signal="sine", freq=1000.0, amplitude=10000),
		buffer=BufferConfig(size=16, backend="array", processing_dtype="f64"),
		features=FeatureConfig(window_sizes=(4, 8)),
	)
	# quick string smoke check:
	s = str(cfg)
	assert "ProcessingConfig(" in s and "dtype resolver" in s

if __name__ == "__main__":
	test_sample_config_ok()
	test_sample_config_bad()
	test_source_config_ok_generated()
	test_source_config_ok_file()
	test_source_config_bad()
	test_buffer_config_ok()
	test_buffer_config_bad()
	test_feature_config_ok_and_empty_allowed()
	test_feature_config_bad_types()
	test_processing_config_ok()
	print("OK: config validation (build-time)")
