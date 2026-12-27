import threading

from PySide6.QtCore import Qt, QTimer, QUrl, Signal
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (QDialog, QHBoxLayout, QLabel, QLineEdit, QListWidget,
                               QInputDialog, QListWidgetItem, QMessageBox, QPushButton, QVBoxLayout)

from ..media import spotify
from .style import SHEET

RETRO = SHEET
PLAYER = SHEET + """
QLabel#lcd { background:#16141d; color:#8fc8f0; border:4px solid #4a2f34; padding:14px; font:bold 20px "Consolas"; }
"""


def row(layout, *widgets):
    line = QHBoxLayout()
    for w in widgets:
        line.addWidget(w)
    layout.addLayout(line)


class CollectionWindow(QDialog):
    def __init__(self, parent, store, kind, title, style=RETRO):
        super().__init__(parent, Qt.Dialog | Qt.FramelessWindowHint)
        self.store, self.kind, self.drag = store, kind, None
        self.setStyleSheet(style)
        self.resize(470, 460)
        self.box = QVBoxLayout(self)
        close = self.button("X", self.close)
        close.setFixedWidth(44)
        row(self.box, QLabel(title, objectName="bar"), close)
        self.search = QLineEdit(placeholderText="Search")
        self.search.textChanged.connect(self.reload)
        self.list = QListWidget()
        self.list.currentItemChanged.connect(self.selected)
        self.box.addWidget(self.search)
        self.box.addWidget(self.list)
        self.empty = QLabel(objectName="empty", alignment=Qt.AlignCenter)
        self.box.addWidget(self.empty)
        if kind != "completed":
            self.title = QLineEdit(placeholderText="Title")
            self.url = QLineEdit(placeholderText="Link (optional)")
            row(self.box, self.title, self.url, self.button("+ Add", self.add, "primary"))
        self.open = self.button("Open", self.open_url)
        row(self.box, self.open, self.button("Done / undo", self.toggle), self.button("Edit", self.edit), self.button("Delete", self.delete, "danger"))
        self.reload()

    def button(self, text, slot, role=""):
        b = QPushButton(text, autoDefault=False, objectName=role)
        b.clicked.connect(lambda: slot())
        return b

    def reload(self, *_):
        self.list.clear()
        for id_, title, url, added, done in self.store.items(self.kind, self.search.text()):
            item = QListWidgetItem(f"{'★ ' if done else ''}{title}   ({done or added})")
            item.setData(Qt.UserRole, (id_, url))
            self.list.addItem(item)
        self.empty.setText("" if self.list.count() else "No matches." if self.search.text()
                           else "Nothing here yet.")
        self.empty.setVisible(not self.list.count())
        self.selected()

    def current(self):
        item = self.list.currentItem()
        return item.data(Qt.UserRole) if item else None

    def selected(self, *_):
        self.open.setVisible(bool(self.current() and self.current()[1]))

    def add(self):
        if not self.title.text().strip():
            self.title.setFocus()
            return
        self.store.run("INSERT INTO items(kind,title,url) VALUES(?,?,?)",
                       self.kind, self.title.text().strip(), self.url.text().strip())
        self.title.clear()
        self.url.clear()
        self.reload()

    def open_url(self):
        url = QUrl.fromUserInput(self.current()[1])
        if url.scheme() in ("http", "https", "spotify"):
            QDesktopServices.openUrl(url)
        else:
            QMessageBox.warning(self, "Link", "Only web and Spotify links can be opened.")

    def edit(self):
        if not self.current():
            return
        item = self.current()[0]
        title, url = self.store.db.execute("SELECT title,url FROM items WHERE id=?", (item,)).fetchone()
        title, ok = QInputDialog.getText(self, "Edit", "Title", text=title)
        if ok and title.strip():
            url, ok = QInputDialog.getText(self, "Edit", "Link", text=url or "")
            if ok:
                self.store.run("UPDATE items SET title=?,url=? WHERE id=?", title.strip(), url.strip(), item)
                self.reload()

    def toggle(self):
        if self.current():
            self.store.run("UPDATE items SET done_at = CASE WHEN done_at IS NULL "
                           "THEN CURRENT_DATE END WHERE id=?", self.current()[0])
            self.reload()

    def delete(self):
        if self.current() and QMessageBox.question(self, "Delete", "Delete this item?") == QMessageBox.Yes:
            self.store.run("DELETE FROM items WHERE id=?", self.current()[0])
            self.reload()

    def mousePressEvent(self, e):
        self.drag = e.globalPosition().toPoint() - self.pos()

    def mouseMoveEvent(self, e):
        if self.drag is not None:
            self.move(e.globalPosition().toPoint() - self.drag)

    def mouseReleaseEvent(self, e):
        self.drag = None


class MusicWindow(CollectionWindow):
    playing = Signal(object)

    def __init__(self, parent, store):
        super().__init__(parent, store, "music", "PIXELAMP  -  now playing + our queue", PLAYER)
        self.lcd = QLabel("Looking for Spotify...", objectName="lcd", wordWrap=True)
        self.lcd.setTextFormat(Qt.PlainText)
        self.box.insertWidget(1, self.lcd)
        self.account_window = None
        self.box.addWidget(self.button("My Spotify account: playlists + queue", self.open_account, "primary"))
        controls = QHBoxLayout()
        for text, action in (("|<<", "try_skip_previous_async"),
                             ("> / ||", "try_toggle_play_pause_async"),
                             (">>|", "try_skip_next_async")):
            controls.addWidget(self.button(text, lambda a=action: self.poll(a)))
        self.box.insertLayout(2, controls)
        self.resize(470, 580)
        self.playing.connect(self.show_song)
        self.timer = QTimer(self, interval=2000)
        self.timer.timeout.connect(lambda: self.poll())
        self.timer.start()
        self.poll()

    def open_account(self):
        from .spotify_window import SpotifyWindow
        self.account_window = self.account_window or SpotifyWindow(self)
        self.account_window.show()
        self.account_window.raise_()

    def poll(self, action=None):
        threading.Thread(target=lambda: self.playing.emit(spotify(action)), daemon=True).start()

    def show_song(self, song):
        title, artist, seconds = song
        self.lcd.setText(f"{seconds // 60:02}:{seconds % 60:02}\n{title}\n{artist}")
