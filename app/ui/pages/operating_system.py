from core.system import get_os_details
from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QPainter, QRadialGradient
from PySide6.QtWidgets import (
    QApplication,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

BACKGROUND = "#080F18"
CARD_BG = "rgba(20, 34, 53, 225)"
TILE_BG = "rgba(32, 51, 75, 165)"
ACCENT = "#55A8FF"
SECONDARY = "#35D5E8"
TEXT = "#F1F6FC"
MUTED = "#91A4B9"


class OperatingSystemPage(QWidget):

    def __init__(self):
        super().__init__()

        self.details = {}
        self._refreshing = False

        self.setStyleSheet(f"""
            QWidget {{
                color: {TEXT};
                font-family: 'Segoe UI', sans-serif;
            }}
        """)

        self.build_ui()
        self.load_data()

    # -------------------------------------------------------
    # Background
    # -------------------------------------------------------

    def paintEvent(self, event):

        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        bounds = self.rect()

        painter.fillRect(bounds, QColor(BACKGROUND))

        glow = QRadialGradient(
            self.width() * 0.82,
            self.height() * 0.10,
            max(self.width(), self.height()) * 0.85,
        )

        glow.setColorAt(0.0, QColor(35, 105, 190, 65))
        glow.setColorAt(0.45, QColor(20, 65, 115, 28))
        glow.setColorAt(1.0, QColor(8, 15, 24, 0))

        painter.fillRect(bounds, glow)

        lower_glow = QRadialGradient(
            self.width() * 0.12,
            self.height() * 0.88,
            max(self.width(), self.height()) * 0.72,
        )

        lower_glow.setColorAt(0.0, QColor(15, 125, 155, 48))
        lower_glow.setColorAt(0.5, QColor(8, 55, 85, 22))
        lower_glow.setColorAt(1.0, QColor(8, 15, 24, 0))

        painter.fillRect(bounds, lower_glow)

        painter.end()

    # -------------------------------------------------------
    # Main UI
    # -------------------------------------------------------

    def build_ui(self):

        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(18)

        # Page heading
        header = QHBoxLayout()

        heading_layout = QVBoxLayout()
        heading_layout.setSpacing(4)

        title = QLabel("Operating System")
        title.setStyleSheet("""
            font-size: 27px;
            font-weight: 800;
            color: #F1F6FC;
        """)

        subtitle = QLabel(
            "Operating system, hardware identity and system environment"
        )
        subtitle.setStyleSheet("""
            font-size: 12px;
            color: #91A4B9;
        """)

        heading_layout.addWidget(title)
        heading_layout.addWidget(subtitle)

        header.addLayout(heading_layout)
        header.addStretch()

        # Snapshot badge
        self.snapshot_badge = QLabel("●  SYSTEM SNAPSHOT")
        self.snapshot_badge.setStyleSheet("""
            color: #35D5E8;
            background: rgba(53, 213, 232, 22);
            border: 1px solid rgba(53, 213, 232, 80);
            border-radius: 12px;
            padding: 9px 14px;
            font-size: 11px;
            font-weight: 700;
        """)

        header.addWidget(self.snapshot_badge)

        main_layout.addLayout(header)

        # Refresh button
        refresh_layout = QHBoxLayout()
        refresh_layout.addStretch()

        self.refresh_button = QPushButton("↻  Refresh Information")
        self.refresh_button.setCursor(
            Qt.CursorShape.PointingHandCursor
        )

        self.refresh_button.setStyleSheet("""
            QPushButton {
                color: #55A8FF;
                background: rgba(85, 168, 255, 20);
                border: 1px solid rgba(85, 168, 255, 80);
                border-radius: 9px;
                padding: 8px 14px;
                font-size: 11px;
                font-weight: 700;
            }

            QPushButton:hover {
                background: rgba(85, 168, 255, 38);
                border: 1px solid #55A8FF;
            }

            QPushButton:pressed {
                background: rgba(85, 168, 255, 55);
            }

            QPushButton:disabled {
                color: #35D5E8;
                background: rgba(53, 213, 232, 30);
                border: 1px solid rgba(53, 213, 232, 100);
            }
        """)

        self.refresh_button.clicked.connect(self.load_data)

        refresh_layout.addWidget(self.refresh_button)
        main_layout.addLayout(refresh_layout)

        # Scroll area
        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setFrameShape(QFrame.Shape.NoFrame)

        self.scroll_area.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff
        )

        self.scroll_area.setStyleSheet("""
            QScrollArea {
                background: transparent;
                border: none;
            }

            QScrollBar:vertical {
                background: transparent;
                width: 8px;
                margin: 2px;
            }

            QScrollBar::handle:vertical {
                background: rgba(120, 175, 255, 65);
                border-radius: 4px;
                min-height: 30px;
            }

            QScrollBar::handle:vertical:hover {
                background: rgba(120, 195, 255, 120);
            }

            QScrollBar::add-line:vertical,
            QScrollBar::sub-line:vertical {
                height: 0;
            }

            QScrollBar::add-page:vertical,
            QScrollBar::sub-page:vertical {
                background: transparent;
            }
        """)

        self.scroll_area.viewport().setStyleSheet(
            "background: transparent;"
        )
        self.scroll_area.viewport().setAutoFillBackground(False)

        self.content = QWidget()
        self.content.setStyleSheet("background: transparent;")

        self.content_layout = QVBoxLayout(self.content)
        self.content_layout.setContentsMargins(4, 4, 12, 16)
        self.content_layout.setSpacing(20)

        self.scroll_area.setWidget(self.content)

        main_layout.addWidget(self.scroll_area)

    # -------------------------------------------------------
    # Section heading
    # -------------------------------------------------------

    def create_section_heading(self, title, description):

        layout = QVBoxLayout()
        layout.setSpacing(4)

        heading = QLabel(title)
        heading.setStyleSheet("""
            font-size: 16px;
            font-weight: 800;
            color: #F1F6FC;
        """)

        description_label = QLabel(description)
        description_label.setStyleSheet("""
            font-size: 11px;
            color: #91A4B9;
        """)

        layout.addWidget(heading)
        layout.addWidget(description_label)

        return layout

    # -------------------------------------------------------
    # Information card
    # -------------------------------------------------------

    def create_info_card(self, label, value):

        card = QFrame()
        card.setMinimumHeight(91)

        card.setSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Preferred
        )

        card.setStyleSheet("""
            QFrame {
                background: rgba(20, 34, 53, 225);
                border: 1px solid rgba(85, 168, 255, 35);
                border-radius: 13px;
            }

            QFrame:hover {
                background: rgba(27, 46, 69, 235);
                border: 1px solid rgba(85, 168, 255, 95);
            }
        """)

        layout = QVBoxLayout(card)
        layout.setContentsMargins(15, 13, 15, 13)
        layout.setSpacing(9)

        label_widget = QLabel(label.upper())
        label_widget.setStyleSheet("""
            color: #91A4B9;
            font-size: 10px;
            font-weight: 700;
            letter-spacing: 1px;
            background: transparent;
            border: none;
        """)

        value_widget = QLabel(str(value))
        value_widget.setWordWrap(True)

        value_widget.setTextInteractionFlags(
            Qt.TextInteractionFlag.TextSelectableByMouse
        )

        value_widget.setStyleSheet("""
            color: #F1F6FC;
            font-size: 13px;
            font-weight: 700;
            background: transparent;
            border: none;
        """)

        layout.addWidget(label_widget)
        layout.addWidget(value_widget)

        return card

    # -------------------------------------------------------
    # Information grid
    # -------------------------------------------------------

    def create_info_grid(self, items):

        grid = QGridLayout()
        grid.setSpacing(12)

        for index, (label, value) in enumerate(items):

            row = index // 3
            column = index % 3

            grid.addWidget(
                self.create_info_card(label, value),
                row,
                column
            )

        return grid

    # -------------------------------------------------------
    # Hero panel
    # -------------------------------------------------------

    def create_hero_panel(self):

        panel = QFrame()
        panel.setMinimumHeight(160)

        panel.setStyleSheet("""
            QFrame {
                background: qlineargradient(
                    x1:0, y1:0, x2:1, y2:1,
                    stop:0 rgba(35, 79, 126, 235),
                    stop:1 rgba(24, 49, 79, 245)
                );
                border: 1px solid rgba(85, 168, 255, 90);
                border-radius: 18px;
            }
        """)

        layout = QHBoxLayout(panel)
        layout.setContentsMargins(25, 22, 25, 22)
        layout.setSpacing(20)

        text_layout = QVBoxLayout()
        text_layout.setSpacing(9)

        eyebrow = QLabel("CURRENT OPERATING SYSTEM")
        eyebrow.setStyleSheet("""
            color: #9BCBFF;
            font-size: 10px;
            font-weight: 800;
            letter-spacing: 2px;
            background: transparent;
            border: none;
        """)

        self.os_name_label = QLabel("Loading...")
        self.os_name_label.setWordWrap(True)

        self.os_name_label.setStyleSheet("""
            color: #FFFFFF;
            font-size: 25px;
            font-weight: 800;
            background: transparent;
            border: none;
        """)

        self.os_version_label = QLabel("")
        self.os_version_label.setStyleSheet("""
            color: #C4DDF7;
            font-size: 12px;
            background: transparent;
            border: none;
        """)

        text_layout.addWidget(eyebrow)
        text_layout.addWidget(self.os_name_label)
        text_layout.addWidget(self.os_version_label)
        text_layout.addStretch()

        layout.addLayout(text_layout)
        layout.addStretch()

        self.architecture_label = QLabel("x86_64")
        self.architecture_label.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )
        self.architecture_label.setMinimumWidth(105)

        self.architecture_label.setStyleSheet("""
            color: #FFFFFF;
            background: rgba(255, 255, 255, 22);
            border: 1px solid rgba(255, 255, 255, 55);
            border-radius: 12px;
            padding: 12px;
            font-size: 13px;
            font-weight: 800;
        """)

        layout.addWidget(self.architecture_label)

        return panel

    # -------------------------------------------------------
    # Load information
    # -------------------------------------------------------

    def load_data(self):

        if self._refreshing:
            return

        self._refreshing = True

        self.refresh_button.setEnabled(False)
        self.refresh_button.setText("⟳  Refreshing...")

        self.snapshot_badge.setText("●  UPDATING")

        self.snapshot_badge.setStyleSheet("""
            color: #35D5E8;
            background: rgba(53, 213, 232, 30);
            border: 1px solid rgba(53, 213, 232, 110);
            border-radius: 12px;
            padding: 9px 14px;
            font-size: 11px;
            font-weight: 700;
        """)

        # Allow the UI to repaint before collecting information
        QApplication.processEvents()

        try:
            self.details = get_os_details()
            self.update_ui()

        except Exception as error:

            if hasattr(self, "os_name_label"):
                self.os_name_label.setText(
                    "Unable to retrieve information"
                )
                self.os_version_label.setText(str(error))

            print(f"Operating System refresh error: {error}")

        finally:

            self.refresh_button.setEnabled(True)
            self.refresh_button.setText("↻  Refresh Information")

            self.snapshot_badge.setText("●  SYSTEM SNAPSHOT")

            self.snapshot_badge.setStyleSheet("""
                color: #35D5E8;
                background: rgba(53, 213, 232, 22);
                border: 1px solid rgba(53, 213, 232, 80);
                border-radius: 12px;
                padding: 9px 14px;
                font-size: 11px;
                font-weight: 700;
            """)

            self._refreshing = False

    # -------------------------------------------------------
    # Update UI
    # -------------------------------------------------------

    def update_ui(self):

        data = self.details

        def get_value(key):
            value = data.get(key)
            return value if value not in (None, "") else "Unavailable"

        # Clean up desktop environment name
        desktop = get_value("desktop_environment")

        if ":" in desktop:
            desktop = desktop.split(":")[-1]

        # Create hero panel
        hero_panel = self.create_hero_panel()

        self.os_name_label.setText(get_value("os_name"))

        self.os_version_label.setText(
            f"Version: {get_value('os_version')}"
        )

        self.architecture_label.setText(
            get_value("architecture")
        )

        # Remove previous content
        while self.content_layout.count():

            item = self.content_layout.takeAt(0)

            widget = item.widget()

            if widget:
                widget.deleteLater()

            elif item.layout():
                item.layout().deleteLater()

        # Hero
        self.content_layout.addWidget(hero_panel)

        # System identity
        self.content_layout.addLayout(
            self.create_section_heading(
                "System Identity",
                "Hardware and operating system identification"
            )
        )

        identity_items = [
            ("Manufacturer", get_value("manufacturer")),
            ("Device Model", get_value("model")),
            ("Hostname", get_value("hostname")),
            ("OS Version", get_value("os_version")),
            ("Kernel / Build", get_value("kernel")),
            ("Architecture", get_value("architecture")),
        ]

        self.content_layout.addLayout(
            self.create_info_grid(identity_items)
        )

        # Environment
        self.content_layout.addLayout(
            self.create_section_heading(
                "System Environment",
                "Desktop session, user and regional configuration"
            )
        )

        environment_items = [
            ("Desktop Environment", desktop),
            ("Display Server", get_value("display_server")),
            ("Username", get_value("username")),
            ("Shell", get_value("shell")),
            ("Timezone", get_value("timezone")),
            ("Locale", get_value("locale")),
        ]

        self.content_layout.addLayout(
            self.create_info_grid(environment_items)
        )

        # Runtime
        self.content_layout.addLayout(
            self.create_section_heading(
                "System Runtime",
                "System uptime and software runtime information"
            )
        )

        runtime_items = [
            ("System Uptime", get_value("uptime")),
            ("Last Boot Time", get_value("boot_time")),
            ("Python Version", get_value("python_version")),
        ]

        self.content_layout.addLayout(
            self.create_info_grid(runtime_items)
        )

        self.content_layout.addStretch()
