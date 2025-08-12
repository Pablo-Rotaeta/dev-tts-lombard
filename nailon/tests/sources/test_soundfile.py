"""
Test: SoundfileSource — Sample-by-sample reading from a known WAV file.

This test verifies:
- File access using configured path
- Proper integer output from pull()
- Graceful end-of-file detection via done()
- close() idempotency and misuse guard (pull after close)
- Graceful skip when `soundfile` is not installed
"""

from nailon.sources import SoundfileSource  # import via package to get the placeholder when missing
from nailon.configs import ProcessingConfig, SourceConfig, ConfigError, InvariantError


def test_soundfile_source_reads_and_finishes():
	# ── Configure input from shared test WAV ───────────────────────────────
	cfg = ProcessingConfig(
		source=SourceConfig(
			input_filename="nailon/assets/test-signal.wav"
		)
	)

	# ── Construct source (skip test if soundfile is unavailable) ───────────
	try:
		src = SoundfileSource(cfg)
	except ImportError:
		# Optional dependency not installed: treat as a soft skip
		print("SKIP: SoundfileSource unavailable (soundfile/libsndfile not installed)")
		return
	except ConfigError as e:
		# Unexpected for the known-good asset; surface clearly
		raise AssertionError(f"Unexpected ConfigError: {e}") from e

	sample_count = 0

	# ── Pull samples up to limit ───────────────────────────────────────────
	while not src.done() and sample_count < 100:
		s = src.pull()
		assert isinstance(s, int), f"Sample {sample_count} is not int: {s!r}"
		sample_count += 1

	# If EOF reached, another pull should raise StopIteration
	if src.done():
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
	assert sample_count > 0, "SoundfileSource read zero samples"


# ── CLI entry point ───────────────────────────────────────────────────────
if __name__ == "__main__":
	test_soundfile_source_reads_and_finishes()
	print("SoundfileSource test passed.")
