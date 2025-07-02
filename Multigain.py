"""This is a simple skeleton"""

class Multigain:

    def __init__(self, test=False):
        if test=True:
            test= Test()
            return test
    
        raise NotImplementedError

    def channeler(self):
        raise NotImplementedError

    def amplifier(self):
        raise NotImplementedError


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


#Questions for Jens:
    # Are we allowed to use external libraries? We were planning to use librosa, soundfile and numpy.
    # Do you want a monoclass approach, the way we are thinking right now
    # is a multi-class approach with one managerial class that ties them together (or function)? 
    # Which would allow, potentially for a more modular approach, allowing you to export the entire Audio class and picking whichever method you desire.
    # We were planning on working with an arg parser, allowing users to use flags like '-t' to run a quick test. Will that work with MQTT?
    # If I recall correctly, you mentioned not wanting to load the entire file into memory at once is that true?    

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
