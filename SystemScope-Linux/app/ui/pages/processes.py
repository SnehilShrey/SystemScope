from datetime import datetime

import psutil
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QColor, QPainter, QPen, QRadialGradient
from PySide6.QtWidgets import (
    QAbstractItemView,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QPushButton,
    QScrollArea,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

# ---------------------------------------------------------------------------
# Theme
# ---------------------------------------------------------------------------

BACKGROUND = "#080F18"
CARD_BG = "rgba(20, 34, 53, 225)"
TILE_BG = "rgba(32, 51, 75, 165)"

ACCENT = "#55A8FF"
SECONDARY = "#35D5E8"
TEXT = "#F1F6FC"
MUTED = "#91A4B9"

WARNING = "#F3C969"
DANGER = "#FF806F"


# ---------------------------------------------------------------------------
# Formatting helpers
# ---------------------------------------------------------------------------

def format_bytes(value):
    if value is None:
        return "N/A"

    units = ["B", "KB", "MB", "GB", "TB"]

    value = float(value)
    index = 0

    while value >= 1024 and index < len(units) - 1:
        value /= 1024
        index += 1

    return f"{value:.1f} {units[index]}"


def format_percentage(value):
    if value is None:
        return "N/A"

    return f"{value:.1f}%"


# ---------------------------------------------------------------------------
# Numeric table item
# ---------------------------------------------------------------------------

class NumericTableItem(QTableWidgetItem):
    """Table item that sorts using its numeric value."""

    def __init__(self, text, value):
        super().__init__(text)
        self.numeric_value = value

    def __lt__(self, other):
        if isinstance(other, NumericTableItem):
            return self.numeric_value < other.numeric_value

        return super().__lt__(other)


# ---------------------------------------------------------------------------
# Shared card styling
# ---------------------------------------------------------------------------

def card_style(name, radius=20):
    return f"""
        QFrame#{name} {{
            background: {CARD_BG};
            border: 1px solid rgba(85, 168, 255, 65);
            border-radius: {radius}px;
        }}

        QFrame#{name}:hover {{
            border: 1px solid rgba(85, 168, 255, 110);
        }}
    """


def tile_style(name, radius=15):
    return f"""
        QFrame#{name} {{
            background: {TILE_BG};
            border: 1px solid rgba(85, 168, 255, 45);
            border-radius: {radius}px;
        }}

        QFrame#{name}:hover {{
            border: 1px solid rgba(85, 168, 255, 100);
            background: rgba(39, 65, 96, 175);
        }}
    """


def create_section_title(title, description):
    container = QVBoxLayout()
    container.setSpacing(4)

    heading = QLabel(title)
    heading.setStyleSheet(f"""
        color: {TEXT};
        font-size: 18px;
        font-weight: 600;
    """)

    subtitle = QLabel(description)
    subtitle.setStyleSheet(f"""
        color: {MUTED};
        font-size: 11px;
    """)

    container.addWidget(heading)
    container.addWidget(subtitle)

    return container


# ---------------------------------------------------------------------------
# Metric card
# ---------------------------------------------------------------------------

class ProcessMetricCard(QFrame):

    def __init__(self, title, glyph, accent):
        super().__init__()

        self.setObjectName("processMetricCard")
        self.setMinimumHeight(125)
        self.setStyleSheet(card_style("processMetricCard", 17))

        layout = QVBoxLayout(self)
        layout.setContentsMargins(17, 15, 17, 15)
        layout.setSpacing(8)

        header = QHBoxLayout()
        header.setSpacing(9)

        icon = QLabel(glyph)
        icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        icon.setFixedSize(32, 32)
        icon.setStyleSheet(f"""
            color: {accent};
            background: rgba(85, 168, 255, 17);
            border: 1px solid rgba(85, 168, 255, 45);
            border-radius: 10px;
            font-size: 16px;
            font-weight: 700;
        """)

        title_label = QLabel(title.upper())
        title_label.setStyleSheet(f"""
            color: {MUTED};
            font-size: 9px;
            font-weight: 700;
            letter-spacing: 1px;
        """)

        header.addWidget(icon)
        header.addWidget(title_label)
        header.addStretch()

        self.value_label = QLabel("--")
        self.value_label.setStyleSheet(f"""
            color: {TEXT};
            font-size: 23px;
            font-weight: 600;
        """)

        self.subtitle_label = QLabel("")
        self.subtitle_label.setStyleSheet(f"""
            color: {MUTED};
            font-size: 10px;
        """)

        layout.addLayout(header)
        layout.addWidget(self.value_label)
        layout.addWidget(self.subtitle_label)

    def update_value(self, value, subtitle=""):
        self.value_label.setText(str(value))
        self.subtitle_label.setText(subtitle)


# ---------------------------------------------------------------------------
# Processes page
# ---------------------------------------------------------------------------

class ProcessesPage(QWidget):
    """Live process monitoring dashboard."""

    def __init__(self):
        super().__init__()

        self.process_data = []
        self._refreshing = False

        self.setup_ui()
        self.refresh_processes()

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.refresh_processes)
        self.timer.start(2000)

    # ------------------------------------------------------------------
    # Background
    # ------------------------------------------------------------------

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

        painter.setBrush(Qt.BrushStyle.NoBrush)

        for index in range(4):
            painter.setPen(
                QPen(
                    QColor(85, 168, 255, 13 - index * 2),
                    1,
                )
            )

            radius = 180 + index * 42

            painter.drawEllipse(
                int(self.width() * 0.92 - radius),
                int(self.height() * 0.05 - radius),
                radius * 2,
                radius * 2,
            )

        painter.end()

    # ------------------------------------------------------------------
    # Page structure
    # ------------------------------------------------------------------

    def setup_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)

        scroll.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff
        )

        scroll.setStyleSheet("""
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
                background: rgba(85, 168, 255, 75);
                border-radius: 4px;
                min-height: 30px;
            }

            QScrollBar::handle:vertical:hover {
                background: rgba(85, 168, 255, 145);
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

        scroll.viewport().setStyleSheet("background: transparent;")
        scroll.viewport().setAutoFillBackground(False)

        self.content_widget = QWidget()
        self.content_widget.setObjectName("processContent")

        content = QVBoxLayout(self.content_widget)
        content.setContentsMargins(34, 28, 34, 34)
        content.setSpacing(22)

        scroll.setWidget(self.content_widget)
        root.addWidget(scroll)

        self.create_header(content)
        self.create_metrics_section(content)
        self.create_process_section(content)

        self.setStyleSheet("""
            QWidget#processContent {
                background: transparent;
            }

            QLabel {
                background: transparent;
                border: none;
            }
        """)

    # ------------------------------------------------------------------
    # Header
    # ------------------------------------------------------------------

    def create_header(self, layout):
        row = QHBoxLayout()

        titles = QVBoxLayout()
        titles.setSpacing(5)

        title = QLabel("Processes")
        title.setStyleSheet(f"""
            color: {TEXT};
            font-size: 38px;
            font-weight: 500;
        """)

        subtitle = QLabel(
            "Monitor running processes and their resource consumption"
        )
        subtitle.setStyleSheet(f"""
            color: {MUTED};
            font-size: 13px;
        """)

        titles.addWidget(title)
        titles.addWidget(subtitle)

        self.live_badge = QLabel("●  Live")
        self.live_badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.live_badge.setStyleSheet(f"""
            color: {ACCENT};
            background: rgba(85, 168, 255, 20);
            border: 1px solid rgba(85, 168, 255, 75);
            border-radius: 12px;
            padding: 9px 14px;
            font-size: 11px;
            font-weight: 700;
        """)

        row.addLayout(titles)
        row.addStretch()
        row.addWidget(
            self.live_badge,
            0,
            Qt.AlignmentFlag.AlignTop,
        )

        layout.addLayout(row)

    # ------------------------------------------------------------------
    # Metric cards
    # ------------------------------------------------------------------

    def create_metrics_section(self, layout):
        row = QHBoxLayout()
        row.setSpacing(13)

        self.process_count_card = ProcessMetricCard(
            "Running Processes",
            "▤",
            ACCENT,
        )

        self.cpu_card = ProcessMetricCard(
            "Total CPU Usage",
            "ϟ",
            SECONDARY,
        )

        self.memory_card = ProcessMetricCard(
            "Memory Usage",
            "▥",
            "#70BFFF",
        )

        self.thread_card = ProcessMetricCard(
            "Total Threads",
            "⌘",
            WARNING,
        )

        cards = [
            self.process_count_card,
            self.cpu_card,
            self.memory_card,
            self.thread_card,
        ]

        for card in cards:
            row.addWidget(card, 1)

        layout.addLayout(row)

    # ------------------------------------------------------------------
    # Process table section
    # ------------------------------------------------------------------

    def create_process_section(self, layout):
        panel = QFrame()
        panel.setObjectName("processTablePanel")
        panel.setStyleSheet(card_style("processTablePanel"))

        panel_layout = QVBoxLayout(panel)
        panel_layout.setContentsMargins(22, 20, 22, 20)
        panel_layout.setSpacing(16)

        # Section heading
        heading_row = QHBoxLayout()

        heading = create_section_title(
            "Running Processes",
            "Explore processes currently active on your system",
        )

        heading_row.addLayout(heading)
        heading_row.addStretch()

        self.last_updated_label = QLabel("Updating...")
        self.last_updated_label.setStyleSheet(f"""
            color: {MUTED};
            font-size: 10px;
        """)

        heading_row.addWidget(
            self.last_updated_label,
            0,
            Qt.AlignmentFlag.AlignBottom,
        )

        panel_layout.addLayout(heading_row)

        # Search and refresh controls
        controls = QHBoxLayout()
        controls.setSpacing(10)

        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText(
            "Search by process name, PID or user..."
        )
        self.search_input.setClearButtonEnabled(True)
        self.search_input.setMinimumHeight(40)
        self.search_input.setStyleSheet(f"""
            QLineEdit {{
                color: {TEXT};
                background: rgba(32, 51, 75, 150);
                border: 1px solid rgba(85, 168, 255, 55);
                border-radius: 10px;
                padding: 0 13px;
                font-size: 12px;
                selection-background-color: {ACCENT};
            }}

            QLineEdit:focus {{
                border: 1px solid {ACCENT};
                background: rgba(32, 51, 75, 210);
            }}

            QLineEdit::placeholder {{
                color: {MUTED};
            }}
        """)

        self.search_input.textChanged.connect(
            self.filter_processes
        )

        self.refresh_button = QPushButton("↻  Refresh")
        self.refresh_button.setCursor(
            Qt.CursorShape.PointingHandCursor
        )
        self.refresh_button.setMinimumHeight(40)
        self.refresh_button.setStyleSheet(f"""
            QPushButton {{
                color: {TEXT};
                background: rgba(85, 168, 255, 24);
                border: 1px solid rgba(85, 168, 255, 85);
                border-radius: 10px;
                padding: 0 17px;
                font-size: 11px;
                font-weight: 600;
            }}

            QPushButton:hover {{
                background: rgba(85, 168, 255, 45);
                border: 1px solid {ACCENT};
            }}

            QPushButton:pressed {{
                background: rgba(85, 168, 255, 65);
            }}
        """)

        self.refresh_button.clicked.connect(
            self.refresh_processes
        )

        controls.addWidget(self.search_input, 1)
        controls.addWidget(self.refresh_button)

        panel_layout.addLayout(controls)

        # Process table
        self.table = QTableWidget()
        self.table.setColumnCount(6)
        self.table.setHorizontalHeaderLabels([
            "PID",
            "PROCESS NAME",
            "STATUS",
            "CPU %",
            "MEMORY",
            "USER",
        ])

        self.table.setAlternatingRowColors(False)
        self.table.setShowGrid(False)
        self.table.setWordWrap(False)
        self.table.setSortingEnabled(True)

        self.table.setSelectionBehavior(
            QAbstractItemView.SelectionBehavior.SelectRows
        )

        self.table.setSelectionMode(
            QAbstractItemView.SelectionMode.SingleSelection
        )

        self.table.setEditTriggers(
            QAbstractItemView.EditTrigger.NoEditTriggers
        )

        self.table.verticalHeader().setVisible(False)
        self.table.verticalHeader().setDefaultSectionSize(42)

        header = self.table.horizontalHeader()
        header.setSectionResizeMode(
            0,
            QHeaderView.ResizeMode.ResizeToContents,
        )
        header.setSectionResizeMode(
            1,
            QHeaderView.ResizeMode.Stretch,
        )
        header.setSectionResizeMode(
            2,
            QHeaderView.ResizeMode.ResizeToContents,
        )
        header.setSectionResizeMode(
            3,
            QHeaderView.ResizeMode.ResizeToContents,
        )
        header.setSectionResizeMode(
            4,
            QHeaderView.ResizeMode.ResizeToContents,
        )
        header.setSectionResizeMode(
            5,
            QHeaderView.ResizeMode.Stretch,
        )

        self.table.setMinimumHeight(440)

        self.table.setStyleSheet(f"""
            QTableWidget {{
                background: rgba(12, 24, 38, 180);
                alternate-background-color: rgba(32, 51, 75, 75);
                color: {TEXT};
                border: 1px solid rgba(85, 168, 255, 45);
                border-radius: 12px;
                font-size: 11px;
                outline: none;
                selection-background-color: rgba(85, 168, 255, 65);
                selection-color: #FFFFFF;
            }}

            QTableWidget::item {{
                padding: 8px;
                border-bottom: 1px solid rgba(85, 168, 255, 20);
            }}

            QTableWidget::item:selected {{
                background: rgba(85, 168, 255, 65);
                color: #FFFFFF;
            }}

            QHeaderView::section {{
                color: {ACCENT};
                background: rgba(32, 51, 75, 220);
                border: none;
                border-bottom: 1px solid rgba(85, 168, 255, 75);
                padding: 12px 9px;
                font-size: 9px;
                font-weight: 700;
                letter-spacing: 0.7px;
            }}

            QTableCornerButton::section {{
                background: rgba(32, 51, 75, 220);
                border: none;
            }}

            QScrollBar:vertical {{
                background: transparent;
                width: 7px;
                margin: 2px;
            }}

            QScrollBar::handle:vertical {{
                background: rgba(85, 168, 255, 75);
                border-radius: 3px;
                min-height: 25px;
            }}

            QScrollBar::handle:vertical:hover {{
                background: rgba(85, 168, 255, 145);
            }}

            QScrollBar::add-line:vertical,
            QScrollBar::sub-line:vertical {{
                height: 0;
            }}

            QScrollBar:horizontal {{
                background: transparent;
                height: 7px;
            }}

            QScrollBar::handle:horizontal {{
                background: rgba(85, 168, 255, 75);
                border-radius: 3px;
                min-width: 25px;
            }}

            QScrollBar::add-line:horizontal,
            QScrollBar::sub-line:horizontal {{
                width: 0;
            }}
        """)

        panel_layout.addWidget(self.table)

        self.result_label = QLabel("Retrieving processes...")
        self.result_label.setStyleSheet(f"""
            color: {MUTED};
            font-size: 10px;
        """)

        panel_layout.addWidget(self.result_label)

        layout.addWidget(panel)

    # ------------------------------------------------------------------
    # Collect process information
    # ------------------------------------------------------------------

    def collect_process_data(self):
        processes = []

        attributes = [
            "pid",
            "name",
            "status",
            "username",
            "memory_info",
            "num_threads",
        ]

        for process in psutil.process_iter(attributes):
            try:
                info = process.info

                memory_info = info.get("memory_info")

                memory_bytes = (
                    memory_info.rss
                    if memory_info is not None
                    else 0
                )

                # cpu_percent() is non-blocking.
                cpu_percent = process.cpu_percent(interval=None)

                processes.append({
                    "pid": info.get("pid"),
                    "name": info.get("name") or "Unknown",
                    "status": info.get("status") or "Unknown",
                    "username": info.get("username") or "Unknown",
                    "memory": memory_bytes,
                    "cpu": cpu_percent,
                    "threads": info.get("num_threads") or 0,
                })

            except (
                psutil.NoSuchProcess,
                psutil.AccessDenied,
                psutil.ZombieProcess,
                OSError,
            ):
                continue

        return processes

    # ------------------------------------------------------------------
    # Refresh process information
    # ------------------------------------------------------------------

    def refresh_processes(self):
        if self._refreshing:
            return

        self._refreshing = True
        self.refresh_button.setEnabled(False)

        try:
            self.process_data = self.collect_process_data()

            cpu_usage = psutil.cpu_percent(interval=None)
            memory_info = psutil.virtual_memory()

            total_threads = sum(
                process["threads"]
                for process in self.process_data
            )

            self.process_count_card.update_value(
                f"{len(self.process_data):,}",
                "Processes currently detected",
            )

            self.cpu_card.update_value(
                format_percentage(cpu_usage),
                "Overall processor utilization",
            )

            self.memory_card.update_value(
                format_percentage(memory_info.percent),
                f"{format_bytes(memory_info.used)} of "
                f"{format_bytes(memory_info.total)}",
            )

            self.thread_card.update_value(
                f"{total_threads:,}",
                "Threads across accessible processes",
            )

            self.last_updated_label.setText(
                f"Updated at {datetime.now().strftime('%H:%M:%S')}"
            )

            self.filter_processes()

        except (psutil.Error, OSError):
            self.result_label.setText(
                "Unable to retrieve process information."
            )

        finally:
            self.refresh_button.setEnabled(True)
            self._refreshing = False

    # ------------------------------------------------------------------
    # Populate process table
    # ------------------------------------------------------------------

    def populate_table(self, processes):
        self.table.setSortingEnabled(False)
        self.table.setRowCount(0)

        for process in processes:
            row = self.table.rowCount()
            self.table.insertRow(row)

            pid = process["pid"]
            name = process["name"]
            status = process["status"]
            cpu = process["cpu"]
            memory = process["memory"]
            username = process["username"]

            # PID
            pid_item = NumericTableItem(
                str(pid),
                pid if pid is not None else 0,
            )
            pid_item.setTextAlignment(
                Qt.AlignmentFlag.AlignCenter
            )

            # Process name
            name_item = QTableWidgetItem(name)

            # Status
            status_item = QTableWidgetItem(status.title())
            status_item.setTextAlignment(
                Qt.AlignmentFlag.AlignCenter
            )

            if status.lower() == "running":
                status_item.setForeground(QColor(85, 168, 255))
            elif status.lower() in ("sleeping", "idle"):
                status_item.setForeground(QColor(145, 164, 185))
            elif status.lower() == "zombie":
                status_item.setForeground(QColor(255, 128, 111))

            # CPU
            cpu_item = NumericTableItem(
                f"{cpu:.1f}%",
                cpu,
            )
            cpu_item.setTextAlignment(
                Qt.AlignmentFlag.AlignCenter
            )

            if cpu >= 50:
                cpu_item.setForeground(QColor(255, 128, 111))
            elif cpu >= 20:
                cpu_item.setForeground(QColor(243, 201, 105))
            else:
                cpu_item.setForeground(QColor(85, 168, 255))

            # Memory
            memory_item = NumericTableItem(
                format_bytes(memory),
                memory,
            )
            memory_item.setTextAlignment(
                Qt.AlignmentFlag.AlignCenter
            )

            # User
            user_item = QTableWidgetItem(username)

            items = [
                pid_item,
                name_item,
                status_item,
                cpu_item,
                memory_item,
                user_item,
            ]

            for column, item in enumerate(items):
                self.table.setItem(row, column, item)

        self.table.setSortingEnabled(True)

    # ------------------------------------------------------------------
    # Search / filtering
    # ------------------------------------------------------------------

    def filter_processes(self):
        query = self.search_input.text().strip().lower()

        if not query:
            filtered = self.process_data
        else:
            filtered = [
                process
                for process in self.process_data
                if (
                    query in str(process["pid"]).lower()
                    or query in process["name"].lower()
                    or query in process["status"].lower()
                    or query in process["username"].lower()
                )
            ]

        self.populate_table(filtered)

        self.result_label.setText(
            f"Showing {len(filtered):,} of "
            f"{len(self.process_data):,} processes"
        )