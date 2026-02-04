# 🎮 Hearthstone Deck Helper

**AI-powered deck recommendations and collection management for Hearthstone players.**

[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![PyQt6](https://img.shields.io/badge/PyQt6-6.6+-green.svg)](https://www.riverbankcomputing.com/software/pyqt/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

> Built for Windows 11 | Transparent overlay | Real-time meta analysis

---

## Table of Contents

- [Features](#features)
- [Screenshots](#screenshots)
- [Installation](#installation)
- [Usage](#usage)
- [Configuration](#configuration)
- [Troubleshooting](#troubleshooting)
- [FAQ](#faq)
- [Contributing](#contributing)
- [License](#license)

---

## Features

- [x] 🎯 **Meta deck recommendations** based on HSReplay data
- [x] 📊 **Collection analysis** via OCR technology
- [x] 💎 **Dust cost calculator** and crafting priorities
- [x] 🖼️ **Beautiful transparent overlay** with neo-brutalist design
- [x] ⌨️ **Global hotkeys** (Ctrl+Shift+H to toggle)
- [x] 🔄 **Auto-refresh meta decks** with smart caching
- [x] 📈 **Win rate and play rate statistics** from competitive play
- [x] 🃏 **6,951 card database** with high-quality images
- [x] 🎨 **Electric cyan and magenta accents** for modern aesthetics
- [x] 🚀 **Lightweight and fast** - minimal resource usage

---

## Screenshots

### Overlay with Deck Recommendations
![Overlay Screenshot](docs/images/overlay_screenshot.png)
*Neo-brutalist design with electric cyan and magenta accents*

### Deck Details View
![Deck View](docs/images/deck_view.png)
*Full 30-card display with mana curve visualization*

### Collection Analysis
![Collection](docs/images/collection_scan.png)
*OCR-powered card recognition from your Hearthstone collection*

---

## Installation

### Prerequisites

Before installing Hearthstone Deck Helper, ensure you have:

- **Windows 11** (or Windows 10)
- **Python 3.10 or higher** - [Download Python](https://www.python.org/downloads/)
- **Tesseract OCR** - Required for collection scanning
- **Git** (optional) - For cloning the repository

### Step 1: Install Tesseract OCR

Tesseract is required for the collection scanning feature.

1. Download the installer from: [Tesseract at UB Mannheim](https://github.com/UB-Mannheim/tesseract/wiki)
2. Run the installer
3. **Important:** During installation, check the box to **"Add Tesseract to PATH"**
4. Verify installation by opening Command Prompt and running:
   ```bash
   tesseract --version
   ```
   You should see version information displayed.

### Step 2: Clone Repository

Clone the repository to your local machine:

```bash
git clone https://github.com/yourusername/hearthstone-deck-helper.git
cd hearthstone-deck-helper
```

**Alternative:** Download the ZIP file from GitHub and extract it.

### Step 3: Install Python Dependencies

Install all required Python packages:

```bash
pip install -r requirements.txt
```

This will install:
- PyQt6 (GUI framework)
- Requests (HTTP library)
- BeautifulSoup4 (Web scraping)
- Pillow (Image processing)
- pytesseract (OCR wrapper)
- opencv-python (Computer vision)
- mss (Screenshot capture)
- keyboard (Global hotkeys)

### Step 4: Initial Setup

Run the setup script to initialize the application:

```bash
python main.py --setup
```

This will:
- ✓ Create the SQLite database
- ✓ Download card data from HearthstoneJSON
- ✓ Populate the database with 6,951 cards
- ✓ Set up directory structure
- ✓ Initialize collection file
- ✓ Prepare image service for on-demand downloads

**Note:** The setup process may take 5-10 minutes depending on your internet connection.

---

## Usage

### Quick Start

1. **Launch the overlay:**
   ```bash
   python main.py
   ```

2. **The overlay appears on your screen** (use `Ctrl+Shift+H` to toggle visibility)

3. **Scan your collection:**
   - Open Hearthstone and navigate to your collection screen
   - Run the collection scanner:
     ```bash
     python main.py --scan-collection
     ```
   - Follow the on-screen prompts
   - The scanner will capture your collection and update the database

4. **Get deck recommendations:**
   - The overlay automatically shows the top 3 buildable decks based on your collection
   - Click **"View Details"** to see the full 30-card deck list
   - See dust costs for missing cards
   - View win rates and play rates from competitive data

### CLI Commands

The application supports several command-line options:

| Command | Description |
|---------|-------------|
| `python main.py` | Launch the overlay (default mode) |
| `python main.py --setup` | Perform initial setup (first-time use) |
| `python main.py --refresh-meta` | Update meta deck data from HSReplay |
| `python main.py --scan-collection` | Scan your Hearthstone collection via OCR |
| `python main.py --test-overlay` | Test overlay display with sample data |
| `python main.py --version` | Show version and dependency information |

### Global Hotkeys

The following hotkeys work system-wide when the application is running:

| Hotkey | Action |
|--------|--------|
| **Ctrl+Shift+H** | Toggle overlay visibility |
| **Ctrl+Shift+R** | Refresh deck recommendations |
| **Ctrl+Shift+Q** | Quit application |
| **Ctrl+Shift+S** | Trigger collection scan |

**Note:** Global hotkeys require the application to run with administrator privileges on some systems.

### Workflow Example

1. **First-time setup:**
   ```bash
   python main.py --setup
   python main.py --scan-collection
   ```

2. **Daily usage:**
   ```bash
   python main.py
   ```
   - Launch Hearthstone
   - Press `Ctrl+Shift+H` to show/hide overlay
   - Browse recommended decks
   - Craft missing cards based on priority

3. **Weekly maintenance:**
   ```bash
   python main.py --refresh-meta
   python main.py --scan-collection  # If you opened new packs
   ```

---

## Configuration

You can customize the application by editing `config.py`:

### Hotkey Configuration

```python
# Hotkeys
HOTKEY_TOGGLE_OVERLAY = "ctrl+shift+h"
HOTKEY_REFRESH_RECOMMENDATIONS = "ctrl+shift+r"
HOTKEY_QUIT_APPLICATION = "ctrl+shift+q"
HOTKEY_SCAN_COLLECTION = "ctrl+shift+s"
```

### Overlay Position and Appearance

```python
# Overlay Position
OVERLAY_DEFAULT_X = 100
OVERLAY_DEFAULT_Y = 100
OVERLAY_DEFAULT_WIDTH = 400
OVERLAY_DEFAULT_HEIGHT = 600
OVERLAY_OPACITY = 0.9  # 0.0 (transparent) to 1.0 (opaque)
```

### Data Refresh Settings

```python
# Cache duration for meta decks (in seconds)
META_CACHE_DURATION = 3600  # 1 hour

# OCR confidence threshold (0.0 to 1.0)
OCR_CONFIDENCE_THRESHOLD = 0.7
```

### Screen Capture Settings

```python
# Screen capture region (adjust for your monitor resolution)
SCREEN_CAPTURE_REGION = {
    "top": 0,
    "left": 0,
    "width": 1920,
    "height": 1080,
}
```

**After editing `config.py`, restart the application for changes to take effect.**

---

## Troubleshooting

### Overlay not appearing

**Symptoms:** The application runs but the overlay is not visible.

**Solutions:**
- Ensure Hearthstone is in **borderless windowed** mode (not fullscreen)
  - In Hearthstone: Options → Graphics → Display Mode → Windowed (Fullscreen)
- Try running the application as administrator:
  ```bash
  # Right-click Command Prompt → "Run as administrator"
  python main.py
  ```
- Check the logs for errors:
  ```bash
  type data\logs\hearthstone_deck_helper.log
  ```
- Verify PyQt6 is installed correctly:
  ```bash
  python main.py --version
  ```

### Collection scan not working

**Symptoms:** OCR scan fails or detects no cards.

**Solutions:**
- Verify Tesseract is installed and in PATH:
  ```bash
  tesseract --version
  ```
  If this fails, reinstall Tesseract and ensure "Add to PATH" is checked.

- Ensure the Hearthstone collection screen is **fully visible** and **not obscured**
- Use **good lighting conditions** - OCR accuracy depends on image quality
- Try increasing the OCR confidence threshold in `config.py`:
  ```python
  OCR_CONFIDENCE_THRESHOLD = 0.6  # Lower = more lenient
  ```
- Manually verify the screenshot:
  - Check `data/temp_collection_screenshot.png` after a scan
  - Ensure cards are clearly visible in the image

### Hotkeys not working

**Symptoms:** Global hotkeys don't trigger actions.

**Solutions:**
- **Run as administrator** - Global hotkeys require elevated privileges:
  ```bash
  # Right-click Command Prompt → "Run as administrator"
  python main.py
  ```
- Close other programs that may use the same hotkeys (e.g., Discord, OBS)
- Check Windows security settings:
  - Windows Security → App & browser control → Check apps and files → Allow
- Try changing hotkeys in `config.py` to avoid conflicts:
  ```python
  HOTKEY_TOGGLE_OVERLAY = "ctrl+alt+h"  # Different combination
  ```

### Meta decks not loading

**Symptoms:** Overlay shows "No decks available" or outdated data.

**Solutions:**
- Check your internet connection
- HSReplay.net may be temporarily down - use cached data:
  ```bash
  # Check if cache exists
  dir data\cache\hsreplay\
  ```
- Manually refresh meta data:
  ```bash
  python main.py --refresh-meta
  ```
- Check the logs for network errors:
  ```bash
  type data\logs\hearthstone_deck_helper.log
  ```

### Application crashes on startup

**Symptoms:** Application exits immediately with an error.

**Solutions:**
- Verify all dependencies are installed:
  ```bash
  python main.py --version
  ```
- Check for missing directories:
  ```bash
  python main.py --setup
  ```
- Review the error log:
  ```bash
  type data\logs\hearthstone_deck_helper.log
  ```
- Reinstall dependencies:
  ```bash
  pip install --upgrade --force-reinstall -r requirements.txt
  ```

### High CPU or memory usage

**Symptoms:** Application uses excessive system resources.

**Solutions:**
- Close the overlay when not in use (`Ctrl+Shift+H`)
- Reduce overlay opacity in `config.py`:
  ```python
  OVERLAY_OPACITY = 0.8  # Lower opacity = less rendering
  ```
- Increase meta cache duration to reduce network requests:
  ```python
  META_CACHE_DURATION = 7200  # 2 hours
  ```

---

## FAQ

### General Questions

**Q: Does this violate Hearthstone's Terms of Service?**

A: No. This tool only reads publicly available meta data from HSReplay and displays information in an external overlay. It does not:
- Modify game files or memory
- Automate gameplay
- Provide unfair advantages (like seeing opponent's hand)
- Interact with the game client in any way

This is similar to deck trackers like HDT (Hearthstone Deck Tracker), which are officially allowed by Blizzard.

**Q: Can I use this in ranked play?**

A: Yes. This is an external overlay that provides publicly available information. It's no different from looking up meta decks on HSReplay.net manually. Blizzard allows deck trackers and similar tools.

**Q: How often are meta decks updated?**

A: Meta deck data is cached for 1 hour by default. You can:
- Wait for automatic refresh (every hour)
- Manually refresh: `python main.py --refresh-meta`
- Change cache duration in `config.py`

**Q: Does it work with Mac or Linux?**

A: Currently, this application is designed for **Windows 11 only**. Mac and Linux support may be added in future versions. The main challenges are:
- Global hotkey system (Windows-specific)
- Window overlay rendering (platform-dependent)
- Hearthstone window detection (different on each OS)

**Q: Is my collection data stored online?**

A: No. All data is stored **locally** on your computer:
- Collection: `data/collection.json`
- Database: `data/hearthstone_deck_helper.db`
- Cache: `data/cache/`

Nothing is uploaded to external servers.

### Technical Questions

**Q: What if OCR misses some cards?**

A: You can manually edit your collection file:
1. Open `data/collection.json` in a text editor
2. Add missing cards in this format:
   ```json
   {
     "card_id": "CS2_189",
     "quantity": 2
   }
   ```
3. Save and restart the application

**Q: How do I find card IDs?**

A: Card IDs are available at:
- [HearthstoneJSON](https://hearthstonejson.com/)
- [Hearthstone Wiki](https://hearthstone.fandom.com/)
- Or query the database:
  ```bash
  sqlite3 data/hearthstone_deck_helper.db "SELECT card_id, name FROM cards WHERE name LIKE '%Fireball%';"
  ```

**Q: Can I customize the overlay appearance?**

A: Yes! The overlay uses PyQt6 stylesheets. You can modify:
- `ui/overlay.py` - Main overlay window
- `ui/widgets.py` - Individual UI components
- `ui/styles.py` - Color schemes and fonts (if exists)

The current design uses a neo-brutalist style with electric cyan (#00FFFF) and magenta (#FF00FF) accents.

**Q: How much disk space does it use?**

A: Approximately:
- Database: ~50 MB (6,951 cards)
- Card images: ~500 MB (downloaded on-demand)
- Cache: ~10 MB (meta decks, thumbnails)
- **Total: ~560 MB**

**Q: Can I run multiple instances?**

A: No. The application uses global hotkeys and a single database connection. Running multiple instances may cause conflicts.

### Troubleshooting Questions

**Q: Why does the overlay appear behind Hearthstone?**

A: Hearthstone must be in **borderless windowed** mode, not fullscreen:
1. In Hearthstone: Options → Graphics
2. Display Mode → **Windowed (Fullscreen)**
3. Restart Hearthstone

**Q: The overlay is too small/large. How do I resize it?**

A: Edit `config.py`:
```python
OVERLAY_DEFAULT_WIDTH = 500   # Increase width
OVERLAY_DEFAULT_HEIGHT = 800  # Increase height
```

**Q: Can I move the overlay?**

A: Yes! The overlay is draggable. Click and hold the title bar to move it. Position is saved automatically.

**Q: What if I get a "Tesseract not found" error?**

A: Tesseract is not in your system PATH. Either:
1. Reinstall Tesseract and check "Add to PATH"
2. Manually add Tesseract to PATH:
   - Default location: `C:\Program Files\Tesseract-OCR`
   - Add to System Environment Variables → Path

---

## Contributing

Contributions are welcome! Whether you're fixing bugs, adding features, or improving documentation, your help is appreciated.

### How to Contribute

1. **Fork the repository**
   - Click the "Fork" button on GitHub

2. **Create a feature branch**
   ```bash
   git checkout -b feature/your-feature-name
   ```

3. **Make your changes**
   - Follow the existing code style
   - Add comments for complex logic
   - Update documentation if needed

4. **Test your changes**
   ```bash
   python main.py --test-overlay
   ```

5. **Commit your changes**
   ```bash
   git add .
   git commit -m "Add: Brief description of your changes"
   ```

6. **Push to your fork**
   ```bash
   git push origin feature/your-feature-name
   ```

7. **Submit a pull request**
   - Go to the original repository on GitHub
   - Click "New Pull Request"
   - Describe your changes in detail

### Development Guidelines

- **Code Style:** Follow PEP 8 for Python code
- **Commits:** Use clear, descriptive commit messages
- **Testing:** Test your changes thoroughly before submitting
- **Documentation:** Update README.md and docstrings as needed

### Areas for Contribution

We're particularly interested in:
- 🐛 Bug fixes and stability improvements
- 🎨 UI/UX enhancements
- 🌍 Localization (multi-language support)
- 🍎 Mac/Linux compatibility
- 📊 Additional statistics and analytics
- 🧪 Unit tests and integration tests

See [CONTRIBUTING.md](CONTRIBUTING.md) for detailed guidelines.

---

## License

MIT License

Copyright (c) 2026 Hearthstone Deck Helper Contributors

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.

See [LICENSE](LICENSE) file for full details.

---

## Acknowledgments

This project wouldn't be possible without these amazing resources:

- **[HSReplay.net](https://hsreplay.net/)** - Meta deck data and statistics
- **[HearthstoneJSON](https://hearthstonejson.com/)** - Comprehensive card database
- **[PyQt6](https://www.riverbankcomputing.com/software/pyqt/)** - Cross-platform GUI framework
- **[Tesseract OCR](https://github.com/tesseract-ocr/tesseract)** - Optical character recognition
- **[Blizzard Entertainment](https://www.blizzard.com/)** - For creating Hearthstone

Special thanks to the Hearthstone community for feedback and support!

---

## Support

Need help? Have questions? Found a bug?

- 📧 **Email:** support@hearthstonedeckhelper.example.com
- 🐛 **Issues:** [GitHub Issues](https://github.com/yourusername/hearthstone-deck-helper/issues)
- 💬 **Discord:** [Join our community](https://discord.gg/hearthstone-deck-helper)
- 📖 **Wiki:** [Documentation Wiki](https://github.com/yourusername/hearthstone-deck-helper/wiki)

### Reporting Bugs

When reporting bugs, please include:
1. Your operating system and version
2. Python version (`python --version`)
3. Steps to reproduce the issue
4. Error messages or logs (`data/logs/hearthstone_deck_helper.log`)
5. Screenshots (if applicable)

---

## Roadmap

### Planned Features

- [ ] 🌍 Multi-language support (Spanish, French, German, Chinese)
- [ ] 📱 Mobile companion app (view decks on phone)
- [ ] 🎯 Arena draft helper
- [ ] 📊 Personal statistics tracking
- [ ] 🤖 Machine learning deck suggestions
- [ ] 🎮 Battlegrounds support
- [ ] 🏆 Tournament mode with ban tracking
- [ ] 🔔 Notifications for meta shifts

### Version History

**v0.1.0** (Current)
- Initial release
- Meta deck recommendations
- Collection scanning via OCR
- Transparent overlay
- Global hotkeys
- Dust cost calculator

---

**Made with ❤️ for the Hearthstone community**

*Not affiliated with or endorsed by Blizzard Entertainment. Hearthstone is a trademark of Blizzard Entertainment, Inc.*
