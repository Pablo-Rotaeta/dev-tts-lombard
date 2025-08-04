"""
Demo: Sample-by-sample signal generation using GeneratedSource.

This script demonstrates how to construct a full ProcessingConfig
with a synthetic input signal, and use it to produce integer-valued
PCM samples in real time.

The output shows the first 16 samples of a 440 Hz sine wave at 8000 Hz,
generated using i8 format.
"""

from nailon.configs import ProcessingConfig, SampleConfig, SourceConfig
from nailon.sources.generated import GeneratedSource


def main():
	# ── Build ProcessingConfig using explicit config objects ──────────────
	cfg = ProcessingConfig(
		sample=SampleConfig(
			rate=8000,
			input_dtype="i8"
		),
		source=SourceConfig(
			type="generated",
			signal="sine",
			freq=440.0,
			amplitude=120,
			max_samples=16
		)
	)

	# ── Initialise synthetic source with config ───────────────────────────
	source = GeneratedSource(cfg)

	# ── Print config summary and resolved type info ───────────────────────
	backend = cfg.buffer.backend
	cast_fn = cfg.resolve(cfg.sample.input_dtype, backend, "cast")
	typecode = cfg.resolve(cfg.sample.input_dtype, backend, "typecode")

	print("Configured GeneratedSource:")
	print(f"  Rate:       {cfg.sample.rate}")
	print(f"  Freq:       {cfg.source.freq}")
	print(f"  Amplitude:  {cfg.source.amplitude}")
	print(f"  DType:      {cfg.sample.input_dtype}")
	print(f"  Backend:    {backend}")
	print(f"  Cast func:  {cast_fn.__name__ if hasattr(cast_fn, '__name__') else cast_fn}")
	print(f"  Typecode:   {typecode}")
	print()

	# ── Pull and print each sample ────────────────────────────────────────
	print("Output samples:")
	count = 0
	while not source.done():
		sample = source.pull()
		print(f"  [{count:02}] {sample}")
		count += 1

	source.close()


if __name__ == "__main__":
	main()
