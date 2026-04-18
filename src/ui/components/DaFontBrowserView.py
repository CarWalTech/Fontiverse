import os
import json
import zipfile
import requests
from PyQt6.QtWidgets import *
from PyQt6.QtCore import *
from PyQt6.QtGui import *

from ...paths import ROOT_DIR

FONT_EXTENSIONS = {'.ttf', '.otf', '.ttc', '.otc'}


class DownloadWorker(QThread):
    succeeded = pyqtSignal(list)  # emits list of extracted font file paths
    failed = pyqtSignal(str)      # emits error message

    def __init__(self, url: str, font_key: str, dest_dir: str):
        super().__init__()
        self.url = url
        self.font_key = font_key
        self.dest_dir = dest_dir

    def run(self):
        try:
            zip_path = os.path.join(self.dest_dir, f"{self.font_key}.zip")
            response = requests.get(self.url, stream=True, headers={"User-Agent": "Mozilla/5.0"})
            response.raise_for_status()
            with open(zip_path, 'wb') as f:
                for chunk in response.iter_content(chunk_size=8192):
                    f.write(chunk)

            extract_dir = os.path.join(self.dest_dir, self.font_key)
            os.makedirs(extract_dir, exist_ok=True)
            with zipfile.ZipFile(zip_path, 'r') as zf:
                zf.extractall(extract_dir)
            os.remove(zip_path)

            font_files = [
                os.path.join(extract_dir, f)
                for f in os.listdir(extract_dir)
                if os.path.splitext(f)[1].lower() in FONT_EXTENSIONS
            ]
            self.succeeded.emit(font_files)
        except Exception as e:
            self.failed.emit(str(e))


