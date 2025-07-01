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

    if args.t:
        Multigain(test=True)