from collections import deque

import pyqtgraph as pg
from core.system import (
    get_memory_statistics,
    get_swap_details,
)
from PySide6.QtCore import QRectF, Qt, QTimer
from PySide6.QtGui import (
    QColor,
    QPainter,
    QPainterPath,
    QPen,
)
from PySide6.QtWidgets import (
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QProgressBar,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)


class DonutChart(QWidget):

    def __init__(self):
        super().__init__()

        self.used = 0
        self.available = 0
        self.total = 0

        self.setMinimumSize(220, 220)

    def update_values(self, used, available, total):

        self.used = used
        self.available = available
        self.total = total

        self.update()

    def paintEvent(self, event):

        painter = QPainter(self)
        painter.setRenderHint(
            QPainter.RenderHint.Antialiasing
        )

        size = min(self.width(), self.height()) - 35

        rect = QRectF(
            (self.width() - size) / 2,
            (self.height() - size) / 2,
            size,
            size,
        )

        pen = QPen()
        pen.setWidth(20)
        pen.setCapStyle(Qt.PenCapStyle.FlatCap)

        pen.setColor(QColor("#263451"))
        painter.setPen(pen)

        painter.drawArc(
            rect,
            0,
            360 * 16,
        )

        if self.total > 0:

            used_angle = int(
                (self.used / self.total) * 360 * 16
            )

            pen.setColor(QColor("#A855F7"))
            painter.setPen(pen)

            painter.drawArc(
                rect,
                90 * 16,
                -used_angle,
            )

        painter.setPen(QColor("#FFFFFF"))

        painter.setFont(
            painter.font()
        )

        center_x = self.width() / 2
        center_y = self.height() / 2

        painter.drawText(
            QRectF(
                center_x - 65,
                center_y - 25,
                130,
                35,
            ),
            Qt.AlignmentFlag.AlignCenter,
            f"{self.used:.1f} GB",
        )

        painter.setPen(QColor("#AAB8D8"))

        painter.drawText(
            QRectF(
                center_x - 65,
                center_y + 12,
                130,
                25,
            ),
            Qt.AlignmentFlag.AlignCenter,
            "RAM USED",
        )

        painter.end()


