import math
from pathlib import Path
from typing import Literal

from PyQt6.QtCore import (QEvent, QPoint, QRect, QRectF, QSize, Qt, QTime,
                          pyqtSignal)
from PyQt6.QtGui import (QAction, QCloseEvent, QColor, QContextMenuEvent,
                         QFontMetrics, QIcon, QPainter, QPainterPath, QPalette)
from PyQt6.QtSvgWidgets import QSvgWidget
from PyQt6.QtWidgets import (QApplication, QCheckBox, QFrame, QGroupBox,
                             QHBoxLayout, QLabel, QLayout, QLineEdit,
                             QListWidget, QListWidgetItem, QMainWindow, QMenu,
                             QPushButton, QScrollArea, QSizePolicy, QSlider,
                             QSpinBox, QStyle, QStyledItemDelegate,
                             QStyleOptionViewItem, QTableWidget, QTextEdit,
                             QTimeEdit, QTreeView, QTreeWidget,
                             QTreeWidgetItem, QVBoxLayout, QWidget)

from cfg import Static
from system.icon_cache import gray
from system.lang import Lng
from system.themes import ThemeChanger

# =====================================================================
# БАЗОВЫЕ ОБЁРТКИ
# =====================================================================

class TransparentWidget(QWidget):
    pass


class TransparentFrame(QFrame):
    pass


class TransparentButton(QPushButton):
    pass


class TransparentLineEdit(QLineEdit):
    pass


class TransparentTextEdit(QTextEdit):
    pass


class TransparentMenu(QMenu):
    pass


class TransparentScrollArea(QScrollArea):
    pass


class TransparentListWidget(QListWidget):
    pass


class TransparentTreeWidget(QTreeWidget):
    pass


class TransparentTreeView(QTreeView):
    pass


# =====================================================================
# ТЕКСТ
# =====================================================================

class TextMixin:
    """Общее поведение текстовых виджетов: стиль, текст только для чтения."""

    def _init_text_mixin(self, text: str):
        self._original_text = text or ""

    # --- Стиль ---

    def set_style(
            self: QLabel | QTextEdit,
            color: Literal["regular", "gray"],
            size: Literal["regular", "small", "big"],
            weight: Literal["regular", "bold"]
    ):
        for k, v in {"state": color, "text_size": size, "text_weight": weight}.items():
            self.setProperty(k, v)
        self.style().unpolish(self)
        self.style().polish(self)
        self.updateGeometry()
        self.update()

    def set_state(self: QLabel | QTextEdit, state: str):
        self.setProperty("state", state)

    # --- Только для чтения ---

    def _apply_read_only(self: QLabel | QTextEdit):
        if isinstance(self, QTextEdit):
            self.setReadOnly(True)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)


class TransparentLabel(TextMixin, QLabel):
    def __init__(self, text: str = "", parent=None):
        super().__init__(parent)
        self._init_text_mixin("")
        self._apply_read_only()
        self._elide_enabled = False
        self._auto_tooltip = False
        self._base_policy = self.sizePolicy()
        self._base_min_width = self.minimumWidth()
        self.setText(text)

    def setText(self, text: str):
        self._original_text = text or ""
        self._update_text()

    def setWordWrap(self, on: bool):
        raise RuntimeError("TransparentLabel однострочный, для переноса используйте WrapLabel")

    def _update_text(self):
        shown = self.get_elided_text() if self._elide_enabled else self._original_text
        if shown != self.text():
            QLabel.setText(self, shown)
        self._update_tooltip(shown)

    def _update_tooltip(self, shown: str):
        need_tip = self._elide_enabled and shown != self._original_text
        if need_tip:
            self.setToolTip(self._original_text)
        elif self._auto_tooltip:
            self.setToolTip("")
        self._auto_tooltip = need_tip

    def set_elide(self, enabled: bool = True, ignore_width: bool = True):
        self._elide_enabled = enabled
        if enabled:
            policy = QSizePolicy.Policy.Ignored if ignore_width else QSizePolicy.Policy.Preferred
            self.setMinimumWidth(0)
            self.setSizePolicy(policy, QSizePolicy.Policy.Preferred)
        else:
            self.setMinimumWidth(self._base_min_width)
            self.setSizePolicy(self._base_policy)
        self._update_text()

    def get_elided_text(self) -> str:
        width = self.contentsRect().width()
        if width <= 0:
            return self._original_text
        fm = QFontMetrics(self.font())
        return "\n".join(
            fm.elidedText(line, Qt.TextElideMode.ElideMiddle, width)
            for line in self._original_text.split("\n")
        )

    def refresh_elide(self):
        if self._elide_enabled:
            self._update_text()

    def sizeHint(self):
        hint = super().sizeHint()
        if self._elide_enabled:
            fm = QFontMetrics(self.font())
            hint.setWidth(hint.width()
                          - fm.horizontalAdvance(self.text())
                          + fm.horizontalAdvance(self._original_text))
        return hint

    def minimumSizeHint(self):
        hint = super().minimumSizeHint()
        if self._elide_enabled:
            hint.setWidth(0)
        return hint

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if self._elide_enabled:
            self._update_text()


