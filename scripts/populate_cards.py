#!/usr/bin/env python3
"""
Script to download Hearthstone card data from HearthstoneJSON API
and populate the SQLite database.

Usage:
    python scripts/populate_cards.py              # Use cached data if available
    python scripts/populate_cards.py --force      # Force redownload
"""
import sys
import json
import logging
import time
import argparse
from pathlib import Path
from typing import List, Dict, Any, Optional
from urllib.request import urlopen
from urllib.error import URLError

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from models.card import Card
from models.database import Database
from config import DATABASE_PATH, DATA_DIR


# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Constants
HEARTHSTONE_JSON_URL = "https://api.hearthstonejson.com/v1/latest/enUS/cards.collectible.json"
CARD_IMAGE_URL_TEMPLATE = "https://art.hearthstonejson.com/v1/render/latest/enUS/256x/{id}.png"
CACHE_DIR = DATA_DIR / "cache"
CACHE_FILE = CACHE_DIR / "cards.json"

# Class name mapping from API format to display format
CLASS_MAPPING = {
    "NEUTRAL": "Neutral",
    "DRUID": "Druid",
    "HUNTER": "Hunter",
    "MAGE": "Mage",
    "PALADIN": "Paladin",
    "PRIEST": "Priest",
    "ROGUE": "Rogue",
    "SHAMAN": "Shaman",
    "WARLOCK": "Warlock",
    "WARRIOR": "Warrior",
    "DEMONHUNTER": "Demon Hunter",
}


def download_cards(force: bool = False) -> List[Dict[str, Any]]:
    """
    Download card data from HearthstoneJSON API with retry logic.
    
    Uses local cache if available and force=False.
    
    Args:
        force: If True, ignore cache and redownload
        
    Returns:
        List of card dictionaries from API
        
    Raises:
        ValueError: If JSON is invalid
        RuntimeError: If download fails after retries
    """
    # Check cache first
    if not force and CACHE_FILE.exists():
        logger.info(f"Loading cards from cache: {CACHE_FILE}")
        try:
            with open(CACHE_FILE, 'r', encoding='utf-8') as f:
                return json.load(f)
        except (json.JSONDecodeError, IOError) as e:
            logger.warning(f"Cache load failed: {e}. Redownloading...")
    
    logger.info(f"Downloading cards from {HEARTHSTONE_JSON_URL}")
    
    max_retries = 3
    retry_count = 0
    
    while retry_count < max_retries:
        try:
            with urlopen(HEARTHSTONE_JSON_URL, timeout=30) as response:
                data = response.read().decode('utf-8')
                cards = json.loads(data)
                
                if not isinstance(cards, list):
                    raise ValueError("API response is not a list of cards")
                
                logger.info(f"Successfully downloaded {len(cards)} cards")
                
                # Save to cache
                CACHE_DIR.mkdir(parents=True, exist_ok=True)
                with open(CACHE_FILE, 'w', encoding='utf-8') as f:
                    json.dump(cards, f)
                logger.info(f"Cached cards to {CACHE_FILE}")
                
                return cards
                
        except URLError as e:
            retry_count += 1
            if retry_count < max_retries:
                logger.warning(f"Network error (attempt {retry_count}/{max_retries}): {e}. Retrying...")
                time.sleep(2 ** retry_count)  # Exponential backoff
            else:
                raise RuntimeError(f"Failed to download cards after {max_retries} attempts: {e}")
        except json.JSONDecodeError as e:
            raise ValueError(f"Invalid JSON from API: {e}")


def normalize_class_name(api_class: str) -> str:
    """
    Normalize card class name from API format to display format.
    
    Args:
        api_class: Class name from API (e.g., "NEUTRAL")
        
    Returns:
        Normalized class name (e.g., "Neutral")
    """
    return CLASS_MAPPING.get(api_class, api_class)


