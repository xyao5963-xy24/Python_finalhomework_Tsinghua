from PyQt6.QtWidgets import QApplication
import sys
from views.main_window import MainWindow
from pathlib import Path

def main():
    app = QApplication(sys.argv)

    # 可以通过修改 styles.qss 文件来定制应用的样式
    styles_path = Path(__file__).resolve().parent / "resources" / "styles.qss"
    if styles_path.exists():
        try:
            with open(styles_path, "r", encoding="utf-8") as f:
                app.setStyleSheet(f.read())
        except Exception as e:
            pass

    window = MainWindow()
    window.show()
    sys.exit(app.exec())

if __name__ == "__main__":
    main()