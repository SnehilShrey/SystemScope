import time

import pyqtgraph as pg
from core.system import (
    get_network_default_gateway,
    get_network_dns_servers,
    get_network_interface_counters,
    get_network_interfaces,
)
from PySide6.QtCore import QPointF, QRect, Qt, QTimer
from PySide6.QtGui import (
    QColor,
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
    QVBoxLayout,
    QWidget,
)

# ---------------------------------------------------------------------------
# Network colours and shared styling
# ---------------------------------------------------------------------------

DOWNLOAD_COLOR = "#38C6FF"
UPLOAD_COLOR = "#B56CFF"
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


def format_bytes(value):
    if value is None:
        return "N/A"

    units = ["B", "KB", "MB", "GB", "TB"]
    size = float(value)

    for unit in units:
        if size < 1024 or unit == "TB":
            return f"{size:.2f} {unit}"
        size /= 1024

    return f"{size:.2f} TB"


def format_speed(value):
    if value is None:
        return "N/A"

    units = ["B/s", "KB/s", "MB/s", "GB/s"]
    speed = float(value)

    for unit in units:
        if speed < 1024 or unit == "GB/s":
            return f"{speed:.2f} {unit}"
        speed /= 1024

    return f"{speed:.2f} GB/s"


def format_packets(value):
    return f"{value:,}" if value is not None else "N/A"


def format_interface_speed(value):
    if value is None or value <= 0:
        return "Not reported"
    return f"{value:,} Mbps"


def get_interface_ip(interface, version=4):
    key = "ipv4" if version == 4 else "ipv6"
    addresses = interface.get(key, [])

    if addresses:
        return addresses[0].get("address", "Unavailable")

    return "Unavailable"


def get_active_interface(interfaces):
    candidates = [
        interface
        for interface in interfaces
        if interface.get("is_up")
        and interface.get("type") != "Loopback"
        and interface.get("ipv4")
    ]

    if not candidates:
        return None

    candidates.sort(
        key=lambda interface: (
            interface.get("type") not in ("Wi-Fi", "Ethernet"),
            interface.get("type") != "Wi-Fi",
        )
    )

    return candidates[0]


# ---------------------------------------------------------------------------
# Summary card
# ---------------------------------------------------------------------------

class NetworkStatCard(QFrame):

    def __init__(self, title, accent, glyph):
        super().__init__()

        self.setObjectName("networkStatCard")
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

        self.setStyleSheet(card_style("networkStatCard", 16))

    def update_value(self, value, subtitle=""):
        self.value_label.setText(value)
        self.subtitle_label.setText(subtitle)


# ---------------------------------------------------------------------------
# Connection overview card
# ---------------------------------------------------------------------------

