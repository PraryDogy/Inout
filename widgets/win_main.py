from PyQt6.QtCore import Qt
from PyQt6.QtGui import QGuiApplication
from PyQt6.QtWidgets import QSplitter

from cfg import JsonData

from ._base_widgets import UMainWindow
from .left_menu import LeftMenu
from .table import Table


from PyQt6.QtCore import Qt
from PyQt6.QtGui import QGuiApplication
from PyQt6.QtWidgets import QSplitter

from cfg import JsonData
from system.lang import Lng

from ._base_widgets import UMainWindow, UPushButton
from .left_menu import LeftMenu
from .table import Table


class WinMain(UMainWindow):
	def __init__(self, *args, parent=None):
		super().__init__(parent)

		if JsonData.user_index is None:
			self._setup_no_user()
		else:
			self._setup_with_user(JsonData.user_index)

	def _setup_no_user(self):
		self.resize(400, 300)

		self.new_user_btn = UPushButton(Lng.new_user)
		self.new_user_btn.setFixedWidth(200)

		self.central_layout.addStretch()
		self.central_layout.addWidget(self.new_user_btn, alignment=Qt.AlignmentFlag.AlignCenter)
		self.central_layout.addStretch()

	def _setup_with_user(self, user_index: int):
		self.splitter = QSplitter(Qt.Orientation.Horizontal, self)
		self.central_layout.addWidget(self.splitter)

		self.left_menu = LeftMenu(self, user_index)
		self.table = Table(self, user_index)

		self.splitter.addWidget(self.left_menu)
		self.splitter.addWidget(self.table)

		# Соотношение 1 : 3 при изменении размера окна
		self.splitter.setStretchFactor(0, 1)
		self.splitter.setStretchFactor(1, 3)

		# Левое меню и таблица не схлопываются
		self.splitter.setCollapsible(0, False)
		self.splitter.setCollapsible(1, False)

		# Начальные размеры: левая часть четверть, правая три четверти
		self.resize(1000, 600)
		total = self.width() - 20
		self.splitter.setSizes([total // 4, total * 3 // 4])

	def center_screen(self):
		screen = QGuiApplication.primaryScreen().geometry()
		size = self.geometry()

		x = (screen.width() - size.width()) // 2
		y = (screen.height() - size.height()) // 2

		self.move(x, y)