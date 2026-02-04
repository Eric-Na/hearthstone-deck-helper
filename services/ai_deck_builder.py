# pyright: ignore[reportMissingImports]
# basedpyright: ignore[reportMissingImports]

"""hearthstone_deck_helper.services.ai_deck_builder

Hybrid AI deck builder (embeddings + rules).

Design goals
------------
- Deterministic: no random selection.
- Enforces Hearthstone deck rules (30 cards, copy limits, class restriction).
- Uses a hybrid synergy score:
    - 60% ML similarity via :class:`services.card_embedder.CardEmbedder`
    - 40% rule-based bonuses (curve / mechanics / tribe / class)
- Greedy construction with mana-curve penalties to produce reasonable decks
  from a scanned card pool.
"""

from __future__ import annotations

import importlib
import json
import logging
import time
from dataclasses import dataclass
from typing import Dict, List, Protocol, Sequence, Tuple


class Card(Protocol):
    """Structural type for :class:`models.card.Card` (runtime value)."""

    id: str
    name: str
    cost: int
    rarity: str
    card_class: str
    card_set: str
    collectible: bool
    card_type: str
    image_url: str
    text: str | None
    attack: int | None
    health: int | None
    keywords: str | None
    tribe: str | None
    mechanics: str | None


class Deck(Protocol):
    """Structural type for :class:`models.deck.Deck` (runtime value)."""

    name: str
    deck_code: str
    class_name: str
    cards: List[Tuple[Card, int]]

    def card_count(self) -> int: ...


class Database(Protocol):
    """Minimal DB surface needed by this builder."""

    def get_card(self, card_id: str) -> Card | None: ...


class CardEmbedder(Protocol):
    """Minimal embedder surface needed by this builder."""

    def cosine_similarity(self, card1_id: str, card2_id: str) -> float: ...


class DeckBuilderResult(Protocol):
    """Return type protocol for :class:`models.deck_builder_result.DeckBuilderResult`."""

    deck: Deck
    deck_code: str
    quality_grade: str
    quality_score: float
    mana_curve: Dict[int, int]
    curve_score: float
    synergy_score: float
    balance_score: float
    archetype: str
    win_condition: str
    top_synergies: List[Tuple[Card, Card, float]]
    build_time_ms: int


def _import_symbol(primary: str, fallback: str, symbol: str):
    """Import `symbol` from `primary` module path, fallback if needed."""

    try:
        return getattr(importlib.import_module(primary), symbol)
    except Exception:
        return getattr(importlib.import_module(fallback), symbol)


_Deck = _import_symbol("models.deck", "hearthstone_deck_helper.models.deck", "Deck")
_DeckBuilderResult = _import_symbol(
    "models.deck_builder_result", "hearthstone_deck_helper.models.deck_builder_result", "DeckBuilderResult"
)

logger = logging.getLogger(__name__)


def _clamp01(v: float) -> float:
    return max(0.0, min(1.0, float(v)))


def _norm_class(v: str) -> str:
    return (v or "").strip().lower()


def _curve_bucket(cost: int) -> int:
    """Bucket mana costs for curve scoring.

    We treat:
    - cost <= 0 as 1 (playable early)
    - cost >= 7 as 7 (7+ bucket)
    """

    try:
        c = int(cost)
    except Exception:
        c = 0
    if c <= 0:
        return 1
    if c >= 7:
        return 7
    return c


@dataclass(frozen=True)
class _CurveTarget:
    min_count: int
    max_count: int
    weight: float  # contribution to 0..30 curve_score


_TARGET_CURVE: Dict[int, _CurveTarget] = {
    1: _CurveTarget(1, 2, 3.0),
    2: _CurveTarget(5, 7, 7.0),
    3: _CurveTarget(5, 7, 7.0),
    4: _CurveTarget(4, 6, 6.0),
    5: _CurveTarget(3, 5, 4.0),
    6: _CurveTarget(2, 4, 2.0),
    7: _CurveTarget(1, 3, 1.0),
}


