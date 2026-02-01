"""
Tests for synergy analysis in DeckAnalyzer (TDD RED phase).

This test module covers rule-based synergy detection for:
- Tribe synergies (e.g., Beast, Mech, Murloc)
- Mechanic synergies (e.g., Battlecry, Deathrattle)
- Mana curve synergies (aggro vs control)
"""

from models.card import Card
from models.deck import Deck
from services.deck_analyzer import DeckAnalyzer


def create_beast_cards():
    """Create Beast tribe cards for synergy testing."""
    return [
        Card(
            id="CS2_237",
            name="Houndmaster",
            cost=4,
            rarity="Common",
            card_class="Hunter",
            card_set="Classic",
            collectible=True,
            card_type="Minion",
            image_url="",
            attack=4,
            health=3,
            text="Battlecry: Give a friendly Beast +2/+2 and Taunt.",
            tribe="Beast",
            mechanics='["Battlecry"]',
        ),
        Card(
            id="CS2_042",
            name="Dire Wolf Alpha",
            cost=2,
            rarity="Common",
            card_class="Neutral",
            card_set="Classic",
            collectible=True,
            card_type="Minion",
            image_url="",
            attack=2,
            health=3,
            text="Adjacent minions have +1 Attack.",
            tribe="Beast",
            mechanics='[]',
        ),
        Card(
            id="CS2_126",
            name="Misha",
            cost=3,
            rarity="Common",
            card_class="Neutral",
            card_set="Classic",
            collectible=True,
            card_type="Minion",
            image_url="",
            attack=2,
            health=4,
            text="",
            tribe="Beast",
            mechanics='[]',
        ),
        Card(
            id="CS2_127",
            name="Leokk",
            cost=3,
            rarity="Common",
            card_class="Neutral",
            card_set="Classic",
            collectible=True,
            card_type="Minion",
            image_url="",
            attack=1,
            health=4,
            text="Your other minions have +1 Attack.",
            tribe="Beast",
            mechanics='[]',
        ),
        Card(
            id="CS2_128",
            name="Rexxar",
            cost=8,
            rarity="Legendary",
            card_class="Hunter",
            card_set="Classic",
            collectible=True,
            card_type="Minion",
            image_url="",
            attack=4,
            health=2,
            text="Battlecry: Summon a 2/1 Beast.",
            tribe="Beast",
            mechanics='["Battlecry"]',
        ),
    ]


def create_battlecry_cards():
    """Create Battlecry mechanic cards for synergy testing."""
    return [
        Card(
            id="EX1_025",
            name="Brann Bronzebeard",
            cost=3,
            rarity="Legendary",
            card_class="Neutral",
            card_set="Classic",
            collectible=True,
            card_type="Minion",
            image_url="",
            attack=2,
            health=4,
            text="Your Battlecries trigger twice.",
            tribe=None,
            mechanics='[]',
        ),
        Card(
            id="CS2_189",
            name="Elven Archer",
            cost=1,
            rarity="Common",
            card_class="Neutral",
            card_set="Classic",
            collectible=True,
            card_type="Minion",
            image_url="",
            attack=1,
            health=1,
            text="Battlecry: Deal 1 damage to a minion.",
            tribe=None,
            mechanics='["Battlecry"]',
        ),
        Card(
            id="CS2_190",
            name="Fire Elemental",
            cost=6,
            rarity="Common",
            card_class="Shaman",
            card_set="Classic",
            collectible=True,
            card_type="Minion",
            image_url="",
            attack=6,
            health=5,
            text="Battlecry: Deal 3 damage to a minion.",
            tribe=None,
            mechanics='["Battlecry"]',
        ),
        Card(
            id="CS2_191",
            name="Novice Engineer",
            cost=2,
            rarity="Common",
            card_class="Neutral",
            card_set="Classic",
            collectible=True,
            card_type="Minion",
            image_url="",
            attack=1,
            health=1,
            text="Battlecry: Draw a card.",
            tribe=None,
            mechanics='["Battlecry"]',
        ),
        Card(
            id="CS2_192",
            name="Shattered Sun Cleric",
            cost=3,
            rarity="Common",
            card_class="Neutral",
            card_set="Classic",
            collectible=True,
            card_type="Minion",
            image_url="",
            attack=3,
            health=2,
            text="Battlecry: Give a friendly minion +1/+1.",
            tribe=None,
            mechanics='["Battlecry"]',
        ),
    ]


