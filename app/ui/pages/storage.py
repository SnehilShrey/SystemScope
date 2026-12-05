import time

import pyqtgraph as pg
from core.system import (
    get_disk_io_counters,
    get_storage_details,
    get_storage_partitions,
)
from PySide6.QtCore import QPointF, QRect, QRectF, Qt, QTimer
from PySide6.QtGui import (
    QColor,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
    QPixmap,
    QRadialGradient,
)
from PySide6.QtWidgets import (
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QProgressBar,
    QScrollArea,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

# ---------------------------------------------------------------------------
# Colours and shared styling (matches the Network page)
# ---------------------------------------------------------------------------

READ_COLOR = "#38C6FF"
WRITE_COLOR = "#B56CFF"
ONLINE_COLOR = "#38D9A9"
OFFLINE_COLOR = "#FF7D5C"

TEXT = "#F2F4FA"
MUTED = "#9BAAC4"

# Translucent blue glass instead of black cards.
CARD_BORDER = "rgba(112, 180, 255, 65)"

CARD_BG = """
    qlineargradient(
        x1:0, y1:0, x2:1, y2:1,
        stop:0 rgba(35, 61, 96, 190),
        stop:0.48 rgba(20, 37, 67, 185),
        stop:1 rgba(43, 35, 82, 190)
    )
"""

TILE_BG = """
    qlineargradient(
        x1:0, y1:0, x2:1, y2:1,
        stop:0 rgba(48, 75, 112, 125),
        stop:1 rgba(38, 42, 83, 125)
    )
"""

LABEL_RESET = "background: transparent; border: none;"


# ---------------------------------------------------------------------------
# Background
# ---------------------------------------------------------------------------

def build_background(width, height, dpr):
    """Deep navy background with blue-violet lighting and flowing ribbons."""

    pixmap = QPixmap(
        max(1, int(width * dpr)),
        max(1, int(height * dpr)),
    )
    pixmap.setDevicePixelRatio(dpr)

    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)

    bounds = QRect(0, 0, width, height)
    painter.fillRect(bounds, QColor("#030817"))

    violet_glow = QRadialGradient(
        QPointF(width * 0.88, height * 0.18),
        max(width, height) * 0.88,
    )
    violet_glow.setColorAt(0.0, QColor(95, 48, 205, 95))
    violet_glow.setColorAt(0.42, QColor(49, 35, 130, 48))
    violet_glow.setColorAt(1.0, QColor(3, 8, 23, 0))
    painter.fillRect(bounds, violet_glow)

    blue_glow = QRadialGradient(
        QPointF(width * 0.08, height * 0.92),
        max(width, height) * 0.82,
    )
    blue_glow.setColorAt(0.0, QColor(16, 105, 220, 95))
    blue_glow.setColorAt(0.44, QColor(13, 43, 125, 40))
    blue_glow.setColorAt(1.0, QColor(3, 8, 23, 0))
    painter.fillRect(bounds, blue_glow)

    wave = QPainterPath(QPointF(width * 0.17, 0))
    wave.cubicTo(
        QPointF(width * 0.31, height * 0.025),
        QPointF(width * 0.36, height * 0.18),
        QPointF(width * 0.52, height * 0.115),
    )
    wave.cubicTo(
        QPointF(width * 0.68, height * 0.045),
        QPointF(width * 0.73, height * 0.005),
        QPointF(width * 0.91, 0),
    )
    wave.lineTo(width, 0)
    wave.lineTo(width, height * 0.15)
    wave.cubicTo(
        QPointF(width * 0.76, height * 0.20),
        QPointF(width * 0.67, height * 0.22),
        QPointF(width * 0.51, height * 0.20),
    )
    wave.cubicTo(
        QPointF(width * 0.35, height * 0.18),
        QPointF(width * 0.27, height * 0.08),
        QPointF(width * 0.17, 0),
    )
    wave.closeSubpath()

    painter.fillPath(wave, QColor(50, 65, 180, 30))

    curve_specs = [
        (
            (0.18, 0.00), (0.34, 0.035), (0.38, 0.17), (0.54, 0.105),
            QColor(95, 145, 255, 65), 1.8,
        ),
        (
            (0.20, 0.055), (0.39, 0.22), (0.58, 0.18), (0.76, 0.045),
            QColor(145, 100, 255, 52), 1.5,
        ),
        (
            (0.33, 0.00), (0.48, 0.11), (0.60, 0.13), (0.78, 0.015),
            QColor(55, 145, 255, 40), 1.2,
        ),
        (
            (-0.04, 0.12), (0.12, 0.29), (0.29, 0.28), (0.46, 0.19),
            QColor(42, 104, 230, 32), 1.1,
        ),
    ]

    for start, control1, control2, finish, color, line_width in curve_specs:
        path = QPainterPath(
            QPointF(width * start[0], height * start[1])
        )
        path.cubicTo(
            QPointF(width * control1[0], height * control1[1]),
            QPointF(width * control2[0], height * control2[1]),
            QPointF(width * finish[0], height * finish[1]),
        )

        pen = QPen(color, line_width)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        painter.setPen(pen)
        painter.drawPath(path)

    painter.end()
    return pixmap


