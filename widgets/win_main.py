from PyQt6.QtCore import Qt
from PyQt6.QtGui import QGuiApplication
from PyQt6.QtWidgets import QSplitter

from cfg import JsonData

from ._base_widgets import UMainWindow
from .left_menu import LeftMenu


class WinMain(UMainWindow):
	def __init__(self, *args, parent = None):
		super().__init__(parent)
		self.splitter = QSplitter(self)
		self.splitter.setOrientation(Qt.Orientation.Horizontal)
		self.central_layout.addWidget(self.splitter)

		self.left_menu = LeftMenu(JsonData.user_index)
		self.splitter.addWidget(self.left_menu)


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