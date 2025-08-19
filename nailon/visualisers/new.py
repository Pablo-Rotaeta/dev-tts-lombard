#!/usr/bin/env python3
import sys
import json
from PySide6.QtWidgets import (QApplication, QMainWindow, QWidget, QFrame, 
                             QLabel, QPushButton, QStackedWidget, QVBoxLayout, 
                             QHBoxLayout, QGridLayout, QSizePolicy)
from PySide6.QtCore import Qt, QPropertyAnimation, QEasingCurve, QRect, Signal
from PySide6.QtGui import QFont

# Custom animated stacked widget for smooth transitions
class AnimatedStackedWidget(QStackedWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.animation = None
        self.next_animation = None
        
    def slide_to_widget(self, widget_index, direction="horizontal"):
        if self.animation:
            self.animation.finished.disconnect()
            
        current_index = self.currentIndex()
        if current_index == widget_index:
            return
            
        current_widget = self.currentWidget()
        next_widget = self.widget(widget_index)
        
        if not current_widget or not next_widget:
            self.setCurrentIndex(widget_index)
            return
            
        # Set up the animation
        width = self.frameRect().width()
        height = self.frameRect().height()
        
        if direction == "horizontal":
            next_widget.setGeometry(width, 0, width, height)
        else:
            next_widget.setGeometry(0, height, width, height)
            
        next_widget.show()
        
        # Create animation for current widget sliding out
        self.animation = QPropertyAnimation(current_widget, b"geometry")
        self.animation.setDuration(500)
        self.animation.setEasingCurve(QEasingCurve.Type.OutCubic)
        
        if direction == "horizontal":
            self.animation.setStartValue(QRect(0, 0, width, height))
            self.animation.setEndValue(QRect(-width, 0, width, height))
        else:
            self.animation.setStartValue(QRect(0, 0, width, height))
            self.animation.setEndValue(QRect(0, -height, width, height))
        
        # Create animation for next widget sliding in
        self.next_animation = QPropertyAnimation(next_widget, b"geometry")
        self.next_animation.setDuration(500)
        self.next_animation.setEasingCurve(QEasingCurve.Type.OutCubic)
        
        if direction == "horizontal":
            self.next_animation.setStartValue(QRect(width, 0, width, height))
            self.next_animation.setEndValue(QRect(0, 0, width, height))
        else:
            self.next_animation.setStartValue(QRect(0, height, width, height))
            self.next_animation.setEndValue(QRect(0, 0, width, height))
        
        # Connect finished signal
        self.animation.finished.connect(lambda: self.setCurrentIndex(widget_index))
        
        # Start animations
        self.animation.start()
        self.next_animation.start()

# Custom slide menu (simplified version)
class CustomSlideMenu(QFrame):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.is_expanded = False
        self.animation = None
        self.default_width = 0
        self.expanded_width = 250
        
    def toggle_menu(self):
        target_width = self.expanded_width if not self.is_expanded else self.default_width
        
        self.animation = QPropertyAnimation(self, b"minimumWidth")
        self.animation.setDuration(500)
        self.animation.setEasingCurve(QEasingCurve.Type.OutCubic)
        self.animation.setStartValue(self.width())
        self.animation.setEndValue(target_width)
        
        self.animation.finished.connect(self.animation_finished)
        self.animation.start()
    
    def animation_finished(self):
        self.is_expanded = not self.is_expanded

# PySide6 version of the UI class
class Ui_MainWindow(object):
    def setupUi(self, MainWindow):
        MainWindow.setObjectName("MainWindow")
        MainWindow.resize(1114, 703)
        
        # Set window properties for Mac
        MainWindow.setWindowTitle("Nailon 2")
        
        self.centralwidget = QWidget(MainWindow)
        self.centralwidget.setObjectName("centralwidget")
        
        self.horizontalLayout = QHBoxLayout(self.centralwidget)
        self.horizontalLayout.setObjectName("horizontalLayout")
        
        # Left menu widget (using custom slide menu)
        self.left_menu_widget = CustomSlideMenu(self.centralwidget)
        self.left_menu_widget.setObjectName("left_menu_widget")
        self.left_menu_widget.setFrameShape(QFrame.Shape.StyledPanel)
        self.left_menu_widget.setFrameShadow(QFrame.Shadow.Raised)
        self.left_menu_widget.setMinimumWidth(0)
        self.left_menu_widget.setMaximumWidth(250)
        
        self.verticalLayout = QVBoxLayout(self.left_menu_widget)
        self.verticalLayout.setObjectName("verticalLayout")
        
        # Name frame
        self.name_frame = QFrame(self.left_menu_widget)
        self.name_frame.setFrameShape(QFrame.Shape.StyledPanel)
        self.name_frame.setFrameShadow(QFrame.Shadow.Raised)
        self.name_frame.setObjectName("name_frame")
        
        self.horizontalLayout_2 = QHBoxLayout(self.name_frame)
        self.horizontalLayout_2.setObjectName("horizontalLayout_2")
        
        self.name_label = QLabel(self.name_frame)
        self.name_label.setObjectName("name_label")
        self.name_label.setText("Nailon2")
        self.name_label.setFont(QFont("Arial", 14, QFont.Weight.Bold))
        self.horizontalLayout_2.addWidget(self.name_label)
        
        self.verticalLayout.addWidget(self.name_frame)
        
        # Options frame with navigation buttons
        self.options_frame = QFrame(self.left_menu_widget)
        self.options_frame.setFrameShape(QFrame.Shape.StyledPanel)
        self.options_frame.setFrameShadow(QFrame.Shadow.Raised)
        self.options_frame.setObjectName("options_frame")
        
        self.verticalLayout_2 = QVBoxLayout(self.options_frame)
        self.verticalLayout_2.setObjectName("verticalLayout_2")
        
        # Navigation buttons
        self.waveform_button = QPushButton(self.options_frame)
        self.waveform_button.setObjectName("waveform_button")
        self.waveform_button.setText("Waveform")
        self.verticalLayout_2.addWidget(self.waveform_button)
        
        self.statistics_button = QPushButton(self.options_frame)
        self.statistics_button.setObjectName("statistics_button")
        self.statistics_button.setText("Statistics")
        self.verticalLayout_2.addWidget(self.statistics_button)
        
        self.amplitudes_button = QPushButton(self.options_frame)
        self.amplitudes_button.setObjectName("amplitudes_button")
        self.amplitudes_button.setText("Amplitudes")
        self.verticalLayout_2.addWidget(self.amplitudes_button)
        
        self.wip_button = QPushButton(self.options_frame)
        self.wip_button.setObjectName("wip_button")
        self.wip_button.setText("WIP")
        self.verticalLayout_2.addWidget(self.wip_button)
        
        self.verticalLayout.addWidget(self.options_frame)
        
        # Spacer frames
        self.frame_5 = QFrame(self.left_menu_widget)
        self.frame_5.setFrameShape(QFrame.Shape.StyledPanel)
        self.frame_5.setFrameShadow(QFrame.Shadow.Raised)
        self.frame_5.setObjectName("frame_5")
        self.verticalLayout.addWidget(self.frame_5)
        
        self.frame_6 = QFrame(self.left_menu_widget)
        self.frame_6.setFrameShape(QFrame.Shape.StyledPanel)
        self.frame_6.setFrameShadow(QFrame.Shadow.Raised)
        self.frame_6.setObjectName("frame_6")
        self.verticalLayout.addWidget(self.frame_6)
        
        self.horizontalLayout.addWidget(self.left_menu_widget)
        
        # Main window frame
        self.mainwindow_frame = QFrame(self.centralwidget)
        self.mainwindow_frame.setFrameShape(QFrame.Shape.StyledPanel)
        self.mainwindow_frame.setFrameShadow(QFrame.Shadow.Raised)
        self.mainwindow_frame.setObjectName("mainwindow_frame")
        
        self.verticalLayout_3 = QVBoxLayout(self.mainwindow_frame)
        self.verticalLayout_3.setObjectName("verticalLayout_3")
        
        # Header frame
        self.header_frame = QFrame(self.mainwindow_frame)
        self.header_frame.setFrameShape(QFrame.Shape.StyledPanel)
        self.header_frame.setFrameShadow(QFrame.Shadow.Raised)
        self.header_frame.setObjectName("header_frame")
        
        self.horizontalLayout_3 = QHBoxLayout(self.header_frame)
        self.horizontalLayout_3.setObjectName("horizontalLayout_3")
        
        # Menu frame with menu button
        self.menu_frame = QFrame(self.header_frame)
        self.menu_frame.setFrameShape(QFrame.Shape.StyledPanel)
        self.menu_frame.setFrameShadow(QFrame.Shadow.Raised)
        self.menu_frame.setObjectName("menu_frame")
        
        self.horizontalLayout_4 = QHBoxLayout(self.menu_frame)
        self.horizontalLayout_4.setObjectName("horizontalLayout_4")
        
        self.menu_button = QPushButton(self.menu_frame)
        self.menu_button.setObjectName("menu_button")
        self.menu_button.setText("☰")  # Menu icon
        self.horizontalLayout_4.addWidget(self.menu_button)
        
        self.menu_label = QLabel(self.menu_frame)
        self.menu_label.setObjectName("menu_label")
        self.menu_label.setText("MENU")
        self.horizontalLayout_4.addWidget(self.menu_label)
        
        self.horizontalLayout_3.addWidget(self.menu_frame)
        
        # Dashboard frame
        self.dashboard_frame = QFrame(self.header_frame)
        self.dashboard_frame.setFrameShape(QFrame.Shape.StyledPanel)
        self.dashboard_frame.setFrameShadow(QFrame.Shadow.Raised)
        self.dashboard_frame.setObjectName("dashboard_frame")
        
        self.verticalLayout_4 = QVBoxLayout(self.dashboard_frame)
        self.verticalLayout_4.setObjectName("verticalLayout_4")
        
        self.dashboard_label = QLabel(self.dashboard_frame)
        self.dashboard_label.setObjectName("dashboard_label")
        self.dashboard_label.setText("DASHBOARD")
        self.dashboard_label.setFont(QFont("Arial", 16, QFont.Weight.Bold))
        self.dashboard_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.verticalLayout_4.addWidget(self.dashboard_label)
        
        self.horizontalLayout_3.addWidget(self.dashboard_frame)
        
        # Header navigation (window controls)
        self.header_navigation = QFrame(self.header_frame)
        self.header_navigation.setFrameShape(QFrame.Shape.StyledPanel)
        self.header_navigation.setFrameShadow(QFrame.Shadow.Raised)
        self.header_navigation.setObjectName("header_navigation")
        
        self.horizontalLayout_5 = QHBoxLayout(self.header_navigation)
        self.horizontalLayout_5.setObjectName("horizontalLayout_5")
        
        self.minimise_button = QPushButton(self.header_navigation)
        self.minimise_button.setObjectName("minimise_button")
        self.minimise_button.setText("−")
        self.horizontalLayout_5.addWidget(self.minimise_button)
        
        self.expand_button = QPushButton(self.header_navigation)
        self.expand_button.setObjectName("expand_button")
        self.expand_button.setText("□")
        self.horizontalLayout_5.addWidget(self.expand_button)
        
        self.close_button = QPushButton(self.header_navigation)
        self.close_button.setObjectName("close_button")
        self.close_button.setText("✕")
        self.horizontalLayout_5.addWidget(self.close_button)
        
        self.horizontalLayout_3.addWidget(self.header_navigation)
        self.verticalLayout_3.addWidget(self.header_frame)
        
        # Main content frame with stacked widget
        self.frame_8 = QFrame(self.mainwindow_frame)
        self.frame_8.setFrameShape(QFrame.Shape.StyledPanel)
        self.frame_8.setFrameShadow(QFrame.Shadow.Raised)
        self.frame_8.setObjectName("frame_8")
        
        self.horizontalLayout_7 = QHBoxLayout(self.frame_8)
        self.horizontalLayout_7.setObjectName("horizontalLayout_7")
        
        # Use animated stacked widget
        self.stackedWidget = AnimatedStackedWidget(self.frame_8)
        self.stackedWidget.setObjectName("stackedWidget")
        
        # Waveform page
        self.waveform_chart = QWidget()
        self.waveform_chart.setObjectName("waveform_chart")
        
        self.verticalLayout_6 = QVBoxLayout(self.waveform_chart)
        self.verticalLayout_6.setObjectName("verticalLayout_6")
        
        self.waveform_frame = QFrame(self.waveform_chart)
        self.waveform_frame.setFrameShape(QFrame.Shape.StyledPanel)
        self.waveform_frame.setFrameShadow(QFrame.Shadow.Raised)
        self.waveform_frame.setObjectName("waveform_frame")
        
        self.verticalLayout_7 = QVBoxLayout(self.waveform_frame)
        self.verticalLayout_7.setObjectName("verticalLayout_7")
        
        self.waveform_label = QLabel(self.waveform_frame)
        self.waveform_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.waveform_label.setObjectName("waveform_label")
        self.waveform_label.setText("Waveform")
        self.waveform_label.setFont(QFont("Arial", 18, QFont.Weight.Bold))
        self.verticalLayout_7.addWidget(self.waveform_label)
        
        self.verticalLayout_6.addWidget(self.waveform_frame, 0, Qt.AlignmentFlag.AlignTop)
        
        self.waveform_graph_frame = QFrame(self.waveform_chart)
        sizePolicy = QSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Expanding)
        sizePolicy.setHorizontalStretch(0)
        sizePolicy.setVerticalStretch(0)
        sizePolicy.setHeightForWidth(self.waveform_graph_frame.sizePolicy().hasHeightForWidth())
        self.waveform_graph_frame.setSizePolicy(sizePolicy)
        self.waveform_graph_frame.setFrameShape(QFrame.Shape.StyledPanel)
        self.waveform_graph_frame.setFrameShadow(QFrame.Shadow.Raised)
        self.waveform_graph_frame.setObjectName("waveform_graph_frame")
        
        self.gridLayout = QGridLayout(self.waveform_graph_frame)
        self.gridLayout.setObjectName("gridLayout")
        
        # Add placeholder content
        placeholder_label = QLabel("Waveform visualization will go here")
        placeholder_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        placeholder_label.setStyleSheet("color: gray; font-size: 14px;")
        self.gridLayout.addWidget(placeholder_label, 0, 0)
        
        self.verticalLayout_6.addWidget(self.waveform_graph_frame)
        self.stackedWidget.addWidget(self.waveform_chart)
        
        # Statistics page
        self.statistics_chart = QWidget()
        self.statistics_chart.setObjectName("statistics_chart")
        
        self.verticalLayout_9 = QVBoxLayout(self.statistics_chart)
        self.verticalLayout_9.setObjectName("verticalLayout_9")
        
        self.statistics_frame = QFrame(self.statistics_chart)
        self.statistics_frame.setFrameShape(QFrame.Shape.StyledPanel)
        self.statistics_frame.setFrameShadow(QFrame.Shadow.Raised)
        self.statistics_frame.setObjectName("statistics_frame")
        
        self.verticalLayout_8 = QVBoxLayout(self.statistics_frame)
        self.verticalLayout_8.setObjectName("verticalLayout_8")
        
        self.statistics_label = QLabel(self.statistics_frame)
        self.statistics_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.statistics_label.setObjectName("statistics_label")
        self.statistics_label.setText("Statistics")
        self.statistics_label.setFont(QFont("Arial", 18, QFont.Weight.Bold))
        self.verticalLayout_8.addWidget(self.statistics_label)
        
        self.verticalLayout_9.addWidget(self.statistics_frame)
        
        self.statistics_graph_frame = QFrame(self.statistics_chart)
        sizePolicy = QSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Expanding)
        sizePolicy.setHorizontalStretch(0)
        sizePolicy.setVerticalStretch(0)
        sizePolicy.setHeightForWidth(self.statistics_graph_frame.sizePolicy().hasHeightForWidth())
        self.statistics_graph_frame.setSizePolicy(sizePolicy)
        self.statistics_graph_frame.setFrameShape(QFrame.Shape.StyledPanel)
        self.statistics_graph_frame.setFrameShadow(QFrame.Shadow.Raised)
        self.statistics_graph_frame.setObjectName("statistics_graph_frame")
        
        self.gridLayout_3 = QGridLayout(self.statistics_graph_frame)
        self.gridLayout_3.setObjectName("gridLayout_3")
        
        # Add placeholder content
        stats_placeholder = QLabel("Statistics charts will go here")
        stats_placeholder.setAlignment(Qt.AlignmentFlag.AlignCenter)
        stats_placeholder.setStyleSheet("color: gray; font-size: 14px;")
        self.gridLayout_3.addWidget(stats_placeholder, 0, 0)
        
        self.verticalLayout_9.addWidget(self.statistics_graph_frame)
        self.stackedWidget.addWidget(self.statistics_chart)
        
        # Amplitudes page
        self.amplitudes_chart = QWidget()
        self.amplitudes_chart.setObjectName("amplitudes_chart")
        
        self.verticalLayout_11 = QVBoxLayout(self.amplitudes_chart)
        self.verticalLayout_11.setObjectName("verticalLayout_11")
        
        self.amplitude_frame = QFrame(self.amplitudes_chart)
        self.amplitude_frame.setFrameShape(QFrame.Shape.StyledPanel)
        self.amplitude_frame.setFrameShadow(QFrame.Shadow.Raised)
        self.amplitude_frame.setObjectName("amplitude_frame")
        
        self.verticalLayout_10 = QVBoxLayout(self.amplitude_frame)
        self.verticalLayout_10.setObjectName("verticalLayout_10")
        
        self.amplitudes_label = QLabel(self.amplitude_frame)
        self.amplitudes_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.amplitudes_label.setObjectName("amplitudes_label")
        self.amplitudes_label.setText("Amplitudes")
        self.amplitudes_label.setFont(QFont("Arial", 18, QFont.Weight.Bold))
        self.verticalLayout_10.addWidget(self.amplitudes_label)
        
        self.verticalLayout_11.addWidget(self.amplitude_frame)
        
        self.amplitudes_graph = QFrame(self.amplitudes_chart)
        sizePolicy = QSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Expanding)
        sizePolicy.setHorizontalStretch(0)
        sizePolicy.setVerticalStretch(0)
        sizePolicy.setHeightForWidth(self.amplitudes_graph.sizePolicy().hasHeightForWidth())
        self.amplitudes_graph.setSizePolicy(sizePolicy)
        self.amplitudes_graph.setFrameShape(QFrame.Shape.StyledPanel)
        self.amplitudes_graph.setFrameShadow(QFrame.Shadow.Raised)
        self.amplitudes_graph.setObjectName("amplitudes_graph")
        
        self.gridLayout_4 = QGridLayout(self.amplitudes_graph)
        self.gridLayout_4.setObjectName("gridLayout_4")
        
        # Add placeholder content
        amp_placeholder = QLabel("Amplitude analysis will go here")
        amp_placeholder.setAlignment(Qt.AlignmentFlag.AlignCenter)
        amp_placeholder.setStyleSheet("color: gray; font-size: 14px;")
        self.gridLayout_4.addWidget(amp_placeholder, 0, 0)
        
        self.verticalLayout_11.addWidget(self.amplitudes_graph)
        self.stackedWidget.addWidget(self.amplitudes_chart)
        
        self.horizontalLayout_7.addWidget(self.stackedWidget)
        self.verticalLayout_3.addWidget(self.frame_8)
        
        # Footer frame
        self.footer_frame = QFrame(self.mainwindow_frame)
        self.footer_frame.setFrameShape(QFrame.Shape.StyledPanel)
        self.footer_frame.setFrameShadow(QFrame.Shadow.Raised)
        self.footer_frame.setObjectName("footer_frame")
        
        self.horizontalLayout_6 = QHBoxLayout(self.footer_frame)
        self.horizontalLayout_6.setObjectName("horizontalLayout_6")
        
        self.footer_name = QFrame(self.footer_frame)
        self.footer_name.setFrameShape(QFrame.Shape.StyledPanel)
        self.footer_name.setFrameShadow(QFrame.Shadow.Raised)
        self.footer_name.setObjectName("footer_name")
        
        self.verticalLayout_5 = QVBoxLayout(self.footer_name)
        self.verticalLayout_5.setObjectName("verticalLayout_5")
        
        self.footer_label = QLabel(self.footer_name)
        self.footer_label.setObjectName("footer_label")
        self.footer_label.setText("Nailon2")
        self.verticalLayout_5.addWidget(self.footer_label)
        
        self.horizontalLayout_6.addWidget(self.footer_name)
        self.verticalLayout_3.addWidget(self.footer_frame)
        self.horizontalLayout.addWidget(self.mainwindow_frame)
        
        MainWindow.setCentralWidget(self.centralwidget)