class ConnectionCard(QFrame):

    def __init__(self):
        super().__init__()

        self.setObjectName("connectionCard")
        self.setMinimumHeight(225)
        self.setStyleSheet(card_style("connectionCard", 22, hover=False))

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 22, 24, 20)
        layout.setSpacing(12)

        header = QHBoxLayout()

        self.icon = icon_tile("⌁", DOWNLOAD_COLOR, 48, 13, 22)

        title_layout = QVBoxLayout()
        title_layout.setSpacing(3)

        title = QLabel("Network Connection")
        title.setStyleSheet(
            f"color: {TEXT}; font-size: 19px; font-weight: 600; {LABEL_RESET}"
        )

        self.interface_name = QLabel("Detecting interface...")
        self.interface_name.setStyleSheet(
            f"color: {MUTED}; font-size: 11px; {LABEL_RESET}"
        )

        title_layout.addWidget(title)
        title_layout.addWidget(self.interface_name)

        self.status_badge = QLabel("●  Checking")
        self.status_badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.status_badge.setStyleSheet(
            pill_style("#f3c969", "243, 201, 105", 11)
        )

        header.addWidget(self.icon)
        header.addLayout(title_layout)
        header.addStretch()
        header.addWidget(self.status_badge, 0, Qt.AlignmentFlag.AlignTop)

        layout.addLayout(header)

        self.connection_type = QLabel("--")
        self.connection_type.setStyleSheet(
            f"color: #ffffff; font-size: 27px; font-weight: 500; {LABEL_RESET}"
        )

        self.ip_address = QLabel("IP address: --")
        self.ip_address.setStyleSheet(
            f"color: {MUTED}; font-size: 12px; {LABEL_RESET}"
        )

        layout.addWidget(self.connection_type)
        layout.addWidget(self.ip_address)

        separator = QFrame()
        separator.setFrameShape(QFrame.Shape.HLine)
        separator.setStyleSheet(
            "background: rgba(130, 190, 255, 45); border: none; max-height: 1px;"
        )

        layout.addWidget(separator)

        details = QGridLayout()
        details.setHorizontalSpacing(18)
        details.setVerticalSpacing(8)

        self.mac_value = self.add_detail(details, "MAC ADDRESS", 0, 0)
        self.mtu_value = self.add_detail(details, "MTU", 0, 1)
        self.link_value = self.add_detail(details, "LINK SPEED", 1, 0)
        self.ipv6_value = self.add_detail(details, "IPv6 ADDRESS", 1, 1)

        layout.addLayout(details)

    @staticmethod
    def add_detail(grid, title, row, column):
        container = QVBoxLayout()
        container.setSpacing(2)

        name = QLabel(title)
        name.setStyleSheet(
            f"color: {MUTED}; font-size: 9px; font-weight: 700;"
            f"letter-spacing: 1px; {LABEL_RESET}"
        )

        value = QLabel("--")
        value.setTextInteractionFlags(
            Qt.TextInteractionFlag.TextSelectableByMouse
        )
        value.setStyleSheet(
            f"color: {TEXT}; font-size: 11px; font-weight: 600; {LABEL_RESET}"
        )

        container.addWidget(name)
        container.addWidget(value)

        grid.addLayout(container, row, column)
        return value

    def update_connection(self, interface):
        if interface is None:
            self.interface_name.setText(
                "No active network interface detected"
            )
            self.connection_type.setText("Disconnected")
            self.ip_address.setText("IP address: Unavailable")

            self.status_badge.setText("●  Offline")
            self.status_badge.setStyleSheet(
                pill_style(OFFLINE_COLOR, "255, 125, 92", 11)
            )

            self.mac_value.setText("N/A")
            self.mtu_value.setText("N/A")
            self.link_value.setText("N/A")
            self.ipv6_value.setText("N/A")
            return

        self.interface_name.setText(interface.get("name", "Unknown"))
        self.connection_type.setText(interface.get("type", "Other"))

        ipv4 = get_interface_ip(interface, 4)
        ipv6 = get_interface_ip(interface, 6)

        self.ip_address.setText(f"IPv4 address: {ipv4}")

        self.status_badge.setText("●  Connected")
        self.status_badge.setStyleSheet(
            pill_style(ONLINE_COLOR, "56, 217, 169", 11)
        )

        self.mac_value.setText(interface.get("mac") or "Unavailable")
        self.mtu_value.setText(str(interface.get("mtu") or "N/A"))
        self.link_value.setText(
            format_interface_speed(interface.get("speed"))
        )
        self.ipv6_value.setText(ipv6)


# ---------------------------------------------------------------------------
# Network interface cards
# ---------------------------------------------------------------------------

