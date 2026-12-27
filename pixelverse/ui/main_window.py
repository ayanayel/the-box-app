from PySide6.QtWidgets import QHBoxLayout, QLineEdit, QMainWindow, QPushButton, QVBoxLayout, QWidget

from ..store import Store
from .calendar_view import CalendarWindow
from .cloud_dialog import SyncController
from .spotify_window import SpotifyWindow
from .style import NIGHT, SHEET
from .room_view import SPOTS, THEMES, RoomView
from .windows import CollectionWindow


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("The Box")
        self.setStyleSheet(f"QMainWindow, QWidget#root {{ background:{NIGHT}; }}" + SHEET)
        self.store, self.windows = Store(), {}
        self.room = RoomView()
        self.room.opened.connect(self.open_window)
        self.chat = QLineEdit(placeholderText="Say something to Feroon, Mini and Spicy, then press Enter")
        self.chat.returnPressed.connect(self.send)
        theme = QPushButton("Change theme")
        theme.clicked.connect(self.next_theme)
        root = QWidget(objectName="root")
        layout = QVBoxLayout(root)
        nav = QHBoxLayout()
        for key, label in [(k, n) for k, n, _ in SPOTS] + [("calendar", "Calendar")]:
            button = QPushButton(label.replace("Shows & Anime", "Shows").replace("Other ", ""))
            button.clicked.connect(lambda _=False, k=key: self.open_window(k))
            nav.addWidget(button)
        self.sync = SyncController(self)
        nav.addWidget(self.sync.button)
        layout.addLayout(nav)
        layout.addWidget(self.room, 1)
        bottom = QHBoxLayout()
        bottom.addWidget(self.chat)
        bottom.addWidget(theme)
        layout.addLayout(bottom)
        self.setCentralWidget(root)

    def send(self):
        if self.chat.text().strip():
            self.room.cats.reply(self.chat.text())
            self.chat.clear()

    def next_theme(self):
        self.room.theme = (self.room.theme + 1) % len(THEMES)

    def music_window(self):
        window = SpotifyWindow(self)
        window.add_links(CollectionWindow(window, self.store, "music", "Music links"))
        return window

    def open_window(self, key):
        if key == "calendar":
            calendar_window = CalendarWindow(self, self.store)
            calendar_window.reload()
            calendar_window.exec()
            return
        if key not in self.windows:
            title = next(label for k, label, _ in SPOTS if k == key)
            self.windows[key] = (self.music_window() if key == "music"
                                 else CollectionWindow(self, self.store, key, title))
        window = self.windows[key]
        window.reload()
        window.show()
        window.raise_()
