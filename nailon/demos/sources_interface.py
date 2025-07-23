"""
Demo: SampleSource interface structure.

This script simply confirms that the abstract SampleSource interface
exists and defines the expected methods. It does not attempt to
instantiate any concrete sources.

Intended for inspection and dev sanity checking.
"""

from nailon.sources.interface import SampleSource

def demo():
	print("🔌 SampleSource interface loaded:")
	print(f"  Type: {type(SampleSource)}")
	print(f"  Abstract methods: {[m for m in dir(SampleSource) if m in ('pull', 'done')]}")

if __name__ == "__main__":
	demo()
