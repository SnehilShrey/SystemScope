import math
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
    QFont,
    QFontMetrics,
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
    QScrollArea,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)
 
READ_COLOR = "#38b6ff"
WRITE_COLOR = "#ff9f43"
 
# ---------------------------------------------------------------------------
# Shared look (IQON-style): near-black cards, blue glow, dotted grid, tick gauges
# ---------------------------------------------------------------------------
TEXT = "#f2f4fa"
MUTED = "#8b93a8"
CARD_BORDER = "rgba(255, 255, 255, 24)"
CARD_BG = (
    "qlineargradient(x1:0, y1:0, x2:1, y2:1,"
    " stop:0 rgba(20, 17, 16, 248), stop:1 rgba(8, 8, 11, 248))"
)
LABEL_RESET = "background: transparent; border: none;"
 
 
def mix_color(start, end, t):
    a = QColor(start)
    b = QColor(end)
    t = max(0.0, min(1.0, t))
 
    return QColor(
        int(a.red() + (b.red() - a.red()) * t),
        int(a.green() + (b.green() - a.green()) * t),
        int(a.blue() + (b.blue() - a.blue()) * t),
    )
 
 
def build_background(width, height, dpr):
    """Deep navy background with blue-violet lighting and flowing top ribbons."""

    pixmap = QPixmap(max(1, int(width * dpr)), max(1, int(height * dpr)))
    pixmap.setDevicePixelRatio(dpr)

    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)

    bounds = QRect(0, 0, width, height)
    painter.fillRect(bounds, QColor("#030817"))

    # Violet illumination across the right side, like the Overview page.
    violet_glow = QRadialGradient(
        QPointF(width * 0.88, height * 0.18),
        max(width, height) * 0.88,
    )
    violet_glow.setColorAt(0.0, QColor(75, 38, 178, 82))
    violet_glow.setColorAt(0.42, QColor(49, 35, 130, 43))
    violet_glow.setColorAt(1.0, QColor(3, 8, 23, 0))
    painter.fillRect(bounds, violet_glow)

    # Cool blue illumination rising from the lower-left.
    blue_glow = QRadialGradient(
        QPointF(width * 0.08, height * 0.92),
        max(width, height) * 0.82,
    )
    blue_glow.setColorAt(0.0, QColor(16, 75, 190, 82))
    blue_glow.setColorAt(0.44, QColor(13, 43, 125, 36))
    blue_glow.setColorAt(1.0, QColor(3, 8, 23, 0))
    painter.fillRect(bounds, blue_glow)

    # Broad, translucent wave band near the top.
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
    painter.fillPath(wave, QColor(50, 42, 150, 24))

    # Fine flowing strip lines. Keep them restrained so content stays readable.
    curve_specs = [
        (
            (0.18, 0.00), (0.34, 0.035), (0.38, 0.17), (0.54, 0.105),
            QColor(95, 103, 255, 54), 1.8,
        ),
        (
            (0.20, 0.055), (0.39, 0.22), (0.58, 0.18), (0.76, 0.045),
            QColor(105, 91, 255, 42), 1.5,
        ),
        (
            (0.33, 0.00), (0.48, 0.11), (0.60, 0.13), (0.78, 0.015),
            QColor(55, 115, 255, 30), 1.2,
        ),
        (
            (-0.04, 0.12), (0.12, 0.29), (0.29, 0.28), (0.46, 0.19),
            QColor(42, 104, 230, 24), 1.1,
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
                border: 1px solid rgba(255, 255, 255, 50);
            }}
        """
 
    return style
 
 
def icon_style(color, size=44, radius=12, font_size=18):
    return f"""
        background-color: rgba(255, 255, 255, 14);
        color: {color};
        border: 1px solid rgba(255, 255, 255, 22);
        border-radius: {radius}px;
        font-size: {font_size}px;
        font-weight: bold;
    """
 
 
def icon_tile(glyph, color, size=44, radius=12, font_size=18):
    label = QLabel(glyph)
    label.setAlignment(Qt.AlignmentFlag.AlignCenter)
    label.setFixedSize(size, size)
    label.setStyleSheet(icon_style(color, size, radius, font_size))
 
    return label
 
 
def pill_style(color=TEXT, rgb="255, 255, 255", size=11):
    return f"""
        color: {color};
        font-size: {size}px;
        font-weight: 700;
        padding: 5px 14px;
        background-color: rgba({rgb}, 16);
        border: 1px solid rgba({rgb}, 60);
        border-radius: 11px;
    """
 
 
class TickGauge(QWidget):
    """Radial tick-mark gauge with a soft glow, like the reference UI."""
 
    TICKS = 48
 
    def __init__(self, caption="", unit="%", colors=("#1550ff", "#3fb8ff")):
        super().__init__()
 
        self.value = 0.0
        self.text = "--"
        self.caption = caption
        self.unit = unit
        self.colors = colors
 
        self.setMinimumSize(210, 190)
        self.setSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Expanding,
        )
 
    def set_colors(self, start, end):
        self.colors = (start, end)
 
    def set_gauge(self, value, text=None, caption=None, unit=None):
        self.value = max(0.0, min(100.0, float(value)))
 
        if text is not None:
            self.text = text
 
        if caption is not None:
            self.caption = caption
 
        if unit is not None:
            self.unit = unit
 
        self.update()
 
    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
 
        width = self.width()
        height = self.height()
        size = min(width, height)
 
        cx = width / 2
        cy = height / 2
 
        outer = size / 2 - 8
        inner = outer * 0.80
 
        start_color = QColor(self.colors[0])
        end_color = QColor(self.colors[1])
 
        # Glow rising from the bottom
        glow = QRadialGradient(
            QPointF(cx, cy + outer * 0.75), outer * 0.95
        )
        glow_start = QColor(start_color)
        glow_start.setAlpha(120)
        glow_end = QColor(start_color)
        glow_end.setAlpha(0)
        glow.setColorAt(0, glow_start)
        glow.setColorAt(1, glow_end)
        painter.fillRect(self.rect(), glow)
 
        ticks = self.TICKS
 
        if self.value <= 0:
            active_count = 0
        else:
            active_count = min(
                ticks,
                max(1, math.ceil(self.value / 100 * ticks - 1e-6)),
            )
 
        start_angle = 225
        sweep = 270
 
        for index in range(ticks):
            fraction = index / (ticks - 1)
            angle = math.radians(start_angle - sweep * fraction)
 
            cos_a = math.cos(angle)
            sin_a = math.sin(angle)
 
            if index < active_count:
                pen = QPen(mix_color(start_color, end_color, fraction), 3.4)
                tick_inner = inner - 4
            else:
                pen = QPen(QColor(255, 255, 255, 40), 2.4)
                tick_inner = inner
 
            pen.setCapStyle(Qt.PenCapStyle.RoundCap)
            painter.setPen(pen)
 
            painter.drawLine(
                QPointF(cx + tick_inner * cos_a, cy - tick_inner * sin_a),
                QPointF(cx + outer * cos_a, cy - outer * sin_a),
            )
 
        # Centre value
        value_font = QFont()
        value_font.setPixelSize(max(20, int(size * 0.25)))
        value_font.setWeight(QFont.Weight.DemiBold)
 
        unit_font = QFont()
        unit_font.setPixelSize(max(11, int(size * 0.09)))
 
        value_metrics = QFontMetrics(value_font)
        unit_metrics = QFontMetrics(unit_font)
 
        text_width = value_metrics.horizontalAdvance(self.text)
        unit_width = (
            unit_metrics.horizontalAdvance(self.unit) + 4
            if self.unit
            else 0
        )
 
        x0 = cx - (text_width + unit_width) / 2
        baseline = cy + value_metrics.ascent() * 0.38
 
        painter.setFont(value_font)
        painter.setPen(QColor("#ffffff"))
        painter.drawText(QPointF(x0, baseline), self.text)
 
        if self.unit:
            painter.setFont(unit_font)
            painter.setPen(QColor("#a9b3cc"))
            painter.drawText(
                QPointF(
                    x0 + text_width + 4,
                    baseline - value_metrics.ascent() * 0.45,
                ),
                self.unit,
            )
 
        caption_font = QFont()
        caption_font.setPixelSize(max(11, int(size * 0.075)))
        painter.setFont(caption_font)
        painter.setPen(QColor("#a9b3cc"))
        painter.drawText(
            QRectF(0, baseline + 6, width, 44),
            Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop,
            self.caption,
        )
 
        painter.end()
 
 
class TickBar(QWidget):
    """Horizontal tick-mark progress bar."""
 
    def __init__(self, height=16):
        super().__init__()
 
        self._value = 0
        self.colors = ("#1550ff", "#3fb8ff")
 
        self.setFixedHeight(height)
        self.setSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Fixed,
        )
 
    def setValue(self, value):
        self._value = max(0, min(100, value))
        self.update()
 
    def value(self):
        return self._value
 
    def set_colors(self, start, end):
        self.colors = (start, end)
        self.update()
 
    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
 
        width = self.width()
        height = self.height()
 
        count = max(10, width // 7)
        gap = width / count
 
        active = (
            math.ceil(self._value / 100 * count - 1e-6)
            if self._value > 0
            else 0
        )
 
        for index in range(count):
            x = gap * index + gap / 2
 
            if index < active:
                pen = QPen(
                    mix_color(
                        self.colors[0],
                        self.colors[1],
                        index / max(1, count - 1),
                    ),
                    2.6,
                )
            else:
                pen = QPen(QColor(255, 255, 255, 36), 2.2)
 
            pen.setCapStyle(Qt.PenCapStyle.RoundCap)
            painter.setPen(pen)
            painter.drawLine(QPointF(x, 2), QPointF(x, height - 2))
 
        painter.end()
 
 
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
        return "#e43a62", "#ff7d26"
 
    if percent >= 75:
        return "#ff7d26", "#F3C969"
 
    return "#1550ff", "#3fb8ff"
 
 
class StorageDistribution(TickGauge):
    """Combined used-space gauge."""
 
    def __init__(self):
        super().__init__(caption="Used")
 
        self.used_percent = 0
 
    def set_distribution(self, used, total):
        if total > 0:
            self.used_percent = max(
                0,
                min(100, (used / total) * 100),
            )
        else:
            self.used_percent = 0
 
        start, end = usage_colors(self.used_percent)
        self.set_colors(start, end)
 
        self.set_gauge(
            self.used_percent,
            f"{self.used_percent:.0f}",
        )
 
 
class StorageStatCard(QFrame):
    """Compact storage summary card."""
 
    def __init__(self, title, accent, glyph="▣"):
        super().__init__()
 
        self.setObjectName("storageStatCard")
        self.setMinimumHeight(110)
 
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(6)
 
        top = QHBoxLayout()
        top.setSpacing(10)
 
        self.title_label = QLabel(title)
        self.title_label.setStyleSheet(
            f"color: {MUTED}; font-size: 11px; font-weight: 700;"
            f"letter-spacing: 1px; {LABEL_RESET}"
        )
 
        top.addWidget(icon_tile(glyph, accent, 32, 9, 14))
        top.addWidget(self.title_label)
        top.addStretch()
 
        self.value_label = QLabel("--")
        self.value_label.setStyleSheet(
            f"color: #ffffff; font-size: 25px; font-weight: 600; {LABEL_RESET}"
        )
 
        self.subtitle_label = QLabel("")
        self.subtitle_label.setStyleSheet(
            f"color: {MUTED}; font-size: 11px; {LABEL_RESET}"
        )
 
        layout.addLayout(top)
        layout.addWidget(self.value_label)
        layout.addWidget(self.subtitle_label)
 
        self.setStyleSheet(card_style("storageStatCard", 16))
 
    def update_value(self, value, subtitle=""):
        self.value_label.setText(value)
        self.subtitle_label.setText(subtitle)
 
 
class PartitionCard(QFrame):
    """Display information about one storage partition."""
 
    def __init__(self):
        super().__init__()
 
        self.setObjectName("partitionCard")
 
        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 16, 18, 16)
        layout.setSpacing(14)
 
        header = QHBoxLayout()
        header.setSpacing(12)
 
        self.icon_label = QLabel("▣")
        self.icon_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.icon_label.setFixedSize(42, 42)
 
        names = QVBoxLayout()
        names.setSpacing(5)
 
        self.device_label = QLabel("--")
        self.device_label.setStyleSheet(
            f"color: {TEXT}; font-size: 15px; font-weight: 600; {LABEL_RESET}"
        )
 
        meta = QHBoxLayout()
        meta.setSpacing(8)
 
        self.mount_label = QLabel("--")
        self.mount_label.setStyleSheet(
            f"color: {MUTED}; font-size: 11px; {LABEL_RESET}"
        )
 
        self.filesystem_label = QLabel("--")
        self.filesystem_label.setStyleSheet("""
            color: #c9d1e6;
            font-size: 10px;
            font-weight: 700;
            padding: 1px 9px;
            background-color: rgba(255, 255, 255, 14);
            border: 1px solid rgba(255, 255, 255, 30);
            border-radius: 8px;
        """)
 
        meta.addWidget(self.mount_label)
        meta.addWidget(self.filesystem_label)
        meta.addStretch()
 
        names.addWidget(self.device_label)
        names.addLayout(meta)
 
        self.percent_label = QLabel("--")
        self.percent_label.setAlignment(Qt.AlignmentFlag.AlignRight)
 
        header.addWidget(self.icon_label)
        header.addLayout(names)
        header.addStretch()
        header.addWidget(self.percent_label)
 
        self.progress = TickBar(16)
 
        capacity = QHBoxLayout()
        capacity.setSpacing(10)
 
        self.used_value = self.create_capacity_column(capacity, "USED")
        self.free_value = self.create_capacity_column(capacity, "FREE")
        self.total_value = self.create_capacity_column(capacity, "TOTAL")
 
        layout.addLayout(header)
        layout.addWidget(self.progress)
        layout.addLayout(capacity)
 
        self.apply_accent(0)
        self.setStyleSheet(card_style("partitionCard", 18))
 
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
            f"color: {TEXT}; font-size: 12px; font-weight: 600; {LABEL_RESET}"
        )
 
        column.addWidget(name)
        column.addWidget(value)
        parent_layout.addLayout(column, 1)
 
        return value
 
    def apply_accent(self, percent):
        """Colour the icon, percentage and tick bar by usage level."""
 
        start, end = usage_colors(percent)
 
        self.icon_label.setStyleSheet(icon_style(end, 42, 12, 17))
 
        self.percent_label.setStyleSheet(
            f"color: {end}; font-size: 18px; font-weight: 700; {LABEL_RESET}"
        )
 
        self.progress.set_colors(start, end)
 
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
 
    def setup_ui(self):
        root_layout = QVBoxLayout(self)
        root_layout.setContentsMargins(0, 0, 0, 0)
 
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setStyleSheet("""
            QScrollArea { background: transparent; border: none; }
            QScrollBar:vertical {
                background: transparent;
                width: 8px;
                margin: 2px;
            }
            QScrollBar::handle:vertical {
                background: rgba(255, 255, 255, 40);
                border-radius: 4px;
                min-height: 30px;
            }
            QScrollBar::handle:vertical:hover {
                background: rgba(255, 255, 255, 80);
            }
            QScrollBar::add-line:vertical,
            QScrollBar::sub-line:vertical { height: 0; }
            QScrollBar::add-page:vertical,
            QScrollBar::sub-page:vertical { background: transparent; }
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
            QWidget#storageContent { background: transparent; }
            QLabel { background: transparent; border: none; }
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
            pill_style("#38d9a9", "56, 217, 169", 12)
        )
 
        row.addLayout(titles)
        row.addStretch()
        row.addWidget(
            live_badge,
            0,
            Qt.AlignmentFlag.AlignTop,
        )
 
        layout.addLayout(row)
 
    def create_summary(self, layout):
        """Hero gauge card beside the four summary cards."""
 
        hero = QFrame()
        hero.setObjectName("heroCard")
        hero.setStyleSheet(card_style("heroCard", 22, hover=False))
        hero.setMinimumHeight(260)
 
        hero_layout = QHBoxLayout(hero)
        hero_layout.setContentsMargins(26, 24, 14, 18)
        hero_layout.setSpacing(10)
 
        left = QVBoxLayout()
        left.setSpacing(6)
 
        left.addWidget(
            icon_tile("▣", "#38b6ff"),
            0,
            Qt.AlignmentFlag.AlignLeft,
        )
        left.addSpacing(10)
 
        hero_title = QLabel("Storage")
        hero_title.setStyleSheet(
            f"color: #ffffff; font-size: 28px; font-weight: 500; {LABEL_RESET}"
        )
        left.addWidget(hero_title)
 
        self.distribution_info = QLabel("--")
        self.distribution_info.setWordWrap(True)
        self.distribution_info.setStyleSheet(
            f"color: {MUTED}; font-size: 12px; {LABEL_RESET}"
        )
        left.addWidget(self.distribution_info)
 
        left.addStretch()
 
        chip = QLabel("All drives combined")
        chip.setStyleSheet(pill_style())
        left.addWidget(chip, 0, Qt.AlignmentFlag.AlignLeft)
 
        hero_layout.addLayout(left, 2)
 
        self.distribution = StorageDistribution()
        hero_layout.addWidget(self.distribution, 3)
 
        cards_layout = QGridLayout()
        cards_layout.setSpacing(14)
 
        self.total_card = StorageStatCard(
            "TOTAL CAPACITY",
            "#38b6ff",
            "▥",
        )
 
        self.used_card = StorageStatCard(
            "USED SPACE",
            "#A855F7",
            "▦",
        )
 
        self.free_card = StorageStatCard(
            "FREE SPACE",
            "#22C55E",
            "▣",
        )
 
        self.utilization_card = StorageStatCard(
            "UTILIZATION",
            "#ff9f43",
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
        row.addWidget(hero, 5)
        row.addLayout(cards_layout, 4)
 
        layout.addLayout(row)
 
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
        """Kept for compatibility: the gauge now lives in the summary."""
 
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
 
        description = QLabel("Transfer speed over the last 60 seconds")
        description.setStyleSheet(self.description_style())
 
        titles.addWidget(title)
        titles.addWidget(description)
 
        self.read_speed_label = QLabel("Read: --")
        self.read_speed_label.setStyleSheet(
            pill_style(READ_COLOR, "56, 182, 255", 12)
        )
 
        self.write_speed_label = QLabel("Write: --")
        self.write_speed_label.setStyleSheet(
            pill_style(WRITE_COLOR, "255, 159, 67", 12)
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
        self.activity_plot.setMinimumHeight(240)
 
        self.activity_plot.setMouseEnabled(
            x=False,
            y=False,
        )
 
        self.activity_plot.setMenuEnabled(False)
 
        self.activity_plot.showGrid(
            x=True,
            y=True,
            alpha=0.12,
        )
 
        # No `units=` here: pyqtgraph would add SI prefixes (e.g. "kMB/s").
        self.activity_plot.setLabel(
            "left",
            "Transfer speed (MB/s)",
            color="#a9b3cc",
        )
 
        self.activity_plot.setLabel(
            "bottom",
            "Time (seconds)",
            color="#a9b3cc",
        )
 
        for axis_name in ("left", "bottom"):
            axis = self.activity_plot.getAxis(axis_name)
            axis.setTextPen(QColor("#8b93a8"))
            axis.setPen(QColor(255, 255, 255, 40))
            axis.setStyle(tickTextOffset=8)
 
        self.activity_plot.setXRange(-59, 0)
        self.activity_plot.setLimits(yMin=0)
        self.activity_plot.hideButtons()
 
        self.read_curve = self.activity_plot.plot(
            pen=pg.mkPen(READ_COLOR, width=2.5),
            fillLevel=0,
            brush=pg.mkBrush(QColor(56, 182, 255, 44)),
            name="Read",
        )
 
        self.write_curve = self.activity_plot.plot(
            pen=pg.mkPen(WRITE_COLOR, width=2.5),
            fillLevel=0,
            brush=pg.mkBrush(QColor(255, 159, 67, 36)),
            name="Write",
        )
 
        panel_layout.addWidget(self.activity_plot)
 
        layout.addWidget(panel)
 
    def create_statistics_section(self, layout):
        panel = self.create_panel()
 
        panel_layout = QVBoxLayout(panel)
        panel_layout.setContentsMargins(22, 18, 22, 20)
        panel_layout.setSpacing(14)
 
        title = QLabel("Cumulative Disk Statistics")
        title.setStyleSheet(self.section_style())
 
        description = QLabel("Totals since the system started")
        description.setStyleSheet(self.description_style())
 
        header = QVBoxLayout()
        header.setSpacing(3)
        header.addWidget(title)
        header.addWidget(description)
 
        panel_layout.addLayout(header)
 
        grid = QGridLayout()
        grid.setSpacing(12)
 
        self.stat_labels = {}
 
        # Top row: read metrics. Bottom row: write metrics.
        statistics = [
            ("Total Data Read", "read_bytes", READ_COLOR),
            ("Read Operations", "read_count", READ_COLOR),
            ("Read Time", "read_time", READ_COLOR),
            ("Total Data Written", "write_bytes", WRITE_COLOR),
            ("Write Operations", "write_count", WRITE_COLOR),
            ("Write Time", "write_time", WRITE_COLOR),
        ]
 
        for index, (title_text, key, accent) in enumerate(statistics):
            stat_widget = QFrame()
            stat_widget.setObjectName("statTile")
            stat_widget.setStyleSheet("""
                QFrame#statTile {
                    background-color: rgba(255, 255, 255, 9);
                    border: 1px solid rgba(255, 255, 255, 20);
                    border-radius: 14px;
                }
            """)
 
            stat_layout = QVBoxLayout(stat_widget)
            stat_layout.setContentsMargins(16, 13, 16, 14)
            stat_layout.setSpacing(4)
 
            name_label = QLabel(
                f'<span style="color:{accent};">●</span>'
                f"&nbsp; {title_text.upper()}"
            )
            name_label.setStyleSheet(
                f"color: {MUTED}; font-size: 9px; font-weight: 700;"
                f"letter-spacing: 1px; {LABEL_RESET}"
            )
 
            value_label = QLabel("--")
            value_label.setStyleSheet(
                f"color: #ffffff; font-size: 18px; font-weight: 600; {LABEL_RESET}"
            )
 
            stat_layout.addWidget(name_label)
            stat_layout.addWidget(value_label)
 
            self.stat_labels[key] = value_label
 
            grid.addWidget(
                stat_widget,
                index // 3,
                index % 3,
            )
 
        for column in range(3):
            grid.setColumnStretch(column, 1)
 
        panel_layout.addLayout(grid)
 
        layout.addWidget(panel)
 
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
            color: #8b93a8;
            font-size: 12px;
        """
 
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
                "color: #91A7BD; font-size: 12px;"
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
 