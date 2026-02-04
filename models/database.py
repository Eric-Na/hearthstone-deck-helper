"""
Database manager for Hearthstone cards using SQLite.
"""
import sqlite3
from pathlib import Path
from typing import List, Optional
from models.card import Card


class Database:
    """
    Manages SQLite database operations for Hearthstone cards.
    """

    def __init__(self, db_path: str):
        """
        Initialize database connection.
        
        Args:
            db_path: Path to SQLite database file
        """
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.connection = sqlite3.connect(str(self.db_path))
        self.connection.row_factory = sqlite3.Row

    def create_tables(self) -> None:
        """
        Create cards table with proper schema and indexes.
        """
        try:
            cursor = self.connection.cursor()
            
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS cards (
                    id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    cost INTEGER NOT NULL,
                    rarity TEXT NOT NULL,
                    card_class TEXT NOT NULL,
                    card_set TEXT NOT NULL,
                    collectible BOOLEAN NOT NULL,
                    card_type TEXT NOT NULL,
                    image_url TEXT NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_cards_name 
                ON cards(name)
            """)
            
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_cards_class 
                ON cards(card_class)
            """)
            
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_cards_rarity 
                ON cards(rarity)
            """)
            
            self.connection.commit()
        except sqlite3.Error as e:
            raise RuntimeError(f"Failed to create tables: {e}")

    def insert_card(self, card: Card) -> None:
        """
        Insert or replace a single card.
        
        Args:
            card: Card instance to insert
        """
        try:
            cursor = self.connection.cursor()
            cursor.execute("""
                INSERT OR REPLACE INTO cards 
                (id, name, cost, rarity, card_class, card_set, collectible, card_type, image_url, text, attack, health, keywords, tribe, mechanics)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                card.id,
                card.name,
                card.cost,
                card.rarity,
                card.card_class,
                card.card_set,
                card.collectible,
                card.card_type,
                card.image_url,
                card.text,
                card.attack,
                card.health,
                card.keywords,
                card.tribe,
                card.mechanics,
            ))
            self.connection.commit()
        except sqlite3.Error as e:
            raise RuntimeError(f"Failed to insert card: {e}")

    def insert_cards(self, cards: List[Card]) -> None:
        """
        Bulk insert multiple cards.
        
        Args:
            cards: List of Card instances to insert
        """
        try:
            cursor = self.connection.cursor()
            cursor.executemany("""
                INSERT OR REPLACE INTO cards 
                (id, name, cost, rarity, card_class, card_set, collectible, card_type, image_url, text, attack, health, keywords, tribe, mechanics)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, [
                (
                    card.id,
                    card.name,
                    card.cost,
                    card.rarity,
                    card.card_class,
                    card.card_set,
                    card.collectible,
                    card.card_type,
                    card.image_url,
                    card.text,
                    card.attack,
                    card.health,
                    card.keywords,
                    card.tribe,
                    card.mechanics,
                )
                for card in cards
            ])
            self.connection.commit()
        except sqlite3.Error as e:
            raise RuntimeError(f"Failed to insert cards: {e}")

    def get_card(self, card_id: str) -> Optional[Card]:
        """
        Retrieve a card by ID.
        
        Args:
            card_id: Card ID to retrieve
            
        Returns:
            Card instance or None if not found
        """
        try:
            cursor = self.connection.cursor()
            cursor.execute("SELECT * FROM cards WHERE id = ?", (card_id,))
            row = cursor.fetchone()
            
            if row:
                return self._row_to_card(row)
            return None
        except sqlite3.Error as e:
            raise RuntimeError(f"Failed to get card: {e}")

    def get_cards_by_name(self, name: str) -> List[Card]:
        """
        Search cards by name using LIKE query.
        
        Args:
            name: Card name or partial name to search
            
        Returns:
            List of matching Card instances
        """
        try:
            cursor = self.connection.cursor()
            cursor.execute(
                "SELECT * FROM cards WHERE name LIKE ? ORDER BY name",
                (f"%{name}%",)
            )
            rows = cursor.fetchall()
            return [self._row_to_card(row) for row in rows]
        except sqlite3.Error as e:
            raise RuntimeError(f"Failed to search cards by name: {e}")

    def get_all_cards(self) -> List[Card]:
        """
        Retrieve all cards from database.
        
        Returns:
            List of all Card instances
        """
        try:
            cursor = self.connection.cursor()
            cursor.execute("SELECT * FROM cards ORDER BY name")
            rows = cursor.fetchall()
            return [self._row_to_card(row) for row in rows]
        except sqlite3.Error as e:
            raise RuntimeError(f"Failed to get all cards: {e}")

    def get_card_count(self) -> int:
        """
        Get total number of cards in database.
        
        Returns:
            Total card count
        """
        try:
            cursor = self.connection.cursor()
            cursor.execute("SELECT COUNT(*) FROM cards")
            result = cursor.fetchone()
            return result[0] if result else 0
        except sqlite3.Error as e:
            raise RuntimeError(f"Failed to get card count: {e}")

    def close(self) -> None:
        """
        Close database connection.
        """
        if self.connection:
            self.connection.close()

    @staticmethod
    def _row_to_card(row: sqlite3.Row) -> Card:
        """
        Convert database row to Card instance.
        
        Args:
            row: SQLite row object
            
        Returns:
            Card instance
        """
        return Card(
            id=row["id"],
            name=row["name"],
            cost=row["cost"],
            rarity=row["rarity"],
            card_class=row["card_class"],
            card_set=row["card_set"],
            collectible=bool(row["collectible"]),
            card_type=row["card_type"],
            image_url=row["image_url"],
            text=row["text"],
            attack=row["attack"],
            health=row["health"],
            keywords=row["keywords"],
            tribe=row["tribe"],
            mechanics=row["mechanics"],
        )