class WrapLabel(TextMixin, QTextEdit):
    def __init__(self, parent: TransparentWidget, text: str):
        super().__init__(text, parent)
        self._init_text_mixin(text)
        self._apply_read_only()
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setContentsMargins(0, 0, 0, 0)
        self.setViewportMargins(0, 0, 0, 0)
        self.document().setDocumentMargin(0)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop)

        # Горизонталь растягиваем, вертикаль - только по содержимому
        sp = QSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)
        sp.setHeightForWidth(True)
        self.setSizePolicy(sp)

        self.document().contentsChanged.connect(self.updateGeometry)

    def _text_height(self, width: int) -> int:
        doc = self.document().clone()
        doc.setDocumentMargin(0)  # клон может не унаследовать настройку
        doc.setTextWidth(width)
        return math.ceil(doc.size().height())

    def hasHeightForWidth(self) -> bool:
        return True

    def heightForWidth(self, width: int) -> int:
        return self._text_height(width)

    def sizeHint(self):
        size = super().sizeHint()
        size.setHeight(self._text_height(self.width() or size.width()))
        return size

    def minimumSizeHint(self):
        size = super().minimumSizeHint()
        size.setHeight(self._text_height(self.width() or size.width()))
        return size

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.updateGeometry()


# =====================================================================
# КОНТЕЙНЕРЫ И РАЗДЕЛИТЕЛИ
# =====================================================================

class UFrame(TransparentFrame):
    def __init__(self, parent=None):
        super().__init__(parent)


class USep(TransparentFrame):
    def __init__(self):
        super().__init__()
        self.setFixedHeight(1)


class LightGroupBox(QGroupBox):
    pass


class DarkGroupBox(QGroupBox):
    pass


class LightHoverGroupBox(LightGroupBox):
    def __init__(self, title=None, parent=None):
        super().__init__(title, parent)
        self.setAttribute(Qt.WidgetAttribute.WA_Hover, True)
        self.setProperty("hovered", False)

    def _set_hovered(self, value: bool):
        if self.property("hovered") == value:
            return
        self.setProperty("hovered", value)
        # перерисовываем стиль с учётом нового значения свойства
        self.style().unpolish(self)
        self.style().polish(self)
        self.update()

    def enterEvent(self, event):
        self._set_hovered(True)
        super().enterEvent(event)

    def leaveEvent(self, event):
        self._set_hovered(False)
        super().leaveEvent(event)


# =====================================================================
# КНОПКИ И ОТМЕТКИ
# =====================================================================

class UPushButton(TransparentButton):
    def __init__(self, text: str):
        self._raw_text = ""      # Инициализируем переменную для хранения чистого текста
        super().__init__("")
        self.setIconSize(QSize(12, 12))
        self.setFixedHeight(28)
        self.setText(text)       # Вызываем наш переопределенный setText
        self.ensurePolished()

    def setText(self, text):
        self._raw_text = text    # Сохраняем оригинальный текст без пробелов
        self._apply_text()       # Применяем форматирование

    def text(self):
        # Возвращаем чистый текст, чтобы в других частях программы не вылезали лишние пробелы
        return self._raw_text

    def setIcon(self, icon):
        super().setIcon(icon)
        self._apply_text()       # Пересчитываем текст, так как иконка могла появиться или исчезнуть

    def _apply_text(self):
        # Если у кнопки есть иконка (не пустая) и есть текст — добавляем пробел
        if not self.icon().isNull() and self._raw_text:
            super().setText(" " + self._raw_text)
        else:
            super().setText(self._raw_text)

    def enterEvent(self, event):
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        super().enterEvent(event)


class ActiveButton(UPushButton):
    def __init__(self, text):
        super().__init__(text)


class RedButton(UPushButton):
    def __init__(self, text):
        super().__init__(text)


