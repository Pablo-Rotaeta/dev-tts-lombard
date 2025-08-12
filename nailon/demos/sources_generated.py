"""
Demo: Sample-by-sample signal generation using GeneratedSource.

This script demonstrates how to construct a full ProcessingConfig
with a synthetic input signal, and use it to produce integer-valued
PCM samples in real time.

The output shows the first 16 samples of a 440 Hz sine wave at 8000 Hz,
generated using i8 format. It also demonstrates close()-semantics.
"""

from nailon.configs import ProcessingConfig, SampleConfig, SourceConfig
from nailon.configs.errors import InvariantError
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
	src = GeneratedSource(cfg)

	# ── Print config summary and resolved type info ───────────────────────
	backend  = cfg.buffer.backend
	cast_fn  = cfg.resolve(cfg.sample.input_dtype, backend, "cast")
	typecode = cfg.resolve(cfg.sample.input_dtype, backend, "typecode")

	print("Configured GeneratedSource:")
	print(f"  Rate:       {cfg.sample.rate}")
	print(f"  Freq:       {cfg.source.freq}")
	print(f"  Amplitude:  {cfg.source.amplitude}")
	print(f"  DType:      {cfg.sample.input_dtype}")
	print(f"  Backend:    {backend}")
	print(f"  Cast func:  {getattr(cast_fn, '__name__', repr(cast_fn))}")
	print(f"  Typecode:   {typecode}")
	print()

	# ── Pull and print each sample ────────────────────────────────────────
	print("Output samples:")
	count = 0
	while not src.done():
		sample = src.pull()
		print(f"  [{count:02}] {sample}")
		count += 1

	# ── Close semantics: idempotent, use-after-close is an error ─────────
	src.close()
	src.close()  # should be a no-op
	try:
		_ = src.pull()
		print("ERROR: pull() after close() should have raised")
	except InvariantError as e:
		print("OK: pull() after close() raised:", e)


if __name__ == "__main__":
	main()
