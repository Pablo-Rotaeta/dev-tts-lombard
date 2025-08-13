# nailon/tests/test_processors_history_view.py
"""
Tests: HistoryView semantics (peek and iteration).

Standalone: run as a script (no framework).
"""

from nailon.processors import HistoryView
from nailon.configs.errors import InvariantError


def test_peek_and_iter():
	h = HistoryView([1.0, 2.0, 3.0, 4.0])  # oldest→newest
	assert list(iter(h)) == [1.0, 2.0, 3.0, 4.0]
	assert h.peek(0) == 4.0
	assert h.peek(1) == 3.0
	assert h.peek(3) == 1.0
	try:
		h.peek(4)
		assert False, "peek out-of-bounds must raise"
	except InvariantError:
		pass
	try:
		h.peek(-1)
		assert False, "negative peek must raise"
	except InvariantError:
		pass

if __name__ == "__main__":
	test_peek_and_iter()
	print("OK: HistoryView semantics")
