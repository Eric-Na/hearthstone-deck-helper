"""
Test script for RecommendationPanel widgets.

This script creates sample recommendation data and displays the panel
to verify visual design and functionality.
"""

import sys
from pathlib import Path

# Mock PyQt6 if not available
try:
    from PyQt6.QtWidgets import QApplication, QMainWindow
    from PyQt6.QtCore import Qt
except ImportError:
    print("PyQt6 not available - skipping visual test")
    sys.exit(0)

from models.card import Card
from ui.widgets import (
    CircularProgressWidget,
    RankBadgeWidget,
    MissingCardsWidget,
    DeckRecommendationCard,
    RecommendationPanel,
)


def create_sample_recommendations():
    """Create sample recommendation data for testing."""
    
    sample_card_1 = Card(
        id="EX1_001",
        name="Brawl",
        cost=5,
        rarity="Epic",
        card_class="Warrior",
        card_set="Classic",
        collectible=True,
        card_type="Spell",
        image_url="",
    )
    
    sample_card_2 = Card(
        id="EX1_002",
        name="Dr. Boom",
        cost=7,
        rarity="Legendary",
        card_class="Neutral",
        card_set="GvG",
        collectible=True,
        card_type="Minion",
        image_url="",
    )
    
    sample_card_3 = Card(
        id="EX1_003",
        name="Shield Slam",
        cost=1,
        rarity="Rare",
        card_class="Warrior",
        card_set="Classic",
        collectible=True,
        card_type="Spell",
        image_url="",
    )
    
    recommendations = [
        {
            "deck_code": "AAECAQcG...",
            "deck_name": "Control Warrior",
            "class": "Warrior",
            "win_rate": 55.2,
            "play_rate": 8.5,
            "coverage": 0.87,
            "owned_cards": 26,
            "total_cards": 30,
            "missing_cards": [
                {
                    "card": sample_card_1,
                    "quantity_needed": 2,
                    "rarity": "Epic",
                    "dust_cost": 800,
                },
                {
                    "card": sample_card_2,
                    "quantity_needed": 1,
                    "rarity": "Legendary",
                    "dust_cost": 1600,
                },
            ],
            "total_dust_cost": 2400,
            "recommendation_score": 0.85,
            "reasons": [
                "High win rate (55.2%)",
                "You own 87% of cards",
                "Only 2400 dust to complete",
            ],
            "crafting_priority": [],
        },
        {
            "deck_code": "AAECAQcG...",
            "deck_name": "Tempo Mage",
            "class": "Mage",
            "win_rate": 52.8,
            "play_rate": 12.3,
            "coverage": 0.73,
            "owned_cards": 22,
            "total_cards": 30,
            "missing_cards": [
                {
                    "card": sample_card_3,
                    "quantity_needed": 2,
                    "rarity": "Rare",
                    "dust_cost": 200,
                },
            ],
            "total_dust_cost": 200,
            "recommendation_score": 0.78,
            "reasons": [
                "Solid win rate (52.8%)",
                "You own 73% of cards",
                "Low crafting cost (200 dust)",
                "Popular deck (play rate 12.3%)",
            ],
            "crafting_priority": [],
        },
        {
            "deck_code": "AAECAQcG...",
            "deck_name": "Aggro Demon Hunter",
            "class": "Demon Hunter",
            "win_rate": 51.5,
            "play_rate": 6.2,
            "coverage": 0.93,
            "owned_cards": 28,
            "total_cards": 30,
            "missing_cards": [
                {
                    "card": sample_card_1,
                    "quantity_needed": 1,
                    "rarity": "Epic",
                    "dust_cost": 400,
                },
            ],
            "total_dust_cost": 400,
            "recommendation_score": 0.82,
            "reasons": [
                "You own 93% of cards",
                "Low crafting cost (400 dust)",
            ],
            "crafting_priority": [],
        },
    ]
    
    return recommendations


class MockDeckAnalyzer:
    """Mock DeckAnalyzer for testing."""
    
    def get_recommendations(self, meta_decks, class_filter=None, limit=5, max_missing_cards=10):
        """Return sample recommendations."""
        return create_sample_recommendations()[:limit]


class MockDatabase:
    """Mock Database for testing."""
    
    def get_card(self, card_id):
        """Return mock card."""
        return Card(
            id=card_id,
            name="Test Card",
            cost=3,
            rarity="Common",
            card_class="Neutral",
            card_set="Test",
            collectible=True,
            card_type="Minion",
            image_url="",
        )


