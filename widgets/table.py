from ._base_widgets import UTableWidget


class Table(UTableWidget):
    def __init__(self, parent, user_index: int | None):
        super().__init__(parent)