# Main application class
class MyWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.ui = Ui_MainWindow()
        self.ui.setupUi(self)
        
        # Apply Mac-friendly styling
        self.apply_styling()
        
        # Set up navigation
        self.setup_navigation()
        
        # Set initial page
        self.ui.stackedWidget.setCurrentIndex(0)
        
        # Debug info
        self.debug_pages()
    
    def apply_styling(self):
        """Apply Mac-friendly styling"""
        style = """
        QMainWindow {
            background-color: #f0f0f0;
        }
        
        QFrame {
            background-color: white;
            border: 1px solid #ddd;
            border-radius: 5px;
        }
        
        QPushButton {
            background-color: #007AFF;
            color: white;
            border: none;
            border-radius: 6px;
            padding: 8px 16px;
            font-weight: bold;
        }
        
        QPushButton:hover {
            background-color: #0051D5;
        }
        
        QPushButton:pressed {
            background-color: #003F9F;
        }
        
        QLabel {
            color: #333;
        }
        
        #header_frame {
            background-color: #e8e8e8;
        }
        
        #left_menu_widget {
            background-color: #f8f8f8;
            border-right: 1px solid #ddd;
        }
        
        #name_label, #dashboard_label {
            color: #007AFF;
        }
        """
        self.setStyleSheet(style)
    
    def setup_navigation(self):
        """Set up navigation between pages"""
        # Navigation buttons
        self.ui.waveform_button.clicked.connect(lambda: self.switch_page(0, "Waveform"))
        self.ui.statistics_button.clicked.connect(lambda: self.switch_page(1, "Statistics"))
        self.ui.amplitudes_button.clicked.connect(lambda: self.switch_page(2, "Amplitudes"))
        
        # Window controls
        self.ui.close_button.clicked.connect(self.close)
        self.ui.minimise_button.clicked.connect(self.showMinimized)
        self.ui.expand_button.clicked.connect(self.toggle_maximize)
        
        # Menu toggle
        self.ui.menu_button.clicked.connect(self.ui.left_menu_widget.toggle_menu)
    
    def switch_page(self, page_index, page_name):
        """Switch to the specified page with animation"""
        print(f"Switching to {page_name} (index {page_index})")
        
        # Update active button styling
        self.update_button_styles(page_index)
        
        # Switch page with animation
        if hasattr(self.ui.stackedWidget, 'slide_to_widget'):
            self.ui.stackedWidget.slide_to_widget(page_index, "horizontal")
        else:
            self.ui.stackedWidget.setCurrentIndex(page_index)
    
    def update_button_styles(self, active_index):
        """Update button styles to show active state"""
        buttons = [self.ui.waveform_button, self.ui.statistics_button, self.ui.amplitudes_button]
        
        for i, button in enumerate(buttons):
            if i == active_index:
                button.setStyleSheet("""
                    QPushButton {
                        background-color: #34C759;
                        color: white;
                        border: none;
                        border-radius: 6px;
                        padding: 8px 16px;
                        font-weight: bold;
                    }
                """)
            else:
                button.setStyleSheet("""
                    QPushButton {
                        background-color: #007AFF;
                        color: white;
                        border: none;
                        border-radius: 6px;
                        padding: 8px 16px;
                        font-weight: bold;
                    }
                    QPushButton:hover {
                        background-color: #0051D5;
                    }
                """)
    
    def toggle_maximize(self):
        """Toggle between maximized and normal window state"""
        if self.isMaximized():
            self.showNormal()
            self.ui.expand_button.setText("□")
        else:
            self.showMaximized()
            self.ui.expand_button.setText("⧉")
    
    def debug_pages(self):
        """Print debug information about pages"""
        print("StackedWidget pages:")
        for i in range(self.ui.stackedWidget.count()):
            widget = self.ui.stackedWidget.widget(i)
            print(f"Index {i}: {widget.objectName()}")

def main():
    # Create application
    app = QApplication(sys.argv)
    
    # Set application properties for Mac
    app.setApplicationName("Nailon2")
    app.setApplicationVersion("1.0")
    app.setOrganizationName("Your Organization")
    
    # Create and show window
    window = MyWindow()
    window.show()
    
    # Start event loop
    return app.exec()

if __name__ == "__main__":
    sys.exit(main())