# ---------------------------------------------------------------------------
# Shared UI helpers
# ---------------------------------------------------------------------------

def card_style(name, radius=18, hover=True):
    style = f"""
        QFrame#{name} {{
            background: {CARD_BG};
            border: 1px solid {CARD_BORDER};
            border-radius: {radius}px;
        }}
    """

    if hover:
        style += f"""
            QFrame#{name}:hover {{
                border: 1px solid rgba(110, 205, 255, 125);
                background: qlineargradient(
                    x1:0, y1:0, x2:1, y2:1,
                    stop:0 rgba(43, 76, 120, 205),
                    stop:1 rgba(55, 44, 103, 205)
                );
            }}
        """

    return style


def tile_style(name, radius=14):
    return f"""
        QFrame#{name} {{
            background: {TILE_BG};
            border: 1px solid rgba(120, 170, 235, 48);
            border-radius: {radius}px;
        }}

        QFrame#{name}:hover {{
            border: 1px solid rgba(100, 195, 255, 100);
            background: rgba(55, 82, 125, 145);
        }}
    """


def icon_style(color, radius=12, font_size=17):
    return f"""
        background-color: rgba(70, 130, 200, 35);
        color: {color};
        border: 1px solid rgba(120, 180, 255, 55);
        border-radius: {radius}px;
        font-size: {font_size}px;
        font-weight: bold;
    """


def icon_tile(glyph, color, size=42, radius=12, font_size=17):
    label = QLabel(glyph)
    label.setAlignment(Qt.AlignmentFlag.AlignCenter)
    label.setFixedSize(size, size)
    label.setStyleSheet(icon_style(color, radius, font_size))
    return label


def pill_style(color=TEXT, rgb="255, 255, 255", size=11):
    return f"""
        color: {color};
        font-size: {size}px;
        font-weight: 700;
        padding: 5px 14px;
        background-color: rgba({rgb}, 20);
        border: 1px solid rgba({rgb}, 75);
        border-radius: 11px;
    """


def format_size(value):
    """Convert bytes into a readable storage size."""

    units = ["B", "KB", "MB", "GB", "TB"]
    size = float(value)

    for unit in units:
        if size < 1024 or unit == "TB":
            return f"{size:.2f} {unit}"

        size /= 1024

    return f"{size:.2f} TB"


def format_speed(value):
    """Convert bytes per second into a readable speed."""

    return f"{format_size(value)}/s"


def usage_colors(percent):
    """Return (start, end) gradient colors for a usage level."""

    if percent >= 90:
        return "#FF7D5C", "#FF4F7A"

    if percent >= 75:
        return "#FFAD65", "#F3C969"

    return "#38C6FF", "#8C7CFF"


# ---------------------------------------------------------------------------
# Used / free distribution bar
# ---------------------------------------------------------------------------

class StorageDistribution(QWidget):
    """Capsule bar showing used versus free storage."""

    def __init__(self):
        super().__init__()

        self.used_percent = 0

        self.setFixedHeight(20)
        self.setSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Fixed,
        )

    def set_distribution(self, used, total):
        if total > 0:
            self.used_percent = max(
                0,
                min(100, (used / total) * 100),
            )
        else:
            self.used_percent = 0

        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        rect = QRectF(self.rect()).adjusted(1, 3, -1, -3)
        radius = rect.height() / 2

        painter.setPen(QPen(QColor(120, 170, 235, 50), 1))
        painter.setBrush(QColor(255, 255, 255, 18))
        painter.drawRoundedRect(rect, radius, radius)

        used_width = rect.width() * self.used_percent / 100

        if used_width > 0:
            used_rect = QRectF(
                rect.left(),
                rect.top(),
                max(used_width, rect.height()),
                rect.height(),
            )

            start, end = usage_colors(self.used_percent)

            gradient = QLinearGradient(
                used_rect.topLeft(),
                used_rect.topRight(),
            )
            gradient.setColorAt(0.0, QColor(start))
            gradient.setColorAt(1.0, QColor(end))

            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(gradient)
            painter.drawRoundedRect(used_rect, radius, radius)

        painter.end()


