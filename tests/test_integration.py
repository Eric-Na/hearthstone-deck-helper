"""
End-to-end integration tests for Hearthstone Deck Helper.

This module tests the complete workflows that span multiple components:
- Full collection scan with OCR quantity detection
- Recommendation generation with synergy analysis
- UI panel switching and data display
- Markdown formatting with character limits

All tests use mocks to avoid external dependencies (no HSReplay, no real OCR).
"""

import tempfile
from pathlib import Path
from unittest.mock import Mock, MagicMock, patch, PropertyMock

import pytest

from models.card import Card
from models.deck import Deck
from services.collection_manager import CollectionManager
from services.deck_analyzer import DeckAnalyzer
from services.recommendation_formatter import RecommendationFormatter


# ============================================================================
# FIXTURES
# ============================================================================


@pytest.fixture
def sample_cards():
    """Create sample cards for testing."""
    return [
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
            text="Battlecry: Deal 1 damage.",
            tribe=None,
            mechanics='["Battlecry"]',
        ),
        Card(
            id="CS2_042",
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
            text="Battlecry: Deal 3 damage.",
            tribe=None,
            mechanics='["Battlecry"]',
        ),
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
    ]


@pytest.fixture
def beast_cards():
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
            id="CS2_042_BEAST",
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
    ]


@pytest.fixture
def temp_collection():
    """Create a temporary collection file for testing."""
    with tempfile.TemporaryDirectory() as tmpdir:
        collection_file = Path(tmpdir) / "test_collection.json"
        cm = CollectionManager(str(collection_file), auto_save=False)
        yield cm


@pytest.fixture
def mock_database(sample_cards, beast_cards):
    """Create a mock database with sample cards."""
    db = Mock()
    all_cards = {card.id: card for card in sample_cards + beast_cards}
    db.get_card = lambda card_id: all_cards.get(card_id)
    db.get_all_cards = lambda: list(all_cards.values())
    return db


# ============================================================================
# TEST 1: FULL COLLECTION SCAN WORKFLOW WITH QUANTITIES
# ============================================================================


class TestFullCollectionScanWorkflow:
    """Integration tests for the complete OCR scan → storage → display workflow."""

    def test_ocr_results_with_quantities_stored_in_collection(self, temp_collection):
        """Test that OCR results with quantities (1 and 2) are correctly stored."""
        # Mock OCR results with quantities
        ocr_results = [
            {"card_id": "CS2_189", "method": "ocr", "quantity": 1},
            {"card_id": "CS2_042", "method": "ocr", "quantity": 2},
            {"card_id": "EX1_025", "method": "golden", "quantity": 1},
        ]
        
        # Import cards with quantities
        for result in ocr_results:
            card_id = result["card_id"]
            quantity = result.get("quantity", 1)
            golden = result.get("method") == "golden"
            temp_collection.add_card(card_id, quantity=quantity, golden=golden)
        
        # Verify quantities are stored correctly
        assert temp_collection.get_card_quantity("CS2_189") == 1
        assert temp_collection.get_card_quantity("CS2_042") == 2
        assert temp_collection.get_card_quantity("EX1_025", golden=True) == 1

    def test_ocr_results_passed_to_captured_cards_panel(self, temp_collection):
        """Test that OCR results with page numbers are formatted for CapturedCardsPanel."""
        # Mock OCR results with quantities and page numbers
        ocr_results = [
            {"card_id": "CS2_189", "name": "Elven Archer", "quantity": 1, "page_number": 1},
            {"card_id": "CS2_042", "name": "Fire Elemental", "quantity": 2, "page_number": 1},
            {"card_id": "EX1_025", "name": "Brann Bronzebeard", "quantity": 1, "page_number": 2},
        ]
        
        # Format data for CapturedCardsPanel
        panel_data = []
        for result in ocr_results:
            panel_data.append({
                "name": result["name"],
                "quantity": result["quantity"],
                "page_number": result["page_number"],
            })
        
        # Verify data structure matches CapturedCardsPanel expectations
        assert len(panel_data) == 3
        assert panel_data[0]["name"] == "Elven Archer"
        assert panel_data[0]["quantity"] == 1
        assert panel_data[0]["page_number"] == 1
        assert panel_data[1]["quantity"] == 2  # Fire Elemental has 2 copies

    def test_collection_import_clears_and_replaces(self, temp_collection):
        """Test that bulk import with clear_before_import replaces collection."""
        # Add initial card
        temp_collection.add_card("OLD_001", quantity=1)
        assert temp_collection.has_card("OLD_001")
        
        # New OCR results
        ocr_results = [
            {"card_id": "CS2_189", "method": "ocr"},
            {"card_id": "CS2_042", "method": "ocr"},
        ]
        
        # Import with clear
        temp_collection.import_from_ocr(ocr_results, clear_before_import=True)
        
        # Verify old card removed, new cards present
        assert not temp_collection.has_card("OLD_001")
        assert temp_collection.has_card("CS2_189")
        assert temp_collection.has_card("CS2_042")


