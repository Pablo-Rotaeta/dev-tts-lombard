from nailon.configs.interface import (
	SampleConfig,
	BufferConfig,
	SourceConfig,
	FeatureConfig
)

def demo():
	print("🎛️  Sample config:")
	print(SampleConfig())

	print("\n🔄 Buffer config:")
	print(BufferConfig())

	print("\n🎧 Source config:")
	print(SourceConfig())

	print("\n📊 Feature config:")
	print(FeatureConfig())

if __name__ == "__main__":
	demo()
