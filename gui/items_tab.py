import tkinter as tk
from tkinter import ttk, messagebox

class AutocompleteEntry(ttk.Entry):
    """Поле ввода с выпадающим списком автодополнения (Toplevel)"""
    def __init__(self, master, complete_values=None, **kwargs):
        super().__init__(master, **kwargs)
        self.complete_values = complete_values or []
        self.var = tk.StringVar()
        self.config(textvariable=self.var)
        self.var.trace('w', self.on_change)
        self.popup = None
        self.listbox = None
        self.bind("<Down>", self.on_down)
        self.bind("<Up>", self.on_up)
        self.bind("<Escape>", self.hide_popup)
        self.bind("<Return>", self.on_return)
        self.bind("<FocusOut>", self.on_focus_out)

    def set_complete_values(self, values):
        self.complete_values = values

    def on_change(self, *args):
        text = self.var.get().strip()
        if not text or text == "Название, ID или описание":
            self.hide_popup()
            return
        matches = [val for val in self.complete_values if text.lower() in val.lower()]
        if matches:
            self.show_popup(matches)
        else:
            self.hide_popup()

    def show_popup(self, matches):
        if self.popup and self.popup.winfo_exists():
            self.popup.destroy()
        self.popup = tk.Toplevel(self)
        self.popup.wm_overrideredirect(True)
        # позиционируем под полем ввода
        x = self.winfo_rootx()
        y = self.winfo_rooty() + self.winfo_height()
        width = self.winfo_width()
        self.popup.geometry(f"{width}x{min(len(matches), 8)*20}+{x}+{y}")
        # self.popup.geometry(f"+{x}+{y}")
        frame = tk.Frame(self.popup, bg="white", relief="solid", bd=1)
        frame.pack(fill=tk.BOTH, expand=True)
        scroll = tk.Scrollbar(frame, orient=tk.VERTICAL)
        self.listbox = tk.Listbox(frame, bg="white", fg="black",
                                  yscrollcommand=scroll.set,
                                  height=min(len(matches), 8))
        scroll.config(command=self.listbox.yview)
        self.listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scroll.pack(side=tk.RIGHT, fill=tk.Y)
        for m in matches:
            self.listbox.insert(tk.END, m)
        self.listbox.bind("<ButtonRelease-1>", self.on_select)
        self.listbox.bind("<Escape>", lambda e: self.hide_popup())
        # Не перехватываем фокус, чтобы не мешать вводу

    def hide_popup(self, event=None):
        if self.popup and self.popup.winfo_exists():
            self.popup.destroy()
        self.popup = None
        self.listbox = None

    def on_select(self, event):
        if self.listbox:
            sel = self.listbox.curselection()
            if sel:
                self.var.set(self.listbox.get(sel[0]))
                self.hide_popup()
                self.event_generate('<<AutocompleteSelected>>')
                self.icursor(tk.END)

    def on_down(self, event):
        if self.listbox:
            self.listbox.focus_set()
            self.listbox.selection_set(0)

    def on_up(self, event):
        if self.listbox:
            self.listbox.focus_set()
            self.listbox.selection_set('end')

    def on_return(self, event):
        self.hide_popup()
        self.event_generate('<<AutocompleteSelected>>')

    def on_focus_out(self, event):
        # Небольшая задержка, чтобы дать время кликнуть по списку
        self.master.after(200, self.hide_popup)


