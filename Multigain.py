import wave
import numpy as np
import asyncio
import threading
import sys
import time
import soundfile as sf
import argparse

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
    It reads raw audio data and converts it to normalized float32 format suitable for downstream processing.
    
    Key Features:
    - Frame-by-frame audio reading
    - Automatic data type detection and conversion to float32 format
    - Support for multiple audio bit depths (8, 16, 24, 32-bit)
    - Multi-channel audio support
    
    Assumptions:
    - Currently optimized for 16-bit audio input
    - Output is float32, scaled based on bit depth (e.g., divided by 32768 for 16-bit)
    - No peak normalization is applied (i.e., values may not span full [-1.0, 1.0] range)
    - Each frame contains a specified number of samples
    - All audio data is loaded and processed in chunks (frames)
    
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
    def __init__(self, path: str, frame_size: int) -> None:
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
            3. Scale to float32 range using bit depth
            4. Reshape to (samples, channels) format
        """

        raw_data = self.wav.readframes(self.frame_size) #in bytes
        
        if not raw_data:
            return None
        
        # SCALE 16 bit raw_data to numpy array 32 float 
        data = np.frombuffer(raw_data, dtype=self.dtype).astype(np.float32) / self.max_value
        
        # Reshape to (samples, channels)
        if self.n_channels == 1:
            return data.reshape(-1, 1)
        else:
            return data.reshape(-1, self.n_channels)

    def close(self) -> None:
        """
        Close the audio file and clean up resources.
        
        This method should be called when finished reading the audio file
        to ensure proper cleanup of file handles
        """
        if hasattr(self, 'wav') and self.wav:
            self.wav.close()
            self.wav = None


class RingBuffer:
    """
    This class implements a circular buffer that enables efficient producer-consumer
    patterns for audio processing. It provides thread-safe operations and 
    allows multiple async consumers to safely access samples while a producer fills the buffer.
    
    Key Features:
    - Asynchronous enqueue/dequeue operations with proper blocking
    - Thread-safe access using asyncio locks and conditions
    - Circular buffer implementation for memory efficiency
    - Producer-consumer coordination with finish signaling
    - Async iteration support for easy consumer implementation
    
    Architecture:
    Producer → enqueue() → [Ring Buffer] → dequeue() → Consumer(s)
    
    The buffer automatically handles blocking when full (producer waits) or empty
    (consumer waits), and provides proper signaling when the producer finishes.
    
    Attributes:
        frame_size (int): Maximum number of samples the buffer can hold
        channels (int): Number of audio channels per sample
        ring (np.ndarray): Circular buffer storage array with shape (frame_size, channels)
        size (int): Current number of samples in the buffer
        read_pos (int): Current read position in the circular buffer
        write_pos (int): Current write position in the circular buffer
        lock (asyncio.Lock): Main lock for thread-safe operations
        not_full (asyncio.Condition): Condition for producer blocking when buffer is full
        not_empty (asyncio.Condition): Condition for consumer blocking when buffer is empty
        producer_finished (bool): Flag indicating if producer has finished adding samples
    """
    def __init__(self, frame_size: int, channels: int) -> None:
        """
        Initialize the ring buffer with specified capacity and channel configuration.
        
        Args:
            frame_size (int): Maximum number of samples the buffer can store
            channels (int): Number of audio channels per sample
        """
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

    def __len__(self) -> int:
        """
        Return the current number of samples in the buffer.
        
        Returns:
            int: Number of samples currently stored in the buffer
        """
        return self.size

    async def enqueue(self, sample: np.ndarray) -> None:
        """
        Add a sample to the buffer, blocking if the buffer is full.
        
        This method adds a single audio sample to the buffer. If the buffer is full,
        it will block until space becomes available. This ensures proper back-pressure
        in the producer-consumer chain.
        
        Args:
            sample (np.ndarray): Audio sample to add with shape (channels,)
            
        Note:
            This method is thread-safe and will block the calling coroutine if the
            buffer is full until space becomes available.
        """
        async with self.not_full:
            while self.size == self.frame_size:
                await self.not_full.wait()  

            self.ring[self.write_pos] = sample
            self.write_pos = (self.write_pos + 1) % self.frame_size
            self.size += 1
            self.not_empty.notify()

    def peek(self):
        """
        Return the next sample without removing it from the buffer.
        
        This method allows consumers to look at the next sample that would be
        returned by dequeue() without actually consuming it. Useful for lookahead
        processing or sample comparison.
        
        Returns:
            np.ndarray: The next sample in the buffer with shape (channels,)
            
        Note:
            This method is not async and doesn't check if the buffer is empty.
            Use with caution and ensure the buffer has samples before calling.
        """
        return self.ring[self.read_pos]

    async def dequeue(self) -> np.ndarray:
        """
        Remove and return the next sample from the buffer.
        
        This method removes the next sample from the buffer and returns it. If the
        buffer is empty, it will block until a sample becomes available or the
        producer finishes. When the producer finishes and the buffer is empty,
        it returns None to signal end-of-stream.
        
        Returns:
            np.ndarray or None: Audio sample with shape (channels,) or None if
                               producer finished and buffer is empty
                               
        Note:
            This method is thread-safe and will block the calling coroutine if the
            buffer is empty until a sample becomes available or the producer finishes.
        """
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


    async def is_empty(self) -> bool:
        """
        Check if the buffer is currently empty.
        
        Returns:
            bool: True if the buffer contains no samples, False otherwise
            
        Note:
            This method is thread-safe and provides a consistent view of the
            buffer state at the time of the call.
        """
        async with self.lock:
            return self.size == 0
    
    async def mark_producer_finished(self) -> None:
        """
        Mark the producer as finished and notify all waiting consumers.
        
        This method signals that no more samples will be added to the buffer.
        It wakes up all consumers waiting on empty buffer conditions, allowing
        them to properly handle end-of-stream scenarios.
        
        Note:
            This should be called by the producer when it has finished adding
            all samples to ensure consumers can detect end-of-stream.
        """
        async with self.lock:
            self.producer_finished = True
            self.not_empty.notify_all()

    def __aiter__(self) -> "RingBuffer":
        """
        Return self as an async iterator.
        
        Returns:
            RingBuffer: Self reference for async iteration
        """
        return self


    async def __anext__(self) -> np.ndarray:
        """
        Return the next sample in async iteration.
        
        This method enables the buffer to be used in async for loops, automatically
        handling end-of-stream detection and raising StopAsyncIteration when the
        producer finishes and the buffer is empty.
        
        Returns:
            np.ndarray: Next audio sample with shape (channels,)
            
        Raises:
            StopAsyncIteration: When producer finished and buffer is empty
        """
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
    def __init__(self, path: str, frame_size: int) -> None:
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
    async def finished(self) -> bool:
        """
        Check if producer is finished and ring buffer is empty.
        
        Returns:
            bool: True if producer is finished and ring buffer is empty
        """
        return self._finished and await self.ringbuffer.is_empty()
    
    @property
    def producer_finished(self) -> bool:
        """
        Check if producer has finished reading the file.
        
        Returns:
            bool: True if producer has finished reading
        """
        return self._finished
    
    async def start(self) -> None:
        """
        Start the audio production process.
        
        This method starts the async producer that reads frames from the WaveBackend
        and pushes individual samples to the ring buffer. It handles the entire
        production lifecycle including cleanup and statistics reporting.
        
        Returns:
            None: This method completes when production finishes
        """
        await self._produce_frames()

    async def _produce_frames(self) -> None:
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
                for sample in frame: #SHAPE: array([L, R], dtype=np.int16)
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
    
    def _print_stats(self) -> None:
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
    """
    Real-time audio sample processor with clipping detection and multi-channel amplification.
    
    This class processes individual audio samples to detect and handle clipping artifacts
    while applying progressive amplification across multiple channels.
    
    Key Features:
    - Clipping detection 
    - Dynamic channel creation by cloning loudest channels
    - Progressive amplification with decibel-based gain calculation
    - Sample swapping for clipping recovery
    - Configurable target channel count for audio enhancement
    
    Processing Pipeline:
    Input Sample → Channel Creation → Clipping Detection → Sample Swapping → Amplification → Output
    
    Attributes:
        channels (int): Number of input audio channels
        bit_depth (int): Bit depth of the audio (8, 16, 24, or 32)
        tgt_channels (int): Target number of output channels
        max (float): Maximum amplitude value for the given bit depth
        min (float): Minimum amplitude value for the given bit depth
        _gains_cache (np.ndarray): Cached gain values for amplification efficiency
    """
     
    #should consume sample by sample from the shared FrameRingBuffer
    def __init__(self, channels: int, bit_depth: int, tgt_channels:int = 1, db = 1) -> None:
        """
        Initialize the sample processor with audio parameters.
        
        Args:
            channels (int): Number of input audio channels
            bit_depth (int): Bit depth of the audio (8, 16, 24, or 32)
            tgt_channels (int, optional): Target number of output channels. Defaults to 1.
        """
        self.channels = channels
        self.bit_depth = bit_depth
        self.tgt_channels = tgt_channels
        self.db = db
        self.overfill_limits()

    def channel_creation(self, sample: np.ndarray) -> np.ndarray:
        """
        Create additional channels by cloning the loudest existing channel.
        
        This method expands the number of channels in a sample by identifying the
        channel with the highest amplitude and creating copies of it.
        
        Args:
            sample (np.ndarray): Input audio sample with shape (channels,)
            
        Returns:
            np.ndarray: Expanded sample with shape (tgt_channels,) containing
                       original channels plus cloned channels
        """
        #Creates more channels for boosting
        loudest_amplitude = np.argmax(np.max(np.abs(sample))) 
        loudest_sample = sample[loudest_amplitude]

        req_samples = self.tgt_channels - sample.shape[0]
        cloned_samples = []

        for i in range(req_samples):
            clone = loudest_sample.copy()
            cloned_samples.append(clone)

        cloned_array = np.array(cloned_samples)
        return np.concatenate([sample, cloned_array], axis=0) 

    def overfill_limits(self) -> float:
        """
        Calculate and store the amplitude limits for the current bit depth.
        
        This method computes the maximum and minimum amplitude values based on the
        bit depth to establish clipping detection thresholds. 
        
        Sets:
            self.max (float): Maximum amplitude value (e.g., 32767 for 16-bit)
            self.min (float): Minimum amplitude value (e.g., -32768 for 16-bit)
        """
        self.max = 2**(self.bit_depth - 1) - 1
        self.min = -2**(self.bit_depth - 1)

    def overfill_detection(self, sample: np.ndarray) -> bool:
        """
        Detect if a sample contains amplitude values that exceed bit depth limits.
        
        This method checks if any channel in the sample has amplitude values that
        exceed the maximum or minimum values for the current bit depth.
        
        Args:
            sample (np.ndarray): Audio sample to check with shape (channels,)
            
        Returns:
            bool: True if any channel exceeds amplitude limits, False otherwise
        """
        return np.max(sample) >= self.max or np.min(sample) <= self.min

    def decibel_increase(self, n_increase: np.ndarray) -> np.ndarray:
        """
        Calculate linear gain factor from decibel increase.
        
        This method converts decibel values to linear gain factors using the standard
        formula: gain = 10^(dB/20). 
        
        Args:
            n_increase (float or np.ndarray): Decibel increase value(s)
            
        Returns:
            float or np.ndarray: Linear gain factor(s) corresponding to the dB increase
        """
        return 10 ** (n_increase * 0.2)

    def amplify(self, sample: np.ndarray) -> np.ndarray:
        """
        Apply progressive amplification to multi-channel audio sample.
        
        This method applies different gain levels to each channel, with each subsequent
        channel receiving 1dB more gain than the previous.
        
        Args:
            sample (np.ndarray): Input audio sample with shape (channels,)
            
        Returns:
            np.ndarray: Amplified sample with same shape as input
            
        """
        if not hasattr(self, '_gains_cache'):
            db_increases = np.arange(1, len(sample) + self.db)
            self._gains_cache = self.decibel_increase(db_increases)

        return sample * self._gains_cache

    def sample_swap(self, sample: np.ndarray):
        """
        Replace clipped channels with the loudest non-clipped channel.
        
        This method implements a clipping recovery technique by identifying clipped
        channels and replacing them with the loudest non-clipped channel.
        
        Args:
            sample (np.ndarray): Input audio sample with shape (channels,)
            
        Returns:
            np.ndarray: Sample with clipped channels replaced
            
        Raises:
            RuntimeError: If all channels are clipped (recovery impossible)
        """

        clipped = np.abs(sample) >= 1

        if np.sum(clipped) > 5:
            raise RuntimeError("All channels clipped, cannot recover audio")

        non_clipped = ~clipped

        non_clipped_idx = np.where(non_clipped, np.abs(sample), 0)
        loudest_channel_idx = np.argmax(non_clipped_idx)
        loudest_channel_sample = sample[loudest_channel_idx]

        sample[np.abs(sample) >= 1] = loudest_channel_sample        

        return sample
    
    def clipping_detection(self, previous_sample: np.ndarray, sample: np.ndarray, next_sample: np.ndarray) -> bool:
        """
        Detect clipping artifacts using temporal analysis.
        
        This method implements sophisticated clipping detection by checking
        if sample exceeds amplitude limits [-1; 1] and analyzing the current
        sample in the context of its temporal neighbors. 
        
        Args:
            previous_sample (np.ndarray): Previous audio sample with shape (channels,)
            sample (np.ndarray): Current audio sample with shape (channels,)
            next_sample (np.ndarray): Next audio sample with shape (channels,)
            
        Returns:
            bool: True if clipping is detected, False otherwise
            
        """
        clipped = np.max(sample) >= 1 or np.min(sample) <= -1
        repeated = np.any(sample == previous_sample) or np.any(sample == next_sample)
        return clipped and repeated


    def process_stream(self, sample: np.ndarray, previous_sample: np.ndarray, next_sample: np.ndarray) -> np.ndarray:
        """
        Process a single audio sample with full clipping detection and amplification.
        
        This is the main processing method that coordinates all aspects of sample
        processing including channel expansion, clipping detection, sample swapping,
        and amplification.
        
        Args:
            sample (np.ndarray): Current audio sample with shape (channels,)
            previous_sample (np.ndarray): Previous audio sample with shape (channels,)
            next_sample (np.ndarray): Next audio sample with shape (channels,)
            
        Returns:
            np.ndarray: Processed audio sample with shape (tgt_channels,)
            
        Raises:
            RuntimeError: If clipping detected on mono channel (cannot recover)
            RuntimeError: If too many channels are clipped (recovery impossible)
        """    
        if len(sample) < self.tgt_channels:
            sample = self.channel_creation(sample)

        clipped = np.zeros(self.channels, dtype=bool)

        # 1. Detect clipped channels before amplification
        if self.clipping_detection(previous_sample, sample, next_sample):
            if len(sample) == 1:
                raise RuntimeError("Audio clipping detected on mono-channel before any gain was applied. Boosting will further distort the audio")
            else:
                sample = self.sample_swap(sample)
        
        # 2. Amplify non-clipped channels
        amplified_samples = self.amplify(sample)

        return amplified_samples


async def main() -> None:
    """
    Main audio processing function that orchestrates the entire pipeline.
    
    This function coordinates the audio processing workflow by setting up the producer,
    processor, and consumer components, then managing the sample-by-sample processing
    with buffered output writing. All parameters are obtained from command-line arguments.
    
    Processing Architecture:
    Audio File → WaveBackend → AudioProvider → RingBuffer → SampleProcessor → Output Buffer → WAV File

    1. AudioProvider reads frames and feeds samples to a ring buffer
    2. Main consumer loop processes samples one by one
    3. Processed samples are collected in output buffers
    4. Buffers are written to disk when full or at completion
    
    Command-line Arguments:
        -f, --filename (required): Path to the input audio file (must be WAV format)
        -b, --bit_depth (required): The bit depth of the provided file
        -t, --output_file (optional): Path for the output file. If not provided, generates
                                     filename by appending '_processed' to input filename.
        -tc, --tgt_channels (optional): The desired amount of channels. If not provided,
                                       uses the same number of channels as input file.
        -db, --decibel (optional): The dB increase per channel. Defaults to 1.
        -v, --verbose (optional): Writing data during processing.        
    Raises:
        FileNotFoundError: If the input audio file doesn't exist
        ValueError: If bit depth mismatch between file and command line arguments
        RuntimeError: If clipping detection fails or audio processing encounters errors
        AssertionError: If provided bit depth doesn't match file bit depth
    """

 
    parser = argparse.ArgumentParser(
            prog='Multigain',
            description = 'Boosts provided signals whilst aiming to maintain integrity'
            )

    parser.add_argument(
            '-f', '--filename',
            type = str,
            required = True,
            help = 'Path to the file to be processed'
            )

    parser.add_argument(
            '-b', '--bit_depth',
            type = int,
            required = True,
            help = 'The bit depth of the provided file'
            )

    parser.add_argument(
            '-t', '--output_file',
            type = str,
            help = 'The path to where you want the file to be stored'
            )

    parser.add_argument(
            '-tc', '--tgt_channels',
            type = int,
            help = 'The desired amount of channels'
            )
    
    parser.add_argument(
            '-db', '--decibel',
            type = int,
            default = 1,
            help = "The dB increase per channel"
            )
    
    parser.add_argument(
            '-v', '--verbose',
            action = 'store_true',
            help = "Writing data during processing"
            )

    args = parser.parse_args()
    print(args)
    if args.output_file is None:
        args.output_file = args.filename.replace('.wav', '_processed.wav')


    provider = AudioProvider(args.filename, frame_size=1024) #creates a producer
    assert args.bit_depth == provider.backend.bit_depth, f"Provided bit depth of {args.bit_depth} does not match file bit depth of {provider.backend.bit_depth}"

    if args.tgt_channels is None:
        args.tgt_channels = provider.backend.n_channels


    processor = SampleProcessor(provider.backend.bit_depth, args.tgt_channels, args.decibel) 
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
    
    previous_sample = None

    async for sample in ringbuffer:
        
        next_sample = provider.ringbuffer.peek()
        processed_sample = processor.process_stream(sample, previous_sample, next_sample)
        previous_sample = sample
        consumed += 1
        

        buffer[buffer_index] = processed_sample
        buffer_index +=1

        if buffer_index == buffer_size:
            await write_buffer_to_file(buffer, args.output_file, rate, bit_depth, channels, first_write)
            first_write = False
            buffers_written += 1

            buffer_index = 0
            if args.verbose:
                if buffers_written % 10 == 0:  # Print progress every 10 buffers
                    print(f"Written {buffers_written} buffers, {consumed} samples processed")
        
    if buffer_index > 0:
            # Write only the filled portion
            partial_buffer = buffer[:buffer_index]
            await write_buffer_to_file(partial_buffer, args.output_file, rate, bit_depth, channels, first_write)
            buffers_written += 1
            print(f"Final partial buffer written with {buffer_index} samples")
         

    await producer_task
    end_time = time.time()

    
    print(f"\nProcessing completed!")
    print(f"Input: {args.filename}")
    print(f"Output: {args.output_file}")
    print(f"Consumed {consumed} samples")
    print(f"Written {buffers_written} buffers")
    print(f"Audio: {channels} channels, {rate} Hz, {bit_depth} bit")
    print(f"Expected samples: {total * channels}")
    print(f"Processing time: {end_time - start_time:.2f} seconds")

async def write_buffer_to_file(buffer: np.ndarray, output_file: str, rate: int, bit_depth: int, channels: int, first_write:bool=False)->None:
    """
    Write processed audio buffer to WAV file with format conversion.
    
    This function handles the conversion of processed float32 audio data back to
    the original bit depth format and writes it to a WAV file. It supports both
    creating new files and appending to existing files for streaming output.
    
    The function automatically handles:
    - Float32 to integer conversion based on 16 bit depth
    - Proper scaling to avoid clipping during conversion
    - File creation vs. appending based on first_write flag
    - WAV format specification and metadata
    
    Args:
        buffer (np.ndarray): Processed audio data with shape (samples, channels)
                           and dtype float32 in range [-1.0, 1.0]
        output_file (str): Path to the output WAV file
        rate (int): Sample rate in Hz for WAV file metadata
        bit_depth (int): Target bit depth for output (8, 16, 24, or 32)
        channels (int): Number of audio channels
        first_write (bool, optional): If True, creates new file. If False, appends
                                    to existing file. Defaults to False.
        
    Raises:
        ValueError: If bit_depth is not supported (currently only 16-bit implemented)
        IOError: If file cannot be created or written to
        PermissionError: If insufficient permissions for file operations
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
#    audio_file = sys.argv[1]
    time0 = time.time()
    asyncio.run(main())
    time1 = time.time()
    print(f"\nTotal execution time: {time1 - time0:.2f} seconds")

