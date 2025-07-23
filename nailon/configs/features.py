from dataclasses import dataclass
from typing import List

@dataclass
class FeatureConfig:
	"""
	Configuration for real-time feature tracking.

	Attributes:
		window_sizes (List[int]): Sliding window lengths (in samples) to compute
		                          means or other features over. Must be ≤ buffer size.
	"""
	window_sizes: List[int] = (2, 4, 8)
