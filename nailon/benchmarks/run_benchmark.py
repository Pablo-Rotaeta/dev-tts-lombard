import time

def benchmark(source, repeats: int = 24000):
    start = time.time()
    count = 0
    #for i in range(0, repeats): #specific number of samples
    #    source.pull()

    #print(source.config.features.window_sizes) #2,4,8 #for future benchmarking
    while source.done() is False: #full file
        source.pull() 
        count += 1
    
    duration = time.time() - start
    speed = count / duration
    
    print(source)
    print(f"Duration: {duration:.4f} seconds")
    print(f"Count: {count}")
    print(f"Speed: {speed:.2f} samples/sec ")

def benchmark_ringbuffer(source, buffer):
    start = time.time()
    count = 0

    while source.done() is False:
        buffer.hop()
        count += 1
    
    duration = time.time() - start
    speed = count / duration

    print(f"Buffer size: {buffer.size}")
    print(f"Backend: {buffer.backend}")
    print(f"Duration: {duration:.4f} seconds")
    print(f"Count: {count}")
    print(f"Speed: {speed:.2f} samples/sec")