import sys
import numpy as np
import pyqtgraph as pg
from PySide6 import QtWidgets, QtCore
from nailon.sources.wave import WaveSource
from nailon.configs import ProcessingConfig, SourceConfig
from nailon.processors.stats import OnlineStats
from nailon.processors.peek import Peek
from nailon.buffers.ring import RingBuffer
from nailon.processors.slots import compile_slots
from nailon.visualisers.run_vis import MyWindow


class StatisticsPlot(QtWidgets.QWidget):
    def __init__(self, stats_history_size=200, parent=None):  # Increased history
        super().__init__(parent)

        self.stats_history_size = stats_history_size
        self.current_sample_index = 0
        self.stats_index = 0
        self.window_for_stats = 8

        self.layout = QtWidgets.QGridLayout(self)
        self.setLayout(self.layout)

        # Stats history buffers
        self.stats_history = {key: np.zeros(stats_history_size, dtype=np.float32)
                              for key in ['global_mean', 'global_std',
                                          'window_mean', 'window_std',
                                          'ema_mean', 'ema_std']}

        # Processing pipeline
        cfg = ProcessingConfig(source=SourceConfig(input_filename="nailon/assets/test-signal.wav"))
        self.source_wave = WaveSource(cfg)
        self.ring_buffer = RingBuffer(cfg, self.source_wave)

        processors = [
            Peek(offsets=(self.window_for_stats - 1,)),
            OnlineStats(
                global_metrics=("mean", "std"),
                windows=(self.window_for_stats,),
                window_metrics=("mean", "std"),
                half_lives=(8.0,),
                decay_metrics=("mean", "std")
            )
        ]

        self.slot_bank, self.ordered_processors = compile_slots(processors=processors, seeds=["current"])

        self._initialize_buffer()
        self._create_plots()

        self.timer = QtCore.QTimer()
        self.timer.timeout.connect(self.update_plot)
        self.timer.start(10)

        # Debug info
        self.debug_counter = 0

    def _initialize_buffer(self):
        """Initialize the ring buffer and processors"""
        for _ in range(self.window_for_stats):
            try:
                self.ring_buffer.hop()
            except StopIteration:
                break

        while not self.ring_buffer._ready:
            try:
                self.ring_buffer.hop()
            except StopIteration:
                break

        for processor in self.ordered_processors:
            processor.bind(buffer=self.ring_buffer, slots=self.slot_bank)

        current_sample = self.ring_buffer.peek(0)
        self.slot_bank.values[self.slot_bank.index["current"]] = current_sample

        for processor in self.ordered_processors:
            processor.update()

    def _create_plots(self):
        """Create separate plots for means and standard deviations"""
        
        # Plot 1: All Means
        self.means_plot = pg.PlotWidget()
        self.means_plot.setLabel('left', 'Mean Values')
        self.means_plot.setLabel('bottom', 'Sample Index')
        self.means_plot.setTitle('Statistical Means Over Time')
        self.means_legend = self.means_plot.addLegend(offset=(10, 10))  # Force position
        self.layout.addWidget(self.means_plot, 0, 0)

        # Plot 2: All Standard Deviations  
        self.stds_plot = pg.PlotWidget()
        self.stds_plot.setLabel('left', 'Standard Deviation')
        self.stds_plot.setLabel('bottom', 'Sample Index')
        self.stds_plot.setTitle('Standard Deviations Over Time')
        self.stds_legend = self.stds_plot.addLegend(offset=(10, 10))  # Force position
        self.layout.addWidget(self.stds_plot, 1, 0)



        # Initialize curves
        self.curves = {}
        
        # Mean curves - use very distinct colors and add one by one
        x_values = np.arange(self.stats_history_size)
        
        # Add Global Mean (Red)
        pen1 = pg.mkPen('red', width=3)
        curve1 = self.means_plot.plot(x_values, self.stats_history['global_mean'], pen=pen1)
        self.curves['global_mean_curve'] = curve1
        self.means_legend.addItem(curve1, 'Global Mean')
        
        # Add Window Mean (Green) 
        pen2 = pg.mkPen('green', width=3)
        curve2 = self.means_plot.plot(x_values, self.stats_history['window_mean'], pen=pen2)
        self.curves['window_mean_curve'] = curve2
        self.means_legend.addItem(curve2, 'Window Mean (8)')
        
        # Add EMA Mean (Yellow - more visible than blue)
        pen3 = pg.mkPen('yellow', width=3)
        curve3 = self.means_plot.plot(x_values, self.stats_history['ema_mean'], pen=pen3)
        self.curves['ema_mean_curve'] = curve3
        self.means_legend.addItem(curve3, 'EMA Mean (8)')

        # Std curves - use very distinct colors  
        # Add Global Std (Orange)
        pen4 = pg.mkPen('orange', width=3)
        curve4 = self.stds_plot.plot(x_values, self.stats_history['global_std'], pen=pen4)
        self.curves['global_std_curve'] = curve4
        self.stds_legend.addItem(curve4, 'Global Std')
        
        # Add Window Std (Magenta)
        pen5 = pg.mkPen('magenta', width=3)
        curve5 = self.stds_plot.plot(x_values, self.stats_history['window_std'], pen=pen5)
        self.curves['window_std_curve'] = curve5
        self.stds_legend.addItem(curve5, 'Window Std (8)')
        
        # Add EMA Std (White - most visible)
        pen6 = pg.mkPen('white', width=3)
        curve6 = self.stds_plot.plot(x_values, self.stats_history['ema_std'], pen=pen6)
        self.curves['ema_std_curve'] = curve6
        self.stds_legend.addItem(curve6, 'EMA Std (8)')

        # Audio signal buffer and curve (for value tracking only)
        self.audio_history = np.zeros(self.stats_history_size, dtype=np.float32)

        # Add value labels
        self._create_value_labels()

    def _create_value_labels(self):
        """Create text labels showing current values"""
        self.value_label = QtWidgets.QLabel()
        self.value_label.setStyleSheet("font-family: monospace; font-size: 10pt; background-color: black; color: white; padding: 5px;")
        self.layout.addWidget(self.value_label, 0, 1, 2, 1)  # Span both rows
        self.value_label.setMaximumWidth(250)

    def _get_stats_from_slots(self):
        sb_values = self.slot_bank.values
        sb_index = self.slot_bank.index

        def safe_get(key, default=0.0):
            idx = sb_index.get(key, -1)
            return sb_values[idx] if 0 <= idx < len(sb_values) else default

        return {
            'global_mean': safe_get("mean"),
            'global_std': safe_get("std"),
            'window_mean': safe_get("w8_mean"),
            'window_std': safe_get("w8_std"),
            'ema_mean': safe_get("ema8_mean"),
            'ema_std': safe_get("ema8_std")
        }

    def _prepare_plot_data(self):
        if self.current_sample_index < self.stats_history_size:
            indices = np.arange(self.current_sample_index)
            return indices, {k: v[:self.current_sample_index] for k, v in self.stats_history.items()}
        else:
            indices = np.arange(self.current_sample_index - self.stats_history_size, self.current_sample_index)
            start_idx = self.stats_index
            data = {}
            for key, history in self.stats_history.items():
                data[key] = np.concatenate([history[start_idx:], history[:start_idx]]) if start_idx else history.copy()
            
            # Also handle audio history
            audio_data = np.concatenate([self.audio_history[start_idx:], self.audio_history[:start_idx]]) if start_idx else self.audio_history.copy()
            
            return indices, data, audio_data

    def _update_value_display(self, current_stats, current_sample):
        """Update the numerical value display"""
        text = f"""CURRENT VALUES (Sample {self.current_sample_index})

Audio Sample: {current_sample:8.2f}

MEANS:
Global:  {current_stats['global_mean']:8.2f}
Window:  {current_stats['window_mean']:8.2f}  
EMA:     {current_stats['ema_mean']:8.2f}

STANDARD DEVIATIONS:
Global:  {current_stats['global_std']:8.2f}
Window:  {current_stats['window_std']:8.2f}
EMA:     {current_stats['ema_std']:8.2f}

ANALYSIS:
Mean Range: {max(current_stats['global_mean'], current_stats['window_mean'], current_stats['ema_mean']) - min(current_stats['global_mean'], current_stats['window_mean'], current_stats['ema_mean']):8.2f}
Std Range:  {max(current_stats['global_std'], current_stats['window_std'], current_stats['ema_std']) - min(current_stats['global_std'], current_stats['window_std'], current_stats['ema_std']):8.2f}
"""
        self.value_label.setText(text)

    def update_plot(self):
        try:
            current_sample = self.ring_buffer.peek(0)
            self.slot_bank.values[self.slot_bank.index["current"]] = current_sample

            for processor in self.ordered_processors:
                processor.update()

            self.ring_buffer.hop()

        except StopIteration:
            self.timer.stop()
            print("Finished reading file.")
            return

        self.current_sample_index += 1
        current_stats = self._get_stats_from_slots()
        
        # Store statistics
        for key, value in current_stats.items():
            self.stats_history[key][self.stats_index] = value
        
        # Store audio sample
        self.audio_history[self.stats_index] = current_sample
        
        self.stats_index = (self.stats_index + 1) % self.stats_history_size

        # Update plots
        if self.current_sample_index < self.stats_history_size:
            indices = np.arange(self.current_sample_index)
            plot_data = {k: v[:self.current_sample_index] for k, v in self.stats_history.items()}
            audio_data = self.audio_history[:self.current_sample_index]
        else:
            indices = np.arange(self.current_sample_index - self.stats_history_size, self.current_sample_index)
            start_idx = self.stats_index
            plot_data = {}
            for key, history in self.stats_history.items():
                plot_data[key] = np.concatenate([history[start_idx:], history[:start_idx]]) if start_idx else history.copy()
            audio_data = np.concatenate([self.audio_history[start_idx:], self.audio_history[:start_idx]]) if start_idx else self.audio_history.copy()

        # Update curves
        for stat_key in ['global_mean', 'window_mean', 'ema_mean', 'global_std', 'window_std', 'ema_std']:
            curve_name = f"{stat_key}_curve"
            if curve_name in self.curves and len(indices):
                self.curves[curve_name].setData(indices, plot_data[stat_key])

        # Update value display every 10 samples to reduce overhead
        if self.current_sample_index % 10 == 0:
            self._update_value_display(current_stats, current_sample)

        # Debug print occasionally
        self.debug_counter += 1
        if self.debug_counter % 200 == 0:
            print(f"Sample {self.current_sample_index}: Audio={current_sample:.2f}, "
                  f"Global mean={current_stats['global_mean']:.2f}, "
                  f"Global std={current_stats['global_std']:.2f}")


if __name__ == "__main__":
    app = QtWidgets.QApplication(sys.argv)
    window = MyWindow()

    # Add StatisticsPlot to the second page of the stackedWidget
    page2 = window.stackedWidget.widget(1)  # page index 1 = second page
    layout = page2.layout()

    stats_widget = StatisticsPlot(stats_history_size=200)  # Show more history
    layout.addWidget(stats_widget)

    window.show()
    sys.exit(app.exec())