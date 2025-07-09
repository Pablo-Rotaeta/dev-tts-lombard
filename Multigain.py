"Skeleton for restructuring with a ring buffer"
import wave
import numpy as np
import asyncio
import threading
import array
import sys
import time

class WaveBackend:
    def __init__(self, path: str, frame_size: int):
        self.frame_size = frame_size
        self.wav = wave.open(path, 'rb')
        self.sample_width = self.wav.getsampwidth()
        self.n_channels = self.wav.getnchannels()
        self.sample_rate = self.wav.getframerate()
        self.dtype = self._get_dtype()
        
        # Calculate total frames for debugging
        self.total_frames = self.wav.getnframes()
        print(f"Audio info: {self.n_channels} channels, {self.sample_rate}Hz, {self.total_frames} total frames")

    def _get_dtype(self):
        if self.sample_width == 2:
            return np.int16
        elif self.sample_width == 4:
            return np.int32
        else:
            raise ValueError(f"Unsupported sample width: {self.sample_width}")

    def read_frame(self):
        raw = self.wav.readframes(self.frame_size)
        if not raw:
            return None
            
        # Convert to numpy array
        data = np.frombuffer(raw, dtype=self.dtype)
        if data.size == 0:
            return None
            
        # Reshape to (samples, channels)
        if self.n_channels == 1:
            return data.reshape(-1, 1)
        else:
            return data.reshape(-1, self.n_channels)

    def close(self):
        if hasattr(self, 'wav') and self.wav:
            self.wav.close()
            self.wav = None

class RingBuffer:
    def __init__(self, frame_size, channels):
        self.frame_size = frame_size
        self.channels = channels
        self.ring = np.zeros((frame_size, channels), dtype=numpy.float32)
        self.size = 0
        self.read_pos = 0
        self.write_pos = 0
        self.lock = threading.Lock()

    def __len__(self):
        return self.size

    def enqueue(self, sample):
        new_sample = np.array(sample, dtype=np.float32)

        with self.lock:
            self.buffer[self.write_post] = sample
            self.write_pos = (self.write_pos + 1) % self.frame_size
            if self.size < self.max samples:
                self.size += 1
            else:
                self.read_pos = (self.read_pos + 1) % self.max_samples
        if self.rear is None:
            self.front = self.rear = new_sample
        else:
            se
    def dequeue(self):
        pass

    def get_first(self):
        pass

    def get_last(self):
        pass

    def is_empty(self):
        pass

class FrameRingBuffer:
    def __init__(self, frame_size, max_frames, n_channels, dtype):
        self.frame_size = frame_size
        self.max_frames = max_frames
        self.n_channels = n_channels
        self.dtype = dtype
        self.lock = threading.Lock()

        self.write_idx = 0
        self.read_idx = 0
        self.size = 0

        self.buffer = np.zeros((max_frames, frame_size, n_channels), dtype=dtype)

    def push(self, frame):
        raise NotImplementedError

    def try_read(self):
        NotImplementedError

    def is_empty(self):
        raise NotImplementedError

    def get_size(self):
        raise NotImplementedError


class AudioProvider:
    """
    This needs to be refactored!
    """
    def __init__(self, path, frame_size, max_frames=10):
        self.backend = WaveBackend(path, frame_size)
        self.ringbuffer = FrameRingBuffer(
            frame_size=frame_size,
            max_frames=max_frames,
            n_channels=self.backend.n_channels,
            dtype=self.backend.dtype
        )
        self.running = True
        self.finished = False  # Add this flag

    async def start(self): 
        await asyncio.to_thread(self._run)

    def _run(self):
        frame_count = 0
        try:
            while self.running:
                frame = self.backend.read_frame()
                if frame is None:
                    print(f"End of file reached after {frame_count} frames")
                    break
                
                frame_count += 1
                
                # Try to push frame, but don't retry forever
                success = False
                for attempt in range(50):  # Reduced attempts
                    try:
                        self.ringbuffer.push(frame)
                        success = True
                        break
                    except BufferError:
                        if not self.running:  # Exit if stopped
                            break
                        time.sleep(0.01)  # Wait longer between attempts
                
                if not success:
                    print(f"Dropped frame {frame_count}")
                    
        except Exception as e:
            print(f"Error in audio provider: {e}")
        finally:
            print("Producer finished, setting flags...")
            self.running = False
            self.finished = True
            self.backend.close()


class SampleProcessor:
    """
    shoudl consume frames from the shared FrameRingBuffer
    For each frame, it should compute the average audio sample value. 
    Needs to work with frames sample by sample -> do the actual processing
    """
    def __init__(self, ringbuffer):
        self.ringbuffer = ringbuffer
        self.n_increase = self.decibel_increase(n_increase=1)

    def process(self):
        #returns the average for each frame/each channel
        frame = self.ringbuffer.try_read()
        if frame is None:
            return None

        # Ensure input is a numpy array for mean calculation
        if isinstance(frame, array.array):
            samples = np.frombuffer(frame, dtype=frame.typecode)
        elif isinstance(frame, np.ndarray):
            samples = frame
        else:
            raise TypeError("Unsupported frame type")

        # Compute average sample value across channels:
        if frame.ndim == 2:
            samples = frame.mean(axis=1)  # Average across channels
        else:
            samples = frame  # Mono

        avg = samples.mean()
        return avg
    
    def decibel_increase(self, n_increase):
        return 10 ** (n_increase / 20)

