"""hearthstone_deck_helper.services.deck_analyzer

Deck analysis + rule-based recommendation engine.

This module deliberately does NOT fetch live meta data.
It expects pre-scraped meta decks (e.g. from :class:`services.scraper.HSReplayScraper`).
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Any, Protocol

from models.card import Card
from models.deck import Deck
from services.collection_manager import CollectionManager
from utils.deck_code import parse_deck_code

logger = logging.getLogger(__name__)


_DUST_COSTS_BY_RARITY: dict[str, int] = {
    "Common": 40,
    "Rare": 100,
    "Epic": 400,
    "Legendary": 1600,
}


class _Database(Protocol):
    def get_card(self, card_id: str) -> Card | None:  # pragma: no cover
        ...


def _clamp01(v: float) -> float:
    return max(0.0, min(1.0, v))


def _norm_format(value: str) -> str:
    v = (value or "standard").strip().lower()
    if v in {"std", "standard"}:
        return "standard"
    if v in {"wild"}:
        return "wild"
    return v


def _norm_class(value: str | None) -> str | None:
    if not value:
        return None
    return value.strip().lower()


@dataclass(frozen=True)
class _Weights:
    win_rate: float = 0.4
    coverage: float = 0.4
    play_rate: float = 0.1
    inverse_dust_cost: float = 0.1


class DeckAnalyzer:
    """Analyze decks against a user's collection and recommend meta decks.

    Args:
        database: Database instance used for card lookups (must provide get_card(card_id)).
        collection_manager: CollectionManager containing owned card quantities.
    """

    def __init__(self, database: _Database, collection_manager: CollectionManager):
        self.database: _Database = database
        self.collection_manager: CollectionManager = collection_manager

        # Configurable scoring weights (can be overridden by callers).
        self.weights: _Weights = _Weights()

        # Optional budget constraint for missing-card crafting dust.
        # Callers can set this before calling get_recommendations().
        self.max_dust_cost: int | None = None

        # Caches to avoid re-parsing and repeated DB lookups.
        self._deck_cache: dict[str, Deck] = {}
        self._analysis_cache: dict[str, dict[str, Any]] = {}
        self._card_cache: dict[str, Card] = {}

        # Populated per get_recommendations() call, used by crafting priority.
        self._card_usage_counts: dict[str, int] = {}

    # ----------------------------
    # Public API
    # ----------------------------

    def analyze_deck(self, deck: Deck) -> dict[str, Any]:
        """Analyze a single deck against the user's collection.

        Returns:
            Dict with coverage, owned/missing cards, and dust required to complete.
        """

        cache_key = deck.deck_code or f"name:{deck.name}|class:{deck.class_name}|cards:{len(deck.cards)}"
        if cache_key in self._analysis_cache:
            return self._analysis_cache[cache_key]

        total_cards = deck.card_count() or 0
        if total_cards <= 0:
            analysis = {
                "coverage": 0.0,
                "owned_cards": 0,
                "total_cards": 0,
                "missing_cards": [],
                "total_dust_cost": 0,
            }
            self._analysis_cache[cache_key] = analysis
            return analysis

        missing_pairs = self.get_missing_cards(deck)
        missing_total_copies = sum(qty for _, qty in missing_pairs)
        owned_total_copies = total_cards - missing_total_copies
        coverage = owned_total_copies / total_cards

        missing_cards_payload: list[dict[str, Any]] = []
        for card, qty_needed in missing_pairs:
            rarity = getattr(card, "rarity", "Common") or "Common"
            dust_cost = _DUST_COSTS_BY_RARITY.get(rarity, 40) * qty_needed
            missing_cards_payload.append(
                {
                    "card": card,
                    "quantity_needed": qty_needed,
                    "rarity": rarity,
                    "dust_cost": dust_cost,
                }
            )

        analysis = {
            "coverage": _clamp01(float(coverage)),
            "owned_cards": int(owned_total_copies),
            "total_cards": int(total_cards),
            "missing_cards": missing_cards_payload,
            "total_dust_cost": int(self.calculate_crafting_cost(missing_pairs)),
        }

        self._analysis_cache[cache_key] = analysis
        return analysis

    def get_recommendations(
        self,
        meta_decks: list[dict[str, Any]],
        class_filter: str | None = None,
        format: str = "standard",
        limit: int = 5,
        max_missing_cards: int = 10,
    ) -> list[dict[str, Any]]:
        """Recommend top-N meta decks based on performance and collection fit.

        Implements a rule-based multi-criteria score:
            score = (win_rate * 0.4) + (coverage * 0.4) + (play_rate * 0.1) + (inverse_dust_cost * 0.1)
        """

        class_norm = _norm_class(class_filter)
        format_norm = _norm_format(format)
        limit = max(1, int(limit))
        max_missing_cards = max(0, int(max_missing_cards))

        # Pre-filter early to reduce work.
        filtered_meta = []
        for d in meta_decks or []:
            try:
                if class_norm and _norm_class(str(d.get("class") or "")) != class_norm:
                    continue

                deck_format = str(d.get("format") or "").strip().lower()
                if deck_format:
                    if format_norm == "standard" and "wild" in deck_format:
                        continue
                    if format_norm == "wild" and "standard" in deck_format:
                        continue

                filtered_meta.append(d)
            except Exception:
                continue

        logger.info(
            "Generating recommendations: %s meta decks (class=%s, format=%s)",
            len(filtered_meta),
            class_filter or "any",
            format_norm,
        )

        # Usage counts across candidate decks (for crafting priority).
        self._card_usage_counts = self._build_card_usage_counts(filtered_meta)

        # First pass with strict max_missing_cards, fallback pass if nothing qualifies.
        for attempt, missing_limit in enumerate(
            [max_missing_cards, max_missing_cards + 10, 30], start=1
        ):
            scored: list[dict[str, Any]] = []
            skipped_invalid = 0

            for deck_data in filtered_meta:
                deck_code = str(deck_data.get("deck_code") or "").strip()
                if not deck_code:
                    skipped_invalid += 1
                    logger.warning("Skipping meta deck with empty deck_code: %s", deck_data.get("name"))
                    continue

                try:
                    deck = self._deck_from_meta(deck_data)
                except Exception as e:
                    skipped_invalid += 1
                    logger.warning("Skipping meta deck due to parse/build error: %s (%s)", deck_data.get("name"), e)
                    continue

                analysis = self.analyze_deck(deck)
                missing_copies = sum(int(m.get("quantity_needed") or 0) for m in analysis.get("missing_cards", []))
                if missing_copies > missing_limit:
                    continue

                if self.max_dust_cost is not None:
                    try:
                        if int(analysis.get("total_dust_cost") or 0) > int(self.max_dust_cost):
                            continue
                    except Exception:
                        # If data is malformed, don't block recommendations.
                        pass

                score = float(self.calculate_deck_score(deck_data, analysis))
                reasons = self._build_reasons(deck_data, analysis)

                missing_pairs = [
                    (m["card"], int(m["quantity_needed"])) for m in analysis.get("missing_cards", [])
                ]
                crafting_priority = self.suggest_crafting_priority(missing_pairs)

                deck_cards = [card for card, _ in deck.cards]
                synergies = self._analyze_synergies(deck_cards)

                scored.append(
                    {
                        "deck_code": deck.deck_code,
                        "deck_name": deck_data.get("name") or deck.name,
                        "class": deck_data.get("class") or deck.class_name,
                        "win_rate": float(deck_data.get("win_rate") or 0.0),
                        "play_rate": float(deck_data.get("play_rate") or 0.0),
                        "coverage": float(analysis.get("coverage") or 0.0),
                        "owned_cards": int(analysis.get("owned_cards") or 0),
                        "total_cards": int(analysis.get("total_cards") or 0),
                        "missing_cards": analysis.get("missing_cards") or [],
                        "total_dust_cost": int(analysis.get("total_dust_cost") or 0),
                        "recommendation_score": score,
                        "reasons": reasons,
                        "crafting_priority": crafting_priority,
                        "synergies": synergies,
                    }
                )

            scored.sort(key=lambda x: x.get("recommendation_score", 0.0), reverse=True)
            topn = scored[:limit]

            logger.info(
                "Recommendations generated (attempt %s, max_missing=%s): %s returned, %s skipped_invalid",
                attempt,
                missing_limit,
                len(topn),
                skipped_invalid,
            )

            if topn:
                return topn

        # If still nothing, return an empty list.
        logger.warning("No buildable decks found after relaxing constraints")
        return []

    def calculate_deck_score(self, deck_data: dict[str, Any], analysis: dict[str, Any]) -> float:
        """Calculate recommendation score for a deck.

        Normalizes win_rate/play_rate from % to 0..1.
        Uses an inverse dust cost transform to prefer cheaper completions.
        """

        win_rate = float(deck_data.get("win_rate") or 0.0)
        play_rate = float(deck_data.get("play_rate") or 0.0)
        coverage = float(analysis.get("coverage") or 0.0)
        dust_cost = float(analysis.get("total_dust_cost") or 0.0)

        win_rate_n = _clamp01(win_rate / 100.0)
        play_rate_n = _clamp01(play_rate / 100.0)
        coverage_n = _clamp01(coverage)

        # 0 dust => 1.0, 2000 dust => ~0.5, 8000 dust => ~0.2
        inverse_dust_cost_n = _clamp01(1.0 / (1.0 + (dust_cost / 2000.0)))

        # Empty collection: prioritize affordability over collection fit.
        if len(getattr(self.collection_manager, "cards", {}) or {}) == 0:
            w = _Weights(win_rate=0.4, coverage=0.0, play_rate=0.1, inverse_dust_cost=0.5)
        else:
            w = self.weights
        score = (
            win_rate_n * w.win_rate
            + coverage_n * w.coverage
            + play_rate_n * w.play_rate
            + inverse_dust_cost_n * w.inverse_dust_cost
        )

        logger.debug(
            "Score calc for %s: win=%.3f cov=%.3f play=%.3f inv_dust=%.3f => %.3f",
            deck_data.get("name"),
            win_rate_n,
            coverage_n,
            play_rate_n,
            inverse_dust_cost_n,
            score,
        )

        return float(score)

    def get_missing_cards(self, deck: Deck) -> list[tuple[Card, int]]:
        """Identify unowned cards (or missing copies) for a deck.

        Returns:
            List of (Card, missing_quantity) tuples.
        """

        missing: list[tuple[Card, int]] = []
        for card, needed_qty in deck.cards:
            try:
                owned_qty = int(self.collection_manager.get_card_quantity(card.id) or 0)
            except Exception:
                owned_qty = 0
            missing_qty = max(0, int(needed_qty) - owned_qty)
            if missing_qty > 0:
                missing.append((card, missing_qty))
        return missing

    def calculate_crafting_cost(self, missing_cards: list[tuple[Card, int]]) -> int:
        """Calculate total dust required to craft missing cards."""

        total = 0
        for card, qty in missing_cards:
            rarity = getattr(card, "rarity", "Common") or "Common"
            total += _DUST_COSTS_BY_RARITY.get(rarity, 40) * int(qty)
        return int(total)

    def suggest_crafting_priority(self, missing_cards: list[tuple[Card, int]]) -> list[dict[str, Any]]:
        """Suggest crafting priority for missing cards.

        Heuristic logic:
        - Prefer cards that appear in more candidate meta decks.
        - Prefer class cards (approx. "staples") over neutral.
        - De-prioritize legendaries (explicitly pushed to end).
        - Sort by: (num_decks_using * card_power) / dust_cost
        """

        suggestions: list[dict[str, Any]] = []
        for card, qty_needed in missing_cards:
            rarity = getattr(card, "rarity", "Common") or "Common"
            dust_cost = _DUST_COSTS_BY_RARITY.get(rarity, 40)

            # Very rough proxy for "power".
            rarity_power = {"Common": 1.5, "Rare": 2.5, "Epic": 3.5, "Legendary": 4.0}.get(
                rarity, 1.5
            )
            class_bonus = 1.2 if getattr(card, "card_class", "Neutral") not in {"Neutral", ""} else 1.0
            card_power = rarity_power * class_bonus

            num_decks_using = int(self._card_usage_counts.get(card.id, 1))
            denom = max(1, dust_cost)  # avoid div-by-zero if unknown rarity
            priority_score = (num_decks_using * card_power) / float(denom)

            suggestions.append(
                {
                    "card": card,
                    "quantity_needed": int(qty_needed),
                    "rarity": rarity,
                    "dust_cost_per_copy": int(dust_cost),
                    "num_decks_using": num_decks_using,
                    "priority_score": float(priority_score),
                }
            )

        # Legendaries last, then best priority score.
        def sort_key(x: dict[str, Any]) -> tuple[int, float]:
            rarity = str(x.get("rarity") or "")
            is_legendary = 1 if rarity.lower() == "legendary" else 0
            return (is_legendary, -float(x.get("priority_score") or 0.0))

        suggestions.sort(key=sort_key)
        return suggestions

    def filter_buildable_decks(
        self, meta_decks: list[dict[str, Any]], max_missing: int = 5
    ) -> list[dict[str, Any]]:
        """Filter meta decks to those buildable with <= max_missing missing copies."""

        max_missing = max(0, int(max_missing))
        out: list[dict[str, Any]] = []
        for d in meta_decks or []:
            deck_code = str(d.get("deck_code") or "").strip()
            if not deck_code:
                continue
            try:
                deck = self._deck_from_meta(d)
            except Exception:
                continue
            missing_pairs = self.get_missing_cards(deck)
            missing_copies = sum(qty for _, qty in missing_pairs)
            if missing_copies <= max_missing:
                out.append(d)
        return out

    # ----------------------------
    # Internal helpers
    # ----------------------------

    def _analyze_synergies(self, deck_cards: list[Card]) -> list[dict[str, Any]]:
        """Analyze deck for tribe, mechanic, and mana curve synergies.

        Returns:
            List of synergy dicts (max 3) sorted by strength descending.
            Each dict contains: type, name, cards, strength, description
        """
        if not deck_cards:
            return []

        synergies: list[dict[str, Any]] = []

        # --- Tribe Synergies (3+ cards of same tribe) ---
        tribe_counts: dict[str, list[str]] = {}
        for card in deck_cards:
            tribe = getattr(card, "tribe", None)
            if tribe:
                if tribe not in tribe_counts:
                    tribe_counts[tribe] = []
                tribe_counts[tribe].append(card.name)

        for tribe, card_names in tribe_counts.items():
            count = len(card_names)
            if count >= 3:
                strength = _clamp01(count / 30.0 * 0.9)
                synergies.append({
                    "type": "tribe",
                    "name": f"{tribe} Synergy",
                    "cards": card_names,
                    "strength": strength,
                    "description": f"{count} {tribe} cards work together",
                })

        # --- Mechanic Synergies (5+ cards with same mechanic) ---
        import json
        mechanic_counts: dict[str, list[str]] = {}
        for card in deck_cards:
            mechanics_raw = getattr(card, "mechanics", None)
            if mechanics_raw:
                try:
                    mechanics = json.loads(mechanics_raw) if isinstance(mechanics_raw, str) else mechanics_raw
                    if isinstance(mechanics, list):
                        for mechanic in mechanics:
                            if mechanic:
                                if mechanic not in mechanic_counts:
                                    mechanic_counts[mechanic] = []
                                mechanic_counts[mechanic].append(card.name)
                except (json.JSONDecodeError, TypeError):
                    pass

        for mechanic, card_names in mechanic_counts.items():
            count = len(card_names)
            if count >= 5:
                strength = _clamp01(count / 30.0 * 0.8)
                synergies.append({
                    "type": "mechanic",
                    "name": f"{mechanic} Synergy",
                    "cards": card_names,
                    "strength": strength,
                    "description": f"{count} {mechanic} cards work together",
                })

        # --- Mana Curve Synergies ---
        if deck_cards:
            total_cost = sum(getattr(card, "cost", 0) or 0 for card in deck_cards)
            avg_cost = total_cost / len(deck_cards)

            if avg_cost < 3.0:
                synergies.append({
                    "type": "curve",
                    "name": "Aggro Curve",
                    "cards": [card.name for card in deck_cards if (getattr(card, "cost", 0) or 0) <= 3],
                    "strength": 0.7,
                    "description": f"Low mana curve (avg {avg_cost:.1f}) for aggressive play",
                    "archetype": "aggro",
                })
            elif avg_cost > 5.0:
                synergies.append({
                    "type": "curve",
                    "name": "Control Curve",
                    "cards": [card.name for card in deck_cards if (getattr(card, "cost", 0) or 0) >= 5],
                    "strength": 0.6,
                    "description": f"High mana curve (avg {avg_cost:.1f}) for control play",
                    "archetype": "control",
                })
            else:
                synergies.append({
                    "type": "curve",
                    "name": "Midrange Curve",
                    "cards": [card.name for card in deck_cards],
                    "strength": 0.5,
                    "description": f"Balanced mana curve (avg {avg_cost:.1f}) for midrange play",
                    "archetype": "midrange",
                })

        synergies.sort(key=lambda x: x.get("strength", 0.0), reverse=True)
        return synergies[:3]

    def _deck_from_meta(self, deck_data: dict[str, Any]) -> Deck:
        deck_code = str(deck_data.get("deck_code") or "").strip()
        if deck_code in self._deck_cache:
            return self._deck_cache[deck_code]

        parsed = parse_deck_code(deck_code)
        cards_data: list[tuple[str, int]] = list(parsed.get("cards") or [])

        cards: list[tuple[Card, int]] = []
        for card_id, qty in cards_data:
            card = self._get_card_or_placeholder(str(card_id))
            cards.append((card, int(qty)))

        deck = Deck(
            name=str(deck_data.get("name") or ""),
            deck_code=deck_code,
            class_name=str(deck_data.get("class") or "Unknown"),
            cards=cards,
            win_rate=float(deck_data.get("win_rate") or 0.0),
            play_rate=float(deck_data.get("play_rate") or 0.0),
            archetype=str(deck_data.get("archetype") or "") or None,
        )

        self._deck_cache[deck_code] = deck
        return deck

    def _get_card_or_placeholder(self, card_id: str) -> Card:
        if card_id in self._card_cache:
            return self._card_cache[card_id]

        card: Card | None = None
        try:
            card = self.database.get_card(card_id)
        except Exception as e:
            logger.warning("Database get_card failed for %s: %s", card_id, e)

        if card is None:
            logger.warning("Card metadata missing for %s; using placeholder", card_id)
            card = Card(
                id=card_id,
                name=f"Unknown ({card_id})",
                cost=0,
                rarity="Common",
                card_class="Neutral",
                card_set="Unknown",
                collectible=True,
                card_type="Unknown",
                image_url="",
            )

        self._card_cache[card_id] = card
        return card

    def _build_card_usage_counts(self, meta_decks: list[dict[str, Any]]) -> dict[str, int]:
        counts: dict[str, int] = {}
        for d in meta_decks or []:
            deck_code = str(d.get("deck_code") or "").strip()
            if not deck_code:
                continue
            try:
                parsed = parse_deck_code(deck_code)
                card_ids = {str(cid) for cid, _ in (parsed.get("cards") or [])}
                for cid in card_ids:
                    counts[cid] = counts.get(cid, 0) + 1
            except Exception:
                # Invalid deck codes are handled elsewhere.
                continue
        return counts

    def _build_reasons(self, deck_data: dict[str, Any], analysis: dict[str, Any]) -> list[str]:
        reasons: list[str] = []

        win_rate = float(deck_data.get("win_rate") or 0.0)
        play_rate = float(deck_data.get("play_rate") or 0.0)
        coverage = float(analysis.get("coverage") or 0.0)
        dust = int(analysis.get("total_dust_cost") or 0)

        if win_rate >= 55.0:
            reasons.append(f"High win rate ({win_rate:.1f}%)")
        elif win_rate >= 52.0:
            reasons.append(f"Solid win rate ({win_rate:.1f}%)")

        if coverage >= 0.9:
            reasons.append(f"You own {coverage * 100:.0f}% of cards")
        elif coverage >= 0.75:
            reasons.append(f"You own {coverage * 100:.0f}% of cards")
        else:
            reasons.append(f"You own {coverage * 100:.0f}% of cards")

        if dust == 0:
            reasons.append("No crafting needed")
        elif dust <= 800:
            reasons.append(f"Low crafting cost ({dust} dust)")
        else:
            reasons.append(f"Only {dust} dust to complete")

        if play_rate >= 8.0:
            reasons.append(f"Popular deck (play rate {play_rate:.1f}%)")

        return reasons
