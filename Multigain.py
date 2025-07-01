"""This is a simple skeleton"""

import argparse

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

    
class Audio:

class Conversion:
    def __init__(self, depth=32):

class Test:
    -t
    
if __name__:
    source = '/data/adele/'
    parser = argparse.ArgumentParser(description= "Example")

    parser.add_argument('-t', '--test-mode', action_store=True, help='runs test')
    parser.add_argument('-s', action_store=True)
    
    args = parser.parse_args()

    #Test mode
    if args.t:
        Multigain(test=True)

#We need audio processing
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


#Questions for Jens:
    # Are we allowed to use external libraries? We were planning to use librosa, soundfile and numpy.
    # Do you want a monoclass approach, the way we are thinking right now
    #   is a multi-class approach with one managerial class that ties them together (or function)? 
    #   Which would allow, potentially for a more modular approach, allowing you to export the entire Audio class and picking whichever method you desire.
    # We were planning on working with an arg parser, allowing users to use flags like '-t' to run a quick test. Will that work with MQTT?
    # If I recall correctly, you mentioned not wanting to load the entire file into memory at once is that true?    