# ---------------------------------------------------------------------------
# Hero card
# ---------------------------------------------------------------------------

class StorageHeroCard(QFrame):
    """Combined capacity overview card."""

    def __init__(self):
        super().__init__()

        self.setObjectName("storageHeroCard")
        self.setMinimumHeight(225)
        self.setStyleSheet(card_style("storageHeroCard", 22, hover=False))

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 22, 24, 20)
        layout.setSpacing(12)

        header = QHBoxLayout()

        header.addWidget(icon_tile("▣", READ_COLOR, 48, 13, 22))

        title_layout = QVBoxLayout()
        title_layout.setSpacing(3)

        title = QLabel("Storage Capacity")
        title.setStyleSheet(
            f"color: {TEXT}; font-size: 19px; font-weight: 600; {LABEL_RESET}"
        )

        self.distribution_info = QLabel("--")
        self.distribution_info.setStyleSheet(
            f"color: {MUTED}; font-size: 11px; {LABEL_RESET}"
        )

        title_layout.addWidget(title)
        title_layout.addWidget(self.distribution_info)

        self.status_badge = QLabel("●  Checking")
        self.status_badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.status_badge.setStyleSheet(
            pill_style("#f3c969", "243, 201, 105", 11)
        )

        header.addLayout(title_layout)
        header.addStretch()
        header.addWidget(self.status_badge, 0, Qt.AlignmentFlag.AlignTop)

        layout.addLayout(header)

        self.percent_label = QLabel("--")
        self.percent_label.setStyleSheet(
            f"color: #ffffff; font-size: 34px; font-weight: 500; {LABEL_RESET}"
        )

        caption = QLabel("of combined capacity in use")
        caption.setStyleSheet(
            f"color: {MUTED}; font-size: 12px; {LABEL_RESET}"
        )

        layout.addWidget(self.percent_label)
        layout.addWidget(caption)

        self.distribution = StorageDistribution()
        layout.addWidget(self.distribution)

        legend = QHBoxLayout()
        legend.setSpacing(18)

        used_legend = QLabel("●  Used space")
        used_legend.setStyleSheet(
            f"color: {READ_COLOR}; font-size: 11px; {LABEL_RESET}"
        )

        free_legend = QLabel("●  Free space")
        free_legend.setStyleSheet(
            f"color: {MUTED}; font-size: 11px; {LABEL_RESET}"
        )

        legend.addWidget(used_legend)
        legend.addWidget(free_legend)
        legend.addStretch()

        layout.addLayout(legend)

    def update_status(self, percent):
        self.percent_label.setText(f"{percent:.1f}%")

        if percent >= 90:
            text, color, rgb = "●  Almost full", OFFLINE_COLOR, "255, 125, 92"
        elif percent >= 75:
            text, color, rgb = "●  Filling up", "#F3C969", "243, 201, 105"
        else:
            text, color, rgb = "●  Healthy", ONLINE_COLOR, "56, 217, 169"

        self.status_badge.setText(text)
        self.status_badge.setStyleSheet(pill_style(color, rgb, 11))


# ---------------------------------------------------------------------------
# Summary card
# ---------------------------------------------------------------------------

