"""
Demo: Sample-by-sample playback of a mono PCM WAV file using WaveSource.

Reads 16 samples from a pre-generated WAV file using ProcessingConfig.
Assumes the WAV file is mono 16-bit PCM (default SampleConfig.input_dtype='i16').
"""

from nailon.configs import ProcessingConfig, SourceConfig, ConfigError, InvariantError
from nailon.sources.wave import WaveSource


def main():
	# ── Construct config with explicit input path ───────────────────────────
	cfg = ProcessingConfig(
		source=SourceConfig(
			input_filename="nailon/assets/test-signal.wav"
			# wave_u8_policy stays default ("reject"); relevant only for 8-bit WAV
		)
	)

	# ── Print summary ───────────────────────────────────────────────────────
	print("WaveSource configuration")
	print(f"  File:    {cfg.source.input_filename}")
	print(f"  DType:   {cfg.sample.input_dtype}")
	print(f"  Backend: {cfg.buffer.backend}")
	print()

	# ── Initialise source (build-time validation may raise ConfigError) ────
	try:
		src = WaveSource(cfg)
	except ConfigError as e:
		print("ConfigError:", e)
		return

	# ── Pull a handful of samples ──────────────────────────────────────────
	print("First 16 samples")
	for i in range(16):
		if src.done():
			print("  [EOF]")
			break
		print(f"  [{i:02}] {src.pull()}")

	# ── Close semantics: idempotent, then guard against use-after-close ────
	src.close()
	src.close()  # no-op
	try:
		src.pull()
		print("ERROR: pull() after close() should have raised")
	except InvariantError as e:
		print("OK: pull() after close() raised:", e)


if __name__ == "__main__":
	main()
