import json
import os
import datetime
import shutil
from tkinter import *
from tkinter import ttk, messagebox, simpledialog, filedialog
from collections import defaultdict
import hashlib
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from collections import Counter
import datetime
from abc import ABC, abstractmethod

# Создание папок
os.makedirs('data', exist_ok=True)
os.makedirs('images', exist_ok=True)

# Пароли
ADMIN_PASSWORDS = {"admin123": "Администратор"}
BARISTA_PASSWORDS = {"barista123": "Бариста Анна", "barista456": "Барита Петр"}

# Предопределённые категории
CATEGORIES = ["кофе", "чай", "десерт", "выпечка"]
from abc import ABC, abstractmethod

# ========== АБСТРАКТНЫЙ КЛАСС ==========
class AbstractUser(ABC):
    def __init__(self, name, system):
        self._name = name
        self.system = system  # без подчёркивания
        self._is_authenticated = False
    
    @property
    def name(self):
        return self._name
    
    @abstractmethod
    def show_interface(self):
        pass
    
    @abstractmethod
    def get_role(self):
        pass
        print(f"Пользователь {self._name} вышел из системы")


# ========== КЛАСС ДЛЯ ЗАКАЗОВ ==========
class Order:
    """Класс для работы с заказами"""
    
    def __init__(self, order_id, client_name, items, total):
        self.id = order_id
        self.client_name = client_name
        self.items = items          # словарь {product_id: quantity}
        self.total = total
        self.status = "ожидает"
        self.timestamp = datetime.datetime.now().isoformat()
    
    def get_total_price(self):
        return self.total
    
    def get_items_count(self):
        return sum(self.items.values())
    
    def add_item(self, product_id, quantity):
        self.items[product_id] = self.items.get(product_id, 0) + quantity
        # Пересчитываем сумму
        from CafeSystem import CafeSystem  # Временный импорт
        system = CafeSystem()
        self.total = sum(
            system.get_product_by_id(pid)["price"] * qty 
            for pid, qty in self.items.items()
        )
    
    def remove_item(self, product_id):
        if product_id in self.items:
            del self.items[product_id]
    
    def to_dict(self):
        return {
            "id": self.id,
            "client_name": self.client_name,
            "items": self.items,
            "total": self.total,
            "status": self.status,
            "timestamp": self.timestamp
        }


# ========== КЛАСС ДЛЯ ГЕНЕРАЦИИ ОТЧЁТОВ ==========
class ReportGenerator:
    """Класс для генерации различных отчётов"""
    
    def __init__(self, system):
        self.system = system
    
    def generate_sales_report(self, date=None):
        """Генерация отчёта о продажах"""
        if date is None:
            date = datetime.datetime.now().strftime("%Y-%m-%d")
        
        daily_orders = [o for o in self.system.orders if o.get("timestamp", "").startswith(date)]
        
        report = {
            "date": date,
            "total_orders": len(daily_orders),
            "total_revenue": sum(o.get("total", 0) for o in daily_orders),
            "items_sold": {}
        }
        
        for order in daily_orders:
            for product_id, qty in order.get("items", {}).items():
                product = self.system.get_product_by_id(int(product_id))
                if product:
                    name = product["name"]
                    report["items_sold"][name] = report["items_sold"].get(name, 0) + qty
        
        return report
    
    def generate_ingredients_report(self):
        """Генерация отчёта о расходе ингредиентов"""
        today = datetime.datetime.now().strftime("%Y-%m-%d")
        usage = {}
        
        for order in self.system.orders:
            if order.get("timestamp", "").startswith(today):
                for product_id, qty in order.get("items", {}).items():
                    recipe = next((r for r in self.system.recipes if r['product_id'] == int(product_id)), None)
                    if recipe:
                        for ing in recipe['ingredients']:
                            ingredient = self.system.get_ingredient_by_id(ing['ing_id'])
                            if ingredient:
                                used = ing['amount'] * qty
                                usage[ingredient['name']] = usage.get(ingredient['name'], 0) + used
        
        return usage
    
    def export_to_txt(self, report_data, filename):
        """Экспорт отчёта в текстовый файл"""
        with open(filename, 'w', encoding='utf-8') as f:
            if "total_revenue" in report_data:
                f.write(f"ОТЧЁТ О ПРОДАЖАХ ЗА {report_data['date']}\n")
                f.write("="*40 + "\n")
                f.write(f"Всего заказов: {report_data['total_orders']}\n")
                f.write(f"Выручка: {report_data['total_revenue']}₽\n")
                f.write("Проданные позиции:\n")
                for name, qty in report_data['items_sold'].items():
                    f.write(f"  {name}: {qty} шт.\n")
            else:
                f.write("ОТЧЁТ О РАСХОДЕ ИНГРЕДИЕНТОВ\n")
                f.write("="*40 + "\n")
                for name, amount in report_data.items():
                    f.write(f"{name}: {amount}\n")
        
        return filename

class CafeSystem:
    def __init__(self):
        self.settings = self.load_settings()
        self.menu = self.load_menu()
        self.ingredients = self.load_ingredients()
        self.recipes = self.load_recipes()
        self.tables = self.load_tables()
        self.orders = self.load_orders()
        self.pending_orders = self.load_pending_orders()
        self.notifications = self.load_notifications()
    def get_product_by_id(self, product_id):
        """Получение товара по ID"""
        for product in self.menu:
           if product["id"] == product_id:
              return product
        return None

    def get_ingredient_by_id(self, ingredient_id):
        """Получение ингредиента по ID"""
        for ingredient in self.ingredients:
           if ingredient["id"] == ingredient_id:
              return ingredient
        return None
    def load_settings(self):
        try:
            with open('data/settings.json', 'r', encoding='utf-8') as f:
                return json.load(f)
        except:
            return {"cafe_name": "CINNABON", "tax_rate": 0.2, "work_hours": "9:00-21:00"}
    
    def save_settings(self):
        with open('data/settings.json', 'w', encoding='utf-8') as f:
            json.dump(self.settings, f, ensure_ascii=False, indent=2)
    
    def load_menu(self):
        try:
            with open('data/menu.json', 'r', encoding='utf-8') as f:
                 menu = json.load(f)
                 print(f"Загружено {len(menu)} товаров из menu.json")
                 for item in menu:
                     print(f"  - {item['name']}: image_path={item.get('image_path', 'нет')}")
                 return menu
        except Exception as e:
            print(f"Ошибка загрузки меню: {e}")
            return [
                {"id": 1, "name": "Эспрессо", "price": 150, "cost": 50, "category": "кофе", "image": "☕", "image_path": ""},
                {"id": 2, "name": "Капучино", "price": 200, "cost": 70, "category": "кофе", "image": "☕", "image_path": ""},
                {"id": 3, "name": "Латте", "price": 220, "cost": 80, "category": "кофе", "image": "☕", "image_path": ""},
                {"id": 4, "name": "Чизкейк", "price": 250, "cost": 100, "category": "десерт", "image": "🧀", "image_path": ""},
                {"id": 5, "name": "Эклер", "price": 180, "cost": 60, "category": "десерт", "image": "🍰", "image_path": ""}
            ]
    
    def save_menu(self):
        try:
            with open('data/menu.json', 'w', encoding='utf-8') as f:
                 json.dump(self.menu, f, ensure_ascii=False, indent=2)
            print(f"Меню сохранено. Количество позиций: {len(self.menu)}")
        except Exception as e:
            print(f"Ошибка сохранения меню: {e}")
    
    def load_ingredients(self):
        try:
            with open('data/ingredients.json', 'r', encoding='utf-8') as f:
                return json.load(f)
        except:
            return [
                {"id": 1, "name": "Кофейные зёрна", "unit": "г", "stock": 5000},
                {"id": 2, "name": "Молоко", "unit": "мл", "stock": 10000},
                {"id": 3, "name": "Сахар", "unit": "г", "stock": 2000},
                {"id": 4, "name": "Творог", "unit": "г", "stock": 3000},
                {"id": 5, "name": "Мука", "unit": "г", "stock": 5000},
                {"id": 6, "name": "Яйца", "unit": "шт", "stock": 50}
            ]
    
    def save_ingredients(self):
        with open('data/ingredients.json', 'w', encoding='utf-8') as f:
            json.dump(self.ingredients, f, ensure_ascii=False, indent=2)
    
    def load_recipes(self):
        try:
            with open('data/recipes.json', 'r', encoding='utf-8') as f:
                return json.load(f)
        except:
            return [
                {"product_id": 1, "ingredients": [{"ing_id": 1, "amount": 20}]},
                {"product_id": 2, "ingredients": [{"ing_id": 1, "amount": 20}, {"ing_id": 2, "amount": 100}]},
                {"product_id": 3, "ingredients": [{"ing_id": 1, "amount": 20}, {"ing_id": 2, "amount": 200}]},
                {"product_id": 4, "ingredients": [{"ing_id": 4, "amount": 150}]},
                {"product_id": 5, "ingredients": [{"ing_id": 4, "amount": 100}]}
            ]
    
    def save_recipes(self):
        with open('data/recipes.json', 'w', encoding='utf-8') as f:
            json.dump(self.recipes, f, ensure_ascii=False, indent=2)
    
    def load_tables(self):
        try:
            with open('data/tables.json', 'r', encoding='utf-8') as f:
                return json.load(f)
        except:
            return [{"id": i, "number": i, "status": "свободен"} for i in range(1, 5)]
    
    def save_tables(self):
        with open('data/tables.json', 'w', encoding='utf-8') as f:
            json.dump(self.tables, f, ensure_ascii=False, indent=2)
    
    def load_orders(self):
        try:
            with open('data/orders.json', 'r', encoding='utf-8') as f:
                return json.load(f)
        except:
            return []
    
    def save_orders(self):
        with open('data/orders.json', 'w', encoding='utf-8') as f:
            json.dump(self.orders, f, ensure_ascii=False, indent=2)
    
    def load_pending_orders(self):
        try:
            with open('data/pending_orders.json', 'r', encoding='utf-8') as f:
                return json.load(f)
        except:
            return []
    
    def save_pending_orders(self):
        with open('data/pending_orders.json', 'w', encoding='utf-8') as f:
            json.dump(self.pending_orders, f, ensure_ascii=False, indent=2)
    
    def load_notifications(self):
        try:
            with open('data/notifications.json', 'r', encoding='utf-8') as f:
                return json.load(f)
        except:
            return []
    def get_advanced_stats(self):
        """Расширенная статистика для админа"""
        stats = {
            "popular_products": {},      # Самые популярные товары
            "regular_customers": {},     # Постоянные клиенты
            "hourly_sales": {},          # Продажи по часам
            "daily_sales": {},           # Продажи по дням
            "category_sales": {},        # Продажи по категориям
            "total_revenue": 0,          # Общая выручка
            "total_orders": 0,           # Всего заказов
            "avg_order_value": 0,        # Средний чек
            "peak_hours": [],            # Пиковые часы
            "customer_loyalty": {}       # Лояльность клиентов
        }
    
    # Анализируем выполненные заказы
        for order in self.orders:
        # Общая выручка и количество заказов
            stats["total_revenue"] += order.get("total", 0)
            stats["total_orders"] += 1
        
        # Продажи по часам
            if "timestamp" in order:
                try:
                    hour = datetime.datetime.fromisoformat(order["timestamp"]).hour
                    stats["hourly_sales"][hour] = stats["hourly_sales"].get(hour, 0) + order.get("total", 0)
                except:
                    pass
        
        # Продажи по дням
            if "timestamp" in order:
                try:
                    day = datetime.datetime.fromisoformat(order["timestamp"]).strftime("%Y-%m-%d")
                    stats["daily_sales"][day] = stats["daily_sales"].get(day, 0) + order.get("total", 0)
                except:
                    pass
        
        # Популярные товары и категории
            for product_id, qty in order.get("items", {}).items():
                product = next((p for p in self.menu if p["id"] == int(product_id)), None)
                if product:
                # Популярные товары
                    stats["popular_products"][product["name"]] = stats["popular_products"].get(product["name"], 0) + qty
                # Продажи по категориям
                    stats["category_sales"][product["category"]] = stats["category_sales"].get(product["category"], 0) + qty
    
    # Постоянные клиенты (из pending_orders и orders)
        all_clients = []
        for order in self.orders:
            if "client_name" in order:
                all_clients.append(order["client_name"])
        for order in self.pending_orders:
            if "client_name" in order:
                all_clients.append(order["client_name"])
    
        client_counts = Counter(all_clients)
        stats["regular_customers"] = {name: count for name, count in client_counts.items() if count >= 2}
    
    # Средний чек
        if stats["total_orders"] > 0:
           stats["avg_order_value"] = stats["total_revenue"] / stats["total_orders"]
    
    # Пиковые часы (топ 3)
        if stats["hourly_sales"]:
           sorted_hours = sorted(stats["hourly_sales"].items(), key=lambda x: x[1], reverse=True)
           stats["peak_hours"] = sorted_hours[:3]
    
    # Лояльность клиентов
        total_unique = len(client_counts)
        returning = len([c for c in client_counts.values() if c >= 2])
        if total_unique > 0:
           stats["customer_loyalty"] = {
                "total_clients": total_unique,
                "returning_clients": returning,
                "loyalty_rate": (returning / total_unique) * 100
           }
    
    # Топ-5 популярных товаров
        stats["popular_products"] = dict(sorted(stats["popular_products"].items(), key=lambda x: x[1], reverse=True)[:5])
    
        return stats
    
    def save_notifications(self):
        with open('data/notifications.json', 'w', encoding='utf-8') as f:
            json.dump(self.notifications, f, ensure_ascii=False, indent=2)
    
    def add_notification(self, title, message, notification_type="warning"):
        notification = {
            "id": len(self.notifications) + 1,
            "title": title,
            "message": message,
            "type": notification_type,
            "timestamp": datetime.datetime.now().isoformat(),
            "read": False
        }
        self.notifications.append(notification)
        self.save_notifications()
    
    def add_pending_order(self, client_name, items, total):
        order = {
            "id": len(self.pending_orders) + 1,
            "client_name": client_name,
            "items": items,
            "total": total,
            "timestamp": datetime.datetime.now().isoformat(),
            "status": "ожидает"
        }
        self.pending_orders.append(order)
        self.save_pending_orders()
        return order["id"]
    
    def check_ingredients(self, product_id, quantity=1):
        """Проверка наличия ингредиентов"""
        recipe = next((r for r in self.recipes if r['product_id'] == product_id), None)
        if not recipe: 
            return False, "Рецепт не найден"
        
        for ing in recipe['ingredients']:
            ingredient = next((i for i in self.ingredients if i['id'] == ing['ing_id']), None)
            if not ingredient:
                return False, f"Ингредиент ID {ing['ing_id']} не найден"
            if ingredient['stock'] < ing['amount'] * quantity:
                return False, f"Не хватает {ingredient['name']} (нужно {ing['amount'] * quantity} {ingredient['unit']}, осталось {ingredient['stock']})"
        return True, "OK"
    
    def deduct_ingredients(self, product_id, quantity=1):
        """Списание ингредиентов"""
        recipe = next((r for r in self.recipes if r['product_id'] == product_id), None)
        if recipe:
            for ing in recipe['ingredients']:
                ingredient = next((i for i in self.ingredients if i['id'] == ing['ing_id']), None)
                if ingredient:
                    ingredient['stock'] -= ing['amount'] * quantity
                    print(f"Списано: {ingredient['name']} - {ing['amount'] * quantity} {ingredient['unit']}")  # Отладка
        self.save_ingredients()
    
    def accept_order(self, order_id):
        """Принятие заказа со списанием ингредиентов"""
        order = next((o for o in self.pending_orders if o["id"] == order_id), None)
        if not order:
            return False, "Заказ не найден"
        
        # Проверяем ингредиенты
        missing_ingredients = []
        for product_id, qty in order["items"].items():
            available, msg = self.check_ingredients(int(product_id), qty)
            if not available:
                missing_ingredients.append(msg)
        
        if missing_ingredients:
            self.add_notification(
                f"Нехватка ингредиентов в заказе №{order_id}",
                f"Клиент: {order['client_name']}\n" + "\n".join(missing_ingredients),
                "error"
            )
            return False, f"Не хватает ингредиентов:\n" + "\n".join(missing_ingredients)
        
        # СПИСЫВАЕМ ИНГРЕДИЕНТЫ
        for product_id, qty in order["items"].items():
            self.deduct_ingredients(int(product_id), qty)
        
        # Сохраняем заказ в историю
        completed_order = order.copy()
        completed_order["status"] = "принят"
        completed_order["accepted_at"] = datetime.datetime.now().isoformat()
        self.orders.append(completed_order)
        self.save_orders()
        
        # Удаляем из ожидающих
        self.pending_orders = [o for o in self.pending_orders if o["id"] != order_id]
        self.save_pending_orders()
        
        return True, "Заказ принят, ингредиенты списаны"
    
    def reject_order(self, order_id, reason):
        order = next((o for o in self.pending_orders if o["id"] == order_id), None)
        if order:
            self.add_notification(
                f"Заказ №{order_id} отклонён",
                f"Клиент: {order['client_name']}\nПричина: {reason}\nСумма: {order['total']}₽",
                "warning"
            )
        
        self.pending_orders = [o for o in self.pending_orders if o["id"] != order_id]
        self.save_pending_orders()
        
        with open('data/rejected_orders.log', 'a', encoding='utf-8') as f:
            f.write(f"[{datetime.datetime.now()}] Заказ {order_id} отклонён: {reason}\n")
    
    def get_daily_report(self):
        today = datetime.datetime.now().strftime("%Y-%m-%d")
        
        today_orders = []
        for o in self.orders:
            if "timestamp" in o and o["timestamp"].startswith(today):
                today_orders.append(o)
        
        report = {
            "date": today,
            "total_orders": len(today_orders),
            "total_revenue": sum(o.get("total", 0) for o in today_orders),
            "items_sold": {}
        }
        
        for order in today_orders:
            for product_id, qty in order.get("items", {}).items():
                product = next((p for p in self.menu if p["id"] == int(product_id)), None)
                if product:
                    name = product["name"]
                    report["items_sold"][name] = report["items_sold"].get(name, 0) + qty
        
        return report

