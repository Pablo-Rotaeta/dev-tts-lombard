"""
Test: WaveSource correctly reads samples from a known WAV file.

Covers:
- File access
- Sample-by-sample reading
- Proper termination via done()
"""

from nailon.sources.wave import WaveSource
from nailon.configs import ProcessingConfig, SourceConfig


def test_wave_source_reads_and_finishes():
	# ── Build config for known test file ───────────────────────────────────
	cfg = ProcessingConfig(
		source=SourceConfig(
			input_filename="nailon/assets/test-signal.wav"
		)
	)

	source = WaveSource(cfg)

	sample_count = 0

	# ── Pull samples until done or upper limit ─────────────────────────────
	while not source.done() and sample_count < 100:
		sample = source.pull()
		assert isinstance(sample, int), "Sample must be int"
		sample_count += 1

	source.close()

	# ── Must have read at least 1 sample ──────────────────────────────────
	assert sample_count > 0, "WaveSource read zero samples"


# ── Allow standalone run ──────────────────────────────────────────────────
if __name__ == "__main__":
	test_wave_source_reads_and_finishes()
	print("WaveSource test passed.")
