# Fontiverse

A desktop font browser that lets you browse, search, and download fonts from [DaFont](https://www.dafont.com).

Built with Python and PyQt6.

---

## Requirements

- Python 3.11+
- [uv](https://github.com/astral-sh/uv) (recommended) or pip

---

## Installation

### Using uv (recommended)

```bash
uv sync
```

### Using pip

```bash
pip install pyqt6 requests beautifulsoup4 html5lib
```

---

## Running

```bash
uv run python run.py
```

Or if using pip directly:

```bash
python run.py
```

---

## Usage

The app has two tabs: **Local Fonts** and **DaFont Browser**.

### Local Fonts

Displays all fonts available on your machine from the `src/resources/fonts/` directory. Any fonts you download through the DaFont Browser will appear here automatically.

### DaFont Browser

Browse, search, and download fonts from DaFont using a locally cached font list.

#### Browsing fonts

- Use the **search bar** to filter by font name or creator
- Use the **Category** and **Theme** dropdowns to narrow results by genre
- Click any row in the table to see its details in the panel on the right

#### Downloading a font

1. Select a font from the table
2. Click **Download** in the detail panel on the right
3. The font will be downloaded, extracted, and saved to `src/resources/fonts/`
4. Switch to the **Local Fonts** tab — the font will appear there automatically

#### Refreshing the font list

The font list is cached locally in `src/resources/cache/dafont-list.json` and is considered fresh for **7 days**. To force a re-scrape:

1. Click **Refresh Cache** in the DaFont Browser tab
2. Wait for the scrape to complete — this may take several minutes as it crawls every font category on DaFont

---

## Project Structure

```
run.py                          # Entry point
src/
  logic/
    dafonts_scraper.py          # DaFont web scraper
    font_loader.py              # PyQt6 font loading helpers
  ui/
    AppWindow.py                # Main application window
    pages/
      BrowserPage.py            # Tab layout (Local Fonts + DaFont Browser)
    components/
      FontListView.py           # Local font list widget
      DaFontBrowserView.py      # DaFont browser with search, filter, and download
  resources/
    fonts/                      # Local font files (.ttf, .otf) and downloaded fonts
    cache/
      dafont-list.json          # Cached font list from DaFont
      dafont-themes.json        # Cached DaFont category/theme structure
```

---

## Supported Font Formats

| Format | Extension |
|--------|-----------|
| TrueType | `.ttf` |
| OpenType | `.otf` |
| TrueType Collection | `.ttc` |
| OpenType Collection | `.otc` |
