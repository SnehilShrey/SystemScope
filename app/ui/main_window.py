from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)
from ui.pages.battery import BatteryPage
from ui.pages.graphics import GraphicsPage
from ui.pages.memory import MemoryPage
from ui.pages.network import NetworkPage
from ui.pages.operating_system import OperatingSystemPage
from ui.pages.overview import OverviewPage
from ui.pages.processes import ProcessesPage
from ui.pages.processor import ProcessorPage
from ui.pages.storage import StoragePage
from ui.sidebar import Sidebar


class MainWindow(QMainWindow):

    def __init__(self):
        super().__init__()

        self.setWindowTitle("SystemScope")
        self.setMinimumSize(1100, 700)

        self.setStyleSheet("""
            QMainWindow {
                background-color: #111318;
            }

            #sidebar {
                background-color: #191c24;
                border-right: 1px solid #292d38;
            }

            #logo {
                color: #ffffff;
                font-size: 23px;
                font-weight: bold;
            }

            #subtitle {
                color: #777f91;
                font-size: 10px;
                letter-spacing: 2px;
            }

            #nav_button {
                color: #aab0bf;
                background-color: transparent;
                border: none;
                border-radius: 6px;
                padding: 11px;
                text-align: left;
                font-size: 13px;
            }

            #nav_button:hover {
                background-color: #292e3a;
                color: white;
            }

            #nav_button:checked {
                background-color: #293d62;
                color: #ffffff;
                font-weight: bold;
            }

            #header {
                color: white;
                font-size: 21px;
                font-weight: bold;
            }

            #page_content {
                color: #ffffff;
                font-size: 18px;
            }

            #info_card {
                background-color: #191c24;
                border: 1px solid #292d38;
                border-radius: 10px;
            }

            #card_title {
                color: #aab0bf;
                font-size: 13px;
            }

            #card_value {
                color: #ffffff;
                font-size: 26px;
                font-weight: bold;
            }

            #card_subtitle {
                color: #777f91;
                font-size: 11px;
            }
        """)

        self.init_ui()

    def init_ui(self):

        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        main_layout = QHBoxLayout(central_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        self.sidebar = Sidebar()
        main_layout.addWidget(self.sidebar)

        content_area = QWidget()

        content_layout = QVBoxLayout(content_area)
        content_layout.setContentsMargins(30, 25, 30, 25)
        content_layout.setSpacing(15)

        self.header = QLabel("Overview")
        self.header.setObjectName("header")

        content_layout.addWidget(self.header)

        self.pages = QStackedWidget()
        content_layout.addWidget(self.pages)

        self.page_names = [
            "Overview",
            "Processor",
            "Memory",
            "Graphics",
            "Storage",
            "Network",
            "Battery",
            "Processes",
            "Operating System",
        ]

        self.page_indices = {}

        for index, page_name in enumerate(self.page_names):

            if index == 0:
                page = OverviewPage()

            elif index == 1:
                page = ProcessorPage()

            elif index == 2:
                page = MemoryPage()

            elif index == 3:
                page = GraphicsPage()

            elif index == 4:
                page = StoragePage()

            elif index == 5:
                page = NetworkPage()
                
            elif index == 6:
                page = BatteryPage()

            elif index == 7:
                page = ProcessesPage()

            elif index == 8:
                page = OperatingSystemPage()

            else:
                page = QWidget()

                page_layout = QVBoxLayout(page)

                label = QLabel(f"{page_name} Page")
                label.setObjectName("page_content")
                label.setAlignment(
                    Qt.AlignmentFlag.AlignCenter
                )

                page_layout.addWidget(label)

            self.pages.addWidget(page)

            self.page_indices[
                page_name.lower().replace(" ", "_")
            ] = index

        main_layout.addWidget(content_area)

        self.sidebar.page_selected.connect(
            self.change_page
        )

    def change_page(self, page_id):

        index = self.page_indices[page_id]

        self.pages.setCurrentIndex(index)
        self.header.setText(self.page_names[index])