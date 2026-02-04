#!/usr/bin/env python3
"""
Hearthstone Deck Helper - Main Application Entry Point

Production-ready CLI and GUI application that ties together:
- Database management (SQLite)
- Collection management (JSON-based)
- Meta deck scraping (HSReplay)
- Deck analysis and recommendations
- Image service (card image caching)
- Overlay window (PyQt6)
- Global hotkey system

Usage:
    python main.py                  # Launch overlay (default)
    python main.py --setup          # Initial setup (download cards, create DB)
    python main.py --refresh-meta   # Update meta deck data
    python main.py --scan-collection # OCR collection scan
    python main.py --test-overlay   # Test overlay display
    python main.py --version        # Show version info
"""

import sys
import json
import logging
import argparse
import atexit
import subprocess
from pathlib import Path
from typing import Optional

from PyQt6.QtWidgets import QApplication, QMessageBox
from PyQt6.QtCore import Qt

# Import application components
from config import (
    PROJECT_ROOT,
    DATABASE_PATH,
    COLLECTION_FILE,
    DATA_DIR,
    IMAGES_DIR,
    CARDS_DIR,
    APP_NAME,
    APP_VERSION,
    LOG_FILE,
    LOG_LEVEL,
)
from models.database import Database
from models.card import Card
from services.collection_manager import CollectionManager
from services.image_service import ImageService
from services.scraper import HSReplayScraper
from services.deck_analyzer import DeckAnalyzer
from services.ocr_engine import OCREngine
from ui.overlay import OverlayWindow
from ui.widgets import RecommendationPanel, CapturedCardsPanel
from utils.hotkeys import HotkeyManager
from utils import screenshot

# Application version
VERSION = APP_VERSION

# Configure logging
logger = logging.getLogger(__name__)


def setup_logging() -> None:
    """
    Configure logging for the application.
    
    Sets up both file and console logging with INFO level.
    Creates logs directory if it doesn't exist.
    """
    log_dir = DATA_DIR / "logs"
    log_dir.mkdir(parents=True, exist_ok=True)
    
    log_file = log_dir / "hearthstone_deck_helper.log"
    
    logging.basicConfig(
        level=getattr(logging, LOG_LEVEL, logging.INFO),
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler(str(log_file)),
            logging.StreamHandler()
        ]
    )
    
    logger.info(f"Logging initialized - {APP_NAME} v{VERSION}")
    logger.info(f"Log file: {log_file}")


def show_version() -> None:
    """Display application version and dependency information."""
    print(f"\n{APP_NAME} v{VERSION}")
    print("=" * 50)
    print("\nPython dependencies:")
    
    try:
        import PyQt6
        print(f"  PyQt6: {PyQt6.__version__}")
    except ImportError:
        print("  PyQt6: NOT INSTALLED")
    
    try:
        import cv2
        print(f"  OpenCV: {cv2.__version__}")
    except ImportError:
        print("  OpenCV: NOT INSTALLED")
    
    try:
        import numpy
        print(f"  NumPy: {numpy.__version__}")
    except ImportError:
        print("  NumPy: NOT INSTALLED")
    
    try:
        import PIL
        print(f"  Pillow: {PIL.__version__}")
    except ImportError:
        print("  Pillow: NOT INSTALLED")
    
    try:
        import requests
        print(f"  Requests: {requests.__version__}")
    except ImportError:
        print("  Requests: NOT INSTALLED")
    
    try:
        import keyboard
        print(f"  Keyboard: {keyboard.__version__ if hasattr(keyboard, '__version__') else 'installed'}")
    except ImportError:
        print("  Keyboard: NOT INSTALLED")
    
    print("\nProject paths:")
    print(f"  Root: {PROJECT_ROOT}")
    print(f"  Database: {DATABASE_PATH}")
    print(f"  Collection: {COLLECTION_FILE}")
    print(f"  Images: {IMAGES_DIR}")
    print()


