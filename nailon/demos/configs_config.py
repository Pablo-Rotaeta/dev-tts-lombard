# nailon/demos/configs_config.py

"""
Demo: Construction and inspection of a full ProcessingConfig object.

Demonstrates:
- Config structure and defaults
- Backend-aware dtype resolution
- Role-specific casting, buffer types, and subtypes
"""

from nailon.configs import ProcessingConfig


def main():
	cfg = ProcessingConfig()

	print("── Full ProcessingConfig ───────────────────────────────")
	print(cfg)

	print("\n── Individual subcomponents ───────────────────────────")
	print("  Sample config:  ", cfg.sample)
	print("  Source config:  ", cfg.source)
	print("  Buffer config:  ", cfg.buffer)
	print("  Feature config: ", cfg.features)

	print("\n── Resolved dtype info ────────────────────────────────")
	print("  Each role maps to backend-specific casting/buffer spec:")

	roles = {
		"input":      cfg.sample.input_dtype,
		"processing": cfg.buffer.processing_dtype,
		"output":     cfg.sample.output_dtype,
	}
	backend = cfg.buffer.backend

	for role, dtype in roles.items():
		typecode = cfg.resolve(dtype, backend, "typecode")
		cast_fn  = cfg.resolve(dtype, backend, "cast")
		subtype  = cfg.resolve(dtype, "soundfile", "subtype")  # always soundfile for subtype

		# Get function name or repr
		if callable(cast_fn):
			cast_name = getattr(cast_fn, "__name__", repr(cast_fn))
		else:
			cast_name = repr(cast_fn)

		print(f"  {role:<11} → typecode: {typecode}, cast: {cast_name}, subtype: {subtype}")

	print("\n── Cast example: -1.23 →")
	for role, dtype in roles.items():
		cast_fn = cfg.resolve(dtype, backend, "cast")
		if not callable(cast_fn):
			raise TypeError(f"Resolved cast for {role} is not callable: {cast_fn!r}")
		value = cast_fn(-1.23)
		print(f"  {role:<11} → {value!r} ({type(value).__name__})")


if __name__ == "__main__":
	main()
