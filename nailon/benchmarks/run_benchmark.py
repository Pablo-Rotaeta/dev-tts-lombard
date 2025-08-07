import time

def benchmark(source, repeats: int = 16000):
    start = time.time()
    count = 0
    for i in range(0, repeats):
        source.pull()
        count += 1
    
    duration = time.time() - start
    speed = count / duration
    
    print(f"Duration: {duration:.4f} seconds")
    print(f"Count: {count}")
    print(f"Speed: {speed:.2f} ")