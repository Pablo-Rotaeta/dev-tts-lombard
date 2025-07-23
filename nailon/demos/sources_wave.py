"""
Demo: Use WaveSource to pull samples from a mono PCM WAV file.

Assumes the input file matches the SampleConfig (bit depth, mono, etc).
"""

from nailon.configs.config import ProcessingConfig
from nailon.sources.wave import WaveSource


def main():
	cfg = ProcessingConfig()

	print(f"🎛️  WaveSource configuration:")
	print(f"  File:  {cfg.source.input_filename}")
	print(f"  DType: {cfg.sample.input_dtype}")

	source = WaveSource(cfg)

	print("\n🔊 Output samples:")
	for i in range(16):
		if source.done():
			print("  [EOF]")
			break
		sample = source.pull()
		print(f"  [{i:02}] {sample}")

	source.close()


if __name__ == "__main__":
	main()
