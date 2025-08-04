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
	# ── Construct config with explicit input path ───────────────────────────
	cfg = ProcessingConfig(
		source=SourceConfig(
			input_filename="nailon/assets/test-signal.wav"
		)
	)

	# ── Print summary ───────────────────────────────────────────────────────
	print("── WaveSource configuration ───────────────────────────────")
	print(f"  File:   {cfg.source.input_filename}")
	print(f"  DType:  {cfg.sample.input_dtype}")
	print(f"  Backend: {cfg.buffer.backend}")
	print()

	# ── Initialise source ───────────────────────────────────────────────────
	source = WaveSource(cfg)

	print("── First 16 samples ───────────────────────────────────────")
	for i in range(16):
		if source.done():
			print("  [EOF]")
			break
		print(f"  [{i:02}] {source.pull()}")

	source.close()


if __name__ == "__main__":
	main()
