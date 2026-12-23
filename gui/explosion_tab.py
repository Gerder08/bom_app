import tkinter as tk
from tkinter import ttk, messagebox

class ExplosionTab:
    def __init__(self, notebook, db, parent_app):
        self.db = db
        self.parent = parent_app
        self.frame = ttk.Frame(notebook)
        notebook.add(self.frame, text="Взрыв BOM и сборка")
        self._build()

    def _build(self):
        top = ttk.Frame(self.frame)
        top.pack(fill=tk.X, padx=5, pady=5)
        ttk.Label(top, text="Сборка:").pack(side=tk.LEFT)
        self.assembly_combo = ttk.Combobox(top, state="readonly", width=30)
        self.assembly_combo.pack(side=tk.LEFT, padx=5)
        ttk.Label(top, text="Количество:").pack(side=tk.LEFT, padx=(10,2))
        self.qty_entry = ttk.Entry(top, width=10)
        self.qty_entry.insert(0, "1")
        self.qty_entry.pack(side=tk.LEFT, padx=2)
        ttk.Button(top, text="Рассчитать BOM", command=self.calculate).pack(side=tk.LEFT, padx=5)
        ttk.Button(top, text="Выполнить сборку", command=self.build).pack(side=tk.LEFT)

        columns = ("ID", "Название", "Требуется", "В наличии", "Ед.", "Статус")
        self.tree = ttk.Treeview(self.frame, columns=columns, show="headings")
        for col in columns:
            self.tree.heading(col, text=col)
            self.tree.column(col, width=120)
        self.tree.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

    def refresh(self):
        assemblies = self.db.get_all_items(type_filter='assembly')
        names = [f"{a['item_id']} - {a['name']}" for a in assemblies]
        self.assembly_combo['values'] = names
        if names:
            self.assembly_combo.current(0)

    def calculate(self):
        for row in self.tree.get_children():
            self.tree.delete(row)
        val = self.assembly_combo.get()
        if not val:
            return
        try:
            assembly_id = int(val.split(' - ')[0])
            qty = float(self.qty_entry.get())
            if qty <= 0:
                raise ValueError
        except:
            messagebox.showerror("Ошибка", "Некорректное количество.")
            return
        try:
            parts_needed = self.db.explode_bom(assembly_id, qty)
        except Exception as e:
            messagebox.showerror("Ошибка взрыва BOM", str(e))
            return
        for part_id, need in parts_needed.items():
            item = self.db.get_item_by_id(part_id)
            stock = item['stock']
            status = "Достаточно" if stock >= need - 1e-9 else "Не хватает"
            self.tree.insert("", tk.END, values=(
                part_id, item['name'], f"{need:.2f}", f"{stock:.2f}", item['unit'], status
            ))

    def build(self):
        val = self.assembly_combo.get()
        if not val:
            return
        try:
            assembly_id = int(val.split(' - ')[0])
            qty = float(self.qty_entry.get())
            if qty <= 0:
                raise ValueError
        except:
            messagebox.showerror("Ошибка", "Некорректное количество.")
            return
        try:
            self.db.build_assembly(assembly_id, qty)
            messagebox.showinfo("Сборка выполнена", f"Успешно собрано {qty} ед. изделия.")
            self.parent.refresh_all()
        except Exception as e:
            messagebox.showerror("Ошибка сборки", str(e))
