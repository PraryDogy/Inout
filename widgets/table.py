import calendar
import datetime as dt

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QAction, QContextMenuEvent
from PyQt6.QtWidgets import (QAbstractItemView, QApplication, QDateTimeEdit,
                             QHeaderView, QTableWidgetItem)
from sqlalchemy import insert, select, update

from cfg import JsonData
from system.database import Dbase, Shedule, make_day_values
from system.lang import Lng

from ._base_widgets import UMenu, UTableWidget, UTimeEdit

DASH = "—"
PLANNED_MINUTES = 8 * 60
DEFAULT_ARRIVAL = 9 * 60     # 09:00, если приход ещё не заполнен
DEFAULT_DEPARTURE = 18 * 60  # 18:00, если уход ещё не заполнен

HEADERS = {
    0: ["День недели", "Дата", "Приход", "Уход", "Задолженность"],
    1: ["Weekday", "Date", "Arrival", "Departure", "Debt"],
}

WEEKDAYS = {
    0: ["Понедельник", "Вторник", "Среда", "Четверг", "Пятница", "Суббота", "Воскресенье"],
    1: ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"],
}

# родительный падеж: "1 января 2001"
MONTHS = {
    0: ["января", "февраля", "марта", "апреля", "мая", "июня",
        "июля", "августа", "сентября", "октября", "ноября", "декабря"],
    1: ["January", "February", "March", "April", "May", "June",
        "July", "August", "September", "October", "November", "December"],
}


def format_date(day: dt.date, lng: int) -> str:
    return f"{day.day} {MONTHS[lng][day.month - 1]} {day.year}"


def format_time(value: dt.datetime | None, time_format: int) -> str:
    if value is None:
        return DASH
    if time_format == 12:
        return f"{value:%I:%M} {'AM' if value.hour < 12 else 'PM'}"
    return f"{value:%H:%M}"


def debt_to_hm(minutes: int | None) -> str:
    if minutes is None:
        return DASH
    sign = "-" if minutes < 0 else ""
    h, m = divmod(abs(minutes), 60)
    return f"{sign}{h:02d}:{m:02d}"


