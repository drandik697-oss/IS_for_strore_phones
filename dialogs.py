from PyQt6.QtWidgets import (
    QAbstractSpinBox,
    QComboBox,
    QDialog,
    QDoubleSpinBox,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QSpinBox,
    QTextEdit,
    QVBoxLayout,
)


# скрываем стрелки увеличения и уменьшения
def _no_arrows(spinbox):
    spinbox.setButtonSymbols(QAbstractSpinBox.ButtonSymbols.NoButtons)
    return spinbox


class CategoryDialog(QDialog):
    # окно создания или редактирования категории
    def __init__(self, parent=None, name="", description=""):
        super().__init__(parent)
        self.setWindowTitle("Категория")
        self.setMinimumWidth(360)

        layout = QVBoxLayout(self)
        form = QFormLayout()

        # поля ввода названия и описания категории
        self.name_edit = QLineEdit(name)
        self.desc_edit = QTextEdit(description)
        self.desc_edit.setMaximumHeight(90)

        form.addRow("Наименование*:", self.name_edit)
        form.addRow("Описание:", self.desc_edit)
        layout.addLayout(form)

        # кнопки сохранения и отмены
        btns = QHBoxLayout()
        save_btn = QPushButton("Сохранить")
        cancel_btn = QPushButton("Отмена")
        save_btn.clicked.connect(self._on_save)
        cancel_btn.clicked.connect(self.reject)
        btns.addStretch()
        btns.addWidget(save_btn)
        btns.addWidget(cancel_btn)
        layout.addLayout(btns)

    # проверяем, что название категории не пустое
    def _on_save(self):
        if not self.name_edit.text().strip():
            QMessageBox.warning(self, "Ошибка", "Введите наименование категории.")
            return
        self.accept()

    # возвращаем введённые название и описание категории
    def get_data(self):
        return self.name_edit.text().strip(), self.desc_edit.toPlainText().strip()


class ProductDialog(QDialog):
    # окно создания или редактирования товара
    def __init__(self, parent=None, categories=None, product=None):
        super().__init__(parent)
        self.setWindowTitle("Товар")
        self.setMinimumWidth(400)
        categories = categories or []

        layout = QVBoxLayout(self)
        form = QFormLayout()

        # поля артикула, наименования и выбора категории
        self.sku_edit = QLineEdit(product["sku"] if product else "")
        self.name_edit = QLineEdit(product["name"] if product else "")

        self.category_combo = QComboBox()
        for cat in categories:
            self.category_combo.addItem(cat["name"], cat["id"])
        if product:
            idx = self.category_combo.findData(product["category_id"])
            if idx >= 0:
                self.category_combo.setCurrentIndex(idx)

        # поля цены и остатка на складе
        self.price_spin = _no_arrows(QDoubleSpinBox())
        self.price_spin.setRange(0.0, 999999999.0)
        self.price_spin.setDecimals(2)
        if product:
            self.price_spin.setValue(float(product["price"]))

        self.stock_spin = _no_arrows(QSpinBox())
        self.stock_spin.setRange(0, 1000000)
        if product:
            self.stock_spin.setValue(int(product["stock_quantity"]))

        form.addRow("Артикул*:", self.sku_edit)
        form.addRow("Наименование*:", self.name_edit)
        form.addRow("Категория*:", self.category_combo)
        form.addRow("Цена (₽)*:", self.price_spin)
        form.addRow("Остаток (шт.)*:", self.stock_spin)
        layout.addLayout(form)

        # кнопки сохранения и отмены
        btns = QHBoxLayout()
        save_btn = QPushButton("Сохранить")
        cancel_btn = QPushButton("Отмена")
        save_btn.clicked.connect(self._on_save)
        cancel_btn.clicked.connect(self.reject)
        btns.addStretch()
        btns.addWidget(save_btn)
        btns.addWidget(cancel_btn)
        layout.addLayout(btns)

    # проверяем заполненность обязательных полей и наличие категории
    def _on_save(self):
        if not self.sku_edit.text().strip() or not self.name_edit.text().strip():
            QMessageBox.warning(self, "Ошибка", "Заполните артикул и наименование товара.")
            return
        if self.category_combo.currentData() is None:
            QMessageBox.warning(self, "Ошибка", "Сначала добавьте хотя бы одну категорию.")
            return
        self.accept()

    # возвращаем словарь с данными товара для сохранения в БД
    def get_data(self):
        return {
            "sku": self.sku_edit.text().strip(),
            "name": self.name_edit.text().strip(),
            "category_id": self.category_combo.currentData(),
            "price": self.price_spin.value(),
            "stock_quantity": self.stock_spin.value(),
        }


