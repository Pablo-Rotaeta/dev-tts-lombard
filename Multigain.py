
import wave
import numpy as np
import asyncio
import threading
import sys
import time
import soundfile as sf

"""
Audio Processing System

→ WaveBackend reads file in blocks of the frame size
→ AudioProvider manages the producer thread 
→ Ring buffer stores frames of the specified size
→ SampleProcessor consumes and processes frames sample by sample

This system follows a producer-consumer pattern where:
- WaveBackend handles low-level file reading
- AudioProvider manages async production with ring buffer
- Consumers process samples through the ring buffer

"""

class WaveBackend:
    """
    A wrapper around Python's wave module that reads audio files frame by frame.
    
    This class provides low-level audio file reading with automatic data type conversion. 
    It reads raw audio data and converts it to not normalized float32 format suitable for downstream processing.
    
    Key Features:
    - Frame-by-frame audio reading
    - Automatic data type detection and conversion to float32 format
    - Support for multiple audio bit depths (8, 16, 24, 32-bit)
    - Multi-channel audio support
    
    Assumptions:
    - Currently optimized for 16-bit audio input
    - Output is always float32 without normalization
    - All audio data is loaded into memory frame by frame
    - Each frame contains a specified number of samples
    
    Attributes:
        frame_size (int): Number of samples to read at once
        wav (wave.Wave_read): Wave file object
        sample_width (int): Sample width in bytes
        bit_depth (int): Bit depth of the audio (8, 16, 24, or 32)
        n_channels (int): Number of audio channels
        sample_rate (int): Sample rate in Hz
        dtype (np.dtype): NumPy data type for the audio data
        max_value (float): Maximum value of the noise floor for scaling to float32
        total_frames (int): Total number of frames in the audio file
    """
    def __init__(self, path: str, frame_size: int):
        """
        Initialize the WaveBackend with an audio file.
        
        Args:
            path (str): Path to the audio file (must be a valid WAV file)
            frame_size (int): Number of samples to read at once
            
        Raises:
            wave.Error: If the file cannot be opened or is not a valid WAV file
            ValueError: If sample width is unsupported
        """
        
        self.frame_size = frame_size
        self.wav = wave.open(path, 'rb')

        self.sample_width = self.wav.getsampwidth()
        self.bit_depth = self.sample_width * 8

        self.n_channels = self.wav.getnchannels()
        self.sample_rate = self.wav.getframerate()
       
        self.dtype = self._get_dtype()

        self.max_value = self._get_noise_floor() #for scaling
        
        # Calculate total frames for debugging
        self.total_frames = self.wav.getnframes()
        print(f"Audio info: {self.n_channels} channels, {self.sample_rate}Hz, {self.total_frames} total frames")

    def _get_dtype(self) -> np.dtype:
        """
        Determine the appropriate NumPy data type based on sample width.
        
        Returns:
            np.dtype: Appropriate NumPy dtype (np.int8, np.int16, or np.int32)
            
        Raises:
            ValueError: If sample width is unsupported
        """
        if self.sample_width == 1:
            return np.int8
        elif self.sample_width == 2:
            return np.int16
        elif self.sample_width == 3:
            return np.int32 #24-bit stored as 32-bit
        elif self.sample_width == 4:
            return np.int32
        else:
            raise ValueError(f"Unsupported sample width: {self.sample_width}")
        

    def _24_to_32(self, raw_data: bytes) -> bytes:
        """
        Convert 24-bit audio data to 32-bit format by padding with zeros.
        
        Python's wave module doesn't handle 24-bit audio well, so we need to
        convert it to 32-bit format by padding each 24-bit sample with a zero byte.
        
        Args:
            raw_data (bytes): Raw 24-bit audio data
            
        Returns:
            bytes: Converted 32-bit audio data
        """
        samples_24 = len(raw_data) // 3
        samples_32 = bytearray(samples_24 * 4)
        
        for i in range(samples_24):
            # Read 3 bytes (24-bit sample) and pad to 4 bytes (32-bit)
            sample_24 = raw_data[i*3:(i+1)*3]
            # Pad with zero byte at the end (little-endian)
            samples_32[i*4:i*4+3] = sample_24
            samples_32[i*4+3] = 0
        
        return bytes(samples_32)
    
    def _get_noise_floor(self) -> float:
        """
        Calculate the maximum value for the given bit depth.
        
        This is used for scaling to convert integer samples to float32
        values.
        
        Returns:
            float: Maximum value (e.g., 32768.0 for 16-bit) 
        """
        return float(2 ** (self.bit_depth - 1)) #32768.0 for 16 bit


    def read_frame(self) -> np.ndarray:
        """
        Read a frame of audio data and convert it to float32 format.
        
        This method reads raw audio data, converts it to the appropriate NumPy data type,
        scales it to float32 values, and reshapes it to (samples, channels) format.
        
        Returns:
            np.ndarray or None: Audio frame as numpy array with shape (samples, channels)
                               and dtype float32, or None if end of file is reached
                               
        Process:
            1. Read raw audio data using wave.readframes()
            2. Convert to appropriate NumPy data type
            3. Scale to float32 range
            4. Reshape to (samples, channels) format
        """

        raw_data = self.wav.readframes(self.frame_size) #in bytes
        
        if not raw_data:
            return None
        
        #if self.sample_width == 3:
        #    raw_data = self._24_to_32(raw_data)

        # For 24-bit -> shift values in 32-bit containers
        #if self.bit_depth == 24:
        #    data = data // 256  # Shift right 8 bits
        #    data = np.frombuffer(raw_data, dtype=self.dtype)

        # SCALE 16 bit raw_data to numpy array 32 float 
        data = np.frombuffer(raw_data, dtype=self.dtype).astype(np.float32) / self.max_value
        
        # Reshape to (samples, channels)
        if self.n_channels == 1:
            return data.reshape(-1, 1)
        else:
            return data.reshape(-1, self.n_channels)

    def close(self):
        """
        Close the audio file and clean up resources.
        
        This method should be called when finished reading the audio file
        to ensure proper cleanup of file handles
        """
        if hasattr(self, 'wav') and self.wav:
            self.wav.close()
            self.wav = None


