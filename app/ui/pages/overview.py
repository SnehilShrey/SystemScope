import time
from collections import deque

import pyqtgraph as pg
from core.cpu import get_cpu_usage
from core.system import (
    get_memory_details,
    get_memory_usage,
    get_network_counters,
    get_storage_details,
    get_system_drive_usage,
    get_system_summary,
)
from PySide6.QtCore import QPointF, Qt, QTimer
from PySide6.QtGui import (
    QColor,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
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


class SparklineWidget(QWidget):
    """Small decorative graph with fixed, non-live data."""

    def __init__(self, color, values):
        super().__init__()

        self.color = QColor(color)
        self.values = values

        self.setFixedHeight(38)
        self.setMinimumWidth(80)

    def paintEvent(self, event):

        if len(self.values) < 2:
            return

        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        width = self.width()
        height = self.height()

        padding = 3

        minimum = min(self.values)
        maximum = max(self.values)

        value_range = maximum - minimum or 1

        points = []

        for index, value in enumerate(self.values):

            x = padding + (
                index / (len(self.values) - 1)
            ) * (width - padding * 2)

            y = height - padding - (
                (value - minimum) / value_range
            ) * (height - padding * 2)

            points.append((x, y))

        fill_path = QPainterPath()
        fill_path.moveTo(points[0][0], height)

        for x, y in points:
            fill_path.lineTo(x, y)

        fill_path.lineTo(points[-1][0], height)
        fill_path.closeSubpath()

        gradient = QLinearGradient(0, 0, 0, height)

        fill_color = QColor(self.color)
        fill_color.setAlpha(65)

        transparent_color = QColor(self.color)
        transparent_color.setAlpha(0)

        gradient.setColorAt(0, fill_color)
        gradient.setColorAt(1, transparent_color)

        painter.fillPath(fill_path, gradient)

        line_path = QPainterPath()
        line_path.moveTo(points[0][0], points[0][1])

        for x, y in points[1:]:
            line_path.lineTo(x, y)

        pen = QPen(self.color, 2.5)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)

        painter.setPen(pen)
        painter.drawPath(line_path)

        painter.end()


class MetricCard(QFrame):

    def __init__(
        self,
        title,
        icon,
        accent,
        sparkline_values,
        show_change=False,
        icon_gradient=None,
    ):
        super().__init__()

        self.setObjectName("metric_card")
        self.setMinimumHeight(165)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(17, 14, 17, 12)
        layout.setSpacing(5)

        header = QHBoxLayout()

        self.icon_label = QLabel(icon)
        self.icon_label.setObjectName("metric_icon")
        self.icon_label.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )
        self.icon_label.setFixedSize(36, 36)

        if icon_gradient:
            start_color, end_color = icon_gradient

            self.icon_label.setStyleSheet(f"""
                background: qlineargradient(
                    x1: 0, y1: 0,
                    x2: 1, y2: 1,
                    stop: 0 {start_color},
                    stop: 1 {end_color}
                );
                color: #ffffff;
                border: 1px solid {start_color};
                border-radius: 18px;
                font-size: 18px;
                font-weight: bold;
            """)
        else:
            self.icon_label.setStyleSheet(f"""
                background-color: {accent}22;
                color: {accent};
                border: 1px solid {accent}55;
                border-radius: 18px;
                font-size: 18px;
                font-weight: bold;
            """)

        self.title_label = QLabel(title)
        self.title_label.setObjectName("metric_title")

        header.addWidget(self.icon_label)
        header.addSpacing(5)
        header.addWidget(self.title_label)
        header.addStretch()

        layout.addLayout(header)

        self.value_label = QLabel("--")
        self.value_label.setObjectName("metric_value")

        layout.addWidget(self.value_label)

        details_layout = QHBoxLayout()

        self.subtitle_label = QLabel("")
        self.subtitle_label.setObjectName("metric_subtitle")

        self.change_label = QLabel("—")
        self.change_label.setObjectName("metric_change")
        self.change_label.setAlignment(
            Qt.AlignmentFlag.AlignRight
        )

        details_layout.addWidget(self.subtitle_label)
        details_layout.addStretch()
        details_layout.addWidget(self.change_label)

        layout.addLayout(details_layout)

        if not show_change:
            self.change_label.hide()

        self.sparkline = SparklineWidget(
            accent,
            sparkline_values
        )

        layout.addWidget(self.sparkline)


