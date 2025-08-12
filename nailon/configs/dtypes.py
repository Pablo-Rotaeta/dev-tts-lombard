# nailon/configs/dtypes.py
"""
Internal dtype helper: resolve backend-specific type metadata.

Usage:
	from nailon.configs import resolve_dtype_info
	# or, if you need the bound form:
	cfg = ProcessingConfig(...)
	cast = cfg.resolve("i16", "numpy", "cast")

This module does not import optional packages directly; it returns lazy lambdas
so backends like NumPy are only imported when actually requested.

Backends supported here:
	- "array"       : Python array / struct interop (typecodes, trivial casts)
	- "numpy"       : lazy NumPy dtypes/casters (imported only on demand)
	- "soundfile"   : libsndfile-backed dtype/subtype strings
	- "sounddevice" : PortAudio-backed dtype strings (for RawInputStream)
"""

def resolve_dtype_info(dtype: str, backend: str, key: str):
		"""
		Look up backend-specific info for a Nailon dtype.

		Args:
				dtype (str): One of 'i8', 'i16', 'i32', 'f32', 'f64'
				backend (str): One of 'array', 'numpy', 'soundfile', 'sounddevice'
				key (str): Info field, e.g. 'cast', 'typecode', 'dtype', 'subtype'

		Returns:
				Any: The resolved info value for the requested dtype/backend/key.

		Raises:
				ValueError: If any of the inputs are unsupported.
		"""

		if dtype not in _DTYPES:
				raise ValueError(f"Unsupported dtype: {dtype}")
		if backend not in _DTYPES[dtype]:
				raise ValueError(f"Unsupported backend: {backend} for dtype {dtype}")
		if key not in _DTYPES[dtype][backend]:
				raise ValueError(f"Unknown key: '{key}' for dtype {dtype}, backend {backend}")

		return _DTYPES[dtype][backend][key]

_DTYPES = {
		"i8": {
				"array": {
						"typecode": "b",
						"cast": int,
				},
				"numpy": {
						"dtype": lambda: __import__("numpy").int8,
						"cast": lambda: __import__("numpy").int8,
				},
				"soundfile": {
						"subtype": "pcm_s8",
						"dtype": "int8",
				},
				"sounddevice": {
						# PortAudio / sounddevice dtype string for RawInputStream
						"dtype": "int8",
				},
		},
		"i16": {
				"array": {
						"typecode": "h",
						"cast": int,
				},
				"numpy": {
						"dtype": lambda: __import__("numpy").int16,
						"cast":  lambda: __import__("numpy").int16,
				},
				"soundfile": {
						"subtype": "pcm_16",
						"dtype": "int16",
				},
				"sounddevice": {
						"dtype": "int16",
				},
		},
		"i32": {
				"array": {
						"typecode": "i",
						"cast": int,
				},
				"numpy": {
						"dtype": lambda: __import__("numpy").int32,
						"cast":  lambda: __import__("numpy").int32,
				},
				"soundfile": {
						"subtype": "pcm_32",
						"dtype": "int32",
				},
				"sounddevice": {
						"dtype": "int32",
				},
		},
		"f32": {
				"array": {
						"typecode": "f",
						"cast": float,
				},
				"numpy": {
						"dtype": lambda: __import__("numpy").float32,
						"cast":  lambda: __import__("numpy").float32,
				},
				"soundfile": {
						"subtype": "float",
						"dtype": "float32",
				},
				# No "sounddevice" float capture in our current LiveSource contract
		},
		"f64": {
				"array": {
						"typecode": "d",
						"cast": float,
				},
				"numpy": {
						"dtype": lambda: __import__("numpy").float64,
						"cast":  lambda: __import__("numpy").float64,
				},
				"soundfile": {
						"subtype": "double",
						"dtype": "float64",
				},
				# No "sounddevice" float capture in our current LiveSource contract
		},
}
