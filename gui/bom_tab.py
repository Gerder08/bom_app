import tkinter as tk
from tkinter import ttk, messagebox

class BOMTab:
    def __init__(self, notebook, db, parent_app):
        self.db = db
        self.parent = parent_app
        self.frame = ttk.Frame(notebook)
        notebook.add(self.frame, text="Спецификации (BOM)")
        self._build()

    def _build(self):
        top = ttk.Frame(self.frame)
        top.pack(fill=tk.X, padx=5, pady=5)
        ttk.Label(top, text="Сборка:").pack(side=tk.LEFT)
        self.assembly_combo = ttk.Combobox(top, state="readonly", width=30)
        self.assembly_combo.pack(side=tk.LEFT, padx=5)
        self.assembly_combo.bind("<<ComboboxSelected>>", lambda e: self.refresh_components())
        ttk.Button(top, text="Добавить компонент", command=self.add_component).pack(side=tk.LEFT, padx=5)
        ttk.Button(top, text="Удалить компонент", command=self.remove_component).pack(side=tk.LEFT)
        ttk.Button(top, text="Показать дерево", command=self.show_tree_for_current_assembly).pack(side=tk.LEFT, padx=5)

        columns = ("ID", "Название", "Тип", "Ед.", "Количество")
        self.tree = ttk.Treeview(self.frame, columns=columns, show="headings")
        for col in columns:
            self.tree.heading(col, text=col)
            self.tree.column(col, width=100)
        self.tree.column("ID", width=50)
        self.tree.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        self.tree.bind("<Double-1>", self.on_double_click)

    def refresh(self):
        assemblies = self.db.get_all_items(type_filter='assembly')
        names = [f"{a['item_id']} - {a['name']}" for a in assemblies]
        self.assembly_combo['values'] = names
        if names:
            self.assembly_combo.current(0)
        else:
            self.assembly_combo.set('')
        self.refresh_components()

    def refresh_components(self):
        for row in self.tree.get_children():
            self.tree.delete(row)
        parent_id = self.get_selected_assembly()
        if not parent_id:
            return
        components = self.db.get_bom_for_parent(parent_id)
        for comp in components:
            self.tree.insert("", tk.END, values=(
                comp['child_id'], comp['name'], "Деталь" if comp['type']=='part' else "Сборка",
                comp['unit'], comp['quantity']
            ))

    def get_selected_assembly(self):
        val = self.assembly_combo.get()
        if not val:
            return None
        try:
            return int(val.split(' - ')[0])
        except:
            return None

    def show_tree_for_current_assembly(self):
        assembly_id = self.get_selected_assembly()
        if assembly_id:
            from gui.tree_view import TreeViewWindow
            TreeViewWindow(self.parent.root, self.db, assembly_id)
        else:
            messagebox.showwarning("Нет сборки", "Выберите сборку из списка.")

    def on_double_click(self, event):
        selected = self.tree.selection()
        if not selected:
            return
        values = self.tree.item(selected[0])['values']
        item_id = values[0]
        item = self.db.get_item_by_id(item_id)
        if item and item['type'] == 'assembly':
            from gui.tree_view import TreeViewWindow
            TreeViewWindow(self.parent.root, self.db, item_id)

    def add_component(self):
        parent_id = self.get_selected_assembly()
        if not parent_id:
            messagebox.showwarning("Нет сборки", "Выберите сборку из списка.")
            return
        all_items = self.db.get_all_items()
        existing = {c['child_id'] for c in self.db.get_bom_for_parent(parent_id)}
        choices = [f"{it['item_id']} - {it['name']} ({it['type']})" for it in all_items
                   if it['item_id'] != parent_id and it['item_id'] not in existing]
        if not choices:
            messagebox.showinfo("Нет доступных", "Все возможные компоненты уже добавлены или нет других элементов.")
            return
        dialog = tk.Toplevel(self.parent.root)
        dialog.title("Добавить компонент")
        dialog.geometry("400x200")
        ttk.Label(dialog, text="Компонент:").pack(pady=5)
        combo = ttk.Combobox(dialog, values=choices, state="readonly", width=50)
        combo.pack(pady=5)
        ttk.Label(dialog, text="Количество:").pack()
        qty_entry = ttk.Entry(dialog)
        qty_entry.insert(0, "1")
        qty_entry.pack(pady=5)

        def save():
            if not combo.get():
                return
            child_id = int(combo.get().split(' - ')[0])
            try:
                qty = float(qty_entry.get())
                if qty <= 0:
                    raise ValueError
            except:
                messagebox.showerror("Ошибка", "Количество должно быть положительным числом.")
                return
            self.db.add_bom_item(parent_id, child_id, qty)
            dialog.destroy()
            self.refresh_components()
            self.parent.whereused_tab.refresh()
            self.parent.graph_tab.refresh()

        ttk.Button(dialog, text="Добавить", command=save).pack(pady=10)

    def remove_component(self):
        parent_id = self.get_selected_assembly()
        if not parent_id:
            return
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("Нет выбора", "Выберите компонент для удаления.")
            return
        child_id = self.tree.item(selected[0])['values'][0]
        if messagebox.askyesno("Удаление", "Удалить компонент из спецификации?"):
            self.db.delete_bom_item(parent_id, child_id)
            self.refresh_components()
            self.parent.whereused_tab.refresh()
            self.parent.graph_tab.refresh()
