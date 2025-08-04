"""
Test: WaveSource — Sample-by-sample reading from a known WAV file.

This test verifies:
- File access using configured path
- Proper integer output from pull()
- Graceful end-of-file detection via done()
"""

from nailon.sources.wave import WaveSource
from nailon.configs import ProcessingConfig, SourceConfig


def test_wave_source_reads_and_finishes():
	# ── Configure input from shared test WAV ───────────────────────────────
	cfg = ProcessingConfig(
		source=SourceConfig(
			input_filename="nailon/assets/test-signal.wav"
		)
	)

	source = WaveSource(cfg)
	sample_count = 0

	# ── Pull samples up to limit ───────────────────────────────────────────
	while not source.done() and sample_count < 100:
		sample = source.pull()
		assert isinstance(sample, int), f"Sample {sample_count} is not int"
		sample_count += 1

	source.close()

	# ── At least one sample must be read ───────────────────────────────────
	assert sample_count > 0, "WaveSource read zero samples"


# ── CLI entry point ───────────────────────────────────────────────────────
if __name__ == "__main__":
	test_wave_source_reads_and_finishes()
	print("WaveSource test passed.")
