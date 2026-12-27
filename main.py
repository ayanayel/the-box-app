import sys
from pathlib import Path

from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication

from pixelverse.ui.main_window import MainWindow

# PyInstaller unpacks bundled files into sys._MEIPASS
BASE = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))

if sys.platform == "win32":  # makes the taskbar use our icon
    import ctypes
    ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("thebox.app")

app = QApplication(sys.argv)
app.setWindowIcon(QIcon(str(BASE / "assets" / "pixelverse.ico")))
window = MainWindow()
window.showMaximized()
sys.exit(app.exec())
