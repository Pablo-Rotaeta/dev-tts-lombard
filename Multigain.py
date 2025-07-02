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

class AudioProcessing:
    def __init__(self, audio_file, bit_depth):
        self.audio_file = audio_file
        self.frame_size = 100
        self.sample_rate = None
        self.audio_data = None
        self.bit_depth = bit_depth

    def load_audio(self):
        self.audio_data, self.sample_rate = sf.read(self.audio_file)
        info = sf.info(self.audio_file)
        bit_depth = info.subtype_info
        assert self.bit_depth == bit_depth

    def frame_yielder(self):
        total_samples = len(self.audio_data)
        for start in range(0, total_samples, self.frame_size): #step fame size
            end = start + self.frame_size
            yield self.audio_data[start:end]


class FrameProcessing:
    def __init__(self, bit_depth, n_channels=5, n_increase=1):
        self.bit_depth = bit_depth
        self.buffer_size = 100
        self.buffer = [] 
        self.n_channels = n_channels
        self.n_increase = n_increase

    def process_stream(self, frame_gen):
        for frame in frame_gen:
            boost = 0
            for channel in self.n_channels:
                frame = self.amplify(frame)
                clipped = self.clipping_detection(frame)
                boost += self.n_increase
                
                if clipped == True:
                    frame = self.clipping_removal(frame)
            
    def clipping_detection(self, frame, bit_depth):
        upper_bounds = 2 ** (bit_depth - 1)
        lower_bounds = -upper_bounds
        return lower_bounds <= frame <= upper_bounds

    def clipping_removal(self, frame):
        raise NotImplementedError

    def amplify(self, frame):
        #gains and channels- boosted per channel
        raise NotImplementedError

    def reconstruct(self, buffered_frames):
        # Combine buffered frames
        raise NotImplementedError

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

#Possible Steps:
    #step 1. Read the file, identify the channels
    #step 2. Choose a window size (number of samples per frame) + a hop size (how much needs to move)
    #step 3. Apply different gain per channels in that frame + amplify samples in that window.
    #step 4. detect clipping within each frame and choose the best segment(channel)
    #step 5. highest gain without clipping
    #step 6. reconstruct the signal
 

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
