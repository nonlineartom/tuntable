"""Relathed — a second turn. 360° Product Viewer Generator. Entry point."""

import sys
import os
import tkinter as tk

# When running as a frozen windowed app (no console), sys.stdout/stderr are None.
# This causes subprocess calls to crash. Redirect to devnull early.
if getattr(sys, "frozen", False):
    os.chdir(os.path.dirname(sys.executable))
    sys.path.insert(0, os.path.dirname(sys.executable))
    if sys.stdout is None:
        sys.stdout = open(os.devnull, "w")
    if sys.stderr is None:
        sys.stderr = open(os.devnull, "w")
else:
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from gui import RelathedApp


def main():
    root = tk.Tk()
    app = RelathedApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
