"""
Deck code parser utility for Hearthstone deck codes.

Provides functions to parse and encode Hearthstone deck codes using the
hearthstone library's deckstrings module. Integrates with the Deck and Card models.
"""
import logging
from typing import Dict, Any, List, Tuple, Optional
from hearthstone.deckstrings import Deck as DeckString
from models.deck import Deck
from models.card import Card
from models.database import Database


logger = logging.getLogger(__name__)


def parse_deck_code(deck_code: str) -> Dict[str, Any]:
    """
    Parse a Hearthstone deck code into its components.
    
    Decodes a Hearthstone deck code string and extracts card IDs, quantities,
    hero IDs, and format information.
    
    Args:
        deck_code: Deck code string (e.g., "AAECAa0GBt7OA...")
    
    Returns:
        Dictionary with keys:
            - 'cards': List[Tuple[str, int]] - List of (card_id, quantity) tuples
            - 'heroes': List[str] - List of hero card IDs
            - 'format': int - Format code (1=Wild, 2=Standard)
    
    Raises:
        ValueError: If deck code is invalid, empty, or cannot be decoded
        
    Example:
        >>> result = parse_deck_code("AAECAa0GBt7OA...")
        >>> print(result['cards'])  # [('CS2_189', 2), ('CS2_191', 1), ...]
        >>> print(result['format'])  # 2 (Standard)
    """
    if not deck_code or not isinstance(deck_code, str):
        raise ValueError("Deck code must be a non-empty string")
    
    deck_code = deck_code.strip()
    if not deck_code:
        raise ValueError("Deck code cannot be empty or whitespace-only")
    
    try:
        deck_string = DeckString.from_deckstring(deck_code)
    except Exception as e:
        logger.error(f"Failed to decode deck code '{deck_code}': {e}")
        raise ValueError(f"Invalid deck code format: {e}")
    
    # Extract cards with quantities
    cards: List[Tuple[str, int]] = []
    
    # Process cards from the deck string
    # The DeckString object has cards attribute which is a dict of {card_id: quantity}
    if hasattr(deck_string, 'cards') and deck_string.cards:
        for card_id, quantity in deck_string.cards.items():
            cards.append((str(card_id), quantity))
    
    # Extract heroes
    heroes: List[str] = []
    if hasattr(deck_string, 'heroes') and deck_string.heroes:
        heroes = [str(hero_id) for hero_id in deck_string.heroes]
    
    # Extract format (1=Wild, 2=Standard)
    format_code = 2  # Default to Standard
    if hasattr(deck_string, 'format'):
        format_code = deck_string.format
    
    logger.info(f"Successfully parsed deck code: {len(cards)} cards, format={format_code}")
    
    return {
        'cards': cards,
        'heroes': heroes,
        'format': format_code,
    }


def encode_deck_code(
    cards: List[Tuple[str, int]],
    heroes: List[str],
    format: int = 2
) -> str:
    """
    Encode card list and heroes into a Hearthstone deck code.
    
    Takes a list of cards with quantities and hero IDs, and encodes them
    into a shareable deck code string.
    
    Args:
        cards: List of (card_id, quantity) tuples
        heroes: List of hero card IDs
        format: Format code (1=Wild, 2=Standard, default=2)
    
    Returns:
        Encoded deck code string (e.g., "AAECAa0GBt7OA...")
    
    Raises:
        ValueError: If cards list is empty, invalid format, or encoding fails
        
    Example:
        >>> cards = [('CS2_189', 2), ('CS2_191', 1)]
        >>> heroes = ['HERO_01']
        >>> code = encode_deck_code(cards, heroes, format=2)
        >>> print(code)  # "AAECAa0GBt7OA..."
    """
    if not cards:
        raise ValueError("Cards list cannot be empty")
    
    if format not in (1, 2):
        raise ValueError(f"Invalid format: {format}. Must be 1 (Wild) or 2 (Standard)")
    
    if not heroes:
        raise ValueError("Heroes list cannot be empty")
    
    try:
        # Convert card IDs to integers
        cards_dict = {}
        for card_id, quantity in cards:
            try:
                card_id_int = int(card_id)
            except (ValueError, TypeError):
                raise ValueError(f"Invalid card ID: {card_id}. Must be convertible to integer")
            
            if quantity < 1 or quantity > 2:
                raise ValueError(f"Invalid quantity for card {card_id}: {quantity}. Must be 1 or 2")
            
            cards_dict[card_id_int] = quantity
        
        # Convert hero IDs to integers
        heroes_list = []
        for hero_id in heroes:
            try:
                hero_id_int = int(hero_id)
                heroes_list.append(hero_id_int)
            except (ValueError, TypeError):
                raise ValueError(f"Invalid hero ID: {hero_id}. Must be convertible to integer")
        
        # Create DeckString and encode
        deck_string = DeckString(heroes=heroes_list, cards=cards_dict, format=format)
        encoded = deck_string.to_deckstring()
        
        logger.info(f"Successfully encoded deck code: {len(cards)} cards, format={format}")
        return encoded
        
    except ValueError as e:
        logger.error(f"Failed to encode deck code: {e}")
        raise
    except Exception as e:
        logger.error(f"Unexpected error encoding deck code: {e}")
        raise ValueError(f"Failed to encode deck code: {e}")


