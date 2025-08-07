from .run_benchmark import benchmark
from nailon.sources.wave import WaveSource
from nailon.sources.soundfile import SoundfileSource
from nailon.configs.config import ProcessingConfig

def main():
    "DRAFT- for testing things"
    # Create a ProcessingConfig with your audio file
    config = ProcessingConfig()
    
    print("Default ProcessingConfig:")
    print(config)

    #config.source.input_filename = "assets/test-signal.wav"

    print(f"\nDefault input filename: {config.source.input_filename}")
    
    try:    
        # Initialize WaveSource with the config
        source = WaveSource(config)
        
        # Run the benchmark
        benchmark(source)
        
        # Clean up
        source.close()
    except FileNotFoundError as e:
        print(f"\nFile not found: {e}")


if __name__ == "__main__":
    main()