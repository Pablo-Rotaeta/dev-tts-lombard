from .run_benchmark import benchmark, benchmark_ringbuffer
from nailon.sources.wave import WaveSource
from nailon.sources.soundfile import SoundfileSource
from nailon.configs.config import ProcessingConfig
from nailon.buffers.ring import RingBuffer

def main():
    "DRAFT- for testing "
    
    #Read benchmark:

    config = ProcessingConfig()
    
    source_wave = WaveSource(config)
    source_soundfile = SoundfileSource(config)

    benchmark(source_wave) #wave
    benchmark(source_soundfile) #soundfile
    
    #Ring buffer benchmark:
    source_wave = WaveSource(config)
    source_soundfile = SoundfileSource(config)

    buffer_wave = RingBuffer(config, source_wave)
    benchmark_ringbuffer(source_wave, buffer_wave)

    buffer_sf = RingBuffer(config, source_soundfile)
    benchmark_ringbuffer(source_soundfile, buffer_sf)

    #Close
    source_wave.close()
    source_soundfile.close()


if __name__ == "__main__":
    main()