class Client(AbstractUser):
    def __init__(self, system):
        super().__init__("Клиент", system)
        self.client_cart = {}
        self.qty_vars = {}
        self.client_window = None
        self.photo_images = {}
        self.current_products = []
        self.canvas = None
        self.grid_frame = None
    
    def get_role(self):
        """Возвращает роль пользователя"""
        return "Клиент"
    
    def show_interface(self):
        pass
        self.client_window = Toplevel()
        self.client_window.title("Клиент - Меню")
        self.client_window.geometry("1200x900")
        
        # Верхняя панель с корзиной
        top_frame = Frame(self.client_window, bg="#2c3e50", height=100)
        top_frame.pack(fill=X, side=TOP)
        top_frame.pack_propagate(False)
        
        Label(top_frame, text=f"☕ {self.system.settings['cafe_name']}", 
              font=("Arial", 18, "bold"), bg="#2c3e50", fg="white").pack(side=LEFT, padx=20, pady=30)
        
        # Кнопка корзины
        self.cart_btn = Button(top_frame, text="🛒 КОРЗИНА (0) | 0₽", font=("Arial", 14, "bold"), 
                                bg="#ff6b35", fg="white", padx=20, command=self.show_cart_window)
        self.cart_btn.pack(side=RIGHT, padx=10, pady=30)
        
        # Кнопка очистки корзины
        clear_cart_btn = Button(top_frame, text="🗑 ОЧИСТИТЬ", font=("Arial", 12), 
                                bg="#dc3545", fg="white", padx=15, command=self.clear_cart)
        clear_cart_btn.pack(side=RIGHT, padx=10, pady=30)
        
        # Фильтр
        filter_frame = Frame(self.client_window, bg="#f0f0f0")
        filter_frame.pack(pady=10, fill=X)
        
        Label(filter_frame, text="Категория:", font=("Arial", 12)).pack(side=LEFT, padx=10)
        self.cat_var = StringVar(value="все")
        categories = ["все"] + list(set(p["category"] for p in self.system.menu))
        ttk.Combobox(filter_frame, textvariable=self.cat_var, values=categories, width=20).pack(side=LEFT, padx=5)
        Button(filter_frame, text="🔍 ПОКАЗАТЬ", command=self.filter_menu, 
               bg="#007bff", fg="white", font=("Arial", 10)).pack(side=LEFT, padx=5)
        
        # Область с сеткой товаров (с прокруткой)
        outer = Frame(self.client_window)
        outer.pack(fill=BOTH, expand=True)
    
    # Создаём canvas с прокруткой
        self.canvas = Canvas(outer)
        scrollbar = ttk.Scrollbar(outer, orient="vertical", command=self.canvas.yview)
        self.grid_frame = Frame(self.canvas)
    
        self.grid_frame.bind("<Configure>", self.on_frame_configure)
        self.canvas.create_window((0, 0), window=self.grid_frame, anchor="nw")
        self.canvas.configure(yscrollcommand=scrollbar.set)
    
        
        # Привязываем прокрутку колесиком мыши
    def show_interface(self):
        self.client_window = Toplevel()
        self.client_window.title("Клиент - Меню")
        self.client_window.geometry("1200x900")
    
    # Верхняя панель с корзиной
        top_frame = Frame(self.client_window, bg="#2c3e50", height=100)
        top_frame.pack(fill=X, side=TOP)
        top_frame.pack_propagate(False)
    
        Label(top_frame, text=f"☕ {self.system.settings['cafe_name']}", 
            font=("Arial", 18, "bold"), bg="#2c3e50", fg="white").pack(side=LEFT, padx=20, pady=30)
    
    # Кнопка корзины
        self.cart_btn = Button(top_frame, text="🛒 КОРЗИНА (0) | 0₽", font=("Arial", 14, "bold"), 
                            bg="#ff6b35", fg="white", padx=20, command=self.show_cart_window)
        self.cart_btn.pack(side=RIGHT, padx=10, pady=30)
    
    # Кнопка очистки корзины
        clear_cart_btn = Button(top_frame, text="🗑 ОЧИСТИТЬ", font=("Arial", 12), 
                            bg="#dc3545", fg="white", padx=15, command=self.clear_cart)
        clear_cart_btn.pack(side=RIGHT, padx=10, pady=30)
    
    # Фильтр
        filter_frame = Frame(self.client_window, bg="#f0f0f0")
        filter_frame.pack(pady=10, fill=X)
    
        Label(filter_frame, text="Категория:", font=("Arial", 12)).pack(side=LEFT, padx=10)
        self.cat_var = StringVar(value="все")
        categories = ["все"] + list(set(p["category"] for p in self.system.menu))
        ttk.Combobox(filter_frame, textvariable=self.cat_var, values=categories, width=20).pack(side=LEFT, padx=5)
        Button(filter_frame, text="🔍 ПОКАЗАТЬ", command=self.filter_menu, 
             bg="#007bff", fg="white", font=("Arial", 10)).pack(side=LEFT, padx=5)
    
    # Область с сеткой товаров (с прокруткой)
        outer = Frame(self.client_window)
        outer.pack(fill=BOTH, expand=True)
    
    # Создаём canvas с прокруткой
        self.canvas = Canvas(outer)
        scrollbar = ttk.Scrollbar(outer, orient="vertical", command=self.canvas.yview)
        self.grid_frame = Frame(self.canvas)
    
        self.grid_frame.bind("<Configure>", self.on_frame_configure)
        self.canvas.create_window((0, 0), window=self.grid_frame, anchor="nw")
        self.canvas.configure(yscrollcommand=scrollbar.set)
    
    # ========== УЛУЧШЕННАЯ ПРОКРУТКА ДЛЯ ТАЧПАДА И МЫШИ ==========
        def on_mousewheel(event):
        # Определяем тип устройства по событию
            if hasattr(event, 'delta'):  # Windows и Linux
               self.canvas.yview_scroll(int(-1*(event.delta/120)), "units")
            elif hasattr(event, 'num'):  # Старые версии
               if event.num == 4:
                  self.canvas.yview_scroll(-1, "units")
               elif event.num == 5:
                  self.canvas.yview_scroll(1, "units")
    
        def on_touchpad_scroll(event):
        # Специальная обработка для тачпада
            if hasattr(event, 'delta'):
            # Плавная прокрутка для тачпада
               self.canvas.yview_scroll(int(-1*(event.delta/60)), "units")
            elif hasattr(event, 'y'):
            # Альтернативный метод
               self.canvas.yview_scroll(int(-1*event.y/10), "units")
    
    # Привязываем события для мыши и тачпада
        self.canvas.bind("<MouseWheel>", on_mousewheel)  # Windows
        self.canvas.bind("<Button-4>", on_mousewheel)   # Linux
        self.canvas.bind("<Button-5>", on_mousewheel)   # Linux
    
    # Привязываем для всех дочерних элементов
        self.grid_frame.bind("<MouseWheel>", on_mousewheel)
        self.grid_frame.bind("<Button-4>", on_mousewheel)
        self.grid_frame.bind("<Button-5>", on_mousewheel)
    
    # Дополнительная привязка для тачпада (более чувствительная)
        def on_enter_canvas(event):
           self.canvas.focus_set()
    
        self.canvas.bind("<Enter>", on_enter_canvas)
    
    # Прокрутка через пробел и стрелки (для клавиатуры)
        def on_key_scroll(event):
           if event.keysym == 'Up':
              self.canvas.yview_scroll(-1, "units")
           elif event.keysym == 'Down':
              self.canvas.yview_scroll(1, "units")
           elif event.keysym == 'Prior':  # Page Up
              self.canvas.yview_scroll(-10, "units")
           elif event.keysym == 'Next':   # Page Down
              self.canvas.yview_scroll(10, "units")
    
        self.canvas.bind("<Key>", on_key_scroll)
     # ============================================
    
        self.canvas.pack(side=LEFT, fill=BOTH, expand=True)
        scrollbar.pack(side=RIGHT, fill=Y)
    
    # Привязываем событие изменения размера окна
        self.client_window.bind("<Configure>", self.on_window_resize)
    
        self.update_product_grid()
    
    def update_cart_button(self):
        """Обновление кнопки корзины"""
        total_qty = sum(self.client_cart.values())
        total_sum = sum(
            next(p for p in self.system.menu if p["id"] == pid)["price"] * qty 
            for pid, qty in self.client_cart.items()
        )
        self.cart_btn.config(text=f"🛒 КОРЗИНА ({total_qty}) | {total_sum}₽")
    
    def clear_cart(self):
        """Очистка корзины"""
        if self.client_cart:
            if messagebox.askyesno("Подтверждение", "Очистить всю корзину?"):
                self.client_cart.clear()
                self.update_cart_button()
                messagebox.showinfo("Корзина", "Корзина очищена!")
        else:
            messagebox.showwarning("Корзина", "Корзина уже пуста!")
    
    def on_frame_configure(self, event):
        """Обновление области прокрутки"""
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))
    
    def on_window_resize(self, event):
        """При изменении размера окна перестраиваем сетку"""
        if event.widget == self.client_window:
            # Задержка для избежания частых перестроений
            if hasattr(self, '_resize_after'):
                self.client_window.after_cancel(self._resize_after)
            self._resize_after = self.client_window.after(200, self.update_product_grid)
    
    def get_columns_count(self):
        """Определяем количество колонок в зависимости от ширины окна"""
        if not self.client_window:
            return 3
        width = self.client_window.winfo_width()
        if width >= 1400:
            return 5
        elif width >= 1100:
            return 4
        elif width >= 800:
            return 3
        else:
            return 2
    
    def update_product_grid(self, products=None):
        """Обновление сетки товаров с адаптивным количеством колонок"""
        # Очищаем сетку
        for w in self.grid_frame.winfo_children():
            w.destroy()
        
        if products is None:
            products = self.system.menu
            self.current_products = products
        
        columns = self.get_columns_count()
        
        # Рассчитываем ширину карточки
        if self.client_window:
            window_width = self.client_window.winfo_width()
            # Учитываем отступы и скроллбар
            available_width = window_width - 50  # Отступы
            card_width = available_width // columns - 20
            card_width = min(card_width, 280)  # Максимальная ширина
            card_width = max(card_width, 180)  # Минимальная ширина
        else:
            card_width = 220
        
        # Фиксированная высота карточки, чтобы всё помещалось
        card_height = 480
        
        row = 0
        col = 0
        
        for i, product in enumerate(products):
            self.create_product_card(product, row, col, card_width, card_height)
            col += 1
            if col >= columns:
                col = 0
                row += 1
    
    def create_product_card(self, product, row, col, card_width, card_height):
        """Создание карточки товара с фиксированной высотой"""
        card = Frame(self.grid_frame, bd=2, relief="groove", bg="white", 
                     width=card_width, height=card_height)
        card.grid(row=row, column=col, padx=10, pady=10, sticky="n")
        card.pack_propagate(False)
        
        # Контейнер для фото
        image_size = card_width - 40
        image_container = Frame(card, bg="white", width=image_size, height=image_size)
        image_container.pack(pady=10, padx=10)
        image_container.pack_propagate(False)
        
        # Отображаем фото
        image_path = product.get("image_path", "")
        if image_path and os.path.exists(image_path):
            try:
                from PIL import Image, ImageTk
                img = Image.open(image_path)
                img.thumbnail((image_size, image_size), Image.Resampling.LANCZOS)
                
                background = Image.new('RGB', (image_size, image_size), (255, 255, 255))
                x = (image_size - img.width) // 2
                y = (image_size - img.height) // 2
                background.paste(img, (x, y))
                
                photo = ImageTk.PhotoImage(background)
                self.photo_images[product["id"]] = photo
                label_img = Label(image_container, image=photo, bg="white")
                label_img.pack(expand=True)
                label_img.image = photo
            except:
                Label(image_container, text=product.get("image", "🍽️"), 
                      font=("Arial", image_size // 3), bg="white").pack(expand=True)
        else:
            Label(image_container, text=product.get("image", "🍽️"), 
                  font=("Arial", image_size // 3), bg="white").pack(expand=True)
        
        # Название
        name_font = max(10, min(14, card_width // 15))
        Label(card, text=product["name"], font=("Arial", name_font, "bold"), 
              bg="white", wraplength=card_width - 20).pack(pady=5)
        
        # Цена
        price_font = max(14, min(18, card_width // 12))
        Label(card, text=f"{product['price']} ₽", font=("Arial", price_font, "bold"), 
              fg="#e74c3c", bg="white").pack(pady=5)
        
        # Количество
        qty_frame = Frame(card, bg="white")
        qty_frame.pack(pady=10)
        
        if product["id"] not in self.qty_vars:
            self.qty_vars[product["id"]] = IntVar(value=1)
        
        btn_size = max(2, min(3, card_width // 60))
        Button(qty_frame, text="−", width=btn_size, height=1, font=("Arial", 14, "bold"),
               command=lambda p=product: self.change_qty(p, -1)).pack(side=LEFT, padx=5)
        
        Label(qty_frame, textvariable=self.qty_vars[product["id"]], 
              width=3, font=("Arial", 16, "bold"), bg="white").pack(side=LEFT)
        
        Button(qty_frame, text="+", width=btn_size, height=1, font=("Arial", 14, "bold"),
               command=lambda p=product: self.change_qty(p, 1)).pack(side=LEFT, padx=5)
        
        # Кнопка "ДОБАВИТЬ В КОРЗИНУ" - всегда видна
        btn_width = max(12, min(16, card_width // 10))
        add_btn = Button(
            card, 
            text="🛒 ДОБАВИТЬ", 
            bg="#ff6b35", 
            fg="white", 
            font=("Arial", 11, "bold"), 
            height=1,
            width=btn_width,
            cursor="hand2",
            command=lambda p=product: self.add_to_cart(p)
        )
        add_btn.pack(pady=15)
        
        # Эффект при наведении
        def on_enter(e):
            add_btn.config(bg="#e74c3c")
        
        def on_leave(e):
            add_btn.config(bg="#ff6b35")
        
        add_btn.bind("<Enter>", on_enter)
        add_btn.bind("<Leave>", on_leave)
    
    def change_qty(self, product, delta):
        var = self.qty_vars[product["id"]]
        new_val = max(1, var.get() + delta)
        var.set(new_val)
    
    def add_to_cart(self, product):
        qty = self.qty_vars[product["id"]].get()
        self.client_cart[product["id"]] = self.client_cart.get(product["id"], 0) + qty
        self.update_cart_button()
        
        # Показываем уведомление
        messagebox.showinfo("Товар добавлен", f"✓ {qty} × {product['name']}\nдобавлено в корзину!")
        
        # Сбрасываем количество на 1
        self.qty_vars[product["id"]].set(1)
    
    def filter_menu(self):
        cat = self.cat_var.get()
        if cat == "все":
            filtered = self.system.menu
        else:
            filtered = [p for p in self.system.menu if p["category"] == cat]
        self.update_product_grid(filtered)
    
    def show_cart_window(self):
        """Окно корзины"""
        if not self.client_cart:
            messagebox.showwarning("Корзина", "Корзина пуста!\nДобавьте товары в корзину.")
            return
        
        cart_win = Toplevel(self.client_window)
        cart_win.title("Корзина")
        cart_win.geometry("800x600")
        cart_win.grab_set()
        
        Label(cart_win, text="🛒 ВАША КОРЗИНА", font=("Arial", 18, "bold"), 
              fg="#2c3e50").pack(pady=15)
        
        # Таблица с товарами
        tree_frame = Frame(cart_win)
        tree_frame.pack(fill=BOTH, expand=True, padx=20, pady=10)
        
        columns = ("id", "Товар", "Кол-во", "Цена", "Сумма")
        tree = ttk.Treeview(tree_frame, columns=columns, show="headings", height=10)
        tree.heading("Товар", text="Товар")
        tree.heading("Кол-во", text="Кол-во")
        tree.heading("Цена", text="Цена")
        tree.heading("Сумма", text="Сумма")
        tree.column("id", width=0, stretch=False)
        tree.column("Товар", width=300)
        tree.column("Кол-во", width=100, anchor="center")
        tree.column("Цена", width=100, anchor="e")
        tree.column("Сумма", width=120, anchor="e")
        tree.pack(side=LEFT, fill=BOTH, expand=True)
        
        scrollbar = ttk.Scrollbar(tree_frame, orient="vertical", command=tree.yview)
        scrollbar.pack(side=RIGHT, fill=Y)
        tree.configure(yscrollcommand=scrollbar.set)
        
        item_map = {}
        
        def update_cart_display():
            for item in tree.get_children():
                tree.delete(item)
            
            total = 0
            for pid, qty in self.client_cart.items():
                product = next(p for p in self.system.menu if p["id"] == pid)
                subtotal = product["price"] * qty
                total += subtotal
                item_id = tree.insert("", "end", values=(pid, product["name"], qty, f"{product['price']}₽", f"{subtotal}₽"))
                item_map[item_id] = pid
            
            total_label.config(text=f"ИТОГО: {total} ₽")
            self.update_cart_button()
        
        def increase_qty():
            selected = tree.selection()
            if not selected:
                messagebox.showwarning("Выбор", "Выберите товар")
                return
            item_id = selected[0]
            pid = item_map[item_id]
            self.client_cart[pid] += 1
            update_cart_display()
        
        def decrease_qty():
            selected = tree.selection()
            if not selected:
                messagebox.showwarning("Выбор", "Выберите товар")
                return
            item_id = selected[0]
            pid = item_map[item_id]
            if self.client_cart[pid] > 1:
                self.client_cart[pid] -= 1
            else:
                del self.client_cart[pid]
            update_cart_display()
        
        def remove_item():
            selected = tree.selection()
            if not selected:
                messagebox.showwarning("Выбор", "Выберите товар")
                return
            item_id = selected[0]
            pid = item_map[item_id]
            del self.client_cart[pid]
            update_cart_display()
            if not self.client_cart:
                cart_win.destroy()
        
        btn_frame = Frame(cart_win)
        btn_frame.pack(pady=10)
        
        Button(btn_frame, text="➕ +1", bg="#28a745", fg="white", 
               font=("Arial", 11), command=increase_qty).pack(side=LEFT, padx=5)
        Button(btn_frame, text="➖ -1", bg="#ffc107", 
               font=("Arial", 11), command=decrease_qty).pack(side=LEFT, padx=5)
        Button(btn_frame, text="❌ Удалить", bg="#dc3545", fg="white", 
               font=("Arial", 11), command=remove_item).pack(side=LEFT, padx=5)
        
        total_label = Label(cart_win, text="ИТОГО: 0 ₽", font=("Arial", 16, "bold"), fg="#e74c3c")
        total_label.pack(pady=10)
        
        update_cart_display()
        
        def send_order():
            if not self.client_cart:
                messagebox.showwarning("Корзина", "Корзина пуста!")
                return
            
            client_name = simpledialog.askstring("Ваше имя", "Представьтесь, пожалуйста:")
            if not client_name:
                client_name = "Гость"
            
            total = sum(next(p for p in self.system.menu if p["id"] == pid)["price"] * qty 
                       for pid, qty in self.client_cart.items())
            order_id = self.system.add_pending_order(client_name, self.client_cart.copy(), total)
            
            messagebox.showinfo("Успех", f"✅ Заказ №{order_id} отправлен!\nСпасибо, {client_name}!")
            
            self.client_cart.clear()
            self.update_cart_button()
            cart_win.destroy()
        
        Button(cart_win, text="📤 ОТПРАВИТЬ ЗАКАЗ", bg="#007bff", fg="white", 
               font=("Arial", 14, "bold"), padx=30, command=send_order).pack(pady=20)

class Barista(AbstractUser):
    def __init__(self, name, system):
        super().__init__(name, system)
        self.window = None
    
    def get_role(self):
        """Возвращает роль пользователя"""
        return "Бариста"    
    def show_interface(self):
        self.window = Toplevel()
        self.window.title(f"Бариста - {self.name}")
        self.window.geometry("1200x700")
        
        # Заголовок
        header = Frame(self.window)
        header.pack(fill=X, padx=10, pady=10)
        Label(header, text=f"☕ Рабочее место баристы: {self.name}", 
              font=("Arial", 16, "bold")).pack(side=LEFT)
        
        Button(header, text="🔄 Обновить", command=self.refresh_orders, 
               bg="#17a2b8", fg="white", font=("Arial", 12)).pack(side=RIGHT, padx=5)
        Button(header, text="📊 Отчёт за сегодня", command=self.show_report, 
               bg="#ffc107", font=("Arial", 12)).pack(side=RIGHT, padx=5)
        
        # Основная область
        main_frame = Frame(self.window)
        main_frame.pack(fill=BOTH, expand=True, padx=10, pady=10)
        
        # Левая панель
        left_frame = LabelFrame(main_frame, text="🕐 НОВЫЕ ЗАКАЗЫ", font=("Arial", 12, "bold"))
        left_frame.pack(side=LEFT, fill=BOTH, expand=True, padx=5)
        
        self.pending_tree = ttk.Treeview(left_frame, columns=("ID", "Клиент", "Сумма", "Время"), 
                                          show="headings", height=20)
        self.pending_tree.heading("ID", text="№")
        self.pending_tree.heading("Клиент", text="Клиент")
        self.pending_tree.heading("Сумма", text="Сумма")
        self.pending_tree.heading("Время", text="Время")
        self.pending_tree.column("ID", width=50)
        self.pending_tree.column("Клиент", width=150)
        self.pending_tree.column("Сумма", width=100)
        self.pending_tree.column("Время", width=150)
        self.pending_tree.pack(side=LEFT, fill=BOTH, expand=True)
        
        scrollbar = ttk.Scrollbar(left_frame, orient="vertical", command=self.pending_tree.yview)
        scrollbar.pack(side=RIGHT, fill=Y)
        self.pending_tree.configure(yscrollcommand=scrollbar.set)
        self.pending_tree.bind("<<TreeviewSelect>>", self.on_select_pending)
        
        # Правая панель
        right_frame = LabelFrame(main_frame, text="📋 ДЕТАЛИ ЗАКАЗА", font=("Arial", 12, "bold"))
        right_frame.pack(side=RIGHT, fill=BOTH, expand=True, padx=5)
        
        self.details_text = Text(right_frame, height=15, wrap=WORD, font=("Arial", 11))
        self.details_text.pack(fill=BOTH, expand=True, padx=5, pady=5)
        
        btn_frame = Frame(right_frame)
        btn_frame.pack(pady=10)
        
        Button(btn_frame, text="✅ ПРИНЯТЬ ЗАКАЗ", bg="#28a745", fg="white", 
               font=("Arial", 12, "bold"), width=15, command=self.accept_order).pack(side=LEFT, padx=5)
        Button(btn_frame, text="❌ ОТКЛОНИТЬ", bg="#dc3545", fg="white", 
               font=("Arial", 12, "bold"), width=15, command=self.reject_order).pack(side=LEFT, padx=5)
        
        self.selected_order_id = None
        self.refresh_orders()
    
    def refresh_orders(self):
        for item in self.pending_tree.get_children():
            self.pending_tree.delete(item)
        
        for order in self.system.pending_orders:
            time_str = datetime.datetime.fromisoformat(order["timestamp"]).strftime("%H:%M:%S")
            self.pending_tree.insert("", "end", values=(
                order["id"], order["client_name"], f"{order['total']}₽", time_str
            ), tags=(order["id"],))
    
    def on_select_pending(self, event):
        selection = self.pending_tree.selection()
        if not selection:
            return
        values = self.pending_tree.item(selection[0])["values"]
        self.selected_order_id = values[0]
        order = next((o for o in self.system.pending_orders if o["id"] == self.selected_order_id), None)
        if order:
            self.show_order_details(order)
    
    def show_order_details(self, order):
        self.details_text.delete(1.0, END)
        self.details_text.insert(END, f"ЗАКАЗ №{order['id']}\n{'='*40}\n")
        self.details_text.insert(END, f"Клиент: {order['client_name']}\n")
        time_str = datetime.datetime.fromisoformat(order["timestamp"]).strftime("%H:%M:%S")
        self.details_text.insert(END, f"Время: {time_str}\n{'='*40}\n\nСОСТАВ ЗАКАЗА:\n{'-'*30}\n")
        
        for product_id, qty in order["items"].items():
            product = next((p for p in self.system.menu if p["id"] == int(product_id)), None)
            if product:
                self.details_text.insert(END, f"{product['name']} × {qty} = {product['price'] * qty}₽\n")
        
        self.details_text.insert(END, f"\n{'='*40}\nИТОГО: {order['total']}₽\n{'='*40}\n\nПРОВЕРКА ИНГРЕДИЕНТОВ:\n")
        
        for product_id, qty in order["items"].items():
            product = next((p for p in self.system.menu if p["id"] == int(product_id)), None)
            if product:
                if self.system.check_ingredients(int(product_id), qty):
                    self.details_text.insert(END, f"✓ {product['name']} - достаточно\n")
                else:
                    self.details_text.insert(END, f"✗ {product['name']} - НЕ ХВАТАЕТ!\n")
    
    def accept_order(self):
        if not self.selected_order_id:
            messagebox.showwarning("Ошибка", "Выберите заказ")
            return
        success, message = self.system.accept_order(self.selected_order_id)
        if success:
            messagebox.showinfo("Успех", message)
            self.refresh_orders()
            self.details_text.delete(1.0, END)
            self.selected_order_id = None
        else:
            messagebox.showerror("Ошибка", message)
    
    def reject_order(self):
        if not self.selected_order_id:
            messagebox.showwarning("Ошибка", "Выберите заказ")
            return
        
        reason = simpledialog.askstring("Причина отклонения", "Укажите причину:")
        if reason:
            self.system.reject_order(self.selected_order_id, reason)
            messagebox.showinfo("Отклонён", f"Заказ №{self.selected_order_id} отклонён\nАдминистратор уведомлён!")
            self.refresh_orders()
            self.details_text.delete(1.0, END)
            self.selected_order_id = None
    
    def show_report(self):
        report = self.system.get_daily_report()
        report_win = Toplevel(self.window)
        report_win.title("Отчёт за сегодня")
        report_win.geometry("600x500")
        
        text_area = Text(report_win, wrap=WORD, font=("Arial", 11))
        text_area.pack(fill=BOTH, expand=True, padx=10, pady=10)
        
        text_area.insert(END, f"{'='*50}\nОТЧЁТ ЗА {report['date']}\n{'='*50}\n\n")
        text_area.insert(END, f"Всего заказов: {report['total_orders']}\n")
        text_area.insert(END, f"Выручка: {report['total_revenue']}₽\n\nПРОДАНО ПОЗИЦИЙ:\n{'-'*30}\n")
        
        for name, qty in report["items_sold"].items():
            text_area.insert(END, f"{name}: {qty} шт.\n")
        
        if report['total_orders'] == 0:
            text_area.insert(END, "За сегодня заказов пока нет.\n")
        
        text_area.config(state=DISABLED)

class Admin(AbstractUser):
    def __init__(self, name, system):
        super().__init__(name, system)
        self.window = None
        self.current_frame = None
        self.current_report_data = None
        self.photo_images = {}
    
    def get_role(self):
        """Возвращает роль пользователя"""
        return "Администратор"
    
    def show_interface(self):
        self.window = Toplevel()
        self.window.title(f"Администратор: {self.name}")
        self.window.geometry("1300x750")
        self.window.configure(bg="#f0f0f0")
        
        # Верхняя панель
        header_frame = Frame(self.window, bg="#2c3e50", height=80)
        header_frame.pack(fill=X, side=TOP)
        header_frame.pack_propagate(False)
        
        Label(header_frame, text=f"⚙️ АДМИНИСТРИРОВАНИЕ | Кофейня: {self.system.settings['cafe_name']}", 
              font=("Arial", 18, "bold"), bg="#2c3e50", fg="white").pack(side=LEFT, padx=20, pady=25)
        
        # Кнопка уведомлений
        self.notify_btn = Button(header_frame, text="🔔", font=("Arial", 14), bg="#e74c3c", fg="white",
                                  command=self.show_notifications)
        self.notify_btn.pack(side=RIGHT, padx=10, pady=20)
        self.update_notification_badge()
        
        Button(header_frame, text="🚪 ВЫХОД", font=("Arial", 12, "bold"), bg="#e74c3c", fg="white",
               padx=20, command=self.logout).pack(side=RIGHT, padx=20, pady=20)
        
        # Основная область
        main_container = Frame(self.window, bg="#f0f0f0")
        main_container.pack(fill=BOTH, expand=True, padx=10, pady=10)
        
        # Левая панель
        left_panel = Frame(main_container, bg="#34495e", width=250)
        left_panel.pack(side=LEFT, fill=Y, padx=(0, 10))
        left_panel.pack_propagate(False)
        
        nav_buttons = [
            ("📋 МЕНЮ", self.show_menu_panel),
            ("📦 СКЛАД", self.show_stock_panel),
            ("📊 ОТЧЁТЫ", self.show_reports_panel),
            ("📖 РЕЦЕПТЫ", self.show_recipes_panel),
            ("📈 СТАТИСТИКА", self.show_statistics_panel),
            ("🔔 УВЕДОМЛЕНИЯ", self.show_notifications),
            ("⚙️ НАСТРОЙКИ", self.show_settings_panel)
        ]
        
        for text, command in nav_buttons:
            btn = Button(left_panel, text=text, font=("Arial", 14), bg="#34495e", fg="white",
                        bd=0, anchor="w", padx=20, pady=15, command=command,
                        activebackground="#2c3e50", activeforeground="white")
            btn.pack(fill=X, pady=2)
        
        self.right_frame = Frame(main_container, bg="white", relief="ridge", bd=2)
        self.right_frame.pack(side=RIGHT, fill=BOTH, expand=True)
        
        self.show_stock_panel()
    
    def clear_right_frame(self):
        """Очистка правой панели"""
        if hasattr(self, 'right_frame'):
            for widget in self.right_frame.winfo_children():
                widget.destroy()
    
    def logout(self):
        """Выход - закрываем окно админа"""
        if messagebox.askyesno("Подтверждение", "Выйти из системы?"):
            self.window.destroy()
    
    def update_notification_badge(self):
        """Обновление значка уведомлений"""
        if hasattr(self, 'notify_btn'):
            unread = len([n for n in self.system.notifications if not n.get("read", False)])
            if unread > 0:
                self.notify_btn.config(text=f"🔔 {unread}", bg="#e74c3c")
            else:
                self.notify_btn.config(text="🔔", bg="#2c3e50")
    
    def show_notifications(self):
        """Отображение уведомлений"""
        self.clear_right_frame()
    
        Label(self.right_frame, text="УВЕДОМЛЕНИЯ", font=("Arial", 20, "bold"), 
             fg="#2c3e50", bg="white").pack(pady=15)
    
        if not self.system.notifications:
            Label(self.right_frame, text="Нет уведомлений", font=("Arial", 14), 
                fg="gray", bg="white").pack(expand=True)
            return
    
    # Создаём список с прокруткой
        frame = Frame(self.right_frame, bg="white")
        frame.pack(fill=BOTH, expand=True, padx=20, pady=10)
    
        canvas = Canvas(frame, bg="white")
        scrollbar = ttk.Scrollbar(frame, orient="vertical", command=canvas.yview)
        scrollable_frame = Frame(canvas, bg="white")
    
        scrollable_frame.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
    
        for notif in reversed(self.system.notifications):
             # Цвет фона в зависимости от типа
            if notif["type"] == "error":
               bg_color = "#ffebee"
               border_color = "#e74c3c"
            elif notif["type"] == "warning":
               bg_color = "#fff3e0"
               border_color = "#ff9800"
            else:
               bg_color = "#e8f5e9"
               border_color = "#4caf50"
        
            notif_frame = Frame(scrollable_frame, bg=bg_color, relief="ridge", bd=1)
            notif_frame.pack(fill=X, padx=10, pady=5)
        
        # Заголовок
            time_str = datetime.datetime.fromisoformat(notif["timestamp"]).strftime("%H:%M:%S")
            Label(notif_frame, text=f"[{time_str}] {notif['title']}", 
                 font=("Arial", 12, "bold"), bg=bg_color, fg=border_color).pack(anchor="w", padx=10, pady=5)
        
        # Сообщение
            Label(notif_frame, text=notif["message"], font=("Arial", 10), 
              bg=bg_color, justify=LEFT, wraplength=500).pack(anchor="w", padx=10, pady=5)
        
        # Кнопка "Прочитано"
            if not notif.get("read", False):
               Button(notif_frame, text="Пометить прочитанным", font=("Arial", 9),
                   command=lambda n=notif: self.mark_notification_read(n)).pack(anchor="e", padx=10, pady=5)
    
        canvas.pack(side=LEFT, fill=BOTH, expand=True)
        scrollbar.pack(side=RIGHT, fill=Y)
    
    # Кнопка "Очистить все"
        Button(self.right_frame, text="🗑 ОЧИСТИТЬ ВСЕ УВЕДОМЛЕНИЯ", bg="#dc3545", fg="white",
           command=self.clear_all_notifications).pack(pady=10)
    
    # Добавляем last_action_label в панель уведомлений
        self.last_action_label = Label(self.right_frame, text="Последнее действие: --", 
                                    font=("Arial", 10), fg="gray", bg="white")
        self.last_action_label.pack(pady=10)
        self.load_last_actions()
    
    def mark_notification_read(self, notification):
        notification["read"] = True
        self.system.save_notifications()
        self.update_notification_badge()
        self.show_notifications()
    
    def clear_all_notifications(self):
        if messagebox.askyesno("Подтверждение", "Удалить все уведомления?"):
            self.system.notifications = []
            self.system.save_notifications()
            self.update_notification_badge()
            self.show_notifications()
    
    # ==================== 1. УПРАВЛЕНИЕ СКЛАДОМ ====================
    def show_stock_panel(self):
        self.clear_right_frame()
        
        Label(self.right_frame, text="УПРАВЛЕНИЕ СКЛАДОМ", font=("Arial", 20, "bold"), 
              fg="#2c3e50", bg="white").pack(pady=15)
        
        # Таблица с ингредиентами
        tree_frame = Frame(self.right_frame, bg="white")
        tree_frame.pack(fill=BOTH, expand=True, padx=20, pady=10)
        
        columns = ("ID", "Ингредиент", "Ед. изм.", "Остаток", "Статус")
        tree = ttk.Treeview(tree_frame, columns=columns, show="headings", height=12)
        tree.heading("ID", text="ID")
        tree.heading("Ингредиент", text="Ингредиент")
        tree.heading("Ед. изм.", text="Ед. изм.")
        tree.heading("Остаток", text="Остаток")
        tree.heading("Статус", text="Статус")
        
        tree.column("ID", width=50, anchor="center")
        tree.column("Ингредиент", width=200)
        tree.column("Ед. изм.", width=80, anchor="center")
        tree.column("Остаток", width=100, anchor="center")
        tree.column("Статус", width=100, anchor="center")
        
        tree.pack(side=LEFT, fill=BOTH, expand=True)
        
        scrollbar = ttk.Scrollbar(tree_frame, orient="vertical", command=tree.yview)
        scrollbar.pack(side=RIGHT, fill=Y)
        tree.configure(yscrollcommand=scrollbar.set)
        
        for ing in self.system.ingredients:
            if ing["stock"] > 500:
                status = "✅ Достаточно"
            elif ing["stock"] > 100:
                status = "⚠️ Мало"
            else:
                status = "❌ Критично"
            tree.insert("", "end", values=(ing["id"], ing["name"], ing["unit"], f"{ing['stock']} {ing['unit']}", status))
        
        btn_frame = Frame(self.right_frame, bg="white")
        btn_frame.pack(pady=15)
        
        Button(btn_frame, text="➕ ДОБАВИТЬ ИНГРЕДИЕНТ", bg="#28a745", fg="white", font=("Arial", 12),
               padx=15, command=self.add_ingredient).pack(side=LEFT, padx=10)
        Button(btn_frame, text="✏️ РЕДАКТИРОВАТЬ", bg="#ffc107", font=("Arial", 12),
               padx=15, command=lambda: self.edit_ingredient(tree)).pack(side=LEFT, padx=10)
        
        self.last_action_label = Label(self.right_frame, text="Последнее действие: --", 
                                        font=("Arial", 10), fg="gray", bg="white")
        self.last_action_label.pack(pady=10)
        self.load_last_actions()
    
    def add_ingredient(self):
        dialog = Toplevel(self.window)
        dialog.title("Добавить ингредиент")
        dialog.geometry("400x300")
        dialog.grab_set()
        
        Label(dialog, text="Название:", font=("Arial", 12)).pack(pady=10)
        name_entry = Entry(dialog, font=("Arial", 12), width=30)
        name_entry.pack()
        
        Label(dialog, text="Единица измерения (г, мл, шт):", font=("Arial", 12)).pack(pady=10)
        unit_entry = Entry(dialog, font=("Arial", 12), width=30)
        unit_entry.pack()
        
        Label(dialog, text="Начальное количество:", font=("Arial", 12)).pack(pady=10)
        stock_entry = Entry(dialog, font=("Arial", 12), width=30)
        stock_entry.pack()
        
        def save():
            name = name_entry.get()
            unit = unit_entry.get()
            try:
                stock = int(stock_entry.get())
                new_id = max([i["id"] for i in self.system.ingredients]) + 1 if self.system.ingredients else 1
                self.system.ingredients.append({
                    "id": new_id, "name": name, "unit": unit, "stock": stock
                })
                self.system.save_ingredients()
                self.log_action(f"Добавлен ингредиент: {name} ({stock} {unit})")
                dialog.destroy()
                self.show_stock_panel()
                messagebox.showinfo("Успех", "Ингредиент добавлен!")
            except:
                messagebox.showerror("Ошибка", "Количество должно быть числом!")
        
        Button(dialog, text="Сохранить", bg="#28a745", fg="white", command=save).pack(pady=20)
    
    def edit_ingredient(self, tree):
        selected = tree.selection()
        if not selected:
            messagebox.showwarning("Ошибка", "Выберите ингредиент")
            return
        
        item = tree.item(selected[0])
        ing_id = item["values"][0]
        ingredient = next(i for i in self.system.ingredients if i["id"] == ing_id)
        
        dialog = Toplevel(self.window)
        dialog.title("Редактировать ингредиент")
        dialog.geometry("400x300")
        dialog.grab_set()
        
        Label(dialog, text="Название:", font=("Arial", 12)).pack(pady=10)
        name_entry = Entry(dialog, font=("Arial", 12), width=30)
        name_entry.insert(0, ingredient["name"])
        name_entry.pack()
        
        Label(dialog, text="Единица измерения:", font=("Arial", 12)).pack(pady=10)
        unit_entry = Entry(dialog, font=("Arial", 12), width=30)
        unit_entry.insert(0, ingredient["unit"])
        unit_entry.pack()
        
        Label(dialog, text="Количество:", font=("Arial", 12)).pack(pady=10)
        stock_entry = Entry(dialog, font=("Arial", 12), width=30)
        stock_entry.insert(0, ingredient["stock"])
        stock_entry.pack()
        
        def save():
            ingredient["name"] = name_entry.get()
            ingredient["unit"] = unit_entry.get()
            try:
                ingredient["stock"] = int(stock_entry.get())
                self.system.save_ingredients()
                self.log_action(f"Изменён ингредиент: {ingredient['name']} (остаток: {ingredient['stock']})")
                dialog.destroy()
                self.show_stock_panel()
                messagebox.showinfo("Успех", "Ингредиент обновлён!")
            except:
                messagebox.showerror("Ошибка", "Количество должно быть числом!")
        
        Button(dialog, text="Сохранить", bg="#28a745", fg="white", command=save).pack(pady=20)
    
    # ==================== 2. УПРАВЛЕНИЕ МЕНЮ ====================
    def show_menu_panel(self):
        self.clear_right_frame()
    
        Label(self.right_frame, text="УПРАВЛЕНИЕ МЕНЮ", font=("Arial", 20, "bold"), 
             fg="#2c3e50", bg="white").pack(pady=15)
    
        tree_frame = Frame(self.right_frame, bg="white")
        tree_frame.pack(fill=BOTH, expand=True, padx=20, pady=10)
    
        columns = ("ID", "Название", "Цена", "Себестоимость", "Категория", "Прибыль", "Фото")
        tree = ttk.Treeview(tree_frame, columns=columns, show="headings", height=12)
        tree.heading("ID", text="ID")
        tree.heading("Название", text="Название")
        tree.heading("Цена", text="Цена (₽)")
        tree.heading("Себестоимость", text="Себестоимость (₽)")
        tree.heading("Категория", text="Категория")
        tree.heading("Прибыль", text="Прибыль (₽)")
        tree.heading("Фото", text="Фото")
    
        tree.column("ID", width=50, anchor="center")
        tree.column("Название", width=180)
        tree.column("Цена", width=80, anchor="center")
        tree.column("Себестоимость", width=100, anchor="center")
        tree.column("Категория", width=100, anchor="center")
        tree.column("Прибыль", width=80, anchor="center")
        tree.column("Фото", width=80, anchor="center")
    
        tree.pack(side=LEFT, fill=BOTH, expand=True)
    
        scrollbar = ttk.Scrollbar(tree_frame, orient="vertical", command=tree.yview)
        scrollbar.pack(side=RIGHT, fill=Y)
        tree.configure(yscrollcommand=scrollbar.set)
    
        for product in self.system.menu:
            profit = product["price"] - product["cost"]
        # Проверяем наличие фото
            if product.get("image_path") and os.path.exists(product.get("image_path", "")):
                has_photo = "📷 Да"
            else:
                has_photo = product.get("image", "❌")
            tree.insert("", "end", values=(product["id"], product["name"], product["price"], 
                                          product["cost"], product["category"], profit, has_photo))
    
        btn_frame = Frame(self.right_frame, bg="white")
        btn_frame.pack(pady=15)
    
        Button(btn_frame, text="➕ ДОБАВИТЬ БЛЮДО", bg="#28a745", fg="white", font=("Arial", 12),
               padx=15, command=self.add_product).pack(side=LEFT, padx=10)
        Button(btn_frame, text="✏️ ИЗМЕНИТЬ ЦЕНУ", bg="#ffc107", font=("Arial", 12),
               padx=15, command=lambda: self.edit_product_price(tree)).pack(side=LEFT, padx=10)
        Button(btn_frame, text="🗑 УДАЛИТЬ", bg="#dc3545", fg="white", font=("Arial", 12),
               padx=15, command=lambda: self.delete_product(tree)).pack(side=LEFT, padx=10)
        Button(btn_frame, text="📷 ДОБАВИТЬ ФОТО", bg="#17a2b8", fg="white", font=("Arial", 12),
               padx=15, command=lambda: self.add_photo_to_product(tree)).pack(side=LEFT, padx=10)
        Button(btn_frame, text="🧹 ОЧИСТИТЬ ФОТО", bg="#dc3545", fg="white", font=("Arial", 12),
               padx=15, command=self.clean_old_photos).pack(side=LEFT, padx=10) 
    
        self.last_action_label = Label(self.right_frame, text="Последнее действие: --", 
                                    font=("Arial", 10), fg="gray", bg="white")
        self.last_action_label.pack(pady=10)
        self.load_last_actions()
    def add_photo_to_product(self, tree):
        """Добавление фото к существующему товару (без создания копий)"""
        selected = tree.selection()
        if not selected:
           messagebox.showwarning("Ошибка", "Выберите блюдо")
           return
    
        item = tree.item(selected[0])
        product_id = item["values"][0]
        product = next(p for p in self.system.menu if p["id"] == product_id)
     
        file_path = filedialog.askopenfilename(
             title=f"Выберите фото для {product['name']}",
             filetypes=[("Image files", "*.png *.jpg *.jpeg *.gif *.bmp")]
        )
    
        if file_path:
           try:
            # Просто сохраняем путь к выбранному файлу (без копирования)
               product["image_path"] = file_path
               self.system.save_menu()
            
               self.log_action(f"Добавлено фото к блюду: {product['name']} (путь: {file_path})")
               self.show_menu_panel()
               messagebox.showinfo("Успех", f"Фото добавлено!\nПуть: {file_path}")
           except Exception as e:
               messagebox.showerror("Ошибка", f"Не удалось сохранить путь к фото:\n{str(e)}")
    def add_product(self):
        dialog = Toplevel(self.window)
        dialog.title("Добавить блюдо")
        dialog.geometry("500x650")
        dialog.grab_set()
    
    # Переменные
        name_var = StringVar()
        price_var = StringVar()
        cost_var = StringVar()
        category_var = StringVar(value="кофе")
        emoji_var = StringVar(value="🍽️")
        selected_image_path = StringVar()
    
        main_frame = Frame(dialog, padx=20, pady=20)
        main_frame.pack(fill=BOTH, expand=True)
    
        Label(main_frame, text="Название:", font=("Arial", 12)).pack(anchor="w", pady=5)
        name_entry = Entry(main_frame, textvariable=name_var, font=("Arial", 12), width=40)
        name_entry.pack(fill=X, pady=5)
    
        Label(main_frame, text="Цена (₽):", font=("Arial", 12)).pack(anchor="w", pady=5)
        price_entry = Entry(main_frame, textvariable=price_var, font=("Arial", 12), width=40)
        price_entry.pack(fill=X, pady=5)
    
        Label(main_frame, text="Себестоимость (₽):", font=("Arial", 12)).pack(anchor="w", pady=5)
        cost_entry = Entry(main_frame, textvariable=cost_var, font=("Arial", 12), width=40)
        cost_entry.pack(fill=X, pady=5)
    
        Label(main_frame, text="Категория:", font=("Arial", 12)).pack(anchor="w", pady=5)
        category_combo = ttk.Combobox(main_frame, textvariable=category_var, values=CATEGORIES, width=37)
        category_combo.pack(fill=X, pady=5)
    
        Label(main_frame, text="Эмодзи (если нет фото):", font=("Arial", 12)).pack(anchor="w", pady=5)
        emoji_entry = Entry(main_frame, textvariable=emoji_var, font=("Arial", 12), width=40)
        emoji_entry.pack(fill=X, pady=5)
    
        photo_frame = LabelFrame(main_frame, text="Фото товара", font=("Arial", 10))
        photo_frame.pack(fill=X, pady=10)
    
        preview_label = Label(photo_frame, text="Нет фото", font=("Arial", 10), 
                          bg="gray90", width=30, height=6, relief="sunken")
        preview_label.pack(pady=10, padx=10)
    
        def load_image():
            file_path = filedialog.askopenfilename(
                 title="Выберите фото",
                 filetypes=[("Image files", "*.png *.jpg *.jpeg *.gif *.bmp")]
            )
            if file_path:
                try:
                 # Просто сохраняем путь (без копирования)
                   selected_image_path.set(file_path)
                
                # Показываем предпросмотр
                   try:
                       from PIL import Image, ImageTk
                       img = Image.open(file_path)
                       img = img.resize((150, 150), Image.Resampling.LANCZOS)
                       photo = ImageTk.PhotoImage(img)
                       preview_label.config(image=photo, text="")
                       preview_label.image = photo
                   except:
                       preview_label.config(text="✓ Фото выбрано", font=("Arial", 10))
                
                   messagebox.showinfo("Успех", f"Фото выбрано!\nПуть: {file_path}")
                except Exception as e:
                    messagebox.showerror("Ошибка", f"Не удалось загрузить фото:\n{str(e)}")
    
        Button(photo_frame, text="📷 ВЫБРАТЬ ФОТО", command=load_image, 
             bg="#17a2b8", fg="white", font=("Arial", 11)).pack(pady=10)
                
        def save():
            try:
                if not name_var.get().strip():
                   messagebox.showerror("Ошибка", "Введите название!")
                   return
            
                if not price_var.get().strip():
                   messagebox.showerror("Ошибка", "Введите цену!")
                   return
            
                if not cost_var.get().strip():
                   messagebox.showerror("Ошибка", "Введите себестоимость!")
                   return
            
                try:
                   price = int(price_var.get())
                   cost = int(cost_var.get())
                except ValueError:
                   messagebox.showerror("Ошибка", "Цена и себестоимость должны быть числами!")
                   return
            
                if self.system.menu:
                   new_id = max([p["id"] for p in self.system.menu]) + 1
                else:
                   new_id = 1
            
                new_product = {
                   "id": new_id,
                   "name": name_var.get().strip(),
                   "price": price,
                   "cost": cost,
                   "category": category_var.get(),
                   "image": emoji_var.get().strip() if emoji_var.get().strip() else "🍽️",
                   "image_path": selected_image_path.get()
                }
            
                self.system.menu.append(new_product)
                self.system.save_menu()
                self.log_action(f"Добавлено блюдо: {new_product['name']}")
                dialog.destroy()
                self.show_menu_panel()
                messagebox.showinfo("Успех", f"Блюдо '{new_product['name']}' добавлено!")
            
            except Exception as e:
                messagebox.showerror("Ошибка", f"Не удалось сохранить блюдо:\n{str(e)}")
    
        Button(main_frame, text="СОХРАНИТЬ БЛЮДО", bg="#28a745", fg="white", 
           font=("Arial", 14), command=save).pack(pady=20)
    
    def clean_old_photos(self):
        """Очистка неиспользуемых фото"""
    # Собираем все пути из меню
        used_paths = set()
        for product in self.system.menu:
            path = product.get("image_path", "")
            if path and os.path.exists(path):
               used_paths.add(os.path.abspath(path))
    
    # Проверяем все фото в папке images
        deleted = 0
        if os.path.exists("images"):
            for filename in os.listdir("images"):
                filepath = os.path.abspath(os.path.join("images", filename))
                if filepath not in used_paths:
                    try:
                        os.remove(filepath)
                        deleted += 1
                        print(f"Удалено неиспользуемое фото: {filename}")
                    except:
                        pass
    
        print(f"Очистка завершена. Удалено {deleted} неиспользуемых фото")
    def edit_product_price(self, tree):
        selected = tree.selection()
        if not selected:
            messagebox.showwarning("Ошибка", "Выберите блюдо")
            return
        
        item = tree.item(selected[0])
        product_id = item["values"][0]
        product = next(p for p in self.system.menu if p["id"] == product_id)
        
        dialog = Toplevel(self.window)
        dialog.title("Изменить цену")
        dialog.geometry("300x200")
        dialog.grab_set()
        
        Label(dialog, text=f"{product['name']}", font=("Arial", 14, "bold")).pack(pady=10)
        Label(dialog, text="Новая цена (₽):", font=("Arial", 12)).pack()
        price_entry = Entry(dialog, font=("Arial", 12), width=20)
        price_entry.insert(0, product["price"])
        price_entry.pack(pady=10)
        
        def save():
            try:
                old_price = product["price"]
                product["price"] = int(price_entry.get())
                self.system.save_menu()
                self.log_action(f"Изменена цена {product['name']}: {old_price}₽ → {product['price']}₽")
                dialog.destroy()
                self.show_menu_panel()
                messagebox.showinfo("Успех", "Цена обновлена!")
            except:
                messagebox.showerror("Ошибка", "Введите число!")
        
        Button(dialog, text="Сохранить", bg="#28a745", fg="white", command=save).pack(pady=20)
    
    def delete_product(self, tree):
        selected = tree.selection()
        if not selected:
            messagebox.showwarning("Ошибка", "Выберите блюдо")
            return
        
        item = tree.item(selected[0])
        product_id = item["values"][0]
        product = next(p for p in self.system.menu if p["id"] == product_id)
        
        if messagebox.askyesno("Подтверждение", f"Удалить {product['name']}?"):
            self.system.menu = [p for p in self.system.menu if p["id"] != product_id]
            self.system.save_menu()
            self.log_action(f"Удалено блюдо: {product['name']}")
            self.show_menu_panel()
            messagebox.showinfo("Успех", "Блюдо удалено!")
    
    # ==================== 3. ОТЧЁТЫ ====================
    def show_reports_panel(self):
        self.clear_right_frame()
    
        Label(self.right_frame, text="ФИНАНСОВЫЕ ОТЧЁТЫ", font=("Arial", 20, "bold"), 
            fg="#2c3e50", bg="white").pack(pady=15)
    
        btn_frame = Frame(self.right_frame, bg="white")
        btn_frame.pack(pady=10)
    
        Button(btn_frame, text="📈 ПРОДАЖИ ЗА СЕГОДНЯ", bg="#007bff", fg="white", font=("Arial", 12, "bold"),
           padx=15, command=self.show_sales_report).pack(side=LEFT, padx=10)
    
        Button(btn_frame, text="📦 РАСХОД ИНГРЕДИЕНТОВ", bg="#28a745", fg="white", font=("Arial", 12, "bold"),
           padx=15, command=self.show_ingredients_report).pack(side=LEFT, padx=10)
    
        report_container = Frame(self.right_frame, bg="white", relief="sunken", bd=1)
        report_container.pack(fill=BOTH, expand=True, padx=20, pady=10)
    
        canvas = Canvas(report_container, bg="white")
        scrollbar = ttk.Scrollbar(report_container, orient="vertical", command=canvas.yview)
        self.report_frame = Frame(canvas, bg="white")
    
        self.report_frame.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=self.report_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
    
        canvas.pack(side=LEFT, fill=BOTH, expand=True)
        scrollbar.pack(side=RIGHT, fill=Y)
    
        self.show_sales_report()
    
    # Добавляем last_action_label в панель отчётов
        self.last_action_label = Label(self.right_frame, text="Последнее действие: --", 
                                    font=("Arial", 10), fg="gray", bg="white")
        self.last_action_label.pack(pady=10)
        self.load_last_actions()
    
        export_frame = Frame(self.right_frame, bg="white")
        export_frame.pack(pady=10)
        Button(export_frame, text="📥 ЭКСПОРТ ТЕКУЩЕГО ОТЧЁТА", bg="#17a2b8", fg="white", font=("Arial", 12),
           command=self.export_current_report).pack()
    
    def show_sales_report(self):
        for widget in self.report_frame.winfo_children():
            widget.destroy()
        
        report = self.system.get_daily_report()
        
        text_widget = Text(self.report_frame, wrap=WORD, font=("Arial", 12), bg="white", 
                           relief="flat", padx=20, pady=20)
        text_widget.pack(fill=BOTH, expand=True)
        
        text_widget.insert(END, f"{'='*60}\n")
        text_widget.insert(END, f"ОТЧЁТ О ПРОДАЖАХ ЗА {report['date']}\n", "title")
        text_widget.insert(END, f"{'='*60}\n\n")
        text_widget.insert(END, f"📊 Всего заказов: {report['total_orders']}\n")
        text_widget.insert(END, f"💰 Общая выручка: {report['total_revenue']} ₽\n\n")
        text_widget.insert(END, f"{'─'*60}\n")
        text_widget.insert(END, "📋 ПРОДАНО ПОЗИЦИЙ:\n")
        text_widget.insert(END, f"{'─'*60}\n\n")
        
        if report["items_sold"]:
            for name, qty in report["items_sold"].items():
                text_widget.insert(END, f"• {name}: {qty} шт.\n")
        else:
            text_widget.insert(END, "За сегодня заказов пока нет.\n")
        
        text_widget.tag_config("title", foreground="#e74c3c", font=("Arial", 16, "bold"))
        text_widget.config(state=DISABLED)
        
        self.current_report_data = {"type": "sales", "data": report}
    
    def show_ingredients_report(self):
        for widget in self.report_frame.winfo_children():
            widget.destroy()
        
        text_widget = Text(self.report_frame, wrap=WORD, font=("Arial", 12), bg="white", 
                           relief="flat", padx=20, pady=20)
        text_widget.pack(fill=BOTH, expand=True)
        
        total_usage = {}
        
        for order in self.system.orders:
            if "timestamp" in order and order["timestamp"].startswith(datetime.datetime.now().strftime("%Y-%m-%d")):
                for product_id, qty in order.get("items", {}).items():
                    recipe = next((r for r in self.system.recipes if r['product_id'] == int(product_id)), None)
                    if recipe:
                        for ing in recipe['ingredients']:
                            ingredient = next((i for i in self.system.ingredients if i['id'] == ing['ing_id']), None)
                            if ingredient:
                                used_amount = ing['amount'] * qty
                                total_usage[ingredient['name']] = total_usage.get(ingredient['name'], 0) + used_amount
        
        text_widget.insert(END, f"{'='*60}\n")
        text_widget.insert(END, "ОТЧЁТ О РАСХОДЕ ИНГРЕДИЕНТОВ\n", "title")
        text_widget.insert(END, f"ЗА {datetime.datetime.now().strftime('%Y-%m-%d')}\n")
        text_widget.insert(END, f"{'='*60}\n\n")
        
        if total_usage:
            text_widget.insert(END, f"{'─'*60}\n")
            text_widget.insert(END, "📦 ИЗРАСХОДОВАНО:\n")
            text_widget.insert(END, f"{'─'*60}\n\n")
            
            for name, amount in total_usage.items():
                ingredient = next((i for i in self.system.ingredients if i['name'] == name), None)
                unit = ingredient['unit'] if ingredient else "ед."
                text_widget.insert(END, f"• {name}: {amount} {unit}\n")
        else:
            text_widget.insert(END, "За сегодня заказов не было, расход = 0\n")
        
        text_widget.tag_config("title", foreground="#e74c3c", font=("Arial", 16, "bold"))
        text_widget.config(state=DISABLED)
        
        self.current_report_data = {"type": "ingredients", "data": total_usage}
    
    def export_current_report(self):
        if not self.current_report_data:
            messagebox.showwarning("Ошибка", "Нет данных для экспорта")
            return
        
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        
        if self.current_report_data["type"] == "sales":
            report = self.current_report_data["data"]
            filename = f"sales_report_{timestamp}.txt"
            with open(filename, 'w', encoding='utf-8') as f:
                f.write(f"ОТЧЁТ О ПРОДАЖАХ ЗА {report['date']}\n")
                f.write(f"{'='*50}\n")
                f.write(f"Всего заказов: {report['total_orders']}\n")
                f.write(f"Выручка: {report['total_revenue']}₽\n\n")
                f.write("ПРОДАНО ПОЗИЦИЙ:\n")
                for name, qty in report["items_sold"].items():
                    f.write(f"  {name}: {qty} шт.\n")
        else:
            usage_data = self.current_report_data["data"]
            filename = f"ingredients_report_{timestamp}.txt"
            with open(filename, 'w', encoding='utf-8') as f:
                f.write(f"ОТЧЁТ О РАСХОДЕ ИНГРЕДИЕНТОВ\n")
                f.write(f"ЗА {datetime.datetime.now().strftime('%Y-%m-%d')}\n")
                f.write(f"{'='*50}\n")
                f.write("ИЗРАСХОДОВАНО:\n")
                for name, amount in usage_data.items():
                    f.write(f"  {name}: {amount}\n")
        
        messagebox.showinfo("Успех", f"Отчёт сохранён в {filename}")
        self.log_action(f"Экспортирован отчёт: {filename}")
    
    # ==================== 4. НАСТРОЙКИ ====================
    def show_settings_panel(self):
        self.clear_right_frame()
        
        Label(self.right_frame, text="НАСТРОЙКИ СИСТЕМЫ", font=("Arial", 20, "bold"), 
              fg="#2c3e50", bg="white").pack(pady=15)
        
        settings_frame = Frame(self.right_frame, bg="white", relief="groove", bd=2)
        settings_frame.pack(fill=BOTH, expand=True, padx=50, pady=30)
        
        Label(settings_frame, text="Основные настройки", font=("Arial", 16, "bold"), 
              bg="white").pack(pady=20)
        
        Label(settings_frame, text="Название кофейни:", font=("Arial", 12), bg="white").pack(pady=5)
        name_var = StringVar(value=self.system.settings["cafe_name"])
        name_entry = Entry(settings_frame, textvariable=name_var, font=("Arial", 12), width=40)
        name_entry.pack(pady=5)
        
        Label(settings_frame, text="Ставка налога (%):", font=("Arial", 12), bg="white").pack(pady=5)
        tax_var = StringVar(value=self.system.settings["tax_rate"] * 100)
        tax_entry = Entry(settings_frame, textvariable=tax_var, font=("Arial", 12), width=20)
        tax_entry.pack(pady=5)
        
        Label(settings_frame, text="Часы работы:", font=("Arial", 12), bg="white").pack(pady=5)
        hours_var = StringVar(value=self.system.settings["work_hours"])
        hours_entry = Entry(settings_frame, textvariable=hours_var, font=("Arial", 12), width=30)
        hours_entry.pack(pady=5)
        
        def save_settings():
            try:
                self.system.settings["cafe_name"] = name_var.get()
                self.system.settings["tax_rate"] = float(tax_var.get()) / 100
                self.system.settings["work_hours"] = hours_var.get()
                self.system.save_settings()
                self.log_action(f"Обновлены настройки: название={name_var.get()}, налог={tax_var.get()}%")
                messagebox.showinfo("Успех", "Настройки сохранены!")
            except Exception as e:
                messagebox.showerror("Ошибка", f"Проверьте введённые данные!\n{str(e)}")
        
        Button(settings_frame, text="💾 СОХРАНИТЬ НАСТРОЙКИ", bg="#28a745", fg="white", 
               font=("Arial", 14), command=save_settings).pack(pady=30)
    def show_recipes_panel(self):
        """Панель управления рецептами"""
        self.clear_right_frame()
    
        Label(self.right_frame, text="УПРАВЛЕНИЕ РЕЦЕПТАМИ", font=("Arial", 20, "bold"), 
             fg="#2c3e50", bg="white").pack(pady=15)
    
    # Выбор товара
        select_frame = Frame(self.right_frame, bg="white")
        select_frame.pack(pady=10)
    
        Label(select_frame, text="Выберите блюдо:", font=("Arial", 12)).pack(side=LEFT, padx=10)
    
    # Список товаров без рецептов
        products_without_recipe = []
        for product in self.system.menu:
            recipe_exists = any(r["product_id"] == product["id"] for r in self.system.recipes)
            if not recipe_exists:
               products_without_recipe.append(product)
    
        if not products_without_recipe:
            Label(self.right_frame, text="✅ У всех товаров есть рецепты!", 
               font=("Arial", 14), fg="green", bg="white").pack(expand=True)
            return
    
        product_var = StringVar()
        product_combo = ttk.Combobox(select_frame, textvariable=product_var, 
            values=[f"{p['id']} - {p['name']}" for p in products_without_recipe], 
                   width=30)
        product_combo.pack(side=LEFT, padx=10)
    
    # Таблица ингредиентов
        ingredients_frame = LabelFrame(self.right_frame, text="Ингредиенты", font=("Arial", 12))
        ingredients_frame.pack(fill=BOTH, expand=True, padx=20, pady=10)
    
        columns = ("ID", "Ингредиент", "Количество", "Ед. изм.")
        tree = ttk.Treeview(ingredients_frame, columns=columns, show="headings", height=8)
        tree.heading("ID", text="ID")
        tree.heading("Ингредиент", text="Ингредиент")
        tree.heading("Количество", text="Количество")
        tree.heading("Ед. изм.", text="Ед. изм.")
        tree.column("ID", width=50)
        tree.column("Ингредиент", width=200)
        tree.column("Количество", width=100)
        tree.column("Ед. изм.", width=80)
        tree.pack(fill=BOTH, expand=True, padx=10, pady=10)
    
    # Заполняем список ингредиентов
        for ing in self.system.ingredients:
            tree.insert("", "end", values=(ing["id"], ing["name"], "0", ing["unit"]))
    
    # Кнопка добавления рецепта
        def add_recipe():
            selected = product_combo.get()
            if not selected:
               messagebox.showwarning("Ошибка", "Выберите блюдо")
               return
        
            product_id = int(selected.split(" - ")[0])
        
        # Собираем ингредиенты из таблицы
            ingredients = []
            for item in tree.get_children():
                values = tree.item(item)["values"]
                if values[2] and int(values[2]) > 0:
                    ingredients.append({
                        "ing_id": values[0],
                        "amount": int(values[2])
                    })
        
            if not ingredients:
               messagebox.showwarning("Ошибка", "Добавьте хотя бы один ингредиент")
               return
        
        # Сохраняем рецепт
            new_recipe = {
               "product_id": product_id,
               "ingredients": ingredients
            }
            self.system.recipes.append(new_recipe)
            self.system.save_recipes()
        
            messagebox.showinfo("Успех", "Рецепт добавлен!")
            self.show_recipes_panel()
      
        Button(self.right_frame, text="💾 СОХРАНИТЬ РЕЦЕПТ", bg="#28a745", fg="white", 
            font=("Arial", 14), command=add_recipe).pack(pady=10)
    
    # Кнопка редактирования количества
        def edit_quantity():
            selected = tree.selection()
            if not selected:
               messagebox.showwarning("Ошибка", "Выберите ингредиент")
               return
        
            item = selected[0]
            values = tree.item(item)["values"]
        
            new_qty = simpledialog.askinteger("Количество", f"Введите количество {values[1]} (в {values[3]}):", 
                                          initialvalue=0, minvalue=0)
            if new_qty is not None:
               tree.item(item, values=(values[0], values[1], new_qty, values[3]))
    
        Button(ingredients_frame, text="✏️ ИЗМЕНИТЬ КОЛИЧЕСТВО", command=edit_quantity).pack(pady=5)
    def show_statistics_panel(self):
        """Панель расширенной статистики с графиками (улучшенная версия)"""
        self.clear_right_frame()
    
    # Заголовок
        header_frame = Frame(self.right_frame, bg="white")
        header_frame.pack(fill=X, pady=10)
    
        Label(header_frame, text="📊 РАСШИРЕННАЯ СТАТИСТИКА", font=("Arial", 20, "bold"), 
             fg="#2c3e50", bg="white").pack(side=LEFT, padx=20)
    
    # Кнопка обновления
        Button(header_frame, text="🔄 ОБНОВИТЬ", command=self.show_statistics_panel,
             bg="#17a2b8", fg="white", font=("Arial", 11)).pack(side=RIGHT, padx=20)
    
    # Получаем статистику
        stats = self.system.get_advanced_stats()
    
    # Создаём вкладки
        notebook = ttk.Notebook(self.right_frame)
        notebook.pack(fill=BOTH, expand=True, padx=10, pady=10)
    
    # ========== ВКЛАДКА 1: ОБЩАЯ СТАТИСТИКА ==========
        stats_frame = Frame(notebook, bg="white")
        notebook.add(stats_frame, text="📈 ОБЩАЯ СТАТИСТИКА")
    
    # Создаём canvas с прокруткой для общей статистики
        outer_stats = Frame(stats_frame, bg="white")
        outer_stats.pack(fill=BOTH, expand=True)
    
        canvas_stats = Canvas(outer_stats, bg="white")
        scrollbar_stats = ttk.Scrollbar(outer_stats, orient="vertical", command=canvas_stats.yview)
        scrollable_stats = Frame(canvas_stats, bg="white")
    
        scrollable_stats.bind("<Configure>", lambda e: canvas_stats.configure(scrollregion=canvas_stats.bbox("all")))
        canvas_stats.create_window((0, 0), window=scrollable_stats, anchor="nw")
        canvas_stats.configure(yscrollcommand=scrollbar_stats.set)
    
        canvas_stats.pack(side=LEFT, fill=BOTH, expand=True)
        scrollbar_stats.pack(side=RIGHT, fill=Y)
    
    # Ключевые показатели
        metrics_frame = Frame(scrollable_stats, bg="white", relief="ridge", bd=1)
        metrics_frame.pack(fill=X, padx=20, pady=10)
    
        Label(metrics_frame, text="📈 КЛЮЧЕВЫЕ ПОКАЗАТЕЛИ", font=("Arial", 14, "bold"), 
             bg="white").pack(pady=10)
    
        metrics_grid = Frame(metrics_frame, bg="white")
        metrics_grid.pack(pady=10)
    
        metrics = [
            ("💰 Общая выручка", f"{stats['total_revenue']:,} ₽"),
            ("📦 Всего заказов", str(stats['total_orders'])),
            ("💳 Средний чек", f"{stats['avg_order_value']:.0f} ₽"),
            ("👥 Всего клиентов", str(stats['customer_loyalty'].get('total_clients', 0))),
            ("🔄 Постоянники", str(stats['customer_loyalty'].get('returning_clients', 0))),
            ("❤️ Лояльность", f"{stats['customer_loyalty'].get('loyalty_rate', 0):.1f}%")
        ]
    
        for i, (label, value) in enumerate(metrics):
            frame = Frame(metrics_grid, bg="#f8f9fa", relief="sunken", bd=1, width=180, height=80)
            frame.grid(row=i//3, column=i%3, padx=10, pady=5)
            frame.pack_propagate(False)
            Label(frame, text=label, font=("Arial", 10), bg="#f8f9fa").pack(pady=5)
            Label(frame, text=value, font=("Arial", 16, "bold"), fg="#e74c3c", bg="#f8f9fa").pack()
    
    # Таблица постоянных клиентов
        if stats['regular_customers']:
            clients_frame = LabelFrame(scrollable_stats, text="🏆 ПОСТОЯННЫЕ КЛИЕНТЫ", 
                                   font=("Arial", 12, "bold"), bg="white")
            clients_frame.pack(fill=X, padx=20, pady=10)
        
            tree = ttk.Treeview(clients_frame, columns=("Клиент", "Заказов"), show="headings", height=5)
            tree.heading("Клиент", text="Клиент")
            tree.heading("Заказов", text="Количество заказов")
            tree.column("Клиент", width=200)
            tree.column("Заказов", width=100, anchor="center")
            tree.pack(pady=10, padx=10)
        
            for client, count in sorted(stats['regular_customers'].items(), key=lambda x: x[1], reverse=True):
                 tree.insert("", "end", values=(client, count))
    
    # Пиковые часы
        if stats['peak_hours']:
            peak_frame = LabelFrame(scrollable_stats, text="⏰ ПИКОВЫЕ ЧАСЫ", 
                                font=("Arial", 12, "bold"), bg="white")
            peak_frame.pack(fill=X, padx=20, pady=10)
        
            for hour, sales in stats['peak_hours']:
                frame = Frame(peak_frame, bg="#fff3e0", relief="sunken", bd=1)
                frame.pack(fill=X, padx=10, pady=5)
            
                Label(frame, text=f"🕐 {hour}:00 - {hour+1}:00", font=("Arial", 12, "bold"),
                     bg="#fff3e0").pack(side=LEFT, padx=10, pady=5)
                Label(frame, text=f"Выручка: {sales:,} ₽", font=("Arial", 11),
                     bg="#fff3e0", fg="#e74c3c").pack(side=RIGHT, padx=10, pady=5)
    
    # Прогноз
        if stats['total_orders'] > 0:
           days_active = max(1, len(stats['daily_sales']))
           avg_daily = stats['total_revenue'] / days_active
           monthly_forecast = avg_daily * 30
        
           forecast_frame = LabelFrame(scrollable_stats, text="🔮 ПРОГНОЗ НА МЕСЯЦ", 
                                    font=("Arial", 12, "bold"), bg="white")
           forecast_frame.pack(fill=X, padx=20, pady=10)
        
           forecast_text = f"""
           📊 На основе данных за последние {days_active} дней:
        
           • Средняя дневная выручка: {avg_daily:.0f} ₽
           • Прогноз на месяц: {monthly_forecast:.0f} ₽
           • Для роста на 20% нужно достичь: {monthly_forecast * 1.2:.0f} ₽
           """
        
           Label(forecast_frame, text=forecast_text, font=("Arial", 11), 
              bg="white", justify=LEFT).pack(pady=10, padx=10)
    
    # ========== ВКЛАДКА 2: ПОПУЛЯРНЫЕ ТОВАРЫ ==========
        products_frame = Frame(notebook, bg="white")
        notebook.add(products_frame, text="🏆 ПОПУЛЯРНЫЕ ТОВАРЫ")
    
        if stats['popular_products']:
        # Очищаем названия от эмодзи
           products = []
           quantities = []
           for name, qty in stats['popular_products'].items():
            # Удаляем эмодзи из названий
               clean_name = name.replace("☕", "").replace("🧀", "").replace("🍰", "").replace("🥐", "").strip()
               products.append(clean_name)
               quantities.append(qty)
        
           fig1, ax1 = plt.subplots(figsize=(8, 5))
           colors = ['#ff6b35', '#4ecdc4', '#45b7d1', '#96ceb4', '#feca57']
           bars = ax1.barh(products, quantities, color=colors[:len(products)])
           ax1.set_title('ТОП-5 ПОПУЛЯРНЫХ ТОВАРОВ', fontsize=14, fontweight='bold')
           ax1.set_xlabel('Количество продаж (шт.)', fontsize=11)
           ax1.set_ylabel('Товары', fontsize=11)
        
        # Добавляем значения на график
           for bar, qty in zip(bars, quantities):
               ax1.text(bar.get_width() + 0.5, bar.get_y() + bar.get_height()/2, 
                    str(qty), ha='left', va='center', fontsize=10, fontweight='bold')
        
           plt.tight_layout()
           canvas1 = FigureCanvasTkAgg(fig1, products_frame)
           canvas1.draw()
           canvas1.get_tk_widget().pack(expand=True, fill=BOTH, padx=20, pady=20)
        else:
           Label(products_frame, text="Нет данных о продажах", font=("Arial", 14), 
               fg="gray", bg="white").pack(expand=True)
    
    # ========== ВКЛАДКА 3: ПРОДАЖИ ПО ЧАСАМ ==========
        hours_frame = Frame(notebook, bg="white")
        notebook.add(hours_frame, text="⏰ ПРОДАЖИ ПО ЧАСАМ")
    
        if stats['hourly_sales']:
           fig2, ax2 = plt.subplots(figsize=(10, 5))
           hours = list(range(24))
           sales = [stats['hourly_sales'].get(h, 0) for h in hours]
        
           ax2.bar(hours, sales, color='#ff6b35', alpha=0.7, edgecolor='white')
           ax2.plot(hours, sales, marker='o', color='#2c3e50', linewidth=2, markersize=6)
           ax2.set_title('ПРОДАЖИ ПО ЧАСАМ', fontsize=14, fontweight='bold')
           ax2.set_xlabel('Часы', fontsize=11)
           ax2.set_ylabel('Выручка (₽)', fontsize=11)
           ax2.grid(True, alpha=0.3, axis='y')
           ax2.set_xticks(range(0, 24, 2))
        
        # Отмечаем пиковые часы
           for hour, value in stats['peak_hours']:
               ax2.annotate(f'Пик: {hour}:00', xy=(hour, value), xytext=(hour, value + max(sales)*0.1),
                   arrowprops=dict(arrowstyle='->', color='red', lw=1.5),
                   fontsize=9, color='red', ha='center')
        
           plt.tight_layout()
           canvas2 = FigureCanvasTkAgg(fig2, hours_frame)
           canvas2.draw()
           canvas2.get_tk_widget().pack(expand=True, fill=BOTH, padx=20, pady=20)
        else:
           Label(hours_frame, text="Нет данных о продажах", font=("Arial", 14), 
               fg="gray", bg="white").pack(expand=True)
    
    # ========== ВКЛАДКА 4: КАТЕГОРИИ ==========
        categories_frame = Frame(notebook, bg="white")
        notebook.add(categories_frame, text="📊 КАТЕГОРИИ")
    
        if stats['category_sales']:
           fig3, ax3 = plt.subplots(figsize=(8, 6))
           categories = list(stats['category_sales'].keys())
           sales_cat = list(stats['category_sales'].values())
        
           colors = ['#ff6b35', '#4ecdc4', '#45b7d1', '#96ceb4', '#feca57', '#e74c3c']
           wedges, texts, autotexts = ax3.pie(sales_cat, labels=categories, autopct='%1.1f%%',
                                            colors=colors[:len(categories)], startangle=90)
           ax3.set_title('РАСПРЕДЕЛЕНИЕ ПО КАТЕГОРИЯМ', fontsize=14, fontweight='bold')
        
        # Увеличиваем шрифт подписей
           for text in texts:
               text.set_fontsize(11)
           for autotext in autotexts:
               autotext.set_color('white')
               autotext.set_fontsize(10)
               autotext.set_fontweight('bold')
        
           plt.tight_layout()
           canvas3 = FigureCanvasTkAgg(fig3, categories_frame)
           canvas3.draw()
           canvas3.get_tk_widget().pack(expand=True, fill=BOTH, padx=20, pady=20)
        else:
           Label(categories_frame, text="Нет данных о категориях", font=("Arial", 14), 
                 fg="gray", bg="white").pack(expand=True)
    
    # ========== КНОПКА ЭКСПОРТА ==========
        export_frame = Frame(self.right_frame, bg="white")
        export_frame.pack(pady=10)
    
        def export_stats():
           filename = f"statistics_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
           with open(filename, 'w', encoding='utf-8') as f:
                f.write("="*50 + "\n")
                f.write("СТАТИСТИКА КОФЕЙНИ\n")
                f.write("="*50 + "\n\n")
                f.write(f"Общая выручка: {stats['total_revenue']:,} ₽\n")
                f.write(f"Всего заказов: {stats['total_orders']}\n")
                f.write(f"Средний чек: {stats['avg_order_value']:.0f} ₽\n")
                f.write(f"Лояльность клиентов: {stats['customer_loyalty'].get('loyalty_rate', 0):.1f}%\n\n")
                f.write("Популярные товары:\n")
                for name, qty in stats['popular_products'].items():
                    clean_name = name.replace("☕", "").replace("🧀", "").replace("🍰", "").strip()
                    f.write(f"  {clean_name}: {qty} шт.\n")
                f.write("\nПостоянные клиенты:\n")
                for client, count in stats['regular_customers'].items():
                    f.write(f"  {client}: {count} заказов\n")
                f.write("\nПиковые часы:\n")
                for hour, sales in stats['peak_hours']:
                    f.write(f"  {hour}:00 - {hour+1}:00: {sales:,} ₽\n")
        
           messagebox.showinfo("Успех", f"Статистика сохранена в {filename}")
    
        Button(export_frame, text="📥 ЭКСПОРТ СТАТИСТИКИ В TXT", command=export_stats,
           bg="#28a745", fg="white", font=("Arial", 12), padx=20).pack(pady=10)
    
    
    # ==================== ВСПОМОГАТЕЛЬНЫЕ МЕТОДЫ ====================
    def log_action(self, action):
       """Логирование действий администратора"""
       timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
       os.makedirs('data', exist_ok=True)
       with open('data/admin_logs.txt', 'a', encoding='utf-8') as f:
           f.write(f"[{timestamp}] {self.name}: {action}\n")
    
    # Проверяем, существует ли виджет и не уничтожен ли он
       try:
          if hasattr(self, 'last_action_label') and self.last_action_label and self.last_action_label.winfo_exists():
            self.last_action_label.config(text=f"Последнее действие: {timestamp} - {action}")
       except:
            pass  # Игнорируем ошибку, если виджет уже не существует
    
    def load_last_actions(self):
        """Загрузка последних действий из лога"""
        try:
            with open('data/admin_logs.txt', 'r', encoding='utf-8') as f:
                lines = f.readlines()
                if lines and hasattr(self, 'last_action_label') and self.last_action_label:
                    last_line = lines[-1].strip()
                    self.last_action_label.config(text=f"Последнее действие: {last_line}")
        except:
            pass


def main_login():
    system = CafeSystem()
    
    login_win = Tk()
    login_win.title("🚀 Кофейня")
    login_win.geometry("500x450")
    login_win.configure(bg="#f8f9fa")
    
    Label(login_win, text="CINNABON", font=("Arial", 28, "bold"), bg="#f8f9fa").pack(pady=30)
    
    # Флаг, чтобы отслеживать, было ли уже открыто окно роли
    role_window_open = False
    
    def open_client():
        nonlocal role_window_open
        login_win.withdraw()
        role_window_open = True
        client = Client(system)
        client.show_interface()
        # При закрытии окна клиента - закрываем всё приложение
        client.client_window.protocol("WM_DELETE_WINDOW", lambda: on_role_close(login_win, client.client_window))
    
    def open_barista(pwd):
        nonlocal role_window_open
        login_win.withdraw()
        role_window_open = True
        barista = Barista(BARISTA_PASSWORDS[pwd], system)
        barista.show_interface()
        barista.window.protocol("WM_DELETE_WINDOW", lambda: on_role_close(login_win, barista.window))
    
    def open_admin(pwd):
        nonlocal role_window_open
        login_win.withdraw()
        role_window_open = True
        admin = Admin(ADMIN_PASSWORDS[pwd], system)
        admin.show_interface()
        admin.window.protocol("WM_DELETE_WINDOW", lambda: on_role_close(login_win, admin.window))
    
    def on_role_close(parent_win, child_win):
        """При закрытии окна роли - закрываем всё приложение"""
        child_win.destroy()
        parent_win.destroy()  # Закрываем главное окно вместе с дочерним
    
    Button(login_win, text="👤 Гость / Клиент", font=("Arial", 16), bg="#007bff", fg="white",
           width=28, height=3, command=open_client).pack(pady=20)
    
    def barista_login():
        pwd = simpledialog.askstring("🔑 Бариста", "Пароль:", show="*")
        if pwd in BARISTA_PASSWORDS:
            open_barista(pwd)
        else:
            messagebox.showerror("❌", "Неправильный пароль!")
    
    Button(login_win, text="☕ Бариста", font=("Arial", 16), bg="#28a745", fg="white",
           width=28, height=3, command=barista_login).pack(pady=10)
    # В классе CafeSystem добавьте:
    def update_settings(self, new_settings):
        self.settings.update(new_settings)
        self.save_settings()
    
    def admin_login():
        pwd = simpledialog.askstring("🔐 Админ", "Пароль:", show="*")
        if pwd in ADMIN_PASSWORDS:
            open_admin(pwd)
        else:
            messagebox.showerror("❌", "Неправильный пароль!")
    
    Button(login_win, text="⚙️ Администратор", font=("Arial", 16), bg="#dc3545", fg="white",
           width=28, height=3, command=admin_login).pack(pady=10)
    
    Label(login_win, text="💡 Бариста: barista123 | Админ: admin123", 
          font=("Arial", 12), fg="#6c757d").pack(side=BOTTOM, pady=30)
    
    login_win.mainloop()


if __name__ == "__main__":
    main_login()