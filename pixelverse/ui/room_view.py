import random

from PySide6.QtCore import QLineF, QDateTime, QLocale, QPoint, QRect, QRectF, Qt, QTimer, Signal
from PySide6.QtGui import QBrush, QColor, QFont, QImage, QPainter, QPen
from PySide6.QtWidgets import QWidget

from .cats import LINES, Cats

# wall, floor, wood, dark, accent, screen
THEMES = [("#8f9a86", "#5b4a44", "#4a2e30", "#241a20", "#e8b94e", "#4f96c8"),
          ("#2f567f", "#182b49", "#22406a", "#0f1f36", "#7fe6a0", "#5fb6e8")]
SPOTS = [("books", "Books", QRect(256, 40, 58, 110)), ("shows", "Shows & Anime", QRect(112, 44, 78, 46)),
         ("movies", "Movies", QRect(204, 48, 34, 28)), ("links", "Other Links", QRect(200, 82, 48, 20)),
         ("youtube", "YouTube", QRect(132, 94, 40, 26)), ("games", "Games", QRect(102, 100, 26, 20)),
         ("music", "Music", QRect(178, 98, 28, 22)), ("completed", "Completed", QRect(88, 62, 20, 24))]
BOOKS = ["#a84a4a", "#d8a550", "#527a8c", "#6d8c5a", "#7a5a8c"]