class RingBuffer:
    def __init__(self, frame_size, channels):
        self.frame_size = frame_size
        self.channels = channels
        self.ring = np.zeros((frame_size, channels), dtype=np.float32)
        self.size = 0
        self.read_pos = 0
        self.write_pos = 0
        self.lock = asyncio.Lock()
        self.not_full = asyncio.Condition(self.lock)
        self.not_empty = asyncio.Condition(self.lock)
        self.producer_finished = False

    def __len__(self):
        return self.size

    async def enqueue(self, sample):
        async with self.not_full:
            while self.size == self.frame_size:
                await self.not_full.wait()  
#            if self.size >= self.frame_size:
#                pass

            self.ring[self.write_pos] = sample
            self.write_pos = (self.write_pos + 1) % self.frame_size
            self.size += 1
            self.not_empty.notify()
    def peek(self):
        return self.ring[self.read_pos]

    async def dequeue(self):
        async with self.not_empty:
            while self.size == 0:
                if self.producer_finished:
                    return None
                await self.not_empty.wait()
            sample = self.ring[self.read_pos].copy()
            self.read_pos = (self.read_pos + 1) % self.frame_size
            self.size -= 1
            self.not_full.notify()
            return sample


    async def is_empty(self):
        async with self.lock:
            return self.size == 0
    
    async def mark_producer_finished(self):
        async with self.lock:
            self.producer_finished = True
            self.not_empty.notify_all()

    def __aiter__(self):
        return self


    async def __anext__(self):
        sample = await self.dequeue()
        if sample is None:
            raise StopAsyncIteration
        
        return sample


