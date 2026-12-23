#!/usr/bin/env python3
# -*- coding: utf-8 -*-

from gui.main_window import BOMApp
import tkinter as tk

if __name__ == "__main__":
    root = tk.Tk()
    app = BOMApp(root)
    root.protocol("WM_DELETE_WINDOW", app.on_closing)
    root.mainloop()