class RoomView(QWidget):
    opened = Signal(str)

    def __init__(self):
        super().__init__()
        self.cats, self.theme, self.hover, self.frame = Cats(), 0, None, 0
        self.setMouseTracking(True)
        self.setMinimumSize(640, 360)
        self.timer = QTimer(self, interval=100)
        self.timer.timeout.connect(self.step)
        self.timer.start()

    def step(self):
        self.frame += 1
        self.cats.tick()
        self.update()

    def geometry_(self):
        s = min(self.width() / 320, self.height() / 180)
        return s, (self.width() - 320 * s) / 2, (self.height() - 180 * s) / 2

    def scene_point(self, pos):
        s, ox, oy = self.geometry_()
        return QPoint(int((pos.x() - ox) / s), int((pos.y() - oy) / s))

    def mouseMoveEvent(self, e):
        point = self.scene_point(e.position())
        self.hover = next((spot for spot in SPOTS if spot[2].contains(point)), None)
        self.setCursor(Qt.PointingHandCursor if self.hover or QRect(8, 4, 74, 24).contains(point)
                       else Qt.ArrowCursor)

    def mousePressEvent(self, e):
        point = self.scene_point(e.position())
        if QRect(8, 4, 74, 24).contains(point):
            self.opened.emit("calendar")
            return
        for cat in self.cats.all:
            if QRect(int(cat.x), cat.y, 32, 22).contains(point):
                cat.speak(random.choice(LINES[cat.name]))
                return
        self.mouseMoveEvent(e)
        if self.hover:
            self.opened.emit(self.hover[0])

    def scene(self):
        wall, floor, wood, dark, accent, screen = (QColor(c) for c in THEMES[self.theme])
        img = QImage(320, 180, QImage.Format_RGB32)
        img.fill(wall)
        p = QPainter(img)
        f = self.frame

        def r(x, y, w, h, c):
            p.fillRect(x, y, w, h, QColor(c))

        def o(x, y, w, h, c):  # outlined block with a soft edge shadow
            r(x - 1, y - 1, w + 2, h + 2, dark)
            r(x, y, w, h, c)
            p.fillRect(x, y + h - 2, w, 2, QBrush(dark, Qt.Dense4Pattern))

        leaf, cream, sky = "#5f7a5c", "#e6e1c4", "#3f5f8c"
        p.fillRect(0, 0, 320, 8, QBrush(dark, Qt.Dense6Pattern))
        r(0, 142, 320, 38, floor)
        for y in range(146, 180, 9):
            r(0, y, 320, 1, dark)
        # shelf with books and jars
        for i in range(8):
            o(12 + i * 4, 37 + i % 3, 3, 13 - i % 3, BOOKS[i % 5])
        for x in (52, 67):
            o(x, 38, 10, 12, "#7fb0c8")
            r(x + 2, 44, 6, 5, leaf)
            o(x + 2, 35, 6, 3, wood)
        o(8, 51, 74, 3, wood)
        # window with curtain and the cat on the sill
        o(10, 58, 70, 58, wood)
        r(14, 62, 62, 50, sky)
        r(22, 68, 9, 9, accent)
        r(25, 66, 9, 9, sky)
        for i in range(10):
            if (i + f // 6) % 6:
                r(36 + i * 13 % 38, 65 + i * 7 % 24, 1, 1, accent)
        r(14, 98, 62, 14, "#2f4a4a")
        r(44, 62, 2, 50, dark)
        r(54, 90, 10, 8, dark)
        r(55, 87, 2, 3, dark)
        r(61, 87, 2, 3, dark)
        r(52, 97, 15, 15, dark)
        o(73, 56, 8, 66, leaf)
        # pendant lamp and wall clock (real time)
        r(150, 0, 1, 18, dark)
        o(142, 18, 17, 4, dark)
        o(136, 22, 29, 7, dark)
        r(146, 30, 9, 2, "#f4e3a0")
        p.setPen(QPen(dark, 2))
        p.setBrush(QColor(cream))
        p.drawEllipse(215, 12, 24, 24)
        now = QDateTime.currentDateTime().time()
        for angle, length in ((now.hour() % 12 * 30 + now.minute() / 2, 6), (now.minute() * 6, 9)):
            line = QLineF(227, 24, 227, 24 - length)
            line.setAngle(90 - angle)
            p.drawLine(line)
        # TV and framed pictures
        o(114, 46, 74, 42, dark)
        r(117, 49, 68, 34, screen)
        r(117, 72, 68, 11, leaf)
        r(120 + f % 58, 55 + f // 4 % 3, 8, 4, cream)
        r(179, 85, 3, 2, "#e0705a" if f % 10 < 5 else "#8fd08a")
        for x, y, w, h in ((204, 48, 34, 28), (88, 62, 20, 24)):
            o(x, y, w, h, wood)
            r(x + 3, y + 3, w - 6, h - 6, cream)
            r(x + 4, y + h - 10, w - 8, 6, leaf)
            r(x + w // 2 - 2, y + 7, 6, 6, accent)
        for i in range(4):  # link jars
            o(204 + i * 11, 89, 8, 11, "#7fb0c8")
            r(204 + i * 11, 87, 8, 2, dark)
        o(200, 101, 48, 2, wood)
        # bed
        o(0, 140, 74, 30, wood)
        o(0, 128, 24, 14, "#c99a5b")
        o(20, 136, 56, 20, leaf)
        p.fillRect(20, 146, 56, 10, QBrush(dark, Qt.Dense6Pattern))
        # desk with monitor, lamp glow, console, headphones, chair
        p.fillRect(208, 103, 20, 16, QBrush(QColor("#f1e8b0"), Qt.Dense4Pattern))
        o(96, 119, 122, 5, wood)
        o(100, 124, 4, 30, wood)
        o(184, 124, 30, 32, wood)
        for y in (134, 145):
            r(196, y, 7, 2, dark)
        o(132, 94, 40, 20, cream)
        r(135, 97, 34, 14, screen)
        r(148, 115, 8, 4, dark)
        o(105, 110, 20, 8, dark)
        r(109, 113, 5, 2, accent)
        o(186, 101, 12, 2, dark)  # headphones
        o(183, 104, 3, 5, dark)
        o(198, 104, 3, 5, dark)
        o(181, 108, 6, 10, "#c0604c")
        o(197, 108, 6, 10, "#c0604c")
        o(214, 96, 8, 7, dark)
        r(217, 103, 2, 16, dark)
        o(134, 122, 30, 22, leaf)
        o(130, 144, 38, 6, leaf)
        r(148, 150, 3, 12, dark)
        r(137, 160, 25, 3, dark)
        # bookcase
        o(256, 40, 58, 112, wood)
        r(260, 44, 50, 104, floor)
        for row in range(4):
            y = 45 + row * 26
            for i in range(9 if row % 2 else 7):
                h = 14 + (i * 7 + row) % 6
                o(261 + i * 5, y + 20 - h, 3, h, BOOKS[(i + row) % 5])
            if not row % 2:
                o(297, y + 9, 10, 11, cream)
            o(258, y + 20, 54, 3, wood)
        for cat in self.cats.all:
            cat.draw(p, f)
        p.end()
        return img

    def box(self, p, rect, text, size):
        p.setPen(QPen(QColor("#2d1d2e"), 3))
        p.setBrush(QColor("#f8f3e8"))
        p.drawRect(rect)
        font = QFont("Consolas", weight=QFont.Bold)
        font.setPixelSize(max(11, int(size)))
        p.setFont(font)
        p.drawText(rect, Qt.AlignCenter | Qt.TextWordWrap, text)

    def paintEvent(self, e):
        p = QPainter(self)
        p.fillRect(self.rect(), QColor("#120d22"))
        s, ox, oy = self.geometry_()
        p.translate(ox, oy)
        p.drawImage(QRectF(0, 0, 320 * s, 180 * s), self.scene())
        now = QLocale(QLocale.English).toString(QDateTime.currentDateTime(), "h:mm AP\nddd, d MMM  \u25b8")
        self.box(p, QRectF(8 * s, 4 * s, 74 * s, 24 * s), now, 7 * s)
        for cat in self.cats.all:
            if cat.say:
                x = min(max(cat.x - 20, 2), 238)
                self.box(p, QRectF(x * s, (cat.y - 28) * s, 80 * s, 24 * s),
                         f"{cat.name}: {cat.say}", 4.6 * s)
        if self.hover:
            rect = self.hover[2]
            p.setBrush(Qt.NoBrush)
            p.setPen(QPen(QColor("#ff9ad5"), 4))
            p.drawRect(QRectF(rect.x() * s, rect.y() * s, rect.width() * s, rect.height() * s))
            self.box(p, QRectF(min(rect.x(), 250) * s, (rect.y() - 12) * s, 68 * s, 10 * s),
                     self.hover[1], 5 * s)