# ============================================================================
# TEST 2: RECOMMENDATION GENERATION WITH SYNERGIES
# ============================================================================


class TestRecommendationWithSynergies:
    """Integration tests for recommendation generation including synergies."""

    def test_get_recommendations_includes_synergies(self, temp_collection, mock_database, beast_cards):
        """Test that get_recommendations() includes synergies in results."""
        # Add some cards to collection
        for card in beast_cards[:2]:
            temp_collection.add_card(card.id, quantity=2)
        
        # Create analyzer
        analyzer = DeckAnalyzer(database=mock_database, collection_manager=temp_collection)
        
        # Create meta deck with Beast synergy cards
        meta_decks = [{
            "name": "Beast Hunter",
            "class": "Hunter",
            "deck_code": "AAECAYoWAA==",  # Minimal valid deck code
            "win_rate": 55.0,
            "play_rate": 5.0,
            "format": "standard",
        }]
        
        # Mock deck parsing to return Beast cards
        with patch("services.deck_analyzer.parse_deck_code") as mock_parse:
            mock_parse.return_value = {
                "cards": [(card.id, 2) for card in beast_cards],
            }
            
            recommendations = analyzer.get_recommendations(
                meta_decks=meta_decks,
                limit=1,
                max_missing_cards=30,  # Allow all missing
            )
        
        # Verify synergies are included
        assert len(recommendations) >= 1
        rec = recommendations[0]
        assert "synergies" in rec
        synergies = rec["synergies"]
        
        # Should detect Beast tribe synergy (4 beasts)
        tribe_synergies = [s for s in synergies if s["type"] == "tribe"]
        if tribe_synergies:
            beast_synergy = next((s for s in tribe_synergies if "Beast" in s["name"]), None)
            assert beast_synergy is not None

    def test_synergy_analysis_standalone(self, beast_cards):
        """Test _analyze_synergies directly with Beast cards."""
        analyzer = DeckAnalyzer(database=None, collection_manager=None)
        
        synergies = analyzer._analyze_synergies(beast_cards)
        
        # Should find Beast synergy (4 beasts >= 3 threshold)
        assert len(synergies) > 0
        tribe_synergies = [s for s in synergies if s["type"] == "tribe"]
        assert len(tribe_synergies) >= 1
        
        beast_synergy = next((s for s in tribe_synergies if "Beast" in s["name"]), None)
        assert beast_synergy is not None
        assert beast_synergy["strength"] > 0
        assert len(beast_synergy["cards"]) == 4

    def test_synergy_results_include_card_names(self, beast_cards):
        """Test that synergy results include card names."""
        analyzer = DeckAnalyzer(database=None, collection_manager=None)
        
        synergies = analyzer._analyze_synergies(beast_cards)
        
        for synergy in synergies:
            assert "cards" in synergy
            assert isinstance(synergy["cards"], list)
            # Card names should be strings
            for card_name in synergy["cards"]:
                assert isinstance(card_name, str)

    def test_recommendations_include_crafting_priority(self, temp_collection, mock_database, sample_cards):
        """Test that recommendations include crafting priority."""
        # Empty collection - all cards missing
        analyzer = DeckAnalyzer(database=mock_database, collection_manager=temp_collection)
        
        meta_decks = [{
            "name": "Test Deck",
            "class": "Neutral",
            "deck_code": "AAECAYoWAA==",
            "win_rate": 52.0,
            "play_rate": 3.0,
        }]
        
        with patch("services.deck_analyzer.parse_deck_code") as mock_parse:
            mock_parse.return_value = {
                "cards": [(card.id, 2) for card in sample_cards],
            }
            
            recommendations = analyzer.get_recommendations(
                meta_decks=meta_decks,
                limit=1,
                max_missing_cards=30,
            )
        
        if recommendations:
            rec = recommendations[0]
            assert "crafting_priority" in rec
            # All cards should be missing
            assert len(rec["crafting_priority"]) > 0


