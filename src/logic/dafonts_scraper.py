import os
import re
import json
import time
import datetime
import traceback
import requests
from bs4 import BeautifulSoup, Tag
from concurrent.futures import ThreadPoolExecutor, as_completed

from ..paths import ROOT_DIR

CACHE_MAX_AGE_DAYS = 7
MAX_WORKERS = 8
REQUEST_DELAY = 0.5  # seconds between requests per thread


class DaFonts_Scraper:

    _session: requests.Session = None

    def _get_session() -> requests.Session:
        if DaFonts_Scraper._session is None:
            DaFonts_Scraper._session = requests.Session()
            DaFonts_Scraper._session.headers.update({"User-Agent": "Mozilla/5.0"})
        return DaFonts_Scraper._session

    def _get_soup(url: str) -> BeautifulSoup:
        time.sleep(REQUEST_DELAY)
        response = DaFonts_Scraper._get_session().get(url)
        response.raise_for_status()
        return BeautifulSoup(response.content, features="html5lib")

    def _is_cache_fresh(path: str) -> bool:
        if not os.path.exists(path):
            return False
        age = datetime.datetime.now() - datetime.datetime.fromtimestamp(os.path.getmtime(path))
        return age.days < CACHE_MAX_AGE_DAYS

    def get_themes(soup: BeautifulSoup) -> dict:
        themes = {}
        category = None

        table_div: Tag = soup.find(id='menuthemes')
        for link in table_div.find_all('a'):
            href = link.get('href', '')
            key = re.sub(r'\W', '', link.text.strip().replace(' ', '_'))

            if re.search('bitmap.php', href):
                print(f'Skipping bitmap fonts.')
            elif re.search('mtheme', href):
                category = key
                themes[category] = {}
            elif category is not None:
                themes[category][key] = href
            else:
                print(f'Skipping {key}: no category set.')

        return themes

    def get_fonts(url: str, category: str, theme: str, free_only: bool = False) -> list:
        url += '&sort=date&fpp=200'

        if free_only:
            url += '&l[]=10&l[]=1'

        soup = DaFonts_Scraper._get_soup(url)
        noindex_div = soup.find_all(class_="noindex")[0]
        max_page_count = 1
        for link in noindex_div.find_all('a'):
            try:
                max_page_count = max(max_page_count, int(link.text))
            except ValueError:
                pass

        def fetch_page(page_num):
            page_url = f"{url}&page={page_num}"
            print(f"[{category}/{theme}] Page {page_num}/{max_page_count}")
            page_soup = DaFonts_Scraper._get_soup(page_url)
            return DaFonts_Scraper._collect_fonts(page_soup, category, theme)

        fonts = []
        with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
            futures = {executor.submit(fetch_page, p): p for p in range(1, max_page_count + 1)}
            for future in as_completed(futures):
                fonts.extend(future.result())

        return fonts

    def _collect_fonts(soup: BeautifulSoup, category: str, theme: str) -> list:
        fonts = []

        info_elements = soup.select('.lv1left')
        download_elements = soup.select('.dl')

        assert len(info_elements) == len(download_elements)

        for info_e, download_e in zip(info_elements, download_elements):
            links = info_e.select('a')
            if len(links) < 2:
                continue

            fonts.append({
                'name': links[0].text,
                'dafont_link': links[0]['href'].split('?')[0],
                'creator': links[1].text,
                'download': download_e['href'],
                'category': category,
                'theme': theme,
            })

        return fonts

    def scrape(free_only: bool = False) -> dict:
        themes_cache = f"{ROOT_DIR}/resources/cache/dafont-themes.json"
        out_path = f"{ROOT_DIR}/resources/cache/dafont-list.json"
        font_list = {}

        try:
            # Return font list from cache if it's fresh
            if DaFonts_Scraper._is_cache_fresh(out_path):
                print("Font list cache is fresh, loading from disk.")
                with open(out_path, 'r') as f:
                    return json.load(f)

            # Load or fetch themes
            if DaFonts_Scraper._is_cache_fresh(themes_cache):
                with open(themes_cache, 'r') as f:
                    themes = json.load(f)
            else:
                soup = DaFonts_Scraper._get_soup("https://www.dafont.com/")
                themes = DaFonts_Scraper.get_themes(soup)
                os.makedirs(os.path.dirname(themes_cache), exist_ok=True)
                with open(themes_cache, 'w') as f:
                    json.dump(themes, f, indent=4)

            # Fetch all themes concurrently
            all_fonts = []
            theme_tasks = [
                (url, category, theme)
                for category, theme_map in themes.items()
                for theme, url in theme_map.items()
            ]

            with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
                futures = {
                    executor.submit(DaFonts_Scraper.get_fonts, url, category, theme, free_only): (category, theme)
                    for url, category, theme in theme_tasks
                }
                for future in as_completed(futures):
                    all_fonts.extend(future.result())

            font_list = {
                'dataset_name': f"dafonts-{'free' if free_only else 'nonfree'}",
                'date': str(datetime.datetime.now()),
                'font_info': all_fonts,
            }

            os.makedirs(os.path.dirname(out_path), exist_ok=True)
            with open(out_path, 'w') as f:
                json.dump(font_list, f, indent=4)

        except Exception:
            print(traceback.format_exc())

        return font_list
