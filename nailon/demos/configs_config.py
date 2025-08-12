# nailon/demos/configs_config.py
"""
Demo: Construction and inspection of a full ProcessingConfig object.

Goals
-----
- Show the aggregated config structure and defaults (keyword-only construction).
- Demonstrate *lazy*, backend-aware dtype resolution via `cfg.resolve(...)`.
- Print role-specific mappings (input / processing / output) and show a tiny
  cast example without touching any runtime sources/buffers.

Why lazy resolution?
	Libraries like NumPy or soundfile should only be touched when needed.
	The resolver returns backend-specific artifacts (dtype, typecode, cast fn,
	subtype strings) on demand, keeping the rest of the pipeline decoupled.

Notes
-----
This is a *demo/guide*, not canonical logic. It prints what a builder or a
developer might want to eyeball while wiring components together.
"""

from nailon.configs import ProcessingConfig


def _safe_resolve(cfg: ProcessingConfig, dtype: str, backend: str, key: str):
	"""
	Resolve (dtype, backend, key) to a backend artifact, handling missing keys.

	We keep this forgiving in the demo so we can print what's available even
	if some combinations aren't implemented yet in the dtype table.
	"""
	try:
		return cfg.resolve(dtype=dtype, backend=backend, key=key)
	except Exception as e:  # broad on purpose for a demo
		return f"<unavailable: {e.__class__.__name__}: {e}>"


def main() -> None:
	# Keyword-only construction; all sub-configs validate once at build-time.
	cfg = ProcessingConfig()

	print("── Full ProcessingConfig ───────────────────────────────")
	print(cfg)

	print("\n── Individual subcomponents ───────────────────────────")
	print("  Sample config:  ", cfg.sample)
	print("  Source config:  ", cfg.source)
	print("  Buffer config:  ", cfg.buffer)
	print("  Feature config: ", cfg.features)

	# Role → dtype label, all resolved *for the buffer's backend*
	roles = {
		"input":      cfg.sample.input_dtype,      # raw samples entering the system
		"processing": cfg.buffer.processing_dtype, # dtype used inside the buffer/processors
		"output":     cfg.sample.output_dtype,     # dtype for exports/plots
	}
	backend = cfg.buffer.backend

	print("\n── Resolved dtype info (backend:", backend, ") ───────────────")
	print("  Each role maps to backend-specific artifacts via cfg.resolve(...):")
	for role, dtype in roles.items():
		typecode = _safe_resolve(cfg, dtype, backend, "typecode")
		np_dtype = _safe_resolve(cfg, dtype, "numpy",  "dtype")      # if NumPy is available/used
		subtype  = _safe_resolve(cfg, dtype, "soundfile", "subtype") # file I/O codecs (libsndfile)
		cast_fn  = _safe_resolve(cfg, dtype, backend, "cast")

		# Make cast_fn printable without executing it here.
		if callable(cast_fn):
			cast_name = getattr(cast_fn, "__name__", "<callable>")
		else:
			cast_name = str(cast_fn)

		print(f"  {role:<11} → label: {dtype:>3} | typecode: {typecode!r} | np.dtype: {np_dtype!r} | "
		      f"sf.subtype: {subtype!r} | cast: {cast_name}")

	# Tiny cast example (purely illustrative; not a numeric endorsement)
	print("\n── Cast example (value: -1.23) ─────────────────────────")
	test_value = -1.23
	for role, dtype in roles.items():
		cast_fn = _safe_resolve(cfg, dtype, backend, "cast")
		if not callable(cast_fn):
			print(f"  {role:<11} → cast unavailable: {cast_fn}")
			continue
		try:
			out = cast_fn(test_value)
			print(f"  {role:<11} → {out!r} ({type(out).__name__})")
		except Exception as e:
			print(f"  {role:<11} → cast error: {e.__class__.__name__}: {e}")

	# Optional: show how a builder might sanity-check role transitions
	print("\n── Builder hint ───────────────────────────────────────")
	print("  - 'input' is what sources emit; the buffer will normalise/convert once.")
	print("  - 'processing' is what processors see (no casting inside processors).")
	print("  - 'output' is for exports/plots; choose precision accordingly.")


if __name__ == "__main__":
	main()
