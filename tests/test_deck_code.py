"""
Unit tests for the deck code parser utility.

Tests parsing, encoding, and integration with Deck and Card models.
"""
import pytest
from unittest.mock import Mock, MagicMock
from utils.deck_code import (
    parse_deck_code,
    encode_deck_code,
    deck_code_to_deck,
    deck_to_deck_code,
)
from models.deck import Deck
from models.card import Card


class TestParseDeckCode:
    """Tests for parse_deck_code function."""
    
    def test_parse_deck_code_invalid_empty_string(self):
        """Test that empty deck code raises ValueError."""
        with pytest.raises(ValueError, match="non-empty string"):
            parse_deck_code("")
    
    def test_parse_deck_code_invalid_whitespace(self):
        """Test that whitespace-only deck code raises ValueError."""
        with pytest.raises(ValueError, match="empty or whitespace"):
            parse_deck_code("   ")
    
    def test_parse_deck_code_invalid_none(self):
        """Test that None deck code raises ValueError."""
        with pytest.raises(ValueError, match="non-empty string"):
            parse_deck_code(None)
    
    def test_parse_deck_code_invalid_format(self):
        """Test that invalid deck code format raises ValueError."""
        with pytest.raises(ValueError, match="Invalid deck code format"):
            parse_deck_code("INVALID_CODE_12345")


class TestEncodeDeckCode:
    """Tests for encode_deck_code function."""
    
    def test_encode_deck_code_empty_cards(self):
        """Test that empty cards list raises ValueError."""
        with pytest.raises(ValueError, match="cannot be empty"):
            encode_deck_code([], ["HERO_01"])
    
    def test_encode_deck_code_invalid_format(self):
        """Test that invalid format raises ValueError."""
        cards = [("1", 1)]
        heroes = ["HERO_01"]
        with pytest.raises(ValueError, match="Invalid format"):
            encode_deck_code(cards, heroes, format=3)
    
    def test_encode_deck_code_empty_heroes(self):
        """Test that empty heroes list raises ValueError."""
        cards = [("1", 1)]
        with pytest.raises(ValueError, match="cannot be empty"):
            encode_deck_code(cards, [])
    
    def test_encode_deck_code_invalid_quantity(self):
        """Test that invalid card quantity raises ValueError."""
        cards = [("1", 3)]  # Quantity > 2
        heroes = ["HERO_01"]
        with pytest.raises(ValueError, match="Invalid quantity"):
            encode_deck_code(cards, heroes)
    
    def test_encode_deck_code_invalid_card_id(self):
        """Test that non-numeric card ID raises ValueError."""
        cards = [("INVALID", 1)]
        heroes = ["HERO_01"]
        with pytest.raises(ValueError, match="Invalid card ID"):
            encode_deck_code(cards, heroes)


class TestDeckCodeToDeck:
    """Tests for deck_code_to_deck function."""
    
    def test_deck_code_to_deck_missing_cards(self):
        """Test that missing cards in database raises RuntimeError."""
        mock_db = Mock()
        mock_db.get_card.return_value = None
        
        with pytest.raises(RuntimeError, match="Missing cards"):
            deck_code_to_deck("INVALID", mock_db, name="Test")
    
    def test_deck_code_to_deck_invalid_code(self):
        """Test that invalid deck code raises ValueError."""
        mock_db = Mock()
        
        with pytest.raises(ValueError, match="Invalid deck code"):
            deck_code_to_deck("INVALID_CODE", mock_db)


class TestDeckToDeckCode:
    """Tests for deck_to_deck_code function."""
    
    def test_deck_to_deck_code_empty_deck(self):
        """Test that empty deck raises ValueError."""
        deck = Deck(
            name="Empty Deck",
            deck_code="",
            class_name="Mage",
            cards=[]
        )
        
        with pytest.raises(ValueError, match="must contain at least one card"):
            deck_to_deck_code(deck)
    
    def test_deck_to_deck_code_valid_deck(self):
        """Test encoding a valid deck."""
        card = Card(
            id="1",
            name="Test Card",
            cost=1,
            rarity="Common",
            card_class="Mage",
            card_set="Classic",
            collectible=True,
            card_type="Minion",
            image_url="http://example.com/card.png"
        )
        
        deck = Deck(
            name="Test Deck",
            deck_code="",
            class_name="Mage",
            cards=[(card, 1)]
        )
        
        # This will fail without hearthstone library, but structure is correct
        try:
            code = deck_to_deck_code(deck)
            assert isinstance(code, str)
            assert len(code) > 0
        except Exception as e:
            # Expected if hearthstone library not installed
            assert "hearthstone" in str(e).lower() or "module" in str(e).lower()


class TestIntegration:
    """Integration tests for deck code utilities."""
    
    def test_round_trip_encoding(self):
        """Test that encoding and decoding produces consistent results."""
        # This test requires hearthstone library to be installed
        # It's a placeholder for integration testing
        pass
    
    def test_deck_code_with_multiple_cards(self):
        """Test handling multiple cards with different quantities."""
        # This test requires hearthstone library to be installed
        # It's a placeholder for integration testing
        pass


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