class SvgBg(TextMixin, QLabel):
    clicked_ = pyqtSignal()

    def __init__(self, svg: Path, ww0: int, ww1: int):
        """
        ww0: размер подложки
        ww1: размер svg внутри подложки
        """
        super().__init__()
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFixedSize(ww0, ww0)
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setProperty("style", "base")

        self.svg_widget = QSvgWidget(str(svg), self)
        self.svg_widget.setFixedSize(ww1, ww1)
        self.svg_widget.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self.svg_widget.move((ww0 - ww1) // 2, (ww0 - ww1) // 2)

    def _set_style_state(self, state: str):
        if self.property("style") == state:
            return
        self.setProperty("style", state)
        self.style().unpolish(self)
        self.style().polish(self)
        self.update()

    def set_selected_style(self):
        self._set_style_state("selected")

    def set_base_style(self):
        self._set_style_state("base")

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self._set_style_state("pressed")
        super().mousePressEvent(event)

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            if self.rect().contains(event.pos()):
                self.clicked_.emit()
            self._set_style_state("base")
        super().mouseReleaseEvent(event)


class UCheckBox(QCheckBox):
    def __init__(self, text: str, parent=None):
        super().__init__(text, parent)
        self.setCursor(Qt.CursorShape.PointingHandCursor)


# =====================================================================
# МЕНЮ
# =====================================================================

class UMenu(TransparentMenu):
    def __init__(self, title=None, parent=None):
        super().__init__(title, parent)

    def show_menu_under_cursor(self, event: QContextMenuEvent):
        self.exec(event.globalPos())

    def mouseReleaseEvent(self, a0):
        if a0.button() == Qt.MouseButton.RightButton:
            a0.ignore()
        else:
            super().mouseReleaseEvent(a0)


# =====================================================================
# ПОЛЯ ВВОДА И ЗНАЧЕНИЯ
# =====================================================================

class ULineEdit(TransparentLineEdit):
    cleared = pyqtSignal()   # испускается после очистки кнопкой

    def __init__(self):
        super().__init__()

        self.clear_btn = QSvgWidget(str(gray("cancel_solid.svg")))
        self.clear_btn.setParent(self)
        self.clear_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.clear_btn.setFixedSize(13, 13)
        self.clear_btn.mouseReleaseEvent = lambda e: self.clear_text()
        self.clear_btn.hide()

        # отступ справа, чтобы текст не заходил под кнопку
        self.setTextMargins(0, 0, self.clear_btn.width() + 7, 0)
        self.textChanged.connect(self._update_clear_btn)

    def _update_clear_btn(self, text: str):
        self.clear_btn.setVisible(bool(text))

    def clear_text(self):
        self.clear()
        self.cleared.emit()

    def update_clear_btn_position(self):
        offset = 7
        x = self.width() - self.clear_btn.width() - offset
        y = (self.height() - self.clear_btn.height()) // 2
        self.clear_btn.move(x, y)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.update_clear_btn_position()

    @staticmethod
    def _clipboard():
        return QApplication.clipboard()

    def cut_selection(self, *args):
        text = self.selectedText()
        if not text:
            return
        self._clipboard().setText(text)
        self.removeSelectedText()

    def copy_selection(self, *args):
        text = self.selectedText()
        if text:
            self._clipboard().setText(text)

    def paste_text(self, *args):
        text = self._clipboard().text()
        if text:
            self.insert(text)

    def contextMenuEvent(self, a0: QContextMenuEvent | None) -> None:
        self.menu_ = UMenu(parent=self)

        actions = [
            (Lng.cut, self.cut_selection),
            (Lng.copy, self.copy_selection),
            (Lng.paste, self.paste_text),
        ]

        for text, slot in actions:
            act = QAction(text=text, parent=self.menu_)
            act.triggered.connect(slot)
            self.menu_.addAction(act)

        self.menu_.show_menu_under_cursor(a0)


class UTextEdit(TransparentTextEdit):
    def __init__(self):
        super().__init__()

    @staticmethod
    def _clipboard():
        return QApplication.clipboard()

    def copy_selection(self, *args):
        text = self.textCursor().selectedText().strip()
        if text:
            self._clipboard().setText(text)

    def cut_selection(self, *args):
        cur = self.textCursor()
        text = cur.selectedText().strip()
        if not text:
            return
        self._clipboard().setText(text)
        cur.removeSelectedText()

    def paste_text(self, *args):
        text = self._clipboard().text()
        if text:
            self.textCursor().insertText(text)

    def contextMenuEvent(self, a0: QContextMenuEvent | None) -> None:
        menu_ = UMenu(parent=self)

        actions = [
            (Lng.cut, self.cut_selection),
            (Lng.copy, self.copy_selection),
            (Lng.paste, self.paste_text),
        ]

        for text, slot in actions:
            act = QAction(text=text, parent=menu_)
            act.triggered.connect(slot)
            menu_.addAction(act)

        menu_.show_menu_under_cursor(a0)


class USpinBox(QSpinBox):
    def __init__(self, *args, **kw):
        super().__init__(*args, **kw)
        self.setFixedHeight(27)

    def enterEvent(self, event):
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        return super().enterEvent(event)


class UTimeEdit(QTimeEdit):
    cancelled = pyqtSignal()

    def __init__(self, time_format: int, parent=None):
        super().__init__(parent)
        self.setDisplayFormat("HH:mm" if time_format == 24 else "hh:mm AP")
        self.setWrapping(True)
        self.setKeyboardTracking(False)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setFixedHeight(27)

    def keyPressEvent(self, event):
        key = event.key()
        if key in (Qt.Key.Key_Backspace, Qt.Key.Key_Delete):
            event.accept()          # секция не очищается, время всегда валидно
            return
        if key == Qt.Key.Key_Escape:
            self.cancelled.emit()   # закрыть без сохранения
            return
        super().keyPressEvent(event)

    def enterEvent(self, event):
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        return super().enterEvent(event)

    def set_minutes(self, minutes: int):
        self.setTime(QTime(minutes // 60, minutes % 60))

    def minutes(self) -> int:
        t = self.time()
        return t.hour() * 60 + t.minute()

    def contextMenuEvent(self, a0: QContextMenuEvent | None) -> None:
        menu = UMenu(parent=self)

        copy_act = QAction(text=Lng.copy, parent=menu)
        copy_act.triggered.connect(
            lambda: QApplication.clipboard().setText(self.time().toString(self.displayFormat()))
        )

        paste_act = QAction(text=Lng.paste, parent=menu)
        paste_act.triggered.connect(self._paste_time)

        menu.addAction(copy_act)
        menu.addAction(paste_act)
        menu.show_menu_under_cursor(a0)

    def _paste_time(self, *args):
        text = QApplication.clipboard().text().strip()
        t = QTime.fromString(text, self.displayFormat())
        if not t.isValid():
            t = QTime.fromString(text, "HH:mm")
        if t.isValid():
            self.setTime(t)


class USlider(QSlider):
    clicked = pyqtSignal(int)

    def __init__(self):
        super().__init__()
        self.valueChanged.connect(self._on_value_changed)

    def mousePressEvent(self, ev):
        if ev.button() != Qt.MouseButton.LeftButton:
            ev.ignore()
            return

        ratio = ev.pos().x() / self.width()
        value = self.minimum() + round(ratio * (self.maximum() - self.minimum()))
        self.setValue(value)
        ev.accept()
        return super().mousePressEvent(ev)

    def wheelEvent(self, e) -> None:
        if e:
            e.ignore()

    def _on_value_changed(self, value: int):
        self.blockSignals(True)
        self.setValue(value)
        self.blockSignals(False)
        self.clicked.emit(value)


# =====================================================================
# СПИСКИ, ДЕРЕВЬЯ, ТАБЛИЦЫ
# =====================================================================

class UListWidgetItem(QListWidgetItem):
    def __init__(self, parent: QListWidget, text: str):
        super().__init__(text, parent)

    def set_checkable(self):
        self.setFlags(self.flags() | Qt.ItemFlag.ItemIsUserCheckable)
        self.setCheckState(Qt.CheckState.Unchecked)


class UListSpacerItem(QListWidgetItem):
    def __init__(self, parent: QListWidget):
        super().__init__()
        self.setFlags(Qt.ItemFlag.NoItemFlags)


class UListWidget(TransparentListWidget):
    def __init__(self):
        super().__init__()
        self.horizontalScrollBar().setDisabled(True)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setIconSize(QSize(16, 16))


class UTreeWidgetItem(QTreeWidgetItem):
    def __init__(self, parent: QTreeWidget | QTreeWidgetItem, texts: str | list[str]):
        if isinstance(texts, str):
            texts = [texts]
        super().__init__(parent, texts)


class RoundedRowDelegate(QStyledItemDelegate):
    def paint(self, painter, option, index):
        view = option.widget
        if view is None or index.column() != 0:
            super().paint(painter, option, index)
            return

        if view.selectionModel().isSelected(index):
            text = QColor(view.theme.sel_text)
            opt = QStyleOptionViewItem(option)
            pal = QPalette(opt.palette)
            pal.setColor(QPalette.ColorRole.Text, text)
            pal.setColor(QPalette.ColorRole.HighlightedText, text)
            opt.palette = pal
            super().paint(painter, opt, index)
            return

        super().paint(painter, option, index)


class UTreeWidget(TransparentTreeWidget):
    BRANCH_ICON_X = 3   # x левого края иконки ветки от края viewport, подбирается по скриншоту
    GAP = 5  # px между левым краем подсветки и иконкой

    def __init__(self):
        super().__init__()
        self.horizontalScrollBar().setDisabled(True)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setIconSize(QSize(16, 16))
        self.setHeaderHidden(True)
        self.setAutoScroll(False)
        self.setIndentation(15)
        self.setItemDelegate(RoundedRowDelegate(self))

        # Оставляем: без этой строки Qt снова рисует серый прямоугольник у branch
        pal = self.palette()
        pal.setColor(QPalette.ColorRole.Highlight, QColor(0, 0, 0, 0))
        self.setPalette(pal)

    @property
    def theme(self):
        return ThemeChanger.tree_theme

    def drawRow(self, painter, option, index):
        if self.selectionModel().isSelected(index):
            t = self.theme

            # Абсолютная позиция: одна и та же для всех строк, потому что
            # option.rect всегда начинается с края viewport
            left = max(0, self.BRANCH_ICON_X - self.GAP)

            rect = QRectF(
                left,
                option.rect.y() + t.v_margin,
                self.viewport().width() - left - t.h_margin,
                option.rect.height() - 2 * t.v_margin,
            )
            path = QPainterPath()
            path.addRoundedRect(rect, t.sel_radius, t.sel_radius)

            painter.save()
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            painter.fillPath(path, QColor(t.sel_color))
            painter.restore()

            option = QStyleOptionViewItem(option)
            option.state &= ~QStyle.StateFlag.State_Selected

        super().drawRow(painter, option, index)


class UTreeView(TransparentTreeView):
    def __init__(self, parent=None):
        super().__init__(parent)


class UTableWidget(QTableWidget):
    pass


# =====================================================================
# ПРОКРУТКА
# =====================================================================

class UScrollVerticalArea(TransparentScrollArea):
    def __init__(self):
        super().__init__()
        self.setWidgetResizable(True)
        self.setAcceptDrops(True)
        self.horizontalScrollBar().setDisabled(True)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)


# =====================================================================
# ЗАГОЛОВКИ И КАРТОЧКИ
# =====================================================================

class _TitleTextLabel(TransparentLabel):
    def __init__(self, text="", parent=None):
        super().__init__(text, parent)


class TitleTextWidget(TransparentWidget):
    def __init__(self, text: str, svg: Path | None = None):
        super().__init__()
        self.h_layout = QHBoxLayout(self)
        self.h_layout.setSpacing(10)
        self.h_layout.setContentsMargins(0, 0, 0, 0)

        self.svg_widget = None
        if svg is not None:
            self.svg_widget = QSvgWidget(str(svg))
            self.svg_widget.setFixedSize(23, 23)
            self.h_layout.addWidget(self.svg_widget)

        self.text_widget = _TitleTextLabel(text)
        self.h_layout.addWidget(self.text_widget)


class TitleWidget(TransparentWidget):
    def __init__(self, title: str, descr: str = None, title_svg: Path | None = None, sep: bool = True):
        super().__init__()

        sp = QSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Maximum)
        sp.setHeightForWidth(True)
        self.setSizePolicy(sp)

        self.v_lay = QVBoxLayout(self)
        self.v_lay.setContentsMargins(0, 0, 0, 0)
        self.v_lay.setSpacing(5)

        self.title_widget = TitleTextWidget(title, title_svg)
        self.v_lay.addWidget(self.title_widget)

        if sep:
            self.sep = USep()
            self.v_lay.addWidget(self.sep)

        if descr:
            self.description_widget = WrapLabel(self, descr)
            self.description_widget.set_style("regular", "regular", "regular")
            self.v_lay.addWidget(self.description_widget)

    def hasHeightForWidth(self) -> bool:
        return self.v_lay.hasHeightForWidth()

    def heightForWidth(self, width: int) -> int:
        return self.v_lay.totalHeightForWidth(width)

    def add_title_button(self, widget: TransparentButton):
        self.title_widget.h_layout.addStretch()
        self.title_widget.h_layout.addWidget(widget)

    def set_margins(self, l, t, r, b):
        self.v_lay.setContentsMargins(l, t, r, b)


class ArrowActionWidget(LightHoverGroupBox):
    """Карточка с заголовком, описанием и стрелкой. Испускает clicked по клику в любом месте карточки."""
    clicked = pyqtSignal()

    def __init__(self, title: str, description: str, icon: Path, parent=None):
        super().__init__(parent=parent)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Maximum)

        main_lay = QHBoxLayout(self)
        main_lay.setContentsMargins(10, 5, 10, 5)
        main_lay.setSpacing(10)

        content = TransparentWidget()
        self.text_lay = QVBoxLayout(content)
        self.text_lay.setContentsMargins(0, 0, 0, 0)
        self.text_lay.setSpacing(7)
        self.text_lay.addWidget(TitleWidget(title, description, icon, sep=False))

        self.start_btn = QSvgWidget(str(gray("arrow_right.svg")))
        self.start_btn.setFixedSize(15, 15)

        main_lay.addWidget(content, 1)
        main_lay.addWidget(self.start_btn, 0, Qt.AlignmentFlag.AlignVCenter)

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton and self.rect().contains(event.pos()):
            self.clicked.emit()
        super().mouseReleaseEvent(event)


