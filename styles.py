APP_STYLE = """
QMainWindow, QDialog {
    background-color: #12161f;
    color: #e6edf3;
    font-family: "Segoe UI", Arial, sans-serif;
    font-size: 13px;
}

QWidget {
    color: #e6edf3;
}

QLabel {
    color: #e6edf3;
}

QLabel#SectionTitle {
    font-size: 16px;
    font-weight: bold;
    color: #f0f6fc;
}

QLabel#MutedLabel {
    color: #8b949e;
    font-size: 12px;
}

QFrame#Card {
    background-color: #1b212e;
    border: 1px solid #2d3545;
    border-radius: 6px;
}

QLineEdit, QComboBox, QSpinBox, QDoubleSpinBox, QTextEdit {
    background-color: #0d1117;
    color: #e6edf3;
    border: 1px solid #30363d;
    border-radius: 4px;
    padding: 5px 8px;
    min-height: 22px;
    selection-background-color: #2563eb;
    selection-color: #ffffff;
}

QLineEdit:focus, QComboBox:focus, QSpinBox:focus, QDoubleSpinBox:focus, QTextEdit:focus {
    border: 1px solid #3b82f6;
}

QLineEdit:disabled, QComboBox:disabled, QSpinBox:disabled, QDoubleSpinBox:disabled {
    background-color: #161b22;
    color: #6e7681;
}

QComboBox QAbstractItemView {
    background-color: #1b212e;
    color: #e6edf3;
    border: 1px solid #30363d;
    selection-background-color: #2563eb;
    selection-color: #ffffff;
}

QPushButton {
    background-color: #21262d;
    color: #e6edf3;
    border: 1px solid #363b42;
    border-radius: 4px;
    padding: 6px 12px;
    font-weight: 500;
}

QPushButton:hover {
    background-color: #30363d;
    border-color: #484f58;
}

QPushButton:pressed {
    background-color: #161b22;
}

QPushButton:disabled {
    background-color: #161b22;
    color: #484f58;
    border-color: #21262d;
}

QPushButton#PrimaryBtn {
    background-color: #2563eb;
    color: #ffffff;
    border: 1px solid #1d4ed8;
    font-weight: bold;
}

QPushButton#PrimaryBtn:hover {
    background-color: #1d4ed8;
}

QPushButton#DangerBtn {
    background-color: #2c1519;
    color: #f87171;
    border: 1px solid #7f1d1d;
}

QPushButton#DangerBtn:hover {
    background-color: #451a1f;
}

QPushButton#DangerBtn:disabled {
    background-color: #161b22;
    color: #484f58;
    border-color: #21262d;
}

QTabWidget::pane {
    border: 1px solid #2d3545;
    background-color: #12161f;
    top: -1px;
}

QTabBar::tab {
    background-color: #1b212e;
    color: #8b949e;
    border: 1px solid #2d3545;
    padding: 7px 14px;
    margin-right: 2px;
    border-top-left-radius: 4px;
    border-top-right-radius: 4px;
}

QTabBar::tab:selected {
    background-color: #2563eb;
    color: #ffffff;
    border-color: #2563eb;
    font-weight: bold;
}

QTabBar::tab:hover:!selected {
    background-color: #262e3f;
    color: #e6edf3;
}

QTableWidget {
    background-color: #1b212e;
    alternate-background-color: #161b26;
    color: #e6edf3;
    border: 1px solid #2d3545;
    gridline-color: #262e3f;
    selection-background-color: #1e3a8a;
    selection-color: #ffffff;
}

QTableWidget::item {
    padding: 4px 6px;
}

QHeaderView::section {
    background-color: #0d1117;
    color: #c9d1d9;
    font-weight: bold;
    border: none;
    border-bottom: 1px solid #2d3545;
    border-right: 1px solid #2d3545;
    padding: 6px 8px;
}

QTableCornerButton::section {
    background-color: #0d1117;
    border: none;
    border-bottom: 1px solid #2d3545;
    border-right: 1px solid #2d3545;
}

QMessageBox {
    background-color: #1b212e;
    color: #e6edf3;
}
"""