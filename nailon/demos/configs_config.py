# nailon/demos/configs_config.py
"""
Demo: Construction and inspection of a full ProcessingConfig object.

Goals
-----
- Show the aggregated config structure and defaults (keyword-only construction).
- Demonstrate *lazy*, backend-aware dtype resolution via `cfg.resolve(...)`.
- Print role-specific mappings (input / processing / output) and a tiny cast example.

Why lazy resolution?
	Libraries like NumPy or soundfile should only be touched when needed.
	The resolver returns backend-specific artifacts (dtype, typecode, cast fn,
	subtype strings) on demand, keeping the rest of the pipeline decoupled.

Notes
-----
This is a guide, not canonical logic. It prints what a builder might eyeball
while wiring components together.
"""

from nailon.configs import ProcessingConfig


def _safe_resolve(cfg: ProcessingConfig, dtype: str, backend: str, key: str):
	"""
	Resolve (dtype, backend, key) to a backend artifact, handling missing keys.

	Kept forgiving here so we can print what's available even if some
	combinations aren't implemented yet in the dtype table.
	"""
	try:
		return cfg.resolve(dtype=dtype, backend=backend, key=key)
	except Exception as e:  # demo: broad by design
		return f"<unavailable: {e.__class__.__name__}: {e}>"


def main() -> None:
	# Keyword-only construction; sub-configs validate once at build-time.
	cfg = ProcessingConfig()

	print("Full ProcessingConfig:")
	print(cfg)

	print("\nSubcomponents:")
	print("  Sample:", cfg.sample)
	print("  Source:", cfg.source)
	print("  Buffer:", cfg.buffer)
	print("  Feature:", cfg.features)

	# Role → dtype label, resolved for the buffer's backend
	roles = {
		"input":      cfg.sample.input_dtype,       # raw samples entering the system
		"processing": cfg.buffer.processing_dtype,  # dtype inside the buffer/processors
		"output":     cfg.sample.output_dtype,      # dtype for exports/plots
	}
	backend = cfg.buffer.backend

	print("\nResolved dtype info (backend:", backend, ")")
	print("  Each role maps to backend-specific artifacts via cfg.resolve(...).")
	for role, dtype in roles.items():
		typecode = _safe_resolve(cfg, dtype, backend, "typecode")
		cast_fn  = _safe_resolve(cfg, dtype, backend, "cast")
		np_dtype = _safe_resolve(cfg, dtype, "numpy", "dtype")           # if NumPy is present
		subtype  = _safe_resolve(cfg, dtype, "soundfile", "subtype")     # libsndfile subtypes

		# Make cast_fn printable without executing it here.
		cast_name = getattr(cast_fn, "__name__", "<callable>") if callable(cast_fn) else str(cast_fn)

		print(f"  {role:<11} -> label: {dtype:>3} | typecode: {typecode!r} | np.dtype: {np_dtype!r} | "
		      f"sf.subtype: {subtype!r} | cast: {cast_name}")

	# Tiny cast example (illustrative only)
	print("\nCast example (value: -1.23):")
	value = -1.23
	for role, dtype in roles.items():
		cast_fn = _safe_resolve(cfg, dtype, backend, "cast")
		if not callable(cast_fn):
			print(f"  {role:<11} -> cast unavailable: {cast_fn}")
			continue
		try:
			out = cast_fn(value)
			print(f"  {role:<11} -> {out!r} ({type(out).__name__})")
		except Exception as e:
			print(f"  {role:<11} -> cast error: {e.__class__.__name__}: {e}")

	print("\nBuilder hints:")
	print("  - 'input' is what sources emit; the buffer normalises/ converts once.")
	print("  - 'processing' is what processors see (no casting inside processors).")
	print("  - 'output' is for exports/plots; choose precision accordingly.")


if __name__ == "__main__":
	main()