class MockImageService:
    """Mock ImageService for testing."""
    
    def get_card_image_path(self, card_id):
        """Return None (no images for testing)."""
        return None


def test_circular_progress():
    """Test CircularProgressWidget."""
    print("Testing CircularProgressWidget...")
    
    app = QApplication(sys.argv)
    
    window = QMainWindow()
    window.setWindowTitle("Circular Progress Test")
    window.setGeometry(100, 100, 300, 300)
    
    widget = CircularProgressWidget(0.87)
    window.setCentralWidget(widget)
    
    widget.start_animation()
    
    window.show()
    print("✓ CircularProgressWidget created successfully")
    
    return app


def test_rank_badge():
    """Test RankBadgeWidget."""
    print("Testing RankBadgeWidget...")
    
    from PyQt6.QtWidgets import QWidget, QHBoxLayout
    
    app = QApplication(sys.argv)
    
    window = QMainWindow()
    window.setWindowTitle("Rank Badge Test")
    window.setGeometry(100, 100, 400, 200)
    
    container = QWidget()
    layout = QHBoxLayout(container)
    
    for rank in [1, 2, 3]:
        badge = RankBadgeWidget(rank)
        layout.addWidget(badge)
    
    window.setCentralWidget(container)
    window.show()
    
    print("✓ RankBadgeWidget created successfully")
    
    return app


def test_missing_cards():
    """Test MissingCardsWidget."""
    print("Testing MissingCardsWidget...")
    
    app = QApplication(sys.argv)
    
    window = QMainWindow()
    window.setWindowTitle("Missing Cards Test")
    window.setGeometry(100, 100, 400, 400)
    
    recommendations = create_sample_recommendations()
    missing_cards = recommendations[0]["missing_cards"]
    
    widget = MissingCardsWidget(missing_cards)
    window.setCentralWidget(widget)
    window.show()
    
    print("✓ MissingCardsWidget created successfully")
    
    return app


def test_recommendation_card():
    """Test DeckRecommendationCard."""
    print("Testing DeckRecommendationCard...")
    
    app = QApplication(sys.argv)
    
    window = QMainWindow()
    window.setWindowTitle("Recommendation Card Test")
    window.setGeometry(100, 100, 600, 200)
    
    recommendations = create_sample_recommendations()
    card = DeckRecommendationCard(recommendations[0], 1)
    
    window.setCentralWidget(card)
    window.show()
    
    print("✓ DeckRecommendationCard created successfully")
    
    return app


def test_recommendation_panel():
    """Test RecommendationPanel."""
    print("Testing RecommendationPanel...")
    
    app = QApplication(sys.argv)
    
    window = QMainWindow()
    window.setWindowTitle("Recommendation Panel Test")
    window.setGeometry(100, 100, 800, 600)
    
    mock_analyzer = MockDeckAnalyzer()
    mock_database = MockDatabase()
    mock_image_service = MockImageService()
    
    panel = RecommendationPanel(
        deck_analyzer=mock_analyzer,
        database=mock_database,
        image_service=mock_image_service,
    )
    
    meta_decks = []
    panel.load_recommendations(meta_decks)
    
    window.setCentralWidget(panel)
    window.show()
    
    print("✓ RecommendationPanel created successfully")
    
    return app


def main():
    """Run all tests."""
    print("\n" + "="*60)
    print("RECOMMENDATION PANEL WIDGET TESTS")
    print("="*60 + "\n")
    
    tests = [
        ("Circular Progress", test_circular_progress),
        ("Rank Badge", test_rank_badge),
        ("Missing Cards", test_missing_cards),
        ("Recommendation Card", test_recommendation_card),
        ("Recommendation Panel", test_recommendation_panel),
    ]
    
    print("Select test to run:")
    for i, (name, _) in enumerate(tests, 1):
        print(f"{i}. {name}")
    print(f"{len(tests) + 1}. Run all tests")
    
    try:
        choice = int(input("\nEnter choice: "))
        
        if choice == len(tests) + 1:
            print("\nRunning all tests sequentially...\n")
            for name, test_func in tests:
                print(f"\n--- {name} ---")
                app = test_func()
                print(f"Close window to continue to next test...\n")
                app.exec()
        elif 1 <= choice <= len(tests):
            name, test_func = tests[choice - 1]
            print(f"\nRunning {name} test...\n")
            app = test_func()
            sys.exit(app.exec())
        else:
            print("Invalid choice")
            sys.exit(1)
            
    except (ValueError, KeyboardInterrupt):
        print("\nTest cancelled")
        sys.exit(0)


if __name__ == "__main__":
    main()
