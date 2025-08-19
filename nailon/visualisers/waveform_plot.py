import sys
import numpy as np
import pyqtgraph as pg
from PyQt5 import QtWidgets, QtCore
from Custom_Widgets import *

from nailon.visualisers.visualisation import Ui_MainWindow
from nailon.sources.wave import WaveSource
from nailon.configs import ProcessingConfig, SourceConfig

class MainWindow(QtWidgets.QMainWindow, Ui_MainWindow):
    def __init__(self, window_size=2000):
        super().__init__()
        self.setupUi(self)
        
        self.window_size = window_size
        self.samples = np.zeros(self.window_size, dtype=np.float32)
        self.current_sample_index = 0  # Track current position in the audio file
        self.source_wave = None
        
        # ── Configure WaveSource ──────────────
        cfg = ProcessingConfig(
            source=SourceConfig(
                input_filename="nailon/assets/test-signal.wav"
            )
        )
        self.source_wave = WaveSource(cfg)
        
        # ── Pre-fill the sliding window with initial samples ──
        initial_samples = []
        for _ in range(self.window_size):
            try:
                initial_samples.append(self.source_wave.pull())
                self.current_sample_index += 1
            except StopIteration:
                break
        
        # Pad with zeros only if the file is shorter than window
        self.samples[-len(initial_samples):] = initial_samples
        
        # ── Add plot ─────────────────────────
        self.waveform_plot = pg.PlotWidget()
        self.gridLayout.addWidget(self.waveform_plot, 0, 0)
        
        # Create initial x-axis values
        self.x_values = np.arange(
            max(0, self.current_sample_index - self.window_size), 
            self.current_sample_index
        )
        
        self.plot_curve = self.waveform_plot.plot(self.x_values, self.samples, pen="y")
        
        # Set axis labels
        self.waveform_plot.setLabel('left', 'Amplitude')
        self.waveform_plot.setLabel('bottom', 'Sample Number')
        
        # ── Timer for incremental update ────
        self.timer = QtCore.QTimer()
        self.timer.timeout.connect(self.update_plot)
        self.timer.start(10)  # update every 10 ms
    
    def update_plot(self):
        try:
            sample = self.source_wave.pull()
        except StopIteration:
            self.source_wave.close()
            self.timer.stop()
            print("Finished reading file.")
            return
        
        # Shift left and append new sample
        self.samples[:-1] = self.samples[1:]
        self.samples[-1] = sample
        
        # Update current position
        self.current_sample_index += 1
        
        # Update x-axis values to show the sliding window
        self.x_values = np.arange(
            self.current_sample_index - self.window_size, 
            self.current_sample_index
        )
        
        # Update plot with both x and y data
        self.plot_curve.setData(self.x_values, self.samples)

if __name__ == "__main__":
    app = QtWidgets.QApplication(sys.argv)
    window = MainWindow(window_size=800)
    window.show()
    sys.exit(app.exec_())