class StorageStatCard(QFrame):
    """Compact storage summary card."""

    def __init__(self, title, accent, glyph="▣"):
        super().__init__()

        self.setObjectName("storageStatCard")
        self.setMinimumHeight(108)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 13, 16, 13)
        layout.setSpacing(6)

        top = QHBoxLayout()
        top.setSpacing(9)

        icon = icon_tile(glyph, accent, 30, 9, 13)

        self.title_label = QLabel(title)
        self.title_label.setStyleSheet(
            f"color: {MUTED}; font-size: 10px; font-weight: 700;"
            f"letter-spacing: 1px; {LABEL_RESET}"
        )

        top.addWidget(icon)
        top.addWidget(self.title_label)
        top.addStretch()

        self.value_label = QLabel("--")
        self.value_label.setStyleSheet(
            f"color: #ffffff; font-size: 21px; font-weight: 600; {LABEL_RESET}"
        )

        self.subtitle_label = QLabel("")
        self.subtitle_label.setStyleSheet(
            f"color: {MUTED}; font-size: 10px; {LABEL_RESET}"
        )

        layout.addLayout(top)
        layout.addWidget(self.value_label)
        layout.addWidget(self.subtitle_label)

        self.setStyleSheet(card_style("storageStatCard", 16))

    def update_value(self, value, subtitle=""):
        self.value_label.setText(value)
        self.subtitle_label.setText(subtitle)


# ---------------------------------------------------------------------------
# Partition card
# ---------------------------------------------------------------------------

class PartitionCard(QFrame):
    """Display information about one storage partition."""

    def __init__(self):
        super().__init__()

        self.setObjectName("partitionCard")
        self.setStyleSheet(card_style("partitionCard", 18))

        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 16, 18, 16)
        layout.setSpacing(12)

        header = QHBoxLayout()
        header.setSpacing(10)

        self.icon_label = QLabel("▣")
        self.icon_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.icon_label.setFixedSize(40, 40)

        names = QVBoxLayout()
        names.setSpacing(4)

        self.device_label = QLabel("--")
        self.device_label.setStyleSheet(
            f"color: {TEXT}; font-size: 15px; font-weight: 600; {LABEL_RESET}"
        )

        self.mount_label = QLabel("--")
        self.mount_label.setStyleSheet(
            f"color: {MUTED}; font-size: 10px; {LABEL_RESET}"
        )

        names.addWidget(self.device_label)
        names.addWidget(self.mount_label)

        self.filesystem_label = QLabel("--")
        self.filesystem_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.filesystem_label.setStyleSheet(
            pill_style(TEXT, "255, 255, 255", 9)
        )

        self.percent_label = QLabel("--")
        self.percent_label.setAlignment(Qt.AlignmentFlag.AlignRight)

        right = QVBoxLayout()
        right.setSpacing(6)
        right.addWidget(
            self.filesystem_label,
            0,
            Qt.AlignmentFlag.AlignRight,
        )
        right.addWidget(self.percent_label)

        header.addWidget(self.icon_label)
        header.addLayout(names)
        header.addStretch()
        header.addLayout(right)

        layout.addLayout(header)

        self.progress = QProgressBar()
        self.progress.setRange(0, 100)
        self.progress.setTextVisible(False)
        self.progress.setFixedHeight(8)

        layout.addWidget(self.progress)

        capacity = QHBoxLayout()
        capacity.setSpacing(10)

        self.used_value = self.create_capacity_column(capacity, "USED")
        self.free_value = self.create_capacity_column(capacity, "FREE")
        self.total_value = self.create_capacity_column(capacity, "TOTAL")

        layout.addLayout(capacity)

        self.apply_accent(0)

    @staticmethod
    def create_capacity_column(parent_layout, title):
        column = QVBoxLayout()
        column.setSpacing(2)

        name = QLabel(title)
        name.setStyleSheet(
            f"color: {MUTED}; font-size: 9px; font-weight: 700;"
            f"letter-spacing: 1px; {LABEL_RESET}"
        )

        value = QLabel("--")
        value.setStyleSheet(
            f"color: {TEXT}; font-size: 11px; font-weight: 600; {LABEL_RESET}"
        )

        column.addWidget(name)
        column.addWidget(value)
        parent_layout.addLayout(column, 1)

        return value

    def apply_accent(self, percent):
        """Colour the icon, percentage and bar by usage level."""

        start, end = usage_colors(percent)

        self.icon_label.setStyleSheet(icon_style(start, 11, 18))

        self.percent_label.setStyleSheet(
            f"color: {start}; font-size: 17px; font-weight: 700; {LABEL_RESET}"
        )

        self.progress.setStyleSheet(f"""
            QProgressBar {{
                background-color: rgba(255, 255, 255, 22);
                border: 1px solid rgba(120, 170, 235, 40);
                border-radius: 4px;
            }}
            QProgressBar::chunk {{
                background: qlineargradient(
                    x1:0, y1:0, x2:1, y2:0,
                    stop:0 {start},
                    stop:1 {end}
                );
                border-radius: 4px;
            }}
        """)

    def update_partition(self, partition):
        self.device_label.setText(
            partition["device"]
        )

        self.mount_label.setText(
            partition["mountpoint"]
        )

        self.filesystem_label.setText(
            partition["filesystem"] or "N/A"
        )

        percent = partition["percent"]

        self.percent_label.setText(
            f"{percent:.1f}%"
        )

        self.progress.setValue(
            int(percent)
        )

        self.apply_accent(percent)

        self.used_value.setText(
            format_size(partition["used"])
        )

        self.free_value.setText(
            format_size(partition["free"])
        )

        self.total_value.setText(
            format_size(partition["total"])
        )


