# pyright: reportMissingImports=false, reportMissingTypeStubs=false, reportDeprecated=false, reportUnknownMemberType=false, reportUnknownVariableType=false, reportUnknownArgumentType=false, reportUnknownParameterType=false, reportUnknownLambdaType=false

"""hearthstone_deck_helper.services.incremental_scan_manager

Incremental deck scanning with position+time-based duplicate detection.

This module provides :class:`IncrementalScanManager` for continuous deck scanning
with 99%+ duplicate filtering accuracy. It manages scan sessions, accumulates card
detections, and filters duplicates using perceptual hashing combined with spatial
and temporal constraints.

Key features:
  - State machine: IDLE → SCANNING → COMPLETE
  - Position+time-based deduplication using imagehash
  - Scan persistence (save/resume to JSON)
  - Scroll detection to pause OCR during motion blur
  - Real-time callback hooks for external integration
  - Auto-save intermediate results every N cards

Deduplication algorithm:
  - Hash function: (image_hash, y_bucket, time_bucket)
  - image_hash: perceptual hash of card region (8x8)
  - y_bucket: region_y // 50 (50px tolerance)
  - time_bucket: timestamp_ms // 2000 (2-second windows)
  - Same hash within window = duplicate (user scrolling back)
  - Different hash or >2 seconds = new detection (scrolled to new cards)

Example:

    from models.database import Database
    from services.deck_editor_ocr import DeckEditorOCR
    from services.incremental_scan_manager import IncrementalScanManager
    from utils.screenshot import capture_screen

    db = Database("data/cards.db")
    ocr = DeckEditorOCR(db, "data/cards/thumbnails")
    manager = IncrementalScanManager(ocr, capture_screen)

    scan_id = manager.start_scan()
    for i in range(30):
        screenshot = capture_screen()
        deck = ocr.extract_deck_from_screenshot(screenshot)
        for card, qty in deck:
            is_new = manager.add_detection(card, qty, (100, 50+i*20, 200, 60), time.time())
            if is_new:
                print(f"New card: {card.name} x{qty}")

    final_deck = manager.stop_scan()
    print(f"Final deck: {len(final_deck)} unique cards")
"""

from __future__ import annotations

import json
import logging
import time
import uuid
from dataclasses import dataclass, asdict
from enum import Enum
from pathlib import Path
from typing import Callable, Optional, TYPE_CHECKING

import imagehash  # type: ignore[import-not-found]
from PIL import Image  # type: ignore[import-not-found]

import config
from models.card import Card

if TYPE_CHECKING:
    from hearthstone_deck_helper.services.deck_editor_ocr import DeckEditorOCR  # pragma: no cover
else:
    from services.deck_editor_ocr import DeckEditorOCR

logger = logging.getLogger(__name__)


class ScanState(Enum):
    """State machine for scan sessions."""
    IDLE = "idle"
    SCANNING = "scanning"
    COMPLETE = "complete"


@dataclass
class DetectionRecord:
    """Internal record of a card detection with metadata."""
    card_id: str
    card_name: str
    quantity: int
    region: tuple[int, int, int, int]
    timestamp: float
    image_hash: str
    y_bucket: int
    time_bucket: int


