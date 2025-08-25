# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'visualisationlvXVRB.ui'
##
## Created by: Qt User Interface Compiler version 6.9.1
##
## WARNING! All changes made in this file will be lost when recompiling UI file!
################################################################################

from PySide6.QtCore import (QCoreApplication, QDate, QDateTime, QLocale,
    QMetaObject, QObject, QPoint, QRect,
    QSize, QTime, QUrl, Qt)
from PySide6.QtGui import (QBrush, QColor, QConicalGradient, QCursor,
    QFont, QFontDatabase, QGradient, QIcon,
    QImage, QKeySequence, QLinearGradient, QPainter,
    QPalette, QPixmap, QRadialGradient, QTransform)
from PySide6.QtWidgets import (QApplication, QFrame, QGridLayout, QHBoxLayout,
    QLabel, QMainWindow, QPushButton, QSizePolicy,
    QStackedWidget, QVBoxLayout, QWidget)

class Ui_MainWindow(object):
    def setupUi(self, MainWindow):
        if not MainWindow.objectName():
            MainWindow.setObjectName(u"MainWindow")
        MainWindow.resize(1114, 703)
        self.centralwidget = QWidget(MainWindow)
        self.centralwidget.setObjectName(u"centralwidget")
        self.horizontalLayout = QHBoxLayout(self.centralwidget)
        self.horizontalLayout.setObjectName(u"horizontalLayout")
        self.left_menu_widget = QWidget(self.centralwidget)
        self.left_menu_widget.setObjectName(u"left_menu_widget")
        self.verticalLayout = QVBoxLayout(self.left_menu_widget)
        self.verticalLayout.setObjectName(u"verticalLayout")
        self.name_frame = QFrame(self.left_menu_widget)
        self.name_frame.setObjectName(u"name_frame")
        self.name_frame.setFrameShape(QFrame.Shape.StyledPanel)
        self.name_frame.setFrameShadow(QFrame.Shadow.Raised)
        self.horizontalLayout_2 = QHBoxLayout(self.name_frame)
        self.horizontalLayout_2.setObjectName(u"horizontalLayout_2")
        self.name_label = QLabel(self.name_frame)
        self.name_label.setObjectName(u"name_label")

        self.horizontalLayout_2.addWidget(self.name_label)


        self.verticalLayout.addWidget(self.name_frame)

        self.options_frame = QFrame(self.left_menu_widget)
        self.options_frame.setObjectName(u"options_frame")
        self.options_frame.setFrameShape(QFrame.Shape.StyledPanel)
        self.options_frame.setFrameShadow(QFrame.Shadow.Raised)
        self.verticalLayout_2 = QVBoxLayout(self.options_frame)
        self.verticalLayout_2.setObjectName(u"verticalLayout_2")
        self.waveform_button = QPushButton(self.options_frame)
        self.waveform_button.setObjectName(u"waveform_button")

        self.verticalLayout_2.addWidget(self.waveform_button)

        self.statistics_button = QPushButton(self.options_frame)
        self.statistics_button.setObjectName(u"statistics_button")

        self.verticalLayout_2.addWidget(self.statistics_button)

        self.amplitudes_button = QPushButton(self.options_frame)
        self.amplitudes_button.setObjectName(u"amplitudes_button")

        self.verticalLayout_2.addWidget(self.amplitudes_button)

        self.wip_button = QPushButton(self.options_frame)
        self.wip_button.setObjectName(u"wip_button")

        self.verticalLayout_2.addWidget(self.wip_button)


        self.verticalLayout.addWidget(self.options_frame)

        self.frame_5 = QFrame(self.left_menu_widget)
        self.frame_5.setObjectName(u"frame_5")
        self.frame_5.setFrameShape(QFrame.Shape.StyledPanel)
        self.frame_5.setFrameShadow(QFrame.Shadow.Raised)

        self.verticalLayout.addWidget(self.frame_5)

        self.frame_6 = QFrame(self.left_menu_widget)
        self.frame_6.setObjectName(u"frame_6")
        self.frame_6.setFrameShape(QFrame.Shape.StyledPanel)
        self.frame_6.setFrameShadow(QFrame.Shadow.Raised)

        self.verticalLayout.addWidget(self.frame_6)


        self.horizontalLayout.addWidget(self.left_menu_widget)

        self.mainwindow_frame = QFrame(self.centralwidget)
        self.mainwindow_frame.setObjectName(u"mainwindow_frame")
        self.mainwindow_frame.setFrameShape(QFrame.Shape.StyledPanel)
        self.mainwindow_frame.setFrameShadow(QFrame.Shadow.Raised)
        self.verticalLayout_3 = QVBoxLayout(self.mainwindow_frame)
        self.verticalLayout_3.setObjectName(u"verticalLayout_3")
        self.header_frame = QFrame(self.mainwindow_frame)
        self.header_frame.setObjectName(u"header_frame")
        self.header_frame.setFrameShape(QFrame.Shape.StyledPanel)
        self.header_frame.setFrameShadow(QFrame.Shadow.Raised)
        self.horizontalLayout_3 = QHBoxLayout(self.header_frame)
        self.horizontalLayout_3.setObjectName(u"horizontalLayout_3")
        self.menu_frame = QFrame(self.header_frame)
        self.menu_frame.setObjectName(u"menu_frame")
        self.menu_frame.setFrameShape(QFrame.Shape.StyledPanel)
        self.menu_frame.setFrameShadow(QFrame.Shadow.Raised)
        self.horizontalLayout_4 = QHBoxLayout(self.menu_frame)
        self.horizontalLayout_4.setObjectName(u"horizontalLayout_4")
        self.menu_button = QPushButton(self.menu_frame)
        self.menu_button.setObjectName(u"menu_button")

        self.horizontalLayout_4.addWidget(self.menu_button)

        self.menu_label = QLabel(self.menu_frame)
        self.menu_label.setObjectName(u"menu_label")

        self.horizontalLayout_4.addWidget(self.menu_label)


        self.horizontalLayout_3.addWidget(self.menu_frame)

        self.dashboard_frame = QFrame(self.header_frame)
        self.dashboard_frame.setObjectName(u"dashboard_frame")
        self.dashboard_frame.setFrameShape(QFrame.Shape.StyledPanel)
        self.dashboard_frame.setFrameShadow(QFrame.Shadow.Raised)
        self.verticalLayout_4 = QVBoxLayout(self.dashboard_frame)
        self.verticalLayout_4.setObjectName(u"verticalLayout_4")
        self.dashboard_label = QLabel(self.dashboard_frame)
        self.dashboard_label.setObjectName(u"dashboard_label")

        self.verticalLayout_4.addWidget(self.dashboard_label)


        self.horizontalLayout_3.addWidget(self.dashboard_frame)

        self.header_navigation = QFrame(self.header_frame)
        self.header_navigation.setObjectName(u"header_navigation")
        self.header_navigation.setFrameShape(QFrame.Shape.StyledPanel)
        self.header_navigation.setFrameShadow(QFrame.Shadow.Raised)
        self.horizontalLayout_5 = QHBoxLayout(self.header_navigation)
        self.horizontalLayout_5.setObjectName(u"horizontalLayout_5")
        self.minimise_button = QPushButton(self.header_navigation)
        self.minimise_button.setObjectName(u"minimise_button")

        self.horizontalLayout_5.addWidget(self.minimise_button)

        self.expand_button = QPushButton(self.header_navigation)
        self.expand_button.setObjectName(u"expand_button")

        self.horizontalLayout_5.addWidget(self.expand_button)

        self.close_button = QPushButton(self.header_navigation)
        self.close_button.setObjectName(u"close_button")

        self.horizontalLayout_5.addWidget(self.close_button)


        self.horizontalLayout_3.addWidget(self.header_navigation)


        self.verticalLayout_3.addWidget(self.header_frame)

        self.frame_8 = QFrame(self.mainwindow_frame)
        self.frame_8.setObjectName(u"frame_8")
        self.frame_8.setFrameShape(QFrame.Shape.StyledPanel)
        self.frame_8.setFrameShadow(QFrame.Shadow.Raised)
        self.horizontalLayout_7 = QHBoxLayout(self.frame_8)
        self.horizontalLayout_7.setObjectName(u"horizontalLayout_7")
        self.stackedWidget = QStackedWidget(self.frame_8)
        self.stackedWidget.setObjectName(u"stackedWidget")
        self.waveform_chart = QWidget()
        self.waveform_chart.setObjectName(u"waveform_chart")
        self.verticalLayout_6 = QVBoxLayout(self.waveform_chart)
        self.verticalLayout_6.setObjectName(u"verticalLayout_6")
        self.waveform_frame = QFrame(self.waveform_chart)
        self.waveform_frame.setObjectName(u"waveform_frame")
        self.waveform_frame.setFrameShape(QFrame.Shape.StyledPanel)
        self.waveform_frame.setFrameShadow(QFrame.Shadow.Raised)
        self.verticalLayout_7 = QVBoxLayout(self.waveform_frame)
        self.verticalLayout_7.setObjectName(u"verticalLayout_7")
        self.waveform_label = QLabel(self.waveform_frame)
        self.waveform_label.setObjectName(u"waveform_label")
        self.waveform_label.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.verticalLayout_7.addWidget(self.waveform_label)


        self.verticalLayout_6.addWidget(self.waveform_frame, 0, Qt.AlignmentFlag.AlignTop)

        self.waveform_graph_frame = QFrame(self.waveform_chart)
        self.waveform_graph_frame.setObjectName(u"waveform_graph_frame")
        sizePolicy = QSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Expanding)
        sizePolicy.setHorizontalStretch(0)
        sizePolicy.setVerticalStretch(0)
        sizePolicy.setHeightForWidth(self.waveform_graph_frame.sizePolicy().hasHeightForWidth())
        self.waveform_graph_frame.setSizePolicy(sizePolicy)
        self.waveform_graph_frame.setFrameShape(QFrame.Shape.StyledPanel)
        self.waveform_graph_frame.setFrameShadow(QFrame.Shadow.Raised)
        self.gridLayout = QGridLayout(self.waveform_graph_frame)
        self.gridLayout.setObjectName(u"gridLayout")

        self.verticalLayout_6.addWidget(self.waveform_graph_frame)

        self.stackedWidget.addWidget(self.waveform_chart)
        self.statistics_chart = QWidget()
        self.statistics_chart.setObjectName(u"statistics_chart")
        self.verticalLayout_9 = QVBoxLayout(self.statistics_chart)
        self.verticalLayout_9.setObjectName(u"verticalLayout_9")
        self.statistics_frame = QFrame(self.statistics_chart)
        self.statistics_frame.setObjectName(u"statistics_frame")
        self.statistics_frame.setFrameShape(QFrame.Shape.StyledPanel)
        self.statistics_frame.setFrameShadow(QFrame.Shadow.Raised)
        self.verticalLayout_8 = QVBoxLayout(self.statistics_frame)
        self.verticalLayout_8.setObjectName(u"verticalLayout_8")
        self.statistics_label = QLabel(self.statistics_frame)
        self.statistics_label.setObjectName(u"statistics_label")
        self.statistics_label.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.verticalLayout_8.addWidget(self.statistics_label)


        self.verticalLayout_9.addWidget(self.statistics_frame)

        self.statistics_graph_frame = QFrame(self.statistics_chart)
        self.statistics_graph_frame.setObjectName(u"statistics_graph_frame")
        sizePolicy.setHeightForWidth(self.statistics_graph_frame.sizePolicy().hasHeightForWidth())
        self.statistics_graph_frame.setSizePolicy(sizePolicy)
        self.statistics_graph_frame.setFrameShape(QFrame.Shape.StyledPanel)
        self.statistics_graph_frame.setFrameShadow(QFrame.Shadow.Raised)
        self.gridLayout_3 = QGridLayout(self.statistics_graph_frame)
        self.gridLayout_3.setObjectName(u"gridLayout_3")

        self.verticalLayout_9.addWidget(self.statistics_graph_frame)

        self.stackedWidget.addWidget(self.statistics_chart)
        self.amplitudes_chart = QWidget()
        self.amplitudes_chart.setObjectName(u"amplitudes_chart")
        self.verticalLayout_11 = QVBoxLayout(self.amplitudes_chart)
        self.verticalLayout_11.setObjectName(u"verticalLayout_11")
        self.amplitude_frame = QFrame(self.amplitudes_chart)
        self.amplitude_frame.setObjectName(u"amplitude_frame")
        self.amplitude_frame.setFrameShape(QFrame.Shape.StyledPanel)
        self.amplitude_frame.setFrameShadow(QFrame.Shadow.Raised)
        self.verticalLayout_10 = QVBoxLayout(self.amplitude_frame)
        self.verticalLayout_10.setObjectName(u"verticalLayout_10")
        self.amplitudes_label = QLabel(self.amplitude_frame)
        self.amplitudes_label.setObjectName(u"amplitudes_label")
        self.amplitudes_label.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.verticalLayout_10.addWidget(self.amplitudes_label)


        self.verticalLayout_11.addWidget(self.amplitude_frame)

        self.amplitudes_graph = QFrame(self.amplitudes_chart)
        self.amplitudes_graph.setObjectName(u"amplitudes_graph")
        sizePolicy.setHeightForWidth(self.amplitudes_graph.sizePolicy().hasHeightForWidth())
        self.amplitudes_graph.setSizePolicy(sizePolicy)
        self.amplitudes_graph.setFrameShape(QFrame.Shape.StyledPanel)
        self.amplitudes_graph.setFrameShadow(QFrame.Shadow.Raised)
        self.gridLayout_4 = QGridLayout(self.amplitudes_graph)
        self.gridLayout_4.setObjectName(u"gridLayout_4")

        self.verticalLayout_11.addWidget(self.amplitudes_graph)

        self.stackedWidget.addWidget(self.amplitudes_chart)

        self.horizontalLayout_7.addWidget(self.stackedWidget)


        self.verticalLayout_3.addWidget(self.frame_8)

        self.footer_frame = QFrame(self.mainwindow_frame)
        self.footer_frame.setObjectName(u"footer_frame")
        self.footer_frame.setFrameShape(QFrame.Shape.StyledPanel)
        self.footer_frame.setFrameShadow(QFrame.Shadow.Raised)
        self.horizontalLayout_6 = QHBoxLayout(self.footer_frame)
        self.horizontalLayout_6.setObjectName(u"horizontalLayout_6")
        self.footer_name = QFrame(self.footer_frame)
        self.footer_name.setObjectName(u"footer_name")
        self.footer_name.setFrameShape(QFrame.Shape.StyledPanel)
        self.footer_name.setFrameShadow(QFrame.Shadow.Raised)
        self.verticalLayout_5 = QVBoxLayout(self.footer_name)
        self.verticalLayout_5.setObjectName(u"verticalLayout_5")
        self.footer_label = QLabel(self.footer_name)
        self.footer_label.setObjectName(u"footer_label")

        self.verticalLayout_5.addWidget(self.footer_label)


        self.horizontalLayout_6.addWidget(self.footer_name)

        self.frame_14 = QFrame(self.footer_frame)
        self.frame_14.setObjectName(u"frame_14")
        self.frame_14.setFrameShape(QFrame.Shape.StyledPanel)
        self.frame_14.setFrameShadow(QFrame.Shadow.Raised)
        self.frame_15 = QFrame(self.frame_14)
        self.frame_15.setObjectName(u"frame_15")
        self.frame_15.setGeometry(QRect(80, 70, 120, 80))
        self.frame_15.setFrameShape(QFrame.Shape.StyledPanel)
        self.frame_15.setFrameShadow(QFrame.Shadow.Raised)

        self.horizontalLayout_6.addWidget(self.frame_14)


        self.verticalLayout_3.addWidget(self.footer_frame)


        self.horizontalLayout.addWidget(self.mainwindow_frame)

        MainWindow.setCentralWidget(self.centralwidget)

        self.retranslateUi(MainWindow)

        QMetaObject.connectSlotsByName(MainWindow)
    # setupUi

    def retranslateUi(self, MainWindow):
        MainWindow.setWindowTitle(QCoreApplication.translate("MainWindow", u"MainWindow", None))
        self.name_label.setText(QCoreApplication.translate("MainWindow", u"Nailon2", None))
        self.waveform_button.setText(QCoreApplication.translate("MainWindow", u"Waveform", None))
        self.statistics_button.setText(QCoreApplication.translate("MainWindow", u"Statistics", None))
        self.amplitudes_button.setText(QCoreApplication.translate("MainWindow", u"Amplitudes", None))
        self.wip_button.setText(QCoreApplication.translate("MainWindow", u"WIP", None))
        self.menu_button.setText(QCoreApplication.translate("MainWindow", u"PushButton", None))
        self.menu_label.setText(QCoreApplication.translate("MainWindow", u"MENU", None))
        self.dashboard_label.setText(QCoreApplication.translate("MainWindow", u"DASHBOARD", None))
        self.minimise_button.setText(QCoreApplication.translate("MainWindow", u"-", None))
        self.expand_button.setText(QCoreApplication.translate("MainWindow", u"+", None))
        self.close_button.setText(QCoreApplication.translate("MainWindow", u"X", None))
        self.waveform_label.setText(QCoreApplication.translate("MainWindow", u"Waveform", None))
        self.statistics_label.setText(QCoreApplication.translate("MainWindow", u"Statistics", None))
        self.amplitudes_label.setText(QCoreApplication.translate("MainWindow", u"Amplitudes", None))
        self.footer_label.setText(QCoreApplication.translate("MainWindow", u"Nailon2", None))
    # retranslateUi

