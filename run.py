import sys
from PyQt6.QtWidgets import QApplication
from src.ui.AppWindow import AppWindow

app = QApplication(sys.argv)
window = AppWindow()
window.show()
result = app.exec()

if result != 0:
    print("Application exited on return code other than 0!")
    sys.exit(0)