import tkinter as tk
from tkinter import ttk
from collections import defaultdict

TYPE_NAMES = {
    'part': 'Деталь',
    'assembly': 'Сборка',
    'fastener': 'Крепеж',
    'material': 'Материалы',
    'assembly_material': 'Материалы на сборку',
    'purchased': 'Покупные'
}

TYPE_COLORS = {
    'assembly': {'fill': '#d9ead3', 'outline': 'darkgreen', 'text': 'darkgreen'},
    'part': {'fill': '#f9cb9c', 'outline': '#b45f06', 'text': '#b45f06'},
    'fastener': {'fill': '#e0e0e0', 'outline': '#555555', 'text': '#333333'},
    'material': {'fill': '#fff2cc', 'outline': '#b68b40', 'text': '#7d5d2a'},
    'assembly_material': {'fill': '#cfe2f3', 'outline': '#2a6b9e', 'text': '#1a4c6e'},
    'purchased': {'fill': '#f4cccc', 'outline': '#a64d4d', 'text': '#6b2c2c'}
}

class TreeDrawer:
    def __init__(self, canvas, db, assembly_id, on_info_callback=None):
        self.canvas = canvas
        self.db = db
        self.assembly_id = assembly_id
        self.on_info_callback = on_info_callback
        self.mode = "simple"
        self.collapsed = set()
        self.zoom = 1.0
        self.offset_x = 0
        self.offset_y = 0

        # Построить полное дерево (все возможные узлы без учёта свёрнутости)
        self.full_nodes = {}        # uid -> info
        self.full_children = defaultdict(list)
        self.root_uid = None
        self._build_full_tree(assembly_id)
    db_to_type = {
        'part': 'Деталь',
        'assembly': 'Сборка',
        'fastener': 'Крепеж',
        'material': 'Материалы',
        'assembly_material': 'Материалы на сборку',
        'purchased': 'Покупные'
    }
    def _build_full_tree(self, item_id, parent_uid=None, quantity=1):
        uid = f"{item_id}_{len(self.full_nodes)}"
        item = self.db.get_item_by_id(item_id)
        if not item:
            return uid
        self.full_nodes[uid] = {
            'item_id': item_id,
            'name': item['name'],
            'type': item['type'],
            'description': item.get('description', ''),
            'unit': item.get('unit', 'шт'),
            'stock': item.get('stock', 0),
            'location': item.get('location', ''),
            'parent_uid': parent_uid,
            'quantity': quantity
        }
        if parent_uid:
            self.full_children[parent_uid].append(uid)
        else:
            self.root_uid = uid
        bom = self.db.get_bom_for_parent(item_id)
        for comp in bom:
            child_id = comp['child_id']
            qty = comp['quantity']
            self._build_full_tree(child_id, uid, qty)
        return uid

    def _get_visible_uids(self):
        """Возвращает множество UID видимых узлов с учётом свёрнутости"""
        if not self.root_uid:
            return set()
        visible = set()
        stack = [self.root_uid]
        while stack:
            node = stack.pop()
            if node in visible:
                continue
            visible.add(node)
            if node in self.collapsed:
                continue
            for child in self.full_children.get(node, []):
                if child not in visible:
                    stack.append(child)
        return visible

    def draw(self):
        self.canvas.delete("all")
        if not self.full_nodes:
            return

        visible = self._get_visible_uids()
        if not visible:
            self.canvas.create_text(450, 300, text="Нет данных", font=("Arial", 14))
            return

        # Фильтруем видимые узлы и детей
        visible_nodes = {uid: self.full_nodes[uid] for uid in visible}
        visible_children = defaultdict(list)
        for uid in visible:
            for child in self.full_children.get(uid, []):
                if child in visible:
                    visible_children[uid].append(child)

        # Размеры (масштабируемые)
        base_node_width = 200 if self.mode == "detailed" else 180
        base_node_height = 80 if self.mode == "detailed" else 60
        base_level_spacing = 250
        base_node_spacing = 80

        node_width = int(base_node_width * self.zoom)
        node_height = int(base_node_height * self.zoom)
        level_spacing = int(base_level_spacing * self.zoom)
        node_spacing = int(base_node_spacing * self.zoom)

        # Вычисляем уровни (глубину)
        levels = {}
        def compute_level(uid, lvl=0):
            levels[uid] = lvl
            for child in visible_children.get(uid, []):
                compute_level(child, lvl+1)
        compute_level(self.root_uid)

        # Порядок обхода для вертикальных позиций
        order = []
        def dfs(uid):
            order.append(uid)
            for child in visible_children.get(uid, []):
                dfs(child)
        dfs(self.root_uid)

        y_pos = {}
        for idx, uid in enumerate(order):
            y_pos[uid] = idx * node_spacing + 50

        node_pos = {}
        for uid, lvl in levels.items():
            node_pos[uid] = (lvl * level_spacing + 50, y_pos[uid])

        # Рисуем линии
        for uid, info in visible_nodes.items():
            parent_uid = info.get('parent_uid')
            if parent_uid and parent_uid in node_pos and uid in node_pos:
                x1, y1 = node_pos[parent_uid]
                x2, y2 = node_pos[uid]
                x1 += node_width
                y1 += node_height // 2
                y2 += node_height // 2
                self.canvas.create_line(x1, y1, x2, y2,
                                        fill="gray", width=max(1, int(2*self.zoom)),
                                        arrow=tk.LAST)

        # Всплывающая информация
        info_window = None
        def default_show_info(event, uid):
            nonlocal info_window
            info = visible_nodes[uid]
            item = self.db.get_item_by_id(info['item_id'])
            if not item: return
            if info_window and info_window.winfo_exists():
                info_window.destroy()
            info_window = tk.Toplevel(self.canvas)
            info_window.title(f"Информация: {item['name']}")
            info_window.geometry("400x280")
            info_window.transient(self.canvas)
            info_window.grab_set()
            type_ru = TYPE_NAMES.get(item['type'], item['type'])
            text = f"""ID: {item['item_id']}
Название: {item['item_id']}
Тип: {self.db_to_type.get(item['type'])}
Описание: {item['description'] or '—'}
Единица: {item['unit']}
Остаток: {item['stock']}
Место: {item['location'] or '—'}"""
            ttk.Label(info_window, text=text, justify=tk.LEFT, font=("Courier", 10)).pack(padx=10, pady=10, fill=tk.BOTH, expand=True)
            ttk.Button(info_window, text="Закрыть", command=info_window.destroy).pack(pady=10)

        show_info = self.on_info_callback or default_show_info

        # Рисуем узлы
        for uid, (x, y) in node_pos.items():
            info = visible_nodes[uid]
            item = self.db.get_item_by_id(info['item_id'])
            if not item:
                continue
            type_ru = TYPE_NAMES.get(item['type'], item['type'])

            colors = TYPE_COLORS.get(item['type'], TYPE_COLORS['part'])
            fill = colors['fill']
            outline = colors['outline']
            text_color = colors['text']

            if self.mode == "simple":
                main_text = f"{item['name']}\n({type_ru})\n× {info['quantity']}"
            else:
                desc = info.get('description', '')
                if len(desc) > 30:
                    desc = desc[:27] + "..."
                main_text = f"{item['name']} ({type_ru})\n"
                main_text += f"Остаток: {item['stock']} {item['unit']}\n"
                main_text += f"Место: {item['location'] or '—'}"
                if desc:
                    main_text += f"\n{desc}"
                main_text += f"\n× {info['quantity']}"

            font_size = max(4, min(24, int(9 * self.zoom)))
            rect = self.canvas.create_rectangle(x, y, x+node_width, y+node_height,
                                                fill=fill, outline=outline,
                                                width=max(1, int(2*self.zoom)))
            text_id = self.canvas.create_text(x+node_width//2, y+node_height//2,
                                              text=main_text,
                                              fill=text_color, font=("Arial", font_size, "bold"),
                                              justify=tk.CENTER, anchor="center")
            self.canvas.tag_bind(rect, "<Button-1>", lambda e, uid=uid: show_info(e, uid))
            self.canvas.tag_bind(text_id, "<Button-1>", lambda e, uid=uid: show_info(e, uid))

            # Маркер сворачивания (если у узла есть дети в полной структуре)
            if item['type'] == 'assembly' and self.full_children.get(uid):
                marker_text = "[+]" if uid in self.collapsed else "[-]"
                marker_x = x + node_width - 15
                marker_y = y + 5
                marker = self.canvas.create_text(marker_x, marker_y, text=marker_text,
                                                 fill="red", font=("Arial", max(4, int(8*self.zoom)), "bold"),
                                                 anchor="ne")
                def toggle(e, uid=uid):
                    if uid in self.collapsed:
                        self.collapsed.remove(uid)
                    else:
                        self.collapsed.add(uid)
                    self.draw()
                self.canvas.tag_bind(marker, "<Button-1>", toggle)

        # Применяем смещение
        if self.offset_x != 0 or self.offset_y != 0:
            self.canvas.move("all", self.offset_x, self.offset_y)

        # Обновляем scrollregion
        bbox = self.canvas.bbox("all")
        if bbox:
            self.canvas.config(scrollregion=bbox)

    def collapse_all(self):
        to_collapse = set()
        for uid, info in self.full_nodes.items():
            if info['type'] == 'assembly' and uid != self.root_uid and self.full_children.get(uid):
                to_collapse.add(uid)
        self.collapsed = to_collapse
        self.draw()

    def expand_all(self):
        self.collapsed.clear()
        self.draw()