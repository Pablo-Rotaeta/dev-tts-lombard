"""
Test: GeneratedSource — Sample emission, exhaustion, and close semantics

Validates that:
- The correct number of samples is produced
- Each sample is an int (e.g., i8, i16, etc.)
- StopIteration is raised after exhaustion
- close() is idempotent
- pull() after close() raises InvariantError
"""

from nailon.configs import ProcessingConfig, SampleConfig, SourceConfig, InvariantError
from nailon.sources.generated import GeneratedSource


def test_generated_source_emits_correct_number_of_samples():
	cfg = ProcessingConfig(
		sample=SampleConfig(
			rate=8000,
			input_dtype="i8",
			output_dtype="f64",
		),
		source=SourceConfig(
			type="generated",
			signal="sine",
			freq=440.0,
			amplitude=100,
			max_samples=8,
		),
	)

	gen = GeneratedSource(cfg)
	samples = []

	while not gen.done():
		s = gen.pull()
		assert isinstance(s, int), f"Sample is not int: {s!r}"
		samples.append(s)

	assert len(samples) == 8, f"Expected 8 samples, got {len(samples)}"

	# After exhaustion, pull() should raise StopIteration
	try:
		gen.pull()
		raise AssertionError("Expected StopIteration after exhaustion")
	except StopIteration:
		pass

	# close() idempotency
	gen.close()
	gen.close()  # second call should be a no-op

	# After close(), pull() is a misuse and should raise InvariantError
	try:
		gen.pull()
		raise AssertionError("Expected InvariantError when pulling after close()")
	except InvariantError:
		pass


if __name__ == "__main__":
	test_generated_source_emits_correct_number_of_samples()
	print("GeneratedSource sample generation test passed.")
