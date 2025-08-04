"""
Internal dtype helper: Resolves backend-specific type information.

Each call returns the lookup value for a given generalised dtype,
target backend (e.g. 'array', 'numpy', 'soundfile'), and info key
(e.g. 'cast', 'typecode', 'dtype', 'subtype').

This module does not import optional packages directly.
All backend-specific values are returned via lambdas,
ensuring zero overhead or import errors unless needed.
"""

def resolve_dtype_info(dtype: str, backend: str, key: str):
		"""
		Look up backend-specific info for a Nailon dtype.

		Args:
				dtype (str): One of 'i8', 'i16', 'i32', 'f32', 'f64'
				backend (str): One of 'array', 'numpy', 'soundfile'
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
		},
}
