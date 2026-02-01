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
        
        logger.info("Signal connections established")
    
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
