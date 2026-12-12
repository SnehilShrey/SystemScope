from PySide6.QtWidgets import (
    QFrame,
    QLabel,
    QVBoxLayout,
)


class InfoCard(QFrame):

    def __init__(self, title, value, subtitle=""):
        super().__init__()

        self.setObjectName("info_card")

        self.setMinimumHeight(130)

        self.card_layout = QVBoxLayout(self)
        self.card_layout.setContentsMargins(20, 15, 20, 15)
        self.card_layout.setSpacing(8)

        self.title_label = QLabel(title)
        self.title_label.setObjectName("card_title")

        self.value_label = QLabel(value)
        self.value_label.setObjectName("card_value")

        self.subtitle_label = QLabel(subtitle)
        self.subtitle_label.setObjectName("card_subtitle")

        self.card_layout.addWidget(self.title_label)
        self.card_layout.addWidget(self.value_label)
        self.card_layout.addWidget(self.subtitle_label)

        self.card_layout.addStretch()