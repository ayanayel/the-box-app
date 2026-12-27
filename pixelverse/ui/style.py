"""Colors and shared stylesheet taken from the reference room."""
INK, WOOD, SAGE, CREAM = "#1f1a20", "#4a2f34", "#8f9a86", "#ece8d0"
SKY, MOON, LEAF, RUST, NIGHT = "#4f8fc4", "#e9b93f", "#5f7a5c", "#a4503f", "#211e2a"

SHEET = f"""
QDialog {{ background:{SAGE}; border:4px solid {INK}; }}
QWidget {{ color:{INK}; font:bold 14px "Consolas"; }}
QLabel#bar {{ background:{WOOD}; color:{CREAM}; border:3px solid {INK}; padding:9px; font-size:18px; }}
QLabel#empty {{ color:{INK}; padding:6px; }}
QLineEdit, QListWidget {{ background:{CREAM}; border:3px solid {INK}; padding:7px;
  selection-background-color:{SKY}; }}
QLineEdit:focus, QListWidget:focus {{ border-color:{SKY}; }}
QListWidget::item {{ padding:9px; border-bottom:2px solid #c9c4a8; }}
QListWidget::item:hover {{ background:#dcd7b9; }}
QListWidget::item:selected {{ background:{SKY}; color:white; }}
QPushButton {{ background:{CREAM}; border:2px solid {INK}; border-bottom:5px solid {INK}; padding:6px 10px; }}
QPushButton:hover, QPushButton:focus {{ background:{MOON}; }}
QPushButton:pressed {{ border-bottom-width:2px; margin-top:3px; }}
QPushButton#primary {{ background:{MOON}; }}
QPushButton#danger:hover {{ background:{RUST}; color:white; }}
"""