class GraphPanel(QFrame):

    def __init__(
        self,
        title,
        icon,
        accent,
        x_label,
        y_label,
    ):
        super().__init__()

        self.setObjectName("graph_panel")
        self.setMinimumHeight(290)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(17, 15, 17, 15)
        layout.setSpacing(10)

        header = QHBoxLayout()

        self.icon_label = QLabel(icon)
        self.icon_label.setStyleSheet(f"""
            color: {accent};
            font-size: 19px;
            font-weight: bold;
        """)

        self.title_label = QLabel(title)
        self.title_label.setObjectName("graph_title")

        self.value_label = QLabel("--")
        self.value_label.setObjectName("graph_value")

        header.addWidget(self.icon_label)
        header.addWidget(self.title_label)
        header.addStretch()
        header.addWidget(self.value_label)

        self.plot = pg.PlotWidget()
        self.plot.setBackground("#0b1222")
        self.plot.setMinimumHeight(220)

        self.plot.setLabel(
            "bottom",
            x_label,
            color="#C5E2E8",
            **{"font-size": "13pt"}
        )

        self.plot.setLabel(
            "left",
            y_label,
            color="#C5E2E8",
            **{"font-size": "13pt"}
        )

        self.plot.showGrid(x=True, y=True, alpha=0.15)
        self.plot.setMouseEnabled(x=False, y=False)
        self.plot.setMenuEnabled(False)
        self.plot.hideButtons()

        # X and Y axis text color

        self.plot.getAxis("left").setTextPen("#a9b8db")
        self.plot.getAxis("bottom").setTextPen("#a9b8db")

        # X and Y axis 

        self.plot.getAxis("left").setPen("#3E527E")
        self.plot.getAxis("bottom").setPen("#3E527E")

        self.plot.getAxis("left").setStyle(
            tickTextOffset=8
        )
        self.plot.getAxis("bottom").setStyle(
            tickTextOffset=8
        )

        layout.addLayout(header)
        layout.addWidget(self.plot)

        self.setStyleSheet("""
            #graph_panel {
                background-color: #111a32;
                border: 1px solid #35436b;
                border-radius: 16px;
            }

            #graph_title {
                color: #e6edff;
                font-size: 14px;
                font-weight: bold;
            }

            #graph_value {
                color: #ffffff;
                font-size: 14px;
                font-weight: bold;
            }
        """)


