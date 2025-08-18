import pyqtgraph as pq
from pq import QtWidget, QtCore

class volume(QtWidget.QtWidget):
    def __init__(self):
        super().__init__()


    def update(self, sample):
        pass

    def current_volume(self):
        return self.current_volume

    def max_volume(self):
        return self.max_volume

    def min_volume(self):
        return self.min_volume
    
    def volume_display(self):
        