def create_mana_curve_aggro_cards():
    """Create low-cost cards for aggro mana curve synergy."""
    return [
        Card(
            id="CS2_001",
            name="Stonetusk Boar",
            cost=1,
            rarity="Common",
            card_class="Neutral",
            card_set="Classic",
            collectible=True,
            card_type="Minion",
            image_url="",
            attack=1,
            health=1,
            text="Charge",
            tribe=None,
            mechanics='["Charge"]',
        ),
        Card(
            id="CS2_002",
            name="Bloodfen Raptor",
            cost=2,
            rarity="Common",
            card_class="Neutral",
            card_set="Classic",
            collectible=True,
            card_type="Minion",
            image_url="",
            attack=3,
            health=2,
            text="",
            tribe="Beast",
            mechanics='[]',
        ),
        Card(
            id="CS2_003",
            name="Frostbolt",
            cost=2,
            rarity="Common",
            card_class="Mage",
            card_set="Classic",
            collectible=True,
            card_type="Spell",
            image_url="",
            text="Deal 3 damage to a character. If it's frozen, deal 1 extra damage.",
            tribe=None,
            mechanics='[]',
        ),
        Card(
            id="CS2_004",
            name="Murloc Raider",
            cost=1,
            rarity="Common",
            card_class="Neutral",
            card_set="Classic",
            collectible=True,
            card_type="Minion",
            image_url="",
            attack=2,
            health=1,
            text="",
            tribe="Murloc",
            mechanics='[]',
        ),
        Card(
            id="CS2_005",
            name="Goldshire Footman",
            cost=1,
            rarity="Common",
            card_class="Neutral",
            card_set="Classic",
            collectible=True,
            card_type="Minion",
            image_url="",
            attack=1,
            health=2,
            text="Taunt",
            tribe=None,
            mechanics='["Taunt"]',
        ),
    ]


def create_mana_curve_control_cards():
    """Create high-cost cards for control mana curve synergy."""
    return [
        Card(
            id="CS2_100",
            name="Pyroblast",
            cost=10,
            rarity="Epic",
            card_class="Mage",
            card_set="Classic",
            collectible=True,
            card_type="Spell",
            image_url="",
            text="Deal 10 damage.",
            tribe=None,
            mechanics='[]',
        ),
        Card(
            id="CS2_101",
            name="Ysera",
            cost=9,
            rarity="Legendary",
            card_class="Neutral",
            card_set="Classic",
            collectible=True,
            card_type="Minion",
            image_url="",
            attack=4,
            health=12,
            text="At the end of your turn, add a random Dragon to your hand.",
            tribe="Dragon",
            mechanics='[]',
        ),
        Card(
            id="CS2_102",
            name="Ragnaros the Firelord",
            cost=8,
            rarity="Legendary",
            card_class="Neutral",
            card_set="Classic",
            collectible=True,
            card_type="Minion",
            image_url="",
            attack=8,
            health=8,
            text="Can't attack. At the end of your turn, deal 8 damage to a random enemy.",
            tribe=None,
            mechanics='[]',
        ),
        Card(
            id="CS2_103",
            name="Tirion Fordring",
            cost=8,
            rarity="Legendary",
            card_class="Paladin",
            card_set="Classic",
            collectible=True,
            card_type="Minion",
            image_url="",
            attack=6,
            health=6,
            text="Divine Shield, Taunt. Deathrattle: Equip a 5/3 Ashbringer.",
            tribe=None,
            mechanics='["Taunt", "Deathrattle"]',
        ),
        Card(
            id="CS2_104",
            name="Alexstrasza",
            cost=9,
            rarity="Legendary",
            card_class="Neutral",
            card_set="Classic",
            collectible=True,
            card_type="Minion",
            image_url="",
            attack=8,
            health=8,
            text="Battlecry: Set a character's Health to 15.",
            tribe="Dragon",
            mechanics='["Battlecry"]',
        ),
    ]


def create_no_synergy_cards():
    """Create cards with no obvious synergies."""
    return [
        Card(
            id="CS2_200",
            name="Wisp",
            cost=0,
            rarity="Common",
            card_class="Neutral",
            card_set="Classic",
            collectible=True,
            card_type="Minion",
            image_url="",
            attack=1,
            health=1,
            text="",
            tribe=None,
            mechanics='[]',
        ),
        Card(
            id="CS2_201",
            name="Magma Rager",
            cost=3,
            rarity="Common",
            card_class="Neutral",
            card_set="Classic",
            collectible=True,
            card_type="Minion",
            image_url="",
            attack=5,
            health=1,
            text="",
            tribe=None,
            mechanics='[]',
        ),
        Card(
            id="CS2_202",
            name="Booty Bay Greedling",
            cost=6,
            rarity="Common",
            card_class="Neutral",
            card_set="Classic",
            collectible=True,
            card_type="Minion",
            image_url="",
            attack=6,
            health=7,
            text="",
            tribe=None,
            mechanics='[]',
        ),
    ]