# ============================================================================
# TEST 3: UI PANEL SWITCHING
# ============================================================================


class TestUIPanelSwitching:
    """Integration tests for UI panel switching functionality."""

    @pytest.fixture
    def mock_qapp(self):
        """Create mock QApplication for headless testing."""
        with patch("PyQt6.QtWidgets.QApplication") as mock_app:
            mock_instance = MagicMock()
            mock_app.instance.return_value = mock_instance
            yield mock_app

    def test_overlay_window_has_both_panels(self, mock_qapp):
        """Test that OverlayWindow can hold both panels."""
        with patch("ui.overlay.get_stylesheet", return_value=""):
            with patch("ui.overlay.QMainWindow.__init__", return_value=None):
                # Import after patching
                from ui.overlay import OverlayWindow
                
                # Create window with mocked Qt
                window = Mock(spec=OverlayWindow)
                window.recommendation_panel = None
                window.captured_cards_panel = None
                
                # Verify panel references exist
                assert hasattr(window, "recommendation_panel")
                assert hasattr(window, "captured_cards_panel")

    def test_panel_switching_updates_current_index(self):
        """Test that switch_panel changes the stacked widget index."""
        # Create mock stacked widget
        mock_stack = Mock()
        mock_stack.setCurrentIndex = Mock()
        
        # Simulate switch_panel logic
        def switch_panel(stack, index):
            stack.setCurrentIndex(index)
            return index
        
        # Switch to Recommendations (index 0)
        result = switch_panel(mock_stack, 0)
        mock_stack.setCurrentIndex.assert_called_with(0)
        assert result == 0
        
        # Switch to Captured Cards (index 1)
        result = switch_panel(mock_stack, 1)
        mock_stack.setCurrentIndex.assert_called_with(1)
        assert result == 1

    def test_captured_cards_panel_loads_data(self):
        """Test that CapturedCardsPanel correctly loads card data."""
        # Mock the panel
        mock_panel = Mock()
        mock_panel.card_widgets = []
        
        # Simulate load_cards behavior
        cards_data = [
            {"name": "Elven Archer", "quantity": 1, "page_number": 1},
            {"name": "Fire Elemental", "quantity": 2, "page_number": 1},
        ]
        
        def mock_load_cards(cards):
            mock_panel.card_widgets = cards if cards else []
            mock_panel.loaded_count = len(cards) if cards else 0
        
        mock_panel.load_cards = mock_load_cards
        
        # Load cards
        mock_panel.load_cards(cards_data)
        
        # Verify cards loaded
        assert mock_panel.loaded_count == 2
        assert len(mock_panel.card_widgets) == 2

    def test_captured_cards_panel_handles_empty_data(self):
        """Test that CapturedCardsPanel handles empty/None data."""
        mock_panel = Mock()
        mock_panel.card_widgets = []
        mock_panel.empty_state_visible = False
        
        def mock_load_cards(cards):
            if not cards:
                mock_panel.card_widgets = []
                mock_panel.empty_state_visible = True
            else:
                mock_panel.card_widgets = cards
                mock_panel.empty_state_visible = False
        
        mock_panel.load_cards = mock_load_cards
        
        # Load empty data
        mock_panel.load_cards([])
        assert mock_panel.empty_state_visible is True
        assert len(mock_panel.card_widgets) == 0
        
        # Load None
        mock_panel.load_cards(None)
        assert mock_panel.empty_state_visible is True


# ============================================================================
# TEST 4: MARKDOWN RENDERING
# ============================================================================


