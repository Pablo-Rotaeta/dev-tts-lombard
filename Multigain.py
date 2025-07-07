"""This is a possible skeleton for the Software Components
- Input: x bit depth 
- Output: 2 options: 
    1. x (same) bit depth 
    2. 32 bit float (no clipping)
    3. chosen bit depth (possible clipping)

Sliding window/ frame:
    frame = x samples
    hop = 1 sample (try out several ones to see speed/memory)

    Write in file results about it.
"""

import numpy as np
import soundfile as sf
from collections import deque
import sys
from time import time

class RingBuffer:
    def __init__(self, size):
        self.size = size
        pass

class AudioProcessing:
    def __init__(self, audio_file="Adele_train.wav", bit_depth=16):
        self.audio_file = audio_file
        self.frame_size = 1024
        self.sample_rate = None
        self.audio_data = None
        self.bit_depth = bit_depth
        self.channels = sf.info(audio_file).channels

    def load_audio(self):
        info = sf.info(self.audio_file)
        bit_depth = int(info.subtype_info.split()[1])
        assert self.bit_depth == bit_depth, f"Given bit depth:{self.bit_depth}  does not match file bit depth: {bit_depth}"

    def frame_window(self, audio_file, frame_size=1024, hop_size=100, block_size=4096):
        with sf.SoundFile(audio_file) as f:
            num_channels = f.channels
            buffers = [deque(maxlen=frame_size + block_size) for ch in range(num_channels)]
            #one buffer per channel

            while True:
                block = f.read(frames=block_size, always_2d=True)
                if block.shape[0] == 0:
                    break

                for ch in range(num_channels):
                    buffers[ch].extend(block[:, ch]) #append new samples to each channel

                max_frames = len(buffers[0]) - frame_size + 1
                if max_frames <= 0:
                    continue

                for i in range(0, max_frames, hop_size):
                    frame=np.stack([np.array(buffers[ch])[i : i +frame_size] for ch in range(num_channels)])
                    yield frame

                #keep the overlapping part between blocks
                for ch in range(num_channels):
                    buffers[ch] = deque(list(buffers[ch])[-(frame_size - 1):], maxlen=frame_size + block_size)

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


if __name__ == '__main__':
    audio_file = 'Adele_train.wav'
    
    info = sf.info(audio_file)    
    db = 1 


    audiop = AudioProcessing(audio_file)

    framep= FrameProcessing(audiop.bit_depth, audiop.channels, db)
    time0 = time()
    buffered_frames = []
    for frame in audiop.frame_window(audio_file):
#        for ch_idx, channel_data in enumerate(frame):
#            print(f"Channel {ch_idx} values:", channel_data)
        frame=framep.process_stream(frame)
        buffered_frames.append(frame.copy())
    
    output_signal = framep.reconstruct(buffered_frames, frame_hop=100)

    sf.write("output.wav", output_signal.T,samplerate=info.samplerate)
        
    time1 = time()
    print(time1 - time0)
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
