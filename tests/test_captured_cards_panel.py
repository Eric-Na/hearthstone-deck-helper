"""
Tests for CapturedCardsPanel widget (TDD RED phase).

This test suite defines the expected behavior of the CapturedCardsPanel widget
before implementation. Tests should FAIL until the widget is implemented.

Features to test:
- Empty state rendering
- Card display with name, quantity, page number
- Scroll behavior for large datasets (100+ cards)
- Signal emission on card selection
"""

import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
from PyQt6.QtCore import Qt, QPoint, pyqtSignal
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from ui.widgets import CapturedCardsPanel


# Fixture for QApplication (required for PyQt6 widgets)
@pytest.fixture(scope="module")
def qapp():
    """Create QApplication instance for testing PyQt6 widgets."""
    app = QApplication.instance()
    if app is None:
        app = QApplication(sys.argv)
    yield app
    # Don't quit - other tests may need it


# Fixture for mock database
@pytest.fixture
def mock_database():
    """Create mock database for testing."""
    db = MagicMock()
    db.get_card_by_id.return_value = {
        "card_id": "CS2_189",
        "name": "Fireball",
        "cost": 4,
        "rarity": "Common",
        "card_class": "Mage",
    }
    return db


# Fixture for mock image service
@pytest.fixture
def mock_image_service():
    """Create mock image service for testing."""
    service = MagicMock()
    service.get_card_image.return_value = None  # Return None for now
    return service


class TestCapturedCardsPanelEmptyState:
    """Tests for empty state rendering."""
    
    def test_panel_renders_empty_state_message_when_no_cards_loaded(
        self, qapp, mock_database, mock_image_service
    ):
        """Test that panel displays empty state message when no cards are loaded."""
        panel = CapturedCardsPanel(mock_database, mock_image_service)
        
        # Panel should exist
        assert panel is not None
        
        # Should have empty state label visible
        assert hasattr(panel, "empty_state_label")
        assert panel.empty_state_label.isVisible()
        
        # Empty state message should be informative
        empty_text = panel.empty_state_label.text()
        assert "no cards" in empty_text.lower() or "empty" in empty_text.lower()
        
        # Card container should be empty or hidden
        assert hasattr(panel, "card_container")
        card_count = panel.card_container.layout().count()
        assert card_count == 0 or not panel.card_container.isVisible()
    
    def test_panel_hides_empty_state_when_cards_loaded(
        self, qapp, mock_database, mock_image_service
    ):
        """Test that empty state is hidden when cards are loaded."""
        panel = CapturedCardsPanel(mock_database, mock_image_service)
        
        # Load mock card data
        mock_cards = [
            {"name": "Fireball", "quantity": 2, "page_number": 1},
            {"name": "Frostbolt", "quantity": 1, "page_number": 1},
        ]
        
        panel.load_cards(mock_cards)
        
        # Empty state should be hidden
        assert not panel.empty_state_label.isVisible()
        
        # Card container should be visible
        assert panel.card_container.isVisible()


