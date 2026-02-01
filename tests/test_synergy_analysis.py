"""
Tests for synergy analysis in DeckAnalyzer.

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
            mechanics='["Battlecry"]',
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
    """Test that Beast tribe synergy is detected when 3+ Beasts present."""
    beast_cards = create_beast_cards()
    analyzer = DeckAnalyzer(database=None, collection_manager=None)

    result = analyzer._analyze_synergies(beast_cards)

    assert len(result) > 0
    tribe_synergies = [s for s in result if s["type"] == "tribe"]
    assert len(tribe_synergies) >= 1
    beast_synergy = next((s for s in tribe_synergies if "Beast" in s["name"]), None)
    assert beast_synergy is not None
    assert beast_synergy["strength"] > 0


def test_beast_synergy_strength_calculation():
    """Test that Beast synergy strength is calculated correctly."""
    beast_cards = create_beast_cards()
    analyzer = DeckAnalyzer(database=None, collection_manager=None)

    result = analyzer._analyze_synergies(beast_cards)

    beast_synergy = next((s for s in result if s["type"] == "tribe" and "Beast" in s["name"]), None)
    assert beast_synergy is not None
    expected_strength = 5 / 30.0 * 0.9
    assert abs(beast_synergy["strength"] - expected_strength) < 0.01


def test_beast_synergy_requires_minimum_count():
    """Test that Beast synergy requires at least 3 Beast cards."""
    beast_cards = create_beast_cards()[:2]
    analyzer = DeckAnalyzer(database=None, collection_manager=None)

    result = analyzer._analyze_synergies(beast_cards)

    tribe_synergies = [s for s in result if s["type"] == "tribe" and "Beast" in s["name"]]
    assert len(tribe_synergies) == 0


def test_detect_battlecry_synergy_with_brann():
    """Test that Battlecry synergy is detected when 5+ Battlecry cards present."""
    battlecry_cards = create_battlecry_cards()
    analyzer = DeckAnalyzer(database=None, collection_manager=None)

    result = analyzer._analyze_synergies(battlecry_cards)

    mechanic_synergies = [s for s in result if s["type"] == "mechanic"]
    assert len(mechanic_synergies) >= 1
    battlecry_synergy = next((s for s in mechanic_synergies if "Battlecry" in s["name"]), None)
    assert battlecry_synergy is not None


def test_battlecry_synergy_strength_calculation():
    """Test that Battlecry synergy strength is calculated correctly."""
    battlecry_cards = create_battlecry_cards()
    analyzer = DeckAnalyzer(database=None, collection_manager=None)

    result = analyzer._analyze_synergies(battlecry_cards)

    battlecry_synergy = next((s for s in result if s["type"] == "mechanic" and "Battlecry" in s["name"]), None)
    assert battlecry_synergy is not None
    expected_strength = 5 / 30.0 * 0.8
    assert abs(battlecry_synergy["strength"] - expected_strength) < 0.01


def test_battlecry_synergy_requires_minimum_count():
    """Test that Battlecry synergy requires at least 5 Battlecry cards."""
    battlecry_cards = create_battlecry_cards()[:3]
    analyzer = DeckAnalyzer(database=None, collection_manager=None)

    result = analyzer._analyze_synergies(battlecry_cards)

    mechanic_synergies = [s for s in result if s["type"] == "mechanic" and "Battlecry" in s["name"]]
    assert len(mechanic_synergies) == 0


def test_detect_aggro_mana_curve_synergy():
    """Test that aggro mana curve synergy is detected for low-cost decks."""
    aggro_cards = create_mana_curve_aggro_cards()
    analyzer = DeckAnalyzer(database=None, collection_manager=None)

    result = analyzer._analyze_synergies(aggro_cards)

    curve_synergies = [s for s in result if s["type"] == "curve"]
    assert len(curve_synergies) >= 1
    aggro_synergy = next((s for s in curve_synergies if s.get("archetype") == "aggro"), None)
    assert aggro_synergy is not None
    assert aggro_synergy["strength"] == 0.7


def test_detect_control_mana_curve_synergy():
    """Test that control mana curve synergy is detected for high-cost decks."""
    control_cards = create_mana_curve_control_cards()
    analyzer = DeckAnalyzer(database=None, collection_manager=None)

    result = analyzer._analyze_synergies(control_cards)

    curve_synergies = [s for s in result if s["type"] == "curve"]
    assert len(curve_synergies) >= 1
    control_synergy = next((s for s in curve_synergies if s.get("archetype") == "control"), None)
    assert control_synergy is not None
    assert control_synergy["strength"] == 0.6


def test_mana_curve_synergy_strength_calculation():
    """Test that mana curve synergy strength is calculated correctly."""
    aggro_cards = create_mana_curve_aggro_cards()
    analyzer = DeckAnalyzer(database=None, collection_manager=None)

    result = analyzer._analyze_synergies(aggro_cards)

    curve_synergy = next((s for s in result if s["type"] == "curve"), None)
    assert curve_synergy is not None
    assert 0.0 <= curve_synergy["strength"] <= 1.0


def test_deck_with_no_synergies_returns_empty_list():
    """Test that a deck with no synergies returns only curve synergy."""
    no_synergy_cards = create_no_synergy_cards()
    analyzer = DeckAnalyzer(database=None, collection_manager=None)

    result = analyzer._analyze_synergies(no_synergy_cards)

    tribe_synergies = [s for s in result if s["type"] == "tribe"]
    mechanic_synergies = [s for s in result if s["type"] == "mechanic"]
    assert len(tribe_synergies) == 0
    assert len(mechanic_synergies) == 0


def test_empty_deck_returns_empty_list():
    """Test that an empty deck returns an empty list."""
    analyzer = DeckAnalyzer(database=None, collection_manager=None)

    result = analyzer._analyze_synergies([])

    assert result == []


def test_synergy_return_format_structure():
    """Test that synergy results follow the expected format."""
    beast_cards = create_beast_cards()
    analyzer = DeckAnalyzer(database=None, collection_manager=None)

    result = analyzer._analyze_synergies(beast_cards)

    assert isinstance(result, list)
    for synergy in result:
        assert "type" in synergy
        assert synergy["type"] in ["tribe", "mechanic", "curve"]
        assert "cards" in synergy
        assert isinstance(synergy["cards"], list)
        assert "strength" in synergy
        assert isinstance(synergy["strength"], float)


def test_synergy_results_limited_to_top_3():
    """Test that only top 3 synergies are returned (sorted by strength)."""
    beast_cards = create_beast_cards()
    battlecry_cards = create_battlecry_cards()
    all_cards = beast_cards + battlecry_cards
    analyzer = DeckAnalyzer(database=None, collection_manager=None)

    result = analyzer._analyze_synergies(all_cards)

    assert len(result) <= 3
    strengths = [s["strength"] for s in result]
    assert strengths == sorted(strengths, reverse=True)


def test_synergy_strength_is_float_between_0_and_1():
    """Test that synergy strength is a float between 0.0 and 1.0."""
    beast_cards = create_beast_cards()
    analyzer = DeckAnalyzer(database=None, collection_manager=None)

    result = analyzer._analyze_synergies(beast_cards)

    for synergy in result:
        assert isinstance(synergy["strength"], float)
        assert 0.0 <= synergy["strength"] <= 1.0


def test_synergy_with_duplicate_cards():
    """Test that synergy analysis handles duplicate cards correctly."""
    beast_cards = create_beast_cards()
    duplicated_cards = beast_cards + beast_cards[:2]
    analyzer = DeckAnalyzer(database=None, collection_manager=None)

    result = analyzer._analyze_synergies(duplicated_cards)

    beast_synergy = next((s for s in result if s["type"] == "tribe" and "Beast" in s["name"]), None)
    assert beast_synergy is not None
    assert len(beast_synergy["cards"]) == 7


def test_synergy_with_null_tribe_and_mechanics():
    """Test that synergy analysis handles cards with null tribe/mechanics."""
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

    result = analyzer._analyze_synergies(cards)

    assert isinstance(result, list)
    tribe_synergies = [s for s in result if s["type"] == "tribe"]
    mechanic_synergies = [s for s in result if s["type"] == "mechanic"]
    assert len(tribe_synergies) == 0
    assert len(mechanic_synergies) == 0


def test_synergy_with_mixed_card_types():
    """Test that synergy analysis handles mixed card types."""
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
    analyzer = DeckAnalyzer(database=None, collection_manager=None)

    result = analyzer._analyze_synergies(mixed_cards)

    assert isinstance(result, list)
    beast_synergy = next((s for s in result if s["type"] == "tribe" and "Beast" in s["name"]), None)
    assert beast_synergy is not None