class TagWidget(TransparentFrame):
    right_svg_clicked = pyqtSignal()
    clicked = pyqtSignal()

    qss_property_name = "style"
    qss_blue = "blue"
    qss_gray = "gray"
    qss_transparent = "transparent"
    qss_green = "green"
    qss_yellow = "yellow"
    qss_red = "red"

    def __init__(self, text: str = None, l_svg: Path = None, r_svg: Path = None, max_text_width: int = 150):
        super().__init__()
        self.qss_style = self.qss_gray
        self.setFixedHeight(25)
        self.setProperty(self.qss_property_name, self.qss_gray)
        self.set_qss_style(self.qss_gray)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

        self.h_lay = QHBoxLayout(self)
        self.h_lay.setContentsMargins(7, 2, 7, 2)
        self.h_lay.setSpacing(6)
        self.h_lay.setAlignment(Qt.AlignmentFlag.AlignCenter)

        if l_svg:
            self.left_svg_widget = QSvgWidget(str(l_svg))
            self.left_svg_widget.setFixedSize(14, 14)
            self.h_lay.addWidget(self.left_svg_widget)

        text = text if text else ""
        self.text_widget = TransparentLabel(text)
        self.text_widget.setMaximumWidth(max_text_width)
        self.text_widget.set_elide(True, ignore_width=False)
        self.h_lay.addWidget(self.text_widget)

        if r_svg:
            right_svg_wrapper = TransparentWidget()
            self.h_lay.addWidget(right_svg_wrapper)
            self.right_svg_lay = QVBoxLayout(right_svg_wrapper)
            self.right_svg_lay.setContentsMargins(0, 0, 0, 0)
            self.right_svg_lay.setSpacing(0)

            self.right_svg_widget = QSvgWidget(str(r_svg))
            self.right_svg_widget.mouseReleaseEvent = self.right_svg_cmd
            self.right_svg_widget.setFixedSize(14, 14)
            self.right_svg_lay.addWidget(self.right_svg_widget)

    def set_qss_style(self, qss_style: str):
        self.qss_style = qss_style
        self.setProperty(self.qss_property_name, qss_style)
        self.style().unpolish(self)
        self.style().polish(self)
        self.update()

    def right_svg_cmd(self, *args):
        self.right_svg_clicked.emit()

    def mouseReleaseEvent(self, a0):
        self.clicked.emit()
        return super().mouseReleaseEvent(a0)


