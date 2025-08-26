# waveform_plot.py
import sys
import numpy as np
import pyqtgraph as pg
from PySide6 import QtWidgets, QtCore
from nailon.sources.wave import WaveSource
from nailon.configs import ProcessingConfig, SourceConfig
from nailon.visualisers.run_vis import MyWindow  # main stacked-window

class WaveformPlot(QtWidgets.QWidget):
    def __init__(self, window_size=800, parent=None):
        super().__init__(parent)
        self.window_size = window_size
        self.samples = np.zeros(window_size, dtype=np.float32)
        self.current_sample_index = 0

        # Local layout (self-contained)
        self.gridLayout = QtWidgets.QGridLayout(self)
        self.setLayout(self.gridLayout)

        # Configure WaveSource
        cfg = ProcessingConfig(
            source=SourceConfig(input_filename="nailon/assets/test-signal.wav")
        )
        self.source_wave = WaveSource(cfg)

        # Pre-fill sliding window
        initial_samples = []
        for _ in range(self.window_size):
            try:
                sample = float(self.source_wave.pull())
                initial_samples.append(sample)
                self.current_sample_index += 1
            except StopIteration:
                break

        if initial_samples:
            self.samples[-len(initial_samples):] = initial_samples

        # Plot widget
        self.waveform_plot = pg.PlotWidget()
        self.waveform_plot.setSizePolicy(
            QtWidgets.QSizePolicy.Expanding,
            QtWidgets.QSizePolicy.Expanding
        )
        self.gridLayout.addWidget(self.waveform_plot, 0, 0)

        # Configure plot
        self.waveform_plot.setBackground('w')
        self.waveform_plot.showGrid(x=True, y=True, alpha=0.3)
        self.waveform_plot.setLabel('left', 'Amplitude')
        self.waveform_plot.setLabel('bottom', 'Sample Number')

        # Safe Y-range
        if initial_samples:
            data_min = float(np.min(initial_samples))
            data_max = float(np.max(initial_samples))
        else:
            data_min, data_max = -1.0, 1.0
        y_range = max(abs(data_min), abs(data_max))
        safe_range = max(y_range * 1.2, 1e-3)
        self.waveform_plot.setYRange(-safe_range, safe_range, padding=0)

        self.x_values = np.arange(self.window_size, dtype=np.float32)

        # Initial curve
        self.plot_curve = self.waveform_plot.plot(
            self.x_values, self.samples,
            pen=pg.mkPen(color='red', width=2)
        )

        self.update_x_label()

        # Timer for updates
        self.timer = QtCore.QTimer(self)
        self.timer.timeout.connect(self.update_plot)
        self.timer.start(10)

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

        self.samples[:-1] = self.samples[1:]
        self.samples[-1] = sample
        self.current_sample_index += 1

        self.plot_curve.setData(self.x_values, self.samples)
        self.update_x_label()


# ---------------- DEMO RUNNER ----------------
if __name__ == "__main__":
    app = QtWidgets.QApplication(sys.argv)

    # Create your full app window
    window = MyWindow()

    # Insert WaveformPlot into *page 0* of the stackedWidget
    page1 = window.stackedWidget.widget(0)
    page1.layout().addWidget(WaveformPlot(window_size=800, parent=page1))

    window.show()
    sys.exit(app.exec())