class MemoryPage(QWidget):

    def __init__(self):
        super().__init__()

        self.history_length = 60

        self.memory_history = deque(
            maxlen=self.history_length
        )

        self.init_ui()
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
            QColor("#050a18"),
        )

        # Purple glow

        purple_path = QPainterPath()
        purple_path.moveTo(width, 0)

        purple_path.cubicTo(
            width * 0.65, height * 0.05,
            width * 0.75, height * 0.35,
            width, height * 0.30,
        )

        painter.setPen(
            QPen(QColor(91, 35, 190, 45), 180)
        )

        painter.drawPath(purple_path)

        # Blue glow

        blue_path = QPainterPath()
        blue_path.moveTo(0, height * 0.65)

        blue_path.cubicTo(
            width * 0.20, height * 0.50,
            width * 0.30, height * 0.90,
            width * 0.55, height,
        )

        painter.setPen(
            QPen(QColor(0, 75, 255, 35), 150)
        )

        painter.drawPath(blue_path)

        painter.end()

    def init_ui(self):

        self.setObjectName("memory_page")

        self.setStyleSheet("""
            #memory_page {
                background-color: #050a18;
            }

            #memory_content {
                background: transparent;
            }

            #memory_card {
                background-color: #111a32;
                border: 1px solid #35436b;
                border-radius: 16px;
            }

            #card_title {
                color: #b8c4e3;
                font-size: 12px;
                font-weight: bold;
                background: transparent;
            }

            #card_value {
                color: #ffffff;
                font-size: 25px;
                font-weight: bold;
                background: transparent;
            }

            #card_subtitle {
                color: #91a2ca;
                font-size: 11px;
                background: transparent;
            }

            #section_title {
                color: #e5eaff;
                font-size: 16px;
                font-weight: bold;
                background: transparent;
            }

            #panel {
                background-color: #111a32;
                border: 1px solid #35436b;
                border-radius: 16px;
            }

            #panel_title {
                color: #ffffff;
                font-size: 15px;
                font-weight: bold;
                background: transparent;
            }

            #detail_label {
                color: #aab8d8;
                font-size: 12px;
                background: transparent;
            }

            #detail_value {
                color: #ffffff;
                font-size: 13px;
                font-weight: bold;
                background: transparent;
            }

            #legend_dot {
                font-size: 17px;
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
        scroll_area.setFrameShape(
            QFrame.Shape.NoFrame
        )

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
        content.setObjectName("memory_content")

        main_layout = QVBoxLayout(content)

        main_layout.setContentsMargins(
            5, 5, 10, 15
        )

        main_layout.setSpacing(18)

        # Memory overview cards

        # Page heading and live monitoring badge

        header_layout = QHBoxLayout()

        overview_title = QLabel("Memory Overview")
        overview_title.setObjectName("section_title")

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

        header_layout.addWidget(overview_title)
        header_layout.addStretch()

        header_layout.addWidget(
            self.live_badge,
            alignment=Qt.AlignmentFlag.AlignTop,
        )

        main_layout.addLayout(header_layout)

        cards_layout = QGridLayout()
        cards_layout.setSpacing(12)

        self.total_card = self.create_card(
            "Total RAM",
            "#A855F7",
        )

        self.used_card = self.create_card(
            "Used RAM",
            "#3B82F6",
        )

        self.available_card = self.create_card(
            "Available RAM",
            "#22C55E",
        )

        self.usage_card = self.create_card(
            "Memory Utilization",
            "#F97316",
        )

        cards_layout.addWidget(
            self.total_card, 0, 0
        )

        cards_layout.addWidget(
            self.used_card, 0, 1
        )

        cards_layout.addWidget(
            self.available_card, 0, 2
        )

        cards_layout.addWidget(
            self.usage_card, 0, 3
        )

        for column in range(4):
            cards_layout.setColumnStretch(
                column, 1
            )

        main_layout.addLayout(cards_layout)

        # RAM composition and usage history

        visualization_layout = QGridLayout()
        visualization_layout.setSpacing(14)

        # Composition panel

        composition_panel = QFrame()
        composition_panel.setObjectName("panel")

        composition_layout = QVBoxLayout(
            composition_panel
        )

        composition_layout.setContentsMargins(
            18, 18, 18, 18
        )

        composition_layout.setSpacing(12)

        composition_title = QLabel(
            "Memory Composition"
        )

        composition_title.setObjectName(
            "panel_title"
        )

        composition_layout.addWidget(
            composition_title
        )

        self.donut_chart = DonutChart()

        composition_layout.addWidget(
            self.donut_chart,
            alignment=Qt.AlignmentFlag.AlignCenter,
        )

        legend_layout = QHBoxLayout()

        used_legend = QLabel(
            "● Used Memory"
        )

        used_legend.setStyleSheet(
            "color: #A855F7; font-size: 12px;"
        )

        available_legend = QLabel(
            "● Available Memory"
        )

        available_legend.setStyleSheet(
            "color: #22C55E; font-size: 12px;"
        )

        legend_layout.addWidget(used_legend)
        legend_layout.addStretch()
        legend_layout.addWidget(available_legend)

        composition_layout.addLayout(
            legend_layout
        )

        # Usage history panel

        history_panel = QFrame()
        history_panel.setObjectName("panel")

        history_layout = QVBoxLayout(history_panel)

        history_layout.setContentsMargins(
            18, 18, 18, 18
        )

        history_layout.setSpacing(12)

        history_title = QLabel(
            "Memory Usage History"
        )

        history_title.setObjectName(
            "panel_title"
        )

        history_layout.addWidget(history_title)

        self.history_value = QLabel("--%")

        self.history_value.setStyleSheet("""
            color: #A855F7;
            font-size: 25px;
            font-weight: bold;
            background: transparent;
        """)

        history_layout.addWidget(
            self.history_value
        )

        self.history_plot = pg.PlotWidget()

        self.history_plot.setMouseEnabled(
            x=False,
            y=False,
        )

        self.history_plot.setBackground(
            "#111a32"
        )

        self.history_plot.setLabel(
            "left",
            "Memory Usage (%)",
            color="#AAB8D8",
        )

        self.history_plot.setLabel(
            "bottom",
            "Time (seconds)",
            color="#AAB8D8",
        )

        self.history_plot.showGrid(
            x=True,
            y=True,
            alpha=0.18,
        )

        self.history_plot.setYRange(
            0, 100
        )

        self.history_plot.setXRange(
            -59, 0
        )

        self.history_plot.hideButtons()

        self.history_curve = (
            self.history_plot.plot(
                pen=pg.mkPen(
                    "#A855F7",
                    width=2.5,
                )
            )
        )

        history_layout.addWidget(
            self.history_plot
        )

        visualization_layout.addWidget(
            composition_panel, 0, 0
        )

        visualization_layout.addWidget(
            history_panel, 0, 1
        )

        visualization_layout.setColumnStretch(
            0, 1
        )

        visualization_layout.setColumnStretch(
            1, 2
        )

        main_layout.addLayout(
            visualization_layout
        )

        # Detailed memory breakdown

        breakdown_panel = QFrame()
        breakdown_panel.setObjectName("panel")

        breakdown_layout = QVBoxLayout(
            breakdown_panel
        )

        breakdown_layout.setContentsMargins(
            20, 18, 20, 18
        )

        breakdown_layout.setSpacing(14)

        breakdown_title = QLabel(
            "Detailed Memory Breakdown"
        )

        breakdown_title.setObjectName(
            "panel_title"
        )

        breakdown_layout.addWidget(
            breakdown_title
        )

        self.breakdown_labels = {}

        breakdown_items = [
            ("Active Memory", "active"),
            ("Inactive Memory", "inactive"),
            ("Cached Memory", "cached"),
            ("Buffers", "buffers"),
            ("Shared Memory", "shared"),
            ("Slab Memory", "slab"),
        ]

        breakdown_grid = QGridLayout()
        breakdown_grid.setHorizontalSpacing(40)
        breakdown_grid.setVerticalSpacing(16)

        for index, (title, key) in enumerate(
            breakdown_items
        ):

            item_layout = QVBoxLayout()
            item_layout.setSpacing(5)

            title_label = QLabel(title)
            title_label.setObjectName(
                "detail_label"
            )

            value_label = QLabel("--")
            value_label.setObjectName(
                "detail_value"
            )

            item_layout.addWidget(title_label)
            item_layout.addWidget(value_label)

            breakdown_grid.addLayout(
                item_layout,
                index // 3,
                index % 3,
            )

            self.breakdown_labels[key] = (
                value_label
            )

        breakdown_layout.addLayout(
            breakdown_grid
        )

        main_layout.addWidget(
            breakdown_panel
        )

        # Swap memory

        swap_panel = QFrame()
        swap_panel.setObjectName("panel")

        swap_layout = QVBoxLayout(swap_panel)

        swap_layout.setContentsMargins(
            20, 18, 20, 18
        )

        swap_layout.setSpacing(14)

        swap_title = QLabel("Swap Memory")

        swap_title.setObjectName(
            "panel_title"
        )

        swap_layout.addWidget(swap_title)

        self.swap_usage_label = QLabel(
            "Loading swap information..."
        )

        self.swap_usage_label.setObjectName(
            "detail_value"
        )

        swap_layout.addWidget(
            self.swap_usage_label
        )

        self.swap_progress = QProgressBar()

        self.swap_progress.setRange(0, 100)
        self.swap_progress.setValue(0)
        self.swap_progress.setTextVisible(True)

        self.swap_progress.setStyleSheet("""
            QProgressBar {
                background-color: #263451;
                border: none;
                border-radius: 6px;
                height: 13px;
                text-align: center;
                color: white;
            }

            QProgressBar::chunk {
                background-color: #22D3EE;
                border-radius: 6px;
            }
        """)

        swap_layout.addWidget(
            self.swap_progress
        )

        self.swap_details_label = QLabel("--")

        self.swap_details_label.setObjectName(
            "detail_label"
        )

        swap_layout.addWidget(
            self.swap_details_label
        )

        main_layout.addWidget(swap_panel)

        scroll_area.setWidget(content)

        page_layout.addWidget(scroll_area)

    def create_card(self, title, color):

        card = QFrame()
        card.setObjectName("memory_card")

        layout = QVBoxLayout(card)

        layout.setContentsMargins(
            16, 15, 16, 15
        )

        layout.setSpacing(9)

        title_label = QLabel(title)

        title_label.setObjectName(
            "card_title"
        )

        value_label = QLabel("--")

        value_label.setObjectName(
            "card_value"
        )

        value_label.setStyleSheet(
            f"color: {color};"
        )

        subtitle_label = QLabel(
            "Waiting for data"
        )

        subtitle_label.setObjectName(
            "card_subtitle"
        )

        layout.addWidget(title_label)
        layout.addWidget(value_label)
        layout.addWidget(subtitle_label)

        card.value_label = value_label
        card.subtitle_label = subtitle_label

        return card

    def initialize_monitoring(self):

        self.update_memory_data()

        self.monitor_timer = QTimer(self)

        self.monitor_timer.timeout.connect(
            self.update_memory_data
        )

        self.monitor_timer.start(1000)

    def update_memory_data(self):

        memory = get_memory_statistics()
        swap = get_swap_details()

        # Memory overview

        total = memory["total"]
        used = memory["used"]
        available = memory["available"]
        percent = memory["percent"]

        self.total_card.value_label.setText(
            f"{total:.2f} GB"
        )

        self.total_card.subtitle_label.setText(
            "Installed physical memory"
        )

        self.used_card.value_label.setText(
            f"{used:.2f} GB"
        )

        self.used_card.subtitle_label.setText(
            "Currently occupied memory"
        )

        self.available_card.value_label.setText(
            f"{available:.2f} GB"
        )

        self.available_card.subtitle_label.setText(
            "Memory available to applications"
        )

        self.usage_card.value_label.setText(
            f"{percent:.1f}%"
        )

        self.usage_card.subtitle_label.setText(
            "Physical memory utilization"
        )

        # Memory composition

        self.donut_chart.update_values(
            used,
            available,
            total,
        )

        # Memory usage history

        self.memory_history.append(percent)

        x_values = list(
            range(
                -len(self.memory_history) + 1,
                1,
            )
        )

        self.history_curve.setData(
            x_values,
            list(self.memory_history),
        )

        self.history_value.setText(
            f"{percent:.1f}%"
        )

        # Detailed memory breakdown

        for key, label in (
            self.breakdown_labels.items()
        ):

            value = memory.get(key)

            if value is None:
                label.setText("N/A")
            else:
                label.setText(
                    f"{value:.2f} GB"
                )

        # Swap memory

        swap_total = swap["total"]
        swap_used = swap["used"]
        swap_free = swap["free"]
        swap_percent = swap["percent"]

        self.swap_usage_label.setText(
            f"{swap_used:.2f} GB used "
            f"out of {swap_total:.2f} GB"
        )

        self.swap_progress.setValue(
            int(swap_percent)
        )

        self.swap_details_label.setText(
            f"Free: {swap_free:.2f} GB"
            f"    |    "
            f"Utilization: {swap_percent:.1f}%"
        )