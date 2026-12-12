from core.battery import get_battery_info
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import (
    QColor,
    QPainter,
    QPen,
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

LABEL_RESET = "background: transparent; border: none;"


# ---------------------------------------------------------------------------
# Formatting helpers
# ---------------------------------------------------------------------------

def format_value(value, unit="", precision=2):
    if value is None:
        return "N/A"

    return f"{value:.{precision}f} {unit}".strip()


def format_time(seconds):
    if seconds is None or seconds < 0:
        return "N/A"

    hours, remainder = divmod(int(seconds), 3600)
    minutes = remainder // 60

    if hours:
        return f"{hours}h {minutes}m"

    return f"{minutes} minutes"


def format_capacity(value):
    return format_value(value, "Wh")


def normalized_status(status):
    if not status:
        return "Unknown"

    mapping = {
        "Full": "Fully charged",
        "Fully charged": "Fully charged",
        "Charging": "Charging",
        "Discharging": "Discharging",
        "Not charging": "Not charging",
        "Unknown": "Unknown",
    }

    return mapping.get(status, status)


# ---------------------------------------------------------------------------
# Battery illustration
# ---------------------------------------------------------------------------

class BatteryVisual(QWidget):

    def __init__(self):
        super().__init__()

        self.percentage = 0
        self.setMinimumSize(260, 115)
        self.setSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Fixed,
        )

    def set_percentage(self, percentage):
        self.percentage = max(0, min(100, percentage or 0))
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        width = self.width()
        height = self.height()

        body_width = min(width - 45, 245)
        body_height = 72

        x = (width - body_width) / 2
        y = (height - body_height) / 2

        # Battery body
        painter.setPen(QPen(QColor(85, 145, 205, 180), 2))
        painter.setBrush(QColor(17, 32, 50))
        painter.drawRoundedRect(
            int(x),
            int(y),
            int(body_width),
            int(body_height),
            13,
            13,
        )

        # Battery terminal
        terminal_width = 9
        terminal_height = 26

        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor("#527A9F"))

        painter.drawRoundedRect(
            int(x + body_width),
            int(y + (body_height - terminal_height) / 2),
            terminal_width,
            terminal_height,
            4,
            4,
        )

        # Inner area
        padding = 7

        inner_x = x + padding
        inner_y = y + padding
        inner_width = body_width - padding * 2
        inner_height = body_height - padding * 2

        painter.setBrush(QColor(32, 52, 75))
        painter.drawRoundedRect(
            int(inner_x),
            int(inner_y),
            int(inner_width),
            int(inner_height),
            7,
            7,
        )

        # Charge fill
        fill_width = inner_width * self.percentage / 100

        if self.percentage >= 60:
            fill_color = QColor(85, 168, 255)
        elif self.percentage >= 25:
            fill_color = QColor(243, 201, 105)
        else:
            fill_color = QColor(255, 128, 111)

        if fill_width > 0:
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(fill_color)

            painter.drawRoundedRect(
                int(inner_x),
                int(inner_y),
                max(0, int(fill_width)),
                int(inner_height),
                6,
                6,
            )

        # Subtle shine
        painter.setPen(
            QPen(QColor(255, 255, 255, 22), 1)
        )
        painter.drawLine(
            int(inner_x + 8),
            int(inner_y + 3),
            int(inner_x + inner_width - 8),
            int(inner_y + 3),
        )

        painter.end()


# ---------------------------------------------------------------------------
# Shared card helpers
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

class BatteryMetricCard(QFrame):

    def __init__(self, title, glyph, accent):
        super().__init__()

        self.setObjectName("batteryMetricCard")
        self.setMinimumHeight(125)
        self.setStyleSheet(card_style("batteryMetricCard", 17))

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
# Detail tile
# ---------------------------------------------------------------------------