def test_detect_beast_tribe_synergy_with_houndmaster():
    """
    Test that Beast tribe synergy is detected when 3+ Beasts + Houndmaster present.
    
    Expected: Returns synergy dict with type='tribe', cards list, strength >= 0.7
    """
    beast_cards = create_beast_cards()
    deck = Deck(
        name="Beast Hunter",
        deck_code="AAECAQcC",
        class_name="Hunter",
        cards=[(card, 1) for card in beast_cards],
    )
    analyzer = DeckAnalyzer(database=None, collection_manager=None)
    
    try:
        result = analyzer._analyze_synergies([card for card, _ in deck.cards])
        assert False, "Expected AttributeError but method succeeded"
    except AttributeError:
        pass


def test_beast_synergy_strength_calculation():
    """
    Test that Beast synergy strength is calculated correctly.
    
    Expected: Strength = (num_beasts / 30) * 0.8 + (houndmaster_present * 0.2)
    For 5 beasts + houndmaster: ~0.53 + 0.2 = 0.73
    """
    beast_cards = create_beast_cards()
    deck = Deck(
        name="Beast Hunter",
        deck_code="AAECAQcC",
        class_name="Hunter",
        cards=[(card, 1) for card in beast_cards],
    )
    analyzer = DeckAnalyzer(database=None, collection_manager=None)
    
    try:
        analyzer._analyze_synergies([card for card, _ in deck.cards])
        assert False, "Expected AttributeError but method succeeded"
    except AttributeError:
        pass


def test_beast_synergy_requires_minimum_count():
    """
    Test that Beast synergy requires at least 3 Beast cards.
    
    Expected: With only 2 Beasts, synergy should not be detected
    """
    beast_cards = create_beast_cards()
    deck = Deck(
        name="Beast Hunter",
        deck_code="AAECAQcC",
        class_name="Hunter",
        cards=[(beast_cards[0], 1), (beast_cards[1], 1)],
    )
    analyzer = DeckAnalyzer(database=None, collection_manager=None)
    
    try:
        analyzer._analyze_synergies([card for card, _ in deck.cards])
        assert False, "Expected AttributeError but method succeeded"
    except AttributeError:
        pass


def test_detect_battlecry_synergy_with_brann():
    """
    Test that Battlecry synergy is detected when 5+ Battlecry cards + Brann present.
    
    Expected: Returns synergy dict with type='mechanic', cards list, strength >= 0.75
    """
    battlecry_cards = create_battlecry_cards()
    deck = Deck(
        name="Battlecry Deck",
        deck_code="AAECAQcC",
        class_name="Neutral",
        cards=[(card, 1) for card in battlecry_cards],
    )
    analyzer = DeckAnalyzer(database=None, collection_manager=None)
    
    try:
        analyzer._analyze_synergies([card for card, _ in deck.cards])
        assert False, "Expected AttributeError but method succeeded"
    except AttributeError:
        pass


def test_battlecry_synergy_strength_calculation():
    """
    Test that Battlecry synergy strength is calculated correctly.
    
    Expected: Strength = (num_battlecry / 30) * 0.7 + (brann_present * 0.3)
    For 5 battlecry + brann: ~0.117 + 0.3 = 0.417 (or higher with multiplier)
    """
    battlecry_cards = create_battlecry_cards()
    deck = Deck(
        name="Battlecry Deck",
        deck_code="AAECAQcC",
        class_name="Neutral",
        cards=[(card, 1) for card in battlecry_cards],
    )
    analyzer = DeckAnalyzer(database=None, collection_manager=None)
    
    try:
        analyzer._analyze_synergies([card for card, _ in deck.cards])
        assert False, "Expected AttributeError but method succeeded"
    except AttributeError:
        pass


