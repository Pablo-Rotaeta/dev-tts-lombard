# Requires installed PySide6-6.9.0 (not 6.9.1)
import sys
import numpy as np
import pyqtgraph as pg
from PySide6 import QtWidgets, QtCore
from nailon.visualisers.run_vis import MyWindow
from nailon.sources.wave import WaveSource
from nailon.configs import ProcessingConfig, SourceConfig

class MainWindow(MyWindow):
    def __init__(self, window_size=800):
        super().__init__()
        self.window_size = window_size
        self.samples = np.zeros(window_size, dtype=np.float32)
        self.current_sample_index = 0

        # Configure WaveSource
        cfg = ProcessingConfig(
            source=SourceConfig(input_filename="nailon/assets/test-signal.wav")
        )
        self.source_wave = WaveSource(cfg)

        # Pre-fill the sliding window with initial samples
        initial_samples = []
        for _ in range(self.window_size):
            try:
                sample = float(self.source_wave.pull())
                initial_samples.append(sample)
                self.current_sample_index += 1
            except StopIteration:
                break

        initial_len = len(initial_samples)
        if initial_len > 0:
            self.samples[-initial_len:] = initial_samples

        # Add pyqtgraph plot widget
        for i in reversed(range(self.gridLayout.count())):
            child = self.gridLayout.takeAt(i)
            if child.widget():
                child.widget().deleteLater()

        self.waveform_plot = pg.PlotWidget()
        self.waveform_plot.setSizePolicy(
            QtWidgets.QSizePolicy.Policy.Expanding,
            QtWidgets.QSizePolicy.Policy.Expanding
        )
        self.gridLayout.addWidget(self.waveform_plot, 0, 0)

        # Configure plot
        self.waveform_plot.setBackground('w')
        self.waveform_plot.showGrid(x=True, y=True, alpha=0.3)
        self.waveform_plot.setLabel('left', 'Amplitude')
        self.waveform_plot.setLabel('bottom', 'Sample Number')

        # Safe Y-range
        if len(initial_samples) > 0:
            data_min = float(np.min(initial_samples))
            data_max = float(np.max(initial_samples))
        else:
            data_min = -1.0
            data_max = 1.0
        y_range = max(abs(data_min), abs(data_max))
        safe_range = max(y_range * 1.2, 1e-3)
        self.waveform_plot.setYRange(-safe_range, safe_range, padding=0)

        # Fixed x-values for sliding window
        self.x_values = np.arange(self.window_size, dtype=np.float32)

        # Initial plot
        self.plot_curve = self.waveform_plot.plot(
            self.x_values,
            self.samples,
            pen=pg.mkPen(color='red', width=2)
        )

        # Set initial axis label
        self.update_x_label()

        # Timer for updates
        self.timer = QtCore.QTimer(self)
        self.timer.timeout.connect(self.update_plot)
        self.timer.start(20)  

    def update_x_label(self):
        start = max(0, self.current_sample_index - self.window_size)
        end = self.current_sample_index
        self.waveform_plot.setLabel('bottom', f'Sample Number ({start} – {end})')

    def update_plot(self):
        try:
            sample = float(self.source_wave.pull())
        except StopIteration:
            if self.source_wave:
                self.source_wave.close()
            self.timer.stop()
            print("Finished reading file.")
            return

        # Shift y-values and append new sample
        self.samples[:-1] = self.samples[1:]
        self.samples[-1] = sample
        self.current_sample_index += 1

        # Update plot (x-values fixed)
        self.plot_curve.setData(self.x_values, self.samples)

        # Update sample number label
        self.update_x_label()

        # Optional debug
        if self.current_sample_index % 1000 == 0:
            print(f"Sample {self.current_sample_index}, range: [{np.min(self.samples):.4f}, {np.max(self.samples):.4f}]")

if __name__ == "__main__":
    app = QtWidgets.QApplication(sys.argv)
    window = MainWindow(window_size=800)
    window.show()
    sys.exit(app.exec())