class TestCapturedCardsPanelCardDisplay:
    """Tests for card display functionality."""
    
    def test_panel_displays_card_name_correctly(
        self, qapp, mock_database, mock_image_service
    ):
        """Test that panel displays card names correctly."""
        panel = CapturedCardsPanel(mock_database, mock_image_service)
        
        mock_cards = [
            {"name": "Fireball", "quantity": 2, "page_number": 1},
            {"name": "Frostbolt", "quantity": 1, "page_number": 2},
            {"name": "Arcane Intellect", "quantity": 2, "page_number": 3},
        ]
        
        panel.load_cards(mock_cards)
        
        # Should have 3 card widgets
        assert len(panel.card_widgets) == 3
        
        # Each card widget should display the correct name
        for i, card_data in enumerate(mock_cards):
            card_widget = panel.card_widgets[i]
            assert hasattr(card_widget, "name_label")
            assert card_widget.name_label.text() == card_data["name"]
    
    def test_panel_displays_quantity_correctly(
        self, qapp, mock_database, mock_image_service
    ):
        """Test that panel displays card quantities (1x/2x) correctly."""
        panel = CapturedCardsPanel(mock_database, mock_image_service)
        
        mock_cards = [
            {"name": "Fireball", "quantity": 2, "page_number": 1},
            {"name": "Frostbolt", "quantity": 1, "page_number": 2},
        ]
        
        panel.load_cards(mock_cards)
        
        # First card should show "2x"
        card_widget_1 = panel.card_widgets[0]
        assert hasattr(card_widget_1, "quantity_label")
        assert "2x" in card_widget_1.quantity_label.text()
        
        # Second card should show "1x"
        card_widget_2 = panel.card_widgets[1]
        assert hasattr(card_widget_2, "quantity_label")
        assert "1x" in card_widget_2.quantity_label.text()
    
    def test_panel_displays_page_number_correctly(
        self, qapp, mock_database, mock_image_service
    ):
        """Test that panel displays page numbers correctly."""
        panel = CapturedCardsPanel(mock_database, mock_image_service)
        
        mock_cards = [
            {"name": "Fireball", "quantity": 2, "page_number": 1},
            {"name": "Frostbolt", "quantity": 1, "page_number": 5},
            {"name": "Arcane Intellect", "quantity": 2, "page_number": 12},
        ]
        
        panel.load_cards(mock_cards)
        
        # Each card should display page number
        for i, card_data in enumerate(mock_cards):
            card_widget = panel.card_widgets[i]
            assert hasattr(card_widget, "page_label")
            page_text = card_widget.page_label.text()
            assert str(card_data["page_number"]) in page_text