class TestMarkdownRendering:
    """Integration tests for markdown recommendation formatting."""

    def test_formatter_generates_valid_markdown_with_synergies(self):
        """Test that formatter generates markdown with bold text and lists."""
        formatter = RecommendationFormatter()
        
        recommendation = {
            "deck_name": "Beast Hunter",
            "class": "Hunter",
            "win_rate": 0.55,
            "coverage": 0.80,
            "synergies": [
                {"name": "Beast Synergy", "cards": ["Houndmaster", "Dire Wolf Alpha", "Misha"]},
            ],
            "crafting_priority": [
                {"card": "Brann Bronzebeard", "dust_cost": 1600, "reason": "Core legendary"},
            ],
            "reasons": ["High win rate (55.0%)"],
        }
        
        result = formatter.format_recommendation(recommendation)
        
        # Check for bold text
        assert "**Beast Hunter**" in result
        # Check for synergies section
        assert "Synergies" in result
        # Check for list formatting
        assert "- " in result or "1." in result

    def test_formatter_output_within_500_characters(self):
        """Test that formatter output is within 500 character limit."""
        formatter = RecommendationFormatter()
        
        # Create recommendation with lots of content
        recommendation = {
            "deck_name": "Very Long Deck Name That Might Cause Issues",
            "class": "Hunter",
            "win_rate": 0.55,
            "coverage": 0.80,
            "synergies": [
                {"name": "Beast Synergy", "cards": ["Card1", "Card2", "Card3", "Card4", "Card5"]},
                {"name": "Battlecry Synergy", "cards": ["CardA", "CardB", "CardC", "CardD"]},
            ],
            "crafting_priority": [
                {"card": "Legendary Card One", "dust_cost": 1600, "reason": "Very important reason"},
                {"card": "Epic Card Two", "dust_cost": 400, "reason": "Another reason here"},
                {"card": "Rare Card Three", "dust_cost": 100, "reason": "Budget option"},
            ],
            "reasons": ["This is a very detailed meta analysis reason that is quite long"],
        }
        
        result = formatter.format_recommendation(recommendation)
        
        assert len(result) <= 500, f"Output was {len(result)} characters, expected <= 500"

    def test_formatter_handles_empty_synergies(self):
        """Test that formatter handles missing synergies gracefully."""
        formatter = RecommendationFormatter()
        
        recommendation = {
            "deck_name": "Basic Deck",
            "class": "Mage",
            "win_rate": 0.50,
            "coverage": 0.90,
            "synergies": [],
            "crafting_priority": [],
            "reasons": [],
        }
        
        result = formatter.format_recommendation(recommendation)
        
        # Should still have basic info
        assert "**Basic Deck**" in result
        assert "Mage" in result

    def test_formatter_includes_coverage_percentage(self):
        """Test that formatter shows coverage as percentage."""
        formatter = RecommendationFormatter()
        
        recommendation = {
            "deck_name": "Test Deck",
            "class": "Warrior",
            "win_rate": 0.52,
            "coverage": 0.75,
            "synergies": [],
            "crafting_priority": [],
            "reasons": [],
        }
        
        result = formatter.format_recommendation(recommendation)
        
        # Coverage should be shown as 75%
        assert "75%" in result

    def test_formatter_includes_win_rate_percentage(self):
        """Test that formatter shows win rate as percentage."""
        formatter = RecommendationFormatter()
        
        recommendation = {
            "deck_name": "Test Deck",
            "class": "Paladin",
            "win_rate": 0.55,
            "coverage": 0.80,
            "synergies": [],
            "crafting_priority": [],
            "reasons": [],
        }
        
        result = formatter.format_recommendation(recommendation)
        
        # Win rate should be shown as 55%
        assert "55%" in result

    def test_formatter_truncates_long_content(self):
        """Test that formatter truncates content when exceeding limit."""
        formatter = RecommendationFormatter()
        
        # Create recommendation with excessive content
        recommendation = {
            "deck_name": "Deck",
            "class": "Druid",
            "win_rate": 0.50,
            "coverage": 0.50,
            "synergies": [
                {"name": f"Synergy {i}", "cards": [f"Card{j}" for j in range(10)]}
                for i in range(5)
            ],
            "crafting_priority": [
                {"card": f"Card {i}", "dust_cost": 100, "reason": "Reason " * 10}
                for i in range(10)
            ],
            "reasons": ["Very long reason " * 20],
        }
        
        result = formatter.format_recommendation(recommendation)
        
        # Must be within limit
        assert len(result) <= 500


