import datetime as dt

import sqlalchemy
from sqlalchemy import insert
from sqlalchemy.exc import IntegrityError
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import QHBoxLayout, QVBoxLayout

from cfg import JsonData
from system.database import Dbase, Users
from system.lang import Lng

from ._base_widgets import (
    ActiveButton, LightGroupBox, TitleWidget, TransparentLabel,
    UMainWindow, ULineEdit, UPushButton,
)
from .table import TimeSpinBox
from ._base_widgets import UTableWidget, UTimeEdit
DEFAULT_START = 9 * 60    # 09:00
DEFAULT_END = 18 * 60     # 18:00


def _minutes_to_time(minutes: int) -> dt.time:
    return dt.time(minutes // 60, minutes % 60)


class NewUserWin(UMainWindow):
    user_created = pyqtSignal(int)   # передаёт id нового пользователя

    def __init__(self, parent=None):
        super().__init__(parent)

        self.setFixedWidth(360)
        self.set_always_on_top()
        self.show_titlebar_sep()
        self.setWindowTitle(Lng.new_user)

        self.central_layout.setContentsMargins(15, 15, 15, 15)
        self.central_layout.setSpacing(10)
        self.central_layout.setAlignment(Qt.AlignmentFlag.AlignTop)

        title = TitleWidget(Lng.new_user, sep=False)
        title.set_margins(5, 0, 5, 0)
        self.central_layout.addWidget(title)
        self._setup_form()
        self._setup_error()
        self._setup_buttons()

        self.name_edit.returnPressed.connect(self._save)
        self.adjustSize()
        self.setFixedSize(self.width(), self.height())

    # ---------- интерфейс ----------

    def _setup_form(self):
        form = LightGroupBox()
        lay = QVBoxLayout(form)
        lay.setContentsMargins(10, 10, 10, 10)
        lay.setSpacing(6)

        lay.addWidget(TransparentLabel(Lng.user_name))
        self.name_edit = ULineEdit()
        self.name_edit.setPlaceholderText(Lng.user_name)
        lay.addWidget(self.name_edit)

        lay.addWidget(TransparentLabel(Lng.shift_start))
        self.start_edit = UTimeEdit(JsonData.time_format)
        self.start_edit.set_minutes(DEFAULT_START)
        lay.addWidget(self.start_edit)

        lay.addWidget(TransparentLabel(Lng.shift_end))
        self.end_edit = UTimeEdit(JsonData.time_format)
        self.end_edit.set_minutes(DEFAULT_END)
        lay.addWidget(self.end_edit)

        self.central_layout.addWidget(form)

    def _setup_error(self):
        self.error_label = TransparentLabel("")
        self.error_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.error_label.hide()
        self.central_layout.addWidget(self.error_label)

    def _setup_buttons(self):
        row = QHBoxLayout()
        row.setSpacing(10)

        self.cancel_btn = UPushButton(Lng.cancel)
        self.cancel_btn.clicked.connect(self.close)

        self.save_btn = ActiveButton(Lng.save)
        self.save_btn.clicked.connect(self._save)

        row.addWidget(self.cancel_btn)
        row.addWidget(self.save_btn)
        self.central_layout.addLayout(row)

    def _show_error(self, text: str):
        self.error_label.setText(text)
        self.error_label.set_state("warn")
        # QSS-селектор по свойству применится только после repolish
        self.error_label.style().unpolish(self.error_label)
        self.error_label.style().polish(self.error_label)
        self.error_label.show()

    # ---------- логика ----------

    def _save(self):
        name = self.name_edit.text().strip()
        start = self.start_edit.minutes()
        end = self.end_edit.minutes()

        if not name:
            self._show_error(Lng.name_empty)
            return

        if end <= start:
            self._show_error(Lng.shift_end_before_start)
            return

        try:
            with Dbase.main_engine.begin() as conn:
                result = conn.execute(
                    insert(Users.table).values(
                        name=name,
                        shift_start=_minutes_to_time(start),
                        shift_end=_minutes_to_time(end),
                    )
                )
                new_id = result.inserted_primary_key[0]
        except IntegrityError:
            # имя уникально на уровне БД, поэтому дубликат ловим здесь
            self._show_error(Lng.name_exists)
            return

        JsonData.user_index = new_id
        self.user_created.emit(new_id)

        JsonData.user_index = new_id
        JsonData.write_json_data()
        self.user_created.emit(new_id)
        self.close()

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Escape:
            self.close()
        else:
            super().keyPressEvent(event)