class TestCapturedCardsPanelScrollBehavior:
    """Tests for scroll behavior with large datasets."""
    
    def test_panel_handles_100_plus_cards_with_scroll(
        self, qapp, mock_database, mock_image_service
    ):
        """Test that panel handles 100+ cards with proper scroll behavior."""
        panel = CapturedCardsPanel(mock_database, mock_image_service)
        
        # Generate 150 mock cards
        mock_cards = [
            {
                "name": f"Card {i}",
                "quantity": (i % 2) + 1,  # Alternate between 1 and 2
                "page_number": (i // 10) + 1,  # 10 cards per page
            }
            for i in range(150)
        ]
        
        panel.load_cards(mock_cards)
        
        # Should have 150 card widgets
        assert len(panel.card_widgets) == 150
        
        # Panel should have a scroll area
        assert hasattr(panel, "scroll_area")
        assert panel.scroll_area is not None
        
        # Scroll area should be scrollable
        assert panel.scroll_area.verticalScrollBar() is not None
        
        # Scroll bar should be enabled (content exceeds viewport)
        scrollbar = panel.scroll_area.verticalScrollBar()
        assert scrollbar.maximum() > 0  # Scrollable content
    
    def test_panel_scroll_area_has_correct_policy(
        self, qapp, mock_database, mock_image_service
    ):
        """Test that scroll area has correct scroll bar policies."""
        panel = CapturedCardsPanel(mock_database, mock_image_service)
        
        # Load enough cards to trigger scrolling
        mock_cards = [
            {"name": f"Card {i}", "quantity": 1, "page_number": i}
            for i in range(50)
        ]
        
        panel.load_cards(mock_cards)
        
        # Horizontal scroll should be disabled
        h_policy = panel.scroll_area.horizontalScrollBarPolicy()
        assert h_policy == Qt.ScrollBarPolicy.ScrollBarAlwaysOff
        
        # Vertical scroll should be enabled as needed
        v_policy = panel.scroll_area.verticalScrollBarPolicy()
        assert v_policy in [
            Qt.ScrollBarPolicy.ScrollBarAsNeeded,
            Qt.ScrollBarPolicy.ScrollBarAlwaysOn,
        ]


class TestCapturedCardsPanelSignals:
    """Tests for signal emission on card interaction."""
    
    def test_panel_emits_card_selected_signal_on_card_click(
        self, qapp, mock_database, mock_image_service
    ):
        """Test that panel emits card_selected signal when card is clicked."""
        panel = CapturedCardsPanel(mock_database, mock_image_service)
        
        # Verify signal exists
        assert hasattr(panel, "card_selected")
        assert isinstance(panel.card_selected, pyqtSignal.__class__)
        
        mock_cards = [
            {"name": "Fireball", "quantity": 2, "page_number": 1},
            {"name": "Frostbolt", "quantity": 1, "page_number": 2},
        ]
        
        panel.load_cards(mock_cards)
        
        # Connect signal to mock slot
        signal_received = []
        
        def on_card_selected(card_data):
            signal_received.append(card_data)
        
        panel.card_selected.connect(on_card_selected)
        
        # Simulate click on first card
        first_card_widget = panel.card_widgets[0]
        QTest.mouseClick(first_card_widget, Qt.MouseButton.LeftButton)
        
        # Signal should have been emitted with correct data
        assert len(signal_received) == 1
        assert signal_received[0]["name"] == "Fireball"
        assert signal_received[0]["quantity"] == 2
        assert signal_received[0]["page_number"] == 1
    
    def test_panel_emits_correct_data_for_different_cards(
        self, qapp, mock_database, mock_image_service
    ):
        """Test that clicking different cards emits correct data."""
        panel = CapturedCardsPanel(mock_database, mock_image_service)
        
        mock_cards = [
            {"name": "Fireball", "quantity": 2, "page_number": 1},
            {"name": "Frostbolt", "quantity": 1, "page_number": 2},
            {"name": "Arcane Intellect", "quantity": 2, "page_number": 3},
        ]
        
        panel.load_cards(mock_cards)
        
        signal_received = []
        panel.card_selected.connect(lambda data: signal_received.append(data))
        
        # Click second card
        second_card_widget = panel.card_widgets[1]
        QTest.mouseClick(second_card_widget, Qt.MouseButton.LeftButton)
        
        # Should emit data for second card
        assert len(signal_received) == 1
        assert signal_received[0]["name"] == "Frostbolt"
        assert signal_received[0]["page_number"] == 2
        
        # Click third card
        third_card_widget = panel.card_widgets[2]
        QTest.mouseClick(third_card_widget, Qt.MouseButton.LeftButton)
        
        # Should emit data for third card
        assert len(signal_received) == 2
        assert signal_received[1]["name"] == "Arcane Intellect"
        assert signal_received[1]["page_number"] == 3


class TestCapturedCardsPanelEdgeCases:
    """Tests for edge cases and error handling."""
    
    def test_panel_handles_empty_card_list(
        self, qapp, mock_database, mock_image_service
    ):
        """Test that panel handles empty card list gracefully."""
        panel = CapturedCardsPanel(mock_database, mock_image_service)
        
        # Load empty list
        panel.load_cards([])
        
        # Should show empty state
        assert panel.empty_state_label.isVisible()
        assert len(panel.card_widgets) == 0
    
    def test_panel_handles_none_card_list(
        self, qapp, mock_database, mock_image_service
    ):
        """Test that panel handles None card list gracefully."""
        panel = CapturedCardsPanel(mock_database, mock_image_service)
        
        # Load None
        panel.load_cards(None)
        
        # Should show empty state
        assert panel.empty_state_label.isVisible()
        assert len(panel.card_widgets) == 0
    
    def test_panel_clears_previous_cards_on_reload(
        self, qapp, mock_database, mock_image_service
    ):
        """Test that panel clears previous cards when loading new data."""
        panel = CapturedCardsPanel(mock_database, mock_image_service)
        
        # Load first set of cards
        first_cards = [
            {"name": "Fireball", "quantity": 2, "page_number": 1},
            {"name": "Frostbolt", "quantity": 1, "page_number": 2},
        ]
        panel.load_cards(first_cards)
        assert len(panel.card_widgets) == 2
        
        # Load second set of cards
        second_cards = [
            {"name": "Arcane Intellect", "quantity": 2, "page_number": 1},
        ]
        panel.load_cards(second_cards)
        
        # Should only have 1 card widget now
        assert len(panel.card_widgets) == 1
        assert panel.card_widgets[0].name_label.text() == "Arcane Intellect"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
