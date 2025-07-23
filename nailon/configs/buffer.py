from dataclasses import dataclass

@dataclass
class BufferConfig:
	"""
	Configuration for ring buffer storage and internal representation.

	Attributes:
		size (int): Number of samples stored in the ring buffer.
		backend (str): Storage backend. One of:
		               - "array": Python array.array (lightweight)
		               - "numpy": NumPy array (faster vector ops)
		processing_dtype (str): Type used internally for storage and
		                        processing. Must be "f32" or "f64".
	"""
	size: int = 8
	backend: str = "array"
	processing_dtype: str = "f64"