# =====================================================================
# КОМПОНОВКА
# =====================================================================

class FlowLayout(QLayout):
    def __init__(self, parent=None, spacing=7):
        super().__init__(parent)
        self.items = []
        self.spacing = spacing

    def clear(self):
        while self.count():
            child = self.takeAt(0)
            if child and child.widget():
                # Уничтожаем сам виджет, чтобы он не завис в памяти и на экране
                child.widget().deleteLater()
        self.update()

    def addItem(self, item):
        self.items.append(item)

    def count(self):
        return len(self.items)

    def itemAt(self, index):
        if 0 <= index < len(self.items):
            return self.items[index]
        return None

    def takeAt(self, index):
        if 0 <= index < len(self.items):
            return self.items.pop(index)
        return None

    def expandingDirections(self):
        return Qt.Orientation(0)

    def hasHeightForWidth(self):
        return True

    def heightForWidth(self, width):
        return self._do_layout(QRect(0, 0, width, 0), True)

    def setGeometry(self, rect):
        super().setGeometry(rect)
        self._do_layout(rect, False)

    def sizeHint(self):
        return self.minimumSize()

    def minimumSize(self):
        size = QSize(0, 0)

        for item in self.items:
            size = size.expandedTo(item.minimumSize())

        margins = self.contentsMargins()
        size += QSize(margins.left() + margins.right(), margins.top() + margins.bottom())

        return size

    def _do_layout(self, rect, test_only):
        margins = self.contentsMargins()
        rect = rect.adjusted(
            margins.left(),
            margins.top(),
            -margins.right(),
            -margins.bottom()
        )

        x = rect.x()
        y = rect.y()
        line_height = 0

        for item in self.items:
            item_size = item.sizeHint()
            next_x = x + item_size.width() + self.spacing

            if next_x - self.spacing > rect.right() and line_height > 0:
                x = rect.x()
                y += line_height + self.spacing
                next_x = x + item_size.width() + self.spacing
                line_height = 0

            if not test_only:
                item.setGeometry(QRect(QPoint(x, y), item_size))

            x = next_x
            line_height = max(line_height, item_size.height())

        return y + line_height - rect.y() + margins.bottom()


