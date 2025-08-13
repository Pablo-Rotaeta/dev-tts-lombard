# nailon/demos/sources_callback.py
"""
Demo: CallbackSource (orchestrator-backed, pull-only).

Shows a tiny callback that emits a short deterministic sequence; the demo pulls
samples until StopIteration, printing values and .done() status along the way.
"""

from nailon.configs import ProcessingConfig
from nailon.sources import CallbackSource


def make_sequence(seq):
	"""Return (next_fn, done_fn) pair over a finite sequence."""
	data = list(seq)
	n = len(data)
	i = 0

	def next_fn():
		nonlocal i
		if i >= n:
			raise StopIteration
		val = data[i]
		i += 1
		return val

	def done_fn():
		return i >= n

	return next_fn, done_fn


def main():
	cfg = ProcessingConfig()  # defaults OK; buffer casting will accept floats/ints

	next_fn, done_fn = make_sequence([0, 1, 1, 2, 3, 5, 8])

	src = CallbackSource(cfg, next_fn=next_fn, done_fn=done_fn)

	print("CallbackSource demo:")
	while not src.done():
		try:
			x = src.pull()
		except StopIteration:
			break
		print(f"  pulled: {x!r}  (done={src.done()})")

	# closing is idempotent
	src.close()
	print("  closed.")

if __name__ == "__main__":
	main()
