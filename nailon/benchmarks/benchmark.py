import time
from nailon.sources.wave import WaveSource
from nailon.sources.soundfile import SoundfileSource

def benchmark(repeats: int = 16000, module: object):
    start = time.time()
    count = 0
    for i in range(0, repeats):
        module.pull()
        count += 1
    
    duration = time() - start
    speed = count / duration
    
    print(f"Duration: {duration:.4f} seconds")
    print(f"Count: {count}")
    print(f"Speed: {speed:.2f}")