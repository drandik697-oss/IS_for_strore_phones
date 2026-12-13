import sys

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QApplication,
    QDialog,
    QFrame,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
)

from db import Database
from main_window import MainWindow
from styles import APP_STYLE


class LoginDialog(QDialog):
    # окно входа
    def __init__(self, db):
        super().__init__()
        self.db = db
        self.user = None

        self.setWindowTitle("Вход в систему")
        self.setMinimumSize(460, 340)

        outer = QVBoxLayout(self)
        outer.setAlignment(Qt.AlignmentFlag.AlignCenter)

        card = QFrame()
        card.setFixedWidth(340)
        card.setStyleSheet(
            "QFrame#LoginCard { background-color: #1b212e; border: 1px solid #2d3545; border-radius: 8px; }"
        )
        card.setObjectName("LoginCard")
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(24, 24, 24, 24)
        card_layout.setSpacing(10)

        title = QLabel("Вход в систему")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet("font-size: 20px; font-weight: bold;")

        # поля ввода логина и пароля
        self.login_edit = QLineEdit()
        self.login_edit.setPlaceholderText("Введите логин")

        self.password_edit = QLineEdit()
        self.password_edit.setPlaceholderText("Введите пароль")
        self.password_edit.setEchoMode(QLineEdit.EchoMode.Password)
        self.password_edit.returnPressed.connect(self._try_login)

        # кнопка запуска проверки учётных данных
        login_btn = QPushButton("Войти")
        login_btn.setStyleSheet(
            "background-color: #2563eb; color: #ffffff; font-weight: bold; padding: 7px 14px; border-radius: 5px; border: none;"
        )
        login_btn.clicked.connect(self._try_login)

        card_layout.addWidget(title)
        card_layout.addSpacing(6)
        card_layout.addWidget(QLabel("Логин"))
        card_layout.addWidget(self.login_edit)
        card_layout.addWidget(QLabel("Пароль"))
        card_layout.addWidget(self.password_edit)
        card_layout.addSpacing(8)
        card_layout.addWidget(login_btn)

        outer.addWidget(card)

    # проверяем логин и пароль через базу данных и открываем сессию при успехе
    def _try_login(self):
        login = self.login_edit.text().strip()
        password = self.password_edit.text()

        try:
            user = self.db.authenticate(login, password)
        except Exception:
            QMessageBox.critical(
                self,
                "Ошибка подключения",
                "Не удалось подключиться к базе данных. Проверьте, запущен ли PostgreSQL и верны ли данные подключения.",
            )
            return

        if not user:
            QMessageBox.warning(self, "Вход не выполнен", "Неверный логин или пароль.")
            return

        self.user = user
        self.accept()


# точка входа: запускаем приложение, окно авторизации и главное окно
def main():
    app = QApplication(sys.argv)
    app.setStyleSheet(APP_STYLE)

    db = Database(
        host="localhost",
        port=5432,
        dbname="phone_store",
        user="postgres",
        password="1234",
    )

    main_win = None

    # показываем окно входа и при успешной авторизации открываем главное окно
    def open_login():
        nonlocal main_win
        if main_win is not None:
            main_win.close()
            main_win = None

        login_dlg = LoginDialog(db)
        if login_dlg.exec() == QDialog.DialogCode.Accepted and login_dlg.user:
            main_win = MainWindow(db, login_dlg.user, on_logout=open_login)
            main_win.show()
        else:
            db.close()
            app.quit()
            sys.exit(0)

    open_login()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()