# =====================================================================
# ОКНО
# =====================================================================

class MacControlButton(QPushButton):
    traffic_lights_path = Static.ICONS / "traffic_lights"

    def __init__(self, btn_type: str, parent=None):
        super().__init__(parent)
        self.btn_type = btn_type  # 'close', 'minimize', 'maximize'
        self.setFixedSize(12, 12)

        self.is_window_focused = True
        self.is_group_hovered = False
        self.is_pressed = False

        self.update_icon()

    def update_icon(self):
        # Если окно не в фокусе ИЛИ кнопка отключена — ставим серую иконку
        if not self.isEnabled() or not self.is_window_focused:
            icon_path = f"{self.traffic_lights_path}/unfocused.svg"
        elif self.is_pressed:
            icon_path = f"{self.traffic_lights_path}/{self.btn_type}/active.svg"
        elif self.is_group_hovered:
            icon_path = f"{self.traffic_lights_path}/{self.btn_type}/hover.svg"
        else:
            icon_path = f"{self.traffic_lights_path}/{self.btn_type}/default.svg"

        self.setIcon(QIcon(icon_path))
        self.setIconSize(QSize(12, 12))

    def mousePressEvent(self, e):
        if e.button() == Qt.MouseButton.LeftButton:
            self.is_pressed = True
            self.update_icon()
        return super().mousePressEvent(e)

    def mouseReleaseEvent(self, e):
        self.is_pressed = False
        self.update_icon()
        return super().mouseReleaseEvent(e)


