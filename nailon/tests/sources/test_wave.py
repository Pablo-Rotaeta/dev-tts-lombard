"""
Test: WaveSource — Sample-by-sample reading from a known WAV file.

This test verifies:
- File access using configured path
- Proper integer output from pull()
- Graceful end-of-file detection via done()
- close() idempotency and misuse guard (pull after close)
- ConfigError raised on bad path
"""

from nailon.sources.wave import WaveSource
from nailon.configs import ProcessingConfig, SourceConfig, ConfigError, InvariantError


def test_wave_source_reads_and_finishes():
	# ── Configure input from shared test WAV ───────────────────────────────
	cfg = ProcessingConfig(
		source=SourceConfig(
			input_filename="nailon/assets/test-signal.wav"
		)
	)

	src = WaveSource(cfg)
	sample_count = 0

	# ── Pull samples up to a small cap (we don't need the full file) ───────
	while not src.done() and sample_count < 100:
		s = src.pull()
		assert isinstance(s, int), f"Sample {sample_count} is not int: {s!r}"
		sample_count += 1

	# Optional: if we actually hit EOF, a further pull should StopIteration
	if src.done():
		try:
			src.pull()
			raise AssertionError("Expected StopIteration at EOF")
		except StopIteration:
			pass

	# ── Close semantics ────────────────────────────────────────────────────
	src.close()
	src.close()  # idempotent

	# Misuse after close must raise InvariantError
	try:
		src.pull()
		raise AssertionError("Expected InvariantError when pulling after close()")
	except InvariantError:
		pass

	# ── At least one sample must be read ───────────────────────────────────
	assert sample_count > 0, "WaveSource read zero samples"


def test_wave_source_bad_path_raises_configerror():
	cfg = ProcessingConfig(
		source=SourceConfig(
			input_filename="nailon/assets/does-not-exist.wav"
		)
	)
	try:
		WaveSource(cfg)
		raise AssertionError("Expected ConfigError for missing WAV file")
	except ConfigError:
		pass


# ── CLI entry point ───────────────────────────────────────────────────────
if __name__ == "__main__":
	test_wave_source_reads_and_finishes()
	test_wave_source_bad_path_raises_configerror()
	print("WaveSource tests passed.")
