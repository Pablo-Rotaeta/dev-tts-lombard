# Runs the full stats, needs to be changed-
import sys
from PySide6 import QtWidgets
from nailon.visualisers.run_vis import MyWindow
from nailon.visualisers.waveform_plot import WaveformPlot
from nailon.visualisers.stats_plot import StatisticsPlot

def main():
    app = QtWidgets.QApplication(sys.argv)

    # Create main window (with stackedWidget)
    window = MyWindow()

    # Page 0: Waveform plot
    page0 = window.stackedWidget.widget(0)
    if page0.layout() is None:
        page0.setLayout(QtWidgets.QVBoxLayout())
    waveform_widget = WaveformPlot(window_size=800, parent=page0)
    page0.layout().addWidget(waveform_widget)

    # Page 1: Statistics plot
    page1 = window.stackedWidget.widget(1)
    if page1.layout() is None:
        page1.setLayout(QtWidgets.QVBoxLayout())
    stats_widget = StatisticsPlot(stats_history_size=10, parent=page1)
    page1.layout().addWidget(stats_widget)

    # Page 2: placeholder or amplitudes
    page2 = window.stackedWidget.widget(2)
    if page2.layout() is None:
        page2.setLayout(QtWidgets.QVBoxLayout())
        # Add widgets for amplitudes page here 

    window.show()
    sys.exit(app.exec())

if __name__ == "__main__":
    main()