class TitleBar(TransparentWidget):
    TRAFFIC_LIGHT_WIDTH = 0

    def __init__(self, parent: QMainWindow):
        super().__init__(parent)
        self.setFixedHeight(28)

        self.parent_ = parent
        self._drag_pos = None

        self.h_layout = QHBoxLayout(self)
        self.h_layout.setContentsMargins(0, 0, 0, 0)
        self.h_layout.setSpacing(0)

        # --- 1. Контейнер для кнопок-светофоров ---
        self.buttons_widget = TransparentWidget()
        self.buttons_layout = QHBoxLayout(self.buttons_widget)
        self.buttons_layout.setAlignment(Qt.AlignmentFlag.AlignVCenter)

        self.close_btn = MacControlButton('close')  # (12px)
        self.min_btn = MacControlButton('minimize')  # (12px)
        self.max_btn = MacControlButton('maximize')  # (12px)

        self.close_btn.clicked.connect(self.parent_.close)
        self.min_btn.clicked.connect(self.parent_.showMinimized)
        self.max_btn.clicked.connect(self.toggle_maximize)

        self.buttons_layout.setContentsMargins(0, 0, 0, 0)
        self.buttons_layout.setSpacing(0)
        self.buttons_layout.addSpacing(10)
        self.buttons_layout.addWidget(self.close_btn)
        self.buttons_layout.addSpacing(8)
        self.buttons_layout.addWidget(self.min_btn)
        self.buttons_layout.addSpacing(8)
        self.buttons_layout.addWidget(self.max_btn)
        self.buttons_layout.addSpacing(15)

        self.h_layout.addWidget(self.buttons_widget)
        self.buttons_widget.adjustSize()
        TitleBar.TRAFFIC_LIGHT_WIDTH = self.buttons_widget.sizeHint().width()

        # --- 2. Контейнер для заголовка или кастомного виджета ---
        self.content_container = TransparentWidget()
        self.content_container.setSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Preferred
        )

        self.content_layout = QVBoxLayout(self.content_container)
        self.content_layout.setContentsMargins(0, 0, 0, 0)

        self.title_label = TransparentLabel()
        self.title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.content_layout.addWidget(self.title_label)

        self.h_layout.addWidget(self.content_container)

        # --- 3. Балансировочная пустышка справа ---
        # Ширина: 10 + 36 + 16 + 15 = 77 пикселей
        self.right_spacer = TransparentWidget()
        self.right_spacer.setFixedWidth(self.TRAFFIC_LIGHT_WIDTH)
        self.h_layout.addWidget(self.right_spacer)

        self.close_btn.installEventFilter(self)
        self.min_btn.installEventFilter(self)
        self.max_btn.installEventFilter(self)

    def set_custom_widget(self, widget: TransparentWidget):
        # Прячем стандартный текст вместо его удаления
        self.title_label.hide()

        # Безопасно удаляем старые кастомные виджеты, не трогая title_label
        for i in reversed(range(self.content_layout.count())):
            item = self.content_layout.itemAt(i)
            w = item.widget()
            if w and w != self.title_label:
                self.content_layout.removeItem(item)
                w.deleteLater()

        self.content_layout.addWidget(widget)
        self.right_spacer.hide()

    def set_title_text(self, text: str):
        # Удаляем любые кастомные виджеты, если они были добавлены
        for i in reversed(range(self.content_layout.count())):
            item = self.content_layout.itemAt(i)
            w = item.widget()
            if w and w != self.title_label:
                self.content_layout.removeItem(item)
                w.deleteLater()

        # Снова показываем наш текстовый лейбл
        self.title_label.setText(text)
        self.title_label.show()
        self.right_spacer.show()

    def set_group_hovered(self, state: bool):
        self.close_btn.is_group_hovered = state
        self.min_btn.is_group_hovered = state
        self.max_btn.is_group_hovered = state
        self.close_btn.update_icon()
        self.min_btn.update_icon()
        self.max_btn.update_icon()

    def set_window_focused(self, state: bool):
        self.close_btn.is_window_focused = state
        self.min_btn.is_window_focused = state
        self.max_btn.is_window_focused = state
        self.close_btn.update_icon()
        self.min_btn.update_icon()
        self.max_btn.update_icon()

    def toggle_maximize(self):
        if self.parent_.isMaximized():
            self.parent_.showNormal()
        else:
            self.parent_.showMaximized()

    def set_close_only(self):
        self.min_btn.setEnabled(False)
        self.max_btn.setEnabled(False)
        self.min_btn.update_icon()
        self.max_btn.update_icon()

    def eventFilter(self, a0, a1):
        if a0 in (self.close_btn, self.min_btn, self.max_btn):
            if a1.type() == QEvent.Type.Enter:
                self.set_group_hovered(True)
            elif a1.type() == QEvent.Type.Leave:
                self.set_group_hovered(False)
        return super().eventFilter(a0, a1)

    def mousePressEvent(self, a0):
        if a0.button() == Qt.MouseButton.LeftButton:
            self._drag_pos = a0.globalPosition().toPoint()

    def mouseMoveEvent(self, a0):
        if self._drag_pos is not None:
            delta = a0.globalPosition().toPoint() - self._drag_pos
            self.parent_.move(self.parent_.pos() + delta)
            self._drag_pos = a0.globalPosition().toPoint()

    def mouseReleaseEvent(self, a0):
        self._drag_pos = None


