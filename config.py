"""
Configuration constants for Hearthstone Deck Helper
"""
from pathlib import Path

# Project root directory
PROJECT_ROOT = Path(__file__).parent.absolute()

# Data directories
DATA_DIR = PROJECT_ROOT / "data"
IMAGES_DIR = DATA_DIR / "images"
CARDS_DIR = IMAGES_DIR / "cards"
SCAN_DATA_DIR = DATA_DIR / "scans"

# Database configuration
DATABASE_PATH = DATA_DIR / "hearthstone_deck_helper.db"
DB_PATH = DATABASE_PATH  # Alias for backwards compatibility

# Collection configuration
COLLECTION_FILE = DATA_DIR / "collection.json"
COLLECTION_JSON_PATH = COLLECTION_FILE  # Alias for backwards compatibility

# Card images directory
CARD_IMAGES_DIR = CARDS_DIR  # Alias for backwards compatibility

# API endpoints
HSREPLAY_API_URL = "https://api.hsreplay.net/v1"
HSREPLAY_CARDS_URL = "https://api.hsreplay.net/v1/cards"

# Meta deck cache TTL (Time To Live) in seconds
META_CACHE_TTL = 3600

# Hotkey Settings
HOTKEY_TOGGLE_OVERLAY = "ctrl+shift+h"
HOTKEY_REFRESH_RECOMMENDATIONS = "ctrl+shift+r"
HOTKEY_QUIT_APPLICATION = "ctrl+shift+q"
HOTKEY_SCAN_COLLECTION = "ctrl+shift+s"
HOTKEY_SCAN_DECK = "ctrl+shift+d"

# Overlay settings
OVERLAY_DEFAULT_X = 100
OVERLAY_DEFAULT_Y = 100
OVERLAY_DEFAULT_WIDTH = 500
OVERLAY_DEFAULT_HEIGHT = 800
OVERLAY_OPACITY = 0.9

# Screen capture settings
SCREEN_CAPTURE_REGION = {
    "top": 0,
    "left": 0,
    "width": 1920,
    "height": 1080,
}

# OCR settings
OCR_LANGUAGE = "eng"
OCR_CONFIDENCE_THRESHOLD = 0.7

# Incremental scan settings
DUPLICATE_Y_TOLERANCE = 50  # pixels
DUPLICATE_TIME_WINDOW = 2000  # milliseconds
SCAN_AUTO_SAVE_INTERVAL = 5  # cards detected before auto-save

# Logging configuration
LOG_LEVEL = "INFO"
LOG_FILE = DATA_DIR / "hearthstone_deck_helper.log"

# Application settings
APP_NAME = "하스스톤 덱 헬퍼"
APP_VERSION = "0.1.0"

# Card embedding configuration
EMBEDDING_CACHE_PATH = DATA_DIR / "card_embeddings.pkl"
EMBEDDING_DIMENSION = 128
EMBEDDING_CACHE_VERSION = "1.0"
