from PyQt6.QtCore import Qt
from PyQt6.QtGui import QGuiApplication
from PyQt6.QtWidgets import QSplitter

from cfg import JsonData
from system.lang import Lng

from ._base_widgets import UMainWindow, UPushButton
from .left_menu import LeftMenu
from .new_user_win import NewUserWin
from .table import Table


class WinMain(UMainWindow):
	def __init__(self, *args, parent=None):
		super().__init__(parent)
		self.new_user_win: NewUserWin | None = None

		if JsonData.user_index is None:
			self._setup_no_user()
		else:
			self._setup_with_user(JsonData.user_index)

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
		# не открываем второе окно поверх первого
		if self.new_user_win is not None:
			self.new_user_win.activateWindow()
			return

		self.new_user_win = NewUserWin()
		self.new_user_win.user_created.connect(self._on_user_created)
		self.new_user_win.destroyed.connect(self._on_new_user_win_closed)
		self.new_user_win.center_to_parent(self)
		self.new_user_win.show()

	def _on_new_user_win_closed(self):
		self.new_user_win = None

	def _on_user_created(self, user_index: int):
		self._clear_central()
		self._setup_with_user(user_index)
		self.center_screen()

	# ---------- есть пользователь ----------

	def _setup_with_user(self, user_index: int):
		self.splitter = QSplitter(Qt.Orientation.Horizontal, self)
		self.central_layout.addWidget(self.splitter)

		self.left_menu = LeftMenu(self, user_index)
		self.table = Table(self, user_index)

		self.splitter.addWidget(self.left_menu)
		self.splitter.addWidget(self.table)

		self.splitter.setStretchFactor(0, 1)
		self.splitter.setStretchFactor(1, 3)
		self.splitter.setCollapsible(0, False)
		self.splitter.setCollapsible(1, False)

		self.resize(1000, 600)
		total = self.width() - 20
		self.splitter.setSizes([total // 4, total * 3 // 4])

	# ---------- служебное ----------

	def _clear_central(self):
		while self.central_layout.count():
			item = self.central_layout.takeAt(0)
			if item.widget():
				item.widget().deleteLater()
			elif item.layout():
				self._clear_layout(item.layout())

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