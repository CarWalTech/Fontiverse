import os
from PyQt6.QtWidgets import *
from PyQt6.QtCore import *
from PyQt6.QtGui import *

from ..components.FontListView import FontListView, FontListItem
from ..components.DaFontBrowserView import DaFontBrowserView, FONT_EXTENSIONS
from ...logic.font_loader import FontLoader
from ...logic.dafonts_scraper import DaFonts_Scraper
from ...paths import ROOT_DIR


class BrowserPage(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        self.setLayout(layout)

        self.tabs = QTabWidget(self)
        layout.addWidget(self.tabs)

        # --- Local Fonts tab ---
        local_tab = QWidget()
        local_layout = QGridLayout(local_tab)
        local_layout.setSpacing(0)
        local_layout.setContentsMargins(0, 0, 0, 0)

        self.font_list = FontListView(local_tab)
        self.font_list.setFixedWidth(200)
        local_layout.addWidget(self.font_list, 0, 0, 2, 1)

        self.preview_area = QWidget(local_tab)
        self.preview_area.setStyleSheet("background-color: black;")
        local_layout.addWidget(self.preview_area, 0, 1, 1, 1)

        self.tabs.addTab(local_tab, "Local Fonts")

        # --- DaFont Browser tab ---
        self.dafont_browser = DaFontBrowserView(self)
        self.dafont_browser.refresh_btn.clicked.connect(self._refresh_dafont_cache)
        self.dafont_browser.font_downloaded.connect(self._reload_local_fonts)
        self.tabs.addTab(self.dafont_browser, "DaFont Browser")

        self._reload_local_fonts()

    def _refresh_dafont_cache(self):
        self.dafont_browser.refresh_btn.setEnabled(False)
        self.dafont_browser.status_label.setText("Scraping DaFont...")
        DaFonts_Scraper.scrape()
        self.dafont_browser.load_cache()
        self.dafont_browser.refresh_btn.setEnabled(True)

    def _reload_local_fonts(self):
        self.font_list.clear()
        fonts_dir = f"{ROOT_DIR}/resources/fonts"

        for dirpath, _, filenames in os.walk(fonts_dir):
            for filename in filenames:
                if os.path.splitext(filename)[1].lower() not in FONT_EXTENSIONS:
                    continue
                path = os.path.join(dirpath, filename)
                data = FontLoader.getFontFromPath(path)
                if not data.valid():
                    continue
                for family, font in data.families.items():
                    self.font_list.addItem(FontListItem(family, font))