class ItemsTab:
    def __init__(self, notebook, db, parent_app):
        self.db = db
        self.parent = parent_app
        self.frame = ttk.Frame(notebook)
        notebook.add(self.frame, text="Справочник")
        self.sort_column = "name"
        self.sort_reverse = False
        self.search_text = ""
        self._build()

    db_to_type = {
        'part': 'Деталь',
        'assembly': 'Сборка',
        'fastener': 'Крепеж',
        'material': 'Материалы',
        'assembly_material': 'Материалы на сборку',
        'purchased': 'Покупные'
    }
    type_to_db = {
        "Деталь": "part",
        "Сборка": "assembly",
        "Крепеж": "fastener",
        "Материалы": "material",
        "Материалы на сборку": "assembly_material",
        "Покупные": "purchased",
        "все": None
    }

    def _build(self):
        top_frame = ttk.Frame(self.frame)
        top_frame.pack(fill=tk.X, padx=5, pady=5)
        ttk.Button(top_frame, text="Добавить", command=self.add_item_dialog).pack(side=tk.LEFT, padx=2)
        ttk.Button(top_frame, text="Редактировать", command=self.edit_item_dialog).pack(side=tk.LEFT, padx=2)
        ttk.Button(top_frame, text="Удалить", command=self.delete_item).pack(side=tk.LEFT, padx=2)

        ttk.Label(top_frame, text="Фильтр по типу:").pack(side=tk.LEFT, padx=(10,2))
        self.type_filter_var = tk.StringVar(value="все")
        type_combo = ttk.Combobox(top_frame, textvariable=self.type_filter_var,
                                  values=["все", "Деталь", "Сборка", "Крепеж", "Материалы", "Материалы на сборку", "Покупные"], state="readonly", width=10)
        type_combo.pack(side=tk.LEFT, padx=2)
        type_combo.bind("<<ComboboxSelected>>", lambda e: self.on_filter_changed())
        ttk.Label(top_frame, text=" ").pack(side=tk.LEFT, padx=10)
        ttk.Label(top_frame, text="Поиск:").pack(side=tk.LEFT, padx=5)
        self.search_entry = AutocompleteEntry(top_frame, width=30)
        self.search_entry.pack(side=tk.LEFT, padx=5)
        self.search_entry.bind("<<AutocompleteSelected>>", lambda e: self.apply_search())
        self.search_entry.bind("<Return>", lambda e: self.apply_search(focus=False))

        self.placeholder_text = "Название, ID или описание"
        self.search_entry.var.set(self.placeholder_text)
        self.search_entry.config(foreground="gray")
        self.search_entry.bind("<FocusIn>", self._clear_placeholder)
        self.search_entry.bind("<FocusOut>", self._set_placeholder)

        ttk.Button(top_frame, text="Найти", command=self.apply_search).pack(side=tk.LEFT, padx=2)
        ttk.Button(top_frame, text="Сброс", command=self.reset_search).pack(side=tk.LEFT, padx=2)


        # ----- Таблица -----
        columns = ("ID", "Название", "Описание", "Тип", "Ед.", "Остаток", "Место")
        self.tree = ttk.Treeview(self.frame, columns=columns, show="headings")
        for col in columns:
            self.tree.heading(col, text=col, command=lambda c=col: self.sort_by_column(c))
            self.tree.column(col, width=100)
        self.tree.column("ID", width=50)
        self.tree.column("Название", width=150)
        self.tree.column("Описание", width=200)
        self.tree.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        scroll = ttk.Scrollbar(self.frame, orient=tk.VERTICAL, command=self.tree.yview)
        self.tree.configure(yscrollcommand=scroll.set)
        scroll.pack(side=tk.RIGHT, fill=tk.Y)

        self.tree.bind("<Double-1>", self.on_double_click)

        # Заполняем автокомплит и таблицу
        self.update_autocomplete_list()
        self.refresh()

    def _clear_placeholder(self, event):
        if self.search_entry.var.get() == self.placeholder_text:
            self.search_entry.var.set("")
            self.search_entry.config(foreground="black")

    def _set_placeholder(self, event):
        if not self.search_entry.var.get().strip():
            self.search_entry.var.set(self.placeholder_text)
            self.search_entry.config(foreground="gray")

    def update_autocomplete_list(self):
        filter_type = self.type_filter_var.get()
        db_filter = self.type_to_db.get(filter_type)
        items = self.db.get_all_items(type_filter=db_filter)
        suggestions = []
        for it in items:
            suggestions.append(str(it['item_id']))
            suggestions.append(it['name'])
            if it.get('description'):
                suggestions.append(it['description'])
        # Убираем дубликаты и сортируем
        suggestions = list(set(suggestions))
        suggestions.sort(key=str.lower)
        self.search_entry.set_complete_values(suggestions)

    def apply_search(self, focus = True):
        # Если активен плейсхолдер, игнорируем
        if self.search_entry.var.get() == self.placeholder_text:
            self.search_text = ""
        else:
            self.search_text = self.search_entry.var.get().strip().lower()
        self.refresh()
        if focus:
            self.search_entry.focus_set()

    def reset_search(self):
        self.search_entry.var.set(self.placeholder_text)
        self.search_entry.config(foreground="gray")
        self.search_text = ""
        self.refresh()
        self.search_entry.focus_set()

    def sort_by_column(self, col):
        key_map = {
            "ID": "item_id",
            "Название": "name",
            "Тип": "type",
            "Ед.": "unit",
            "Остаток": "stock",
            "Место": "location",
            "Описание": "description"
        }
        key = key_map.get(col, "name")
        if self.sort_column == key:
            self.sort_reverse = not self.sort_reverse
        else:
            self.sort_column = key
            self.sort_reverse = False
        self.refresh()

    def refresh(self):
        filter_type = self.type_filter_var.get()
        db_filter = self.type_to_db.get(filter_type)
        items = self.db.get_all_items(type_filter=db_filter)
        print("filter_type:", filter_type)
        print("db_filter:", db_filter)

        if self.search_text:
            filtered = []
            for it in items:
                name_match = self.search_text in it['name'].lower()
                id_match = str(it['item_id']) == self.search_text
                desc_match = it.get('description') and self.search_text in it['description'].lower()
                if name_match or id_match or desc_match:
                    filtered.append(it)
            items = filtered

        # ... остальная сортировка и отображение

        # Сортировка
        if self.sort_column == "item_id":
            items.sort(key=lambda x: x['item_id'], reverse=self.sort_reverse)
        elif self.sort_column == "name":
            items.sort(key=lambda x: x['name'].lower(), reverse=self.sort_reverse)
        elif self.sort_column == "type":
            items.sort(key=lambda x: x['type'], reverse=self.sort_reverse)
        elif self.sort_column == "unit":
            items.sort(key=lambda x: x.get('unit', ''), reverse=self.sort_reverse)
        elif self.sort_column == "stock":
            items.sort(key=lambda x: x.get('stock', 0), reverse=self.sort_reverse)
        elif self.sort_column == "location":
            items.sort(key=lambda x: x.get('location', ''), reverse=self.sort_reverse)
        else:
            items.sort(key=lambda x: x.get('description', ''), reverse=self.sort_reverse)

        for row in self.tree.get_children():
            self.tree.delete(row)
        for it in items:
            type_display = self.db_to_type.get(it['type'], it['type'])
            self.tree.insert("", tk.END, values=(
                it['item_id'],
                it['name'],
                it['description'] or "",
                type_display,
                it['unit'],
                it['stock'],
                it['location'] or ""
            ))

    # ----- Остальные методы -----
    def get_selected(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("Нет выбора", "Выберите элемент в таблице.")
            return None
        values = self.tree.item(selected[0])['values']
        item_id = values[0]
        return self.db.get_item_by_id(item_id)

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

    def add_item_dialog(self):
        self._item_dialog(is_edit=False)

    def edit_item_dialog(self):
        item = self.get_selected()
        if not item:
            return
        self._item_dialog(is_edit=True, item=item)

    def _item_dialog(self, is_edit, item=None):
        dialog = tk.Toplevel(self.parent.root)
        dialog.title("Редактирование элемента" if is_edit else "Новый элемент")
        dialog.geometry("400x380")
        dialog.transient(self.parent.root)
        dialog.grab_set()

        fields = {}
        labels = ["Название", "Описание", "Тип", "Единица измерения", "Остаток", "Место хранения"]
        row = 0
        for label in labels:
            ttk.Label(dialog, text=label).grid(row=row, column=0, sticky=tk.W, padx=5, pady=2)
            if label == "Тип":
                var = tk.StringVar()
                combo = ttk.Combobox(dialog, textvariable=var, values=["part", "assembly", "fastener", "material", "assembly_material", "purchased"], state="readonly")
                combo.grid(row=row, column=1, sticky=tk.W+tk.E, padx=5, pady=2)
                fields[label] = var
            elif label == "Остаток":
                var = tk.DoubleVar()
                entry = ttk.Entry(dialog, textvariable=var)
                entry.grid(row=row, column=1, sticky=tk.W+tk.E, padx=5, pady=2)
                fields[label] = var
            else:
                var = tk.StringVar()
                entry = ttk.Entry(dialog, textvariable=var)
                entry.grid(row=row, column=1, sticky=tk.W+tk.E, padx=5, pady=2)
                fields[label] = var
            row += 1

        if is_edit and item:
            fields["Название"].set(item['name'])
            fields["Описание"].set(item['description'] or "")
            fields["Тип"].set(item['type'])
            fields["Единица измерения"].set(item['unit'])
            fields["Остаток"].set(item['stock'])
            fields["Место хранения"].set(item['location'] or "")
        else:
            fields["Тип"].set("part")
            fields["Единица измерения"].set("шт")
            fields["Остаток"].set(0.0)

        def save():
            name = fields["Название"].get().strip()
            if not name:
                messagebox.showerror("Ошибка", "Название не может быть пустым.")
                return
            try:
                stock = fields["Остаток"].get()
            except:
                messagebox.showerror("Ошибка", "Некорректное значение остатка.")
                return
            type_ = fields["Тип"].get()
            unit = fields["Единица измерения"].get().strip() or "шт"
            desc = fields["Описание"].get().strip()
            location = fields["Место хранения"].get().strip()
            if is_edit:
                self.db.update_item(item['item_id'], name, desc, type_, unit, stock, location)
            else:
                self.db.add_item(name, desc, type_, unit, stock, location)
            self.update_autocomplete_list()
            self.refresh()
            dialog.destroy()
            self.parent.refresh_all()

        ttk.Button(dialog, text="Сохранить", command=save).grid(row=row, column=0, columnspan=2, pady=15)
        dialog.columnconfigure(1, weight=1)

    def delete_item(self):
        item = self.get_selected()
        if not item:
            return
        if messagebox.askyesno("Удаление", f"Удалить элемент '{item['name']}'?\nЕсли он используется в BOM, удаление будет запрещено."):
            try:
                self.db.delete_item(item['item_id'])
                self.update_autocomplete_list()
                self.refresh()
                self.parent.refresh_all()
            except ValueError as e:
                messagebox.showerror("Ошибка", str(e))

    def on_filter_changed(self):
        self.update_autocomplete_list()
        self.apply_search(focus=False)