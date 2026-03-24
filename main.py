"""Tuntable — 360° Product Viewer Generator. Entry point."""

import sys
import os
import tkinter as tk

# Ensure the app's directory is on the Python path (for PyInstaller)
if getattr(sys, "frozen", False):
    os.chdir(os.path.dirname(sys.executable))
    sys.path.insert(0, os.path.dirname(sys.executable))
else:
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from gui import TuntableApp


def main():
    root = tk.Tk()
    app = TuntableApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
