from nailon.configs.config import ProcessingConfig
from nailon.configs.interface import SampleConfig, SourceConfig
from nailon.sources.generated import GeneratedSource

def test_generated_source_emits_correct_number_of_samples():
	cfg = ProcessingConfig(
		sample=SampleConfig(
			rate=8000,
			input_dtype="i8",
			output_dtype="f64",
		),
		source=SourceConfig(
			signal="sine",
			freq=440.0,
			amplitude=100,
			frames=8,
		),
	)

	gen = GeneratedSource(cfg)

	samples = []
	while not gen.done():
		s = gen.pull()
		if not isinstance(s, int):
			raise TypeError("Generated sample is not an int")
		samples.append(s)

	if len(samples) != 8:
		raise ValueError("Expected 8 samples, got %d" % len(samples))

	try:
		gen.pull()
		raise RuntimeError("Expected StopIteration after exhaustion")
	except StopIteration:
		pass

	gen.close()
