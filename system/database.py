import datetime as dt

import sqlalchemy
from sqlalchemy import event, Column, Integer, Text, Date, DateTime, Time, String, ForeignKey, UniqueConstraint

from cfg import Static

METADATA = sqlalchemy.MetaData()
DB_SCHEMA_VERSION = 4  # 4 = users + shedule с датой, временем, AM/PM и задолженностью


users_table = sqlalchemy.Table(
    "users", METADATA,
    Column("id", Integer, primary_key=True),
    Column("user_index", Integer, unique=True),
    Column("name", Text, nullable=False, unique=True),
    Column("shift_start", Time),                        # начало рабочего дня, напр. 09:00
    Column("shift_end", Time),                          # конец рабочего дня, напр. 18:00
)


shedule_table = sqlalchemy.Table(
    "shedule", METADATA,
    Column("id", Integer, primary_key=True),
    Column("user_id", Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True),

    # Дата дня. День, месяц и год берутся из неё (см. примеры запросов ниже)
    Column("work_date", Date, nullable=False, index=True),

    # Приход и уход: полная дата и время
    Column("income_at", DateTime),
    Column("outcome_at", DateTime),

    # Те же времена в двух форматах, заполняются программой из income_at / outcome_at
    Column("income_24", String(5)),    # "08:45"
    Column("income_12", String(8)),    # "08:45 AM"
    Column("outcome_24", String(5)),   # "17:30"
    Column("outcome_12", String(8)),   # "05:30 PM"

    Column("break_minutes", Integer, default=0),
    Column("debt_minutes", Integer),   # задолженность в минутах, отрицательное = переработка

    UniqueConstraint("user_id", "work_date", name="uq_user_day"),
)


class Users:
    table = users_table
    id = users_table.c.id
    user_index = users_table.c.user_index
    name = users_table.c.name
    shift_start = users_table.c.shift_start
    shift_end = users_table.c.shift_end


class Shedule:
    table = shedule_table
    id = shedule_table.c.id
    user_id = shedule_table.c.user_id
    work_date = shedule_table.c.work_date
    income_at = shedule_table.c.income_at
    outcome_at = shedule_table.c.outcome_at
    income_24 = shedule_table.c.income_24
    income_12 = shedule_table.c.income_12
    outcome_24 = shedule_table.c.outcome_24
    outcome_12 = shedule_table.c.outcome_12
    break_minutes = shedule_table.c.break_minutes
    debt_minutes = shedule_table.c.debt_minutes


# ---------- вспомогательные функции ----------

def format_time_pair(t: dt.datetime) -> tuple[str, str]:
    """Возвращает время в формате 24 часа и AM/PM."""
    t24 = t.strftime("%H:%M")
    t12 = t.strftime("%I:%M") + (" AM" if t.hour < 12 else " PM")
    return t24, t12


def calc_debt_minutes(income_at, outcome_at, break_minutes, planned_minutes) -> int | None:
    """Задолженность в минутах. Отрицательное значение = переработка."""
    if income_at is None or outcome_at is None:
        return None
    worked = int((outcome_at - income_at).total_seconds() // 60) - (break_minutes or 0)
    return (planned_minutes or 0) - worked


def debt_to_hm(minutes: int | None) -> str | None:
    """Минуты задолженности в формате ЧЧ:ММ."""
    if minutes is None:
        return None
    sign = "-" if minutes < 0 else ""
    h, m = divmod(abs(minutes), 60)
    return f"{sign}{h:02d}:{m:02d}"


def make_day_values(
    user_id: int,
    work_date: dt.date,
    income_at: dt.datetime | None = None,
    outcome_at: dt.datetime | None = None,
    break_minutes: int = 0,
    planned_minutes: int = 8 * 60,
) -> dict:
    """Собирает готовую строку для вставки: все производные поля считаются здесь."""
    values = {
        "user_id": user_id,
        "work_date": work_date,
        "income_at": income_at,
        "outcome_at": outcome_at,
        "break_minutes": break_minutes,
        "debt_minutes": calc_debt_minutes(income_at, outcome_at, break_minutes, planned_minutes),
    }
    if income_at:
        values["income_24"], values["income_12"] = format_time_pair(income_at)
    if outcome_at:
        values["outcome_24"], values["outcome_12"] = format_time_pair(outcome_at)
    return values


# ---------- подключение к БД ----------

class Dbase:
    main_engine: sqlalchemy.Engine = None
    _timeout = 5
    _echo = False
    _same_thread = False

    @classmethod
    def init(cls) -> sqlalchemy.Engine:
        cls.main_engine = cls.create_engine()
        cls.ensure_schema(cls.main_engine)
        return cls.main_engine

    @classmethod
    def create_engine(cls) -> sqlalchemy.Engine:
        if not Static.DB_FILE.exists():
            raise FileNotFoundError("Нет пользовательского файла DB_FILE")

        engine = sqlalchemy.create_engine(
            f"sqlite:///{Static.DB_FILE}",
            echo=cls._echo,
            connect_args={
                "check_same_thread": cls._same_thread,
                "timeout": cls._timeout,
            },
        )

        @event.listens_for(engine, "connect")
        def _set_sqlite_pragmas(dbapi_conn, _):
            cursor = dbapi_conn.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.close()

        return engine

    @classmethod
    def ensure_schema(cls, engine: sqlalchemy.Engine) -> None:
        """Создаёт отсутствующие таблицы. Безопасно вызывать при каждом старте."""
        METADATA.create_all(engine)