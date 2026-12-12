from collections import deque

import pyqtgraph as pg
from core.graphics import get_gpu_devices
from PySide6.QtCore import Qt, QTimer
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


class GraphicsPage(QWidget):

    def __init__(self):
        super().__init__()

        self.history_length = 60
        self.gpu_panels = {}

        self.init_ui()
        self.initialize_monitoring()

    # --------------------------------------------------
    # Background
    # --------------------------------------------------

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

    # --------------------------------------------------
    # UI
    # --------------------------------------------------

    def init_ui(self):

        self.setObjectName("graphics_page")

        self.setStyleSheet("""
            #graphics_page {
                background-color: #050a18;
            }

            #graphics_content {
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

            #gpu_name {
                color: #dbeafe;
                font-size: 14px;
                font-weight: bold;
                background: transparent;
            }

            #metric_title {
                color: #aab8d8;
                font-size: 11px;
                background: transparent;
            }

            #metric_value {
                color: #ffffff;
                font-size: 21px;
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
        content.setObjectName("graphics_content")

        main_layout = QVBoxLayout(content)

        main_layout.setContentsMargins(
            5, 5, 10, 15
        )

        main_layout.setSpacing(18)

        # Page heading

        # Page heading and live monitoring badge

        header_layout = QHBoxLayout()

        heading = QLabel("GPU Monitoring")
        heading.setObjectName("section_title")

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

        header_layout.addWidget(heading)
        header_layout.addStretch()

        header_layout.addWidget(
            self.live_badge,
            alignment=Qt.AlignmentFlag.AlignTop,
        )

        main_layout.addLayout(header_layout)

        # GPU panels

        self.gpu_layout = QGridLayout()
        self.gpu_layout.setSpacing(14)

        main_layout.addLayout(self.gpu_layout)

        # Information note

        note_panel = QFrame()
        note_panel.setObjectName("panel")

        note_layout = QVBoxLayout(note_panel)

        note_layout.setContentsMargins(
            18, 14, 18, 14
        )

        note_title = QLabel("Monitoring Information")
        note_title.setObjectName("panel_title")

        note_text = QLabel(
            "GPU sensor availability depends on the hardware "
            "and its power state. A suspended GPU may not expose "
            "live temperature, frequency or utilization readings. "
            "Unavailable readings are displayed as N/A."
        )

        note_text.setWordWrap(True)

        note_text.setStyleSheet("""
            color: #aab8d8;
            font-size: 12px;
            background: transparent;
        """)

        note_layout.addWidget(note_title)
        note_layout.addWidget(note_text)

        main_layout.addWidget(note_panel)

        main_layout.addStretch()

        scroll_area.setWidget(content)
        page_layout.addWidget(scroll_area)

    # --------------------------------------------------
    # GPU panel creation
    # --------------------------------------------------

    def create_gpu_panel(self, gpu):

        gpu["card"]

        panel = QFrame()
        panel.setObjectName("panel")

        layout = QVBoxLayout(panel)

        layout.setContentsMargins(
            18, 18, 18, 18
        )

        layout.setSpacing(15)

        # GPU heading

        name_label = QLabel(gpu["name"])
        name_label.setObjectName("gpu_name")
        name_label.setWordWrap(True)

        layout.addWidget(name_label)

        type_label = QLabel(gpu["type"])
        type_label.setStyleSheet("""
            color: #A78BFA;
            font-size: 12px;
            font-weight: bold;
            background: transparent;
        """)

        layout.addWidget(type_label)

        # Live metrics

        metrics_layout = QGridLayout()
        metrics_layout.setSpacing(12)

        metrics = {}

        metric_items = [
            ("Utilization", "utilization", "#A855F7"),
            ("Temperature", "temperature", "#F97316"),
            ("Clock Speed", "frequency", "#22D3EE"),
        ]

        for index, (title, key, color) in enumerate(
            metric_items
        ):

            metric_box = QFrame()
            metric_box.setStyleSheet("""
                QFrame {
                    background-color: #182440;
                    border: 1px solid #2b3b60;
                    border-radius: 10px;
                }
            """)

            metric_layout = QVBoxLayout(metric_box)

            metric_layout.setContentsMargins(
                12, 11, 12, 11
            )

            metric_layout.setSpacing(7)

            title_label = QLabel(title)
            title_label.setObjectName("metric_title")

            value_label = QLabel("--")
            value_label.setObjectName("metric_value")

            value_label.setStyleSheet(
                f"color: {color};"
            )

            metric_layout.addWidget(title_label)
            metric_layout.addWidget(value_label)

            metrics_layout.addWidget(
                metric_box, 0, index
            )

            metrics[key] = value_label

        layout.addLayout(metrics_layout)

        # Memory section

        memory_title = QLabel("Graphics Memory")
        memory_title.setObjectName("panel_title")

        layout.addWidget(memory_title)

        memory_bars = {}

        memory_items = [
            ("Dedicated VRAM", "vram"),
            ("Shared Graphics Memory", "gtt"),
        ]

        for title, key in memory_items:

            title_label = QLabel(title)
            title_label.setObjectName("detail_label")

            value_label = QLabel("--")
            value_label.setObjectName("detail_value")

            progress = QProgressBar()
            progress.setRange(0, 100)
            progress.setValue(0)
            progress.setTextVisible(False)

            progress.setFixedHeight(10)

            progress.setStyleSheet("""
                QProgressBar {
                    background-color: #263451;
                    border: none;
                    border-radius: 5px;
                }

                QProgressBar::chunk {
                    background-color: #A855F7;
                    border-radius: 5px;
                }
            """)

            layout.addWidget(title_label)
            layout.addWidget(value_label)
            layout.addWidget(progress)

            memory_bars[key] = {
                "value": value_label,
                "progress": progress,
            }

        # Performance history

        history_title = QLabel("GPU Utilization History")
        history_title.setObjectName("panel_title")

        layout.addWidget(history_title)

        history_value = QLabel("--")
        history_value.setStyleSheet("""
            color: #A855F7;
            font-size: 24px;
            font-weight: bold;
            background: transparent;
        """)

        layout.addWidget(history_value)

        history_plot = pg.PlotWidget()

        history_plot.setBackground("#111a32")

        history_plot.setMouseEnabled(
            x=False,
            y=False,
        )

        history_plot.setLabel(
            "left",
            "GPU Utilization (%)",
            color="#AAB8D8",
        )

        history_plot.setLabel(
            "bottom",
            "Time (seconds)",
            color="#AAB8D8",
        )

        history_plot.showGrid(
            x=True,
            y=True,
            alpha=0.18,
        )

        history_plot.setYRange(0, 100)
        history_plot.setXRange(-59, 0)

        history_plot.hideButtons()

        history_curve = history_plot.plot(
            pen=pg.mkPen(
                "#A855F7",
                width=2.5,
            )
        )

        layout.addWidget(history_plot)

        # Hardware details

        details_title = QLabel("Hardware Details")
        details_title.setObjectName("panel_title")

        layout.addWidget(details_title)

        details_grid = QGridLayout()
        details_grid.setHorizontalSpacing(20)
        details_grid.setVerticalSpacing(12)

        details = {}

        detail_items = [
            ("Architecture", "architecture"),
            ("Driver", "driver"),
            ("Power State", "power_state"),
            ("PCI Device ID", "pci_id"),
        ]

        for index, (title, key) in enumerate(
            detail_items
        ):

            item_layout = QVBoxLayout()
            item_layout.setSpacing(4)

            title_label = QLabel(title)
            title_label.setObjectName("detail_label")

            value_label = QLabel("--")
            value_label.setObjectName("detail_value")

            value_label.setWordWrap(True)

            item_layout.addWidget(title_label)
            item_layout.addWidget(value_label)

            details_grid.addLayout(
                item_layout,
                index // 2,
                index % 2,
            )

            details[key] = value_label

        layout.addLayout(details_grid)

        return {
            "panel": panel,
            "metrics": metrics,
            "memory": memory_bars,
            "history_value": history_value,
            "history_plot": history_plot,
            "history_curve": history_curve,
            "history": deque(
                maxlen=self.history_length
            ),
            "details": details,
        }

    # --------------------------------------------------
    # Monitoring
    # --------------------------------------------------

    def initialize_monitoring(self):

        self.update_gpu_data()

        self.monitor_timer = QTimer(self)

        self.monitor_timer.timeout.connect(
            self.update_gpu_data
        )

        self.monitor_timer.start(1000)

    def update_gpu_data(self):

        devices = get_gpu_devices()

        # Create panels when GPUs are first detected

        if not self.gpu_panels:

            if not devices:

                no_gpu = QLabel(
                    "No supported GPU monitoring devices detected."
                )

                no_gpu.setStyleSheet("""
                    color: #aab8d8;
                    font-size: 14px;
                    background: transparent;
                """)

                self.gpu_layout.addWidget(no_gpu, 0, 0)
                return

            for index, gpu in enumerate(devices):

                gpu_panel = self.create_gpu_panel(gpu)

                self.gpu_panels[gpu["card"]] = gpu_panel

                self.gpu_layout.addWidget(
                    gpu_panel["panel"],
                    index // 2,
                    index % 2,
                )

        # Update existing GPU panels

        for gpu in devices:

            card_id = gpu["card"]

            if card_id not in self.gpu_panels:
                continue

            panel = self.gpu_panels[card_id]

            self.update_gpu_panel(
                panel,
                gpu,
            )

    # --------------------------------------------------
    # Individual GPU updates
    # --------------------------------------------------

    def update_gpu_panel(self, panel, gpu):

        metrics = panel["metrics"]

        utilization = gpu["utilization"]
        temperatures = gpu["temperatures"]
        frequency = gpu["frequency"]

        # Utilization

        if utilization is None:

            metrics["utilization"].setText("N/A")

            history_value = "N/A"
            history_point = float("nan")

        else:

            metrics["utilization"].setText(
                f"{utilization}%"
            )

            history_value = f"{utilization}%"
            history_point = utilization

        # Temperature

        if temperatures:

            temperature = max(
                temperatures.values()
            )

            metrics["temperature"].setText(
                f"{temperature:.1f} °C"
            )

        else:

            metrics["temperature"].setText("N/A")

        # Frequency

        if frequency is not None:

            metrics["frequency"].setText(
                f"{frequency:.0f} MHz"
            )

        else:

            metrics["frequency"].setText("N/A")

        # Memory

        memory = gpu["memory"]

        self.update_memory_bar(
            panel["memory"]["vram"],
            memory["vram_used"],
            memory["vram_total"],
        )

        self.update_memory_bar(
            panel["memory"]["gtt"],
            memory["gtt_used"],
            memory["gtt_total"],
        )

        # Utilization history

        history = panel["history"]

        history.append(history_point)

        x_values = list(
            range(
                -len(history) + 1,
                1,
            )
        )

        panel["history_curve"].setData(
            x_values,
            list(history),
        )

        panel["history_value"].setText(
            history_value
        )

        # Hardware details

        for key, label in panel["details"].items():

            value = gpu.get(key)

            if value is None:
                label.setText("N/A")

            elif key == "power_state":
                label.setText(
                    str(value).capitalize()
                )

            else:
                label.setText(str(value))

    # --------------------------------------------------
    # Memory bar updates
    # --------------------------------------------------

    def update_memory_bar(
        self,
        memory_bar,
        used_bytes,
        total_bytes,
    ):

        if (
            used_bytes is None
            or total_bytes is None
            or total_bytes <= 0
        ):

            memory_bar["value"].setText("N/A")
            memory_bar["progress"].setValue(0)

            return

        used_gb = used_bytes / (1024 ** 3)
        total_gb = total_bytes / (1024 ** 3)

        percentage = (
            used_bytes / total_bytes
        ) * 100

        memory_bar["value"].setText(
            f"{used_gb:.2f} GB / {total_gb:.2f} GB"
            f"    ({percentage:.1f}%)"
        )

        memory_bar["progress"].setValue(
            int(percentage)
        )