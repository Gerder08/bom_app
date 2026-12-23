import sqlite3
from collections import defaultdict
from typing import Dict, List, Optional

class Database:
    def __init__(self, db_path="bom_app.db"):
        self.conn = sqlite3.connect(db_path)
        self.conn.execute("PRAGMA foreign_keys = ON")
        self._init_tables()

    def _init_tables(self):
        self.conn.execute("""
            CREATE TABLE IF NOT EXISTS items (
                item_id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE,
                description TEXT,
                type TEXT NOT NULL CHECK(type IN ('part', 'assembly', 'fastener', 'material', 'assembly_material', 'purchased')),
                unit TEXT DEFAULT 'шт',
                stock REAL NOT NULL DEFAULT 0.0,
                location TEXT
            )
        """)
        self.conn.execute("""
            CREATE TABLE IF NOT EXISTS bom (
                bom_id INTEGER PRIMARY KEY AUTOINCREMENT,
                parent_id INTEGER NOT NULL REFERENCES items(item_id) ON DELETE CASCADE,
                child_id INTEGER NOT NULL REFERENCES items(item_id) ON DELETE CASCADE,
                quantity REAL NOT NULL CHECK(quantity > 0),
                UNIQUE(parent_id, child_id)
            )
        """)
        self.conn.execute("CREATE INDEX IF NOT EXISTS idx_bom_parent ON bom(parent_id)")
        self.conn.execute("CREATE INDEX IF NOT EXISTS idx_bom_child ON bom(child_id)")
        self.conn.commit()

    def add_item(self, name: str, desc: str, type_: str, unit: str, stock: float, location: str) -> int:
        cursor = self.conn.execute("""
            INSERT INTO items (name, description, type, unit, stock, location)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (name, desc, type_, unit, stock, location))
        self.conn.commit()
        return cursor.lastrowid

    def update_item(self, item_id: int, name: str, desc: str, type_: str, unit: str, stock: float, location: str):
        self.conn.execute("""
            UPDATE items SET name=?, description=?, type=?, unit=?, stock=?, location=?
            WHERE item_id=?
        """, (name, desc, type_, unit, stock, location, item_id))
        self.conn.commit()

    def delete_item(self, item_id: int):
        if self.is_item_used_in_bom(item_id):
            raise ValueError("Невозможно удалить элемент: он используется в спецификациях (как сборка или комплектующее).")
        self.conn.execute("DELETE FROM items WHERE item_id=?", (item_id,))
        self.conn.commit()

    def get_all_items(self, type_filter=None) -> List[Dict]:
        query = "SELECT item_id, name, description, type, unit, stock, location FROM items"
        params = []
        if type_filter is not None:
            query += " WHERE type = ?"
            params.append(type_filter)
        query += " ORDER BY name"
        cursor = self.conn.execute(query, params)
        cols = [desc[0] for desc in cursor.description]
        return [dict(zip(cols, row)) for row in cursor.fetchall()]

    def get_item_by_id(self, item_id: int) -> Optional[Dict]:
        cursor = self.conn.execute("SELECT * FROM items WHERE item_id=?", (item_id,))
        row = cursor.fetchone()
        if row:
            cols = [desc[0] for desc in cursor.description]
            return dict(zip(cols, row))
        return None

    def adjust_stock(self, item_id: int, delta: float):
        self.conn.execute("UPDATE items SET stock = stock + ? WHERE item_id=?", (delta, item_id))
        self.conn.commit()

    def add_bom_item(self, parent_id: int, child_id: int, quantity: float):
        self.conn.execute("INSERT INTO bom (parent_id, child_id, quantity) VALUES (?,?,?)",
                          (parent_id, child_id, quantity))
        self.conn.commit()

    def delete_bom_item(self, parent_id: int, child_id: int):
        self.conn.execute("DELETE FROM bom WHERE parent_id=? AND child_id=?", (parent_id, child_id))
        self.conn.commit()

    def get_bom_for_parent(self, parent_id: int) -> List[Dict]:
        cursor = self.conn.execute("""
            SELECT b.child_id, i.name, i.type, i.unit, b.quantity
            FROM bom b
            JOIN items i ON b.child_id = i.item_id
            WHERE b.parent_id = ?
            ORDER BY i.name
        """, (parent_id,))
        cols = [desc[0] for desc in cursor.description]
        return [dict(zip(cols, row)) for row in cursor.fetchall()]

    def get_parents_for_child(self, child_id: int) -> List[Dict]:
        cursor = self.conn.execute("""
            SELECT b.parent_id, i.name, i.type, b.quantity
            FROM bom b
            JOIN items i ON b.parent_id = i.item_id
            WHERE b.child_id = ?
            ORDER BY i.name
        """, (child_id,))
        cols = [desc[0] for desc in cursor.description]
        return [dict(zip(cols, row)) for row in cursor.fetchall()]

    def is_item_used_in_bom(self, item_id: int) -> bool:
        cursor = self.conn.execute("SELECT 1 FROM bom WHERE parent_id=? OR child_id=? LIMIT 1",
                                   (item_id, item_id))
        return cursor.fetchone() is not None

    def explode_bom(self, assembly_id: int, required_qty: float = 1.0) -> Dict[int, float]:
        items_info = {}
        for item in self.get_all_items():
            items_info[item['item_id']] = item['type']

        parent_item = self.get_item_by_id(assembly_id)
        if not parent_item or parent_item['type'] != 'assembly':
            raise ValueError("Указанный элемент не является сборкой")

        stack = [(assembly_id, required_qty, [assembly_id])]
        totals = defaultdict(float)

        while stack:
            curr_id, mult, path = stack.pop()
            children = self.get_bom_for_parent(curr_id)
            for child in children:
                child_id = child['child_id']
                child_qty = child['quantity'] * mult
                if items_info[child_id] == 'part':
                    totals[child_id] += child_qty
                else:
                    if child_id in path:
                        raise ValueError(f"Обнаружена циклическая зависимость в BOM: "
                                         f"{' -> '.join(map(str, path))} -> {child_id}")
                    stack.append((child_id, child_qty, path + [child_id]))
        return dict(totals)

    def build_assembly(self, assembly_id: int, quantity: float):
        required_parts = self.explode_bom(assembly_id, quantity)
        insufficient = []
        for part_id, need in required_parts.items():
            item = self.get_item_by_id(part_id)
            if item['stock'] < need - 1e-9:
                insufficient.append(f"{item['name']} (нужно {need:.2f}, есть {item['stock']:.2f})")
        if insufficient:
            raise ValueError("Недостаточно комплектующих:\n" + "\n".join(insufficient))

        for part_id, need in required_parts.items():
            self.adjust_stock(part_id, -need)
        self.adjust_stock(assembly_id, quantity)

    def close(self):
        self.conn.close()