class BatteryDetailTile(QFrame):

    def __init__(self, title):
        super().__init__()

        self.setObjectName("batteryDetailTile")
        self.setMinimumHeight(76)
        self.setStyleSheet(tile_style("batteryDetailTile"))

        layout = QVBoxLayout(self)
        layout.setContentsMargins(15, 11, 15, 11)
        layout.setSpacing(5)

        name = QLabel(title.upper())
        name.setStyleSheet(f"""
            color: {MUTED};
            font-size: 9px;
            font-weight: 700;
            letter-spacing: 1px;
        """)

        self.value_label = QLabel("N/A")
        self.value_label.setWordWrap(True)
        self.value_label.setTextInteractionFlags(
            Qt.TextInteractionFlag.TextSelectableByMouse
        )
        self.value_label.setStyleSheet(f"""
            color: {TEXT};
            font-size: 13px;
            font-weight: 600;
        """)

        layout.addWidget(name)
        layout.addWidget(self.value_label)

    def set_value(self, value):
        self.value_label.setText(
            str(value) if value is not None else "N/A"
        )


# ---------------------------------------------------------------------------
# Battery page
# ---------------------------------------------------------------------------

class BatteryPage(QWidget):
    """Battery monitoring dashboard."""

    def __init__(self):
        super().__init__()

        self._last_data = None

        self.setup_ui()
        self.refresh_battery_data()

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.refresh_battery_data)
        self.timer.start(2000)

    # ------------------------------------------------------------------
    # Background
    # ------------------------------------------------------------------

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        bounds = self.rect()

        painter.fillRect(bounds, QColor(BACKGROUND))

        # Blue upper glow
        glow = QRadialGradient(
            self.width() * 0.82,
            self.height() * 0.10,
            max(self.width(), self.height()) * 0.85,
        )

        glow.setColorAt(0.0, QColor(35, 105, 190, 65))
        glow.setColorAt(0.45, QColor(20, 65, 115, 28))
        glow.setColorAt(1.0, QColor(8, 15, 24, 0))

        painter.fillRect(bounds, glow)

        # Cyan lower glow
        lower_glow = QRadialGradient(
            self.width() * 0.12,
            self.height() * 0.88,
            max(self.width(), self.height()) * 0.72,
        )

        lower_glow.setColorAt(0.0, QColor(15, 125, 155, 48))
        lower_glow.setColorAt(0.5, QColor(8, 55, 85, 22))
        lower_glow.setColorAt(1.0, QColor(8, 15, 24, 0))

        painter.fillRect(bounds, lower_glow)

        # Decorative concentric arcs
        painter.setBrush(Qt.BrushStyle.NoBrush)

        for index in range(4):
            pen = QPen(
                QColor(85, 168, 255, 13 - index * 2),
                1,
            )
            painter.setPen(pen)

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
        self.content_widget.setObjectName("batteryContent")

        content = QVBoxLayout(self.content_widget)
        content.setContentsMargins(34, 28, 34, 34)
        content.setSpacing(22)

        scroll.setWidget(self.content_widget)
        root.addWidget(scroll)

        self.create_header(content)
        self.create_hero_section(content)
        self.create_metrics_section(content)
        self.create_capacity_section(content)
        self.create_details_section(content)

        self.setStyleSheet("""
            QWidget#batteryContent {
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

        title = QLabel("Battery")
        title.setStyleSheet(f"""
            color: {TEXT};
            font-size: 38px;
            font-weight: 500;
        """)

        subtitle = QLabel(
            "Monitor battery health, power status and capacity"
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
    # Battery hero
    # ------------------------------------------------------------------

    def create_hero_section(self, layout):
        panel = QFrame()
        panel.setObjectName("batteryHero")
        panel.setMinimumHeight(245)
        panel.setStyleSheet("""
            QFrame#batteryHero {
                background: qlineargradient(
                    x1:0, y1:0, x2:1, y2:1,
                    stop:0 rgba(28, 55, 88, 240),
                    stop:0.55 rgba(20, 40, 65, 235),
                    stop:1 rgba(17, 36, 57, 235)
                );
                border: 1px solid rgba(85, 168, 255, 95);
                border-radius: 23px;
            }
        """)

        row = QHBoxLayout(panel)
        row.setContentsMargins(28, 24, 28, 24)
        row.setSpacing(24)

        left = QVBoxLayout()
        left.setSpacing(8)

        eyebrow = QLabel("CURRENT BATTERY LEVEL")
        eyebrow.setStyleSheet(f"""
            color: {ACCENT};
            font-size: 10px;
            font-weight: 700;
            letter-spacing: 1.5px;
        """)

        self.percentage_label = QLabel("--%")
        self.percentage_label.setStyleSheet("""
            color: #FFFFFF;
            font-size: 55px;
            font-weight: 600;
        """)

        self.status_label = QLabel("●  Checking status")
        self.status_label.setStyleSheet(f"""
            color: {ACCENT};
            font-size: 12px;
            font-weight: 600;
        """)

        self.hero_description = QLabel(
            "Retrieving battery information..."
        )
        self.hero_description.setWordWrap(True)
        self.hero_description.setStyleSheet(f"""
            color: {MUTED};
            font-size: 11px;
        """)

        left.addWidget(eyebrow)
        left.addWidget(self.percentage_label)
        left.addWidget(self.status_label)
        left.addSpacing(5)
        left.addWidget(self.hero_description)
        left.addStretch()

        right = QVBoxLayout()
        right.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.battery_visual = BatteryVisual()

        visual_caption = QLabel("BATTERY CAPACITY")
        visual_caption.setAlignment(Qt.AlignmentFlag.AlignCenter)
        visual_caption.setStyleSheet(f"""
            color: {MUTED};
            font-size: 10px;
            font-weight: 700;
            letter-spacing: 1px;
        """)

        right.addWidget(self.battery_visual)
        right.addWidget(visual_caption)

        row.addLayout(left, 3)
        row.addLayout(right, 4)

        layout.addWidget(panel)

        self.hero_panel = panel

    # ------------------------------------------------------------------
    # Metric cards
    # ------------------------------------------------------------------

    def create_metrics_section(self, layout):
        grid = QGridLayout()
        grid.setSpacing(13)

        self.charge_card = BatteryMetricCard(
            "Battery Health",
            "♥",
            ACCENT,
        )

        self.power_card = BatteryMetricCard(
            "Power Flow",
            "ϟ",
            SECONDARY,
        )

        self.voltage_card = BatteryMetricCard(
            "Voltage",
            "V",
            "#70BFFF",
        )

        self.cycles_card = BatteryMetricCard(
            "Charge Cycles",
            "↻",
            WARNING,
        )

        cards = [
            self.charge_card,
            self.power_card,
            self.voltage_card,
            self.cycles_card,
        ]

        for index, card in enumerate(cards):
            grid.addWidget(card, 0, index)
            grid.setColumnStretch(index, 1)

        layout.addLayout(grid)

    # ------------------------------------------------------------------
    # Capacity section
    # ------------------------------------------------------------------

    def create_capacity_section(self, layout):
        panel = QFrame()
        panel.setObjectName("capacityPanel")
        panel.setStyleSheet(card_style("capacityPanel"))

        panel_layout = QVBoxLayout(panel)
        panel_layout.setContentsMargins(22, 19, 22, 21)
        panel_layout.setSpacing(17)

        panel_layout.addLayout(
            create_section_title(
                "Battery Capacity",
                "Compare the current battery capacity against its original design",
            )
        )

        self.capacity_full_label = self.create_capacity_row(
            panel_layout,
            "FULL CHARGE CAPACITY",
            ACCENT,
        )

        self.capacity_design_label = self.create_capacity_row(
            panel_layout,
            "DESIGN CAPACITY",
            SECONDARY,
        )

        # Capacity health indicator
        separator = QFrame()
        separator.setFixedHeight(1)
        separator.setStyleSheet(
            "background: rgba(85, 168, 255, 55); border: none;"
        )

        panel_layout.addWidget(separator)

        health_row = QHBoxLayout()

        health_title = QLabel("Capacity health")
        health_title.setStyleSheet(f"""
            color: {MUTED};
            font-size: 12px;
            font-weight: 600;
        """)

        self.capacity_health_label = QLabel("N/A")
        self.capacity_health_label.setStyleSheet(f"""
            color: {ACCENT};
            font-size: 16px;
            font-weight: 700;
        """)

        health_row.addWidget(health_title)
        health_row.addStretch()
        health_row.addWidget(self.capacity_health_label)

        panel_layout.addLayout(health_row)

        self.capacity_health_bar = QProgressBar()
        self.capacity_health_bar.setRange(0, 100)
        self.capacity_health_bar.setValue(0)
        self.capacity_health_bar.setTextVisible(False)
        self.capacity_health_bar.setFixedHeight(8)
        self.capacity_health_bar.setStyleSheet("""
            QProgressBar {
                background: rgba(70, 100, 130, 100);
                border: none;
                border-radius: 4px;
            }

            QProgressBar::chunk {
                background: #55A8FF;
                border-radius: 4px;
            }
        """)

        panel_layout.addWidget(self.capacity_health_bar)

        layout.addWidget(panel)

    @staticmethod
    def create_capacity_row(layout, title, accent):
        container = QVBoxLayout()
        container.setSpacing(7)

        header = QHBoxLayout()

        name = QLabel(title)
        name.setStyleSheet(f"""
            color: {MUTED};
            font-size: 9px;
            font-weight: 700;
            letter-spacing: 1px;
        """)

        value = QLabel("N/A")
        value.setStyleSheet(f"""
            color: {TEXT};
            font-size: 12px;
            font-weight: 600;
        """)

        header.addWidget(name)
        header.addStretch()
        header.addWidget(value)

        bar = QProgressBar()
        bar.setRange(0, 100)
        bar.setValue(0)
        bar.setTextVisible(False)
        bar.setFixedHeight(9)
        bar.setStyleSheet(f"""
            QProgressBar {{
                background: rgba(70, 100, 130, 100);
                border: none;
                border-radius: 4px;
            }}

            QProgressBar::chunk {{
                background: {accent};
                border-radius: 4px;
            }}
        """)

        container.addLayout(header)
        container.addWidget(bar)

        layout.addLayout(container)

        return {
            "value": value,
            "bar": bar,
        }

    # ------------------------------------------------------------------
    # Battery details
    # ------------------------------------------------------------------

    def create_details_section(self, layout):
        header = create_section_title(
            "Battery Information",
            "Hardware details and current power conditions",
        )

        layout.addLayout(header)

        grid = QGridLayout()
        grid.setSpacing(12)

        detail_definitions = [
            ("Manufacturer", "manufacturer"),
            ("Model", "model"),
            ("Technology", "technology"),
            ("AC Adapter", "adapter"),
            ("Temperature", "temperature"),
            ("Time Remaining", "time"),
        ]

        self.detail_tiles = {}

        for index, (title, key) in enumerate(detail_definitions):
            tile = BatteryDetailTile(title)

            self.detail_tiles[key] = tile

            grid.addWidget(
                tile,
                index // 3,
                index % 3,
            )

        for column in range(3):
            grid.setColumnStretch(column, 1)

        layout.addLayout(grid)

    # ------------------------------------------------------------------
    # Data refresh
    # ------------------------------------------------------------------

    def refresh_battery_data(self):
        try:
            data = get_battery_info()
        except (OSError, ValueError):
            data = None

        self._last_data = data

        if not data or not data.get("available"):
            self.show_unavailable()
            return

        self.update_hero(data)
        self.update_metrics(data)
        self.update_capacity(data)
        self.update_details(data)

    def update_hero(self, data):
        percentage = data.get("percentage")
        status = normalized_status(data.get("status"))

        if percentage is None:
            self.percentage_label.setText("--%")
        else:
            self.percentage_label.setText(
                f"{percentage:.0f}%"
            )

        self.battery_visual.set_percentage(percentage)

        self.status_label.setText(f"●  {status}")

        if status == "Fully charged":
            self.status_label.setStyleSheet(
                f"color: {ACCENT}; font-size: 12px; font-weight: 600;"
            )
            description = "Your battery is fully charged."
        elif status == "Charging":
            self.status_label.setStyleSheet(
                f"color: {ACCENT}; font-size: 12px; font-weight: 600;"
            )
            description = "Your laptop is currently charging."
        elif status == "Discharging":
            self.status_label.setStyleSheet(
                f"color: {WARNING}; font-size: 12px; font-weight: 600;"
            )
            description = "Your laptop is running on battery power."
        else:
            description = "Battery status is not currently available."

        self.hero_description.setText(description)

    def update_metrics(self, data):
        health = data.get("health")
        power = data.get("power")
        voltage = data.get("voltage")
        cycles = data.get("cycle_count")

        status = normalized_status(data.get("status"))

        if health is None:
            health_value = "N/A"
            health_subtitle = "Not reported"
        else:
            health_value = f"{health:.1f}%"
            health_subtitle = "Full capacity vs design capacity"

        # Zero power is valid when fully charged and connected to AC.
        if (
            power is None
            and status == "Fully charged"
            and data.get("ac_connected") is True
        ):
            power = 0.0

        power_value = format_value(power, "W")
        power_subtitle = (
            "Current power flow"
            if power is not None
            else "Not reported"
        )

        voltage_value = format_value(voltage, "V", 3)
        voltage_subtitle = "Battery voltage"

        cycles_value = (
            f"{cycles:,}"
            if cycles is not None else "N/A"
        )

        self.charge_card.update_value(
            health_value,
            health_subtitle,
        )

        self.power_card.update_value(
            power_value,
            power_subtitle,
        )

        self.voltage_card.update_value(
            voltage_value,
            voltage_subtitle,
        )

        self.cycles_card.update_value(
            cycles_value,
            "Recorded charge cycles",
        )

    def update_capacity(self, data):
        full = data.get("energy_full")
        design = data.get("energy_design")
        health = data.get("health")

        self.capacity_full_label["value"].setText(
            format_capacity(full)
        )

        self.capacity_design_label["value"].setText(
            format_capacity(design)
        )

        if full is not None and design is not None and design > 0:
            full_percentage = max(
                0,
                min(100, round((full / design) * 100)),
            )

            self.capacity_full_label["bar"].setValue(
                full_percentage
            )
        else:
            self.capacity_full_label["bar"].setValue(0)

        self.capacity_design_label["bar"].setValue(
            100 if design is not None else 0
        )

        self.capacity_health_label.setText(
            f"{health:.1f}%"
            if health is not None else "N/A"
        )

        self.capacity_health_bar.setValue(
            max(0, min(100, round(health)))
            if health is not None else 0
        )

    def update_details(self, data):
        self.detail_tiles["manufacturer"].set_value(
            data.get("vendor")
        )

        self.detail_tiles["model"].set_value(
            data.get("model")
        )

        self.detail_tiles["technology"].set_value(
            data.get("technology")
        )

        ac_connected = data.get("ac_connected")

        if ac_connected is True:
            adapter = "Connected"
        elif ac_connected is False:
            adapter = "Disconnected"
        else:
            adapter = "Unknown"

        self.detail_tiles["adapter"].set_value(adapter)

        temperature = data.get("temperature")

        self.detail_tiles["temperature"].set_value(
            format_value(temperature, "°C", 1)
        )

        remaining = format_time(
            data.get("time_remaining")
        )

        self.detail_tiles["time"].set_value(remaining)

    # ------------------------------------------------------------------
    # Unavailable state
    # ------------------------------------------------------------------

    def show_unavailable(self):
        self.percentage_label.setText("--%")
        self.status_label.setText("●  Battery unavailable")
        self.hero_description.setText(
            "No supported battery information was detected."
        )

        self.battery_visual.set_percentage(0)

        self.charge_card.update_value("N/A")
        self.power_card.update_value("N/A")
        self.voltage_card.update_value("N/A")
        self.cycles_card.update_value("N/A")

        self.capacity_full_label["value"].setText("N/A")
        self.capacity_design_label["value"].setText("N/A")

        self.capacity_full_label["bar"].setValue(0)
        self.capacity_design_label["bar"].setValue(0)

        self.capacity_health_label.setText("N/A")
        self.capacity_health_bar.setValue(0)

        for tile in self.detail_tiles.values():
            tile.set_value("N/A")