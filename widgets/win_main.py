from PyQt6.QtCore import Qt
from PyQt6.QtGui import QGuiApplication
from PyQt6.QtWidgets import QSplitter

from cfg import JsonData

from ._base_widgets import UMainWindow
from .left_menu import LeftMenu
from .table import Table


class WinMain(UMainWindow):
	def __init__(self, *args, parent=None):
		super().__init__(parent)
		self.splitter = QSplitter(Qt.Orientation.Horizontal, self)
		self.central_layout.addWidget(self.splitter)

		self.left_menu = LeftMenu(self, JsonData.user_index)
		self.table = Table(self, JsonData.user_index)

		self.splitter.addWidget(self.left_menu)
		self.splitter.addWidget(self.table)

		# Соотношение 1 : 3 при изменении размера окна
		self.splitter.setStretchFactor(0, 1)
		self.splitter.setStretchFactor(1, 3)

		# Левое меню не сжимается полностью, таблица не сжимается вообще
		self.splitter.setCollapsible(0, False)
		self.splitter.setCollapsible(1, False)

		# Начальные размеры: левая часть четверть ширины окна, правая три четверти
		self.resize(1000, 600)
		total = self.width() - 20
		self.splitter.setSizes([total // 4, total * 3 // 4])

	def center_screen(self):
		# Получаем геометрию первичного (главного) экрана
		screen = QGuiApplication.primaryScreen().geometry()
		# Получаем геометрию текущего окна
		size = self.geometry()

		# Вычисляем координаты центра
		x = (screen.width() - size.width()) // 2
		y = (screen.height() - size.height()) // 2

		# Перемещаем окно
		self.move(x, y)