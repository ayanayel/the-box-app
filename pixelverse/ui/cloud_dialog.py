import sqlite3, threading

from PySide6.QtCore import QObject, QTimer, Signal
from PySide6.QtWidgets import QDialog, QInputDialog, QLabel, QLineEdit, QPushButton, QVBoxLayout

from ..cloud import sync
from ..cloud.client import Cloud, api_key, save_key
from .style import SHEET


class SyncController(QObject):
    done = Signal(object, object)

    def __init__(self, window):
        super().__init__(window)
        self.window, self.cloud, self.busy = window, Cloud(), False
        self.button = QPushButton("Shared: log in")
        self.button.clicked.connect(lambda: CloudDialog(self).exec())
        self.done.connect(self.finish)
        self.timer = QTimer(self, interval=10000)
        self.timer.timeout.connect(self.run)
        self.timer.start()
        QTimer.singleShot(0, self.run)

    def run(self):
        store = self.window.store
        if self.busy or not self.cloud.signed_in():
            return
        self.busy = True
        self.button.setText("Syncing...")

        def work(pending=None):
            try:
                if not self.cloud.rest("members?select=user_id&limit=1"):
                    raise RuntimeError("Create or join a library")
                self.done.emit(pending, None)
            except Exception as error:
                self.done.emit(None, str(error))

        folder = store.folder
        if not (folder / "shared.db").exists():  # first time: membership check, then migrate
            threading.Thread(target=work, args=("prepare",), daemon=True).start()
            return
        pending = sync.snapshot(store.db)

        def exchange():
            try:
                self.done.emit(sync.exchange(self.cloud, pending), None)
            except Exception as error:
                self.done.emit(None, str(error))
        threading.Thread(target=exchange, daemon=True).start()

    def finish(self, result, error):
        self.busy = False
        try:
            if error:
                raise RuntimeError(error)
            store = self.window.store
            if result == "prepare":
                path = sync.prepare(store.folder)
                store.db.close()
                store.db = sqlite3.connect(path)
                return self.run()
            changed, conflicts = sync.apply(store.db, result)
            self.button.setText(f"Synced ({conflicts} conflicts kept)" if conflicts else "Synced")
            if changed:
                for window in self.window.windows.values():
                    window.reload()
        except Exception as problem:
            self.button.setText("Not synced (click)")
            self.button.setToolTip(str(problem))


class CloudDialog(QDialog):
    def __init__(self, control):
        super().__init__(control.window)
        self.control, cloud = control, control.cloud
        self.setStyleSheet(SHEET)
        self.setWindowTitle("Shared library")
        box = QVBoxLayout(self)
        key = QLineEdit(api_key(), placeholderText="Supabase publishable / anon key")
        email = QLineEdit(placeholderText="Email")
        password = QLineEdit(placeholderText="Password", echoMode=QLineEdit.Password)
        self.status = QLabel(control.button.toolTip(), wordWrap=True)
        for w in (key, email, password):
            box.addWidget(w)

        def sign(new):
            save_key(key.text().strip())
            cloud.login(email.text().strip(), password.text(), new)
            return "Logged in."

        def join():
            code, ok = QInputDialog.getText(self, "Join", "Invitation code")
            if ok:
                cloud.rest("rpc/join_workspace", {"invite": code.strip()})
                return "Joined."

        def invite():
            QInputDialog.getText(self, "Invite", "Send this code (valid 2 days)",
                                 text=cloud.rest("rpc/create_invite", {}))

        for text, action in (("Log in", lambda: sign(False)), ("Sign up", lambda: sign(True)),
                             ("Create shared library", lambda: cloud.rest("rpc/create_workspace", {}) and "Created."),
                             ("Join with code", join), ("Invite my friend", invite),
                             ("Log out", lambda: cloud.logout() or "Logged out.")):
            button = QPushButton(text, autoDefault=False)
            button.clicked.connect(lambda _=False, a=action: self.attempt(a))
            box.addWidget(button)
        box.addWidget(self.status)

    def attempt(self, action):
        try:
            self.status.setText(action() or "")
            self.control.run()
        except Exception as error:
            self.status.setText(str(error))