class AudioProvider:
    """
    Manages the producer side of the audio processing pipeline.
    
    This class runs WaveBackend in a separate async context and feeds frames into
    a ring buffer for consumers to process. It handles the coordination between
    file reading and sample distribution through a thread-safe ring buffer.
    
    Key Features:
    - Asynchronous audio production
    - Ring buffer management for sample distribution
    - Sample-by-sample processing (frames are split into individual samples)
    - Statistics tracking (samples read/dropped)
    - Thread-safe event signaling for consumers
    
    Architecture:
    Audio File → WaveBackend → AudioProvider → RingBuffer → Consumer(s)
    
    Attributes:
        backend (WaveBackend): WaveBackend instance for file reading
        ringbuffer (RingBuffer): Ring buffer for storing samples
        _running (bool): Flag indicating if producer is running
        _finished (bool): Flag indicating if producer has completed
        _samples_read (int): Counter for successfully read samples
        _samples_dropped (int): Counter for dropped samples
        data_event (threading.Event): Event for signaling data availability
    """
    def __init__(self, path: str, frame_size: int):
        """
        Initialize the AudioProvider with an audio file.
        
        Args:
            path (str): Path to the audio file
            frame_size (int, optional): Size of frames to read.
        """
        self.backend = WaveBackend(path, frame_size)
        self.ringbuffer = RingBuffer(frame_size, self.backend.n_channels)
        self._running = True
        self._finished = False
        self._samples_read = 0
        self._samples_dropped = 0

        self.data_event = threading.Event()  # Thread-safe event

    @property
    async def finished(self):
        """
        Check if producer is finished and ring buffer is empty.
        
        Returns:
            bool: True if producer is finished and ring buffer is empty
        """
        return self._finished and await self.ringbuffer.is_empty()
    
    @property
    def producer_finished(self):
        """
        Check if producer has finished reading the file.
        
        Returns:
            bool: True if producer has finished reading
        """
        return self._finished
    
    async def start(self):
        """
        Start the audio production process.
        
        This method starts the async producer that reads frames from the WaveBackend
        and pushes individual samples to the ring buffer. It handles the entire
        production lifecycle including cleanup and statistics reporting.
        
        Returns:
            None: This method completes when production finishes
        """
        await self._produce_frames()

    async def _produce_frames(self):
        """
         Main producer method that reads frames and pushes samples to the ring buffer.
        
        This method implements the core production logic:
        1. Reads frames from WaveBackend
        2. Splits frames into individual samples
        3. Attempts to push each sample to the ring buffer
        4. Tracks statistics for monitoring
        5. Handles cleanup and error management
        
        The method processes audio sample-by-sample rather than frame-by-frame
        to enable fine-grained control over audio processing and better handling
        of clipping detection in downstream processors.
        
        Error Handling:
        - Catches and logs any production errors
        - Ensures proper cleanup in finally block
        - Marks ring buffer as finished for consumers
        """
        try:
            while self._running:
                frame = self.backend.read_frame()
                if frame is None: #end of file
                    break
                for sample in frame: #WHICH SHAPE: array([L, R], dtype=np.int16)
                    if await self._try_push_sample(sample):
                        self._samples_read +=1
                        self.data_event.set()
                    else:
                        self._samples_dropped += 1

                    
        except Exception as e:
            print(f"Audio producer error: {e}")

        finally:
            self._running = False
            self._finished = True
            self.data_event.set()  # Wake up any waiting consumer
            await self.ringbuffer.mark_producer_finished()
            self.backend.close()
            self._print_stats()

    async def _try_push_sample(self, sample: np.ndarray) -> bool:
        """
        Attempt to push a single sample to the ring buffer.
        
        This method tries to enqueue a sample to the ring buffer. If the buffer
        is full or there's an error, it returns False to indicate the sample
        should be counted as dropped.
        
        Args:
            sample (np.ndarray): Audio sample to push (shape: (channels,))
            
        Returns:
            bool: True if sample was successfully pushed, False otherwise
        """
        try:
            await self.ringbuffer.enqueue(sample)  # Push individual sample
            return True
        except Exception:
            return False
    
    def _print_stats(self):
        """
        Print statistics about the production process.
        
        This method outputs useful information about how many samples were
        successfully read versus how many were dropped
        """
        print(f"Audio producer finished: {self._samples_read} samples read, {self._samples_dropped} samples dropped")

    def get_audio_info(self) -> tuple:
        """
        Get information about the audio file.
        
        Returns:
            tuple: (channels, sample_rate, total_frames)
                - channels (int): Number of audio channels
                - sample_rate (int): Sample rate in Hz
                - total_frames (int): Total number of frames in the file
        """
        return (self.backend.n_channels, self.backend.sample_rate, self.backend.total_frames)

   
