import tkinter as tk
from tkinter import ttk
from database import Database
from gui.items_tab import ItemsTab
from gui.bom_tab import BOMTab
from gui.stock_tab import StockTab
from gui.explosion_tab import ExplosionTab
from gui.whereused_tab import WhereUsedTab
from gui.graph_tab import GraphTab

class BOMApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Учёт сборок и комплектующих (BOM)")
        self.root.geometry("1200x750")

        self.db = Database()

        self.notebook = ttk.Notebook(root)
        self.notebook.pack(fill=tk.BOTH, expand=True)

        # Создание вкладок
        self.items_tab = ItemsTab(self.notebook, self.db, self)
        self.bom_tab = BOMTab(self.notebook, self.db, self)
        self.stock_tab = StockTab(self.notebook, self.db, self)
        self.explosion_tab = ExplosionTab(self.notebook, self.db, self)
        self.whereused_tab = WhereUsedTab(self.notebook, self.db, self)
        self.graph_tab = GraphTab(self.notebook, self.db, self)

        self._populate_sample_data()
        self.refresh_all()

    def refresh_all(self):
        """Обновить все вкладки приложения"""
        self.items_tab.refresh()
        self.bom_tab.refresh()
        self.stock_tab.refresh()
        self.explosion_tab.refresh()
        self.whereused_tab.refresh()
        self.graph_tab.refresh()

    def _populate_sample_data(self):
        if self.db.get_all_items():
            return  # база уже заполнена – ничего не делаем

        # ------------------------------------------------------------
        # 1. ДЕТАЛИ (part) – обычные электронные компоненты
        # ------------------------------------------------------------
        self.db.add_item("Плата контроллера", "Основная плата", "part", "шт", 10, "Стеллаж 2")
        self.db.add_item("Корпус", "Металлический корпус", "part", "шт", 5, "Стеллаж 1")
        self.db.add_item("Микроконтроллер STM32", "STM32F103C8T6", "part", "шт", 150, "Стеллаж E3")
        self.db.add_item("Wi-Fi модуль ESP8266", "ESP-12E", "part", "шт", 80, "Стеллаж E3")
        self.db.add_item("Резистор 10кОм", "SMD 0805, 1%", "part", "шт", 5000, "Стеллаж E1")
        self.db.add_item("Конденсатор 100nF", "Керамический, 50V", "part", "шт", 4000, "Стеллаж E2")

        # ------------------------------------------------------------
        # 2. КРЕПЕЖ (fastener)
        # ------------------------------------------------------------
        self.db.add_item("Винт M3x10 нерж.", "Крепёж, нержавейка", "fastener", "шт", 2000, "Ящик A1")
        self.db.add_item("Гайка M3 нерж.", "Крепёж, нержавейка", "fastener", "шт", 2500, "Ящик A2")
        self.db.add_item("Шайба M3", "Плоская шайба", "fastener", "шт", 3000, "Ящик A2")
        self.db.add_item("Винт M4x16 оцинк.", "Крепёж, оцинковка", "fastener", "шт", 800, "Ящик A3")
        self.db.add_item("Гайка M4 оцинк.", "Крепёж, оцинковка", "fastener", "шт", 800, "Ящик A3")

        # ------------------------------------------------------------
        # 3. МАТЕРИАЛЫ (material)
        # ------------------------------------------------------------
        self.db.add_item("Алюминиевый профиль 20x20", "Конструкционный профиль", "material", "м", 150, "Стеллаж M1")
        self.db.add_item("Пластик ABS лист", "2мм, чёрный", "material", "лист", 30, "Стеллаж M1")
        self.db.add_item("Припой ПОС-61", "Диаметр 0.8мм, катушка 100г", "material", "катушка", 20, "Стеллаж M2")

        # ------------------------------------------------------------
        # 4. МАТЕРИАЛЫ НА СБОРКУ (assembly_material)
        # ------------------------------------------------------------
        self.db.add_item("Термопаста KPT-8", "Тюбик 5г", "assembly_material", "тюбик", 50, "Стеллаж M2")
        self.db.add_item("Клей термопроводный", "Момент, 20мл", "assembly_material", "тюбик", 30, "Стеллаж M2")
        self.db.add_item("Флюс канифольный", "Баночка 100мл", "assembly_material", "шт", 25, "Стеллаж M2")

        # ------------------------------------------------------------
        # 5. ПОКУПНЫЕ (purchased)
        # ------------------------------------------------------------
        self.db.add_item("Блок питания готовый", "12V/5A, MeanWell", "purchased", "шт", 15, "Склад покупных")
        self.db.add_item("Вентилятор 80x80", "12V, 3000RPM", "purchased", "шт", 40, "Склад покупных")
        self.db.add_item("Разъём RJ45", "Экранированный", "purchased", "шт", 200, "Стеллаж E4")
        self.db.add_item("Кабель Ethernet 1м", "Cat5e, готовый", "purchased", "шт", 80, "Ящик B1")
        self.db.add_item("Кабель USB A-B", "Длина 1.8 м", "purchased", "шт", 120, "Ящик B1")
        self.db.add_item("Провод монтажный", "Сечение 0.5 мм², бухта 10 м", "purchased", "м", 500, "Ящик B2")

        # ------------------------------------------------------------
        # 6. СБОРКИ (assembly)
        # ------------------------------------------------------------
        self.db.add_item("Блок питания базовый", "Преобразователь 12V → 5V", "assembly", "шт", 0, "Склад сборок")
        self.db.add_item("Плата управления", "Основная плата с контроллером", "assembly", "шт", 0, "Склад сборок")
        self.db.add_item("Панель управления", "Готовая панель с кнопками", "assembly", "шт", 0, "Склад сборок")
        self.db.add_item("Устройство управления", "Блок управления периферией", "assembly", "шт", 0, "Склад сборок")
        self.db.add_item("Промышленный контроллер", "Многофункциональный контроллер для автоматизации", "assembly",
                         "шт", 0, "Склад готовой продукции")

        # ------------------------------------------------------------
        # 7. ВСПОМОГАТЕЛЬНЫЕ ID (через get_item_by_id, т.к. find_id не определён)
        # ------------------------------------------------------------
        def get_id(name):
            for it in self.db.get_all_items():
                if it['name'] == name:
                    return it['item_id']
            return None

        pcb = get_id("Плата контроллера")
        mcu = get_id("Микроконтроллер STM32")
        wifi = get_id("Wi-Fi модуль ESP8266")
        res = get_id("Резистор 10кОм")
        cap = get_id("Конденсатор 100nF")
        screw = get_id("Винт M3x10 нерж.")
        nut = get_id("Гайка M3 нерж.")
        washer = get_id("Шайба M3")
        screw_m4 = get_id("Винт M4x16 оцинк.")
        nut_m4 = get_id("Гайка M4 оцинк.")
        profile = get_id("Алюминиевый профиль 20x20")
        plastic = get_id("Пластик ABS лист")
        solder = get_id("Припой ПОС-61")
        flux = get_id("Флюс канифольный")
        paste = get_id("Термопаста KPT-8")
        psu_ready = get_id("Блок питания готовый")
        fan = get_id("Вентилятор 80x80")
        rj45 = get_id("Разъём RJ45")
        eth_cable = get_id("Кабель Ethernet 1м")
        usb_cable = get_id("Кабель USB A-B")
        wire = get_id("Провод монтажный")

        psu_base = get_id("Блок питания базовый")
        ctrl_board = get_id("Плата управления")
        panel = get_id("Панель управления")
        device = get_id("Устройство управления")
        big_ctrl = get_id("Промышленный контроллер")

        # ------------------------------------------------------------
        # 8. ПОСТРОЕНИЕ BOM
        # ------------------------------------------------------------
        # Блок питания базовый
        self.db.add_bom_item(psu_base, pcb, 1)
        self.db.add_bom_item(psu_base, screw, 4)
        self.db.add_bom_item(psu_base, nut, 4)
        self.db.add_bom_item(psu_base, res, 2)
        self.db.add_bom_item(psu_base, cap, 2)

        # Плата управления
        self.db.add_bom_item(ctrl_board, mcu, 1)
        self.db.add_bom_item(ctrl_board, wifi, 1)
        self.db.add_bom_item(ctrl_board, res, 10)
        self.db.add_bom_item(ctrl_board, cap, 15)
        self.db.add_bom_item(ctrl_board, pcb, 1)
        self.db.add_bom_item(ctrl_board, solder, 0.05)
        self.db.add_bom_item(ctrl_board, flux, 0.1)

        # Панель управления
        self.db.add_bom_item(panel, ctrl_board, 1)
        self.db.add_bom_item(panel, screw, 8)
        self.db.add_bom_item(panel, nut, 8)
        self.db.add_bom_item(panel, washer, 8)
        self.db.add_bom_item(panel, plastic, 1)

        # Устройство управления
        self.db.add_bom_item(device, panel, 1)
        self.db.add_bom_item(device, psu_base, 1)
        self.db.add_bom_item(device, psu_ready, 1)
        self.db.add_bom_item(device, fan, 2)
        self.db.add_bom_item(device, usb_cable, 1)
        self.db.add_bom_item(device, screw_m4, 4)
        self.db.add_bom_item(device, nut_m4, 4)
        self.db.add_bom_item(device, wire, 2)

        # Промышленный контроллер (большая сборка)
        self.db.add_bom_item(big_ctrl, device, 2)
        self.db.add_bom_item(big_ctrl, ctrl_board, 1)  # дополнительная плата
        self.db.add_bom_item(big_ctrl, wifi, 2)
        self.db.add_bom_item(big_ctrl, psu_ready, 1)
        self.db.add_bom_item(big_ctrl, profile, 2)
        self.db.add_bom_item(big_ctrl, plastic, 1)
        self.db.add_bom_item(big_ctrl, paste, 2)
        self.db.add_bom_item(big_ctrl, eth_cable, 3)
        self.db.add_bom_item(big_ctrl, rj45, 4)
        self.db.add_bom_item(big_ctrl, screw, 20)
        self.db.add_bom_item(big_ctrl, nut, 20)
        self.db.add_bom_item(big_ctrl, washer, 20)
        self.db.add_bom_item(big_ctrl, wire, 5)

    def on_closing(self):
        """Закрыть соединение с БД и уничтожить окно"""
        self.db.close()
        self.root.destroy()