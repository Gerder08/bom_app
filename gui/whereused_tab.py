import tkinter as tk
from tkinter import ttk

class WhereUsedTab:
    def __init__(self, notebook, db, parent_app):
        self.db = db
        self.parent = parent_app
        self.frame = ttk.Frame(notebook)
        notebook.add(self.frame, text="Где используется")
        self._build()

    def _build(self):
        top = ttk.Frame(self.frame)
        top.pack(fill=tk.X, padx=5, pady=5)
        ttk.Label(top, text="Элемент:").pack(side=tk.LEFT)
        self.combo = ttk.Combobox(top, state="readonly", width=40)
        self.combo.pack(side=tk.LEFT, padx=5)
        self.combo.bind("<<ComboboxSelected>>", lambda e: self.refresh_tree())

        columns = ("ID сборки", "Название", "Тип", "Количество")
        self.tree = ttk.Treeview(self.frame, columns=columns, show="headings")
        for col in columns:
            self.tree.heading(col, text=col)
        self.tree.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

    def refresh(self):
        items = self.db.get_all_items()
        names = [f"{it['item_id']} - {it['name']} ({it['type']})" for it in items]
        self.combo['values'] = names
        if names:
            self.combo.current(0)
            self.refresh_tree()

    def refresh_tree(self):
        for row in self.tree.get_children():
            self.tree.delete(row)
        val = self.combo.get()
        if not val:
            return
        try:
            item_id = int(val.split(' - ')[0])
        except:
            return
        parents = self.db.get_parents_for_child(item_id)
        for p in parents:
            self.tree.insert("", tk.END, values=(
                p['parent_id'], p['name'], "Сборка" if p['type']=='assembly' else p['type'], p['quantity']
            ))
