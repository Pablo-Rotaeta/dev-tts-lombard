# nailon/demos/sources_live.py
"""
Demo: Live sample-by-sample capture via LiveSource (sounddevice/PortAudio).

What it does
------------
- Builds a ProcessingConfig (rate + input dtype).
- Starts a LiveSource with an event sink that prints Feedback.
- Pulls a handful of integer PCM samples in real time.
- Demonstrates close() idempotency and the misuse guard.

Requirements
------------
- Optional dependency: `sounddevice` (PortAudio). If missing, the demo prints a
  helpful message and exits.
- A working default input device (mono capture). You can pass a device index or
  name when constructing LiveSource if needed.

Notes
-----
This is a *demo/guide*, not a benchmark. It blocks briefly while waiting for
samples; if your input is silent, you may still receive zeros (driver-dependent).
"""

from nailon.configs import ProcessingConfig, SampleConfig, ConfigError, InvariantError, Feedback
from nailon.sources import LiveSource  # package import provides a friendly ImportError placeholder


class PrintSink:
	"""Minimal event sink that prints Feedback payloads."""
	def emit(self, fb: Feedback) -> None:
		print("FEEDBACK:", fb.to_wire())


def main():
	# ── Build config: choose your live capture rate + integer input dtype ───
	cfg = ProcessingConfig(
		sample=SampleConfig(
			rate=16000,      # set to your device's supported rate
			input_dtype="i16"
		)
	)

	# ── Start live source (soft-fail if dependency or device is missing) ────
	try:
		src = LiveSource(cfg, events=PrintSink())  # pass device=<index|name> if needed
	except ImportError as e:
		print("LiveSource unavailable:", e)
		return
	except ConfigError as e:
		print("ConfigError while starting LiveSource:", e)
		return

	# ── Pull some samples (strict one-sample API) ───────────────────────────
	print("First 32 live samples:")
	count = 0
	try:
		while not src.done() and count < 32:
			s = src.pull()  # blocks briefly until a sample arrives
			print(f"  [{count:02}] {s}")
			count += 1
	except StopIteration:
		# LiveSource normally doesn't reach EOF unless closed; shown for completeness.
		print("EOF (unexpected for live unless closed)")

	# ── Close semantics: idempotent, use-after-close is an error ───────────
	src.close()
	src.close()  # no-op
	try:
		src.pull()
		print("ERROR: pull() after close() should have raised")
	except InvariantError as e:
		print("OK: pull() after close() raised:", e)


if __name__ == "__main__":
	main()