class OverviewPage(QWidget):

    def __init__(self):
        super().__init__()

        self.history_length = 60

        self.cpu_history = deque(maxlen=self.history_length)
        self.download_history = deque(
            maxlen=self.history_length
        )
        self.upload_history = deque(
            maxlen=self.history_length
        )

        self.previous_cpu_usage = None
        self.previous_memory_usage = None

        self.init_ui()
        self.load_system_information()
        self.load_capacity_information()
        self.init_monitoring()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        width = self.width()
        height = self.height()

        # Base dark navy background
        painter.fillRect(self.rect(), QColor("#050a18"))

        # Purple glow in the upper-right corner
        purple_glow = QRadialGradient(
            QPointF(width * 0.95, height * 0.02),
            width * 0.65,
        )
        purple_glow.setColorAt(0, QColor(91, 35, 190, 100))
        purple_glow.setColorAt(0.45, QColor(48, 35, 130, 45))
        purple_glow.setColorAt(1, QColor(5, 10, 24, 0))
        painter.fillRect(self.rect(), purple_glow)

        # Electric-blue glow along the lower-left side
        blue_glow = QRadialGradient(
            QPointF(width * 0.02, height * 0.78),
            width * 0.65,
        )
        blue_glow.setColorAt(0, QColor(0, 75, 255, 105))
        blue_glow.setColorAt(0.45, QColor(0, 55, 180, 45))
        blue_glow.setColorAt(1, QColor(5, 10, 24, 0))
        painter.fillRect(self.rect(), blue_glow)

        # Flowing blue curve on the left
        left_curve = QPainterPath()
        left_curve.moveTo(0, height * 0.78)
        left_curve.cubicTo(
            width * 0.12, height * 0.65,
            width * 0.20, height * 0.55,
            width * 0.38, height * 0.58,
        )

        painter.setPen(QPen(QColor(0, 75, 255, 18), 100))
        painter.drawPath(left_curve)

        painter.setPen(QPen(QColor(0, 105, 255, 30), 48))
        painter.drawPath(left_curve)

        painter.setPen(QPen(QColor(25, 115, 255, 65), 3))
        painter.drawPath(left_curve)

        # Flowing purple-blue curve across the upper area
        top_curve = QPainterPath()
        top_curve.moveTo(width * 0.20, 0)
        top_curve.cubicTo(
            width * 0.38, height * 0.12,
            width * 0.48, height * 0.13,
            width * 0.62, height * 0.02,
        )
        top_curve.cubicTo(
            width * 0.76, -height * 0.08,
            width * 0.84, height * 0.02,
            width, -height * 0.02,
        )

        painter.setPen(QPen(QColor(35, 45, 220, 35), 75))
        painter.drawPath(top_curve)

        painter.setPen(QPen(QColor(65, 55, 235, 65), 3))
        painter.drawPath(top_curve)

        painter.end()

    def init_ui(self):


        self.setObjectName("overview_page")

        self.setStyleSheet("""
            #overview_page {
                background-color: #050a18;
            }

            #overview_content {
                background: transparent;
            }

            #page_heading {
                color: #ffffff;
                font-size: 27px;
                font-weight: bold;
                background: transparent;
            }

            #page_subheading {
                color: #b2bad4;
                font-size: 13px;
                background: transparent;
            }

            #metric_card {
                background-color: #111a32;
                border: 1px solid #35436b;
                border-radius: 16px;
            }

            #metric_title {
                color: #c0c9e4;
                font-size: 13px;
                font-weight: bold;
                background: transparent;
            }

            #metric_value {
                color: #ffffff;
                font-size: 25px;
                font-weight: bold;
                background: transparent;
            }

            #metric_subtitle {
                color: #a1afd0;
                font-size: 11px;
                background: transparent;
            }

            #metric_change {
                font-size: 12px;
                font-weight: bold;
                background: transparent;
            }

            #system_panel {
                background-color: #151b38;
                border: 1px solid #414b80;
                border-radius: 16px;
            }

            #system_name {
                color: #ffffff;
                font-size: 19px;
                font-weight: bold;
                background: transparent;
            }

            #system_details {
                color: #bdc7e8;
                font-size: 12px;
                background: transparent;
            }

            #section_title {
                color: #e5eaff;
                font-size: 16px;
                font-weight: bold;
                background: transparent;
            }

            #graph_panel {
                background-color: #111a32;
                border: 1px solid #35436b;
                border-radius: 16px;
            }

            #graph_title {
                color: #e6edff;
                font-size: 14px;
                font-weight: bold;
                background: transparent;
            }

            #graph_value {
                color: #ffffff;
                font-size: 14px;
                font-weight: bold;
                background: transparent;
            }

            QScrollArea {
                background: transparent;
                border: none;
            }
        """)

        page_layout = QVBoxLayout(self)
        page_layout.setContentsMargins(0, 0, 0, 0)

        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setFrameShape(QFrame.Shape.NoFrame)

        scroll_area.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff
        )

        scroll_area.setStyleSheet("""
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

        scroll_area.viewport().setStyleSheet(
            "background: transparent;"
        )
        scroll_area.viewport().setAutoFillBackground(False)

        content = QWidget()
        content.setObjectName("overview_content")

        main_layout = QVBoxLayout(content)
        main_layout.setContentsMargins(5, 5, 10, 15)
        main_layout.setSpacing(18)

        # Page heading and live monitoring badge

        header_layout = QHBoxLayout()

        heading_layout = QVBoxLayout()
        heading_layout.setSpacing(4)

        heading = QLabel("Welcome back!")
        heading.setObjectName("page_heading")

        subheading = QLabel(
            "Here's how your system is performing today."
        )
        subheading.setObjectName("page_subheading")

        heading_layout.addWidget(heading)
        heading_layout.addWidget(subheading)

        self.live_badge = QLabel("●  Live")

        self.live_badge.setStyleSheet("""
            color: #38D9A9;
            background: rgba(56, 217, 169, 22);
            border: 1px solid rgba(56, 217, 169, 80);
            border-radius: 12px;
            padding: 9px 14px;
            font-size: 11px;
            font-weight: 700;
        """)

        header_layout.addLayout(heading_layout)
        header_layout.addStretch()

        header_layout.addWidget(
            self.live_badge,
            alignment=Qt.AlignmentFlag.AlignTop,
        )

        main_layout.addLayout(header_layout)

        # System information

        system_panel = QFrame()
        system_panel.setObjectName("system_panel")

        system_layout = QVBoxLayout(system_panel)
        system_layout.setContentsMargins(20, 15, 20, 15)
        system_layout.setSpacing(8)

        self.system_name_label = QLabel("Detecting system...")
        self.system_name_label.setObjectName("system_name")

        self.system_details_label = QLabel(
            "Loading hardware information..."
        )
        self.system_details_label.setObjectName(
            "system_details"
        )
        self.system_details_label.setWordWrap(True)

        system_layout.addWidget(self.system_name_label)
        system_layout.addWidget(self.system_details_label)

        main_layout.addWidget(system_panel)

        # Live performance cards

        section_title = QLabel("Live Performance")
        section_title.setObjectName("section_title")

        main_layout.addWidget(section_title)

        cards_layout = QGridLayout()
        cards_layout.setSpacing(12)

        self.cpu_card = MetricCard(
            "CPU Usage",
            "▦",
            "#ff9f43",
            [
                18, 22, 20, 27, 24, 31, 28, 34,
                30, 37, 33, 41, 38, 44, 40, 48,
                45, 52, 47, 55, 51, 58, 54, 62,
            ],
            show_change=True,
        )

        self.memory_card = MetricCard(
            "Memory Usage",
            "▥",
            "#A855F7",
            [
                30, 32, 31, 35, 34, 37, 36, 39,
                38, 42, 40, 44, 43, 46, 44, 49,
                47, 51, 49, 53, 51, 56, 54, 58,
            ],
            show_change=True,
            icon_gradient=("#A855F7", "#3B82F6"),
        )

        self.storage_card = MetricCard(
            "Storage Usage",
            "▣",
            "#22C55E",
            [
                40, 41, 40, 42, 43, 42, 44, 43,
                45, 44, 46, 45, 47, 46, 48, 47,
                49, 48, 50, 49, 51, 50, 52, 51,
            ],
            icon_gradient=("#22C55E", "#EAB308"),
        )

        self.network_card = MetricCard(
            "Network Usage",
            "🛜",
            "#00c8e8",
            [
                20, 25, 22, 38, 30, 27, 42, 35,
                31, 48, 40, 45, 36, 52, 43, 58,
                49, 42, 55, 47, 62, 54, 68, 60,
            ],
            icon_gradient=("#06B6D4", "#2563EB"),
        )

        cards_layout.addWidget(self.cpu_card, 0, 0)
        cards_layout.addWidget(self.memory_card, 0, 1)
        cards_layout.addWidget(self.storage_card, 0, 2)
        cards_layout.addWidget(self.network_card, 0, 3)

        for column in range(4):
            cards_layout.setColumnStretch(column, 1)

        main_layout.addLayout(cards_layout)

        # Performance graphs

        graph_heading = QLabel("Performance History")
        graph_heading.setObjectName("section_title")

        main_layout.addWidget(graph_heading)

        graphs_layout = QGridLayout()
        graphs_layout.setSpacing(14)

        self.cpu_graph = GraphPanel(
            "CPU Usage",
            "▦",
            "#e43a62",
            "Time (seconds)",
            "Usage (%)",
        )

        self.memory_graph = GraphPanel(
            "Memory Capacity",
            "▥",
            "#0CBAD4",
            "Memory State",
            "Capacity (GB)",
        )

        self.storage_graph = GraphPanel(
            "Storage Capacity",
            "▣",
            "#22C55E",
            "Storage State",
            "Capacity (GB)",
        )

        self.network_graph = GraphPanel(
            "Network Activity",
            "🛜",
            "#00c8e8",
            "Time (seconds)",
            "Transfer Speed (MB/s)",
        )

        graphs_layout.addWidget(self.cpu_graph, 0, 0)
        graphs_layout.addWidget(self.memory_graph, 0, 1)
        graphs_layout.addWidget(self.storage_graph, 1, 0)
        graphs_layout.addWidget(self.network_graph, 1, 1)

        graphs_layout.setColumnStretch(0, 1)
        graphs_layout.setColumnStretch(1, 1)

        main_layout.addLayout(graphs_layout)

        scroll_area.setWidget(content)
        page_layout.addWidget(scroll_area)

        # CPU graph

        self.cpu_curve = self.cpu_graph.plot.plot(
            pen=pg.mkPen("#36aff0", width=2.5)
        )

        self.cpu_graph.plot.setYRange(0, 100)
        self.cpu_graph.plot.setXRange(-59, 0)

        # Memory capacity bars

        self.memory_used_bar = pg.BarGraphItem(
            x=[0],
            height=[0],
            width=0.45,
            brush="#A855F7",
        )

        self.memory_available_bar = pg.BarGraphItem(
            x=[1],
            height=[0],
            width=0.45,
            brush="#3B82F6",
        )

        self.memory_graph.plot.addItem(self.memory_used_bar)
        self.memory_graph.plot.addItem(
            self.memory_available_bar
        )

        self.memory_graph.plot.getAxis("bottom").setTicks([
            [(0, "Used"), (1, "Available")]
        ])

        # Storage capacity bars

        self.storage_used_bar = pg.BarGraphItem(
            x=[0],
            height=[0],
            width=0.45,
            brush="#DA0202",
        )

        self.storage_free_bar = pg.BarGraphItem(
            x=[1],
            height=[0],
            width=0.45,
            brush="#0DA112",
        )

        self.storage_graph.plot.addItem(self.storage_used_bar)
        self.storage_graph.plot.addItem(self.storage_free_bar)

        self.storage_graph.plot.getAxis("bottom").setTicks([
            [(0, "Used"), (1, "Free")]
        ])

        # Network graph

        self.network_graph.plot.addLegend(
            offset=(-10, 10)
        )

        self.download_curve = self.network_graph.plot.plot(
            pen=pg.mkPen("#ff7d26", width=2.5),
            name="Download",
        )

        self.upload_curve = self.network_graph.plot.plot(
            pen=pg.mkPen("#00d6a0", width=2.5),
            name="Upload",
        )

        self.network_graph.plot.setXRange(-59, 0)

    def load_system_information(self):

        system_info = get_system_summary()

        self.system_name_label.setText(
            system_info["laptop_name"]
        )

        details = (
            f"<b>Processor:</b> {system_info['processor']}<br>"
            f"<b>Graphics:</b> {system_info['graphics']}<br>"
            f"<b>CPU:</b> {system_info['physical_cores']} Cores / "
            f"{system_info['logical_cores']} Threads"
            f" &nbsp; | &nbsp; <b>Frequency:</b> "
            f"{system_info['frequency']}<br>"
            f"<b>Memory:</b> {system_info['memory']}"
            f" &nbsp; | &nbsp; <b>Total Storage:</b> "
            f"{system_info['storage']}"
        )

        self.system_details_label.setText(details)

    def load_capacity_information(self):

        self.update_memory_graph()
        self.update_storage_graph()

    def update_memory_graph(self):

        memory = get_memory_details()

        used = memory["used"]
        available = memory["available"]
        total = memory["total"]

        self.memory_used_bar.setOpts(height=[used])
        self.memory_available_bar.setOpts(
            height=[available]
        )

        self.memory_graph.value_label.setText(
            f"{used:.1f} / {total:.1f} GB"
        )

        self.memory_graph.plot.setYRange(
            0,
            max(total * 1.15, 1),
        )

    def update_storage_graph(self):

        storage = get_storage_details()

        used = storage["used"]
        free = storage["free"]
        total = storage["total"]

        self.storage_used_bar.setOpts(height=[used])
        self.storage_free_bar.setOpts(height=[free])

        self.storage_graph.value_label.setText(
            f"{used:.1f} / {total:.1f} GB"
        )

        self.storage_graph.plot.setYRange(
            0,
            max(total * 1.15, 1),
        )

    def update_change_indicator(
        self,
        label,
        current_value,
        previous_value,
    ):

        if previous_value is None:
            label.setText("—")
            label.setStyleSheet("color: #8996b5;")
            return

        difference = current_value - previous_value

        if difference > 0:
            label.setText(f"▲ {difference:.1f}")
            label.setStyleSheet("color: #00d6a0;")

        elif difference < 0:
            label.setText(f"▼ {abs(difference):.1f}")
            label.setStyleSheet("color: #ff5c7a;")

        else:
            label.setText("— 0.0")
            label.setStyleSheet("color: #8996b5;")

    def init_monitoring(self):

        self.previous_network_counters = get_network_counters()
        self.previous_network_time = time.monotonic()

        self.monitor_timer = QTimer(self)
        self.monitor_timer.timeout.connect(
            self.update_live_metrics
        )

        self.update_live_metrics()
        self.monitor_timer.start(1000)

        self.capacity_timer = QTimer(self)
        self.capacity_timer.timeout.connect(
            self.load_capacity_information
        )

        self.capacity_timer.start(10000)

    def update_live_metrics(self):

        # CPU

        cpu_usage = get_cpu_usage()

        self.cpu_card.value_label.setText(
            f"{cpu_usage:.1f}%"
        )

        self.cpu_card.subtitle_label.setText(
            "Processor utilization"
        )

        self.update_change_indicator(
            self.cpu_card.change_label,
            cpu_usage,
            self.previous_cpu_usage,
        )

        self.cpu_graph.value_label.setText(
            f"{cpu_usage:.1f}%"
        )

        self.cpu_history.append(cpu_usage)

        cpu_x = list(
            range(-len(self.cpu_history) + 1, 1)
        )

        self.cpu_curve.setData(
            cpu_x,
            list(self.cpu_history),
        )

        self.previous_cpu_usage = cpu_usage

        # Memory

        memory_usage = get_memory_usage()

        self.memory_card.value_label.setText(
            f"{memory_usage:.1f}%"
        )

        self.memory_card.subtitle_label.setText(
            "RAM utilization"
        )

        self.update_change_indicator(
            self.memory_card.change_label,
            memory_usage,
            self.previous_memory_usage,
        )

        self.previous_memory_usage = memory_usage

        # Storage

        storage_usage = get_system_drive_usage()

        if storage_usage is not None:
            self.storage_card.value_label.setText(
                f"{storage_usage:.1f}%"
            )
        else:
            self.storage_card.value_label.setText("N/A")

        self.storage_card.subtitle_label.setText(
            "System drive utilization"
        )

        # Network

        current_counters = get_network_counters()
        current_time = time.monotonic()

        elapsed = max(
            current_time - self.previous_network_time,
            0.001,
        )

        download_speed = (
            current_counters["bytes_recv"]
            - self.previous_network_counters["bytes_recv"]
        ) / elapsed

        upload_speed = (
            current_counters["bytes_sent"]
            - self.previous_network_counters["bytes_sent"]
        ) / elapsed

        download_speed = max(download_speed, 0) / (1024 ** 2)
        upload_speed = max(upload_speed, 0) / (1024 ** 2)

        self.download_history.append(download_speed)
        self.upload_history.append(upload_speed)

        self.network_card.value_label.setText(
            f"↓ {download_speed:.2f} / ↑ {upload_speed:.2f}"
        )

        self.network_card.subtitle_label.setText(
            "Download / Upload (MB/s)"
        )

        self.network_graph.value_label.setText(
            f"↓ {download_speed:.2f}  "
            f"↑ {upload_speed:.2f} MB/s"
        )

        network_x = list(
            range(-len(self.download_history) + 1, 1)
        )

        self.download_curve.setData(
            network_x,
            list(self.download_history),
        )

        self.upload_curve.setData(
            network_x,
            list(self.upload_history),
        )

        self.previous_network_counters = current_counters
        self.previous_network_time = current_time