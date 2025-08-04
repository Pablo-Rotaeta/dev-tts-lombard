from dataclasses import dataclass
from typing import List

@dataclass
class FeatureConfig:
    """
    Configuration for real-time feature tracking.

    Defines window sizes (in samples) used by tracking components
    to compute running statistics (e.g. means, energy).

    Attributes:
        window_sizes (List[int]): One or more sliding window sizes to apply.
                                  Values must be positive integers ≤ buffer size.
                                  Example: (2, 4, 8)
    """
    window_sizes: List[int] = (2, 4, 8)
