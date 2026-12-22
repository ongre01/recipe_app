"""Recipe App entry point."""

import sys
from PySide6.QtWidgets import QApplication
from PySide6.QtGui import QPalette, QColor
from recipe_app.main_window import MainWindow
from recipe_app.app_style import APP_STYLESHEET


def main():
    app = QApplication(sys.argv)
    app.setStyle("Fusion")

    # Force light palette so Fusion doesn't inherit OS dark colours
    palette = QPalette()
    palette.setColor(QPalette.ColorRole.Window, QColor("#F5F5F5"))
    palette.setColor(QPalette.ColorRole.WindowText, QColor("#212121"))
    palette.setColor(QPalette.ColorRole.Base, QColor("#FFFFFF"))
    palette.setColor(QPalette.ColorRole.AlternateBase, QColor("#F5F5F5"))
    palette.setColor(QPalette.ColorRole.ToolTipBase, QColor("#424242"))
    palette.setColor(QPalette.ColorRole.ToolTipText, QColor("#FFFFFF"))
    palette.setColor(QPalette.ColorRole.Text, QColor("#212121"))
    palette.setColor(QPalette.ColorRole.Button, QColor("#E0E0E0"))
    palette.setColor(QPalette.ColorRole.ButtonText, QColor("#212121"))
    palette.setColor(QPalette.ColorRole.BrightText, QColor("#FFFFFF"))
    palette.setColor(QPalette.ColorRole.Highlight, QColor("#1976D2"))
    palette.setColor(QPalette.ColorRole.HighlightedText, QColor("#FFFFFF"))
    app.setPalette(palette)

    app.setStyleSheet(APP_STYLESHEET)

    window = MainWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
