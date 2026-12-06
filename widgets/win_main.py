from PyQt6.QtCore import Qt
from PyQt6.QtGui import QGuiApplication
from PyQt6.QtWidgets import QSplitter

from cfg import JsonData
from system.lang import Lng

from ._base_widgets import UMainWindow, UPushButton
from .left_menu import LeftMenu, load_user
from .new_user_win import NewUserWin
from .table import Table


class WinMain(UMainWindow):
	def __init__(self, *args, parent=None):
		super().__init__(parent)
		self.new_user_win: NewUserWin | None = None

		user_index = JsonData.user_index
		if user_index is not None and load_user(user_index) is None:
			# индекс из cfg.json не найден в БД: сбрасываем, чтобы не падать
			JsonData.user_index = None
			JsonData.write_json_data()
			user_index = None

		if user_index is None:
			self._setup_no_user()
		else:
			self._show_user(user_index)

	# ---------- нет пользователя ----------

	def _setup_no_user(self):
		self.resize(400, 300)

		self.new_user_btn = UPushButton(Lng.new_user)
		self.new_user_btn.setFixedWidth(200)
		self.new_user_btn.clicked.connect(self._open_new_user)

		self.central_layout.addStretch()
		self.central_layout.addWidget(self.new_user_btn, alignment=Qt.AlignmentFlag.AlignCenter)
		self.central_layout.addStretch()

	def _open_new_user(self):
		if self.new_user_win is not None:
			self.new_user_win.activateWindow()
			return

		self.new_user_win = NewUserWin()
		self.new_user_win.user_created.connect(self._on_user_created)
		self.new_user_win.destroyed.connect(self._on_new_user_win_closed)
		self.new_user_win.center_to_parent(self)
		self.new_user_win.show()
		self.new_user_win.raise_()

	def _on_new_user_win_closed(self):
		self.new_user_win = None

	def _on_user_created(self, user_index: int):
		self._show_user(user_index)
		self.center_screen()

	# ---------- пользователь выбран ----------

	def _show_user(self, user_index: int):
		self._clear_central()

		self.splitter = QSplitter(Qt.Orientation.Horizontal, self)
		self.central_layout.addWidget(self.splitter)

		self.left_menu = LeftMenu(self, user_index)
		self.table = Table(self, user_index)

		self.left_menu.user_selected.connect(self._switch_user)
		self.left_menu.new_user_requested.connect(self._open_new_user)
		self.left_menu.edit_requested.connect(self._edit_user)
		self.table.data_changed.connect(self.left_menu.refresh_debt)

		self.splitter.addWidget(self.left_menu)
		self.splitter.addWidget(self.table)

		self.splitter.setStretchFactor(0, 1)
		self.splitter.setStretchFactor(1, 3)
		self.splitter.setCollapsible(0, False)
		self.splitter.setCollapsible(1, False)

		self.resize(1000, 600)
		total = self.width() - 20
		self.splitter.setSizes([total // 4, total * 3 // 4])

	def _switch_user(self, user_index: int):
		if user_index == JsonData.user_index:
			return
		JsonData.user_index = user_index
		JsonData.write_json_data()
		self._show_user(user_index)

	def _edit_user(self, user_index: int):
		# окно редактирования пользователя: следующий шаг
		pass

	# ---------- служебное ----------

	def _clear_central(self):
		self._clear_layout(self.central_layout)

	@staticmethod
	def _clear_layout(layout):
		while layout.count():
			item = layout.takeAt(0)
			if item.widget():
				item.widget().deleteLater()
			elif item.layout():
				WinMain._clear_layout(item.layout())

	def center_screen(self):
		screen = QGuiApplication.primaryScreen().geometry()
		size = self.geometry()

		x = (screen.width() - size.width()) // 2
		y = (screen.height() - size.height()) // 2

		self.move(x, y)