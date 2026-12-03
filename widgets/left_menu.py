import datetime as dt

import sqlalchemy
from PyQt6.QtCore import pyqtSignal
from PyQt6.QtGui import QAction
from PyQt6.QtWidgets import QVBoxLayout

from cfg import JsonData
from system.database import Dbase, Shedule, Users
from system.lang import Lng

from ._base_widgets import TransparentLabel, TransparentWidget, UMenu, UPushButton
from .table import debt_to_hm


def load_users() -> list:
    with Dbase.main_engine.connect() as conn:
        stmt = sqlalchemy.select(Users.table).order_by(Users.name)
        return conn.execute(stmt).all()


def load_user(user_index: int):
    with Dbase.main_engine.connect() as conn:
        stmt = sqlalchemy.select(Users.table).where(Users.id == user_index)
        return conn.execute(stmt).first()


def load_total_debt(user_index: int) -> int:
    with Dbase.main_engine.connect() as conn:
        stmt = sqlalchemy.select(
            sqlalchemy.func.coalesce(sqlalchemy.func.sum(Shedule.debt_minutes), 0)
        ).where(Shedule.user_id == user_index)
        return conn.execute(stmt).scalar_one()


def fmt_time(t: dt.time) -> str:
    if JsonData.time_format == 12:
        return f"{t:%I:%M} {'AM' if t.hour < 12 else 'PM'}"
    return f"{t:%H:%M}"


class LeftMenu(TransparentWidget):
    user_selected = pyqtSignal(int)
    new_user_requested = pyqtSignal()
    edit_requested = pyqtSignal(int)

    def __init__(self, parent, user_index: int):
        super().__init__(parent)
        self.user_index = user_index
        self.user = load_user(user_index)

        lay = QVBoxLayout(self)
        lay.setContentsMargins(5, 5, 5, 5)
        lay.setSpacing(8)

        # 1. выбор пользователя
        self.users_menu = UMenu(self)
        self.users_menu.aboutToShow.connect(self._fill_users_menu)
        self.select_btn = UPushButton(Lng.select_user)
        self.select_btn.setMenu(self.users_menu)
        lay.addWidget(self.select_btn)

        # 2. редактирование
        self.edit_btn = UPushButton(Lng.edit_user)
        self.edit_btn.clicked.connect(lambda: self.edit_requested.emit(self.user_index))
        lay.addWidget(self.edit_btn)

        # 3. имя пользователя
        _, name, shift_start, shift_end = self.user
        self.name_label = TransparentLabel(name)
        self.name_label.set_elide(True)
        self.name_label.set_style("regular", "big", "bold")
        lay.addWidget(self.name_label)

        # 4. расписание
        self.schedule_label = TransparentLabel(
            f"{Lng.schedule}: {fmt_time(shift_start)} – {fmt_time(shift_end)}"
        )
        self.schedule_label.set_style("gray", "regular", "regular")
        lay.addWidget(self.schedule_label)

        # 5. задолженность по БД
        self.debt_title = TransparentLabel()
        self.debt_title.set_style("gray", "small", "regular")
        self.debt_value = TransparentLabel()
        self.debt_value.set_style("regular", "big", "bold")
        lay.addWidget(self.debt_title)
        lay.addWidget(self.debt_value)

        lay.addStretch()
        self.refresh_debt()

    def _fill_users_menu(self):
        self.users_menu.clear()

        for row in load_users():
            act = QAction(row.name, self.users_menu)
            act.setCheckable(True)
            act.setChecked(row.id == self.user_index)
            act.triggered.connect(lambda _=False, uid=row.id: self.user_selected.emit(uid))
            self.users_menu.addAction(act)

        self.users_menu.addSeparator()

        new_act = QAction(Lng.new_user, self.users_menu)
        new_act.triggered.connect(self.new_user_requested.emit)
        self.users_menu.addAction(new_act)

    def refresh_debt(self):
        total = load_total_debt(self.user_index)
        self.debt_title.setText(Lng.overtime if total < 0 else Lng.work_debt)
        self.debt_value.setText(debt_to_hm(abs(total)))