import sys
import os
import threading
import subprocess
from PyQt5.QtWidgets import QApplication, QMainWindow, QWidget, QVBoxLayout, QLabel
from PyQt5.QtCore import Qt, QUrl, QTimer
from PyQt5.QtWebEngineWidgets import QWebEngineView

class LyricsFinderApp(QMainWindow):
    def __init__(self):
        super().__init__()
        self.server_process = None
        self.initUI()

    def initUI(self):
        self.setWindowTitle('Lyrics Finder - Desktop App')
        self.setGeometry(100, 100, 1200, 800)

        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        layout = QVBoxLayout(central_widget)

        self.status_label = QLabel('Starting Django server...')
        layout.addWidget(self.status_label)

        self.web_view = QWebEngineView()
        layout.addWidget(self.web_view)

        # Start the Django server in a separate thread
        threading.Thread(target=self.start_django_server, daemon=True).start()

    def start_django_server(self):
        try:
            script_dir = os.path.dirname(os.path.abspath(__file__))

            # Use the Python interpreter from the virtual environment
            python_exec = os.path.join(script_dir, "lyrics_env", "Scripts", "python.exe")
            if not os.path.exists(python_exec):
                self.status_label.setText("Virtual environment Python not found.")
                return

            self.server_process = subprocess.Popen(
                [python_exec, 'manage.py', 'runserver'],
                cwd=script_dir,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True
            )

            for line in self.server_process.stdout:
                print(line, end='')

                if "Starting development server at" in line:
                    self.status_label.setText('Django server running on http://127.0.0.1:8000')
                    QTimer.singleShot(500, self.load_app)

        except Exception as e:
            self.status_label.setText(f'Error starting server: {e}')
            print(f"Error: {e}")

    def load_app(self):
        try:
            self.web_view.load(QUrl('http://127.0.0.1:8000'))
        except Exception as e:
            self.status_label.setText(f'Error loading app: {e}')
            print(f"Load Error: {e}")

    def closeEvent(self, event):
        if self.server_process:
            try:
                self.server_process.terminate()
                self.server_process.wait(timeout=3)
            except subprocess.TimeoutExpired:
                self.server_process.kill()
        event.accept()

if __name__ == '__main__':
    app = QApplication(sys.argv)
    window = LyricsFinderApp()
    window.show()
    sys.exit(app.exec_())
