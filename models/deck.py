"""
Deck dataclass for Hearthstone decks.
"""
from dataclasses import dataclass, field, asdict
from typing import Dict, Any, List, Tuple, Optional
from models.card import Card


@dataclass
class Deck:
    """
    Represents a Hearthstone deck with cards and metadata.
    
    Attributes:
        name: Deck name
        deck_code: Deck code for sharing
        class_name: Hearthstone class (Mage, Warrior, etc.)
        cards: List of (Card, quantity) tuples
        win_rate: Optional win rate percentage
        play_rate: Optional play rate percentage
        archetype: Optional deck archetype classification
    """
    name: str
    deck_code: str
    class_name: str
    cards: List[Tuple[Card, int]] = field(default_factory=list)
    win_rate: Optional[float] = None
    play_rate: Optional[float] = None
    archetype: Optional[str] = None

    def card_count(self) -> int:
        """
        Calculate total number of cards in deck.
        
        Returns:
            Total card count (sum of all quantities)
        """
        return sum(quantity for _, quantity in self.cards)

    def dust_cost(self) -> int:
        """
        Calculate total dust cost to craft all cards in deck.
        
        Dust costs by rarity:
        - Common: 40
        - Rare: 100
        - Epic: 400
        - Legendary: 1600
        
        Returns:
            Total dust cost
        """
        dust_costs = {
            "Common": 40,
            "Rare": 100,
            "Epic": 400,
            "Legendary": 1600,
        }
        
        total_dust = 0
        for card, quantity in self.cards:
            dust_per_card = dust_costs.get(card.rarity, 0)
            total_dust += dust_per_card * quantity
        
        return total_dust

    def to_dict(self) -> Dict[str, Any]:
        """
        Convert deck to dictionary for JSON serialization.
        
        Returns:
            Dictionary representation of the deck
        """
        return {
            "name": self.name,
            "deck_code": self.deck_code,
            "class_name": self.class_name,
            "cards": [
                {"card": card.to_dict(), "quantity": quantity}
                for card, quantity in self.cards
            ],
            "win_rate": self.win_rate,
            "play_rate": self.play_rate,
            "archetype": self.archetype,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Deck":
        """
        Create a Deck instance from a dictionary.
        
        Args:
            data: Dictionary containing deck data
            
        Returns:
            Deck instance
        """
        cards = [
            (Card.from_dict(item["card"]), item["quantity"])
            for item in data.get("cards", [])
        ]
        
        return cls(
            name=data["name"],
            deck_code=data["deck_code"],
            class_name=data["class_name"],
            cards=cards,
            win_rate=data.get("win_rate"),
            play_rate=data.get("play_rate"),
            archetype=data.get("archetype"),
        )