class ClientDialog(QDialog):
    # окно создания или редактирования клиента
    def __init__(self, parent=None, client=None, allow_discount_edit=True):
        super().__init__(parent)
        self.setWindowTitle("Клиент")
        self.setMinimumWidth(380)

        layout = QVBoxLayout(self)
        form = QFormLayout()

        # поле ФИО и поле телефона с маской нашего православного номера
        self.name_edit = QLineEdit(client["full_name"] if client else "")

        self.phone_edit = QLineEdit()
        self.phone_edit.setInputMask("+7 (999) 999-99-99")
        if client and client.get("phone"):
            digits = "".join(ch for ch in str(client["phone"]) if ch.isdigit())
            if digits.startswith("7") and len(digits) == 11:
                digits = digits[1:]
            self.phone_edit.setText(digits)

        self.discount_spin = _no_arrows(QDoubleSpinBox())
        self.discount_spin.setRange(0.0, 100.0)
        self.discount_spin.setDecimals(1)
        if client:
            self.discount_spin.setValue(float(client["discount_percent"]))
        self.discount_spin.setEnabled(allow_discount_edit)

        form.addRow("ФИО*:", self.name_edit)
        form.addRow("Телефон*:", self.phone_edit)
        form.addRow("Скидка (%):", self.discount_spin)
        layout.addLayout(form)

        # подсказка, если редактирование скидки запрещено
        if not allow_discount_edit:
            hint = QLabel("Изменять скидку может только администратор.")
            hint.setStyleSheet("color: #6b7280; font-size: 12px;")
            layout.addWidget(hint)

        # кнопки сохранения и отмены
        btns = QHBoxLayout()
        save_btn = QPushButton("Сохранить")
        cancel_btn = QPushButton("Отмена")
        save_btn.clicked.connect(self._on_save)
        cancel_btn.clicked.connect(self.reject)
        btns.addStretch()
        btns.addWidget(save_btn)
        btns.addWidget(cancel_btn)
        layout.addLayout(btns)

    # собираем телефон в формате +7XXXXXXXXXX при полной заполненности номера
    def _get_clean_phone(self):
        digits = "".join(ch for ch in self.phone_edit.text() if ch.isdigit())
        if len(digits) != 11:
            return None
        return "+7" + digits

    # проверяем ФИО и номер телефона перед сохранением
    def _on_save(self):
        if not self.name_edit.text().strip():
            QMessageBox.warning(self, "Ошибка", "Введите ФИО клиента.")
            return
        if self._get_clean_phone() is None:
            QMessageBox.warning(
                self,
                "Ошибка",
                "Введите корректный номер телефона в формате +7 (999) 999-99-99.",
            )
            return
        self.accept()

    # возвращаем словарь с данными клиента
    def get_data(self):
        return {
            "full_name": self.name_edit.text().strip(),
            "phone": self._get_clean_phone(),
            "discount_percent": self.discount_spin.value(),
        }


class AddToCartDialog(QDialog):
    # окно выбора товара и количества для добавления в чек
    def __init__(self, parent=None, products=None):
        super().__init__(parent)
        self.setWindowTitle("Добавить товар в чек")
        self.setMinimumWidth(440)
        self.products = products or []

        layout = QVBoxLayout(self)
        form = QFormLayout()

        # выпадающий список доступных товаров и поле количества
        self.product_combo = QComboBox()
        for prod in self.products:
            label = (
                f"{prod['name']} ({prod['sku']}) — {float(prod['price']):.2f} ₽ "
                f"[остаток: {prod['stock_quantity']}]"
            )
            self.product_combo.addItem(label, prod)

        self.qty_spin = _no_arrows(QSpinBox())
        self.qty_spin.setRange(1, 1000)
        self.qty_spin.setValue(1)

        form.addRow("Товар:", self.product_combo)
        form.addRow("Количество:", self.qty_spin)
        layout.addLayout(form)

        # ограничиваем максимальное количество выбранным товаром
        self.product_combo.currentIndexChanged.connect(self._update_max_qty)
        self._update_max_qty()

        # кнопки добавления и отмены
        btns = QHBoxLayout()
        add_btn = QPushButton("Добавить в чек")
        cancel_btn = QPushButton("Отмена")
        add_btn.clicked.connect(self._on_add)
        cancel_btn.clicked.connect(self.reject)
        btns.addStretch()
        btns.addWidget(add_btn)
        btns.addWidget(cancel_btn)
        layout.addLayout(btns)

    # обновляем верхнюю границу количества по остатку
    def _update_max_qty(self):
        prod = self.product_combo.currentData()
        if prod:
            max_stock = max(1, int(prod["stock_quantity"]))
            self.qty_spin.setMaximum(max_stock)

    # проверяем наличие товара и допустимость выбранного количества
    def _on_add(self):
        prod = self.product_combo.currentData()
        if not prod:
            QMessageBox.warning(self, "Ошибка", "Нет доступных товаров.")
            return
        if int(prod["stock_quantity"]) <= 0:
            QMessageBox.warning(self, "Ошибка", "Выбранного товара нет на складе.")
            return
        if self.qty_spin.value() > int(prod["stock_quantity"]):
            QMessageBox.warning(self, "Ошибка", "Количество превышает остаток на складе.")
            return
        self.accept()

    # возвращаем выбранный товар и количество штук
    def get_selected(self):
        prod = self.product_combo.currentData()
        return prod, self.qty_spin.value()