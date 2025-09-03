# Runs the full stats, needs to be changed-
import sys
from PySide6 import QtWidgets
from PySide6.QtGui import QFontDatabase, QFont
from nailon.visualisers.run_vis import MyWindow
from nailon.visualisers.waveform_plot import WaveformPlot
from nailon.visualisers.stats_plot import StatisticsPlot
from nailon.visualisers.style import resources_rc
from nailon.visualisers.equalizer_bar import EqualizerBar
#nailon/visualisers/style/resources_rc.py
import os
from PySide6.QtGui import QFontDatabase, QFont

def main():
    app = QtWidgets.QApplication(sys.argv)
    

    # Absolute path to the font file
    script_dir = os.path.dirname(os.path.abspath(__file__))
    font_path = os.path.join(script_dir, "style/font/Figtree-VariableFont_wght.ttf")

    font_id = QFontDatabase.addApplicationFont(font_path)
    if font_id == -1:
        print(f"Failed to load font at {font_path}")
        app.setFont(QFont("Courier New", 10))  # fallback font
    else:
        font_family = QFontDatabase.applicationFontFamilies(font_id)[0]
        app.setFont(QFont(font_family, 10))
    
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
    stats_widget = StatisticsPlot(stats_history_size=200, parent=page1)
    page1.layout().addWidget(stats_widget)

    # Page 2: placeholder or amplitudes
    page2 = window.stackedWidget.widget(2)
    if page2.layout() is None:
        page2.setLayout(QtWidgets.QVBoxLayout())
    amplitudes = EqualizerBar(1,['#008000', '#008000', '#FFFF00', '#FF0000'])
    page2.layout().addWidget(amplitudes)
        # Add widgets for amplitudes page here 

    window.show()
    sys.exit(app.exec())

if __name__ == "__main__":
    main()
