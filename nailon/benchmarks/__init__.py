from .run_benchmark import benchmark
from nailon.sources.wave import WaveSource
from nailon.sources.soundfile import SoundfileSource
from nailon.configs.config import ProcessingConfig

def main():
    "DRAFT- for testing things"
    # Create a ProcessingConfig with your audio file
    config = ProcessingConfig()
    
    #print("Default ProcessingConfig:")
    #print(config)

    #config.source.input_filename = "assets/test-signal.wav"

    #print(f"\nDefault input filename: {config.source.input_filename}")
    
    try:    
        # Initialize Source with the config
        source_wave = WaveSource(config)
        source_soundfile = SoundfileSource(config)
        
        # Run the benchmark
        benchmark(source_wave) #wave
        benchmark(source_soundfile) #soundfile
        
        # Clean up
        source_wave.close()
        source_soundfile.close()
    except FileNotFoundError as e:
        print(f"\nFile not found: {e}")


if __name__ == "__main__":
    main()