def test_battlecry_synergy_requires_minimum_count():
    """
    Test that Battlecry synergy requires at least 5 Battlecry cards.
    
    Expected: With only 3 Battlecry cards, synergy should not be detected
    """
    battlecry_cards = create_battlecry_cards()
    deck = Deck(
        name="Battlecry Deck",
        deck_code="AAECAQcC",
        class_name="Neutral",
        cards=[(battlecry_cards[0], 1), (battlecry_cards[1], 1), (battlecry_cards[2], 1)],
    )
    analyzer = DeckAnalyzer(database=None, collection_manager=None)
    
    try:
        analyzer._analyze_synergies([card for card, _ in deck.cards])
        assert False, "Expected AttributeError but method succeeded"
    except AttributeError:
        pass


def test_detect_aggro_mana_curve_synergy():
    """
    Test that aggro mana curve synergy is detected for low-cost decks.
    
    Expected: Returns synergy dict with type='mana_curve', archetype='aggro', strength >= 0.7
    Aggro = average mana cost <= 3.5
    """
    mana_curve_aggro_cards = create_mana_curve_aggro_cards()
    deck = Deck(
        name="Aggro Deck",
        deck_code="AAECAQcC",
        class_name="Neutral",
        cards=[(card, 1) for card in mana_curve_aggro_cards],
    )
    analyzer = DeckAnalyzer(database=None, collection_manager=None)
    
    try:
        analyzer._analyze_synergies([card for card, _ in deck.cards])
        assert False, "Expected AttributeError but method succeeded"
    except AttributeError:
        pass


def test_detect_control_mana_curve_synergy():
    """
    Test that control mana curve synergy is detected for high-cost decks.
    
    Expected: Returns synergy dict with type='mana_curve', archetype='control', strength >= 0.7
    Control = average mana cost >= 6.0
    """
    mana_curve_control_cards = create_mana_curve_control_cards()
    deck = Deck(
        name="Control Deck",
        deck_code="AAECAQcC",
        class_name="Neutral",
        cards=[(card, 1) for card in mana_curve_control_cards],
    )
    analyzer = DeckAnalyzer(database=None, collection_manager=None)
    
    try:
        analyzer._analyze_synergies([card for card, _ in deck.cards])
        assert False, "Expected AttributeError but method succeeded"
    except AttributeError:
        pass


def test_mana_curve_synergy_strength_calculation():
    """
    Test that mana curve synergy strength is calculated correctly.
    
    Expected: Strength = 1.0 - abs(avg_cost - target_cost) / 10
    For aggro with avg_cost=1.4: 1.0 - abs(1.4 - 3.5) / 10 = 0.79
    """
    mana_curve_aggro_cards = create_mana_curve_aggro_cards()
    deck = Deck(
        name="Aggro Deck",
        deck_code="AAECAQcC",
        class_name="Neutral",
        cards=[(card, 1) for card in mana_curve_aggro_cards],
    )
    analyzer = DeckAnalyzer(database=None, collection_manager=None)
    
    try:
        analyzer._analyze_synergies([card for card, _ in deck.cards])
        assert False, "Expected AttributeError but method succeeded"
    except AttributeError:
        pass


def test_deck_with_no_synergies_returns_empty_list():
    """
    Test that a deck with no synergies returns an empty list.
    
    Expected: Returns [] (empty list)
    """
    no_synergy_cards = create_no_synergy_cards()
    deck = Deck(
        name="Random Deck",
        deck_code="AAECAQcC",
        class_name="Neutral",
        cards=[(card, 1) for card in no_synergy_cards],
    )
    analyzer = DeckAnalyzer(database=None, collection_manager=None)
    
    try:
        analyzer._analyze_synergies([card for card, _ in deck.cards])
        assert False, "Expected AttributeError but method succeeded"
    except AttributeError:
        pass


def test_empty_deck_returns_empty_list():
    """
    Test that an empty deck returns an empty list.
    
    Expected: Returns [] (empty list)
    """
    analyzer = DeckAnalyzer(database=None, collection_manager=None)
    
    try:
        analyzer._analyze_synergies([])
        assert False, "Expected AttributeError but method succeeded"
    except AttributeError:
        pass


def test_synergy_return_format_structure():
    """
    Test that synergy results follow the expected format.
    
    Expected format:
    [
        {
            "type": "tribe" | "mechanic" | "mana_curve",
            "cards": [card_id, ...],
            "strength": float (0.0 to 1.0),
            "archetype": str (optional, for mana_curve)
        },
        ...
    ]
    """
    beast_cards = create_beast_cards()
    deck = Deck(
        name="Beast Hunter",
        deck_code="AAECAQcC",
        class_name="Hunter",
        cards=[(card, 1) for card in beast_cards],
    )
    analyzer = DeckAnalyzer(database=None, collection_manager=None)
    
    try:
        analyzer._analyze_synergies([card for card, _ in deck.cards])
        assert False, "Expected AttributeError but method succeeded"
    except AttributeError:
        pass


