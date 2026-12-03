from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QVBoxLayout
import sqlalchemy

from ._base_widgets import TransparentWidget
from system.database import Dbase, Users


def load_user(user_index: int):
    with Dbase.main_engine.connect() as conn:
        stmt = sqlalchemy.select(Users.table).where(Users.id == user_index)
        return conn.execute(stmt).first()


class LeftMenu(TransparentWidget):
    def __init__(self, parent, user_index: int):
        super().__init__(parent)
        self.user = load_user(user_index)

        self.v_lay = QVBoxLayout(self)
        self.v_lay.setContentsMargins(5, 5, 5, 5)
        self.v_lay.setSpacing(5)

        self.init_user()

    def init_user(self):
        id_, name, shift_start, shift_end = self.user
        # дальше без изменений