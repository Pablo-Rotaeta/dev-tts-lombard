import sys
import numpy as np
import pyqtgraph as pg
from PyQt5 import QtWidgets, QtCore

from nailon.visualisers.visualisation import Ui_MainWindow
from nailon.sources.wave import WaveSource
from nailon.configs import ProcessingConfig, SourceConfig


class MainWindow(QtWidgets.QMainWindow, Ui_MainWindow):
    def __init__(self):
        super().__init__()
        self.setupUi(self)

        self.samples = []  
        self.source_wave = None
        self.plot_curve = None

        # ── Configure WaveSource ─────────────────────────────
        cfg = ProcessingConfig(
            source=SourceConfig(
                input_filename="nailon/assets/test-signal.wav"   # test file
            )
        )
        self.source_wave = WaveSource(cfg)

        # ── Collect samples ──────────────────────────────────
        #samples = []
        #while not self.source_wave.done():
        #    samples.append(self.source_wave.pull())
        #self.source_wave.close()

        # ── Add plot to frame_17 (Waveform page) ─────────────
        self.waveform_plot = pg.PlotWidget()
        self.gridLayout.addWidget(self.waveform_plot, 0, 0)
        self.plot_curve = self.waveform_plot.plot([], pen="y")

        # ── Start incremental update timer ──────────────────
        self.timer = QtCore.QTimer()
        self.timer.timeout.connect(self.update_plot)
        self.timer.start(10)  # every 10 ms

    def update_plot(self):
        try:
            sample = self.source_wave.pull()
        except StopIteration:
            self.source_wave.close()
            self.timer.stop()
            print("Finished reading file.")
            return

        self.samples.append(sample)
        print(sample)
        self.plot_curve.setData(np.array(self.samples).flatten())



if __name__ == "__main__":
    app = QtWidgets.QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec_())