def parse_card_data(api_card: Dict[str, Any]) -> Optional[Card]:
    """
    Parse API card data into Card instance.
    
    Validates required fields and maps API fields to Card model.
    
    Args:
        api_card: Card dictionary from API
        
    Returns:
        Card instance or None if required fields are missing
    """
    required_fields = ['id', 'name', 'cost', 'rarity', 'cardClass', 'set', 'type']
    
    # Check for required fields
    for field in required_fields:
        if field not in api_card:
            logger.warning(f"Skipping card: missing required field '{field}'")
            return None
    
    try:
        card_id = api_card['id']
        name = api_card['name']
        cost = int(api_card['cost'])
        rarity = api_card['rarity']
        card_class = normalize_class_name(api_card['cardClass'])
        card_set = api_card['set']
        card_type = api_card['type']
        image_url = CARD_IMAGE_URL_TEMPLATE.format(id=card_id)
        
        return Card(
            id=card_id,
            name=name,
            cost=cost,
            rarity=rarity,
            card_class=card_class,
            card_set=card_set,
            collectible=True,  # Always True for .collectible.json
            card_type=card_type,
            image_url=image_url,
        )
    except (KeyError, ValueError, TypeError) as e:
        logger.warning(f"Skipping card {api_card.get('id', 'UNKNOWN')}: {e}")
        return None


def populate_database(cards_data: List[Dict[str, Any]]) -> tuple:
    """
    Parse card data and insert into database.
    
    Args:
        cards_data: List of card dictionaries from API
        
    Returns:
        Tuple of (inserted_count, skipped_count, error_count)
    """
    logger.info(f"Processing {len(cards_data)} cards for database insertion")
    
    cards_to_insert = []
    skipped_count = 0
    error_count = 0
    
    # Parse all cards
    for api_card in cards_data:
        try:
            card = parse_card_data(api_card)
            if card:
                cards_to_insert.append(card)
            else:
                skipped_count += 1
        except Exception as e:
            logger.error(f"Error processing card {api_card.get('id', 'UNKNOWN')}: {e}")
            error_count += 1
    
    # Insert into database
    if cards_to_insert:
        try:
            db = Database(str(DATABASE_PATH))
            db.create_tables()
            db.insert_cards(cards_to_insert)
            db.close()
            logger.info(f"Successfully inserted {len(cards_to_insert)} cards into database")
            return len(cards_to_insert), skipped_count, error_count
        except Exception as e:
            logger.error(f"Database error: {e}")
            raise RuntimeError(f"Failed to populate database: {e}")
    else:
        logger.warning("No valid cards to insert")
        return 0, skipped_count, error_count


def print_statistics(total_fetched: int, inserted: int, skipped: int, 
                     errors: int, elapsed_time: float) -> None:
    """
    Print formatted statistics report.
    
    Args:
        total_fetched: Total cards fetched from API
        inserted: Cards successfully inserted
        skipped: Cards skipped due to missing fields
        errors: Cards with processing errors
        elapsed_time: Total execution time in seconds
    """
    print("\n" + "=" * 50)
    print("Card Database Population Complete")
    print("=" * 50)
    print(f"Total cards fetched:  {total_fetched}")
    print(f"Cards inserted:       {inserted}")
    print(f"Cards skipped:        {skipped} (missing required fields)")
    print(f"Errors:               {errors}")
    print(f"Time taken:           {elapsed_time:.1f} seconds")
    print("=" * 50 + "\n")


def main() -> int:
    """
    Main entry point for the script.
    
    Orchestrates download, parsing, and database population.
    
    Returns:
        Exit code (0 for success, 1 for failure)
    """
    parser = argparse.ArgumentParser(
        description="Download Hearthstone cards and populate database"
    )
    parser.add_argument(
        '--force',
        action='store_true',
        help='Force redownload even if cache exists'
    )
    
    args = parser.parse_args()
    
    start_time = time.time()
    
    try:
        # Download cards
        cards_data = download_cards(force=args.force)
        
        # Populate database
        inserted, skipped, errors = populate_database(cards_data)
        
        # Calculate statistics
        elapsed_time = time.time() - start_time
        
        # Print report
        print_statistics(
            total_fetched=len(cards_data),
            inserted=inserted,
            skipped=skipped,
            errors=errors,
            elapsed_time=elapsed_time
        )
        
        logger.info("Card population completed successfully")
        return 0
        
    except Exception as e:
        logger.error(f"Fatal error: {e}")
        print(f"\nError: {e}\n", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
