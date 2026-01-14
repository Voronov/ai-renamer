#!/usr/bin/env python3
"""AI File Renamer - Main entry point."""

import sys
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import Qt

from src.app import MainWindow


def main():
    """Run the application."""
    # Enable high DPI scaling
    QApplication.setHighDpiScaleFactorRoundingPolicy(
        Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
    )

    app = QApplication(sys.argv)
    app.setApplicationName("AI File Renamer")
    app.setOrganizationName("AI Tools")

    # Set application style
    app.setStyle("Fusion")

    window = MainWindow()
    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
