import calendar
import datetime as dt

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QAbstractItemView, QHeaderView, QTableWidgetItem
from sqlalchemy import select

from system.database import Dbase, Shedule          # уточните путь
from cfg import JsonData                 # уточните путь
from ._base_widgets import UTableWidget

DASH = "—"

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
    def __init__(self, parent, user_index: int | None):
        super().__init__(parent)
        today = dt.date.today()
        self.user_index = user_index
        self.year = today.year
        self.month = today.month

        self.setColumnCount(len(HEADERS[0]))
        self.verticalHeader().setVisible(False)
        self.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)

        self.refresh()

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

        records = self._fetch_records()
        days_count = calendar.monthrange(self.year, self.month)[1]
        self.setRowCount(days_count)

        for row in range(days_count):
            day = dt.date(self.year, self.month, row + 1)
            rec = records.get(day)

            cells = [
                WEEKDAYS[lng][day.weekday()],
                format_date(day, lng),
                format_time(rec.income_at if rec else None, time_format),
                format_time(rec.outcome_at if rec else None, time_format),
                debt_to_hm(rec.debt_minutes if rec else None),
            ]

            for col, text in enumerate(cells):
                item = QTableWidgetItem(text)
                item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                self.setItem(row, col, item)

    def set_month(self, year: int, month: int):
        self.year = year
        self.month = month
        self.refresh()