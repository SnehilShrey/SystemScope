import time

import pyqtgraph as pg
from core.system import (
    get_disk_io_counters,
    get_storage_details,
    get_storage_partitions,
)
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QColor, QLinearGradient, QPainter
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


class StorageBackground(QWidget):
    """Paint the shared SystemScope background."""

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        painter.fillRect(
            self.rect(),
            QColor("#091426"),
        )

        gradient = QLinearGradient(
            0,
            0,
            self.width(),
            self.height(),
        )

        gradient.setColorAt(0.0, QColor("#111B3B"))
        gradient.setColorAt(0.5, QColor("#0B1830"))
        gradient.setColorAt(1.0, QColor("#10142D"))

        painter.fillRect(self.rect(), gradient)


class StorageStatCard(QFrame):
    """Compact storage summary card."""

    def __init__(self, title, accent):
        super().__init__()

        self.setObjectName("storageStatCard")
        self.setMinimumHeight(112)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 15, 18, 15)
        layout.setSpacing(8)

        self.title_label = QLabel(title)
        self.title_label.setStyleSheet(
            "color: #9FB3C8; font-size: 12px; font-weight: 600;"
        )

        self.value_label = QLabel("--")
        self.value_label.setStyleSheet(
            f"color: {accent}; font-size: 23px; font-weight: 700;"
        )

        self.subtitle_label = QLabel("")
        self.subtitle_label.setStyleSheet(
            "color: #71869F; font-size: 10px;"
        )

        layout.addWidget(self.title_label)
        layout.addWidget(self.value_label)
        layout.addWidget(self.subtitle_label)

        self.setStyleSheet("""
            QFrame#storageStatCard {
                background-color: rgba(22, 37, 63, 220);
                border: 1px solid rgba(111, 145, 190, 45);
                border-radius: 13px;
            }
        """)

    def update_value(self, value, subtitle=""):
        self.value_label.setText(value)
        self.subtitle_label.setText(subtitle)


class PartitionCard(QFrame):
    """Display information about one storage partition."""

    def __init__(self):
        super().__init__()

        self.setObjectName("partitionCard")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(9)

        header = QHBoxLayout()

        self.device_label = QLabel("--")
        self.device_label.setStyleSheet(
            "color: #D9E8F5; font-size: 13px; font-weight: 700;"
        )

        self.percent_label = QLabel("--")
        self.percent_label.setStyleSheet(
            "color: #65D6C4; font-size: 12px; font-weight: 700;"
        )

        header.addWidget(self.device_label)
        header.addStretch()
        header.addWidget(self.percent_label)

        self.mount_label = QLabel("--")
        self.mount_label.setStyleSheet(
            "color: #91A7BD; font-size: 11px;"
        )

        self.progress = QProgressBar()
        self.progress.setRange(0, 100)
        self.progress.setTextVisible(False)
        self.progress.setFixedHeight(8)

        self.progress.setStyleSheet("""
            QProgressBar {
                background-color: #26364F;
                border: none;
                border-radius: 4px;
            }

            QProgressBar::chunk {
                background-color: #39BFA9;
                border-radius: 4px;
            }
        """)

        self.capacity_label = QLabel("--")
        self.capacity_label.setStyleSheet(
            "color: #AFC2D5; font-size: 11px;"
        )

        layout.addLayout(header)
        layout.addWidget(self.mount_label)
        layout.addWidget(self.progress)
        layout.addWidget(self.capacity_label)

        self.setStyleSheet("""
            QFrame#partitionCard {
                background-color: rgba(18, 34, 58, 210);
                border: 1px solid rgba(111, 145, 190, 40);
                border-radius: 12px;
            }
        """)

    def update_partition(self, partition):
        self.device_label.setText(
            partition["device"]
        )

        self.mount_label.setText(
            f'{partition["mountpoint"]}  |  '
            f'{partition["filesystem"]}'
        )

        percent = partition["percent"]

        self.percent_label.setText(
            f"{percent:.1f}% used"
        )

        self.progress.setValue(
            int(percent)
        )

        self.capacity_label.setText(
            f'Used: {format_size(partition["used"])}'
            f'     Free: {format_size(partition["free"])}'
            f'     Total: {format_size(partition["total"])}'
        )