def setup() -> int:
    """
    Perform initial application setup.
    
    Creates database, downloads card data, and initializes directories.
    
    Returns:
        0 on success, 1 on failure
    """
    print(f"\n🎮 {APP_NAME} - Initial Setup")
    print("=" * 50)
    
    try:
        # Step 1: Create data directories
        print("\n1. Creating data directories...")
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        IMAGES_DIR.mkdir(parents=True, exist_ok=True)
        CARDS_DIR.mkdir(parents=True, exist_ok=True)
        (DATA_DIR / "logs").mkdir(parents=True, exist_ok=True)
        print("   ✓ Directories created")
        
        # Step 2: Create database
        print("\n2. Creating database...")
        database = Database(str(DATABASE_PATH))
        database.create_tables()
        database.close()
        print(f"   ✓ Database created at {DATABASE_PATH}")
        
        # Step 3: Download card data
        print("\n3. Downloading card data...")
        print("   This may take a few minutes...")
        result = subprocess.run(
            [sys.executable, str(PROJECT_ROOT / "scripts" / "populate_cards.py")],
            cwd=str(PROJECT_ROOT),
            capture_output=True,
            text=True
        )
        
        if result.returncode != 0:
            print(f"   ✗ Failed to download card data")
            print(f"   Error: {result.stderr}")
            return 1
        
        print("   ✓ Card data downloaded and populated")
        
        # Step 4: Initialize collection file
        print("\n4. Initializing collection file...")
        collection_manager = CollectionManager(str(COLLECTION_FILE))
        print(f"   ✓ Collection file created at {COLLECTION_FILE}")
        
        # Step 5: Download card images
        print("\n5. Downloading card images...")
        print("   This may take several minutes...")
        
        database = Database(str(DATABASE_PATH))
        image_service = ImageService(str(CARDS_DIR))
        
        # Get all cards from database
        cards = database.get_all_cards()
        print(f"   Found {len(cards)} cards to download")
        
        # Download images (with progress)
        # Note: ImageService downloads images as needed, not in bulk
        print(f"   ✓ Image service ready for on-demand downloads")
        
        database.close()
        
        print("\n" + "=" * 50)
        print("✓ Setup complete!")
        print("\nYou can now run: python main.py")
        print()
        
        return 0
        
    except Exception as e:
        logger.exception("Setup failed")
        print(f"\n✗ Setup failed: {e}")
        return 1


def refresh_meta() -> int:
    """
    Refresh meta deck data from HSReplay.
    
    Fetches current meta decks and saves to meta_decks.json.
    
    Returns:
        0 on success, 1 on failure
    """
    print(f"\n📊 Refreshing meta deck data...")
    print("=" * 50)
    
    try:
        print(f"\n📊 Refreshing meta deck data...")
        print("=" * 50)
        
        print("\n1. Connecting to HSReplay...")
        cache_dir = DATA_DIR / "cache"
        scraper = HSReplayScraper(cache_dir=str(cache_dir))
        
        print("2. Fetching meta decks...")
        decks = scraper.get_meta_decks(limit=50)
        
        if not decks:
            print("   ✗ No decks fetched")
            return 1
        
        # Save to file
        meta_file = DATA_DIR / "meta_decks.json"
        meta_file.parent.mkdir(parents=True, exist_ok=True)
        
        with open(meta_file, 'w') as f:
            json.dump(decks, f, indent=2)
        
        print(f"   ✓ Fetched {len(decks)} meta decks")
        print(f"   ✓ Saved to {meta_file}")
        
        print("\n" + "=" * 50)
        print("✓ Meta data refreshed!")
        print()
        
        return 0
        
    except Exception as e:
        logger.exception("Meta refresh failed")
        print(f"\n✗ Meta refresh failed: {e}")
        return 1


def scan_collection() -> int:
    """
    Scan Hearthstone collection using OCR.
    
    Captures screenshot of collection screen and extracts cards using OCR.
    
    Returns:
        0 on success, 1 on failure
    """
    print(f"\n📸 Collection Scanner")
    print("=" * 50)
    
    try:
        print("\n1. Open Hearthstone collection screen")
        print("2. Make sure the collection is fully visible")
        print("3. Press Enter when ready...")
        input()
        
        # Capture screenshot
        print("\n4. Capturing screenshot...")
        screenshot_img = screenshot.capture_window("Hearthstone")
        
        if screenshot_img is None:
            print("   ✗ Failed to capture Hearthstone window")
            print("   Make sure Hearthstone is running and visible")
            return 1
        
        # Save screenshot temporarily
        screenshot_path = DATA_DIR / "temp_collection_screenshot.png"
        screenshot.save_screenshot(screenshot_img, str(screenshot_path))
        print(f"   ✓ Screenshot captured: {screenshot_path}")
        
        # Initialize OCR
        print("\n5. Processing screenshot with OCR...")
        database = Database(str(DATABASE_PATH))
        ocr_engine = OCREngine(database, str(CARDS_DIR / "thumbnails"))
        
        # Extract cards
        cards = ocr_engine.extract_cards_from_screenshot(str(screenshot_path))
        
        if not cards:
            print("   ✗ No cards detected in screenshot")
            return 1
        
        print(f"   ✓ Detected {len(cards)} cards")
        
        # Import to collection
        print("\n6. Updating collection...")
        collection_manager = CollectionManager(str(COLLECTION_FILE))
        # Convert CardRecognitionResult to dict format with detected quantities
        cards_dict = [
            {
                "card_id": card['card_id'],
                "quantity": card.get('quantity', 1),
                "method": card.get('method', ''),
                "page_number": card.get('page_number')
            }
            for card in cards
        ]
        collection_manager.import_from_ocr(cards_dict)
        
        print(f"   ✓ Collection updated with {len(cards)} cards")
        
        database.close()
        
        print("\n" + "=" * 50)
        print("✓ Collection scan complete!")
        print()
        
        return 0
        
    except Exception as e:
        logger.exception("Collection scan failed")
        print(f"\n✗ Collection scan failed: {e}")
        return 1


