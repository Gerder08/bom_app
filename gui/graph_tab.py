import tkinter as tk
from tkinter import ttk
from gui.tree_drawer import TreeDrawer

class GraphTab:
    def __init__(self, notebook, db, parent_app):
        self.db = db
        self.parent = parent_app
        self.frame = ttk.Frame(notebook)
        notebook.add(self.frame, text="Древо сборки")
        self.drawer = None
        self.zoom = 1.0
        self.offset_x = 0
        self.offset_y = 0
        self._build()

    def _build(self):
        top = ttk.Frame(self.frame)
        top.pack(fill=tk.X, padx=5, pady=5)
        ttk.Label(top, text="Сборка:").pack(side=tk.LEFT)
        self.assembly_combo = ttk.Combobox(top, state="readonly", width=30)
        self.assembly_combo.pack(side=tk.LEFT, padx=5)
        self.assembly_combo.bind("<<ComboboxSelected>>", lambda e: self.refresh())

        ttk.Button(top, text="Обновить", command=self.refresh).pack(side=tk.LEFT, padx=5)
        self.mode_btn = ttk.Button(top, text="Расширенный режим", command=self.toggle_mode)
        self.mode_btn.pack(side=tk.LEFT, padx=5)
        ttk.Button(top, text="Сброс масштаба", command=self.reset_zoom).pack(side=tk.LEFT, padx=5)
        ttk.Button(top, text="Свернуть все", command=self.collapse_all).pack(side=tk.LEFT, padx=5)
        ttk.Button(top, text="Развернуть все", command=self.expand_all).pack(side=tk.LEFT, padx=5)
        self.zoom_label = ttk.Label(top, text="100%")
        self.zoom_label.pack(side=tk.LEFT, padx=10)

        self.canvas = tk.Canvas(self.frame, bg="#f0f0f0", highlightthickness=0)
        self.canvas.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        self.canvas.bind("<MouseWheel>", self.zoom_wheel)
        self.canvas.bind("<Button-4>", self.zoom_wheel)
        self.canvas.bind("<Button-5>", self.zoom_wheel)
        self.canvas.bind("<ButtonPress-1>", self.pan_start)
        self.canvas.bind("<B1-Motion>", self.pan_move)

        self.pan_start_x = 0
        self.pan_start_y = 0

        # Заполняем комбобокс и рисуем начальную сборку
        self.refresh()

    def refresh(self):
        # Обновить список сборок
        assemblies = self.db.get_all_items(type_filter='assembly')
        names = [f"{a['item_id']} - {a['name']}" for a in assemblies]
        self.assembly_combo['values'] = names
        if names and not self.assembly_combo.get():
            self.assembly_combo.current(0)
        # Получить выбранную сборку
        val = self.assembly_combo.get()
        if not val:
            return
        try:
            assembly_id = int(val.split(' - ')[0])
        except:
            return
        # Создать новый TreeDrawer для выбранной сборки
        self.drawer = TreeDrawer(self.canvas, self.db, assembly_id)
        self.drawer.mode = "simple" if self.mode_btn.cget("text") == "Расширенный режим" else "detailed"
        self.drawer.zoom = self.zoom
        self.drawer.offset_x = self.offset_x
        self.drawer.offset_y = self.offset_y
        self.drawer.draw()

    def toggle_mode(self):
        if self.drawer:
            self.drawer.mode = "detailed" if self.drawer.mode == "simple" else "simple"
            self.mode_btn.config(text="Простой режим" if self.drawer.mode == "detailed" else "Расширенный режим")
            self.drawer.draw()

    def collapse_all(self):
        if self.drawer:
            self.drawer.collapse_all()

    def expand_all(self):
        if self.drawer:
            self.drawer.expand_all()

    def reset_zoom(self):
        self.zoom = 1.0
        self.offset_x = 0
        self.offset_y = 0
        self.zoom_label.config(text="100%")
        if self.drawer:
            self.drawer.zoom = 1.0
            self.drawer.offset_x = 0
            self.drawer.offset_y = 0
            self.drawer.draw()

    def zoom_wheel(self, event):
        old_zoom = self.zoom
        if event.delta:
            delta = event.delta
        else:
            delta = 120 if event.num == 4 else -120
        if delta > 0:
            new_zoom = min(self.zoom + 0.1, 2.5)
        else:
            new_zoom = max(self.zoom - 0.1, 0.15)
        if new_zoom == old_zoom:
            return

        cursor_x = event.x
        cursor_y = event.y
        canvas_x = cursor_x - self.offset_x
        canvas_y = cursor_y - self.offset_y

        bbox = self.canvas.bbox("all")
        if bbox:
            old_w = bbox[2] - bbox[0]
            old_h = bbox[3] - bbox[1]
            if old_w > 0 and old_h > 0:
                frac_x = canvas_x / old_w
                frac_y = canvas_y / old_h
            else:
                frac_x, frac_y = 0.5, 0.5
        else:
            frac_x, frac_y = 0.5, 0.5

        self.zoom = new_zoom
        self.zoom_label.config(text=f"{int(self.zoom*100)}%")
        if self.drawer:
            self.drawer.zoom = self.zoom
            self.drawer.draw()

        bbox2 = self.canvas.bbox("all")
        if bbox2:
            new_w = bbox2[2] - bbox2[0]
            new_h = bbox2[3] - bbox2[1]
            new_abs_x = frac_x * new_w
            new_abs_y = frac_y * new_h
            self.offset_x = cursor_x - new_abs_x
            self.offset_y = cursor_y - new_abs_y
            if self.drawer:
                self.drawer.offset_x = self.offset_x
                self.drawer.offset_y = self.offset_y
                self.drawer.draw()
        return "break"

    def pan_start(self, event):
        self.pan_start_x = event.x
        self.pan_start_y = event.y

    def pan_move(self, event):
        dx = event.x - self.pan_start_x
        dy = event.y - self.pan_start_y
        self.offset_x += dx
        self.offset_y += dy
        if self.drawer:
            self.drawer.offset_x = self.offset_x
            self.drawer.offset_y = self.offset_y
            self.drawer.draw()
        self.pan_start_x = event.x
        self.pan_start_y = event.y