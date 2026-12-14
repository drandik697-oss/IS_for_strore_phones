import psycopg2, re
from psycopg2.extras import RealDictCursor
from datetime import datetime, time

# hазбираем строку даты или периода в формате ДД.ММ.ГГГГ или ДД.ММ.ГГГГ - ДД.ММ.ГГГГ
def _parse_date_range(date_str):
    raw = (date_str or "").strip()
    if not raw:
        return None

    parts = [p.strip() for p in re.split(r"\s*[-–—]\s*", raw) if p.strip()]
    if len(parts) == 1:
        dt = datetime.strptime(parts[0], "%d.%m.%Y")
        start_dt = datetime.combine(dt.date(), time.min)
        end_dt = datetime.combine(dt.date(), time.max)
        return start_dt, end_dt

    if len(parts) == 2:
        start_base = datetime.strptime(parts[0], "%d.%m.%Y")
        end_base = datetime.strptime(parts[1], "%d.%m.%Y")
        start_dt = datetime.combine(start_base.date(), time.min)
        end_dt = datetime.combine(end_base.date(), time.max)
        if start_dt > end_dt:
            raise ValueError("Начальная дата периода не может быть больше конечной")
        return start_dt, end_dt

    raise ValueError("Укажите дату в формате ДД.ММ.ГГГГ или период ДД.ММ.ГГГГ - ДД.ММ.ГГГГ")