class HearthstoneDeckHelper(QApplication):
    """
    Main application class that ties together all components.
    
    Manages:
    - Database connection
    - Service initialization (collection, image, scraper, analyzer)
    - UI components (overlay, recommendation panel)
    - Hotkey system
    - Signal connections
    """
    
    def __init__(self, argv):
        """
        Initialize the application.
        
        Args:
            argv: Command-line arguments
        """
        super().__init__(argv)
        
        # Application state
        self.database: Optional[Database] = None
        self.collection_manager: Optional[CollectionManager] = None
        self.image_service: Optional[ImageService] = None
        self.scraper: Optional[HSReplayScraper] = None
        self.deck_analyzer: Optional[DeckAnalyzer] = None
        self.ocr_engine: Optional[OCREngine] = None
        self.gemini_analyzer = None
        
        # UI components
        self.overlay: Optional[OverlayWindow] = None
        self.recommendation_panel: Optional[RecommendationPanel] = None
        
        # Hotkey system
        self.hotkey_manager: Optional[HotkeyManager] = None
        
        logger.info(f"Application initialized: {APP_NAME} v{VERSION}")
    
    def initialize(self) -> bool:
        """
        Initialize all application components.
        
        Performs initialization in order:
        1. Database
        2. Collection Manager
        3. Image Service
        4. HSReplay Scraper
        5. Deck Analyzer
        6. OCR Engine
        7. Overlay Window
        8. Recommendation Panel
        9. Hotkey Manager
        10. Signal connections
        
        Returns:
            True if successful, False if initialization failed
        """
        try:
            logger.info("Starting application initialization...")
            
            # Step 1: Initialize Database
            logger.info("Initializing database...")
            self.database = Database(str(DATABASE_PATH))
            self.database.create_tables()
            logger.info(f"Database initialized: {DATABASE_PATH}")
            
            # Step 2: Initialize Collection Manager
            logger.info("Initializing collection manager...")
            self.collection_manager = CollectionManager(str(COLLECTION_FILE))
            logger.info(f"Collection manager initialized: {COLLECTION_FILE}")
            
            # Step 3: Initialize Image Service
            logger.info("Initializing image service...")
            self.image_service = ImageService(str(CARDS_DIR))
            logger.info(f"Image service initialized: {CARDS_DIR}")
            
            # Step 4: Initialize HSReplay Scraper
            logger.info("Initializing HSReplay scraper...")
            cache_dir = DATA_DIR / "cache"
            self.scraper = HSReplayScraper(cache_dir=str(cache_dir))
            logger.info("HSReplay scraper initialized")
            
            # Step 5: Initialize Deck Analyzer
            logger.info("Initializing deck analyzer...")
            self.deck_analyzer = DeckAnalyzer(
                database=self.database,
                collection_manager=self.collection_manager
            )
            logger.info("Deck analyzer initialized")
            
            # Step 6: Initialize OCR Engine
            logger.info("Initializing OCR engine...")
            self.ocr_engine = OCREngine(
                database=self.database,
                template_dir=str(CARDS_DIR / "thumbnails")
            )
            logger.info("OCR engine initialized")
            
            # Step 6b: Initialize Gemini Analyzer (optional)
            try:
                from services.gemini_analyzer import GeminiAnalyzer
                self.gemini_analyzer = GeminiAnalyzer()
                logger.info("Gemini analyzer initialized")
            except Exception as e:
                logger.error(f"Gemini analyzer initialization failed: {e}")
                import traceback
                logger.error(traceback.format_exc())
                self.gemini_analyzer = None
                
                # Show non-blocking warning
                error_msg = f"Gemini AI 초기화 실패:\n{e}\n\nAI 분석 기능을 사용할 수 없습니다.\n로그를 확인하세요."
                from PyQt6.QtCore import QTimer
                QTimer.singleShot(2000, lambda: self._show_error_dialog(
                    "AI 기능 비활성화", 
                    error_msg
                ))
            
            # Step 7: Create Overlay Window
            logger.info("Creating overlay window...")
            self.overlay = OverlayWindow()
            logger.info("Overlay window created")
            
            # Step 8: Create Recommendation Panel
            logger.info("Creating recommendation panel...")
            self.recommendation_panel = RecommendationPanel(
                deck_analyzer=self.deck_analyzer,
                database=self.database,
                image_service=self.image_service
            )
            logger.info("Recommendation panel created")
            
            # Step 8b: Create Captured Cards Panel
            logger.info("Creating captured cards panel...")
            self.captured_cards_panel = CapturedCardsPanel(
                database=self.database,
                image_service=self.image_service
            )
            logger.info("Captured cards panel created")
            
            # Step 8c: Set panels in overlay
            logger.info("Setting panels in overlay...")
            self.overlay.set_panels(
                recommendation_panel=self.recommendation_panel,
                captured_cards_panel=self.captured_cards_panel
            )
            logger.info("Panels set in overlay")
            
            # Step 9: Setup Hotkey Manager
            logger.info("Setting up hotkey manager...")
            self.hotkey_manager = HotkeyManager()
            logger.info("Hotkey manager initialized")
            
            # Step 10: Connect signals
            logger.info("Connecting signals...")
            self._connect_signals()
            logger.info("Signals connected")
            
            logger.info("Application initialization complete!")
            return True
            
        except Exception as e:
            logger.exception("Application initialization failed")
            self._show_error_dialog(
                "Initialization Error",
                f"Failed to initialize application:\n\n{e}\n\n"
                "Check the logs for more details."
            )
            return False
    
    def _connect_signals(self) -> None:
        """
        Connect all signals between components.
        
        Hotkeys → Overlay:
        - toggle_overlay → overlay.toggle_visibility
        - refresh_recommendations → overlay.refresh
        - quit_application → app.quit
        
        Overlay → Services:
        - collection_scan_requested → scan_collection
        - deck_selected → show_deck_details
        
        RecommendationPanel → Overlay:
        - deck_selected → overlay.show_deck
        """
        if not self.hotkey_manager or not self.overlay:
            logger.warning("Cannot connect signals: missing components")
            return
        
        # Hotkey → Overlay connections
        self.hotkey_manager.toggle_overlay.connect(
            self.overlay.toggle_visibility
        )
        self.hotkey_manager.refresh_recommendations.connect(
            self.overlay.refresh
        )
        self.hotkey_manager.quit_application.connect(
            self.quit
        )
        
        # RecommendationPanel → App connections
        if self.recommendation_panel:
            self.recommendation_panel.refresh_requested.connect(
                self._load_recommendations
            )
        
        # CapturedCardsPanel → App connections
        if self.captured_cards_panel:
            self.captured_cards_panel.scan_start_requested.connect(
                self._start_scanning
            )
            self.captured_cards_panel.scan_stop_requested.connect(
                self._stop_scanning
            )
            self.captured_cards_panel.scan_manual_requested.connect(
                self._capture_screenshot
            )
            self.captured_cards_panel.file_load_requested.connect(
                self._load_image_file
            )
            self.captured_cards_panel.history_requested.connect(
                self._load_history
            )
            self.captured_cards_panel.image_remove_requested.connect(
                self._remove_captured_image
            )
            self.captured_cards_panel.analyze_requested.connect(
                lambda prompt: self._analyze_collection(prompt)
            )
            
        # Thread-safe signals from Overlay
        if self.overlay:
            self.overlay.analysis_finished.connect(
                self._display_ai_recommendation
            )
            self.overlay.analysis_failed.connect(
                self._handle_analysis_failure
            )
        
        logger.info("Signal connections established")
        
    def _handle_analysis_failure(self, error_message: str) -> None:
        """Handle analysis failure on main thread."""
        logger.error(f"Analysis failed: {error_message}")
        if self.overlay:
            self.overlay.update_status(f"분석 실패: {error_message}", True)
        if self.captured_cards_panel:
            self.captured_cards_panel.set_analyzing_state(False)
    
    def _load_recommendations(self) -> None:
        """Fetch meta decks in background thread and load recommendations."""
        if not self.scraper or not self.recommendation_panel:
            logger.warning("Cannot load recommendations: missing components")
            return
        
        import threading
        from PyQt6.QtCore import QTimer
        
        scraper = self.scraper
        panel = self.recommendation_panel
        
        def fetch_and_load():
            try:
                logger.info("Fetching meta decks from HSReplay...")
                meta_decks = scraper.get_meta_decks()
                logger.info(f"Fetched {len(meta_decks)} meta decks")
                QTimer.singleShot(0, lambda: panel.load_recommendations(meta_decks))
            except Exception as e:
                logger.exception("Failed to load recommendations")
                QTimer.singleShot(0, lambda: panel.show_error_state(str(e)))
        
        thread = threading.Thread(target=fetch_and_load, daemon=True)
        thread.start()
    
    def _start_scanning(self) -> None:
        """Start continuous auto-scanning."""
        if not hasattr(self, '_scan_timer'):
            from PyQt6.QtCore import QTimer
            self._scan_timer = QTimer()
            self._scan_timer.timeout.connect(self._auto_capture_check)
        
        if not hasattr(self, '_captured_screenshots'):
            self._captured_screenshots = []
            screenshots_dir = DATA_DIR / "screenshots"
            screenshots_dir.mkdir(parents=True, exist_ok=True)
            for old_file in screenshots_dir.glob("*.png"):
                old_file.unlink()
        
        logger.info("Starting auto-scanning...")
        if self.overlay:
            self.overlay.update_status("자동 스캔 중... (페이지를 넘겨주세요)", False)
        
        # Immediate capture of current screen
        self._auto_capture_check()
        self._scan_timer.start(1000)  # Check every 1 second
    
    def _stop_scanning(self) -> None:
        """Stop continuous auto-scanning."""
        if hasattr(self, '_scan_timer'):
            self._scan_timer.stop()
        
        count = len(self._captured_screenshots) if hasattr(self, '_captured_screenshots') else 0
        logger.info(f"Auto-scanning stopped. Captured {count} screenshots.")
        
        if self.overlay:
            self.overlay.update_status(f"스캔 중지됨: 총 {count}장", False)
            
    def _load_history(self) -> None:
        """Show history dialog and load selected result."""
        if not self.captured_cards_panel:
            return
            
        from ui.widgets import HistoryDialog
        dialog = HistoryDialog(self.captured_cards_panel)
        if dialog.exec():
            # Load selected file
            path = dialog.selected_file
            if path:
                self._load_analysis_result(path)

    def _load_analysis_result(self, path: str) -> None:
        """Load and display analysis result from JSON."""
        try:
            import json
            from pathlib import Path
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            
            # Load recommendation
            rec = data.get("recommendation")
            if rec:
                self._display_ai_recommendation(rec)
                
                if self.overlay:
                    filename = Path(path).name
                    self.overlay.update_status(f"기록 불러옴: {filename}", False)
            else:
                logger.warning(f"No recommendation in file: {path}")
                
        except Exception as e:
            logger.error(f"Failed to load history: {e}")
            if self.overlay:
                self.overlay.update_status(f"기록 로드 실패: {e}", True)

    def _load_image_file(self) -> None:
        """Load image files from disk."""
        if not hasattr(self, '_captured_screenshots'):
            self._captured_screenshots = []
            
        from PyQt6.QtWidgets import QFileDialog
        
        # Set initial directory to screenshots folder
        initial_dir = DATA_DIR / "screenshots"
        initial_dir.mkdir(parents=True, exist_ok=True)
        
        # Use QFileDialog with DontUseNativeDialog to prevent crash on Windows
        # when returning focus to the frameless overlay window
        file_paths, _ = QFileDialog.getOpenFileNames(
            self.captured_cards_panel,
            "이미지 불러오기",
            str(initial_dir),
            "Images (*.png *.jpg *.jpeg *.bmp)",
            options=QFileDialog.Option.DontUseNativeDialog
        )
        
        if not file_paths:
            return
            
        from shutil import copy2
        screenshots_dir = DATA_DIR / "screenshots"
        
        added_count = 0
        for path in file_paths:
            try:
                src_path = Path(path)
                
                # Check if file is already in screenshots dir to avoid overwriting or duplication logic
                # If it's already in the target dir, just use it directly
                if src_path.parent.resolve() == screenshots_dir.resolve():
                    dst_path = src_path
                else:
                    # Copy external file
                    count = len(self._captured_screenshots) + 1
                    dst_path = screenshots_dir / f"loaded_{count:03d}_{src_path.name}"
                    copy2(src_path, dst_path)
                
                # Check if already in list to prevent duplicates
                if str(dst_path) not in self._captured_screenshots:
                    self._captured_screenshots.append(str(dst_path))
                    count_idx = len(self._captured_screenshots) # 1-based index for UI
                    
                    if self.captured_cards_panel:
                        self.captured_cards_panel.add_screenshot_thumbnail(str(dst_path), count_idx)
                    
                    added_count += 1
                    logger.info(f"Loaded image: {dst_path}")
                else:
                    logger.info(f"Skipped duplicate image: {dst_path}")
                    
            except Exception as e:
                logger.error(f"Failed to load image {path}: {e}")
        
        if self.captured_cards_panel:
            self.captured_cards_panel.update_capture_count(len(self._captured_screenshots))
            
        if self.overlay:
            self.overlay.update_status(f"{added_count}장 불러옴 (총 {len(self._captured_screenshots)}장)", False)

    def _remove_captured_image(self, index: int) -> None:
        """Remove a captured screenshot from memory and disk."""
        if not hasattr(self, '_captured_screenshots') or not self._captured_screenshots:
            return
            
        # Convert 1-based index to 0-based
        list_idx = index - 1
        
        if 0 <= list_idx < len(self._captured_screenshots):
            path = self._captured_screenshots[list_idx]
            
            # Remove file if it exists
            if path and Path(path).exists():
                try:
                    Path(path).unlink()
                    logger.info(f"Removed screenshot: {path}")
                except Exception as e:
                    logger.error(f"Failed to delete file {path}: {e}")
            
            # Remove from list
            self._captured_screenshots.pop(list_idx)
            
            # Refresh UI (rebuild list to keep indices correct)
            # This is a bit heavy but safe. For a better UX, we'd remove just the widget.
            # But currently `CapturedCardsPanel` handles indices in the label.
            # For simplicity, we'll reload the thumbnails.
            # But wait, CapturedCardsPanel.add_screenshot_thumbnail just adds to layout.
            # We need to clear and re-add to fix indices.
            
            # Reset UI
            if self.captured_cards_panel:
                # Clear all widgets in scroll area
                layout = self.captured_cards_panel.card_layout
                while layout.count() > 0:
                    item = layout.takeAt(0)
                    if item.widget():
                        item.widget().deleteLater()
                
                # Add stretch back - Removed because QGridLayout doesn't support it directly
                # and alignment is handled by setAlignment(AlignTop) in widgets.py
                # layout.addStretch()
                
                # Re-add all images
                for i, img_path in enumerate(self._captured_screenshots, start=1):
                    self.captured_cards_panel.add_screenshot_thumbnail(img_path, i)
                
                # Update count
                self.captured_cards_panel.update_capture_count(len(self._captured_screenshots))
                
            if self.overlay:
                self.overlay.update_status(f"이미지 삭제됨 (남은 수: {len(self._captured_screenshots)}장)", False)

    def _auto_capture_check(self) -> None:
        """Capture screen and save if PAGE NUMBER area changed."""
        # Cooldown check: Don't capture more than once every 2 seconds
        import time
        if hasattr(self, '_last_capture_time') and time.time() - self._last_capture_time < 2.0:
            return

        screenshot_img = None
        for window_name in ["하스스톤", "Hearthstone"]:
            screenshot_img = screenshot.capture_window(window_name)
            if screenshot_img is not None:
                break
        
        if screenshot_img is None:
            return
        
        # Crop to page number area (bottom center)
        # Width: 35% to 65%
        # Height: 80% to 90%
        w, h = screenshot_img.size
        left = int(w * 0.35)
        top = int(h * 0.80)
        right = int(w * 0.65)
        bottom = int(h * 0.90)
        
        page_area = screenshot_img.crop((left, top, right, bottom)).convert("L")
        
        if not hasattr(self, '_last_page_area'):
            self._last_page_area = page_area
            self._save_captured_image(screenshot_img)
            self._last_capture_time = time.time()
            return
            
        # Compare with last page area using ImageChops.difference
        from PIL import ImageChops
        diff = ImageChops.difference(page_area, self._last_page_area)
        
        # Get bounding box of non-zero difference
        bbox = diff.getbbox()
        
        if bbox:
            # Check number of changed pixels
            # Threshold increased to avoid noise/animation triggers
            
            # Binarize difference image (any difference > 15 becomes 255)
            # Increased threshold from 10 to 15 to ignore minor compression artifacts
            diff = diff.point(lambda p: 255 if p > 15 else 0)
            
            # Count white pixels
            histogram = diff.histogram()
            changed_pixels = histogram[255]
            
            # Increased pixel count threshold from 20 to 100
            # Page number change involves at least 100+ pixels changing
            if changed_pixels > 100: 
                logger.info(f"Page change detected (Changed Pixels: {changed_pixels}) - Capturing")
                self._last_page_area = page_area
                self._save_captured_image(screenshot_img)
                self._last_capture_time = time.time()
            else:
                # Minor noise
                pass
        else:
            # Exactly same
            pass
        
    def _save_captured_image(self, image) -> None:
        """Save captured image to disk and update UI."""
        screenshots_dir = DATA_DIR / "screenshots"
        screenshots_dir.mkdir(parents=True, exist_ok=True)
        
        count = len(self._captured_screenshots) + 1
        screenshot_path = screenshots_dir / f"capture_{count:03d}.png"
        screenshot.save_screenshot(image, str(screenshot_path))
        
        self._captured_screenshots.append(str(screenshot_path))
        
        logger.info(f"Auto-captured screenshot {count}: {screenshot_path}")
        
        if self.captured_cards_panel:
            self.captured_cards_panel.update_capture_count(count)
            self.captured_cards_panel.add_screenshot_thumbnail(str(screenshot_path), count)
        
        if self.overlay:
            self.overlay.update_status(f"자동 캡처됨: 총 {count}장", False)

    def _on_scan_requested(self) -> None:
        """Handle single manual scan request (Legacy, kept for signal compatibility)."""
        self._capture_screenshot()
    
    def _capture_screenshot(self) -> None:
        """Capture a single screenshot (Manual mode)."""
        if not hasattr(self, '_captured_screenshots'):
            self._captured_screenshots = []
            # Clean up old screenshots on first capture
            screenshots_dir = DATA_DIR / "screenshots"
            screenshots_dir.mkdir(parents=True, exist_ok=True)
            for old_file in screenshots_dir.glob("*.png"):
                old_file.unlink()
        
        screenshot_img = None
        for window_name in ["하스스톤", "Hearthstone"]:
            screenshot_img = screenshot.capture_window(window_name)
            if screenshot_img is not None:
                break
        
        if screenshot_img is None:
            logger.warning("Failed to capture Hearthstone window")
            if self.overlay:
                self.overlay.update_status("하스스톤 창을 찾을 수 없음", True)
            return
        
        import hashlib
        img_hash = hashlib.md5(screenshot_img.tobytes()).hexdigest()[:8]
        
        # Check for duplicates
        if hasattr(self, '_last_screenshot_hash') and self._last_screenshot_hash == img_hash:
            if self.overlay:
                self.overlay.update_status("중복된 이미지입니다 (페이지를 넘겨주세요)", True)
            return
        self._last_screenshot_hash = img_hash
        
        screenshots_dir = DATA_DIR / "screenshots"
        screenshot_path = screenshots_dir / f"capture_{len(self._captured_screenshots):03d}.png"
        screenshot.save_screenshot(screenshot_img, str(screenshot_path))
        
        self._captured_screenshots.append(str(screenshot_path))
        count = len(self._captured_screenshots)
        
        logger.info(f"Screenshot {count} saved: {screenshot_path}")
        
        if self.captured_cards_panel:
            self.captured_cards_panel.update_capture_count(count)
            self.captured_cards_panel.add_screenshot_thumbnail(str(screenshot_path), count)
        
        if self.overlay:
            self.overlay.update_status(f"캡처됨: 총 {count}장", False)
    
    def _analyze_collection(self, user_prompt: str = "") -> None:
        if not hasattr(self, '_captured_screenshots') or not self._captured_screenshots:
            logger.warning("No screenshots to analyze")
            if self.overlay:
                self.overlay.update_status("분석할 스크린샷 없음", True)
            return
        
        if not self.gemini_analyzer:
            logger.warning("Gemini analyzer not available")
            if self.overlay:
                self.overlay.update_status("AI 분석기 없음", True)
            return
        
        if self.captured_cards_panel:
            self.captured_cards_panel.set_analyzing_state(True)
            
        if self.overlay:
            status_msg = "AI 분석 요청 중..."
            if user_prompt:
                status_msg = f"AI 분석 요청 중... (프롬프트: {user_prompt[:30]}...)" if len(user_prompt) > 30 else f"AI 분석 요청 중... (프롬프트: {user_prompt})"
            self.overlay.update_status(status_msg, False)
        
        import threading
        
        screenshots = self._captured_screenshots.copy()
        gemini = self.gemini_analyzer
        panel = self.captured_cards_panel
        rec_panel = self.recommendation_panel
        overlay = self.overlay
        prompt = user_prompt
        
        def analyze():
            try:
                logger.info(f"Analyzing {len(screenshots)} screenshots with Gemini... (prompt: {prompt})")
                if overlay:
                    from PyQt6.QtCore import QTimer
                    QTimer.singleShot(0, lambda: overlay.update_status(f"AI 분석 진행 중... (이미지 {len(screenshots)}장)", False))
                
                result = gemini.analyze_multiple_images(screenshots, user_prompt=prompt)
                logger.info(f"Gemini analysis result: {result}")
                
                detected = result.get("detected_cards", [])
                
                # Prepare recommendation data
                rec = result.get("recommended_deck")
                if rec:
                    logger.info(f"Recommended deck: {rec.get('name')} ({rec.get('class')})")
                    
                    core_cards = rec.get("core_cards", [])
                    if core_cards and isinstance(core_cards[0], dict):
                        core_cards_list = [c.get("name") for c in core_cards]
                        core_cards_with_reason = core_cards
                    else:
                        core_cards_list = core_cards
                        core_cards_with_reason = [{"name": c, "reason": ""} for c in core_cards]
                    
                    deck_list = rec.get("deck_list", [])
                    missing_from_deck = [c for c in deck_list if not c.get("owned", True)]
                    
                    ai_recommendation = {
                        "deck_name": f"AI 추천: {rec.get('name', '추천 덱')}",
                        "class": rec.get("class", "Unknown"),
                        "archetype": rec.get("archetype", ""),
                        "win_rate": 0.0,
                        "coverage": 1.0,
                        "missing_cards": [{"card": {"name": c.get("name")}, "quantity_needed": c.get("count", 1), "rarity": "Unknown", "dust_cost": 0} for c in missing_from_deck],
                        "total_dust_cost": 0,
                        "strategy": rec.get("strategy", ""),
                        "core_cards": core_cards_list if core_cards else [],
                        "core_cards_with_reason": core_cards_with_reason if core_cards else [],
                        "recommendation_reason": rec.get("recommendation_reason", ""),
                        "detected_cards": detected,
                        "analysis_summary": result.get("analysis_summary", ""),
                        "total_unique_cards": result.get("total_unique_cards", len(detected)),
                        "deck_list": deck_list,
                        "deck_total_cards": rec.get("total_cards", 30),
                        "deck_owned_count": rec.get("owned_cards_count", 0),
                        "deck_missing_count": rec.get("missing_cards_count", 0),
                    }
                    
                    # Save analysis result to JSON
                    try:
                        import json
                        from datetime import datetime
                        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                        save_dir = DATA_DIR / "scans"
                        save_dir.mkdir(parents=True, exist_ok=True)
                        save_path = save_dir / f"analysis_{timestamp}.json"
                        
                        save_data = {
                            "timestamp": timestamp,
                            "detected_cards": detected,
                            "gemini_raw_result": result,
                            "recommendation": ai_recommendation
                        }
                        
                        with open(save_path, "w", encoding="utf-8") as f:
                            json.dump(save_data, f, ensure_ascii=False, indent=2)
                        
                        logger.info(f"Analysis result saved to: {save_path}")
                    except Exception as e:
                        logger.error(f"Failed to save analysis result: {e}")
                    
                    # Emit signal to update UI in main thread
                    if overlay:
                        overlay.analysis_finished.emit(ai_recommendation)
                else:
                    if overlay:
                        overlay.analysis_failed.emit("추천 덱 정보가 없습니다.")
                    
            except Exception as e:
                logger.exception("Collection analysis failed")
                if overlay:
                    overlay.analysis_failed.emit(str(e))
            finally:
                # Ensure UI is restored
                if panel:
                    from PyQt6.QtCore import QTimer
                    QTimer.singleShot(0, lambda: panel.set_analyzing_state(False))
        
        thread = threading.Thread(target=analyze, daemon=True)
        thread.start()
    
    def _display_ai_recommendation(self, recommendation: dict) -> None:
        """Display AI-generated deck recommendation in the UI."""
        try:
            if not self.recommendation_panel:
                logger.warning("Recommendation panel missing")
                return
            
            logger.info("Updating recommendation panel UI...")
            self.recommendation_panel.recommendations = [recommendation]
            self.recommendation_panel.display_recommendations()
            
            if self.overlay:
                self.overlay.switch_panel(0)
            
            logger.info(f"Displayed AI recommendation: {recommendation.get('deck_name')}")
            
        except Exception as e:
            logger.exception(f"Failed to display recommendation: {e}")
            if self.overlay:
                self.overlay.update_status(f"결과 표시 실패: {e}", True)
    
    def run(self) -> int:
        """
        Run the application.
        
        Shows overlay window, starts hotkey listener, and enters Qt event loop.
        
        Returns:
            Exit code (0 for success)
        """
        try:
            logger.info("Starting application event loop...")
            
            # Show overlay window
            if self.overlay:
                self.overlay.show()
                logger.info("Overlay window shown")
            
            # Start hotkey listener
            if self.hotkey_manager:
                self.hotkey_manager.start()
                logger.info("Hotkey listener started")
            
            # Defer initial recommendations load (non-blocking)
            # from PyQt6.QtCore import QTimer
            # QTimer.singleShot(100, self._load_recommendations)
            
            # Enter Qt event loop
            return self.exec()
            
        except Exception as e:
            logger.exception("Application error")
            self._show_error_dialog(
                "Application Error",
                f"An error occurred:\n\n{e}\n\n"
                "Check the logs for more details."
            )
            return 1
    
    def _show_error_dialog(self, title: str, message: str) -> None:
        """
        Show error dialog to user.
        
        Args:
            title: Dialog title
            message: Error message
        """
        try:
            QMessageBox.critical(None, title, message)
        except Exception as e:
            logger.error(f"Failed to show error dialog: {e}")
            print(f"{title}: {message}", file=sys.stderr)
    
    def cleanup(self) -> None:
        """
        Perform graceful shutdown.
        
        Closes all resources in reverse order of initialization:
        - Stop hotkey manager
        - Close database
        - Clean up services
        """
        logger.info("Starting application shutdown...")
        
        try:
            # Stop hotkey manager
            if self.hotkey_manager:
                logger.info("Stopping hotkey manager...")
                self.hotkey_manager.stop()
            
            # Close database
            if self.database:
                logger.info("Closing database...")
                self.database.close()
            
            logger.info("Application shutdown complete")
            
        except Exception as e:
            logger.exception("Error during shutdown")