def deck_code_to_deck(
    deck_code: str,
    database: Database,
    name: str = ""
) -> Deck:
    """
    Parse a deck code and create a Deck object with Card objects from database.
    
    Decodes a deck code and looks up each card in the database to create
    a fully populated Deck object with Card instances.
    
    Args:
        deck_code: Deck code string to parse
        database: Database instance for card lookups
        name: Optional deck name (defaults to empty string)
    
    Returns:
        Deck instance with cards populated from database
    
    Raises:
        ValueError: If deck code is invalid
        RuntimeError: If cards are missing from database
        
    Example:
        >>> db = Database("cards.db")
        >>> deck = deck_code_to_deck("AAECAa0GBt7OA...", db, name="My Deck")
        >>> print(deck.name)  # "My Deck"
        >>> print(len(deck.cards))  # Number of unique cards
    """
    # Parse the deck code
    parsed = parse_deck_code(deck_code)
    cards_data = parsed['cards']
    heroes = parsed['heroes']
    format_code = parsed['format']
    
    # Look up cards in database
    deck_cards: List[Tuple[Card, int]] = []
    missing_cards = []
    
    for card_id, quantity in cards_data:
        card = database.get_card(card_id)
        if card is None:
            missing_cards.append(card_id)
            logger.warning(f"Card not found in database: {card_id}")
        else:
            deck_cards.append((card, quantity))
    
    if missing_cards:
        error_msg = f"Missing cards in database: {', '.join(missing_cards)}"
        logger.error(error_msg)
        raise RuntimeError(error_msg)
    
    # Determine class from heroes (if available)
    class_name = "Unknown"
    if heroes:
        # Hero IDs map to classes - this is a simplified mapping
        # In production, you'd look this up from the database
        hero_to_class = {
            "HERO_01": "Warrior",
            "HERO_02": "Shaman",
            "HERO_03": "Rogue",
            "HERO_04": "Paladin",
            "HERO_05": "Priest",
            "HERO_06": "Warlock",
            "HERO_07": "Mage",
            "HERO_08": "Druid",
            "HERO_09": "Hunter",
            "HERO_10": "Demon Hunter",
        }
        class_name = hero_to_class.get(heroes[0], "Unknown")
    
    # Create and return Deck object
    deck = Deck(
        name=name,
        deck_code=deck_code,
        class_name=class_name,
        cards=deck_cards,
    )
    
    logger.info(f"Created deck '{name}' with {len(deck_cards)} unique cards")
    return deck


def deck_to_deck_code(deck: Deck) -> str:
    """
    Convert a Deck object to a Hearthstone deck code string.
    
    Takes a Deck instance and encodes its cards into a shareable deck code.
    Extracts card IDs and quantities from the Deck's card list.
    
    Args:
        deck: Deck instance to encode
    
    Returns:
        Encoded deck code string
    
    Raises:
        ValueError: If deck has no cards or encoding fails
        
    Example:
        >>> deck = Deck(name="My Deck", deck_code="", class_name="Mage", cards=[...])
        >>> code = deck_to_deck_code(deck)
        >>> print(code)  # "AAECAa0GBt7OA..."
    """
    if not deck.cards:
        raise ValueError("Deck must contain at least one card")
    
    # Extract card IDs and quantities
    cards: List[Tuple[str, int]] = []
    for card, quantity in deck.cards:
        cards.append((card.id, quantity))
    
    # Map class name to hero ID (simplified mapping)
    class_to_hero = {
        "Warrior": "HERO_01",
        "Shaman": "HERO_02",
        "Rogue": "HERO_03",
        "Paladin": "HERO_04",
        "Priest": "HERO_05",
        "Warlock": "HERO_06",
        "Mage": "HERO_07",
        "Druid": "HERO_08",
        "Hunter": "HERO_09",
        "Demon Hunter": "HERO_10",
    }
    
    hero_id = class_to_hero.get(deck.class_name, "HERO_01")
    heroes = [hero_id]
    
    # Determine format (default to Standard)
    format_code = 2
    
    # Encode and return
    deck_code = encode_deck_code(cards, heroes, format=format_code)
    
    logger.info(f"Encoded deck '{deck.name}' to code: {deck_code}")
    return deck_code