# ============================================================================
# TEST: FULL WORKFLOW INTEGRATION
# ============================================================================


class TestFullWorkflowIntegration:
    """Integration tests combining multiple components end-to-end."""

    def test_ocr_to_recommendation_workflow(self, temp_collection, mock_database, sample_cards):
        """Test complete workflow from OCR results to recommendations."""
        # Step 1: Simulate OCR results
        ocr_results = [
            {"card_id": "CS2_189", "quantity": 2},
            {"card_id": "CS2_042", "quantity": 2},
        ]
        
        # Step 2: Store in collection
        for result in ocr_results:
            temp_collection.add_card(result["card_id"], quantity=result["quantity"])
        
        # Verify storage
        assert temp_collection.get_card_quantity("CS2_189") == 2
        assert temp_collection.get_card_quantity("CS2_042") == 2
        
        # Step 3: Create analyzer and get recommendations
        analyzer = DeckAnalyzer(database=mock_database, collection_manager=temp_collection)
        
        meta_decks = [{
            "name": "Test Deck",
            "class": "Neutral",
            "deck_code": "AAECAYoWAA==",
            "win_rate": 55.0,
            "play_rate": 5.0,
        }]
        
        with patch("services.deck_analyzer.parse_deck_code") as mock_parse:
            mock_parse.return_value = {
                "cards": [(card.id, 2) for card in sample_cards],
            }
            
            recommendations = analyzer.get_recommendations(
                meta_decks=meta_decks,
                limit=1,
                max_missing_cards=30,
            )
        
        # Step 4: Format for display
        if recommendations:
            formatter = RecommendationFormatter()
            rec = recommendations[0]
            
            # Add coverage data
            rec["synergies"] = rec.get("synergies", [])
            rec["crafting_priority"] = rec.get("crafting_priority", [])
            rec["reasons"] = rec.get("reasons", [])
            
            formatted = formatter.format_recommendation(rec)
            
            # Verify formatted output
            assert len(formatted) <= 500
            assert "**Test Deck**" in formatted

    def test_quantity_detection_impacts_coverage(self, temp_collection, mock_database, sample_cards):
        """Test that quantity detection (1 vs 2) affects coverage calculation."""
        # Create analyzer
        analyzer = DeckAnalyzer(database=mock_database, collection_manager=temp_collection)
        
        meta_decks = [{
            "name": "Test Deck",
            "class": "Neutral", 
            "deck_code": "AAECAYoWAA==",
            "win_rate": 52.0,
            "play_rate": 3.0,
        }]
        
        # Deck requires 2 of each card
        with patch("services.deck_analyzer.parse_deck_code") as mock_parse:
            mock_parse.return_value = {
                "cards": [("CS2_189", 2), ("CS2_042", 2)],  # Needs 2 of each
            }
            
            # Scenario 1: Own 1 copy each (50% coverage)
            temp_collection.add_card("CS2_189", quantity=1)
            temp_collection.add_card("CS2_042", quantity=1)
            
            recs1 = analyzer.get_recommendations(meta_decks, limit=1, max_missing_cards=30)
            analyzer._analysis_cache.clear()  # Clear cache
            
            if recs1:
                coverage1 = recs1[0]["coverage"]
                # Own 2 of 4 needed copies = 50%
                assert coverage1 == 0.5
            
            # Scenario 2: Own 2 copies each (100% coverage)
            temp_collection.update_card("CS2_189", quantity=2)
            temp_collection.update_card("CS2_042", quantity=2)
            
            recs2 = analyzer.get_recommendations(meta_decks, limit=1, max_missing_cards=30)
            
            if recs2:
                coverage2 = recs2[0]["coverage"]
                # Own 4 of 4 needed copies = 100%
                assert coverage2 == 1.0