@dataclass(frozen=True)
class _ParsedCard:
    mech: set[str]
    kw: set[str]
    text: str
    type: str


class AIDeckBuilder:
    """Build a 30-card deck from scanned cards using hybrid scoring."""

    def __init__(self, database: Database, embedder: CardEmbedder) -> None:
        self.database = database
        self.embedder = embedder

        # Small caches for performance.
        self._emb_sim_cache: Dict[Tuple[str, str], float] = {}
        self._parsed_cache: Dict[str, _ParsedCard] = {}

    # ----------------------------
    # Public API
    # ----------------------------

    def build_deck(self, scanned_cards: List[Tuple[Card, int]], chosen_class: str) -> DeckBuilderResult:
        """Build an "optimal" 30-card deck from scanned cards.

        Args:
            scanned_cards: List[(Card, available_quantity)] from the user's scanned collection.
            chosen_class: Deck class ("Mage", "Warrior", ...).

        Returns:
            DeckBuilderResult with the built deck and analysis.
        """

        t0 = time.perf_counter()
        chosen_class = (chosen_class or "").strip()
        if not chosen_class:
            raise ValueError("chosen_class must be a non-empty string")

        pool = self._consolidate_available(scanned_cards)
        eligible = self._filter_by_class(pool, chosen_class)
        if not eligible:
            raise ValueError(f"No eligible cards found for class '{chosen_class}'")

        built_pairs = self._build_deck_greedy(eligible, chosen_class, target_size=30)
        deck_cards = self._consolidate_deck(built_pairs)
        deck = _Deck(name=f"AI {chosen_class} Deck", deck_code="", class_name=chosen_class, cards=deck_cards)

        self._validate_deck(deck, chosen_class)

        mana_curve = self._mana_curve(deck.cards)
        curve_score = self._score_mana_curve(mana_curve)
        synergy_score = self._score_avg_synergy(deck.cards)
        archetype = self._detect_archetype(deck)
        balance_score = self._score_deck_balance(deck, archetype)

        # Build result shell to compute grade deterministically.
        tmp_result = _DeckBuilderResult(
            deck=deck,
            deck_code="",
            quality_grade="F",
            quality_score=0.0,
            mana_curve=mana_curve,
            curve_score=float(curve_score),
            synergy_score=float(synergy_score),
            balance_score=float(balance_score),
            archetype=archetype,
            win_condition="",
            top_synergies=[],
            build_time_ms=0,
        )
        grade, total_score = self._calculate_quality_grade(tmp_result)

        top_synergies = self._find_top_synergies(deck)
        win_condition = self._describe_win_condition(archetype, deck, top_synergies)

        deck_code = self._generate_deck_code(deck)
        deck.deck_code = deck_code

        dt_ms = int((time.perf_counter() - t0) * 1000)
        return _DeckBuilderResult(
            deck=deck,
            deck_code=deck_code,
            quality_grade=grade,
            quality_score=float(total_score),
            mana_curve=mana_curve,
            curve_score=float(curve_score),
            synergy_score=float(synergy_score),
            balance_score=float(balance_score),
            archetype=archetype,
            win_condition=win_condition,
            top_synergies=top_synergies,
            build_time_ms=dt_ms,
        )

    # ----------------------------
    # Greedy construction
    # ----------------------------

    def _build_deck_greedy(
        self,
        available_cards: List[Tuple[Card, int]],
        chosen_class: str,
        target_size: int = 30,
    ) -> List[Tuple[Card, int]]:
        """Greedy deck builder using synergy and curve penalties."""

        target_size = int(target_size)
        if target_size <= 0:
            raise ValueError("target_size must be positive")

        # Determinism: stable iteration order.
        eligible = sorted(
            ((c, int(q)) for c, q in (available_cards or []) if c is not None and int(q) > 0),
            key=lambda x: (str(getattr(x[0], "id", "")), str(getattr(x[0], "name", ""))),
        )

        deck_counts: Dict[str, int] = {}
        deck_cards: List[Card] = []  # includes duplicates for synergy context
        built: List[Tuple[Card, int]] = []

        # Guardrail: prevent infinite loops.
        max_steps = target_size * 5
        steps = 0

        while len(deck_cards) < target_size and eligible and steps < max_steps:
            steps += 1
            best_card: Card | None = None
            best_score = -1e9

            for card, available_qty in eligible:
                if available_qty <= 0:
                    continue

                cid = str(card.id)
                current = int(deck_counts.get(cid, 0))
                max_copies = 1 if str(getattr(card, "rarity", "")).lower() == "legendary" else 2
                max_copies = min(max_copies, int(available_qty))
                if current >= max_copies:
                    continue

                # Class restriction already filtered; keep defensive.
                if not self._is_card_eligible_for_class(card, chosen_class):
                    continue

                synergy = self._avg_synergy_with_deck(card, deck_cards)
                curve_penalty = self._mana_curve_penalty(int(getattr(card, "cost", 0) or 0), built)
                base_value = self._card_base_value(card)
                duplicate_penalty = 0.05 if current >= 1 else 0.0

                score = base_value + synergy - curve_penalty - duplicate_penalty

                # Deterministic tie-breakers.
                if (score > best_score + 1e-9) or (
                    abs(score - best_score) <= 1e-9
                    and best_card is not None
                    and str(card.id) < str(best_card.id)
                ):
                    best_score = score
                    best_card = card

            if best_card is None:
                break

            built.append((best_card, 1))
            deck_cards.append(best_card)
            deck_counts[str(best_card.id)] = int(deck_counts.get(str(best_card.id), 0)) + 1

        if len(deck_cards) != target_size:
            raise ValueError(
                f"Unable to build a full {target_size}-card deck from provided pool; built={len(deck_cards)}"
            )

        return built

    def _avg_synergy_with_deck(self, card: Card, deck_context: Sequence[Card]) -> float:
        """Average synergy of `card` with all cards in current deck context."""

        if not deck_context:
            return 0.0
        acc = 0.0
        for other in deck_context:
            if other is None:
                continue
            if str(other.id) == str(card.id):
                continue
            acc += float(self._card_synergy_score(card, other, list(deck_context)))
        return acc / float(max(1, len(deck_context)))

    def _mana_curve_penalty(self, cost: int, current_deck: List[Tuple[Card, int]]) -> float:
        """Penalty for adding a card at `cost` given current deck curve.

        Lower is better; 0 means strongly desired cost. Penalizes exceeding
        target maxima, mildly penalizes costs already at/above target mins.
        """

        bucket = _curve_bucket(cost)
        curve = self._mana_curve(self._consolidate_deck(current_deck))
        current = int(curve.get(bucket, 0))
        target = _TARGET_CURVE.get(bucket)
        if target is None:
            return 0.15

        after = current + 1
        if after > target.max_count:
            # Strong penalty for overload.
            return 0.8 + 0.25 * float(after - target.max_count)
        if current < target.min_count:
            # No penalty while filling a deficit.
            return 0.0

        # Mild penalty for costs already "healthy".
        return 0.05 * float(after - target.min_count)

    # ----------------------------
    # Hybrid synergy scoring
    # ----------------------------

    def _card_synergy_score(self, card1: Card, card2: Card, deck_context: List[Card]) -> float:
        """Hybrid synergy score in [0, 1] (best-effort).

        The `deck_context` is currently unused but kept for future extensions.
        """

        # ML component (60% weight)
        embedding_sim = self._safe_cosine_similarity(str(card1.id), str(card2.id))
        ml_score = max(0.0, float(embedding_sim))  # clamp negative to 0
        ml_score = _clamp01(ml_score)

        # Rule-based bonuses (40% weight)
        rule_bonus = 0.0

        # Curve synergy: sequential mana costs
        try:
            if abs(int(getattr(card1, "cost", 0) or 0) - int(getattr(card2, "cost", 0) or 0)) == 1:
                rule_bonus += 0.2
        except Exception:
            pass

        # Mechanic synergy (variable bonus)
        rule_bonus += float(self._mechanic_synergy_bonus(card1, card2))

        # Tribe synergy: both same tribe (Beast, Mech, etc.)
        tribe1 = (getattr(card1, "tribe", None) or "").strip()
        tribe2 = (getattr(card2, "tribe", None) or "").strip()
        if tribe1 and tribe1.lower() == tribe2.lower():
            rule_bonus += 0.15

        # Class synergy: both class cards (not neutral)
        cls1 = (getattr(card1, "card_class", "") or "").strip()
        cls2 = (getattr(card2, "card_class", "") or "").strip()
        if cls1 and cls2 and cls1.lower() == cls2.lower() and cls1.lower() != "neutral":
            rule_bonus += 0.1

        return 0.6 * ml_score + 0.4 * min(rule_bonus, 1.0)

    def _safe_cosine_similarity(self, card1_id: str, card2_id: str) -> float:
        """Cosine similarity in [-1, 1], returning 0.0 when unavailable."""

        a = str(card1_id)
        b = str(card2_id)
        k = (a, b) if a <= b else (b, a)
        if k in self._emb_sim_cache:
            return float(self._emb_sim_cache[k])

        try:
            sim = float(self.embedder.cosine_similarity(a, b))
        except Exception:
            sim = 0.0

        self._emb_sim_cache[k] = sim
        return sim

    def _mechanic_synergy_bonus(self, card1: Card, card2: Card) -> float:
        """Rule-based mechanic synergy bonus in [0, 1].

        Implements known synergies:
        - "Spell Damage" + Spell => +0.3
        - "Taunt" + "Taunt" => +0.15
        - "Charge" + Attack buffs => +0.25
        - Draw mechanics cluster => +0.2
        """

        a = self._card_features(card1)
        b = self._card_features(card2)

        bonus = 0.0

        # Spell Damage + spells
        if ("spell damage" in a.mech or "spell_damage" in a.mech or "spell damage" in a.kw) and (b.type == "spell"):
            bonus = max(bonus, 0.3)
        if ("spell damage" in b.mech or "spell_damage" in b.mech or "spell damage" in b.kw) and (a.type == "spell"):
            bonus = max(bonus, 0.3)

        # Taunt + Taunt
        if ("taunt" in a.kw or "taunt" in a.mech) and ("taunt" in b.kw or "taunt" in b.mech):
            bonus = max(bonus, 0.15)

        # Charge + attack buffs
        charge_a = ("charge" in a.kw or "charge" in a.mech or "charge" in a.text)
        charge_b = ("charge" in b.kw or "charge" in b.mech or "charge" in b.text)
        if charge_a and self._is_attack_buff_text(b.text):
            bonus = max(bonus, 0.25)
        if charge_b and self._is_attack_buff_text(a.text):
            bonus = max(bonus, 0.25)

        # Draw cluster
        if self._is_draw_card_text(a.text) and self._is_draw_card_text(b.text):
            bonus = max(bonus, 0.2)
        elif self._is_draw_card_text(a.text) and self._is_draw_card_text(b.text, weak=True):
            bonus = max(bonus, 0.15)
        elif self._is_draw_card_text(b.text) and self._is_draw_card_text(a.text, weak=True):
            bonus = max(bonus, 0.15)

        return float(_clamp01(bonus))

    def _has_mechanic_synergy(self, card1: Card, card2: Card) -> bool:
        """Compatibility shim for the spec; true if any mechanic synergy exists."""

        return self._mechanic_synergy_bonus(card1, card2) > 0.0

    # ----------------------------
    # Scoring + grading
    # ----------------------------

    def _calculate_quality_grade(self, result: DeckBuilderResult) -> Tuple[str, float]:
        """Curve (30) + Synergy (40) + Balance (30) = 100."""

        curve_score = float(result.curve_score)
        synergy_score = float(result.synergy_score)
        balance_score = float(result.balance_score)
        total = curve_score + synergy_score + balance_score

        if total >= 90:
            grade = "A"
        elif total >= 80:
            grade = "B"
        elif total >= 70:
            grade = "C"
        elif total >= 60:
            grade = "D"
        else:
            grade = "F"
        return grade, float(total)

    def _mana_curve(self, cards: List[Tuple[Card, int]]) -> Dict[int, int]:
        curve: Dict[int, int] = {}
        for card, qty in cards or []:
            bucket = _curve_bucket(int(getattr(card, "cost", 0) or 0))
            curve[bucket] = int(curve.get(bucket, 0)) + int(qty)
        return dict(sorted(curve.items(), key=lambda x: int(x[0])))

    def _score_mana_curve(self, mana_curve: Dict[int, int]) -> float:
        """Score curve on 0..30 by closeness to target ranges."""

        score = 0.0
        for bucket, target in _TARGET_CURVE.items():
            count = int(mana_curve.get(bucket, 0))
            if target.min_count <= count <= target.max_count:
                factor = 1.0
            elif count < target.min_count:
                # Missing early drops is punished strongly.
                denom = max(1, target.min_count)
                factor = max(0.0, 1.0 - float(target.min_count - count) / float(denom))
            else:
                denom = max(1, target.max_count)
                factor = max(0.0, 1.0 - float(count - target.max_count) / float(denom))
            score += float(target.weight) * float(factor)
        return float(max(0.0, min(30.0, score)))

    def _score_avg_synergy(self, cards: List[Tuple[Card, int]]) -> float:
        """Average pairwise synergy scaled to 0..40."""

        unique = [c for c, _ in (cards or []) if c is not None]
        if len(unique) <= 1:
            return 0.0

        acc = 0.0
        n = 0
        for i in range(len(unique)):
            for j in range(i + 1, len(unique)):
                acc += float(self._card_synergy_score(unique[i], unique[j], unique))
                n += 1
        avg = acc / float(max(1, n))
        return float(_clamp01(avg) * 40.0)

    def _score_deck_balance(self, deck: Deck, archetype: str) -> float:
        """Heuristic balance score (0..30)."""

        total = max(1, int(deck.card_count() or 0))
        type_counts: Dict[str, int] = {}
        text_draw = 0
        text_removal = 0
        text_aoe = 0
        text_heal = 0
        taunts = 0

        for card, qty in deck.cards:
            t = (getattr(card, "card_type", "") or "").strip().lower()
            type_counts[t] = int(type_counts.get(t, 0)) + int(qty)
            txt = (getattr(card, "text", "") or "").lower()
            if self._is_draw_card_text(txt):
                text_draw += int(qty)
            if self._is_removal_text(txt):
                text_removal += int(qty)
            if self._is_aoe_text(txt):
                text_aoe += int(qty)
            if self._is_heal_text(txt):
                text_heal += int(qty)
            if "taunt" in self._card_features(card).kw:
                taunts += int(qty)

        minions = int(type_counts.get("minion", 0))
        spells = int(type_counts.get("spell", 0))
        weapons = int(type_counts.get("weapon", 0))

        minion_ratio = minions / float(total)
        spell_ratio = spells / float(total)
        weapon_ratio = weapons / float(total)

        score = 30.0

        # Minion/spell mix: generic constraints (not meta).
        if minion_ratio < 0.35:
            score -= (0.35 - minion_ratio) / 0.35 * 10.0
        if minion_ratio > 0.80:
            score -= (minion_ratio - 0.80) / 0.20 * 10.0
        if spell_ratio < 0.15:
            score -= (0.15 - spell_ratio) / 0.15 * 6.0
        if spell_ratio > 0.55:
            score -= (spell_ratio - 0.55) / 0.25 * 6.0
        if weapon_ratio > 0.15:
            score -= (weapon_ratio - 0.15) / 0.15 * 4.0

        # Archetype-sensitive nudges.
        if archetype == "Aggro":
            if minion_ratio < 0.45:
                score -= 2.0
        if archetype == "Control":
            if text_removal < 3:
                score -= 2.0
            if text_aoe < 1:
                score -= 1.0

        # Reward basic functional roles.
        if text_draw >= 2:
            score += 2.0
        if text_removal >= 2:
            score += 2.0
        if text_aoe >= 1:
            score += 1.0
        if text_heal >= 1:
            score += 1.0
        if taunts >= 2:
            score += 1.0

        return float(max(0.0, min(30.0, score)))

    # ----------------------------
    # Archetype + explanations
    # ----------------------------

    def _detect_archetype(self, deck: Deck) -> str:
        """Infer archetype from curve and basic mechanic signals."""

        cards_expanded: List[Card] = []
        for c, q in deck.cards:
            cards_expanded.extend([c] * int(q))
        if not cards_expanded:
            return "Midrange"

        avg_cost = sum(int(getattr(c, "cost", 0) or 0) for c in cards_expanded) / float(len(cards_expanded))

        # Combo detection (simple, rule-based).
        combo_markers = 0
        spell_damage = 0
        spells = 0
        for c in {c.id: c for c in cards_expanded}.values():
            feats = self._card_features(c)
            if "combo" in feats.mech or "combo" in feats.kw:
                combo_markers += 1
            if "spell damage" in feats.mech or "spell_damage" in feats.mech or "spell damage" in feats.kw:
                spell_damage += 1
            if feats.type == "spell":
                spells += 1
            if "otk" in feats.text or "one turn kill" in feats.text:
                combo_markers += 2

        if combo_markers >= 2 or (spell_damage >= 2 and spells >= 8):
            return "Combo"

        if avg_cost < 3.5:
            return "Aggro"
        if avg_cost > 5.5:
            return "Control"
        return "Midrange"

    def _describe_win_condition(
        self, archetype: str, deck: Deck, top_synergies: List[Tuple[Card, Card, float]]
    ) -> str:
        if archetype == "Aggro":
            return "Establish early board and convert tempo into lethal damage."
        if archetype == "Control":
            return "Stabilize with defense/removal, then win with late-game threats."
        if archetype == "Combo":
            if top_synergies:
                a, b, _ = top_synergies[0]
                return f"Assemble a high-synergy package (e.g., {a.name} + {b.name}) to create a decisive swing turn."
            return "Assemble a synergistic package to create a decisive swing turn."
        # Midrange default
        return "Curve out efficiently and win through consistent value and board control."

    # ----------------------------
    # Deck code + synergies
    # ----------------------------

    def _generate_deck_code(self, deck: Deck) -> str:
        """Generate a Hearthstone deck code (best-effort).

        Note: utils.deck_code currently expects numeric card IDs; if the project
        uses string IDs (e.g. 'CS2_189'), encoding may fail.
        """

        # Lazy import: optional dependency (hearthstone.deckstrings).
        try:
            deck_to_deck_code = _import_symbol(
                "utils.deck_code", "hearthstone_deck_helper.utils.deck_code", "deck_to_deck_code"
            )
            return str(deck_to_deck_code(deck))
        except Exception as e:
            logger.warning("Failed to generate deck code: %s", e)
            return ""

    def _find_top_synergies(self, deck: Deck) -> List[Tuple[Card, Card, float]]:
        """Return top 5 synergistic card pairs in the deck."""

        unique = [c for c, _ in deck.cards]
        scored: List[Tuple[Card, Card, float]] = []
        for i in range(len(unique)):
            for j in range(i + 1, len(unique)):
                a = unique[i]
                b = unique[j]
                s = float(self._card_synergy_score(a, b, unique))
                scored.append((a, b, s))
        scored.sort(key=lambda x: (-float(x[2]), str(x[0].id), str(x[1].id)))
        return scored[:5]

    # ----------------------------
    # Eligibility + validation
    # ----------------------------

    def _filter_by_class(self, available_cards: List[Tuple[Card, int]], chosen_class: str) -> List[Tuple[Card, int]]:
        chosen = _norm_class(chosen_class)
        out: List[Tuple[Card, int]] = []
        for card, qty in available_cards or []:
            if card is None:
                continue
            if int(qty) <= 0:
                continue
            if not getattr(card, "collectible", True):
                continue
            if self._is_card_eligible_for_class(card, chosen_class):
                out.append((card, int(qty)))
        return out

    def _is_card_eligible_for_class(self, card: Card, chosen_class: str) -> bool:
        chosen = _norm_class(chosen_class)
        ccls = _norm_class(getattr(card, "card_class", "") or "")
        return ccls in {"neutral", chosen}

    def _validate_deck(self, deck: Deck, chosen_class: str) -> None:
        if int(deck.card_count() or 0) != 30:
            raise ValueError(f"Invalid deck size: {deck.card_count()} (expected 30)")

        chosen = _norm_class(chosen_class)
        counts: Dict[str, int] = {}
        for card, qty in deck.cards:
            cid = str(card.id)
            qty = int(qty)
            if qty <= 0:
                raise ValueError(f"Invalid quantity for {cid}: {qty}")
            counts[cid] = counts.get(cid, 0) + qty

            if not self._is_card_eligible_for_class(card, chosen_class):
                raise ValueError(
                    f"Class restriction violated: {card.name} ({card.card_class}) not allowed for {chosen_class}"
                )
            if _norm_class(getattr(card, "card_class", "") or "") not in {"neutral", chosen}:
                raise ValueError(f"Class restriction violated for {cid}")

        for cid, qty in counts.items():
            # Find rarity from first matching card.
            rarity = ""
            for c, _ in deck.cards:
                if str(c.id) == cid:
                    rarity = str(getattr(c, "rarity", "") or "")
                    break
            if rarity.lower() == "legendary" and qty > 1:
                raise ValueError(f"Legendary copy limit violated: {cid} qty={qty}")
            if rarity.lower() != "legendary" and qty > 2:
                raise ValueError(f"Copy limit violated: {cid} qty={qty}")

    # ----------------------------
    # Parsing + small heuristics
    # ----------------------------

    def _consolidate_available(self, scanned_cards: List[Tuple[Card, int]]) -> List[Tuple[Card, int]]:
        """Merge duplicates in scanned pool by card.id."""

        by_id: Dict[str, Tuple[Card, int]] = {}
        for card, qty in scanned_cards or []:
            if card is None:
                continue
            cid = str(card.id)
            q = int(qty or 0)
            if cid not in by_id:
                by_id[cid] = (card, max(0, q))
            else:
                existing = by_id[cid][1]
                by_id[cid] = (by_id[cid][0], int(existing) + max(0, q))
        return list(by_id.values())

    def _consolidate_deck(self, built: List[Tuple[Card, int]]) -> List[Tuple[Card, int]]:
        by_id: Dict[str, Tuple[Card, int]] = {}
        for card, qty in built or []:
            if card is None:
                continue
            cid = str(card.id)
            q = int(qty or 0)
            if q <= 0:
                continue
            if cid not in by_id:
                by_id[cid] = (card, q)
            else:
                by_id[cid] = (by_id[cid][0], int(by_id[cid][1]) + q)
        # Deterministic ordering in decklist.
        return sorted(by_id.values(), key=lambda x: (int(getattr(x[0], "cost", 0) or 0), str(x[0].name)))

    def _card_features(self, card: Card) -> _ParsedCard:
        """Parse and cache card mechanics/keywords/text for rule checks."""

        cid = str(getattr(card, "id", ""))
        if cid in self._parsed_cache:
            return self._parsed_cache[cid]

        raw_mech = getattr(card, "mechanics", None)
        raw_kw = getattr(card, "keywords", None)
        text = (getattr(card, "text", "") or "").lower()
        typ = (getattr(card, "card_type", "") or "").strip().lower()

        mech = set(self._parse_jsonish_list(raw_mech))
        kw = set(self._parse_jsonish_list(raw_kw))

        feats = _ParsedCard(mech=mech, kw=kw, text=text, type=typ)
        self._parsed_cache[cid] = feats
        return feats

    def _parse_jsonish_list(self, raw: object) -> List[str]:
        if raw is None:
            return []
        s = str(raw).strip()
        if not s:
            return []
        items: List[str] = []
        try:
            v = json.loads(s)
            if isinstance(v, list):
                items = [str(x).strip().lower() for x in v if x is not None]
            elif isinstance(v, str):
                items = [v.strip().lower()]
        except Exception:
            items = [p.strip().lower() for p in s.split(",") if p.strip()]
        # Normalize common labels
        out = []
        for it in items:
            it = it.replace("_", " ").strip().lower()
            if it:
                out.append(it)
        return out

    def _card_base_value(self, card: Card) -> float:
        """A small deterministic baseline value to avoid 'synergy-only' picks."""

        cost = int(getattr(card, "cost", 0) or 0)
        rarity = str(getattr(card, "rarity", "") or "").strip().lower()
        typ = str(getattr(card, "card_type", "") or "").strip().lower()

        value = 0.0

        # Prefer playable curve pieces.
        if cost <= 2:
            value += 0.20
        elif cost <= 4:
            value += 0.15
        elif cost <= 6:
            value += 0.08
        else:
            value += 0.03

        # Rarity often correlates with build-around power; keep this small.
        if rarity == "rare":
            value += 0.03
        elif rarity == "epic":
            value += 0.05
        elif rarity == "legendary":
            value += 0.06

        # Basic stat efficiency heuristic for minions.
        if typ == "minion":
            atk = getattr(card, "attack", None)
            hp = getattr(card, "health", None)
            if isinstance(atk, int) and isinstance(hp, int) and cost > 0:
                ratio = (atk + hp) / float(cost)
                # Typical "good" is around 2.0.
                value += _clamp01((ratio - 1.4) / 1.6) * 0.12

        txt = (getattr(card, "text", "") or "").lower()
        if self._is_draw_card_text(txt):
            value += 0.08
        if self._is_removal_text(txt):
            value += 0.06
        if self._is_aoe_text(txt):
            value += 0.04

        return float(max(0.0, min(0.6, value)))

    def _is_attack_buff_text(self, text: str) -> bool:
        t = (text or "").lower()
        if "attack" not in t:
            return False
        return any(k in t for k in ["give", "gain", "+", "increase", "set"]) and any(
            k in t for k in ["+1", "+2", "+3", "attack"]
        )

    def _is_draw_card_text(self, text: str, *, weak: bool = False) -> bool:
        t = (text or "").lower()
        if "draw" in t:
            return True
        if weak:
            return any(k in t for k in ["discover", "add a", "add two", "copy", "replace"])
        return "discover" in t or "add" in t and "to your hand" in t

    def _is_removal_text(self, text: str) -> bool:
        t = (text or "").lower()
        return any(k in t for k in ["destroy", "deal", "damage", "remove", "silence", "kill"])

    def _is_aoe_text(self, text: str) -> bool:
        t = (text or "").lower()
        return any(k in t for k in ["all enemy", "all minions", "each enemy", "to all", "to every"])

    def _is_heal_text(self, text: str) -> bool:
        t = (text or "").lower()
        return any(k in t for k in ["restore", "heal"])
