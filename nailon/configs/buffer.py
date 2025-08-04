"""
Defines BufferConfig, used to configure internal ring buffer storage.

This config selects the storage backend (array/numpy),
buffer size, and the internal processing dtype.

To use:
    from nailon.configs import BufferConfig
"""

from dataclasses import dataclass


@dataclass
class BufferConfig:
	"""
	Configuration for ring buffer storage and internal sample format.

	Attributes:
	    size (int): Number of samples stored in the ring buffer (must be > 0).
	    backend (str): Storage backend. One of:
	        - "array": Python array.array (lightweight, low-overhead)
	        - "numpy": NumPy ndarray (allows vector ops, at cost of overhead)
	    processing_dtype (str): Internal representation used for processing.
	        Must be one of:
	        - "f32": 32-bit float
	        - "f64": 64-bit float
	"""
	size: int = 8
	backend: str = "array"
	processing_dtype: str = "f64"

	def __str__(self):
		return f"BufferConfig(size={self.size}, backend='{self.backend}', processing_dtype='{self.processing_dtype}')"
