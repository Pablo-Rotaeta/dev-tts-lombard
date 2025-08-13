# nailon/tests/sources/test_callback.py
"""
Test: CallbackSource basic behaviour.

- Pulls a finite sequence and observes StopIteration at end-of-stream.
- done() reflects exhaustion (via done_fn or post-StopIteration).
- pull() after close() raises InvariantError.
"""

from nailon.configs import ProcessingConfig
from nailon.configs.errors import InvariantError
from nailon.sources import CallbackSource


def make_sequence(seq):
	data = list(seq)
	n = len(data)
	i = 0

	def next_fn():
		nonlocal i
		if i >= n:
			raise StopIteration
		v = data[i]
		i += 1
		return v

	def done_fn():
		return i >= n

	return next_fn, done_fn


def test_callback_source_sequence():
	cfg = ProcessingConfig()
	next_fn, done_fn = make_sequence([10, 20, 30])

	src = CallbackSource(cfg, next_fn=next_fn, done_fn=done_fn)

	# Initial state
	assert not src.done(), "done() should be False before any pulls"

	# Pull three values
	assert src.pull() == 10
	assert not src.done()
	assert src.pull() == 20
	assert src.pull() == 30

	# Next pull raises StopIteration
	try:
		src.pull()
		assert False, "Expected StopIteration at EOS"
	except StopIteration:
		pass

	# done() now true
	assert src.done(), "done() should be True after exhaustion"

	# close() and guard
	src.close()
	try:
		src.pull()
		assert False, "pull() after close() must raise InvariantError"
	except InvariantError:
		pass


if __name__ == "__main__":
	test_callback_source_sequence()
	print("OK: CallbackSource sequence, done(), and close-guard")