class Table(UTableWidget):
    data_changed = pyqtSignal()

    def __init__(self, parent, user_index: int | None):
        super().__init__(parent)
        today = dt.date.today()
        self.user_index = user_index
        self.year = today.year
        self.month = today.month
        self._records: dict[dt.date, object] = {}

        self._editor: UTimeEdit | None = None
        self._editor_day: dt.date | None = None
        self._editor_col: int | None = None

        self.setColumnCount(len(HEADERS[0]))
        self.verticalHeader().setVisible(False)
        self.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectItems)
        self.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.horizontalHeader().setDefaultAlignment(
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter
        )
        self.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.cellDoubleClicked.connect(self._on_double_click)

        self.refresh()

    # ---------- загрузка ----------

    def _fetch_records(self) -> dict[dt.date, object]:
        if self.user_index is None:
            return {}

        last_day = calendar.monthrange(self.year, self.month)[1]
        stmt = select(Shedule.table).where(
            Shedule.user_id == self.user_index,
            Shedule.work_date.between(
                dt.date(self.year, self.month, 1),
                dt.date(self.year, self.month, last_day),
            ),
        )
        with Dbase.main_engine.connect() as conn:
            return {row.work_date: row for row in conn.execute(stmt)}

    def refresh(self):
        lng = JsonData.lng_index
        time_format = JsonData.time_format

        self.setHorizontalHeaderLabels(HEADERS[lng])
        self._records = self._fetch_records()

        days_count = calendar.monthrange(self.year, self.month)[1]
        self.setRowCount(days_count)
        self.verticalHeader().setDefaultSectionSize(30)

        align = Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter

        for row in range(days_count):
            day = dt.date(self.year, self.month, row + 1)
            rec = self._records.get(day)

            cells = [
                WEEKDAYS[lng][day.weekday()],
                format_date(day, lng),
                format_time(rec.income_at if rec else None, time_format),
                format_time(rec.outcome_at if rec else None, time_format),
                debt_to_hm(rec.debt_minutes if rec else None),
            ]

            for col, text in enumerate(cells):
                item = QTableWidgetItem(text)
                item.setTextAlignment(align)
                self.setItem(row, col, item)

    # ---------- редактирование времени ----------

    def _on_double_click(self, row: int, col: int):
        if col not in (2, 3) or self.user_index is None:
            return

        # если открыт другой редактор, сначала сохраняем его
        self._commit_editor()

        day = dt.date(self.year, self.month, row + 1)
        rec = self._records.get(day)

        if col == 2:
            current = rec.income_at if rec else None
            default = DEFAULT_ARRIVAL
        else:
            current = rec.outcome_at if rec else None
            default = DEFAULT_DEPARTURE

        minutes = current.hour * 60 + current.minute if current else default

        editor = UTimeEdit(JsonData.time_format, self.viewport())
        editor.set_minutes(minutes)
        editor.editingFinished.connect(self._commit_editor)
        editor.cancelled.connect(self._cancel_editor)

        self._editor = editor
        self._editor_day = day
        self._editor_col = col

        self.setCellWidget(row, col, editor)
        editor.setFocus()
        editor.setCurrentSection(QDateTimeEdit.Section.HourSection)

    def _cancel_editor(self):
        if self._editor is None:
            return
        row, col = self._editor_day.day - 1, self._editor_col
        self._editor = None
        self._editor_day = None
        self._editor_col = None
        self.removeCellWidget(row, col)

    def _commit_editor(self):
        editor = self._editor
        if editor is None:
            return

        day, col = self._editor_day, self._editor_col
        self._editor = None
        self._editor_day = None
        self._editor_col = None

        minutes = editor.minutes()
        self.removeCellWidget(day.day - 1, col)
        self._save_time(day, col, minutes)

    def _save_time(self, day: dt.date, col: int, minutes: int | None):
        if self.user_index is None:
            return

        new_time = None if minutes is None else dt.datetime.combine(
            day, dt.time(minutes // 60, minutes % 60)
        )

        with Dbase.main_engine.begin() as conn:
            rec = conn.execute(
                select(Shedule.table).where(
                    Shedule.user_id == self.user_index,
                    Shedule.work_date == day,
                )
            ).first()

            if rec is None and new_time is None:
                return  # стирать нечего

            income = rec.income_at if rec else None
            outcome = rec.outcome_at if rec else None
            break_minutes = (rec.break_minutes or 0) if rec else 0

            if col == 2:
                income = new_time
            else:
                outcome = new_time

            values = make_day_values(
                self.user_index,
                day,
                income_at=income,
                outcome_at=outcome,
                break_minutes=break_minutes,
                planned_minutes=PLANNED_MINUTES,
            )

            # make_day_values не сбрасывает строковые поля, поэтому очищаем их явно
            if new_time is None:
                if col == 2:
                    values.update(income_24=None, income_12=None)
                else:
                    values.update(outcome_24=None, outcome_12=None)

            if rec:
                conn.execute(update(Shedule.table).where(Shedule.id == rec.id).values(**values))
            else:
                conn.execute(insert(Shedule.table).values(**values))

        self.refresh()
        self.data_changed.emit()

    # ---------- навигация ----------

    def set_month(self, year: int, month: int):
        self.year = year
        self.month = month
        self.refresh()

    # ---------- клавиатура и меню ----------

    def keyPressEvent(self, event):
        if event.key() in (Qt.Key.Key_Backspace, Qt.Key.Key_Delete):
            row, col = self.currentRow(), self.currentColumn()
            if row >= 0 and col in (2, 3):
                self._erase_cell(row, col)
            return
        super().keyPressEvent(event)

    def contextMenuEvent(self, event: QContextMenuEvent):
        index = self.indexAt(event.pos())
        if not index.isValid():
            return

        row, col = index.row(), index.column()
        self.setCurrentCell(row, col)

        menu = UMenu(parent=self)

        copy_act = QAction(Lng.copy, menu)
        copy_act.triggered.connect(lambda: self._copy_cell(row, col))
        menu.addAction(copy_act)

        if col in (2, 3):
            erase_act = QAction(Lng.erase, menu)
            erase_act.triggered.connect(lambda: self._erase_cell(row, col))
            menu.addAction(erase_act)

        menu.show_menu_under_cursor(event)

    def _copy_cell(self, row: int, col: int):
        item = self.item(row, col)
        if item and item.text() != DASH:
            QApplication.clipboard().setText(item.text())

    def _erase_cell(self, row: int, col: int):
        if self.user_index is None:
            return
        self._commit_editor()
        day = dt.date(self.year, self.month, row + 1)
        self._save_time(day, col, None)