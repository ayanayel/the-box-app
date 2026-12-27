import threading
from urllib.parse import quote
from urllib.request import urlopen

from PySide6.QtCore import QSize, Qt, QUrl, Signal
from PySide6.QtGui import QDesktopServices, QIcon, QPixmap
from PySide6.QtWidgets import (QDialog, QHBoxLayout, QLabel, QListWidget, QListWidgetItem, QPushButton,
                               QTabWidget, QVBoxLayout, QWidget)

from ..spotify_api import Spotify
from .style import SHEET


def label_of(track):
    return f"{track.get('name', '?')}\n{', '.join(a['name'] for a in track.get('artists', []))}"


class SpotifyWindow(QDialog):
    done = Signal(object, object, object)

    def __init__(self, parent, api=None):
        super().__init__(parent)
        self.api, self.version = api or Spotify(), {}
        self.setWindowTitle("Spotify")
        self.setStyleSheet(SHEET)
        self.resize(760, 700)
        self.done.connect(lambda callback, result, error: self.status.setText(error) if error else callback(result))
        box = QVBoxLayout(self)
        self.account = QLabel("Not connected", objectName="bar")
        self.account.setTextFormat(Qt.PlainText)
        box.addWidget(self.account)
        self.buttons(box, ("Connect Spotify", self.connect_account), ("Disconnect", self.disconnect_account),
                     ("Refresh", self.refresh))
        self.now, self.playlists, self.tracks, self.queue = (QListWidget() for _ in range(4))
        self.now.setFixedHeight(76)
        box.addWidget(self.now)
        self.buttons(box, ("Previous", lambda: self.command("/me/player/previous", "POST")),
                     ("Play", lambda: self.command("/me/player/play", "PUT")),
                     ("Pause", lambda: self.command("/me/player/pause", "PUT")),
                     ("Next", lambda: self.command("/me/player/next", "POST")))
        tabs, page = QTabWidget(), QWidget()
        split = QHBoxLayout(page)
        split.addWidget(self.playlists, 2)
        split.addWidget(self.tracks, 3)
        tabs.addTab(page, "My playlists")
        tabs.addTab(self.queue, "Playback queue")
        self.links = None
        self.tabs = tabs
        box.addWidget(tabs)
        for view in (self.now, self.playlists, self.tracks, self.queue):
            view.setIconSize(QSize(48, 48))
        self.playlists.itemClicked.connect(self.load_tracks)
        self.buttons(box, ("Open playlist", lambda: self.open(self.playlists)),
                     ("Open track", lambda: self.open(self.tracks)), ("Add track to queue", self.enqueue))
        self.status = QLabel(wordWrap=True)
        self.status.setTextFormat(Qt.PlainText)
        box.addWidget(self.status)

    def add_links(self, links):
        """The shared music links live in a tab of this window."""
        links.setWindowFlags(Qt.Widget)
        header = links.box.itemAt(0).layout()
        for i in range(header.count()):
            header.itemAt(i).widget().hide()
        links.mousePressEvent = links.mouseMoveEvent = lambda e: None
        links.keyPressEvent = lambda e: e.ignore()
        self.links = links
        self.tabs.addTab(links, "Our music links")

    def reload(self):
        if self.links:
            self.links.reload()

    def buttons(self, box, *pairs):
        line = QHBoxLayout()
        for text, slot in pairs:
            button = QPushButton(text, autoDefault=False)
            button.clicked.connect(lambda _=False, s=slot: s())
            line.addWidget(button)
        box.addLayout(line)

    def task(self, work, callback):
        def run():
            try:
                self.done.emit(callback, work(), None)
            except Exception as error:  # show it, never report success
                self.done.emit(callback, None, str(error))
        threading.Thread(target=run, daemon=True).start()

    def showEvent(self, e):
        super().showEvent(e)
        if self.api.connected():
            self.refresh()

    def connect_account(self):
        self.status.setText("Approve in your browser...")
        self.task(self.api.connect, lambda _: self.refresh())

    def disconnect_account(self):
        self.api.disconnect()
        for view in (self.now, self.playlists, self.tracks, self.queue):
            self.fill(view, [], label_of)
        self.account.setText("Not connected")
        self.status.setText("Login removed from this computer.")

    def fill(self, view, things, text):
        view.clear()
        version = self.version[view] = self.version.get(view, 0) + 1
        for thing in things:
            item = QListWidgetItem(text(thing))
            item.setData(Qt.UserRole, thing)
            view.addItem(item)
            images = thing.get("images") or (thing.get("album") or {}).get("images")
            if images:
                self.task(lambda u=images[-1]["url"]: urlopen(u, timeout=15).read(),
                          lambda data, i=item, v=version: self.set_art(view, i, v, data))

    def set_art(self, view, item, version, data):
        if self.version.get(view) == version:  # list not reloaded meanwhile
            pixmap = QPixmap()
            pixmap.loadFromData(data)
            item.setIcon(QIcon(pixmap))

    def refresh(self):
        self.status.setText("Loading...")
        self.task(lambda: self.api.call("/me"), lambda me: self.account.setText(
            f"Connected: {me.get('display_name') or me.get('id')}"))
        self.task(lambda: self.api.pages("/me/playlists?limit=50"), self.show_playlists)
        self.refresh_queue()

    def show_playlists(self, found):
        self.fill(self.tracks, [], label_of)
        self.fill(self.playlists, [p for p in found if p], lambda p: p["name"])
        self.status.setText(f"{self.playlists.count()} playlists loaded.")

    def load_tracks(self, item):
        playlist = item.data(Qt.UserRole)["id"]
        self.wanted = playlist
        self.fill(self.tracks, [], label_of)
        self.status.setText("Loading tracks (only for playlists you own or collaborate on)...")

        def show(entries):
            if playlist == self.wanted:
                found = [e.get("item") or e.get("track") for e in entries]
                self.fill(self.tracks, [t for t in found if t], label_of)
                self.status.setText(f"{self.tracks.count()} tracks.")
        self.task(lambda: self.api.pages(f"/playlists/{playlist}/items?limit=50"), show)

    def refresh_queue(self):
        def show(data):
            playing = data.get("currently_playing")
            self.fill(self.now, [playing] if playing else [], label_of)
            self.fill(self.queue, data.get("queue", []), label_of)
        self.task(lambda: self.api.call("/me/player/queue"), show)

    def command(self, path, method, message="Sent to Spotify."):
        def work():
            self.api.call(path, method)
            threading.Event().wait(1)  # let Spotify update

        def show(_):
            self.status.setText(message)
            self.refresh_queue()
        self.task(work, show)

    def enqueue(self):
        item = self.tracks.currentItem()
        if not item:
            return self.status.setText("Choose a track first.")
        self.command("/me/player/queue?uri=" + quote(item.data(Qt.UserRole)["uri"]), "POST", "Added to queue.")

    def open(self, view):
        item = view.currentItem()
        url = item and item.data(Qt.UserRole).get("external_urls", {}).get("spotify")
        if url:
            QDesktopServices.openUrl(QUrl(url))
        else:
            self.status.setText("Choose something with a Spotify link.")
