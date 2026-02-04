# pyright: ignore[reportMissingImports]
# basedpyright: ignore[reportMissingImports]

"""hearthstone_deck_helper.models.deck_builder_result

Result object returned by :class:`services.ai_deck_builder.AIDeckBuilder`.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Protocol, Tuple


class Card(Protocol):
    """Structural type for :class:`models.card.Card` (runtime value)."""

    id: str
    name: str
    cost: int
    rarity: str
    card_class: str
    card_type: str
    text: str | None
    tribe: str | None
    mechanics: str | None
    keywords: str | None


class Deck(Protocol):
    """Structural type for :class:`models.deck.Deck` (runtime value)."""

    name: str
    deck_code: str
    class_name: str
    cards: List[Tuple[Card, int]]

    def card_count(self) -> int: ...


@dataclass
class DeckBuilderResult:
    """Structured output for an AI-built deck."""

    deck: Deck
    deck_code: str
    quality_grade: str  # A-F
    quality_score: float  # 0-100
    mana_curve: Dict[int, int]  # {cost: count} (7 == 7+ bucket)
    curve_score: float  # 0-30
    synergy_score: float  # 0-40
    balance_score: float  # 0-30
    archetype: str  # "Aggro", "Midrange", "Control", "Combo"
    win_condition: str  # textual description
    top_synergies: List[Tuple[Card, Card, float]]  # top 5 card pairs
    build_time_ms: int
