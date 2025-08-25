# statistics_plot.py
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
    def __init__(self, stats_history_size=10, parent=None):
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
        """Create stacked plots with inline labels"""
        plot_configs = [
            ('global_stats_plot', 'Global Stats', ['global_mean', 'global_std'], ['r', 'orange']),
            ('window_stats_plot', 'Window Stats', ['window_mean', 'window_std'], ['g', 'm']),
            ('ema_stats_plot', 'EMA Stats', ['ema_mean', 'ema_std'], ['b', 'c'])
        ]

        self.plots = {}
        self.curves = {}
        self.text_labels = {}

        for i, (plot_name, title, stat_keys, colors) in enumerate(plot_configs):
            plot = pg.PlotWidget()
            plot.setLabel('left', title)
            plot.setLabel('bottom', 'Time (samples)')
            self.layout.addWidget(plot, i, 0)
            self.plots[plot_name] = plot

            x_values = np.arange(self.stats_history_size)
            for stat_key, color in zip(stat_keys, colors):
                curve_name = f"{stat_key}_curve"
                label_text = "Mean" if "mean" in stat_key else "Std"

                curve = plot.plot(x_values, self.stats_history[stat_key], pen=color)
                self.curves[curve_name] = curve

                text_item = pg.TextItem(label_text, anchor=(0, 1), color=color)
                text_item.setPos(x_values[-1], self.stats_history[stat_key][-1])
                plot.addItem(text_item)
                self.text_labels[curve_name] = text_item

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
            return indices, data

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
        for key, value in current_stats.items():
            self.stats_history[key][self.stats_index] = value

        self.stats_index = (self.stats_index + 1) % self.stats_history_size

        indices, plot_data = self._prepare_plot_data()
        for stat_key, data in plot_data.items():
            curve_name = f"{stat_key}_curve"
            if curve_name in self.curves:
                self.curves[curve_name].setData(indices, data)
                if len(indices):
                    self.text_labels[curve_name].setPos(indices[-1], data[-1])


if __name__ == "__main__":
    app = QtWidgets.QApplication(sys.argv)
    window = MyWindow()

    # Add StatisticsPlot to the second page of the stackedWidget
    page2 = window.stackedWidget.widget(1)  # page index 1 = second page
    layout = page2.layout()
    #if layout is None:
    #    from PySide6.QtWidgets import QVBoxLayout
    #    layout = QVBoxLayout(page2)
    #    page2.setLayout(layout)

    stats_widget = StatisticsPlot(stats_history_size=10)
    layout.addWidget(stats_widget)

    window.show()
    sys.exit(app.exec())