async def main(audio_file):
    """
    This is just a draft to check, NOT the atual solution
    """
    frame_size = 1024

    provider = AudioProvider(audio_file, frame_size) #creates a producer

    processor = SampleProcessor(provider.ringbuffer) #creates a consumer
    # Start the producer task
    reader_task = asyncio.create_task(provider.start()) #it starts the producer running in a separate thread
    #pushes each frame into the ring buffer
    frame_count = 0
    #consumer loop
    try:
        while True:
            avg = processor.process()
            if avg is not None:
                frame_count += 1
                print(f"Frame {frame_count}: Average sample value = {avg:.2f}")
            
            if provider.finished and provider.ringbuffer.is_empty():
                print("All frames processed.")
                break

            await asyncio.sleep(0.001)
            
    except KeyboardInterrupt:
        print("Interrupted by user")
        provider.running = False
    
    # Wait for producer to finish
    await reader_task
    print(f"Finished processing {frame_count} frames")

if __name__ == "__main__":
    audio_file = sys.argv[1]
    time0 = time.time()
    asyncio.run(main(audio_file))
    time1 = time.time()
    print(f"Total time: {time1 - time0:.2f} seconds")
    
"""
FrameProcessing is the chunk from previous code, some parts might be reused for this new structure
"""      

class FrameProcessing:
    def __init__(self, bit_depth, n_channels, n_increase=1):
        self.bit_depth = bit_depth
        self.buffer_size = 100
        self.buffer = [] 
        self.n_channels = n_channels
        self.n_increase = self.decibel_increase(n_increase)

    def process_stream(self, frame):
        boost = self.n_increase
        
        if len(frame) < 5:
            frame = self.channel_creation(frame)

        for channel_index, channel in enumerate(frame): 
            if self.clipping_detection == True: 
                print("CLIPPING DETECTED")
                if channel_index == 0:
                    raise RuntimeError("Audio clipping detected on 0th channel before any gain was applied. Boosting will further distort the audio")
                else:
                    new_frame = self.frame_swap(channel_index, frame)
            else:

                channel *= boost
                boost = self.decibel_increase((channel_index + 1) *self.n_increase)
    
        return frame

    def channel_creation(self, frame):
        #Creates more channels for boosting
        loudest_amplitude = np.argmax(np.max(np.abs(frame), axis=1))
        loudest_channel = frame[loudest_amplitude]

        channels = 5 - frame.shape[0]
        cloned_channels = []

        for i in range(channels):
            clone = loudest_channel.copy()
            cloned_channels.append(clone)
        cloned_array = np.array(cloned_channels)
        return np.concatenate([frame, cloned_array], axis=0)

    def clipping_detection(self, channel):
        #np.max(np.abs(channel)) > 1.0
        return np.max(channel) >= 1.0 or np.min(channel) <= -1.0

    def frame_swap(self, clipped_channel_idx, frame):
        #Will swap the frame of a clipped channel for an unclipped one.
        #If it clips before the last frame it is probably safe to swap
        #all the later channels as well for that particular frame.
        non_clipped_channels = []
        for ch_idx in range(frame.shape[0]):
            if ch_idx != clipped_channel_idx and np.max(np.abs(frame[ch_idx])) <= 1.0:
                non_clipped_channels.append(ch_idx)
        
        highest_idx = max(non_clipped_channels, key=lambda ch: np.max(np.abs(frame[ch])))
        frame[clipped_channel_idx] = frame[highest_idx]
        
        return frame

                        
    def decibel_increase(self, n_increase):
        return 10 ** (n_increase / 20)
            
    def amplify(self, sample):
        #gains and channels- boosted per channel
        return sample * self.n_increase

    def reconstruct(self, buffered_frames, frame_hop = 100):
        # Combine buffered frames
        n_frames = len(buffered_frames)
        n_channels, frame_size = buffered_frames[0].shape
        total_length = frame_hop * (n_frames - 1) + frame_size

        reconstruct_sig = np.zeros((n_channels, total_length))
        window = np.hanning(frame_size)
        
        for idx, frame in enumerate(buffered_frames):
            start = idx * frame_hop
            end = start + frame_size
        
            reconstruct_sig[:, start:end] += frame * window
        return reconstruct_sig

class Test:
  def __init__(self, test, bit_rate):
    self.audio = test
    self.bit_rate = bit_rate

#We need audio processing a
    #Amplification
    #Clipping detection
    #Frame windows
    #Frame-by-frame
    #Moving average

#We need conversion
    #32 bit float
    #Previous bit-depth agnostic

#We need Test
    #Makes test sound
    #Tests the sound
    #Spits out the output

    #TO CHANGE:

    #normalization (average that is adding up the averages with frames)
    #we want to have normalization that can be got rid of - the user needs to be able to assume the averages
    #accumulative average (each channel) and SD move average frame by frame??
    #prepass that provides the parameters for normalization, normalize frame by frame
    #number of channels should be checked
    #flag for fixing the clipped audio (non-audio clipped)
    #mono-audion that is not clipped 
    #add channels until 5 (gap 1 dB) - make that into a flag / put the number of channels as a flag
    #how much is the original gain per channel (check the difference betwee the highest that is not clipping and the lowest)
    #option to store in a file/ not necessarily
    #if we have several channels with diff gans (we assume that we know the gains)

    #the avergaes, the gains (for original ) should be passed to us  - we get this info
    #we can add separately the inducing gains(not the focus for now)
    #circular frames - ring buffer
    
    #send Jens local min/max - test of max has moved out of scope every time

#====GOALS====#
"""
- Clipping removal
- Normalisation
- Incrementality
- Clipping estimation i.e top 5% of values are in actuality clipped.
- Has to assume frame synchronisity
- Hardware requirements
- Has to handle multichannel files, or multiple files
    """

#Question: How does one detect clipping whilst being bit-depth agnostic?
