"""
Card dataclass for Hearthstone cards.
"""
from dataclasses import dataclass, asdict
from typing import Dict, Any, Optional


@dataclass
class Card:
    """
    Represents a Hearthstone card with all its properties.
    
    Attributes:
        id: Unique card identifier (e.g., "CS2_189")
        name: Card name
        cost: Mana cost
        rarity: Card rarity (Common, Rare, Epic, Legendary)
        card_class: Card class (Mage, Warrior, Neutral, etc.)
        card_set: Card set (Classic, etc.)
        collectible: Whether the card is collectible
        card_type: Card type (Minion, Spell, Weapon, Hero)
        image_url: URL to card image
        text: Card effect description
        attack: Minion attack value
        health: Minion health value
        keywords: JSON array of keywords (e.g., Charge, Taunt)
        tribe: Race/tribe for synergy (e.g., Beast, Mech)
        mechanics: JSON array of mechanics
    """
    id: str
    name: str
    cost: int
    rarity: str
    card_class: str
    card_set: str
    collectible: bool
    card_type: str
    image_url: str
    text: Optional[str] = None
    attack: Optional[int] = None
    health: Optional[int] = None
    keywords: Optional[str] = None
    tribe: Optional[str] = None
    mechanics: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        """
        Convert card to dictionary for JSON serialization.
        
        Returns:
            Dictionary representation of the card
        """
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Card":
        """
        Create a Card instance from a dictionary.
        
        Args:
            data: Dictionary containing card data
            
        Returns:
            Card instance
        """
        return cls(
            id=data["id"],
            name=data["name"],
            cost=data["cost"],
            rarity=data["rarity"],
            card_class=data["card_class"],
            card_set=data["card_set"],
            collectible=data["collectible"],
            card_type=data["card_type"],
            image_url=data["image_url"],
        )