# ---------------------------------------------------------------------------
# Storage page
# ---------------------------------------------------------------------------

class StoragePage(QWidget):
    """System storage monitoring dashboard."""

    def __init__(self):
        super().__init__()

        self._bg_cache = None
        self._bg_key = None

        self.io_history = []
        self.previous_io = None
        self.previous_time = time.monotonic()

        self.partitions = []

        self.setup_ui()
        self.load_storage_information()
        self.load_disk_io()

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update_live_data)
        self.timer.start(1000)

        self.capacity_timer = QTimer(self)
        self.capacity_timer.timeout.connect(
            self.load_storage_information
        )
        self.capacity_timer.start(10000)

    # ------------------------------------------------------------------
    # Background
    # ------------------------------------------------------------------

    def paintEvent(self, event):
        dpr = self.devicePixelRatioF()
        key = (self.width(), self.height(), dpr)

        if self._bg_cache is None or self._bg_key != key:
            self._bg_cache = build_background(
                self.width(),
                self.height(),
                dpr,
            )
            self._bg_key = key

        painter = QPainter(self)
        painter.drawPixmap(0, 0, self._bg_cache)
        painter.end()

    # ------------------------------------------------------------------
    # Page structure
    # ------------------------------------------------------------------

    def setup_ui(self):
        root_layout = QVBoxLayout(self)
        root_layout.setContentsMargins(0, 0, 0, 0)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)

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

        scroll.viewport().setStyleSheet("background: transparent;")
        scroll.viewport().setAutoFillBackground(False)

        scroll.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff
        )

        self.content_widget = QWidget()
        self.content_widget.setObjectName("storageContent")

        content = QVBoxLayout(self.content_widget)
        content.setContentsMargins(34, 28, 34, 34)
        content.setSpacing(22)

        scroll.setWidget(self.content_widget)
        root_layout.addWidget(scroll)

        self.create_header(content)
        self.create_summary(content)
        self.create_partition_section(content)
        self.create_activity_section(content)
        self.create_statistics_section(content)

        self.setStyleSheet("""
            QWidget#storageContent {
                background: transparent;
            }

            QLabel {
                background: transparent;
                border: none;
            }
        """)

    def create_header(self, layout):
        row = QHBoxLayout()

        titles = QVBoxLayout()
        titles.setSpacing(4)

        title = QLabel("Storage")
        title.setStyleSheet("""
            color: #ffffff;
            font-size: 38px;
            font-weight: 500;
        """)

        subtitle = QLabel(
            "Monitor disk capacity, partitions and storage activity"
        )
        subtitle.setStyleSheet(f"""
            color: {MUTED};
            font-size: 14px;
        """)

        titles.addWidget(title)
        titles.addWidget(subtitle)

        live_badge = QLabel("●  Live")
        live_badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
        live_badge.setStyleSheet(
            pill_style(ONLINE_COLOR, "56, 217, 169", 12)
        )

        row.addLayout(titles)
        row.addStretch()
        row.addWidget(live_badge, 0, Qt.AlignmentFlag.AlignTop)

        layout.addLayout(row)

    # ------------------------------------------------------------------
    # Summary
    # ------------------------------------------------------------------

    def create_summary(self, layout):
        self.hero_card = StorageHeroCard()

        # Existing attribute names are kept for the data-loading code.
        self.distribution = self.hero_card.distribution
        self.distribution_info = self.hero_card.distribution_info

        cards_layout = QGridLayout()
        cards_layout.setSpacing(12)

        self.total_card = StorageStatCard(
            "TOTAL CAPACITY",
            READ_COLOR,
            "▥",
        )

        self.used_card = StorageStatCard(
            "USED SPACE",
            WRITE_COLOR,
            "▦",
        )

        self.free_card = StorageStatCard(
            "FREE SPACE",
            ONLINE_COLOR,
            "▣",
        )

        self.utilization_card = StorageStatCard(
            "UTILIZATION",
            "#F3C969",
            "%",
        )

        cards = [
            self.total_card,
            self.used_card,
            self.free_card,
            self.utilization_card,
        ]

        for index, card in enumerate(cards):
            cards_layout.addWidget(
                card,
                index // 2,
                index % 2,
            )

        cards_layout.setColumnStretch(0, 1)
        cards_layout.setColumnStretch(1, 1)

        row = QHBoxLayout()
        row.setSpacing(14)

        row.addWidget(self.hero_card, 5)
        row.addLayout(cards_layout, 4)

        layout.addLayout(row)

    # ------------------------------------------------------------------
    # Drives and partitions
    # ------------------------------------------------------------------

    def create_partition_section(self, layout):
        header = QHBoxLayout()

        titles = QVBoxLayout()
        titles.setSpacing(3)

        title = QLabel("Drives & Partitions")
        title.setStyleSheet(self.section_style())

        description = QLabel(
            "Capacity and filesystem information for detected partitions"
        )
        description.setStyleSheet(self.description_style())

        titles.addWidget(title)
        titles.addWidget(description)

        self.partition_count_label = QLabel("0 detected")
        self.partition_count_label.setStyleSheet(pill_style())

        header.addLayout(titles)
        header.addStretch()
        header.addWidget(
            self.partition_count_label,
            0,
            Qt.AlignmentFlag.AlignVCenter,
        )

        layout.addLayout(header)

        self.partition_layout = QGridLayout()
        self.partition_layout.setSpacing(14)
        self.partition_layout.setColumnStretch(0, 1)
        self.partition_layout.setColumnStretch(1, 1)

        layout.addLayout(self.partition_layout)

    def create_distribution_section(self, layout):
        """Kept for compatibility: the bar now lives in the hero card."""

    # ------------------------------------------------------------------
    # Live disk activity
    # ------------------------------------------------------------------

    def create_activity_section(self, layout):
        panel = self.create_panel()

        panel_layout = QVBoxLayout(panel)
        panel_layout.setContentsMargins(22, 18, 22, 18)
        panel_layout.setSpacing(12)

        header = QHBoxLayout()
        header.setSpacing(10)

        titles = QVBoxLayout()
        titles.setSpacing(3)

        title = QLabel("Live Disk Activity")
        title.setStyleSheet(self.section_style())

        description = QLabel(
            "Read and write throughput over the last 60 seconds"
        )
        description.setStyleSheet(self.description_style())

        titles.addWidget(title)
        titles.addWidget(description)

        self.read_speed_label = QLabel("Read: --")
        self.read_speed_label.setStyleSheet(
            pill_style(READ_COLOR, "56, 198, 255", 11)
        )

        self.write_speed_label = QLabel("Write: --")
        self.write_speed_label.setStyleSheet(
            pill_style(WRITE_COLOR, "181, 108, 255", 11)
        )

        header.addLayout(titles)
        header.addStretch()
        header.addWidget(self.read_speed_label)
        header.addWidget(self.write_speed_label)

        panel_layout.addLayout(header)

        self.activity_plot = pg.PlotWidget()
        self.activity_plot.setBackground(None)
        self.activity_plot.setFrameShape(QFrame.Shape.NoFrame)
        self.activity_plot.setStyleSheet(
            "background: transparent; border: none;"
        )
        self.activity_plot.setMinimumHeight(260)

        self.activity_plot.setMouseEnabled(x=False, y=False)
        self.activity_plot.setMenuEnabled(False)

        self.activity_plot.showGrid(
            x=True,
            y=True,
            alpha=0.16,
        )

        # No `units=` here: pyqtgraph would add SI prefixes (e.g. "kMB/s").
        self.activity_plot.setLabel(
            "left",
            "Transfer speed (MB/s)",
            color="#B8C9E5",
        )

        self.activity_plot.setLabel(
            "bottom",
            "Time (seconds)",
            color="#B8C9E5",
        )

        for axis_name in ("left", "bottom"):
            axis = self.activity_plot.getAxis(axis_name)
            axis.setTextPen(QColor("#A7B8D4"))
            axis.setPen(QColor(130, 180, 240, 65))
            axis.setStyle(tickTextOffset=8)

        self.activity_plot.setXRange(-59, 0)
        self.activity_plot.setLimits(
            xMin=-59,
            xMax=0,
            yMin=0,
        )
        self.activity_plot.hideButtons()

        self.read_curve = self.activity_plot.plot(
            pen=pg.mkPen(READ_COLOR, width=2.8),
            fillLevel=0,
            brush=pg.mkBrush(QColor(56, 198, 255, 38)),
            name="Read",
        )

        self.write_curve = self.activity_plot.plot(
            pen=pg.mkPen(WRITE_COLOR, width=2.8),
            fillLevel=0,
            brush=pg.mkBrush(QColor(181, 108, 255, 34)),
            name="Write",
        )

        panel_layout.addWidget(self.activity_plot)
        layout.addWidget(panel)

    # ------------------------------------------------------------------
    # Cumulative statistics
    # ------------------------------------------------------------------

    def create_statistics_section(self, layout):
        panel = self.create_panel()

        panel_layout = QVBoxLayout(panel)
        panel_layout.setContentsMargins(22, 18, 22, 20)
        panel_layout.setSpacing(14)

        header = QVBoxLayout()
        header.setSpacing(3)

        title = QLabel("Cumulative Disk Statistics")
        title.setStyleSheet(self.section_style())

        description = QLabel("Totals since the system started")
        description.setStyleSheet(self.description_style())

        header.addWidget(title)
        header.addWidget(description)

        panel_layout.addLayout(header)

        grid = QGridLayout()
        grid.setSpacing(12)

        self.stat_labels = {}

        # Top row: read metrics. Bottom row: write metrics.
        statistics = [
            ("TOTAL DATA READ", "read_bytes", READ_COLOR),
            ("READ OPERATIONS", "read_count", READ_COLOR),
            ("READ TIME", "read_time", READ_COLOR),
            ("TOTAL DATA WRITTEN", "write_bytes", WRITE_COLOR),
            ("WRITE OPERATIONS", "write_count", WRITE_COLOR),
            ("WRITE TIME", "write_time", WRITE_COLOR),
        ]

        for index, (title_text, key, accent) in enumerate(statistics):
            tile = QFrame()
            tile.setObjectName("storageStatTile")
            tile.setStyleSheet(tile_style("storageStatTile"))

            tile_layout = QVBoxLayout(tile)
            tile_layout.setContentsMargins(15, 12, 15, 13)
            tile_layout.setSpacing(5)

            name_label = QLabel(
                f'<span style="color:{accent};">●</span>'
                f"&nbsp; {title_text}"
            )
            name_label.setStyleSheet(
                f"color: {MUTED}; font-size: 9px; font-weight: 700;"
                f"letter-spacing: 1px; {LABEL_RESET}"
            )

            value_label = QLabel("--")
            value_label.setStyleSheet(
                f"color: #ffffff; font-size: 17px; font-weight: 600; {LABEL_RESET}"
            )

            tile_layout.addWidget(name_label)
            tile_layout.addWidget(value_label)

            self.stat_labels[key] = value_label

            grid.addWidget(
                tile,
                index // 3,
                index % 3,
            )

        for column in range(3):
            grid.setColumnStretch(column, 1)

        panel_layout.addLayout(grid)
        layout.addWidget(panel)

    # ------------------------------------------------------------------
    # Shared panel styling
    # ------------------------------------------------------------------

    def create_panel(self):
        panel = QFrame()
        panel.setObjectName("storagePanel")
        panel.setStyleSheet(card_style("storagePanel", 20, hover=False))
        return panel

    @staticmethod
    def section_style():
        return """
            color: #ffffff;
            font-size: 17px;
            font-weight: 600;
        """

    @staticmethod
    def description_style():
        return """
            color: #A2B1CC;
            font-size: 12px;
        """

    # ------------------------------------------------------------------
    # Load storage information
    # ------------------------------------------------------------------

    def load_storage_information(self):
        """Load partition and aggregate capacity information."""

        details = get_storage_details()
        partitions = get_storage_partitions()

        self.total_card.update_value(
            format_size(details["total"] * (1024 ** 3)),
            "Combined partition capacity",
        )

        self.used_card.update_value(
            format_size(details["used"] * (1024 ** 3)),
            "Space currently occupied",
        )

        self.free_card.update_value(
            format_size(details["free"] * (1024 ** 3)),
            "Available capacity",
        )

        percent = (
            details["used"] / details["total"] * 100
            if details["total"] > 0
            else 0
        )

        self.utilization_card.update_value(
            f"{percent:.1f}%",
            "Combined utilization",
        )

        self.distribution.set_distribution(
            details["used"],
            details["total"],
        )

        # UI only: refresh the hero card's percentage and status badge.
        self.hero_card.update_status(percent)

        self.distribution_info.setText(
            f'{format_size(details["used"] * (1024 ** 3))} used'
            f'  /  '
            f'{format_size(details["free"] * (1024 ** 3))} free'
        )

        self.update_partition_cards(partitions)

    def update_partition_cards(self, partitions):
        """Refresh the individual partition cards."""

        while self.partition_layout.count():
            item = self.partition_layout.takeAt(0)

            widget = item.widget()

            if widget is not None:
                widget.deleteLater()

        self.partition_count_label.setText(
            f"{len(partitions)} detected"
        )

        if not partitions:
            message = QLabel(
                "No accessible storage partitions detected."
            )

            message.setStyleSheet(
                f"color: {MUTED}; font-size: 12px;"
            )

            self.partition_layout.addWidget(message, 0, 0)
            return

        for index, partition in enumerate(partitions):
            card = PartitionCard()
            card.update_partition(partition)

            self.partition_layout.addWidget(
                card,
                index // 2,
                index % 2,
            )

    # ------------------------------------------------------------------
    # Live disk monitoring
    # ------------------------------------------------------------------

    def load_disk_io(self):
        """Establish the initial disk I/O baseline."""

        self.previous_io = get_disk_io_counters()
        self.previous_time = time.monotonic()

        self.update_statistics(self.previous_io)

    def update_live_data(self):
        """Update live disk activity and cumulative statistics."""

        current_io = get_disk_io_counters()
        current_time = time.monotonic()

        if current_io is None:
            self.read_speed_label.setText("Read: N/A")
            self.write_speed_label.setText("Write: N/A")
            return

        self.update_statistics(current_io)

        if self.previous_io is None:
            self.previous_io = current_io
            self.previous_time = current_time
            return

        elapsed = current_time - self.previous_time

        if elapsed <= 0:
            return

        read_delta = (
            current_io["read_bytes"]
            - self.previous_io["read_bytes"]
        )

        write_delta = (
            current_io["write_bytes"]
            - self.previous_io["write_bytes"]
        )

        # Handle counter resets.
        read_delta = max(read_delta, 0)

        write_delta = max(write_delta, 0)

        read_speed = read_delta / elapsed
        write_speed = write_delta / elapsed

        self.read_speed_label.setText(
            f"Read: {format_speed(read_speed)}"
        )

        self.write_speed_label.setText(
            f"Write: {format_speed(write_speed)}"
        )

        self.io_history.append(
            (read_speed / (1024 ** 2), write_speed / (1024 ** 2))
        )

        self.io_history = self.io_history[-60:]

        # Newest sample at 0, older samples counting back in seconds.
        x_values = list(range(-len(self.io_history) + 1, 1))

        read_values = [
            value[0]
            for value in self.io_history
        ]

        write_values = [
            value[1]
            for value in self.io_history
        ]

        self.read_curve.setData(
            x_values,
            read_values,
        )

        self.write_curve.setData(
            x_values,
            write_values,
        )

        self.previous_io = current_io
        self.previous_time = current_time

    def update_statistics(self, counters):
        """Update cumulative disk I/O statistics."""

        if counters is None:
            for label in self.stat_labels.values():
                label.setText("N/A")

            return

        self.stat_labels["read_bytes"].setText(
            format_size(counters["read_bytes"])
        )

        self.stat_labels["write_bytes"].setText(
            format_size(counters["write_bytes"])
        )

        self.stat_labels["read_count"].setText(
            f'{counters["read_count"]:,}'
        )

        self.stat_labels["write_count"].setText(
            f'{counters["write_count"]:,}'
        )

        self.stat_labels["read_time"].setText(
            f'{counters["read_time"] / 1000:.2f} sec'
        )

        self.stat_labels["write_time"].setText(
            f'{counters["write_time"] / 1000:.2f} sec'
        )