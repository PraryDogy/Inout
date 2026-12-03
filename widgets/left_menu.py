from ._base_widgets import TransparentWidget, UMenu, UPushButton
from system.database import Dbase, Users
import sqlalchemy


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
        stmt = stmt.where(Users.user_index==user_index)
        return conn.execute(stmt).scalar()



class LeftMenu(TransparentWidget):
    def __init__(self, parent, user_index: int = None):
        super().__init__(parent)
        self.user = load_user(user_index)

        if self.user:
            self.init_user()
        else:
            self.init_no_user()

    def init_no_user(self):
        ...

    def init_user(self):
        user_index, name, shift_start, shift_end = self.user