class Database:
    # параметры на подклбчения к БД
    def __init__(self, host="localhost", port=5432, dbname="phone_store", user="postgres", password="1234"):
        self.params = {
            "host": host,
            "port": port,
            "dbname": dbname,
            "user": user,
            "password": password,
        }
        self.conn = None
    
    # открываем соединение
    def connect(self):
        if self.conn is None or self.conn.closed:
            self.conn = psycopg2.connect(**self.params, client_encoding="UTF8")
        return self.conn

    # закрываем соединение
    def close(self):
        if self.conn is not None and not self.conn.closed:
            self.conn.close()

    # выполняем SELECT-запрос и возвращаем все строки в виде списка словарей
    def _fetchall(self, sql, params=()):
        conn = self.connect()
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(sql, params)
            return [dict(row) for row in cur.fetchall()]

    # возвращаем первую найденную строку запроса или ничего, если записей нет
    def _fetchone(self, sql, params=()):
        rows = self._fetchall(sql, params)
        return rows[0] if rows else None

    # выполняем запрос изменения данных и фиксируем его или откатываем при ошибке
    def _execute(self, sql, params=()):
        conn = self.connect()
        try:
            with conn.cursor() as cur:
                cur.execute(sql, params)
            conn.commit()
        except Exception:
            conn.rollback()
            raise

    # Авторизация

    # проверяем логин и пароль
    def authenticate(self, login, password):
        login = (login or "").strip()
        if not login or not password:
            raise ValueError("Введите логин и пароль")
        return self._fetchone(
            """
            SELECT id, full_name, login, role
            FROM employees
            WHERE login = %s AND password_hash = crypt(%s, password_hash)
            """,
            (login, password),
        )

    # Категории

    # получаем список категорий с количеством товаров и фильтрацией по началу названия
    def get_categories(self, search=""):
        sql = """
            SELECT c.id, c.name, c.description, COUNT(p.id) AS product_count
            FROM categories c
            LEFT JOIN products p ON p.category_id = c.id
        """
        params = []
        if search.strip():
            sql += " WHERE c.name ILIKE %s"
            params.append(f"{search.strip()}%")
        sql += " GROUP BY c.id ORDER BY c.name"
        return self._fetchall(sql, params)

    # получаем краткий список категорий для выпадающих списков
    def get_category_options(self):
        return self._fetchall("SELECT id, name FROM categories ORDER BY name")

    # добавляем новую категорию товаров
    def add_category(self, name, description=""):
        name = name.strip()
        if not name:
            raise ValueError("Введите название категории")
        self._execute(
            "INSERT INTO categories (name, description) VALUES (%s, %s)",
            (name, description.strip()),
        )

    # обновляем название и описание существующей категории
    def update_category(self, category_id, name, description=""):
        name = name.strip()
        if not name:
            raise ValueError("Введите название категории")
        self._execute(
            "UPDATE categories SET name = %s, description = %s WHERE id = %s",
            (name, description.strip(), category_id),
        )

    # удаляем категорию, если к ней не привязаны товары
    def delete_category(self, category_id):
        row = self._fetchone("SELECT COUNT(*) AS cnt FROM products WHERE category_id = %s", (category_id,))
        if row and row["cnt"] > 0:
            raise ValueError("Нельзя удалить категорию: в ней есть товары")
        self._execute("DELETE FROM categories WHERE id = %s", (category_id,))

    # Товары

    # получаем список товаров с названием категории и фильтрами по поиску и категории
    def get_products(self, search="", category_id=None):
        sql = """
            SELECT p.id, p.sku, p.name, p.category_id, c.name AS category_name,
                   p.price, p.stock_quantity
            FROM products p
            JOIN categories c ON c.id = p.category_id
            WHERE 1=1
        """
        params = []
        if search.strip():
            sql += " AND (p.name ILIKE %s OR p.sku ILIKE %s)"
            pattern = f"{search.strip()}%"
            params.extend([pattern, pattern])
        if category_id is not None:
            sql += " AND p.category_id = %s"
            params.append(category_id)
        sql += " ORDER BY p.name"
        return self._fetchall(sql, params)

    # добавляем новый товар после проверки обязательных полей и неотрицательных значений
    def add_product(self, sku, name, category_id, price, stock_quantity):
        sku = sku.strip()
        name = name.strip()
        if not sku or not name:
            raise ValueError("Заполните артикул и наименование")
        if price < 0 or stock_quantity < 0:
            raise ValueError("Цена и остаток не могут быть отрицательными")
        self._execute(
            """
            INSERT INTO products (sku, name, category_id, price, stock_quantity)
            VALUES (%s, %s, %s, %s, %s)
            """,
            (sku, name, category_id, price, stock_quantity),
        )

    # обновляем данные существующего товара
    def update_product(self, product_id, sku, name, category_id, price, stock_quantity):
        sku = sku.strip()
        name = name.strip()
        if not sku or not name:
            raise ValueError("Заполните артикул и наименование")
        if price < 0 or stock_quantity < 0:
            raise ValueError("Цена и остаток не могут быть отрицательными")
        self._execute(
            """
            UPDATE products
            SET sku = %s, name = %s, category_id = %s, price = %s, stock_quantity = %s
            WHERE id = %s
            """,
            (sku, name, category_id, price, stock_quantity, product_id),
        )

    # удаляем товар, если он ещё не встречался в оформленных продажах
    def delete_product(self, product_id):
        row = self._fetchone("SELECT COUNT(*) AS cnt FROM sale_items WHERE product_id = %s", (product_id,))
        if row and row["cnt"] > 0:
            raise ValueError("Нельзя удалить товар: он уже есть в продажах")
        self._execute("DELETE FROM products WHERE id = %s", (product_id,))

    # Клиенты

    # получаем список клиентов с подсчётом количества их заказов и поиском по ФИО или телефону
    def get_clients(self, search=""):
        sql = """
            SELECT c.id, c.full_name, c.phone, c.discount_percent,
                   COUNT(s.id) AS orders_count
            FROM clients c
            LEFT JOIN sales s ON s.client_id = c.id
        """
        params = []
        if search.strip():
            sql += " WHERE c.full_name ILIKE %s OR c.phone ILIKE %s"
            pattern = f"{search.strip()}%"
            params.extend([pattern, pattern])
        sql += " GROUP BY c.id ORDER BY c.full_name"
        return self._fetchall(sql, params)

    # добавляем нового клиента в базу
    def add_client(self, full_name, phone, discount_percent=0):
        full_name = full_name.strip()
        phone = phone.strip()
        if not full_name or not phone:
            raise ValueError("Заполните ФИО и телефон клиента")
        self._execute(
            "INSERT INTO clients (full_name, phone, discount_percent) VALUES (%s, %s, %s)",
            (full_name, phone, discount_percent),
        )

    # обновляем данные и скидку выбранного клиента
    def update_client(self, client_id, full_name, phone, discount_percent):
        full_name = full_name.strip()
        phone = phone.strip()
        if not full_name or not phone:
            raise ValueError("Заполните ФИО и телефон клиента")
        self._execute(
            """
            UPDATE clients
            SET full_name = %s, phone = %s, discount_percent = %s
            WHERE id = %s
            """,
            (full_name, phone, discount_percent, client_id),
        )

    # удаляем клиента по идентификатору
    def delete_client(self, client_id):
        self._execute("DELETE FROM clients WHERE id = %s", (client_id,))

    # Продажи

    # оформляем продажу целиком: проверяем остатки, считаем скидку, пишем чек и списываем товар
    def create_sale(self, employee_id, client_id, items):
        # items — список кортежей (product_id, quantity)
        if not items:
            raise ValueError("Чек пуст")

        conn = self.connect()
        try:
            with conn.cursor(cursor_factory=RealDictCursor) as cur:
                subtotal = 0
                loaded_items = []

                # проверяем наличие нужного количества каждого товара на складе
                for product_id, qty in items:
                    if qty <= 0:
                        raise ValueError("Количество должно быть больше нуля")
                    cur.execute(
                        "SELECT id, name, price, stock_quantity FROM products WHERE id = %s",
                        (product_id,),
                    )
                    prod = cur.fetchone()
                    if not prod:
                        raise ValueError("Товар не найден")
                    if prod["stock_quantity"] < qty:
                        raise ValueError(f"Недостаточно товара «{prod['name']}» на складе")

                    line_sum = float(prod["price"]) * qty
                    subtotal += line_sum
                    loaded_items.append((product_id, qty, prod["price"]))

                # получаем персональную скидку клиента, если он указан
                discount = 0
                if client_id is not None:
                    cur.execute("SELECT discount_percent FROM clients WHERE id = %s", (client_id,))
                    client = cur.fetchone()
                    if client:
                        discount = float(client["discount_percent"])

                # рассчитываем итоговую сумму чека с учётом скидки
                total = round(subtotal * (1 - discount / 100), 2)

                # создаём запись продажи и получаем её id
                cur.execute(
                    """
                    INSERT INTO sales (client_id, employee_id, total_amount)
                    VALUES (%s, %s, %s)
                    RETURNING id
                    """,
                    (client_id, employee_id, total),
                )
                sale_id = cur.fetchone()["id"]

                # записываем позиции чека и уменьшаем остаток товаров
                for product_id, qty, price in loaded_items:
                    cur.execute(
                        """
                        INSERT INTO sale_items (sale_id, product_id, quantity, price_at_sale)
                        VALUES (%s, %s, %s, %s)
                        """,
                        (sale_id, product_id, qty, price),
                    )
                    cur.execute(
                        "UPDATE products SET stock_quantity = stock_quantity - %s WHERE id = %s",
                        (qty, product_id),
                    )

            conn.commit()
            return {"sale_id": sale_id, "total": total}
        except Exception:
            conn.rollback()
            raise

    # получаем историю проданных товаров с фильтрами по товару, категории, клиенту и дате
    # Получаем историю проданных товаров с фильтрами по товару, категории, клиенту и дате/периоду
    def get_sales_history(self, product_query="", category_id=None, client_query="", date_str=""):
        sql = """
            SELECT si.id, s.id AS sale_id, p.sku, p.name,
                   c.phone AS client_phone, c.full_name AS client_name,
                   cat.name AS category_name, si.price_at_sale, si.quantity,
                   s.sale_date
            FROM sale_items si
            JOIN sales s ON s.id = si.sale_id
            JOIN products p ON p.id = si.product_id
            JOIN categories cat ON cat.id = p.category_id
            LEFT JOIN clients c ON c.id = s.client_id
            WHERE 1=1
        """
        params = []
        if product_query.strip():
            sql += " AND (p.name ILIKE %s OR p.sku ILIKE %s)"
            pattern = f"{product_query.strip()}%"
            params.extend([pattern, pattern])
        if category_id is not None:
            sql += " AND p.category_id = %s"
            params.append(category_id)
        if client_query.strip():
            sql += " AND (c.full_name ILIKE %s OR c.phone ILIKE %s)"
            pattern = f"{client_query.strip()}%"
            params.extend([pattern, pattern])
        if date_str.strip():
            start_dt, end_dt = _parse_date_range(date_str)
            sql += " AND s.sale_date BETWEEN %s AND %s"
            params.extend([start_dt, end_dt])

        sql += " ORDER BY s.sale_date DESC, si.id"
        return self._fetchall(sql, params)