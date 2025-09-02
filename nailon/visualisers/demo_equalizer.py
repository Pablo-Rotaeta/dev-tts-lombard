from PySide6 import QtCore, QtWidgets
from nailon.visualisers.equalizer_bar import EqualizerBar
from nailon.sources.wave import WaveSource
from nailon.configs import ProcessingConfig, SourceConfig

import random


class Window(QtWidgets.QMainWindow):

    def __init__(self):
        super().__init__()

        self.equalizer = EqualizerBar(1, ['#0C0786', '#40039C', '#CA4678', '#E06461'])
        self.setCentralWidget(self.equalizer)

        self._timer = QtCore.QTimer()
        self._timer.setInterval(100)

        # Configure WaveSource
        cfg = ProcessingConfig(
            source=SourceConfig(input_filename="nailon/assets/test-signal.wav")
        )
        self.source_wave = WaveSource(cfg)

       
               
        self._timer.timeout.connect(self.update_values)
        self._timer.start()

    def update_values(self):
        while self.source_wave:
            sample = float(self.source_wave.pull())
            print(sample)
            self.equalizer.setValues(
                sample)

app = QtWidgets.QApplication([])
w = Window()
w.show()
app.exec_()





