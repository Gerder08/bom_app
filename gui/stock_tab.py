import tkinter as tk
from tkinter import ttk, messagebox, simpledialog

class StockTab:
    def __init__(self, notebook, db, parent_app):
        self.db = db
        self.parent = parent_app
        self.frame = ttk.Frame(notebook)
        notebook.add(self.frame, text="Склад")
        self._build()

    def _build(self):
        control = ttk.Frame(self.frame)
        control.pack(fill=tk.X, padx=5, pady=5)
        ttk.Button(control, text="Изменить остаток", command=self.adjust_stock).pack(side=tk.LEFT)

        columns = ("ID", "Название", "Тип", "Остаток", "Место")
        self.tree = ttk.Treeview(self.frame, columns=columns, show="headings")
        for col in columns:
            self.tree.heading(col, text=col)
        self.tree.column("ID", width=50)
        self.tree.column("Название", width=200)
        self.tree.column("Тип", width=100)
        self.tree.column("Остаток", width=100)
        self.tree.column("Место", width=150)
        self.tree.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

    def refresh(self):
        for row in self.tree.get_children():
            self.tree.delete(row)
        items = self.db.get_all_items()
        for it in items:
            self.tree.insert("", tk.END, values=(
                it['item_id'], it['name'], "Деталь" if it['type']=='part' else "Сборка",
                it['stock'], it['location'] or ""
            ))

    def adjust_stock(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("Нет выбора", "Выберите элемент.")
            return
        item_id = self.tree.item(selected[0])['values'][0]
        item = self.db.get_item_by_id(item_id)
        delta = simpledialog.askfloat("Изменение остатка",
                                       f"Введите изменение для '{item['name']}'\n(положительное = приход, отрицательное = расход):",
                                       initial=0.0)
        if delta is not None:
            self.db.adjust_stock(item_id, delta)
            self.refresh()
            self.parent.items_tab.refresh()
