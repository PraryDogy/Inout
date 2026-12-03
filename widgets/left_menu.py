from ._base_widgets import TransparentWidget, UMenu, UPushButton
from system.database import Dbase, Users
import sqlalchemy
from PyQt6.QtWidgets import QVBoxLayout
from system.lang import Lng
from PyQt6.QtCore import Qt

# нет пользователя: все левое меню пустое кроме кнопки
# по центру "новый пользователь". справа в гл окне будет таблица с текущим
# месяцем
# новый пользователь вызывает окно заполнить надо


# есть пользователь
# над меню лейбл сменить пользователя и кнопка с иконкой человека с меню пользователей
# над меню слева кнопка "редактировать" которая откроет окно редакции
# текущего пользователя

# заголовок имя пользователя с elide

# расписание

# редактировать редактурет пользтвателя и можно удалить кнока удалить



def load_user(user_index: int):
    with Dbase.main_engine.connect() as conn:
        stmt = sqlalchemy.select(Users.table)
        stmt = stmt.where(Users.id==user_index)
        return conn.execute(stmt).scalar()



class LeftMenu(TransparentWidget):
    def __init__(self, parent, user_index: int | None):
        super().__init__(parent)
        self.user = load_user(user_index)

        self.v_lay = QVBoxLayout(self)
        self.v_lay.setContentsMargins(5, 5, 5, 5)
        self.v_lay.setSpacing(5)


        if self.user:
            self.init_user()
        else:
            self.init_no_user()

    def init_no_user(self):
        self.new_user_btn = UPushButton(Lng.new_user)
        self.v_lay.addWidget(self.new_user_btn, alignment=Qt.AlignmentFlag.AlignCenter)

    def init_user(self):
        id_, name, shift_start, shift_end = self.user