class InterfaceCard(QFrame):

    def __init__(self):
        super().__init__()

        self.setObjectName("interfaceCard")
        self.setMinimumHeight(190)
        self.setStyleSheet(card_style("interfaceCard", 18))

        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 16, 18, 16)
        layout.setSpacing(11)

        header = QHBoxLayout()
        header.setSpacing(10)

        self.icon = QLabel("⌁")
        self.icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.icon.setFixedSize(40, 40)

        names = QVBoxLayout()
        names.setSpacing(4)

        self.name_label = QLabel("--")
        self.name_label.setStyleSheet(
            f"color: {TEXT}; font-size: 15px; font-weight: 600; {LABEL_RESET}"
        )

        self.type_label = QLabel("--")
        self.type_label.setStyleSheet(
            f"color: {MUTED}; font-size: 10px; {LABEL_RESET}"
        )

        names.addWidget(self.name_label)
        names.addWidget(self.type_label)

        self.status_label = QLabel("--")
        self.status_label.setAlignment(Qt.AlignmentFlag.AlignCenter)

        header.addWidget(self.icon)
        header.addLayout(names)
        header.addStretch()
        header.addWidget(self.status_label, 0, Qt.AlignmentFlag.AlignTop)

        layout.addLayout(header)

        self.ipv4_label = self.add_info(layout, "IPv4")
        self.ipv6_label = self.add_info(layout, "IPv6")
        self.mac_label = self.add_info(layout, "MAC")
        self.speed_label = self.add_info(layout, "LINK")

    @staticmethod
    def add_info(layout, title):
        row = QHBoxLayout()
        row.setSpacing(8)

        name = QLabel(title)
        name.setFixedWidth(42)
        name.setStyleSheet(
            f"color: {MUTED}; font-size: 10px; font-weight: 700; {LABEL_RESET}"
        )

        value = QLabel("--")
        value.setTextInteractionFlags(
            Qt.TextInteractionFlag.TextSelectableByMouse
        )
        value.setWordWrap(True)
        value.setStyleSheet(
            f"color: {TEXT}; font-size: 10px; {LABEL_RESET}"
        )

        row.addWidget(name)
        row.addWidget(value, 1)

        layout.addLayout(row)
        return value

    def update_interface(self, interface):
        name = interface.get("name", "Unknown")
        interface_type = interface.get("type", "Other")
        is_up = interface.get("is_up", False)

        self.name_label.setText(name)
        self.type_label.setText(interface_type)

        if is_up:
            self.status_label.setText("●  UP")
            self.status_label.setStyleSheet(
                pill_style(ONLINE_COLOR, "56, 217, 169", 9)
            )
        else:
            self.status_label.setText("●  DOWN")
            self.status_label.setStyleSheet(
                pill_style(OFFLINE_COLOR, "255, 125, 92", 9)
            )

        if interface_type == "Wi-Fi":
            accent = DOWNLOAD_COLOR
            glyph = "⌁"
        elif interface_type == "Ethernet":
            accent = UPLOAD_COLOR
            glyph = "⇄"
        elif interface_type == "Loopback":
            accent = "#F3C969"
            glyph = "↻"
        else:
            accent = MUTED
            glyph = "▤"

        self.icon.setText(glyph)
        self.icon.setStyleSheet(icon_style(accent, 11, 18))

        self.ipv4_label.setText(get_interface_ip(interface, 4))
        self.ipv6_label.setText(get_interface_ip(interface, 6))
        self.mac_label.setText(interface.get("mac") or "Unavailable")
        self.speed_label.setText(
            f'{format_interface_speed(interface.get("speed"))}'
            f'  •  MTU {interface.get("mtu") or "N/A"}'
        )


# ---------------------------------------------------------------------------
# Network page
# ---------------------------------------------------------------------------