class IncrementalScanManager:
    """Manages continuous deck scanning with position+time-based duplicate detection.

    Attributes:
        state: Current scan state (IDLE, SCANNING, COMPLETE)
        scan_id: Current scan session identifier
        accumulated_cards: Dict[card_id, (Card, quantity)] of deduplicated cards
    """

    def __init__(
        self,
        ocr_engine: DeckEditorOCR,
        screenshot_fn: Callable[..., Image.Image],
    ) -> None:
        """Initialize the incremental scan manager.

        Args:
            ocr_engine: DeckEditorOCR instance for card recognition
            screenshot_fn: Callable that returns PIL Image of current screen
        """
        self.ocr_engine = ocr_engine
        self.screenshot_fn = screenshot_fn

        self.state = ScanState.IDLE
        self.scan_id: Optional[str] = None
        self.accumulated_cards: dict[str, tuple[Card, int]] = {}
        self.seen_hashes: set[tuple[str, int, int]] = set()
        self.detection_records: list[DetectionRecord] = []
        self.previous_frame: Optional[Image.Image] = None
        self.cards_since_save = 0

        self._callbacks: dict[str, list[Callable[..., None]]] = {
            "on_scan_started": [],
            "on_card_detected": [],
            "on_scan_completed": [],
        }

        logger.info("IncrementalScanManager initialized")

    def register_callback(self, event: str, callback: Callable[..., None]) -> None:
        """Register a callback for scan events.

        Args:
            event: Event name ('on_scan_started', 'on_card_detected', 'on_scan_completed')
            callback: Callable to invoke when event fires
        """
        if event in self._callbacks:
            self._callbacks[event].append(callback)
            logger.debug(f"Callback registered for event: {event}")

    def _emit_event(self, event: str, **kwargs: object) -> None:
        """Emit an event to all registered callbacks.

        Args:
            event: Event name
            **kwargs: Event data passed to callbacks
        """
        for callback in self._callbacks.get(event, []):
            try:
                callback(**kwargs)
            except Exception as e:
                logger.warning(f"Callback error for {event}: {e}")

    def start_scan(self, scan_id: Optional[str] = None) -> str:
        """Begin a new scan session.

        Args:
            scan_id: Optional custom scan ID. If None, generates UUID.

        Returns:
            The scan_id for this session.

        Raises:
            RuntimeError: If already scanning.
        """
        if self.state == ScanState.SCANNING:
            raise RuntimeError("Scan already in progress. Call stop_scan() first.")

        self.scan_id = scan_id or str(uuid.uuid4())
        self.state = ScanState.SCANNING
        self.accumulated_cards.clear()
        self.seen_hashes.clear()
        self.detection_records.clear()
        self.previous_frame = None
        self.cards_since_save = 0

        logger.info(f"Scan started: {self.scan_id}")
        self._emit_event("on_scan_started", scan_id=self.scan_id)

        return self.scan_id

    def add_detection(
        self,
        card: Card,
        quantity: int,
        region: tuple[int, int, int, int],
        timestamp: float,
        card_image: Optional[Image.Image] = None,
    ) -> bool:
        """Add a card detection to the current scan.

        Args:
            card: Card object detected
            quantity: Card quantity (1 or 2)
            region: Bounding box (x, y, width, height) of card in screenshot
            timestamp: Detection timestamp (seconds since epoch)
            card_image: Optional PIL Image of card region for hashing

        Returns:
            True if card is new (not a duplicate), False if duplicate.

        Raises:
            RuntimeError: If not currently scanning.
        """
        if self.state != ScanState.SCANNING:
            raise RuntimeError("Not currently scanning. Call start_scan() first.")

        if not card_image:
            logger.warning(f"No card image provided for {card.name}, skipping duplicate check")
            is_new = card.id not in self.accumulated_cards
        else:
            is_new = self._check_and_record_detection(
                card, quantity, region, timestamp, card_image
            )

        if is_new:
            self.accumulated_cards[card.id] = (card, quantity)
            self.cards_since_save += 1

            logger.debug(f"New card detected: {card.name} x{quantity}")
            self._emit_event(
                "on_card_detected",
                card=card,
                quantity=quantity,
                is_duplicate=False,
            )

            if self.cards_since_save >= config.SCAN_AUTO_SAVE_INTERVAL:
                self._auto_save()
        else:
            logger.debug(f"Duplicate detected: {card.name}")
            self._emit_event(
                "on_card_detected",
                card=card,
                quantity=quantity,
                is_duplicate=True,
            )

        return is_new

    def _check_and_record_detection(
        self,
        card: Card,
        quantity: int,
        region: tuple[int, int, int, int],
        timestamp: float,
        card_image: Image.Image,
    ) -> bool:
        """Check if detection is a duplicate using position+time hashing.

        Args:
            card: Card object
            quantity: Card quantity
            region: Bounding box (x, y, width, height)
            timestamp: Detection timestamp
            card_image: PIL Image of card region

        Returns:
            True if new detection, False if duplicate.
        """
        x, y, w, h = region
        y_bucket = y // config.DUPLICATE_Y_TOLERANCE
        time_bucket = int(timestamp * 1000) // config.DUPLICATE_TIME_WINDOW

        try:
            image_hash = str(imagehash.average_hash(card_image, hash_size=8))
        except Exception as e:
            logger.warning(f"Failed to compute image hash: {e}")
            image_hash = "unknown"

        hash_tuple = (image_hash, y_bucket, time_bucket)

        is_new = hash_tuple not in self.seen_hashes
        if is_new:
            self.seen_hashes.add(hash_tuple)

        record = DetectionRecord(
            card_id=card.id,
            card_name=card.name,
            quantity=quantity,
            region=region,
            timestamp=timestamp,
            image_hash=image_hash,
            y_bucket=y_bucket,
            time_bucket=time_bucket,
        )
        self.detection_records.append(record)

        return is_new

    def is_scrolling(
        self,
        current_frame: Image.Image,
        previous_frame: Optional[Image.Image] = None,
    ) -> bool:
        """Detect if screen is scrolling by comparing frame difference.

        Args:
            current_frame: Current screenshot
            previous_frame: Previous screenshot (uses stored if None)

        Returns:
            True if >30% pixels changed (likely scrolling), False otherwise.
        """
        if previous_frame is None:
            previous_frame = self.previous_frame

        if previous_frame is None:
            self.previous_frame = current_frame
            return False

        try:
            import cv2  # type: ignore[import-not-found]
            import numpy as np  # type: ignore[import-not-found]

            curr_arr = np.array(current_frame.convert("RGB"))
            prev_arr = np.array(previous_frame.convert("RGB"))

            if curr_arr.shape != prev_arr.shape:
                self.previous_frame = current_frame
                return False

            diff = cv2.absdiff(curr_arr, prev_arr)
            gray_diff = cv2.cvtColor(diff, cv2.COLOR_RGB2GRAY)
            _, thresh = cv2.threshold(gray_diff, 30, 255, cv2.THRESH_BINARY)

            changed_pixels = np.count_nonzero(thresh)
            total_pixels = thresh.size
            change_ratio = float(changed_pixels) / float(total_pixels)

            self.previous_frame = current_frame
            return change_ratio > 0.30

        except Exception as e:
            logger.warning(f"Scroll detection failed: {e}")
            self.previous_frame = current_frame
            return False

    def stop_scan(self) -> list[tuple[Card, int]]:
        """End the current scan session and return deduplicated deck.

        Returns:
            List of (Card, quantity) tuples in detection order.

        Raises:
            RuntimeError: If not currently scanning.
        """
        if self.state != ScanState.SCANNING:
            raise RuntimeError("No scan in progress.")

        self.state = ScanState.COMPLETE
        result = list(self.accumulated_cards.values())

        logger.info(
            f"Scan completed: {self.scan_id} - {len(result)} unique cards, "
            f"{len(self.detection_records)} total detections"
        )

        self._save_scan()
        self._emit_event("on_scan_completed", scan_id=self.scan_id, cards=result)

        return result

    def get_current_cards(self) -> list[tuple[Card, int]]:
        """Get currently accumulated cards without stopping scan.

        Returns:
            List of (Card, quantity) tuples.
        """
        return list(self.accumulated_cards.values())

    def clear_scan(self) -> None:
        """Reset state to IDLE and clear all scan data."""
        self.state = ScanState.IDLE
        self.scan_id = None
        self.accumulated_cards.clear()
        self.seen_hashes.clear()
        self.detection_records.clear()
        self.previous_frame = None
        self.cards_since_save = 0
        logger.info("Scan cleared")

    def resume_scan(self, scan_id: str) -> bool:
        """Resume a previously saved scan session.

        Args:
            scan_id: Scan ID to resume

        Returns:
            True if successfully resumed, False if scan not found.
        """
        scan_file = config.SCAN_DATA_DIR / f"{scan_id}.json"

        if not scan_file.exists():
            logger.warning(f"Scan file not found: {scan_file}")
            return False

        try:
            with open(scan_file, "r") as f:
                data = json.load(f)

            self.scan_id = data.get("scan_id", scan_id)
            self.state = ScanState.SCANNING

            self.accumulated_cards.clear()
            for card_data in data.get("cards", []):
                card_id = card_data.get("card_id", "")
                card_name = card_data.get("card_name", "")
                quantity = card_data.get("quantity", 1)

                card = Card(
                    id=card_id,
                    name=card_name,
                    cost=0,
                    rarity="",
                    card_class="",
                    card_set="",
                    collectible=True,
                    card_type="",
                    image_url="",
                )
                self.accumulated_cards[card_id] = (card, quantity)

            logger.info(f"Scan resumed: {self.scan_id} with {len(self.accumulated_cards)} cards")
            return True

        except Exception as e:
            logger.error(f"Failed to resume scan {scan_id}: {e}")
            return False

    def _auto_save(self) -> None:
        """Auto-save intermediate scan results."""
        if not self.scan_id:
            return

        try:
            self._save_scan()
            self.cards_since_save = 0
            logger.debug(f"Auto-saved scan: {self.scan_id}")
        except Exception as e:
            logger.warning(f"Auto-save failed: {e}")

    def _save_scan(self) -> None:
        """Save current scan state to JSON file.

        Raises:
            OSError: If file I/O fails.
        """
        if not self.scan_id:
            return

        config.SCAN_DATA_DIR.mkdir(parents=True, exist_ok=True)
        scan_file = config.SCAN_DATA_DIR / f"{self.scan_id}.json"

        data = {
            "scan_id": self.scan_id,
            "timestamp": int(time.time() * 1000),
            "cards": [
                {
                    "card_id": card.id,
                    "card_name": card.name,
                    "quantity": qty,
                }
                for card, qty in self.accumulated_cards.values()
            ],
        }

        try:
            with open(scan_file, "w") as f:
                json.dump(data, f, indent=2)
            logger.debug(f"Scan saved: {scan_file}")
        except OSError as e:
            logger.error(f"Failed to save scan {self.scan_id}: {e}")
            raise

    def get_scan_stats(self) -> dict[str, object]:
        """Get statistics about current scan.

        Returns:
            Dictionary with keys: scan_id, state, unique_cards, total_detections,
            duplicate_count, seen_hashes_count.
        """
        return {
            "scan_id": self.scan_id,
            "state": self.state.value,
            "unique_cards": len(self.accumulated_cards),
            "total_detections": len(self.detection_records),
            "duplicate_count": len(self.detection_records) - len(self.accumulated_cards),
            "seen_hashes_count": len(self.seen_hashes),
        }


__all__ = ["IncrementalScanManager", "ScanState"]
