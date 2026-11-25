from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QButtonGroup,
    QFrame,
    QLabel,
    QPushButton,
    QVBoxLayout,
)


class Sidebar(QFrame):

    page_selected = Signal(str)

    def __init__(self):
        super().__init__()

        self.setFixedWidth(220)
        self.setObjectName("sidebar")

        self.layout = QVBoxLayout(self)
        self.layout.setContentsMargins(15, 20, 15, 15)
        self.layout.setSpacing(8)

        self.create_header()
        self.create_navigation()

    def create_header(self):

        logo = QLabel("SystemScope")
        logo.setObjectName("logo")

        subtitle = QLabel("SYSTEM MONITOR")
        subtitle.setObjectName("subtitle")

        self.layout.addWidget(logo)
        self.layout.addWidget(subtitle)
        self.layout.addSpacing(30)

    def create_navigation(self):

        self.button_group = QButtonGroup(self)
        self.button_group.setExclusive(True)

        self.pages = [
            ("Overview", "overview"),
            ("Processor", "processor"),
            ("Memory", "memory"),
            ("Graphics", "graphics"),
            ("Storage", "storage"),
            ("Network", "network"),
            ("Battery", "battery"),
            ("Processes", "processes"),
            ("Operating System", "operating_system"),
        ]

        for index, (label, page_id) in enumerate(self.pages):

            button = QPushButton(label)
            button.setCheckable(True)
            button.setObjectName("nav_button")

            self.button_group.addButton(button)
            self.layout.addWidget(button)

            button.clicked.connect(
                lambda checked=False, page=page_id:
                self.page_selected.emit(page)
            )

            if index == 0:
                button.setChecked(True)

        self.layout.addStretch()