class UMainWindow(QMainWindow):
    win_list: list["UMainWindow"] = []

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setup_window()

    def setWindowTitle(self, title: str):
        self.title_bar.set_title_text(title)
        return super().setWindowTitle(title)

    def setup_window(self):
        central_widget = UFrame()
        self.setCentralWidget(central_widget)

        self.window_layout = QVBoxLayout(central_widget)
        self.window_layout.setContentsMargins(0, 0, 0, 0)
        self.window_layout.setSpacing(0)

        self.title_bar = TitleBar(self)
        self.window_layout.addWidget(self.title_bar)

        self.sep_container = TransparentWidget()
        self.sep_layout = QVBoxLayout(self.sep_container)
        self.sep_layout.setContentsMargins(5, 1, 5, 1)
        self.sep_layout.setSpacing(0)
        self.sep = USep()
        self.sep_layout.addWidget(self.sep)
        self.window_layout.addWidget(self.sep_container)
        self.sep_container.setVisible(False)

        self.central_layout = QVBoxLayout()
        self.central_layout.setContentsMargins(10, 5, 10, 10)
        self.central_layout.setSpacing(10)
        self.window_layout.addLayout(self.central_layout)

        self.register_window()

    def set_titlebar_height(self, h: int):
        self.title_bar.setFixedHeight(h)

    def show_titlebar_sep(self):
        self.sep_container.setVisible(True)

    def register_window(self):
        self.win_list.append(self)
        oid = id(self)
        self.destroyed.connect(lambda *_: UMainWindow._drop_by_id(oid))

    @classmethod
    def _drop_by_id(cls, oid: int):
        cls.win_list[:] = [w for w in cls.win_list if id(w) != oid]

    def unregister_window(self):
        self._drop_by_id(id(self))

    def center_to_parent(self, parent: QWidget):
        try:
            geo = self.geometry()
            geo.moveCenter(parent.geometry().center())
            self.setGeometry(geo)
        except Exception as e:
            print("center error:", e)

    def set_always_on_top(self):
        self.setWindowModality(Qt.WindowModality.ApplicationModal)

    def set_close_only(self):
        self.title_bar.set_close_only()

    def closeEvent(self, event: QCloseEvent | None):
        self.unregister_window()
        return super().closeEvent(event)

    def changeEvent(self, a0):
        if a0.type() == QEvent.Type.ActivationChange:
            self.title_bar.set_window_focused(self.isActiveWindow())
        return super().changeEvent(a0)

    def set_fixed_height_wraps(self):
        wrap_labels = self.findChildren(WrapLabel)
        if not wrap_labels:
            raise Exception("UMainWindow нет WrapLabels, фиксируй высоту обычным способом")

        layout = self.centralWidget().layout()
        layout.activate()
        width = self.width() if self.width() > 0 else self.minimumWidth()
        self.setFixedHeight(layout.totalHeightForWidth(width))

    def change_top_margin(self, value: int):
        m = self.central_layout.contentsMargins()
        self.setContentsMargins(m.left(), value, m.right(), m.bottom())


class AllertWin(UMainWindow):
    WIDTH = 250
    BUTTONS: dict[str, type[UPushButton]] = {
        "red": RedButton,
        "blue": ActiveButton,
        "regular": UPushButton,
    }
    ICONS = {
        "red": "red_warning.svg",
        "blue": "info.svg",
        "yellow": "yellow_warning.svg",
        "green": "green_checkmark.svg",
    }

    ok_clicked = pyqtSignal()
    cancel_clicked = pyqtSignal()

    def __init__(
        self,
        text: str,
        confirm_btn: Literal["red", "blue", "regular"],
        icon: Literal["red", "blue", "yellow", "green"],
    ):
        super().__init__()
        self.setFixedWidth(self.WIDTH)
        self.set_always_on_top()
        self.set_close_only()
        self.show_titlebar_sep()

        if icon == "green":
            tit = Static.APP_NAME
        else:
            tit = Lng.attention
        self.setWindowTitle(tit)

        self.central_layout.setContentsMargins(15, 15, 15, 15)
        self.central_layout.setSpacing(0)
        self.central_layout.setAlignment(Qt.AlignmentFlag.AlignTop)

        self.confirm_button_cls = self.BUTTONS[confirm_btn]

        self._setup_icon(str(Static.COLOR_ICONS / self.ICONS[icon]))
        self.central_layout.addSpacing(5)
        self._setup_text(text)
        self._add_buttons()
        self.set_fixed_height_wraps()

    def _setup_icon(self, icon_path: str):
        self.svg_widget = QSvgWidget(icon_path)
        self.svg_widget.setFixedSize(65, 65)
        self.central_layout.addWidget(
            self.svg_widget,
            alignment=Qt.AlignmentFlag.AlignCenter,
        )

    def _setup_text(self, text: str):
        self.description_label = WrapLabel(self, text)
        self.description_label.set_style("gray", "regular", "regular")
        self.description_label.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.central_layout.addSpacing(5)
        self.central_layout.addWidget(
            self.description_label,
            alignment=Qt.AlignmentFlag.AlignCenter,
        )
        self.central_layout.addSpacing(5)

    def _add_buttons(self):
        self.central_layout.addSpacing(5)
        self.confirm_btn = self.confirm_button_cls(Lng.confirm)
        self.confirm_btn.clicked.connect(self.on_confirm)
        self.central_layout.addWidget(self.confirm_btn)

    def on_confirm(self):
        self.ok_clicked.emit()
        self.deleteLater()

    def on_cancel(self):
        self.cancel_clicked.emit()
        self.deleteLater()

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Escape:
            self.on_cancel()
        else:
            super().keyPressEvent(event)


class ConfirmWin(AllertWin):
    def _add_buttons(self):
        super()._add_buttons()
        self.cancel_btn = UPushButton(Lng.cancel)
        self.cancel_btn.clicked.connect(self.on_cancel)
        self.central_layout.addSpacing(5)
        self.central_layout.addWidget(self.cancel_btn)