class SampleProcessor:
    #should consume sample by sample from the shared FrameRingBuffer
    def __init__(self, channels, bit_depth, tgt_channels = 5):
        self.channels = channels
        self.bit_depth = bit_depth
        self.tgt_channels = tgt_channels

        self.overfill_limits()

    def channel_creation(self, sample):
        #Creates more channels for boosting
        loudest_amplitude = np.argmax(np.max(np.abs(sample))) #need to fix!! [row]
        loudest_sample = sample[loudest_amplitude]

        req_samples = self.tgt_channels - sample.shape[0]
        cloned_samples = []

        for i in range(req_samples):
            clone = loudest_sample.copy()
            cloned_samples.append(clone)

        cloned_array = np.array(cloned_samples)
        return np.concatenate([sample, cloned_array], axis=0) #[0.2 , 0.3, 1, 1, 1]

    def overfill_limits(self):
        self.max = 2**(self.bit_depth - 1) - 1
        self.min = -2**(self.bit_depth - 1)

    def overfill_detection(self, sample):
        return np.max(sample) >= self.max or np.min(sample) <= self.min

    def decibel_increase(self, n_increase):
        return 10 ** (n_increase / 20)

    def amplify(self, sample):
        #====== OLD APPROACH ======# 
        #gain = self.decibel_increase((channel_idx))
        #amplified = sample * gain
        if not hasattr(self, '_gains_cache'):
            db_increases = np.arange(1, len(sample) + 1)
            self._gains_cache = self.decibel_increase(db_increases)

        return sample * self._gains_cache

    #max(self.min, min(self.max, amplified)) #CLAMPING TAKES MAX and MIN. 
    #is it what we need? amplifying in range?

    def sample_swap(self, sample):

        #TODO To fix sample swap, wherein it finds the clipped sample and swaps it
        clipped = np.abs(sample) >= 1

        if np.sum(clipped) > 5:
            raise RuntimeError("All channels clipped, cannot recover audio")

        non_clipped = ~clipped

        non_clipped_idx = np.where(non_clipped, np.abs(sample), 0)
        loudest_channel_idx = np.argmax(non_clipped_idx)
        loudest_channel_sample = sample[loudest_channel_idx]

        sample[np.abs(sample) >= 1] = loudest_channel_sample        

        return sample
    
    def clipping_detection(self, previous_sample, sample, next_sample):
        clipped = np.max(sample) >= self.max or np.min(sample) <= self.min
        repeated = np.any(sample == previous_sample) or np.any(sample == next_sample)
        return clipped and repeated


    def process_stream(self, sample, previous_sample, next_sample):

        if len(sample) < self.tgt_channels:
            sample = self.channel_creation(sample)

        #amplified = np.zeros_like(sample, dtype=np.float32)
        clipped = np.zeros(self.channels, dtype=bool)

        # 1. Detect clipped channels before amplification
        if self.clipping_detection(previous_sample, sample, next_sample):
            if len(sample) == 1:
                raise RuntimeError("Audio clipping detected on mono-channel before any gain was applied. Boosting will further distort the audio")
            else:
                sample = self.sample_swap(sample)

        #for ch in range(self.channels):
        #    if self.clipping_detection(sample[ch]):
        #        clipped[ch] = True

        # 2. If all clipped, discard sample
        #if np.all(clipped):
        #    print("clipping detected")
        #    raise RuntimeError("all channels are clipped")

        # 3. Amplify non-clipped channels
        amplified_samples = self.amplify(sample)

        #====== OLD APPROACH ======# 
        #for ch in range(self.channels):
        #    if not clipped[ch]: #False
        #        amplified[ch] = self.amplify(sample[ch], ch + 1)
        #    else:
        #        amplified[ch] = 0  # Placeholder for now

        # Now detect clipping AFTER AMPLIFICATION
        #for ch in range(self.channels):
         #   if self.clipping_detection(sample[ch]):
         #       clipped[ch] = True

        #if np.any(clipped):
        #    sample = self.replace_clipped_channels(sample, clipped)

        # 4. Replace clipped channels with amplified value of best non-clipped channel
        #if np.any(clipped):
        #    amplified = self.replace_clipped_channels(amplified, clipped)

        if self.overfill_detection(amplified_samples):
            if len(amplified_samples) == 1:
                raise RuntimeError("Audio clipping detected on mono-channel after gain was applied. Boosting will distort the audio")
            else:
                amplified_samples = self.sample_swap(amplified_samples)


        # 5. Clamp and output
       # return amplified.astype(sample.dtype)
        return amplified_samples


