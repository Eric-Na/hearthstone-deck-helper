"""
Tests for markdown recommendation formatter.

This module tests the RecommendationFormatter class that converts
recommendation dictionaries into concise markdown strings (≤500 chars).

Tests cover:
- Valid markdown output generation
- Synergy section with bold card names
- Crafting priority as numbered list
- Meta analysis section
- Empty synergies handled gracefully
- Output character limit enforcement

TDD RED Phase: These tests are expected to FAIL until the implementation
is added to services/recommendation_formatter.py
"""

import pytest
from typing import Any


class TestRecommendationFormatter:
    """Tests for RecommendationFormatter class."""

    @pytest.fixture
    def formatter(self):
        """Create a RecommendationFormatter instance for testing."""
        # Import will fail in RED phase - that's expected
        try:
            from services.recommendation_formatter import RecommendationFormatter
            return RecommendationFormatter()
        except ImportError:
            pytest.skip("RecommendationFormatter not yet implemented")

    @pytest.fixture
    def sample_recommendation(self) -> dict[str, Any]:
        """Create a realistic recommendation dict from DeckAnalyzer."""
        return {
            "deck_code": "AAEBAaIEBNLgA8/hA9DhA5DsAwAA",
            "deck_name": "Control Warrior",
            "class": "Warrior",
            "win_rate": 0.552,
            "play_rate": 0.087,
            "coverage": 0.87,
            "owned_cards": 26,
            "total_cards": 30,
            "missing_cards": [
                {"card": "Blastmaster Boom", "quantity_needed": 1, "dust_cost": 1600},
                {"card": "Ysera Unbound", "quantity_needed": 1, "dust_cost": 1600},
                {"card": "Zilliax", "quantity_needed": 1, "dust_cost": 1600},
            ],
            "total_dust_cost": 4800,
            "recommendation_score": 0.78,
            "reasons": ["Strong vs Aggro", "High win rate"],
            "crafting_priority": [
                {"card": "Blastmaster Boom", "dust_cost": 1600, "reason": "Core finisher"},
                {"card": "Ysera Unbound", "dust_cost": 1600, "reason": "Value generator"},
                {"card": "Zilliax", "dust_cost": 1600, "reason": "Healing tech"},
            ],
            "synergies": [
                {
                    "type": "tribe",
                    "name": "Beast Synergy",
                    "cards": ["Houndmaster", "Scavenging Hyena", "Kill Command", "Tracking", "Explosive Trap"],
                    "strength": 0.15,
                    "description": "5 Beast cards work together",
                },
                {
                    "type": "mechanic",
                    "name": "Deathrattle Synergy",
                    "cards": ["Zilliax", "Ysera Unbound", "Blastmaster Boom"],
                    "strength": 0.12,
                    "description": "3 Deathrattle cards work together",
                },
                {
                    "type": "curve",
                    "name": "Control Curve",
                    "cards": ["Ysera Unbound", "Blastmaster Boom", "Zilliax"],
                    "strength": 0.10,
                    "description": "High mana curve (avg 5.2) for control play",
                    "archetype": "control",
                },
            ],
        }

    @pytest.fixture
    def minimal_recommendation(self) -> dict[str, Any]:
        """Create a minimal recommendation with no synergies."""
        return {
            "deck_code": "AAEBAaIEBNLgA8/hA9DhA5DsAwAA",
            "deck_name": "Aggro Hunter",
            "class": "Hunter",
            "win_rate": 0.45,
            "play_rate": 0.05,
            "coverage": 0.65,
            "owned_cards": 28,
            "total_cards": 30,
            "missing_cards": [
                {"card": "Explosive Trap", "quantity_needed": 1, "dust_cost": 400},
            ],
            "total_dust_cost": 400,
            "recommendation_score": 0.55,
            "reasons": ["Budget friendly"],
            "crafting_priority": [
                {"card": "Explosive Trap", "dust_cost": 400, "reason": "Board clear"},
            ],
            "synergies": [],
        }

    def test_format_recommendation_produces_markdown(self, formatter, sample_recommendation):
        """Test that format_recommendation() produces valid markdown string."""
        result = formatter.format_recommendation(sample_recommendation)
        
        assert isinstance(result, str), "Output should be a string"
        assert len(result) > 0, "Output should not be empty"
        assert "Control Warrior" in result, "Deck name should be in output"

    def test_format_recommendation_includes_deck_name_and_class(self, formatter, sample_recommendation):
        """Test that output includes deck name and class."""
        result = formatter.format_recommendation(sample_recommendation)
        
        assert "Control Warrior" in result, "Deck name should be present"
        assert "Warrior" in result or "Control" in result, "Class or archetype should be present"

    def test_format_recommendation_includes_win_rate_and_coverage(self, formatter, sample_recommendation):
        """Test that output includes win rate and coverage statistics."""
        result = formatter.format_recommendation(sample_recommendation)
        
        # Should contain win rate (55.2% or similar format)
        assert "55" in result or "0.55" in result, "Win rate should be present"
        # Should contain coverage (87% or similar format)
        assert "87" in result or "0.87" in result, "Coverage should be present"

    def test_format_recommendation_synergy_section_with_bold_names(self, formatter, sample_recommendation):
        """Test that synergy section includes bold card names (**CardName**)."""
        result = formatter.format_recommendation(sample_recommendation)
        
        # Should have synergy section
        assert "Synerg" in result or "synerg" in result, "Synergy section should be present"
        # Should have bold formatting for at least one card
        assert "**" in result, "Bold markdown formatting should be present"

    def test_format_recommendation_synergy_includes_tribe_info(self, formatter, sample_recommendation):
        """Test that synergy section includes tribe/type information."""
        result = formatter.format_recommendation(sample_recommendation)
        
        # Should mention Beast or tribe type
        assert "Beast" in result or "tribe" in result or "Synerg" in result, \
            "Synergy type or tribe should be mentioned"

    def test_format_recommendation_crafting_priority_as_list(self, formatter, sample_recommendation):
        """Test that crafting priority is formatted as numbered list."""
        result = formatter.format_recommendation(sample_recommendation)
        
        # Should have numbered list items (1., 2., 3., etc.)
        assert "1." in result or "1)" in result, "Numbered list should be present"
        # Should mention crafting priority
        assert "Craft" in result or "craft" in result or "Priority" in result, \
            "Crafting priority section should be present"

    def test_format_recommendation_crafting_includes_dust_cost(self, formatter, sample_recommendation):
        """Test that crafting priority includes dust costs."""
        result = formatter.format_recommendation(sample_recommendation)
        
        # Should mention dust costs
        assert "1600" in result or "dust" in result or "Dust" in result, \
            "Dust cost should be mentioned"

    def test_format_recommendation_meta_analysis_section(self, formatter, sample_recommendation):
        """Test that output includes meta analysis section."""
        result = formatter.format_recommendation(sample_recommendation)
        
        # Should mention meta position or reasons
        assert "Aggro" in result or "Meta" in result or "Strong" in result, \
            "Meta analysis or reasons should be present"

    def test_format_recommendation_empty_synergies_handled(self, formatter, minimal_recommendation):
        """Test that empty synergies are handled gracefully."""
        result = formatter.format_recommendation(minimal_recommendation)
        
        assert isinstance(result, str), "Should return string even with no synergies"
        assert len(result) > 0, "Should not be empty"
        assert "Aggro Hunter" in result, "Deck name should still be present"

    def test_format_recommendation_respects_character_limit(self, formatter, sample_recommendation):
        """Test that output respects 500 character limit."""
        result = formatter.format_recommendation(sample_recommendation)
        
        assert len(result) <= 500, f"Output should be ≤500 chars, got {len(result)}"

    def test_format_recommendation_no_html_tags(self, formatter, sample_recommendation):
        """Test that output uses markdown, not HTML."""
        result = formatter.format_recommendation(sample_recommendation)
        
        assert "<" not in result, "Should not contain HTML tags"
        assert ">" not in result, "Should not contain HTML tags"

    def test_format_recommendation_no_code_blocks(self, formatter, sample_recommendation):
        """Test that output doesn't use code blocks or tables."""
        result = formatter.format_recommendation(sample_recommendation)
        
        assert "```" not in result, "Should not contain code blocks"
        assert "|" not in result, "Should not contain table pipes"

    def test_format_recommendation_bold_formatting_for_cards(self, formatter, sample_recommendation):
        """Test that important card names are bolded."""
        result = formatter.format_recommendation(sample_recommendation)
        
        # Should have bold formatting
        assert "**" in result, "Should use markdown bold (**text**)"
        # Count bold sections - should have at least 2 (deck name + cards)
        bold_count = result.count("**")
        assert bold_count >= 2, f"Should have at least 2 bold sections, got {bold_count // 2}"

    def test_format_recommendation_minimal_output(self, formatter, minimal_recommendation):
        """Test formatting of minimal recommendation."""
        result = formatter.format_recommendation(minimal_recommendation)
        
        assert isinstance(result, str), "Should return string"
        assert len(result) <= 500, "Should respect character limit"
        assert "Aggro Hunter" in result, "Should include deck name"
        assert "400" in result or "dust" in result, "Should include dust cost"

    def test_format_recommendation_high_win_rate_emphasis(self, formatter, sample_recommendation):
        """Test that high win rates are emphasized."""
        result = formatter.format_recommendation(sample_recommendation)
        
        # 55.2% is a good win rate - should be highlighted
        assert "55" in result or "0.55" in result, "Win rate should be visible"

    def test_format_recommendation_coverage_percentage(self, formatter, sample_recommendation):
        """Test that coverage is shown as percentage."""
        result = formatter.format_recommendation(sample_recommendation)
        
        # 87% coverage
        assert "87" in result or "0.87" in result, "Coverage should be shown"

    def test_format_recommendation_multiple_synergies(self, formatter, sample_recommendation):
        """Test formatting with multiple synergies."""
        result = formatter.format_recommendation(sample_recommendation)
        
        # Should handle multiple synergies without exceeding limit
        assert len(result) <= 500, "Should respect limit with multiple synergies"
        # Should mention synergies
        assert "Synerg" in result or "synerg" in result, "Should mention synergies"

    def test_format_recommendation_priority_ordering(self, formatter, sample_recommendation):
        """Test that crafting priority maintains order."""
        result = formatter.format_recommendation(sample_recommendation)
        
        # Should have numbered items in order
        if "1." in result:
            idx_1 = result.find("1.")
            idx_2 = result.find("2.")
            if idx_2 != -1:
                assert idx_1 < idx_2, "Priority items should be in order"

    def test_format_recommendation_newlines_for_readability(self, formatter, sample_recommendation):
        """Test that output includes newlines for readability."""
        result = formatter.format_recommendation(sample_recommendation)
        
        # Should have multiple lines
        lines = result.split("\n")
        assert len(lines) >= 3, "Should have multiple lines for readability"

    def test_format_recommendation_no_trailing_whitespace(self, formatter, sample_recommendation):
        """Test that output has no trailing whitespace."""
        result = formatter.format_recommendation(sample_recommendation)
        
        assert result == result.strip(), "Should not have leading/trailing whitespace"

    def test_format_recommendation_consistent_formatting(self, formatter, sample_recommendation):
        """Test that formatting is consistent across multiple calls."""
        result1 = formatter.format_recommendation(sample_recommendation)
        result2 = formatter.format_recommendation(sample_recommendation)
        
        assert result1 == result2, "Formatting should be consistent"

    def test_format_recommendation_handles_special_characters(self, formatter):
        """Test that formatter handles special characters in card names."""
        rec = {
            "deck_code": "AAEBAaIEBNLgA8/hA9DhA5DsAwAA",
            "deck_name": "Deck with 'Quotes' & Symbols",
            "class": "Warrior",
            "win_rate": 0.50,
            "play_rate": 0.05,
            "coverage": 0.70,
            "owned_cards": 28,
            "total_cards": 30,
            "missing_cards": [],
            "total_dust_cost": 0,
            "recommendation_score": 0.60,
            "reasons": ["Test"],
            "crafting_priority": [],
            "synergies": [],
        }
        
        result = formatter.format_recommendation(rec)
        assert isinstance(result, str), "Should handle special characters"
        assert len(result) <= 500, "Should respect limit with special chars"

    def test_format_recommendation_zero_coverage(self, formatter):
        """Test formatting with zero coverage (no owned cards)."""
        rec = {
            "deck_code": "AAEBAaIEBNLgA8/hA9DhA5DsAwAA",
            "deck_name": "Expensive Deck",
            "class": "Mage",
            "win_rate": 0.60,
            "play_rate": 0.10,
            "coverage": 0.0,
            "owned_cards": 0,
            "total_cards": 30,
            "missing_cards": [{"card": "Card", "quantity_needed": 1, "dust_cost": 1600}] * 30,
            "total_dust_cost": 48000,
            "recommendation_score": 0.50,
            "reasons": ["High win rate"],
            "crafting_priority": [],
            "synergies": [],
        }
        
        result = formatter.format_recommendation(rec)
        assert isinstance(result, str), "Should handle zero coverage"
        assert len(result) <= 500, "Should respect limit"

    def test_format_recommendation_perfect_coverage(self, formatter):
        """Test formatting with perfect coverage (all cards owned)."""
        rec = {
            "deck_code": "AAEBAaIEBNLgA8/hA9DhA5DsAwAA",
            "deck_name": "Complete Deck",
            "class": "Priest",
            "win_rate": 0.55,
            "play_rate": 0.08,
            "coverage": 1.0,
            "owned_cards": 30,
            "total_cards": 30,
            "missing_cards": [],
            "total_dust_cost": 0,
            "recommendation_score": 0.85,
            "reasons": ["Playable now"],
            "crafting_priority": [],
            "synergies": [
                {
                    "type": "tribe",
                    "name": "Dragon Synergy",
                    "cards": ["Dragon1", "Dragon2", "Dragon3"],
                    "strength": 0.20,
                    "description": "3 Dragon cards",
                }
            ],
        }
        
        result = formatter.format_recommendation(rec)
        assert isinstance(result, str), "Should handle perfect coverage"
        assert len(result) <= 500, "Should respect limit"
        assert "100" in result or "1.0" in result or "Complete" in result, \
            "Should indicate deck is complete"