class StorageDistribution(QWidget):
    """Visual representation of used and free storage."""

    def __init__(self):
        super().__init__()

        self.used_percent = 0
        self.setMinimumHeight(30)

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

        rect = self.rect().adjusted(1, 4, -1, -4)

        painter.setPen(Qt.PenStyle.NoPen)

        painter.setBrush(QColor("#26364F"))
        painter.drawRoundedRect(rect, 7, 7)

        used_width = rect.width() * (
            self.used_percent / 100
        )

        used_rect = rect.adjusted(
            0,
            0,
            -(rect.width() - used_width),
            0,
        )

        gradient = QLinearGradient(
            used_rect.topLeft(),
            used_rect.topRight(),
        )

        gradient.setColorAt(0.0, QColor("#7866F5"))
        gradient.setColorAt(1.0, QColor("#35BFC5"))

        painter.setBrush(gradient)
        painter.drawRoundedRect(
            used_rect,
            7,
            7,
        )


class StoragePage(QWidget):
    """System storage monitoring dashboard."""

    def __init__(self):
        super().__init__()

        self.setAttribute(
            Qt.WidgetAttribute.WA_StyledBackground,
            True,
        )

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

    def setup_ui(self):
        root_layout = QVBoxLayout(self)
        root_layout.setContentsMargins(0, 0, 0, 0)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff
        )

        self.background = StorageBackground()

        self.background.setSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Minimum,
        )

        content = QVBoxLayout(self.background)
        content.setContentsMargins(28, 24, 28, 28)
        content.setSpacing(20)

        scroll.setWidget(self.background)
        root_layout.addWidget(scroll)

        self.create_header(content)
        self.create_summary(content)
        self.create_partition_section(content)
        self.create_distribution_section(content)
        self.create_activity_section(content)
        self.create_statistics_section(content)

        self.setStyleSheet("""
            QScrollArea {
                background: transparent;
                border: none;
            }

            QLabel {
                background: transparent;
            }
        """)

    def create_header(self, layout):
        title = QLabel("Storage Overview")
        title.setStyleSheet("""
            color: #E3EDF8;
            font-size: 23px;
            font-weight: 700;
        """)

        subtitle = QLabel(
            "Monitor disk capacity, partitions and storage activity"
        )

        subtitle.setStyleSheet("""
            color: #829AB4;
            font-size: 12px;
        """)

        layout.addWidget(title)
        layout.addWidget(subtitle)

    def create_summary(self, layout):
        cards_layout = QGridLayout()
        cards_layout.setSpacing(14)

        self.total_card = StorageStatCard(
            "TOTAL CAPACITY",
            "#65D6C4",
        )

        self.used_card = StorageStatCard(
            "USED SPACE",
            "#A78BFA",
        )

        self.free_card = StorageStatCard(
            "FREE SPACE",
            "#54B8F0",
        )

        self.utilization_card = StorageStatCard(
            "UTILIZATION",
            "#F3C969",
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
                0,
                index,
            )

        layout.addLayout(cards_layout)

    def create_partition_section(self, layout):
        title = QLabel("Drives & Partitions")
        title.setStyleSheet(self.section_style())

        description = QLabel(
            "Capacity and filesystem information for detected partitions"
        )

        description.setStyleSheet(self.description_style())

        layout.addWidget(title)
        layout.addWidget(description)

        self.partition_layout = QGridLayout()
        self.partition_layout.setSpacing(12)

        layout.addLayout(self.partition_layout)

    def create_distribution_section(self, layout):
        panel = self.create_panel()

        panel_layout = QVBoxLayout(panel)
        panel_layout.setContentsMargins(20, 17, 20, 17)
        panel_layout.setSpacing(13)

        title = QLabel("Storage Distribution")
        title.setStyleSheet(self.section_style())

        panel_layout.addWidget(title)

        self.distribution = StorageDistribution()
        panel_layout.addWidget(self.distribution)

        legend = QHBoxLayout()

        used_label = QLabel("● Used space")
        used_label.setStyleSheet(
            "color: #A78BFA; font-size: 11px;"
        )

        free_label = QLabel("● Free space")
        free_label.setStyleSheet(
            "color: #54B8F0; font-size: 11px;"
        )

        legend.addWidget(used_label)
        legend.addSpacing(20)
        legend.addWidget(free_label)
        legend.addStretch()

        panel_layout.addLayout(legend)

        self.distribution_info = QLabel("--")
        self.distribution_info.setStyleSheet(
            "color: #AFC2D5; font-size: 11px;"
        )

        panel_layout.addWidget(self.distribution_info)

        layout.addWidget(panel)

    def create_activity_section(self, layout):
        panel = self.create_panel()

        panel_layout = QVBoxLayout(panel)
        panel_layout.setContentsMargins(20, 17, 20, 17)
        panel_layout.setSpacing(12)

        title = QLabel("Live Disk Activity")
        title.setStyleSheet(self.section_style())

        panel_layout.addWidget(title)

        values = QHBoxLayout()

        self.read_speed_label = QLabel("Read: --")
        self.read_speed_label.setStyleSheet(
            "color: #65D6C4; font-size: 12px; font-weight: 600;"
        )

        self.write_speed_label = QLabel("Write: --")
        self.write_speed_label.setStyleSheet(
            "color: #F3C969; font-size: 12px; font-weight: 600;"
        )

        values.addWidget(self.read_speed_label)
        values.addStretch()
        values.addWidget(self.write_speed_label)

        panel_layout.addLayout(values)

        self.activity_plot = pg.PlotWidget()
        self.activity_plot.setBackground(None)
        self.activity_plot.setMinimumHeight(230)

        self.activity_plot.setMouseEnabled(
            x=False,
            y=False,
        )

        self.activity_plot.showGrid(
            x=True,
            y=True,
            alpha=0.15,
        )

        self.activity_plot.setLabel(
            "left",
            "Transfer speed",
            units="MB/s",
        )

        self.activity_plot.setLabel(
            "bottom",
            "Time",
            units="seconds",
        )

        self.activity_plot.getAxis("left").setTextPen(
            QColor("#8FA7C0")
        )

        self.activity_plot.getAxis("bottom").setTextPen(
            QColor("#8FA7C0")
        )

        self.activity_plot.getAxis("left").setPen(
            QColor("#40536D")
        )

        self.activity_plot.getAxis("bottom").setPen(
            QColor("#40536D")
        )

        self.activity_plot.hideButtons()

        self.read_curve = self.activity_plot.plot(
            pen=pg.mkPen("#65D6C4", width=2),
            name="Read",
        )

        self.write_curve = self.activity_plot.plot(
            pen=pg.mkPen("#F3C969", width=2),
            name="Write",
        )

        panel_layout.addWidget(self.activity_plot)

        layout.addWidget(panel)

    def create_statistics_section(self, layout):
        panel = self.create_panel()

        panel_layout = QVBoxLayout(panel)
        panel_layout.setContentsMargins(20, 17, 20, 17)
        panel_layout.setSpacing(14)

        title = QLabel("Cumulative Disk Statistics")
        title.setStyleSheet(self.section_style())

        panel_layout.addWidget(title)

        grid = QGridLayout()
        grid.setSpacing(12)

        self.stat_labels = {}

        statistics = [
            ("Total Data Read", "read_bytes"),
            ("Total Data Written", "write_bytes"),
            ("Read Operations", "read_count"),
            ("Write Operations", "write_count"),
            ("Read Time", "read_time"),
            ("Write Time", "write_time"),
        ]

        for index, (title_text, key) in enumerate(statistics):
            stat_widget = QFrame()
            stat_widget.setStyleSheet("""
                QFrame {
                    background-color: rgba(31, 48, 75, 150);
                    border-radius: 9px;
                }
            """)

            stat_layout = QVBoxLayout(stat_widget)
            stat_layout.setContentsMargins(13, 11, 13, 11)

            name_label = QLabel(title_text)
            name_label.setStyleSheet(
                "color: #91A7BD; font-size: 10px;"
            )

            value_label = QLabel("--")
            value_label.setStyleSheet(
                "color: #D9E8F5; font-size: 16px; font-weight: 700;"
            )

            stat_layout.addWidget(name_label)
            stat_layout.addWidget(value_label)

            self.stat_labels[key] = value_label

            grid.addWidget(
                stat_widget,
                index // 3,
                index % 3,
            )

        panel_layout.addLayout(grid)

        layout.addWidget(panel)

    def create_panel(self):
        panel = QFrame()

        panel.setStyleSheet("""
            QFrame {
                background-color: rgba(19, 34, 57, 205);
                border: 1px solid rgba(111, 145, 190, 40);
                border-radius: 13px;
            }
        """)

        return panel

    @staticmethod
    def section_style():
        return """
            color: #C5E2E8;
            font-size: 14px;
            font-weight: 700;
        """

    @staticmethod
    def description_style():
        return """
            color: #829AB4;
            font-size: 11px;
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

        x_values = list(range(len(self.io_history)))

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