def main() -> int:
    """
    Main entry point for the application.
    
    Parses command-line arguments and dispatches to appropriate handler:
    - --version: Show version info
    - --setup: Initial setup
    - --refresh-meta: Update meta decks
    - --scan-collection: OCR collection scan
    - --test-overlay: Test overlay display
    - (default): Launch overlay
    
    Returns:
        Exit code (0 for success, 1 for failure)
    """
    # Setup logging first
    setup_logging()
    
    # Parse arguments
    parser = argparse.ArgumentParser(
        description=f"{APP_NAME} - Meta deck recommendations & collection management",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python main.py                  # Launch overlay
  python main.py --setup          # Initial setup
  python main.py --refresh-meta   # Update meta decks
  python main.py --scan-collection # Scan collection
  python main.py --version        # Show version
        """
    )
    
    parser.add_argument(
        "--setup",
        action="store_true",
        help="Perform initial setup (download cards, create database)"
    )
    parser.add_argument(
        "--refresh-meta",
        action="store_true",
        help="Refresh meta deck data from HSReplay"
    )
    parser.add_argument(
        "--scan-collection",
        action="store_true",
        help="Scan Hearthstone collection using OCR"
    )
    parser.add_argument(
        "--test-overlay",
        action="store_true",
        help="Test overlay display with sample data"
    )
    parser.add_argument(
        "--version",
        action="store_true",
        help="Show version information"
    )
    
    args = parser.parse_args()
    
    # Handle version flag
    if args.version:
        show_version()
        return 0
    
    # Handle setup
    if args.setup:
        return setup()
    
    # Handle meta refresh
    if args.refresh_meta:
        return refresh_meta()
    
    # Handle collection scan
    if args.scan_collection:
        return scan_collection()
    
    # Default: Launch overlay
    try:
        logger.info("Launching application...")
        
        # Create application
        app = HearthstoneDeckHelper(sys.argv)
        
        # Register cleanup on exit
        atexit.register(app.cleanup)
        
        # Initialize components
        if not app.initialize():
            logger.error("Application initialization failed")
            return 1
        
        # Run application
        return app.run()
        
    except Exception as e:
        logger.exception("Fatal application error")
        print(f"Fatal error: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
