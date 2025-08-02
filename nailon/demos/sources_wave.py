"""
Demo: Sample-by-sample playback of a mono PCM WAV file using WaveSource.

This demo reads 16 samples from a pre-generated WAV file,
using a WaveSource configured via ProcessingConfig.

Assumes the WAV file is mono and uses 16-bit PCM,
matching the default SampleConfig.input_dtype = 'i16'.
"""

from nailon.configs import ProcessingConfig, SourceConfig
from nailon.sources.wave import WaveSource


def main():
	# ── Construct a config with the shared WAV file path ─────────────────────
	cfg = ProcessingConfig(
		source=SourceConfig(
			input_filename="nailon/assets/test-signal.wav"
		)
	)

	# ── Print basic configuration summary ─────────────────────────────────────
	print("WaveSource configuration:")
	print(f"  File:   {cfg.source.input_filename}")
	print(f"  DType:  {cfg.sample.input_dtype}")
	print()

	# ── Instantiate source and emit a fixed number of samples ─────────────────
	source = WaveSource(cfg)

	print("First 16 samples:")
	count = 0
	while not source.done() and count < 16:
		sample = source.pull()
		print(f"  [{count:02}] {sample}")
		count += 1

	source.close()


if __name__ == "__main__":
	main()
