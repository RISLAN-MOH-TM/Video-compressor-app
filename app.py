"""
app.py — Entry point for the Video Compressor desktop application.
"""

import sys
import os

# Ensure the project root is on sys.path so "core" and "ui" resolve correctly
# when launched as a script or as a frozen .exe
if getattr(sys, "frozen", False):
    # Running inside a PyInstaller bundle
    BASE_DIR = sys._MEIPASS  # noqa: SLF001
else:
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))

if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from ui.main_window import MainWindow  # noqa: E402


def main():
    app = MainWindow()
    app.mainloop()


if __name__ == "__main__":
    main()
