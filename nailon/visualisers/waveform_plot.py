import sys
import numpy as np
import pyqtgraph as pg
from PySide6 import QtWidgets, QtCore
from nailon.visualisers.run_vis import MyWindow
from nailon.sources.wave import WaveSource
from nailon.configs import ProcessingConfig, SourceConfig

class MainWindow(MyWindow):
    def __init__(self, window_size):
        super().__init__()
        self.window_size = window_size
        self.samples = np.zeros(self.window_size, dtype=np.float32)
        self.current_sample_index = 0

        # ── Configure WaveSource ──────────────
        cfg = ProcessingConfig(
            source=SourceConfig(input_filename="nailon/assets/test-signal.wav")
        )

        self.source_wave = WaveSource(cfg)

        # ── Pre-fill the sliding window with initial samples ──
        initial_samples = []
        print(f"Pre-filling window with {self.window_size} samples...")

        for _ in range(self.window_size):
            try:
                sample = float(self.source_wave.pull())
                initial_samples.append(sample)
                self.current_sample_index += 1
            except StopIteration:
                break
        
        #print(f"Total initial samples collected: {len(initial_samples)}")

        # Fill samples array and create x-values
        initial_len = len(initial_samples)
        if initial_len > 0:
            self.samples[-initial_len:] = initial_samples
            # x-values for the sliding window: negative indices for older samples
            self.x_values = np.arange(-self.window_size + initial_len, initial_len, dtype=np.float32)
        else:
            self.x_values = np.arange(self.window_size, dtype=np.float32)
        
        self.stackedWidget.setCurrentIndex(0)


        # ── Add pyqtgraph plot widget ──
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

        # ── Configure plot ──
        self.waveform_plot.setBackground('w')
        self.waveform_plot.showGrid(x=True, y=True, alpha=0.3)
        self.waveform_plot.setLabel('left', 'Amplitude')
        self.waveform_plot.setLabel('bottom', 'Sample Number')

        # Safe Y-range
        # Safe Y-range based on actual data
        if len(initial_samples) > 0:
            data_min = float(np.min(initial_samples))
            data_max = float(np.max(initial_samples))
            print(f"Initial data range: [{data_min:.1f}, {data_max:.1f}]")
        else:
            data_min = -1.0
            data_max = 1.0
            print("No initial samples, using default range")
            
        y_range = max(abs(data_min), abs(data_max))
        safe_range = max(y_range * 1.2, 1e-3)
        print(f"Setting Y-range to: [{-safe_range:.1f}, {safe_range:.1f}]")
        
        self.waveform_plot.setYRange(-safe_range, safe_range, padding=0)

        # ── Create initial plot ──
        self.plot_curve = self.waveform_plot.plot(
            self.x_values,
            self.samples,
            pen=pg.mkPen(color='red', width=2)
        )

        # ── Timer for incremental updates ──
        self.timer = QtCore.QTimer()
        self.timer.timeout.connect(self.update_plot)
        self.timer.start(50)  # 50ms updates

    def update_plot(self):
        try:
            sample = float(self.source_wave.pull())
            print(f"Got sample: {sample} (type: {type(sample)})")
        except StopIteration:
            if self.source_wave:
                self.source_wave.close()
            self.timer.stop()
            print("Finished reading file.")
            return

        # Shift left and append new sample
        self.samples[:-1] = self.samples[1:]
        self.samples[-1] = sample

        # Update current sample index
        self.current_sample_index += 1

        # Update plot (x_values remain fixed for sliding window)
        self.plot_curve.setData(self.x_values, self.samples)

        # Optional debug
        if self.current_sample_index % 1000 == 0:
            print(f"Sample {self.current_sample_index}, range: [{np.min(self.samples):.4f}, {np.max(self.samples):.4f}]")

if __name__ == "__main__":
    app = QtWidgets.QApplication(sys.argv)
    window = MainWindow(window_size=800)
    window.show()
    sys.exit(app.exec())
