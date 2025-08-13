# nailon/demos/processors_history_view.py
"""
Demo: HistoryView semantics used during downstream prefill.

Goal
----
Show how an orchestrator can run a processor *offline* across an upstream
history (oldest→newest list) to materialise a downstream seed_history for a
pivot ring (prefill='external').

This demo focuses on HistoryView's peek/iteration contract.
"""

from nailon.processors import HistoryView


def main() -> None:
	# Oldest→newest list (e.g., snapshot of upstream fake history)
	hist = [-3.0, -2.0, -1.0, +1.0, +2.0, +3.0]
	view = HistoryView(hist)

	print("Iterate (oldest→newest):", list(view))
	print("peek(0)=newest:", view.peek(0))
	print("peek(1)=one back:", view.peek(1))
	print("peek(5)=oldest:", view.peek(5))

	# Out-of-bounds shows the invariant guard
	try:
		view.peek(6)
		print("ERROR: peek(6) should have raised")
	except Exception as e:
		print("ok: out-of-bounds raised:", e.__class__.__name__, str(e))


if __name__ == "__main__":
	main()
