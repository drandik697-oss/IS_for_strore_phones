from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QComboBox,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QStackedWidget,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from dialogs import AddToCartDialog, CategoryDialog, ClientDialog, ProductDialog


class MainWindow(QMainWindow):
    # главное окно со вкладками каталога, заказа, клиентов, истории и категорий
    def __init__(self, db, user, on_logout):
        super().__init__()
        self.db = db
        self.user = user
        self.on_logout = on_logout
        self.is_admin = user.get("role") == "admin"

        # список позиций текущего чека и выбранный покупатель
        self.cart = []
        self.selected_client = None

        self.setWindowTitle("Информационная система — Магазин смартфонов и аксессуаров")
        self.resize(1280, 760)
        self.setMinimumSize(1280, 720)

        self._build_ui()
        self._apply_role_permissions()
        self.refresh_all()

    # собираем боковое меню навигации и стек рабочих вкладок
    def _build_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        root = QHBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # боковая панель перехода между разделами
        sidebar = QFrame()
        sidebar.setObjectName("Sidebar")
        sidebar.setFixedWidth(230)
        side_layout = QVBoxLayout(sidebar)
        side_layout.setContentsMargins(12, 16, 12, 16)
        side_layout.setSpacing(6)

        title_lbl = QLabel("Магазин смартфонов")
        title_lbl.setStyleSheet("font-size: 16px; font-weight: bold;")
        subtitle_lbl = QLabel("Управление магазином")
        subtitle_lbl.setStyleSheet("color: #6b7280; font-size: 12px;")
        side_layout.addWidget(title_lbl)
        side_layout.addWidget(subtitle_lbl)
        side_layout.addSpacing(14)

        self.nav_buttons = []
        tab_names = [
            "Каталог товаров",
            "Оформление заказа",
            "Клиенты",
            "История продаж",
            "Категории",
        ]
        for idx, name in enumerate(tab_names):
            btn = QPushButton(name)
            btn.setObjectName("NavBtn")
            btn.setCheckable(True)
            btn.clicked.connect(lambda checked, i=idx: self._switch_tab(i))
            side_layout.addWidget(btn)
            self.nav_buttons.append(btn)

        side_layout.addStretch()

        # отображаем ФИО и роль текущего пользователя
        role_text = "Администратор" if self.is_admin else "Сотрудник"
        user_lbl = QLabel(self.user.get("full_name", "Пользователь"))
        user_lbl.setStyleSheet("font-weight: bold;")
        user_lbl.setWordWrap(True)
        role_lbl = QLabel(f"Роль: {role_text}")
        role_lbl.setStyleSheet("color: #6b7280; font-size: 12px;")

        side_layout.addWidget(user_lbl)
        side_layout.addWidget(role_lbl)
        root.addWidget(sidebar)

        # основная область с переключаемыми вкладками
        self.stack = QStackedWidget()
        root.addWidget(self.stack)

        self.stack.addWidget(self._build_products_tab())
        self.stack.addWidget(self._build_order_tab())
        self.stack.addWidget(self._build_clients_tab())
        self.stack.addWidget(self._build_history_tab())
        self.stack.addWidget(self._build_categories_tab())

        self._switch_tab(0)

    # переключаем активную вкладку и обновляем состояние кнопок меню
    def _switch_tab(self, index):
        self.stack.setCurrentIndex(index)
        for i, btn in enumerate(self.nav_buttons):
            btn.setChecked(i == index)

    # ограничиваем доступные кнопки управления для роли сотрудника
    def _apply_role_permissions(self):
        for btn in (
            self.prod_add_btn,
            self.prod_edit_btn,
            self.prod_del_btn,
            self.cat_add_btn,
            self.cat_edit_btn,
            self.cat_del_btn,
            self.client_del_btn,
        ):
            btn.setEnabled(self.is_admin)

    # создаём настроенную таблицу для отображения записей
    def _make_table(self, headers):
        table = QTableWidget(0, len(headers))
        table.setHorizontalHeaderLabels(headers)
        table.setAlternatingRowColors(True)
        table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        table.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
        table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        table.verticalHeader().setVisible(False)
        table.horizontalHeader().setStretchLastSection(True)
        table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        return table

    # создаём нижнюю строку статуса с счётчиком, выбранной записью и кнопкой выхода
    def _make_footer(self, left_text, right_text, with_logout=True):
        layout = QHBoxLayout()
        left_lbl = QLabel(left_text)
        left_lbl.setStyleSheet("color: #4b5563;")
        right_lbl = QLabel(right_text)
        right_lbl.setStyleSheet("color: #4b5563;")

        layout.addWidget(left_lbl)
        layout.addStretch()
        layout.addWidget(right_lbl)

        if with_logout:
            logout_btn = QPushButton("Выход")
            logout_btn.clicked.connect(self.on_logout)
            layout.addSpacing(12)
            layout.addWidget(logout_btn)

        return layout, left_lbl, right_lbl

    # показываем окно ошибки
    def _show_error(self, message):
        QMessageBox.critical(self, "Ошибка", str(message))

    # показываем информационное сообщение
    def _show_info(self, message):
        QMessageBox.information(self, "Информация", str(message))

    # обновляем списки и таблицы во всех вкладках
    def refresh_all(self):
        self.load_category_combos()
        self.load_products()
        self.load_clients()
        self.load_sales_history()
        self.load_categories()
        self._render_cart()

    # заполняем выпадающие списки категорий с сохранением текущего выбора
    def load_category_combos(self):
        try:
            categories = self.db.get_category_options()
        except Exception as e:
            self._show_error(e)
            return

        for combo in (self.prod_cat_combo, self.hist_cat_combo):
            current_id = combo.currentData()
            combo.blockSignals(True)
            combo.clear()
            combo.addItem("Все категории", None)
            for cat in categories:
                combo.addItem(cat["name"], cat["id"])
            if current_id is not None:
                idx = combo.findData(current_id)
                if idx >= 0:
                    combo.setCurrentIndex(idx)
            combo.blockSignals(False)

    # Каталог товаров

    # формируем вкладку каталога товаров с фильтрами, кнопками и таблицей
    def _build_products_tab(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(12)

        title = QLabel("Каталог товаров")
        title.setStyleSheet("font-size: 22px; font-weight: bold;")
        subtitle = QLabel("Смартфоны, цены и остатки на складе")
        subtitle.setStyleSheet("color: #6b7280;")
        layout.addWidget(title)
        layout.addWidget(subtitle)

        # строка поиска и фильтрации по категории
        filter_row = QHBoxLayout()
        self.prod_search_edit = QLineEdit()
        self.prod_search_edit.setPlaceholderText("Поиск по названию или артикулу...")
        self.prod_search_edit.returnPressed.connect(self.load_products)

        self.prod_cat_combo = QComboBox()
        self.prod_cat_combo.setMinimumWidth(200)

        apply_btn = QPushButton("Применить")
        apply_btn.clicked.connect(self.load_products)

        filter_row.addWidget(self.prod_search_edit, stretch=1)
        filter_row.addWidget(QLabel("Категория:"))
        filter_row.addWidget(self.prod_cat_combo)
        filter_row.addWidget(apply_btn)
        layout.addLayout(filter_row)

        # панель действий с товарами и общий счётчик
        action_row = QHBoxLayout()
        self.prod_add_btn = QPushButton("Добавить")
        self.prod_edit_btn = QPushButton("Изменить")
        self.prod_del_btn = QPushButton("Удалить")
        self.prod_total_lbl = QLabel("Всего товаров: 0")
        self.prod_total_lbl.setStyleSheet("color: #4b5563;")

        self.prod_add_btn.clicked.connect(self._add_product)
        self.prod_edit_btn.clicked.connect(self._edit_product)
        self.prod_del_btn.clicked.connect(self._delete_product)

        action_row.addWidget(self.prod_add_btn)
        action_row.addWidget(self.prod_edit_btn)
        action_row.addWidget(self.prod_del_btn)
        action_row.addStretch()
        action_row.addWidget(self.prod_total_lbl)
        layout.addLayout(action_row)

        self.prod_table = self._make_table(
            ["Артикул", "Наименование", "Категория", "Цена", "Остаток"]
        )
        self.prod_table.itemSelectionChanged.connect(self._on_product_selected)
        layout.addWidget(self.prod_table)

        footer, self.prod_shown_lbl, self.prod_selected_lbl = self._make_footer(
            "Показано 0 из 0 товаров", "Выбран товар: —"
        )
        layout.addLayout(footer)
        return page

    # загружаем товары с учётом категории и фильтрации с первого символа
    def load_products(self):
        try:
            search = self.prod_search_edit.text().strip()
            cat_id = self.prod_cat_combo.currentData()
            all_rows = self.db.get_products(category_id=cat_id)
            total_all = len(self.db.get_products())
        except Exception as e:
            self._show_error(e)
            return

        if search:
            low = search.lower()
            rows = [
                r for r in all_rows
                if r["name"].lower().startswith(low) or r["sku"].lower().startswith(low)
            ]
        else:
            rows = all_rows

        self.prod_table.setRowCount(0)
        for row in rows:
            r = self.prod_table.rowCount()
            self.prod_table.insertRow(r)

            sku_item = QTableWidgetItem(row["sku"])
            sku_item.setData(Qt.ItemDataRole.UserRole, row)
            name_item = QTableWidgetItem(row["name"])
            cat_item = QTableWidgetItem(row["category_name"])
            price_item = QTableWidgetItem(f"{float(row['price']):.2f} ₽")
            stock_item = QTableWidgetItem(str(row["stock_quantity"]))

            self.prod_table.setItem(r, 0, sku_item)
            self.prod_table.setItem(r, 1, name_item)
            self.prod_table.setItem(r, 2, cat_item)
            self.prod_table.setItem(r, 3, price_item)
            self.prod_table.setItem(r, 4, stock_item)

        self.prod_total_lbl.setText(f"Всего товаров: {total_all}")
        self.prod_shown_lbl.setText(f"Показано {len(rows)} из {total_all} товаров")
        self._on_product_selected()

    # получаем данные выбранного в таблице товара
    def _get_selected_product(self):
        row = self.prod_table.currentRow()
        if row < 0:
            return None
        item = self.prod_table.item(row, 0)
        return item.data(Qt.ItemDataRole.UserRole) if item else None

    # обновляем подпись с названием выбранного товара
    def _on_product_selected(self):
        prod = self._get_selected_product()
        if prod:
            self.prod_selected_lbl.setText(f"Выбран товар: {prod['name']}")
        else:
            self.prod_selected_lbl.setText("Выбран товар: —")

    # открываем окно создания товара и сохраняем его в БД
    def _add_product(self):
        categories = self.db.get_category_options()
        dlg = ProductDialog(self, categories=categories)
        if dlg.exec():
            data = dlg.get_data()
            try:
                self.db.add_product(**data)
                self.load_products()
                self.load_categories()
            except Exception as e:
                self._show_error(e)

    # открываем окно редактирования выбранного товара и сохраняем изменения
    def _edit_product(self):
        prod = self._get_selected_product()
        if not prod:
            self._show_info("Выберите товар для редактирования.")
            return
        categories = self.db.get_category_options()
        dlg = ProductDialog(self, categories=categories, product=prod)
        if dlg.exec():
            data = dlg.get_data()
            try:
                self.db.update_product(prod["id"], **data)
                self.load_products()
                self.load_categories()
            except Exception as e:
                self._show_error(e)

    # удаляем выбранный товар
    def _delete_product(self):
        prod = self._get_selected_product()
        if not prod:
            self._show_info("Выберите товар для удаления.")
            return
        reply = QMessageBox.question(
            self,
            "Подтверждение",
            f"Удалить товар «{prod['name']}»?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if reply == QMessageBox.StandardButton.Yes:
            try:
                self.db.delete_product(prod["id"])
                self.load_products()
                self.load_categories()
            except Exception as e:
                self._show_error(e)

    # Оформление заказа

    # формируем вкладку оформления продажи с выбором клиента, корзиной и итогом
    def _build_order_tab(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(12)

        title = QLabel("Оформление заказа")
        title.setStyleSheet("font-size: 22px; font-weight: bold;")
        subtitle = QLabel("Выбор покупателя и формирование чека")
        subtitle.setStyleSheet("color: #6b7280;")
        layout.addWidget(title)
        layout.addWidget(subtitle)

        # поиск покупателя по телефону или ФИО
        client_row = QHBoxLayout()
        self.order_client_edit = QLineEdit()
        self.order_client_edit.setPlaceholderText("Покупатель — номер телефона / ФИО")
        self.order_client_edit.returnPressed.connect(self._find_client_for_order)

        find_btn = QPushButton("Найти")
        find_btn.clicked.connect(self._find_client_for_order)

        client_row.addWidget(self.order_client_edit, stretch=1)
        client_row.addWidget(find_btn)
        layout.addLayout(client_row)

        # информационный блок выбранного покупателя
        self.order_client_info_lbl = QLabel("Покупатель: не выбран (розничный чек без скидки)")
        self.order_client_info_lbl.setStyleSheet(
            "background-color: #161b26; color: #e6edf3; border: 1px solid #2d3545; border-radius: 4px; padding: 8px 10px;"
        )
        layout.addWidget(self.order_client_info_lbl)

        # кнопки управления позициями в чеке
        cart_btns = QHBoxLayout()
        add_item_btn = QPushButton("Добавить")
        del_item_btn = QPushButton("Удалить")
        self.cart_count_lbl = QLabel("Позиций в чеке: 0")
        self.cart_count_lbl.setStyleSheet("color: #4b5563;")

        add_item_btn.clicked.connect(self._add_to_cart)
        del_item_btn.clicked.connect(self._remove_from_cart)

        cart_btns.addWidget(add_item_btn)
        cart_btns.addWidget(del_item_btn)
        cart_btns.addStretch()
        cart_btns.addWidget(self.cart_count_lbl)
        layout.addLayout(cart_btns)

        self.cart_table = self._make_table(
            ["Артикул", "Наименование", "Цена", "Количество", "Сумма"]
        )
        self.cart_table.itemSelectionChanged.connect(self._on_cart_item_selected)
        layout.addWidget(self.cart_table)

        # нижняя панель с общим количеством, итоговой суммой и проведением продажи
        bottom_row = QHBoxLayout()
        left_box = QVBoxLayout()
        self.cart_total_qty_lbl = QLabel("Всего товаров: 0")
        self.cart_total_qty_lbl.setStyleSheet("color: #4b5563;")
        self.cart_grand_total_lbl = QLabel("ИТОГО К ОПЛАТЕ: 0.00 ₽")
        self.cart_grand_total_lbl.setStyleSheet("font-size: 20px; font-weight: bold;")
        left_box.addWidget(self.cart_total_qty_lbl)
        left_box.addWidget(self.cart_grand_total_lbl)

        right_box = QVBoxLayout()
        self.cart_selected_lbl = QLabel("Выбран товар: —")
        self.cart_selected_lbl.setStyleSheet("color: #4b5563;")
        self.cart_selected_lbl.setAlignment(Qt.AlignmentFlag.AlignRight)

        action_box = QHBoxLayout()
        checkout_btn = QPushButton("Провести продажу")
        checkout_btn.setObjectName("PrimaryBtn")
        checkout_btn.clicked.connect(self._complete_sale)

        logout_btn = QPushButton("Выход")
        logout_btn.clicked.connect(self.on_logout)

        action_box.addWidget(checkout_btn)
        action_box.addWidget(logout_btn)

        right_box.addWidget(self.cart_selected_lbl)
        right_box.addLayout(action_box)

        bottom_row.addLayout(left_box)
        bottom_row.addStretch()
        bottom_row.addLayout(right_box)
        layout.addLayout(bottom_row)
        return page

    # находим клиента для заказа и пересчитываем чек с учётом его скидки
    def _find_client_for_order(self):
        query = self.order_client_edit.text().strip()
        if not query:
            self._show_info("Введите номер телефона или ФИО клиента.")
            return
        try:
            clients = self.db.get_clients(query)
        except Exception as e:
            self._show_error(e)
            return

        if not clients:
            self._show_info("Клиент не найден.")
            return

        client = clients[0]
        self.selected_client = client
        self.order_client_info_lbl.setText(
            f"Покупатель: {client['full_name']} | Тел.: {client['phone']} | "
            f"Скидка: {float(client['discount_percent']):.1f}%"
        )
        self._render_cart()

    # сбрасываем выбранного клиента и очищаем поле поиска покупателя
    def _clear_client_for_order(self):
        self.selected_client = None
        self.order_client_edit.clear()
        self.order_client_info_lbl.setText("Покупатель: не выбран (розничный чек без скидки)")
        self._render_cart()

    # добавляем товар в корзину или увеличиваем количество существующей позиции
    def _add_to_cart(self):
        try:
            products = self.db.get_products()
        except Exception as e:
            self._show_error(e)
            return

        in_stock = [p for p in products if int(p["stock_quantity"]) > 0]
        if not in_stock:
            self._show_info("На складе нет товаров в наличии.")
            return

        dlg = AddToCartDialog(self, products=in_stock)
        if dlg.exec():
            prod, qty = dlg.get_selected()
            for item in self.cart:
                if item["product"]["id"] == prod["id"]:
                    new_qty = item["quantity"] + qty
                    if new_qty > int(prod["stock_quantity"]):
                        self._show_info("Суммарное количество в чеке превышает остаток на складе.")
                        return
                    item["quantity"] = new_qty
                    self._render_cart()
                    return

            self.cart.append({"product": prod, "quantity": qty})
            self._render_cart()

    # удаляем выбранную позицию из корзины
    def _remove_from_cart(self):
        row = self.cart_table.currentRow()
        if row < 0 or row >= len(self.cart):
            self._show_info("Выберите позицию в чеке для удаления.")
            return
        self.cart.pop(row)
        self._render_cart()

    # обновляем подпись выбранной позиции в корзине
    def _on_cart_item_selected(self):
        row = self.cart_table.currentRow()
        if 0 <= row < len(self.cart):
            self.cart_selected_lbl.setText(f"Выбран товар: {self.cart[row]['product']['name']}")
        else:
            self.cart_selected_lbl.setText("Выбран товар: —")

    # перерисовываем таблицу чека и пересчитываем суммы и скидку
    def _render_cart(self):
        self.cart_table.setRowCount(0)
        subtotal = 0.0
        total_qty = 0

        for entry in self.cart:
            prod = entry["product"]
            qty = entry["quantity"]
            price = float(prod["price"])
            line_sum = price * qty
            subtotal += line_sum
            total_qty += qty

            r = self.cart_table.rowCount()
            self.cart_table.insertRow(r)
            self.cart_table.setItem(r, 0, QTableWidgetItem(prod["sku"]))
            self.cart_table.setItem(r, 1, QTableWidgetItem(prod["name"]))
            self.cart_table.setItem(r, 2, QTableWidgetItem(f"{price:.2f} ₽"))
            self.cart_table.setItem(r, 3, QTableWidgetItem(str(qty)))
            self.cart_table.setItem(r, 4, QTableWidgetItem(f"{line_sum:.2f} ₽"))

        discount = float(self.selected_client["discount_percent"]) if self.selected_client else 0.0
        grand_total = round(subtotal * (1 - discount / 100.0), 2)

        self.cart_count_lbl.setText(f"Позиций в чеке: {len(self.cart)}")
        self.cart_total_qty_lbl.setText(f"Всего товаров: {total_qty}")
        self.cart_grand_total_lbl.setText(f"ИТОГО К ОПЛАТЕ: {grand_total:.2f} ₽")
        self._on_cart_item_selected()

    # проверяем условия, проводим продажу в БД и обновляем связанные таблицы
    def _complete_sale(self):
        if not self.selected_client:
            self._show_info("Сначала найдите и выберите клиента для оформления продажи.")
            return

        if not self.cart:
            self._show_info("Чек пуст. Добавьте хотя бы один товар.")
            return

        client_id = self.selected_client["id"] if self.selected_client else None
        items = [(entry["product"]["id"], entry["quantity"]) for entry in self.cart]

        try:
            result = self.db.create_sale(
                employee_id=self.user["id"],
                client_id=client_id,
                items=items,
            )
        except Exception as e:
            self._show_error(e)
            return

        self._show_info(
            f"Продажа №{result['sale_id']} успешно проведена.\n"
            f"Итого к оплате: {result['total']:.2f} ₽"
        )
        self.cart.clear()
        self._clear_client_for_order()
        self.load_products()
        self.load_clients()
        self.load_sales_history()
        self._render_cart()

    # Клиенты

    # формируем вкладку управления клиентами
    def _build_clients_tab(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(12)

        title = QLabel("Клиенты")
        title.setStyleSheet("font-size: 22px; font-weight: bold;")
        subtitle = QLabel("Поиск и управление данными покупателей")
        subtitle.setStyleSheet("color: #6b7280;")
        layout.addWidget(title)
        layout.addWidget(subtitle)

        # строка поиска клиента
        search_row = QHBoxLayout()
        self.client_search_edit = QLineEdit()
        self.client_search_edit.setPlaceholderText("Введите ФИО или номер телефона")
        self.client_search_edit.returnPressed.connect(self.load_clients)

        find_btn = QPushButton("Найти")
        find_btn.clicked.connect(self.load_clients)

        search_row.addWidget(self.client_search_edit, stretch=1)
        search_row.addWidget(find_btn)
        layout.addLayout(search_row)

        # панель кнопок работы с клиентами
        action_row = QHBoxLayout()
        add_btn = QPushButton("Добавить")
        edit_btn = QPushButton("Редактировать")
        self.client_del_btn = QPushButton("Удалить")
        self.client_list_count_lbl = QLabel("Клиентов в списке: 0")
        self.client_list_count_lbl.setStyleSheet("color: #4b5563;")

        add_btn.clicked.connect(self._add_client)
        edit_btn.clicked.connect(self._edit_client)
        self.client_del_btn.clicked.connect(self._delete_client)

        action_row.addWidget(add_btn)
        action_row.addWidget(edit_btn)
        action_row.addWidget(self.client_del_btn)
        action_row.addStretch()
        action_row.addWidget(self.client_list_count_lbl)
        layout.addLayout(action_row)

        self.clients_table = self._make_table(
            ["ФИО", "Телефон", "Скидка %", "Всего заказов"]
        )
        self.clients_table.itemSelectionChanged.connect(self._on_client_selected)
        layout.addWidget(self.clients_table)

        footer, self.clients_total_lbl, self.client_selected_lbl = self._make_footer(
            "Всего клиентов: 0", "Выбран клиент: —"
        )
        layout.addLayout(footer)
        return page

    # загружаем список клиентов в таблицу
    def load_clients(self):
        try:
            rows = self.db.get_clients(self.client_search_edit.text())
            total_all = len(self.db.get_clients())
        except Exception as e:
            self._show_error(e)
            return

        self.clients_table.setRowCount(0)
        for row in rows:
            r = self.clients_table.rowCount()
            self.clients_table.insertRow(r)

            fio_item = QTableWidgetItem(row["full_name"])
            fio_item.setData(Qt.ItemDataRole.UserRole, row)

            self.clients_table.setItem(r, 0, fio_item)
            self.clients_table.setItem(r, 1, QTableWidgetItem(row["phone"]))
            self.clients_table.setItem(r, 2, QTableWidgetItem(f"{float(row['discount_percent']):.1f}%"))
            self.clients_table.setItem(r, 3, QTableWidgetItem(str(row["orders_count"])))

        self.client_list_count_lbl.setText(f"Клиентов в списке: {len(rows)}")
        self.clients_total_lbl.setText(f"Всего клиентов: {total_all}")
        self._on_client_selected()

    # получаем выбранного в таблице клиента
    def _get_selected_client(self):
        row = self.clients_table.currentRow()
        if row < 0:
            return None
        item = self.clients_table.item(row, 0)
        return item.data(Qt.ItemDataRole.UserRole) if item else None

    # обновляем подпись выбранного клиента
    def _on_client_selected(self):
        client = self._get_selected_client()
        if client:
            self.client_selected_lbl.setText(f"Выбран клиент: {client['full_name']}")
        else:
            self.client_selected_lbl.setText("Выбран клиент: —")

    # открываем окно добавления клиента и сохраняем запись
    def _add_client(self):
        dlg = ClientDialog(self, allow_discount_edit=self.is_admin)
        if dlg.exec():
            try:
                self.db.add_client(**dlg.get_data())
                self.load_clients()
            except Exception as e:
                self._show_error(e)

    # открываем окно редактирования выбранного клиента
    def _edit_client(self):
        client = self._get_selected_client()
        if not client:
            self._show_info("Выберите клиента для редактирования.")
            return
        dlg = ClientDialog(self, client=client, allow_discount_edit=self.is_admin)
        if dlg.exec():
            try:
                self.db.update_client(client["id"], **dlg.get_data())
                self.load_clients()
            except Exception as e:
                self._show_error(e)

    # удаляем выбранного клиента
    def _delete_client(self):
        client = self._get_selected_client()
        if not client:
            self._show_info("Выберите клиента для удаления.")
            return
        reply = QMessageBox.question(
            self,
            "Подтверждение",
            f"Удалить клиента «{client['full_name']}»?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if reply == QMessageBox.StandardButton.Yes:
            try:
                self.db.delete_client(client["id"])
                if self.selected_client and self.selected_client["id"] == client["id"]:
                    self._clear_client_for_order()
                self.load_clients()
            except Exception as e:
                self._show_error(e)

    # 4. История продаж

    # формируем вкладку истории продаж с фильтрами по товару, категории, клиенту и дате
    def _build_history_tab(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(12)

        title = QLabel("История продаж")
        title.setStyleSheet("font-size: 22px; font-weight: bold;")
        subtitle = QLabel("Проданные товары, клиенты, совершившие покупки и суммы заказов")
        subtitle.setStyleSheet("color: #6b7280;")
        layout.addWidget(title)
        layout.addWidget(subtitle)

        # верхний ряд фильтров по названию товара и категории
        top_filters = QHBoxLayout()
        self.hist_prod_edit = QLineEdit()
        self.hist_prod_edit.setPlaceholderText("Поиск по названию товара")

        self.hist_cat_combo = QComboBox()
        self.hist_cat_combo.setMinimumWidth(190)

        apply_btn = QPushButton("Применить")
        apply_btn.clicked.connect(self.load_sales_history)

        top_filters.addWidget(self.hist_prod_edit, stretch=1)
        top_filters.addWidget(QLabel("Категория:"))
        top_filters.addWidget(self.hist_cat_combo)
        top_filters.addWidget(apply_btn)
        layout.addLayout(top_filters)

        # нижний ряд фильтров по покупателю и дате продажи
        bottom_filters = QHBoxLayout()
        self.hist_client_edit = QLineEdit()
        self.hist_client_edit.setPlaceholderText("Покупатель - номер телефона / ФИО")

        self.hist_date_edit = QLineEdit()
        self.hist_date_edit.setPlaceholderText("Дата или период (ДД.ММ.ГГГГ - ДД.ММ.ГГГГ)")
        self.hist_date_edit.setMinimumWidth(250)
        self.hist_date_edit.returnPressed.connect(self.load_sales_history)

        bottom_filters.addWidget(self.hist_client_edit, stretch=1)
        bottom_filters.addWidget(self.hist_date_edit)
        layout.addLayout(bottom_filters)

        self.history_table = self._make_table(
            ["Артикул", "Наименование", "Номер клиента", "Категория", "Цена", "Количество", "Дата"]
        )
        self.history_table.itemSelectionChanged.connect(self._on_history_selected)
        layout.addWidget(self.history_table)

        footer, self.hist_shown_lbl, self.hist_selected_lbl = self._make_footer(
            "Показано 0 из 0 товаров", "Выбран товар: —"
        )
        layout.addLayout(footer)
        return page

    # загружаем историю продаж в таблицу с учётом активных фильтров
    def load_sales_history(self):
        try:
            rows = self.db.get_sales_history(
                product_query=self.hist_prod_edit.text(),
                category_id=self.hist_cat_combo.currentData(),
                client_query=self.hist_client_edit.text(),
                date_str=self.hist_date_edit.text(),
            )
            total_all = len(self.db.get_sales_history())
        except Exception as e:
            self._show_error(e)
            return

        self.history_table.setRowCount(0)
        for row in rows:
            r = self.history_table.rowCount()
            self.history_table.insertRow(r)

            sku_item = QTableWidgetItem(row["sku"])
            sku_item.setData(Qt.ItemDataRole.UserRole, row)

            sale_dt = row["sale_date"]
            date_text = sale_dt.strftime("%d.%m.%Y %H:%M") if hasattr(sale_dt, "strftime") else str(sale_dt)

            self.history_table.setItem(r, 0, sku_item)
            self.history_table.setItem(r, 1, QTableWidgetItem(row["name"]))
            self.history_table.setItem(r, 2, QTableWidgetItem(row["client_phone"] or "—"))
            self.history_table.setItem(r, 3, QTableWidgetItem(row["category_name"]))
            self.history_table.setItem(r, 4, QTableWidgetItem(f"{float(row['price_at_sale']):.2f} ₽"))
            self.history_table.setItem(r, 5, QTableWidgetItem(str(row["quantity"])))
            self.history_table.setItem(r, 6, QTableWidgetItem(date_text))

        self.hist_shown_lbl.setText(f"Показано {len(rows)} из {total_all} товаров")
        self._on_history_selected()

    # обновляем подпись выбранной позиции из истории продаж
    def _on_history_selected(self):
        row = self.history_table.currentRow()
        if row < 0:
            self.hist_selected_lbl.setText("Выбран товар: —")
            return
        item = self.history_table.item(row, 0)
        data = item.data(Qt.ItemDataRole.UserRole) if item else None
        self.hist_selected_lbl.setText(f"Выбран товар: {data['name']}" if data else "Выбран товар: —")

    # Категории

    # формируем вкладку управления категориями товаров
    def _build_categories_tab(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(12)

        title = QLabel("Категории")
        title.setStyleSheet("font-size: 22px; font-weight: bold;")
        subtitle = QLabel("Управление категориями")
        subtitle.setStyleSheet("color: #6b7280;")
        layout.addWidget(title)
        layout.addWidget(subtitle)

        # строка поиска категории по названию
        search_row = QHBoxLayout()
        self.cat_search_edit = QLineEdit()
        self.cat_search_edit.setPlaceholderText("Введите название категории")
        self.cat_search_edit.returnPressed.connect(self.load_categories)

        apply_btn = QPushButton("Применить")
        apply_btn.clicked.connect(self.load_categories)

        search_row.addWidget(self.cat_search_edit, stretch=1)
        search_row.addWidget(apply_btn)
        layout.addLayout(search_row)

        # панель кнопок добавления, редактирования и удаления категорий
        action_row = QHBoxLayout()
        self.cat_add_btn = QPushButton("Добавить")
        self.cat_edit_btn = QPushButton("Изменить")
        self.cat_del_btn = QPushButton("Удалить")
        self.cat_total_top_lbl = QLabel("Всего категорий: 0")
        self.cat_total_top_lbl.setStyleSheet("color: #4b5563;")

        self.cat_add_btn.clicked.connect(self._add_category)
        self.cat_edit_btn.clicked.connect(self._edit_category)
        self.cat_del_btn.clicked.connect(self._delete_category)

        action_row.addWidget(self.cat_add_btn)
        action_row.addWidget(self.cat_edit_btn)
        action_row.addWidget(self.cat_del_btn)
        action_row.addStretch()
        action_row.addWidget(self.cat_total_top_lbl)
        layout.addLayout(action_row)

        self.categories_table = self._make_table(
            ["Наименование", "Описание", "Количество товаров"]
        )
        self.categories_table.itemSelectionChanged.connect(self._on_category_selected)
        layout.addWidget(self.categories_table)

        footer, self.cat_shown_lbl, self.cat_selected_lbl = self._make_footer(
            "Показано 0 из 0 категорий", "Выбрана категория: —"
        )
        layout.addLayout(footer)
        return page

    # загружаем список категорий в таблицу
    def load_categories(self):
        try:
            rows = self.db.get_categories(self.cat_search_edit.text())
            total_all = len(self.db.get_categories())
        except Exception as e:
            self._show_error(e)
            return

        self.categories_table.setRowCount(0)
        for row in rows:
            r = self.categories_table.rowCount()
            self.categories_table.insertRow(r)

            name_item = QTableWidgetItem(row["name"])
            name_item.setData(Qt.ItemDataRole.UserRole, row)

            self.categories_table.setItem(r, 0, name_item)
            self.categories_table.setItem(r, 1, QTableWidgetItem(row["description"] or ""))
            self.categories_table.setItem(r, 2, QTableWidgetItem(str(row["product_count"])))

        self.cat_total_top_lbl.setText(f"Всего категорий: {total_all}")
        self.cat_shown_lbl.setText(f"Показано {len(rows)} из {total_all} категорий")
        self._on_category_selected()

    # получаем выбранную в таблице категорию
    def _get_selected_category(self):
        row = self.categories_table.currentRow()
        if row < 0:
            return None
        item = self.categories_table.item(row, 0)
        return item.data(Qt.ItemDataRole.UserRole) if item else None

    # обновляем подпись выбранной категории
    def _on_category_selected(self):
        cat = self._get_selected_category()
        if cat:
            self.cat_selected_lbl.setText(f"Выбрана категория: {cat['name']}")
        else:
            self.cat_selected_lbl.setText("Выбрана категория: —")

    # открываем окно создания категории и обновляем списки
    def _add_category(self):
        dlg = CategoryDialog(self)
        if dlg.exec():
            name, desc = dlg.get_data()
            try:
                self.db.add_category(name, desc)
                self.load_categories()
                self.load_category_combos()
            except Exception as e:
                self._show_error(e)

    # открываем окно редактирования выбранной категории и обновляем связанные списки
    def _edit_category(self):
        cat = self._get_selected_category()
        if not cat:
            self._show_info("Выберите категорию для редактирования.")
            return
        dlg = CategoryDialog(self, name=cat["name"], description=cat["description"] or "")
        if dlg.exec():
            name, desc = dlg.get_data()
            try:
                self.db.update_category(cat["id"], name, desc)
                self.load_categories()
                self.load_category_combos()
                self.load_products()
            except Exception as e:
                self._show_error(e)

    # удаляем выбранную категорию
    def _delete_category(self):
        cat = self._get_selected_category()
        if not cat:
            self._show_info("Выберите категорию для удаления.")
            return
        reply = QMessageBox.question(
            self,
            "Подтверждение",
            f"Удалить категорию «{cat['name']}»?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if reply == QMessageBox.StandardButton.Yes:
            try:
                self.db.delete_category(cat["id"])
                self.load_categories()
                self.load_category_combos()
            except Exception as e:
                self._show_error(e)