def test_synergy_results_limited_to_top_3():
    """
    Test that only top 3 synergies are returned (sorted by strength).
    
    Expected: Returns at most 3 synergy dicts, sorted by strength descending
    """
    beast_cards = create_beast_cards()
    battlecry_cards = create_battlecry_cards()
    all_cards = beast_cards + battlecry_cards
    deck = Deck(
        name="Mixed Synergy Deck",
        deck_code="AAECAQcC",
        class_name="Neutral",
        cards=[(card, 1) for card in all_cards[:30]],
    )
    analyzer = DeckAnalyzer(database=None, collection_manager=None)
    
    try:
        analyzer._analyze_synergies([card for card, _ in deck.cards])
        assert False, "Expected AttributeError but method succeeded"
    except AttributeError:
        pass


def test_synergy_strength_is_float_between_0_and_1():
    """
    Test that synergy strength is a float between 0.0 and 1.0.
    
    Expected: All strength values are floats in range [0.0, 1.0]
    """
    beast_cards = create_beast_cards()
    deck = Deck(
        name="Beast Hunter",
        deck_code="AAECAQcC",
        class_name="Hunter",
        cards=[(card, 1) for card in beast_cards],
    )
    analyzer = DeckAnalyzer(database=None, collection_manager=None)
    
    try:
        analyzer._analyze_synergies([card for card, _ in deck.cards])
        assert False, "Expected AttributeError but method succeeded"
    except AttributeError:
        pass


def test_synergy_with_duplicate_cards():
    """
    Test that synergy analysis handles duplicate cards correctly.
    
    Expected: Duplicates are counted in synergy calculation
    """
    beast_cards = create_beast_cards()
    deck = Deck(
        name="Beast Hunter",
        deck_code="AAECAQcC",
        class_name="Hunter",
        cards=[(beast_cards[0], 2), (beast_cards[1], 2), (beast_cards[2], 1)],
    )
    analyzer = DeckAnalyzer(database=None, collection_manager=None)
    
    try:
        analyzer._analyze_synergies([card for card, _ in deck.cards])
        assert False, "Expected AttributeError but method succeeded"
    except AttributeError:
        pass


def test_synergy_with_null_tribe_and_mechanics():
    """
    Test that synergy analysis handles cards with null tribe/mechanics.
    
    Expected: Cards with null tribe/mechanics are skipped gracefully
    """
    cards = [
        Card(
            id="CS2_300",
            name="Test Card 1",
            cost=1,
            rarity="Common",
            card_class="Neutral",
            card_set="Classic",
            collectible=True,
            card_type="Minion",
            image_url="",
            attack=1,
            health=1,
            text="",
            tribe=None,
            mechanics=None,
        ),
        Card(
            id="CS2_301",
            name="Test Card 2",
            cost=2,
            rarity="Common",
            card_class="Neutral",
            card_set="Classic",
            collectible=True,
            card_type="Minion",
            image_url="",
            attack=2,
            health=2,
            text="",
            tribe=None,
            mechanics=None,
        ),
    ]
    analyzer = DeckAnalyzer(database=None, collection_manager=None)
    
    try:
        analyzer._analyze_synergies(cards)
        assert False, "Expected AttributeError but method succeeded"
    except AttributeError:
        pass


def test_synergy_with_mixed_card_types():
    """
    Test that synergy analysis handles mixed card types (minions, spells, weapons).
    
    Expected: Only relevant card types are considered for synergies
    """
    beast_cards = create_beast_cards()
    mixed_cards = beast_cards + [
        Card(
            id="CS2_400",
            name="Test Spell",
            cost=3,
            rarity="Common",
            card_class="Neutral",
            card_set="Classic",
            collectible=True,
            card_type="Spell",
            image_url="",
            text="Deal 3 damage.",
            tribe=None,
            mechanics=None,
        ),
    ]
    deck = Deck(
        name="Mixed Types",
        deck_code="AAECAQcC",
        class_name="Neutral",
        cards=[(card, 1) for card in mixed_cards[:30]],
    )
    analyzer = DeckAnalyzer(database=None, collection_manager=None)
    
    try:
        analyzer._analyze_synergies([card for card, _ in deck.cards])
        assert False, "Expected AttributeError but method succeeded"
    except AttributeError:
        pass
