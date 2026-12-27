import calendar

from PySide6.QtCore import QDate, QLocale, QRectF, Qt, Signal
from PySide6.QtGui import QColor, QFont, QPainter, QPen
from PySide6.QtWidgets import QDialog, QHBoxLayout, QLabel, QListWidget, QPushButton, QVBoxLayout, QWidget

from .style import CREAM, INK, LEAF, MOON, SAGE, SHEET, SKY, WOOD

ENGLISH = QLocale(QLocale.English)


class MonthGrid(QWidget):
    picked = Signal(QDate)

    def __init__(self):
        super().__init__()
        self.selected, self.hover, self.marks = QDate.currentDate(), -1, {}
        self.setMinimumSize(490, 350)
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.StrongFocus)

    def first_cell(self):
        first = QDate(self.selected.year(), self.selected.month(), 1)
        return first.addDays(-(first.dayOfWeek() % 7))  # week starts Sunday

    def index_at(self, pos):
        row = int((pos.y() - 30) // ((self.height() - 30) / 6))
        col = int(pos.x() // (self.width() / 7))
        return row * 7 + col if 0 <= row < 6 and 0 <= col < 7 and pos.y() >= 30 else -1

    def mouseMoveEvent(self, e):
        self.hover = self.index_at(e.position())
        self.update()

    def leaveEvent(self, e):
        self.hover = -1
        self.update()

    def mousePressEvent(self, e):
        index = self.index_at(e.position())
        if index >= 0:
            self.picked.emit(self.first_cell().addDays(index))

    def keyPressEvent(self, e):
        step = {Qt.Key_Left: -1, Qt.Key_Right: 1, Qt.Key_Up: -7, Qt.Key_Down: 7}.get(e.key())
        if step:
            self.picked.emit(self.selected.addDays(step))
        else:
            super().keyPressEvent(e)

    def paintEvent(self, e):
        p = QPainter(self)
        w, h = self.width() / 7, (self.height() - 30) / 6
        for i, name in enumerate(("SUN", "MON", "TUE", "WED", "THU", "FRI", "SAT")):
            p.fillRect(QRectF(i * w, 0, w - 3, 26), QColor(WOOD))
            p.setPen(QColor(CREAM))
            p.drawText(QRectF(i * w, 0, w - 3, 26), Qt.AlignCenter, name)
        today, start = QDate.currentDate(), self.first_cell()
        for i in range(42):
            day = start.addDays(i)
            cell = QRectF(i % 7 * w + 1, 30 + i // 7 * h + 1, w - 5, h - 5)
            inside = day.month() == self.selected.month()
            fill = MOON if day == today else (SAGE if not inside else "#cfcbb0" if day < today else CREAM)
            p.fillRect(cell.translated(3, 3), QColor(INK))
            p.fillRect(cell, QColor("#f8f0b8" if i == self.hover else fill))
            p.setPen(QPen(QColor(SKY if day == self.selected else INK), 5 if day == self.selected else 2))
            p.drawRect(cell)
            font = QFont("Consolas")
            font.setPixelSize(17)
            font.setBold(inside)
            p.setFont(font)
            p.setPen(QColor(INK if inside else "#4d4a48"))
            p.drawText(cell.adjusted(8, 5, 0, 0), Qt.AlignLeft | Qt.AlignTop, str(day.day()))
            added, done = self.marks.get(day.toString(Qt.ISODate), ([], []))
            for n, (items, color) in enumerate(((added, SKY), (done, LEAF))):
                if items:
                    box = QRectF(cell.left() + 7 + n * 24, cell.bottom() - 19, 20, 14)
                    p.fillRect(box, QColor(color))
                    font.setPixelSize(11)
                    p.setFont(font)
                    p.setPen(QColor("white"))
                    p.drawText(box, Qt.AlignCenter, str(len(items)))


class CalendarWindow(QDialog):
    def __init__(self, parent, store):
        super().__init__(parent)
        self.store = store
        self.setWindowTitle("Calendar")
        self.setStyleSheet(SHEET)
        self.resize(820, 500)
        page = QHBoxLayout(self)
        left, right = QVBoxLayout(), QVBoxLayout()
        page.addLayout(left, 3)
        page.addLayout(right, 2)
        head = QHBoxLayout()
        self.month = QLabel(objectName="bar", alignment=Qt.AlignCenter)
        for text, slot in (("<", lambda: self.pick(self.grid.selected.addMonths(-1))), (None, None),
                           (">", lambda: self.pick(self.grid.selected.addMonths(1))),
                           ("Today", lambda: self.pick(QDate.currentDate()))):
            if text is None:
                head.addWidget(self.month, 1)
                continue
            button = QPushButton(text, autoDefault=False)
            button.clicked.connect(lambda _=False, s=slot: s())
            head.addWidget(button)
        left.addLayout(head)
        self.grid = MonthGrid()
        self.grid.picked.connect(self.pick)
        left.addWidget(self.grid, 1)
        left.addWidget(QLabel("Blue: items added    Green: items completed"))
        self.day = QLabel(objectName="bar", wordWrap=True)
        self.list = QListWidget(wordWrap=True)
        right.addWidget(self.day)
        right.addWidget(self.list)

    def reload(self):
        self.grid.marks = self.store.activity()
        self.pick(self.grid.selected)

    def pick(self, date):
        self.grid.selected = date
        self.grid.update()
        self.month.setText(ENGLISH.toString(date, "MMMM yyyy"))
        self.day.setText(ENGLISH.toString(date, "dddd, d MMM"))
        self.list.clear()
        added, done = self.grid.marks.get(date.toString(Qt.ISODate), ([], []))
        self.list.addItems([f"Completed: {t}" for t in done] + [f"Added: {t}" for t in added])
        if not added and not done:
            self.list.addItem("Nothing added or completed on this day.")
