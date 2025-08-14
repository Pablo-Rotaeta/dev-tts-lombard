# nailon/processors/__init__.py
"""
`processors/` — Per-sample transformations and trackers (no return values).

Public surface:
	- Processor (base class)
	- SlotBank, compile_slots
	- HistoryView
"""

from .interface import Processor
from .slots     import SlotBank, compile_slots
from .history   import HistoryView
from .peek      import Peek
from .delta     import DeltaStats
from .stats     import OnlineStats

__all__ = [
	"Processor",
	"SlotBank",
	"compile_slots",
	"HistoryView",
	"Peek",
	"DeltaStats",
	"OnlineStats",
]
