# nailon/tests/processors/test_history_view.py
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


def test_len_and_last():
	# Small sanity: last element via peek equals the last in iteration
	h = HistoryView([-2.0, -1.0, 0.0])
	assert h.peek(0) == 0.0
	assert list(h)[-1] == h.peek(0)


if __name__ == "__main__":
	test_peek_and_iter()
	test_len_and_last()
	print("OK: HistoryView semantics")