class NetworkPage(QWidget):
    """Live network monitoring dashboard."""

    def __init__(self):
        super().__init__()

        self._bg_cache = None
        self._bg_key = None

        self.interfaces = []
        self.active_interface = None

        self.previous_counters = None
        self.previous_time = time.monotonic()

        self.traffic_history = []

        self.setup_ui()
        self.load_network_information()
        self.load_initial_counters()

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update_live_data)
        self.timer.start(1000)

        self.info_timer = QTimer(self)
        self.info_timer.timeout.connect(self.load_network_information)
        self.info_timer.start(10000)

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
        self.content_widget.setObjectName("networkContent")

        content = QVBoxLayout(self.content_widget)
        content.setContentsMargins(34, 28, 34, 34)
        content.setSpacing(22)

        scroll.setWidget(self.content_widget)
        root_layout.addWidget(scroll)

        self.create_header(content)
        self.create_connection_section(content)
        self.create_traffic_section(content)
        self.create_interfaces_section(content)
        self.create_statistics_section(content)
        self.create_configuration_section(content)

        self.setStyleSheet("""
            QWidget#networkContent {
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

        title = QLabel("Network")
        title.setStyleSheet("""
            color: #ffffff;
            font-size: 38px;
            font-weight: 500;
        """)

        subtitle = QLabel(
            "Monitor network connections, traffic and adapter activity"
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
    # Connection overview
    # ------------------------------------------------------------------

    def create_connection_section(self, layout):
        self.connection_card = ConnectionCard()

        cards_layout = QGridLayout()
        cards_layout.setSpacing(12)

        self.download_card = NetworkStatCard(
            "DOWNLOAD",
            DOWNLOAD_COLOR,
            "↓",
        )

        self.upload_card = NetworkStatCard(
            "UPLOAD",
            UPLOAD_COLOR,
            "↑",
        )

        self.interface_card = NetworkStatCard(
            "INTERFACE",
            "#F3C969",
            "⌁",
        )

        self.latency_card = NetworkStatCard(
            "GATEWAY",
            ONLINE_COLOR,
            "◎",
        )

        cards = [
            self.download_card,
            self.upload_card,
            self.interface_card,
            self.latency_card,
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

        row.addWidget(self.connection_card, 5)
        row.addLayout(cards_layout, 4)

        layout.addLayout(row)

    # ------------------------------------------------------------------
    # Live traffic graph
    # ------------------------------------------------------------------

    def create_traffic_section(self, layout):
        panel = self.create_panel()

        panel_layout = QVBoxLayout(panel)
        panel_layout.setContentsMargins(22, 18, 22, 18)
        panel_layout.setSpacing(12)

        header = QHBoxLayout()
        header.setSpacing(10)

        titles = QVBoxLayout()
        titles.setSpacing(3)

        title = QLabel("Live Network Traffic")
        title.setStyleSheet(self.section_style())

        description = QLabel(
            "Download and upload throughput over the last 60 seconds"
        )
        description.setStyleSheet(self.description_style())

        titles.addWidget(title)
        titles.addWidget(description)

        self.download_speed_label = QLabel("↓  Download: --")
        self.download_speed_label.setStyleSheet(
            pill_style(DOWNLOAD_COLOR, "56, 198, 255", 11)
        )

        self.upload_speed_label = QLabel("↑  Upload: --")
        self.upload_speed_label.setStyleSheet(
            pill_style(UPLOAD_COLOR, "181, 108, 255", 11)
        )

        header.addLayout(titles)
        header.addStretch()
        header.addWidget(self.download_speed_label)
        header.addWidget(self.upload_speed_label)

        panel_layout.addLayout(header)

        self.traffic_plot = pg.PlotWidget()
        self.traffic_plot.setBackground(None)
        self.traffic_plot.setFrameShape(QFrame.Shape.NoFrame)
        self.traffic_plot.setStyleSheet(
            "background: transparent; border: none;"
        )
        self.traffic_plot.setMinimumHeight(260)

        self.traffic_plot.setMouseEnabled(x=False, y=False)
        self.traffic_plot.setMenuEnabled(False)

        self.traffic_plot.showGrid(
            x=True,
            y=True,
            alpha=0.16,
        )

        self.traffic_plot.setLabel(
            "left",
            "Transfer speed (MB/s)",
            color="#B8C9E5",
        )

        self.traffic_plot.setLabel(
            "bottom",
            "Time (seconds)",
            color="#B8C9E5",
        )

        for axis_name in ("left", "bottom"):
            axis = self.traffic_plot.getAxis(axis_name)
            axis.setTextPen(QColor("#A7B8D4"))
            axis.setPen(QColor(130, 180, 240, 65))
            axis.setStyle(tickTextOffset=8)

        self.traffic_plot.setXRange(-59, 0)
        self.traffic_plot.setLimits(
            xMin=-59,
            xMax=0,
            yMin=0,
        )
        self.traffic_plot.hideButtons()

        self.download_curve = self.traffic_plot.plot(
            pen=pg.mkPen(DOWNLOAD_COLOR, width=2.8),
            fillLevel=0,
            brush=pg.mkBrush(QColor(56, 198, 255, 38)),
            name="Download",
        )

        self.upload_curve = self.traffic_plot.plot(
            pen=pg.mkPen(UPLOAD_COLOR, width=2.8),
            fillLevel=0,
            brush=pg.mkBrush(QColor(181, 108, 255, 34)),
            name="Upload",
        )

        panel_layout.addWidget(self.traffic_plot)
        layout.addWidget(panel)

    # ------------------------------------------------------------------
    # Network interfaces
    # ------------------------------------------------------------------

    def create_interfaces_section(self, layout):
        header = QHBoxLayout()

        titles = QVBoxLayout()
        titles.setSpacing(3)

        title = QLabel("Network Interfaces")
        title.setStyleSheet(self.section_style())

        description = QLabel(
            "Detected network adapters and their connection details"
        )
        description.setStyleSheet(self.description_style())

        titles.addWidget(title)
        titles.addWidget(description)

        self.interface_count_label = QLabel("0 detected")
        self.interface_count_label.setStyleSheet(pill_style())

        header.addLayout(titles)
        header.addStretch()
        header.addWidget(
            self.interface_count_label,
            0,
            Qt.AlignmentFlag.AlignVCenter,
        )

        layout.addLayout(header)

        self.interface_layout = QGridLayout()
        self.interface_layout.setSpacing(14)
        self.interface_layout.setColumnStretch(0, 1)
        self.interface_layout.setColumnStretch(1, 1)

        layout.addLayout(self.interface_layout)

    # ------------------------------------------------------------------
    # Traffic statistics
    # ------------------------------------------------------------------

    def create_statistics_section(self, layout):
        panel = self.create_panel()

        panel_layout = QVBoxLayout(panel)
        panel_layout.setContentsMargins(22, 18, 22, 20)
        panel_layout.setSpacing(14)

        header = QVBoxLayout()
        header.setSpacing(3)

        title = QLabel("Traffic Statistics")
        title.setStyleSheet(self.section_style())

        description = QLabel(
            "Cumulative counters for the selected active interface"
        )
        description.setStyleSheet(self.description_style())

        header.addWidget(title)
        header.addWidget(description)

        panel_layout.addLayout(header)

        grid = QGridLayout()
        grid.setSpacing(12)

        self.stat_labels = {}

        statistics = [
            ("DATA RECEIVED", "bytes_recv", DOWNLOAD_COLOR),
            ("DATA SENT", "bytes_sent", UPLOAD_COLOR),
            ("PACKETS RECEIVED", "packets_recv", DOWNLOAD_COLOR),
            ("PACKETS SENT", "packets_sent", UPLOAD_COLOR),
            ("RECEIVE ERRORS", "errin", "#FFAD65"),
            ("SEND ERRORS", "errout", "#FFAD65"),
            ("RECEIVE DROPS", "dropin", "#F3C969"),
            ("SEND DROPS", "dropout", "#F3C969"),
        ]

        for index, (title_text, key, accent) in enumerate(statistics):
            tile = QFrame()
            tile.setObjectName("networkStatTile")
            tile.setStyleSheet(tile_style("networkStatTile"))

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
                index // 4,
                index % 4,
            )

        for column in range(4):
            grid.setColumnStretch(column, 1)

        panel_layout.addLayout(grid)
        layout.addWidget(panel)

    # ------------------------------------------------------------------
    # Network configuration
    # ------------------------------------------------------------------

    def create_configuration_section(self, layout):
        panel = self.create_panel()

        panel_layout = QVBoxLayout(panel)
        panel_layout.setContentsMargins(22, 18, 22, 20)
        panel_layout.setSpacing(14)

        title = QLabel("Network Configuration")
        title.setStyleSheet(self.section_style())

        description = QLabel(
            "Gateway and DNS configuration reported by the operating system"
        )
        description.setStyleSheet(self.description_style())

        panel_layout.addWidget(title)
        panel_layout.addWidget(description)

        grid = QGridLayout()
        grid.setSpacing(12)

        self.gateway_value = self.create_config_tile(
            grid,
            "DEFAULT GATEWAY",
            0,
            0,
        )

        self.dns_value = self.create_config_tile(
            grid,
            "DNS SERVERS",
            0,
            1,
        )

        self.subnet_value = self.create_config_tile(
            grid,
            "SUBNET MASK",
            1,
            0,
        )

        self.broadcast_value = self.create_config_tile(
            grid,
            "BROADCAST ADDRESS",
            1,
            1,
        )

        grid.setColumnStretch(0, 1)
        grid.setColumnStretch(1, 1)

        panel_layout.addLayout(grid)
        layout.addWidget(panel)

    @staticmethod
    def create_config_tile(grid, title, row, column):
        tile = QFrame()
        tile.setObjectName("networkConfigTile")
        tile.setStyleSheet(tile_style("networkConfigTile"))

        tile_layout = QVBoxLayout(tile)
        tile_layout.setContentsMargins(15, 12, 15, 13)
        tile_layout.setSpacing(5)

        name = QLabel(title)
        name.setStyleSheet(
            f"color: {MUTED}; font-size: 9px; font-weight: 700;"
            f"letter-spacing: 1px; {LABEL_RESET}"
        )

        value = QLabel("N/A")
        value.setWordWrap(True)
        value.setTextInteractionFlags(
            Qt.TextInteractionFlag.TextSelectableByMouse
        )
        value.setStyleSheet(
            f"color: {TEXT}; font-size: 12px; font-weight: 600; {LABEL_RESET}"
        )

        tile_layout.addWidget(name)
        tile_layout.addWidget(value)

        grid.addWidget(tile, row, column)
        return value

    # ------------------------------------------------------------------
    # Shared panel styling
    # ------------------------------------------------------------------

    def create_panel(self):
        panel = QFrame()
        panel.setObjectName("networkPanel")
        panel.setStyleSheet(card_style("networkPanel", 20, hover=False))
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
    # Load network information
    # ------------------------------------------------------------------

    def load_network_information(self):
        """Refresh interface information and network configuration."""

        try:
            self.interfaces = get_network_interfaces() or []
        except OSError:
            self.interfaces = []

        self.active_interface = get_active_interface(self.interfaces)

        self.connection_card.update_connection(
            self.active_interface
        )

        self.update_interface_cards()
        self.update_configuration()

        if self.active_interface is None:
            self.interface_card.update_value(
                "None",
                "No active adapter",
            )
            self.latency_card.update_value(
                "N/A",
                "No active connection",
            )
        else:
            self.interface_card.update_value(
                self.active_interface.get("name", "Unknown"),
                self.active_interface.get("type", "Other"),
            )

            gateway = get_network_default_gateway()
            self.latency_card.update_value(
                gateway if gateway else "N/A",
                "Default gateway",
            )

    def update_interface_cards(self):
        """Rebuild the adapter cards using the latest interface list."""

        while self.interface_layout.count():
            item = self.interface_layout.takeAt(0)
            widget = item.widget()

            if widget is not None:
                widget.deleteLater()

        self.interface_count_label.setText(
            f"{len(self.interfaces)} detected"
        )

        if not self.interfaces:
            message = QLabel("No network interfaces detected.")
            message.setStyleSheet(
                f"color: {MUTED}; font-size: 12px;"
            )
            self.interface_layout.addWidget(message, 0, 0)
            return

        for index, interface in enumerate(self.interfaces):
            card = InterfaceCard()
            card.update_interface(interface)

            self.interface_layout.addWidget(
                card,
                index // 2,
                index % 2,
            )

    def update_configuration(self):
        """Refresh gateway, DNS, subnet and broadcast information."""

        try:
            gateway = get_network_default_gateway()
        except OSError:
            gateway = "Unavailable"

        try:
            dns_servers = get_network_dns_servers()
        except OSError:
            dns_servers = []

        self.gateway_value.setText(
            gateway or "Unavailable"
        )

        self.dns_value.setText(
            ", ".join(dns_servers) if dns_servers else "Unavailable"
        )

        if self.active_interface:
            ipv4_list = self.active_interface.get("ipv4", [])

            if ipv4_list:
                self.subnet_value.setText(
                    ipv4_list[0].get("netmask") or "Unavailable"
                )
                self.broadcast_value.setText(
                    ipv4_list[0].get("broadcast") or "Unavailable"
                )
            else:
                self.subnet_value.setText("Unavailable")
                self.broadcast_value.setText("Unavailable")
        else:
            self.subnet_value.setText("Unavailable")
            self.broadcast_value.setText("Unavailable")

    # ------------------------------------------------------------------
    # Live traffic monitoring
    # ------------------------------------------------------------------

    def load_initial_counters(self):
        """Establish the initial traffic-counter baseline."""

        try:
            counters = get_network_interface_counters()
        except OSError:
            counters = {}

        self.previous_counters = counters or {}
        self.previous_time = time.monotonic()

        self.update_statistics()

    def update_live_data(self):
        """Calculate throughput from successive interface counter readings."""

        try:
            counters = get_network_interface_counters()
        except OSError:
            counters = {}

        current_time = time.monotonic()

        if not counters:
            self.show_unavailable_traffic()
            self.previous_counters = {}
            self.previous_time = current_time
            self.update_statistics()
            return

        interface = self.active_interface
        interface_name = interface.get("name") if interface else None

        if not interface_name or interface_name not in counters:
            self.show_unavailable_traffic()
            self.previous_counters = counters
            self.previous_time = current_time
            self.update_statistics()
            return

        current = counters[interface_name]
        previous = self.previous_counters.get(interface_name)

        if previous is None:
            self.previous_counters = counters
            self.previous_time = current_time
            self.show_unavailable_traffic()
            self.update_statistics()
            return

        elapsed = current_time - self.previous_time

        if elapsed <= 0:
            return

        received_delta = max(
            current["bytes_recv"] - previous["bytes_recv"],
            0,
        )

        sent_delta = max(
            current["bytes_sent"] - previous["bytes_sent"],
            0,
        )

        download_speed = received_delta / elapsed
        upload_speed = sent_delta / elapsed

        self.download_card.update_value(
            format_speed(download_speed),
            "Current download rate",
        )

        self.upload_card.update_value(
            format_speed(upload_speed),
            "Current upload rate",
        )

        self.download_speed_label.setText(
            f"↓  Download: {format_speed(download_speed)}"
        )

        self.upload_speed_label.setText(
            f"↑  Upload: {format_speed(upload_speed)}"
        )

        self.traffic_history.append(
            (
                download_speed / (1024 ** 2),
                upload_speed / (1024 ** 2),
            )
        )

        self.traffic_history = self.traffic_history[-60:]

        x_values = list(
            range(-len(self.traffic_history) + 1, 1)
        )

        download_values = [
            sample[0] for sample in self.traffic_history
        ]

        upload_values = [
            sample[1] for sample in self.traffic_history
        ]

        self.download_curve.setData(
            x_values,
            download_values,
        )

        self.upload_curve.setData(
            x_values,
            upload_values,
        )

        self.previous_counters = counters
        self.previous_time = current_time

        self.update_statistics()

    def show_unavailable_traffic(self):
        """Display unavailable values when no active interface can be sampled."""

        self.download_card.update_value(
            "N/A",
            "No active interface",
        )

        self.upload_card.update_value(
            "N/A",
            "No active interface",
        )

        self.download_speed_label.setText("↓  Download: N/A")
        self.upload_speed_label.setText("↑  Upload: N/A")

    # ------------------------------------------------------------------
    # Cumulative statistics
    # ------------------------------------------------------------------

    def update_statistics(self):
        """Update cumulative counters for the selected interface."""

        interface = self.active_interface

        if interface is None:
            for label in self.stat_labels.values():
                label.setText("N/A")
            return

        try:
            counters = get_network_interface_counters()
        except OSError:
            counters = {}

        interface_name = interface.get("name")
        current = counters.get(interface_name)

        if current is None:
            for label in self.stat_labels.values():
                label.setText("N/A")
            return

        self.stat_labels["bytes_recv"].setText(
            format_bytes(current["bytes_recv"])
        )

        self.stat_labels["bytes_sent"].setText(
            format_bytes(current["bytes_sent"])
        )

        self.stat_labels["packets_recv"].setText(
            format_packets(current["packets_recv"])
        )

        self.stat_labels["packets_sent"].setText(
            format_packets(current["packets_sent"])
        )

        self.stat_labels["errin"].setText(
            format_packets(current["errin"])
        )

        self.stat_labels["errout"].setText(
            format_packets(current["errout"])
        )

        self.stat_labels["dropin"].setText(
            format_packets(current["dropin"])
        )

        self.stat_labels["dropout"].setText(
            format_packets(current["dropout"])
        )