"""
Collection Manager for Hearthstone card collection.

Handles CRUD operations for user's card collection with JSON-based storage.
Supports bulk import from OCR results and collection statistics.
"""

from __future__ import annotations

import json
import logging
import shutil
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)


class CollectionManager:
    """
    Manages user's Hearthstone card collection with JSON-based storage.
    
    Supports CRUD operations, bulk import from OCR, and collection statistics.
    
    Args:
        collection_file: Path to JSON file for storing collection data
        auto_save: Whether to automatically save after each modification (default: True)
    """

    def __init__(self, collection_file: str, auto_save: bool = True) -> None:
        """
        Initialize CollectionManager with JSON file path.
        
        Args:
            collection_file: Path to JSON file for storing collection data
            auto_save: Whether to automatically save after each modification
        """
        self.collection_file: Path = Path(collection_file)
        self.auto_save: bool = auto_save
        self.cards: dict[str, dict[str, int]] = {}
        self.last_updated: str = datetime.now(timezone.utc).isoformat()
        
        # Create parent directory if it doesn't exist
        self.collection_file.parent.mkdir(parents=True, exist_ok=True)
        
        # Load existing collection or create new one
        self.load()

    def add_card(
        self, card_id: str, quantity: int = 1, golden: bool = False
    ) -> None:
        """
        Add card to collection, incrementing quantity.
        
        Creates entry if card doesn't exist. Auto-saves if enabled.
        
        Args:
            card_id: Unique card identifier
            quantity: Number of copies to add (default: 1)
            golden: Whether to add golden version (default: False)
            
        Raises:
            ValueError: If quantity is negative
        """
        if quantity < 0:
            raise ValueError(f"Quantity cannot be negative: {quantity}")
        
        if quantity == 0:
            return
        
        if not self._is_valid_card_id(card_id):
            logger.warning(f"Invalid card_id: {card_id}")
            return
        
        card_type = "golden" if golden else "normal"
        
        if card_id not in self.cards:
            self.cards[card_id] = {"normal": 0, "golden": 0}
        
        self.cards[card_id][card_type] += quantity
        self.last_updated = datetime.now(timezone.utc).isoformat()
        
        logger.debug(
            f"Added {quantity} {card_type} copy(ies) of {card_id}. "
            f"Total: {self.cards[card_id][card_type]}"
        )
        
        if self.auto_save:
            self.save()

    def remove_card(
        self, card_id: str, quantity: int = 1, golden: bool = False
    ) -> None:
        """
        Remove card from collection, decrementing quantity.
        
        Removes entry if quantity reaches 0. Auto-saves if enabled.
        
        Args:
            card_id: Unique card identifier
            quantity: Number of copies to remove (default: 1)
            golden: Whether to remove golden version (default: False)
            
        Raises:
            ValueError: If quantity is negative
        """
        if quantity < 0:
            raise ValueError(f"Quantity cannot be negative: {quantity}")
        
        if quantity == 0:
            return
        
        if not self._is_valid_card_id(card_id):
            logger.warning(f"Invalid card_id: {card_id}")
            return
        
        if card_id not in self.cards:
            logger.warning(f"Card not in collection: {card_id}")
            return
        
        card_type = "golden" if golden else "normal"
        current_qty = self.cards[card_id][card_type]
        
        if current_qty == 0:
            logger.warning(
                f"No {card_type} copies of {card_id} to remove"
            )
            return
        
        new_qty = max(0, current_qty - quantity)
        self.cards[card_id][card_type] = new_qty
        
        # Remove entry if both normal and golden are 0
        if self.cards[card_id]["normal"] == 0 and self.cards[card_id]["golden"] == 0:
            del self.cards[card_id]
            logger.debug(f"Removed {card_id} from collection (quantity reached 0)")
        else:
            logger.debug(
                f"Removed {quantity} {card_type} copy(ies) of {card_id}. "
                f"Remaining: {new_qty}"
            )
        
        self.last_updated = datetime.now(timezone.utc).isoformat()
        
        if self.auto_save:
            self.save()

    def update_card(
        self, card_id: str, quantity: int, golden: bool = False
    ) -> None:
        """
        Set exact quantity for a card in collection.
        
        Removes entry if quantity is 0. Auto-saves if enabled.
        
        Args:
            card_id: Unique card identifier
            quantity: Exact quantity to set
            golden: Whether to update golden version (default: False)
            
        Raises:
            ValueError: If quantity is negative
        """
        if quantity < 0:
            raise ValueError(f"Quantity cannot be negative: {quantity}")
        
        if not self._is_valid_card_id(card_id):
            logger.warning(f"Invalid card_id: {card_id}")
            return
        
        card_type = "golden" if golden else "normal"
        
        if quantity == 0:
            # Remove the card if quantity is 0
            if card_id in self.cards:
                self.cards[card_id][card_type] = 0
                if self.cards[card_id]["normal"] == 0 and self.cards[card_id]["golden"] == 0:
                    del self.cards[card_id]
                    logger.debug(f"Removed {card_id} from collection (quantity set to 0)")
        else:
            if card_id not in self.cards:
                self.cards[card_id] = {"normal": 0, "golden": 0}
            
            self.cards[card_id][card_type] = quantity
            logger.debug(f"Updated {card_id} {card_type} quantity to {quantity}")
        
        self.last_updated = datetime.now(timezone.utc).isoformat()
        
        if self.auto_save:
            self.save()

    def has_card(self, card_id: str, golden: bool = False) -> bool:
        """
        Check if card is owned in collection.
        
        Args:
            card_id: Unique card identifier
            golden: Whether to check golden version (default: False)
            
        Returns:
            True if card is owned (quantity > 0), False otherwise
        """
        if card_id not in self.cards:
            return False
        
        card_type = "golden" if golden else "normal"
        return self.cards[card_id][card_type] > 0

    def get_card_quantity(self, card_id: str, golden: bool = False) -> int:
        """
        Get owned quantity of a card.
        
        Args:
            card_id: Unique card identifier
            golden: Whether to get golden version (default: False)
            
        Returns:
            Quantity owned (0 if not in collection)
        """
        if card_id not in self.cards:
            return 0
        
        card_type = "golden" if golden else "normal"
        return self.cards[card_id][card_type]

    def get_all_cards(self) -> dict[str, dict[str, int]]:
        """
        Get full collection.
        
        Returns:
            Dictionary mapping card_id to {"normal": int, "golden": int}
        """
        return dict(self.cards)

    def import_from_ocr(
        self,
        ocr_results: list[dict[str, Any]],
        clear_before_import: bool = False,
    ) -> dict[str, Any]:
        """
        Bulk import cards from OCR results.
        
        OCR results should be list of dicts with at least "card_id" key.
        Assumes quantity=1 for each card (OCR limitation).
        Detects golden cards if "method" contains "golden" hint.
        
        Args:
            ocr_results: List of dicts from OCREngine with "card_id" key
            clear_before_import: Whether to clear existing collection first
            
        Returns:
            Import summary: {"imported": int, "skipped": int, "errors": List[str]}
        """
        if clear_before_import:
            self.cards.clear()
            logger.info("Cleared existing collection before import")
        
        imported = 0
        skipped = 0
        errors: list[str] = []
        
        for idx, result in enumerate(ocr_results):
            try:
                card_id = result.get("card_id")
                if not card_id:
                    error_msg = f"Result {idx}: Missing card_id"
                    errors.append(error_msg)
                    logger.warning(error_msg)
                    skipped += 1
                    continue
                
                # Detect golden from method field
                method = result.get("method", "").lower()
                is_golden = "golden" in method
                
                # Extract quantity from OCR result, default to 1 if not provided
                quantity = result.get("quantity", 1)
                
                # Add card with detected quantity
                self.add_card(card_id, quantity=quantity, golden=is_golden)
                imported += 1
                
            except Exception as e:
                error_msg = f"Result {idx}: {str(e)}"
                errors.append(error_msg)
                logger.error(error_msg)
                skipped += 1
        
        self.last_updated = datetime.now(timezone.utc).isoformat()
        
        summary = {
            "imported": imported,
            "skipped": skipped,
            "errors": errors,
        }
        
        logger.info(
            f"Import complete: {imported} imported, {skipped} skipped, "
            f"{len(errors)} errors"
        )
        
        if self.auto_save:
            self.save()
        
        return summary

    def get_collection_stats(self) -> dict[str, Any]:
        """
        Get collection statistics.
        
        Returns:
            Dictionary with:
            - total_cards: Total number of card copies (normal + golden)
            - total_unique: Number of unique cards
            - total_golden: Total golden copies
            - by_rarity: Count by rarity (requires database lookup)
            - by_class: Count by class (requires database lookup)
            - completion_rate: Percentage of collectible cards (requires database)
        """
        total_cards = 0
        total_golden = 0
        
        for card_id, quantities in self.cards.items():
            total_cards += quantities["normal"] + quantities["golden"]
            total_golden += quantities["golden"]
        
        stats = {
            "total_cards": total_cards,
            "total_unique": len(self.cards),
            "total_golden": total_golden,
            "by_rarity": {},
            "by_class": {},
            "completion_rate": 0.0,
        }
        
        logger.debug(
            f"Collection stats: {total_cards} total, {len(self.cards)} unique, "
            f"{total_golden} golden"
        )
        
        return stats

    def filter_by_class(self, class_name: str) -> dict[str, dict[str, int]]:
        """
        Filter collection by card class.
        
        Note: Requires database lookup for card metadata.
        This method returns empty dict as placeholder - integrate with database.
        
        Args:
            class_name: Card class name (e.g., "Mage", "Warrior")
            
        Returns:
            Dictionary mapping card_id to {"normal": int, "golden": int}
        """
        # TODO: Integrate with database to get card class metadata
        logger.debug(f"Filtering collection by class: {class_name}")
        return {}

    def save(self) -> None:
        """
        Persist collection to JSON file.
        
        Uses atomic write (temp file + rename) for safety.
        Creates backup of corrupted file if needed.
        """
        try:
            data = {
                "version": "1.0",
                "last_updated": self.last_updated,
                "cards": self.cards,
            }
            
            # Write to temp file first for atomic operation
            temp_file = self.collection_file.with_suffix(".tmp")
            with open(temp_file, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
            
            # Atomic rename
            temp_file.replace(self.collection_file)
            logger.info(f"Collection saved to {self.collection_file}")
            
        except Exception as e:
            logger.error(f"Failed to save collection: {e}")
            raise

    def load(self) -> None:
        """
        Load collection from JSON file.
        
        Creates new collection if file doesn't exist.
        Backs up corrupted file and creates new one.
        """
        if not self.collection_file.exists():
            logger.info(f"Collection file not found, creating new: {self.collection_file}")
            self.cards = {}
            self.last_updated = datetime.now(timezone.utc).isoformat()
            self.save()
            return
        
        try:
            with open(self.collection_file, "r", encoding="utf-8") as f:
                data = json.load(f)
            
            self.cards = data.get("cards", {})
            self.last_updated = data.get("last_updated", datetime.now(timezone.utc).isoformat())
            
            logger.info(f"Collection loaded from {self.collection_file}")
            
        except json.JSONDecodeError as e:
            logger.error(f"Corrupted JSON file: {e}")
            # Backup corrupted file
            backup_file = self.collection_file.with_suffix(".backup")
            shutil.copy2(self.collection_file, backup_file)
            logger.warning(f"Backed up corrupted file to {backup_file}")
            # Create new collection
            self.cards = {}
            self.last_updated = datetime.now(timezone.utc).isoformat()
            self.save()
            
        except Exception as e:
            logger.error(f"Failed to load collection: {e}")
            raise

    def clear(self) -> None:
        """
        Clear all cards from collection.
        
        Auto-saves if enabled.
        """
        self.cards.clear()
        self.last_updated = datetime.now(timezone.utc).isoformat()
        logger.info("Collection cleared")
        
        if self.auto_save:
            self.save()

    @staticmethod
    def _is_valid_card_id(card_id: str) -> bool:
        """
        Validate card ID format.
        
        Hearthstone card IDs are typically uppercase alphanumeric with underscores.
        Example: "CS2_189", "EX1_001"
        
        Args:
            card_id: Card ID to validate
            
        Returns:
            True if valid format, False otherwise
        """
        if not card_id or not isinstance(card_id, str):
            return False
        
        # Basic validation: non-empty, alphanumeric + underscore
        return bool(card_id and all(c.isalnum() or c == "_" for c in card_id))
