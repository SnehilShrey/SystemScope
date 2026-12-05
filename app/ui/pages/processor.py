import platform
from collections import deque

import pyqtgraph as pg
from core.cpu import (
    get_cpu_cores,
    get_cpu_frequency_details,
    get_cpu_load_average,
    get_cpu_per_core_usage,
    get_cpu_statistics,
    get_cpu_temperature,
    get_cpu_times,
    get_cpu_usage,
    get_processor_name,
)
from PySide6.QtCore import QPointF, Qt, QTimer
from PySide6.QtGui import (
    QColor,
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
from ui.pages.overview import GraphPanel, MetricCard


class ProcessorPage(QWidget):

    def __init__(self):
        super().__init__()

        self.history_length = 60

        self.cpu_history = deque(maxlen=self.history_length)
        self.frequency_history = deque(
            maxlen=self.history_length
        )

        self.per_core_history = []

        self.init_ui()
        self.load_processor_information()
        self.initialize_monitoring()

    def paintEvent(self, event):

        painter = QPainter(self)
        painter.setRenderHint(
            QPainter.RenderHint.Antialiasing
        )

        width = self.width()
        height = self.height()

        painter.fillRect(
            self.rect(),
            QColor("#050a18")
        )

        purple_glow = QRadialGradient(
            QPointF(width * 0.95, height * 0.02),
            width * 0.65,
        )

        purple_glow.setColorAt(
            0, QColor(91, 35, 190, 100)
        )
        purple_glow.setColorAt(
            0.45, QColor(48, 35, 130, 45)
        )
        purple_glow.setColorAt(
            1, QColor(5, 10, 24, 0)
        )

        painter.fillRect(self.rect(), purple_glow)

        blue_glow = QRadialGradient(
            QPointF(width * 0.02, height * 0.78),
            width * 0.65,
        )

        blue_glow.setColorAt(
            0, QColor(0, 75, 255, 105)
        )
        blue_glow.setColorAt(
            0.45, QColor(0, 55, 180, 45)
        )
        blue_glow.setColorAt(
            1, QColor(5, 10, 24, 0)
        )

        painter.fillRect(self.rect(), blue_glow)

        left_curve = QPainterPath()
        left_curve.moveTo(0, height * 0.78)

        left_curve.cubicTo(
            width * 0.12, height * 0.65,
            width * 0.20, height * 0.55,
            width * 0.38, height * 0.58,
        )

        painter.setPen(
            QPen(QColor(0, 75, 255, 18), 100)
        )
        painter.drawPath(left_curve)

        painter.setPen(
            QPen(QColor(0, 105, 255, 30), 48)
        )
        painter.drawPath(left_curve)

        painter.setPen(
            QPen(QColor(25, 115, 255, 65), 3)
        )
        painter.drawPath(left_curve)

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

        painter.setPen(
            QPen(QColor(35, 45, 220, 35), 75)
        )
        painter.drawPath(top_curve)

        painter.setPen(
            QPen(QColor(65, 55, 235, 65), 3)
        )
        painter.drawPath(top_curve)

        painter.end()

    def init_ui(self):

        self.setObjectName("processor_page")

        self.setStyleSheet("""
            #processor_page {
                background-color: #050a18;
            }

            #processor_content {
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

            #processor_panel {
                background-color: #151b38;
                border: 1px solid #414b80;
                border-radius: 16px;
            }

            #processor_name {
                color: #ffffff;
                font-size: 18px;
                font-weight: bold;
                background: transparent;
            }

            #processor_details {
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

            #statistics_panel {
                background-color: #111a32;
                border: 1px solid #35436b;
                border-radius: 16px;
            }

            #stat_label {
                color: #aab8d8;
                font-size: 12px;
                background: transparent;
            }

            #stat_value {
                color: #ffffff;
                font-size: 17px;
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
        content.setObjectName("processor_content")

        main_layout = QVBoxLayout(content)
        main_layout.setContentsMargins(5, 5, 10, 15)
        main_layout.setSpacing(18)

        # Heading

        # Heading and live monitoring badge

        header_layout = QHBoxLayout()

        heading_layout = QVBoxLayout()
        heading_layout.setSpacing(4)

        heading = QLabel("CPU Performance")
        heading.setObjectName("page_heading")

        subheading = QLabel(
            "Monitor CPU performance and activity."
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

        # Processor information

        processor_panel = QFrame()
        processor_panel.setObjectName("processor_panel")

        processor_layout = QVBoxLayout(processor_panel)
        processor_layout.setContentsMargins(20, 16, 20, 16)
        processor_layout.setSpacing(8)

        self.processor_name_label = QLabel(
            "Detecting processor..."
        )
        self.processor_name_label.setObjectName(
            "processor_name"
        )

        self.processor_details_label = QLabel(
            "Loading processor information..."
        )
        self.processor_details_label.setObjectName(
            "processor_details"
        )
        self.processor_details_label.setWordWrap(True)

        processor_layout.addWidget(
            self.processor_name_label
        )
        processor_layout.addWidget(
            self.processor_details_label
        )

        main_layout.addWidget(processor_panel)

        # Live performance cards

        section_title = QLabel("Live Performance")
        section_title.setObjectName("section_title")

        main_layout.addWidget(section_title)

        cards_layout = QGridLayout()
        cards_layout.setSpacing(12)

        self.cpu_card = MetricCard(
            "CPU Utilization",
            "▦",
            "#ff9f43",
            [18, 22, 20, 27, 24, 31, 28, 34,
             30, 37, 33, 41, 38, 44, 40, 48],
        )

        self.frequency_card = MetricCard(
            "CPU Frequency",
            "ϟ",
            "#22D3EE",
            [45, 48, 46, 52, 50, 55, 53, 58,
             55, 61, 58, 64, 62, 68, 65, 70],
        )

        self.temperature_card = MetricCard(
            "CPU Temperature",
            "°",
            "#F97316",
            [40, 42, 41, 44, 43, 46, 45, 48,
             46, 49, 47, 51, 49, 53, 51, 55],
        )

        self.load_card = MetricCard(
            "Load Average",
            "≋",
            "#A855F7",
            [20, 23, 22, 27, 25, 29, 27, 32,
             30, 35, 32, 38, 36, 40, 38, 43],
        )

        cards_layout.addWidget(self.cpu_card, 0, 0)
        cards_layout.addWidget(self.frequency_card, 0, 1)
        cards_layout.addWidget(self.temperature_card, 0, 2)
        cards_layout.addWidget(self.load_card, 0, 3)

        for column in range(4):
            cards_layout.setColumnStretch(column, 1)

        main_layout.addLayout(cards_layout)

        # Performance graphs

        graph_heading = QLabel("CPU Performance")
        graph_heading.setObjectName("section_title")

        main_layout.addWidget(graph_heading)

        graphs_layout = QGridLayout()
        graphs_layout.setSpacing(14)

        self.cpu_graph = GraphPanel(
            "Overall CPU Utilization",
            "▦",
            "#ff9f43",
            "Time (seconds)",
            "Usage (%)",
        )

        self.core_graph = GraphPanel(
            "Per-Core Utilization",
            "▥",
            "#A855F7",
            "Time (seconds)",
            "Usage (%)",
        )

        self.frequency_graph = GraphPanel(
            "CPU Frequency",
            "ϟ",
            "#22D3EE",
            "Time (seconds)",
            "Frequency (MHz)",
        )

        self.times_graph = GraphPanel(
            "CPU Time Distribution",
            "◷",
            "#3B82F6",
            "CPU Time",
            "Percentage (%)",
        )

        graphs_layout.addWidget(self.cpu_graph, 0, 0)
        graphs_layout.addWidget(self.core_graph, 0, 1)
        graphs_layout.addWidget(self.frequency_graph, 1, 0)
        graphs_layout.addWidget(self.times_graph, 1, 1)

        graphs_layout.setColumnStretch(0, 1)
        graphs_layout.setColumnStretch(1, 1)

        main_layout.addLayout(graphs_layout)

        # CPU statistics

        statistics_heading = QLabel("CPU Statistics")
        statistics_heading.setObjectName("section_title")

        main_layout.addWidget(statistics_heading)

        statistics_panel = QFrame()
        statistics_panel.setObjectName("statistics_panel")

        statistics_layout = QGridLayout(statistics_panel)
        statistics_layout.setContentsMargins(20, 18, 20, 18)
        statistics_layout.setHorizontalSpacing(35)
        statistics_layout.setVerticalSpacing(18)

        self.statistics_labels = {}

        statistics = [
            ("Context Switches", "context_switches"),
            ("Interrupts", "interrupts"),
            ("Software Interrupts", "soft_interrupts"),
            ("User CPU Time", "user_cpu_time"),
        ]

        for index, (title, key) in enumerate(statistics):

            item_layout = QVBoxLayout()
            item_layout.setSpacing(5)

            title_label = QLabel(title)
            title_label.setObjectName("stat_label")

            value_label = QLabel("--")
            value_label.setObjectName("stat_value")

            item_layout.addWidget(title_label)
            item_layout.addWidget(value_label)

            statistics_layout.addLayout(
                item_layout,
                index // 2,
                index % 2,
            )

            self.statistics_labels[key] = value_label

        main_layout.addWidget(statistics_panel)

        scroll_area.setWidget(content)
        page_layout.addWidget(scroll_area)

        # Overall CPU graph

        self.cpu_curve = self.cpu_graph.plot.plot(
            pen=pg.mkPen("#ff9f43", width=2.5)
        )

        self.cpu_graph.plot.setYRange(0, 100)
        self.cpu_graph.plot.setXRange(-59, 0)

        # Per-core graph

        self.core_graph.plot.addLegend(
            offset=(-10, 10)
        )

        self.core_colors = [
            "#A855F7",
            "#3B82F6",
            "#22D3EE",
            "#F97316",
            "#22C55E",
            "#EC4899",
            "#EAB308",
            "#818CF8",
        ]

        # Frequency graph

        self.frequency_curve = (
            self.frequency_graph.plot.plot(
                pen=pg.mkPen("#22D3EE", width=2.5)
            )
        )

        self.frequency_graph.plot.setXRange(-59, 0)

        # CPU time distribution graph

        self.time_categories = [
            "User",
            "System",
            "Idle",
            "I/O Wait",
        ]

        self.time_colors = [
            "#3B82F6",
            "#A855F7",
            "#22C55E",
            "#F97316",
        ]

        self.time_bars = []

        for index, color in enumerate(self.time_colors):

            bar = pg.BarGraphItem(
                x=[index],
                height=[0],
                width=0.55,
                brush=color,
            )

            self.times_graph.plot.addItem(bar)
            self.time_bars.append(bar)

        self.times_graph.plot.getAxis(
            "bottom"
        ).setTicks([
            [
                (index, category)
                for index, category in enumerate(
                    self.time_categories
                )
            ]
        ])

        self.times_graph.plot.setYRange(0, 100)

    def load_processor_information(self):

        cores = get_cpu_cores()
        frequency = get_cpu_frequency_details()

        processor_name = get_processor_name()

        if not processor_name:
            processor_name = "Processor information unavailable"

        current = frequency["current"]
        minimum = frequency["minimum"]
        maximum = frequency["maximum"]

        current_text = (
            f"{current:.0f} MHz"
            if current is not None else "N/A"
        )

        minimum_text = (
            f"{minimum:.0f} MHz"
            if minimum is not None else "N/A"
        )

        maximum_text = (
            f"{maximum:.0f} MHz"
            if maximum is not None else "N/A"
        )

        self.processor_name_label.setText(
            processor_name
        )

        self.processor_details_label.setText(
            f"<b>Architecture:</b> {platform.machine()} "
            f"&nbsp; | &nbsp; "
            f"<b>Physical Cores:</b> {cores['physical']} "
            f"&nbsp; | &nbsp; "
            f"<b>Logical Processors:</b> {cores['logical']}"
            f"<br>"
            f"<b>Current Frequency:</b> {current_text} "
            f"&nbsp; | &nbsp; "
            f"<b>Minimum:</b> {minimum_text} "
            f"&nbsp; | &nbsp; "
            f"<b>Maximum:</b> {maximum_text}"
        )

    def initialize_monitoring(self):

        # Prime CPU measurements before starting the timer.

        get_cpu_usage()
        get_cpu_per_core_usage()
        get_cpu_times()

        self.update_monitoring()

        self.monitor_timer = QTimer(self)
        self.monitor_timer.timeout.connect(
            self.update_monitoring
        )
        self.monitor_timer.start(1000)

    def update_monitoring(self):

        # Overall CPU utilization

        cpu_usage = get_cpu_usage()

        self.cpu_card.value_label.setText(
            f"{cpu_usage:.1f}%"
        )

        self.cpu_card.subtitle_label.setText(
            "Total processor utilization"
        )

        self.cpu_graph.value_label.setText(
            f"{cpu_usage:.1f}%"
        )

        self.cpu_history.append(cpu_usage)

        x_values = list(
            range(-len(self.cpu_history) + 1, 1)
        )

        self.cpu_curve.setData(
            x_values,
            list(self.cpu_history),
        )

        # Per-core utilization

        per_core = get_cpu_per_core_usage()

        if not self.per_core_history:

            self.per_core_history = [
                deque(maxlen=self.history_length)
                for _ in per_core
            ]

            for index, usage in enumerate(per_core):

                color = self.core_colors[
                    index % len(self.core_colors)
                ]

                self.core_graph.plot.plot(
                    pen=pg.mkPen(color, width=2),
                    name=f"CPU {index + 1}",
                )

        for index, usage in enumerate(per_core):

            if index < len(self.per_core_history):
                self.per_core_history[index].append(usage)

        for index, curve in enumerate(
            self.core_graph.plot.listDataItems()
        ):

            if index < len(self.per_core_history):

                curve.setData(
                    list(
                        range(
                            -len(self.per_core_history[index]) + 1,
                            1,
                        )
                    ),
                    list(self.per_core_history[index]),
                )

        self.core_graph.value_label.setText(
            f"{len(per_core)} Logical CPUs"
        )

        # CPU frequency

        frequency = get_cpu_frequency_details()
        current_frequency = frequency["current"]

        if current_frequency is not None:

            self.frequency_card.value_label.setText(
                f"{current_frequency:.0f} MHz"
            )

            self.frequency_graph.value_label.setText(
                f"{current_frequency:.0f} MHz"
            )

            self.frequency_history.append(
                current_frequency
            )

            frequency_x = list(
                range(-len(self.frequency_history) + 1, 1)
            )

            self.frequency_curve.setData(
                frequency_x,
                list(self.frequency_history),
            )

        else:

            self.frequency_card.value_label.setText("N/A")
            self.frequency_graph.value_label.setText("N/A")

        self.frequency_card.subtitle_label.setText(
            "Current operating frequency"
        )

        # CPU temperature

        temperature = get_cpu_temperature()

        if temperature is not None:

            self.temperature_card.value_label.setText(
                f"{temperature:.1f} °C"
            )

            self.temperature_card.subtitle_label.setText(
                "Detected CPU temperature"
            )

        else:

            self.temperature_card.value_label.setText("N/A")

            self.temperature_card.subtitle_label.setText(
                "Sensor data unavailable"
            )

        # Load average

        load_average = get_cpu_load_average()

        if load_average:

            load_1 = load_average["1_minute"]
            load_5 = load_average["5_minutes"]
            load_15 = load_average["15_minutes"]

            self.load_card.value_label.setText(
                f"{load_1:.2f}"
            )

            self.load_card.subtitle_label.setText(
                f"5m: {load_5:.2f}  |  "
                f"15m: {load_15:.2f}"
            )

        else:

            self.load_card.value_label.setText("N/A")

            self.load_card.subtitle_label.setText(
                "Load average unavailable"
            )

        # CPU time distribution

        cpu_times = get_cpu_times()

        time_values = [
            cpu_times.get("user", 0),
            cpu_times.get("system", 0),
            cpu_times.get("idle", 0),
            cpu_times.get("iowait", 0),
        ]

        for bar, value in zip(
            self.time_bars,
            time_values,
        ):

            bar.setOpts(height=[value])

        self.times_graph.value_label.setText(
            f"User {time_values[0]:.1f}%  |  "
            f"System {time_values[1]:.1f}%"
        )

        # CPU statistics

        statistics = get_cpu_statistics()
        cpu_times = get_cpu_times()

        statistics["user_cpu_time"] = cpu_times.get("user")

        for key, label in self.statistics_labels.items():

            value = statistics.get(key)

            if value is None:
                label.setText("N/A")
            elif key == "user_cpu_time":
                label.setText(f"{value:.1f}%")
            else:
                label.setText(f"{value:,}")