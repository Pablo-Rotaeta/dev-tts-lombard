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


class AudioProcessing:
    def __init__(self, audio_file="Adele_train.wav", bit_depth=16):
        self.audio_file = audio_file
        self.frame_size = 1024
        self.sample_rate = None
        self.audio_data = None
        self.bit_depth = bit_depth

    def load_audio(self):
        info = sf.info(self.audio_file)
        bit_depth = int(info.subtype_info.split()[1])
        print(type(bit_depth), type(self.bit_depth))
        assert self.bit_depth == bit_depth, f"Given bit depth:{self.bit_depth}  does not match file bit depth: {bit_depth}"

    def sample_yielder(self, audio_file):
        with sf.SoundFile(self.audio_file) as f:
            channels = f.channels 
            while True:
                sample = f.read(frames=1)
                yield sample

    def frame_window(self,frame_size=1024, hop_size=1):

        buffer = deque(maxlen=frame_size)

        #building the buffer
        for sample in self.sample_yielder(self.audio_data):
            buffer.extend(sample)
            if len(buffer) >= frame_size:
                break
        print(buffer)
        yield np.array(buffer)

        for sample in self.sample_yielder(self.audio_data):
            buffer.extend(sample)
            print(buffer)
            yield np.array(buffer)

class FrameProcessing:
    def __init__(self, bit_depth, n_channels=5, n_increase=1):
        self.bit_depth = bit_depth
        self.buffer_size = 100
        self.buffer = [] 
        self.n_channels = n_channels
        self.n_increase = self.decibel_increase(n_increase)

    def process_stream(self, frame_gen):
        for sample in frame_gen:
            boost = 0
            
            for channel in self.n_channels:
                
                #Checks whether clipping has occured
                if self.clipping_detection(sample) == True:
                    
                    #Hard crash if the original ungained audio is clipped
                    if channel == 0:
                        raise RuntimeError("Audio clipping detected on 0th channel before any gain was applied. Boosting will further distort the audio")
                    #If not channel 0, checks to swap frame.
                    else:
                        frame = self.frame_swap(sample, frame_gen)
                        
                sample = self.amplify(sample)
                boost += self.n_increase

    def frame_swap(self, frame):
        
                    
    def decibel_increase(self, n_increase=1):
        return 10 ** (n_increase / 20)
            
    def clipping_detection(self, frame, bit_depth):
        upper_bounds = 2 ** (bit_depth - 1)
        lower_bounds = -upper_bounds
        return lower_bounds <= frame <= upper_bounds


    def amplify(self, sample):
        #gains and channels- boosted per channel
        raise NotImplementedError

    def reconstruct(self, buffered_frames):
        # Combine buffered frames
        raise NotImplementedError

class Test:
  def __init__(self, test, bit_rate):
    self.audio = test
    self.bit_rate = bit_rate


if __name__ == '__main__':
    audio_file = sys.argv[1]
    
    db = sys.argv[2] if len(sys.argv()) > 2 else 1


    audiop = AudioProcessing(audio_file)
    framep= FrameProcessing(audiop.bit_depth, audio.channels, db)

    for 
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