class DaFontBrowserView(QWidget):

    font_downloaded = pyqtSignal()  # emitted after a font is extracted

    def __init__(self, parent=None):
        super().__init__(parent)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(6)
        self.setLayout(layout)

        # --- Filter bar ---
        filter_bar = QHBoxLayout()
        self.search_box = QLineEdit()
        self.search_box.setPlaceholderText("Search by name or creator...")
        self.category_combo = QComboBox()
        self.category_combo.addItem("All Categories")
        self.theme_combo = QComboBox()
        self.theme_combo.addItem("All Themes")
        self.refresh_btn = QPushButton("Refresh Cache")

        filter_bar.addWidget(self.search_box, 2)
        filter_bar.addWidget(self.category_combo, 1)
        filter_bar.addWidget(self.theme_combo, 1)
        filter_bar.addWidget(self.refresh_btn)
        layout.addLayout(filter_bar)

        # --- Splitter: table | detail ---
        splitter = QSplitter(Qt.Orientation.Horizontal)

        self.table = QTableWidget()
        self.table.setColumnCount(4)
        self.table.setHorizontalHeaderLabels(["Name", "Creator", "Category", "Theme"])
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.table.verticalHeader().setVisible(False)
        self.table.setSortingEnabled(True)
        splitter.addWidget(self.table)

        detail_widget = QWidget()
        detail_widget.setMinimumWidth(180)
        detail_layout = QVBoxLayout(detail_widget)
        detail_layout.setContentsMargins(12, 12, 12, 12)
        detail_layout.setSpacing(8)

        self.detail_name = QLabel()
        self.detail_name.setWordWrap(True)
        name_font = self.detail_name.font()
        name_font.setPointSize(14)
        name_font.setBold(True)
        self.detail_name.setFont(name_font)

        self.detail_creator = QLabel()
        self.detail_category = QLabel()
        self.detail_theme = QLabel()
        self.detail_status = QLabel()
        self.detail_status.setWordWrap(True)

        self.download_btn = QPushButton("Download")
        self.download_btn.setEnabled(False)

        detail_layout.addWidget(self.detail_name)
        detail_layout.addWidget(self.detail_creator)
        detail_layout.addWidget(self.detail_category)
        detail_layout.addWidget(self.detail_theme)
        detail_layout.addStretch()
        detail_layout.addWidget(self.detail_status)
        detail_layout.addWidget(self.download_btn)

        splitter.addWidget(detail_widget)
        splitter.setSizes([420, 180])
        layout.addWidget(splitter)

        # --- Status bar ---
        self.status_label = QLabel("No cache loaded.")
        layout.addWidget(self.status_label)

        # --- Signals ---
        self.search_box.textChanged.connect(self._apply_filters)
        self.category_combo.currentTextChanged.connect(self._on_category_changed)
        self.theme_combo.currentTextChanged.connect(self._apply_filters)
        self.table.currentItemChanged.connect(self._on_item_changed)
        self.download_btn.clicked.connect(self._download_selected)

        self._font_data = []
        self._selected_font = None
        self._worker = None
        self.load_cache()

    def load_cache(self):
        cache_path = f"{ROOT_DIR}/resources/cache/dafont-list.json"
        if not os.path.exists(cache_path):
            self.status_label.setText("No cache found. Use 'Refresh Cache' to scrape DaFont.")
            return

        with open(cache_path, 'r') as f:
            data = json.load(f)

        self._font_data = data.get('font_info', [])

        categories = sorted(set(f['category'] for f in self._font_data))
        self.category_combo.blockSignals(True)
        self.category_combo.clear()
        self.category_combo.addItem("All Categories")
        self.category_combo.addItems(categories)
        self.category_combo.blockSignals(False)

        self._populate_theme_combo("All Categories")
        self._apply_filters()

        date = data.get('date', 'unknown')
        self.status_label.setText(f"{len(self._font_data)} fonts  •  cached {date}")

    def _populate_theme_combo(self, category: str):
        if category == "All Categories":
            themes = sorted(set(f['theme'] for f in self._font_data))
        else:
            themes = sorted(set(f['theme'] for f in self._font_data if f['category'] == category))

        self.theme_combo.blockSignals(True)
        self.theme_combo.clear()
        self.theme_combo.addItem("All Themes")
        self.theme_combo.addItems(themes)
        self.theme_combo.blockSignals(False)

    def _on_category_changed(self, category: str):
        self._populate_theme_combo(category)
        self._apply_filters()

    def _apply_filters(self):
        search = self.search_box.text().lower()
        category = self.category_combo.currentText()
        theme = self.theme_combo.currentText()

        filtered = [
            f for f in self._font_data
            if (not search or search in f['name'].lower() or search in f['creator'].lower())
            and (category == "All Categories" or f['category'] == category)
            and (theme == "All Themes" or f['theme'] == theme)
        ]

        self._populate_table(filtered)

    def _populate_table(self, fonts: list):
        self.table.setSortingEnabled(False)
        self.table.setRowCount(len(fonts))

        for row, font in enumerate(fonts):
            name_item = QTableWidgetItem(font['name'])
            name_item.setData(Qt.ItemDataRole.UserRole, font)
            self.table.setItem(row, 0, name_item)
            self.table.setItem(row, 1, QTableWidgetItem(font['creator']))
            self.table.setItem(row, 2, QTableWidgetItem(font['category']))
            self.table.setItem(row, 3, QTableWidgetItem(font['theme']))

        self.table.setSortingEnabled(True)
        total = len(self._font_data)
        shown = len(fonts)
        suffix = f" (filtered from {total})" if shown != total else ""
        self.status_label.setText(f"Showing {shown} fonts{suffix}")

    def _on_item_changed(self, current: QTableWidgetItem, _previous):
        if current is None:
            return
        item = self.table.item(current.row(), 0)
        if not item:
            return
        font = item.data(Qt.ItemDataRole.UserRole)
        if not font:
            return

        self._selected_font = font
        self.detail_name.setText(font['name'])
        self.detail_creator.setText(f"By {font['creator']}")
        self.detail_category.setText(f"Category: {font['category']}")
        self.detail_theme.setText(f"Theme: {font['theme']}")
        self.detail_status.clear()
        self.download_btn.setEnabled(True)
        self.download_btn.setText("Download")

    def _download_selected(self):
        if not self._selected_font:
            return

        dest_dir = f"{ROOT_DIR}/resources/fonts"
        os.makedirs(dest_dir, exist_ok=True)

        font_key = self._selected_font['download'].split('=')[-1]
        url = f"https:{self._selected_font['download']}"

        self.download_btn.setEnabled(False)
        self.download_btn.setText("Downloading...")
        self.detail_status.clear()

        self._worker = DownloadWorker(url, font_key, dest_dir)
        self._worker.succeeded.connect(self._on_download_success)
        self._worker.failed.connect(self._on_download_failed)
        self._worker.start()

    def _on_download_success(self, font_files: list):
        self.download_btn.setText("Downloaded")
        self.detail_status.setText(f"Extracted {len(font_files)} font file(s)")
        self.font_downloaded.emit()

    def _on_download_failed(self, error: str):
        self.download_btn.setEnabled(True)
        self.download_btn.setText("Download")
        self.detail_status.setText(f"Failed: {error}")
