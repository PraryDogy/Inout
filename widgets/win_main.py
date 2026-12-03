from ._base_widgets import UMainWindow
from PyQt6.QtGui import QGuiApplication

class WinMain(UMainWindow):
	def __init__(self, parent = None):
		super().__init__(parent)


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