async def main(audio_file, output_file = None):
    """
    This is just a draft to check, NOT the atual solution
    """
    if output_file is None:
        output_file = audio_file.replace('.wav', '_processed.wav')

    provider = AudioProvider(audio_file, frame_size=1024) #creates a producer
    processor = SampleProcessor(provider.backend.bit_depth, provider.backend.n_channels) 
    ringbuffer = provider.ringbuffer
    #Get info:
    channels, rate, total = provider.get_audio_info()
    bit_depth = provider.backend.bit_depth

    # Start producer
    producer_task = asyncio.create_task(provider.start())


    start_time = time.time()

    #Processing sample by sample, saving into a buffer processed samples

    buffer_size = 1024
    buffer = np.zeros((buffer_size, processor.tgt_channels), dtype=np.float32) #[buffer_size, channels]
    buffer_index = 0

    # Counters
    consumed = 0
    buffers_written = 0
    first_write = True
    
    #previous_sample = await ringbuffer.__anext__()
    previous_sample = None

    async for sample in ringbuffer:
        
        next_sample = provider.ringbuffer.peek()
        processed_sample = processor.process_stream(sample, previous_sample, next_sample)
        previous_sample = sample
        consumed += 1
        

        buffer[buffer_index] = processed_sample
        buffer_index +=1

        if buffer_index == buffer_size:
            write_buffer_to_file(buffer, output_file, rate, bit_depth, channels, first_write)
            first_write = False
            buffers_written += 1

            buffer_index = 0

            #if buffers_written % 10 == 0:  # Print progress every 10 buffers
               # print(f"Written {buffers_written} buffers, {consumed} samples processed")
        
    if buffer_index > 0:
            # Write only the filled portion
            partial_buffer = buffer[:buffer_index]
            write_buffer_to_file(partial_buffer, output_file, rate, bit_depth, channels, first_write)
            buffers_written += 1
            print(f"Final partial buffer written with {buffer_index} samples")
         

    await producer_task
    end_time = time.time()

    
    print(f"\nProcessing completed!")
    print(f"Input: {audio_file}")
    print(f"Output: {output_file}")
    print(f"Consumed {consumed} samples")
    print(f"Written {buffers_written} buffers")
    print(f"Audio: {channels} channels, {rate} Hz, {bit_depth} bit")
    print(f"Expected samples: {total * channels}")
    print(f"Processing time: {end_time - start_time:.2f} seconds")

def write_buffer_to_file(buffer, output_file, rate, bit_depth, channels, first_write=False):
    """
    Write buffer directly to WAV file
    """
    # Convert float32 back to original bit depth
    if bit_depth == 16:
        # Scale from [-1, 1] to int16 range
        audio_data = (buffer * 32767).astype(np.int16)

    if first_write:
        sf.write(output_file, audio_data, rate, format='WAV', subtype=f'PCM_{bit_depth}') #Create new file and write first buffer
    else:
        # Append to existing file
        with sf.SoundFile(output_file, mode='r+') as f:
            f.seek(0, sf.SEEK_END)  # Go to end of file
            f.write(audio_data)
    

if __name__ == "__main__":
    audio_file = sys.argv[1]
    time0 = time.time()
    asyncio.run(main(audio_file))
    time1 = time.time()
    print(f"\nTotal execution time: {time1 - time0:.2f} seconds")



####################################################################################################
####################################################################################################
####################################################################################################
####################################################################################################
####################################################################################################
####################################################################################################
####################################################################################################
####################################################################################################

    
"""
FrameProcessing is the chunk from previous code, some parts might be reused for this new structure
"""      
####################################################################################################
####################################################################################################
####################################################################################################
####################################################################################################
####################################################################################################
####################################################################################################
####################################################################################################
####################################################################################################
####################################################################################################
class FrameProcessing:
    def __init__(self, bit_depth, n_channels, n_increase=1):
        self.bit_depth = bit_depth
        self.ring_size = 100
        self.ring = [] 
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
