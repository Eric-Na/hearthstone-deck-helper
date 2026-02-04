# pyright: reportMissingImports=false, reportMissingTypeStubs=false, reportDeprecated=false, reportUnknownMemberType=false, reportUnknownVariableType=false, reportUnknownArgumentType=false, reportUnknownParameterType=false, reportUnknownLambdaType=false

"""hearthstone_deck_helper.services.deck_editor_ocr

Deck editor OCR adaptation.

This module extends :class:`services.ocr_engine.OCREngine` to support Hearthstone's
deck editor layout where cards are displayed in a *single vertical list* with an
explicit count indicator ("2x" / "1x") on the left of each row.

Key differences vs. the base collection scanner:
  - Collection screenshots are grid-like; deck editor screenshots are a right-side
    vertical list (typically right 30–40% of the window).
  - Card row aspect ratio is much taller/narrower (~2.0–3.5) than the collection
    card tiles (~1.1–2.2).
  - Each row includes a count indicator; deck extraction returns (Card, quantity).

The implementation intentionally reuses the template-matching + OCR fallback logic
from OCREngine and only overrides the parts that differ:
  - Region detection / sorting for a single column
  - Deck-editor-specific preprocessing
  - Card count parsing

Example:

    from models.database import Database
    from services.deck_editor_ocr import DeckEditorOCR

    db = Database("data/cards.db")
    ocr = DeckEditorOCR(db, "data/cards/thumbnails")
    deck = ocr.extract_deck_from_screenshot("/path/to/deck_editor.png")
    for card, qty in deck:
        print(qty, card.name)
"""

from __future__ import annotations

import logging
import re
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Optional, TYPE_CHECKING

import cv2  # type: ignore[import-not-found]
import numpy as np  # type: ignore[import-not-found]
import pytesseract  # type: ignore[import-not-found]
from PIL import Image, ImageEnhance  # type: ignore[import-not-found]

from models.card import Card

if TYPE_CHECKING:
    # Prefer fully-qualified import for type checkers.
    from hearthstone_deck_helper.services.ocr_engine import (  # pragma: no cover
        CardRecognitionResult,
        OCREngine,
        RegionBox,
    )
else:
    # Runtime import matches the rest of the codebase (main.py).
    from services.ocr_engine import CardRecognitionResult, OCREngine, RegionBox

logger = logging.getLogger(__name__)


class DeckEditorOCR(OCREngine):
    """OCREngine specialization for Hearthstone deck editor screenshots.

    The deck editor shows a single vertical list of cards on the right side of the
    window. This class adapts region detection to find those rows, sorts them
    top-to-bottom, and parses the card quantity indicator ("2x" / "1x").

    Public API additions:
        - :meth:`extract_deck_from_screenshot` → List[Tuple[Card, int]]

    Notes:
        - This class does *not* modify the base engine's template cache or OCR
          fuzzy matching; accuracy improvements come from better region detection
          and better OCR targets.
        - No fixed pixel coordinates are used; all heuristics are expressed as
          ratios of the screenshot dimensions.
    """

    # -------------------------
    # Deck-editor preprocessing
    # -------------------------

    def _preprocess_image(self, image: Image.Image) -> Image.Image:
        """Preprocess a deck editor screenshot for region detection.

        Compared to the base implementation this is slightly more aggressive:
        - higher contrast boost (deck editor background is darker)
        - CLAHE tuned for UI borders

        This preprocessing is primarily for *edge / contour detection*.
        Per-region OCR preprocessing still uses the base engine's helpers.
        """

        gray = image.convert("L")
        gray = ImageEnhance.Contrast(gray).enhance(1.65)

        arr = np.array(gray)
        try:
            # Mild denoise helps stabilize edge detection on screenshots.
            arr = cv2.fastNlMeansDenoising(arr, None, h=14, templateWindowSize=7, searchWindowSize=21)
        except Exception:
            pass

        try:
            clahe = cv2.createCLAHE(clipLimit=2.4, tileGridSize=(8, 8))
            arr = clahe.apply(arr)
        except Exception:
            pass

        return Image.fromarray(arr)

    # -------------------------
    # Region extraction (vertical list)
    # -------------------------

    def _extract_card_regions(self, image: Image.Image) -> list[Image.Image]:
        """Extract candidate card-row regions for the deck editor vertical list.

        Strategy:
            1) Estimate the deck list ROI as the right side of the screenshot.
               This effectively masks out the left stats panel.
            2) Run contour detection inside the ROI using a taller aspect ratio
               filter (2.0–3.5).
            3) Sort regions strictly top-to-bottom (single column).

        Returns:
            Cropped PIL images. Each returned image has `image.info['region']`
            set to (x, y, w, h) relative to the *original screenshot*.
        """

        roi_img, (ox, oy) = self._crop_to_deck_list_roi(image)
        boxes_local = self._detect_card_boxes(roi_img)
        if not boxes_local:
            return []

        out: list[Image.Image] = []
        for (x, y, w, h) in boxes_local:
            gx, gy = int(x + ox), int(y + oy)
            crop = image.crop((gx, gy, gx + w, gy + h))
            crop.info["region"] = (gx, gy, int(w), int(h))
            out.append(crop)

        # Already sorted by our vertical sorter; keep stable.
        return out

    def _crop_name_area(self, image: Image.Image) -> Image.Image:
        """Crop the likely name ribbon area for deck editor rows.

        In the deck editor list the readable name area is typically near the
        middle of the row (not strictly at the top), so we crop a central band.
        """

        w, h = image.size
        y0 = int(h * 0.22)
        y1 = int(h * 0.58)
        if y1 <= y0:
            return super()._crop_name_area(image)
        return image.crop((int(w * 0.12), y0, w, y1))

    def _crop_to_deck_list_roi(self, image: Image.Image) -> tuple[Image.Image, tuple[int, int]]:
        """Crop to the deck list ROI and return (crop, (offset_x, offset_y)).

        Heuristic:
            - Take the right-most ~40–45% of the image.
            - Trim a small top/bottom margin to avoid headers / footer buttons.

        This keeps the method adaptive across resolutions without hardcoding.
        """

        w, h = image.size
        x0 = int(w * 0.58)
        y0 = int(h * 0.06)
        y1 = int(h * 0.94)

        # Safety clamps
        x0 = max(0, min(w - 1, x0))
        y0 = max(0, min(h - 1, y0))
        y1 = max(y0 + 1, min(h, y1))

        return image.crop((x0, y0, w, y1)), (x0, y0)

    def _detect_card_boxes(self, image: Image.Image) -> list[RegionBox]:
        """Detect deck editor card-row boxes within the provided ROI image.

        This overrides the base grid detector:
          - Different aspect ratio window (2.0–3.5)
          - Stronger edge emphasis
          - Single-column selection by x-center clustering
          - Top-to-bottom sorting
        """

        arr = np.array(image)
        if arr.ndim == 3:
            gray = cv2.cvtColor(arr, cv2.COLOR_RGB2GRAY)
        else:
            gray = arr

        img_h, img_w = gray.shape[:2]
        img_area = float(img_h * img_w)
        if img_area <= 0:
            return []

        # Stronger edge detection for the deck list borders.
        blur = cv2.GaussianBlur(gray, (3, 3), 0)
        v = float(np.median(blur))
        lower = int(max(0, 0.55 * v))
        upper = int(min(255, 1.45 * v))
        edges = cv2.Canny(blur, lower, upper)
        edges = cv2.morphologyEx(edges, cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8), iterations=1)
        edges = cv2.dilate(edges, np.ones((3, 3), np.uint8), iterations=1)

        contours, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        boxes: list[RegionBox] = []

        for c in contours:
            x, y, w, h = cv2.boundingRect(c)
            if w <= 0 or h <= 0:
                continue

            area = float(w * h)
            # Deck rows occupy a small fraction of the ROI.
            if area < 0.0025 * img_area or area > 0.25 * img_area:
                continue

            ar = float(h) / float(w)
            if ar < 2.0 or ar > 3.5:
                continue

            # In the deck list, rows are usually wide within the ROI.
            if w < int(img_w * 0.45) or w > int(img_w * 0.98):
                continue

            # Avoid extremely short/tall outliers.
            if h < int(img_h * 0.03) or h > int(img_h * 0.22):
                continue

            boxes.append((int(x), int(y), int(w), int(h)))

        boxes = self._non_max_suppression(boxes, iou_threshold=0.25)
        boxes = self._merge_split_rows(boxes)
        boxes = self._select_single_column(boxes, roi_width=img_w)
        boxes = self._sort_boxes_vertical(boxes)

        logger.debug("DeckEditorOCR detected %s candidate row boxes", len(boxes))
        return boxes

    def _sort_boxes_vertical(self, boxes: list[RegionBox]) -> list[RegionBox]:
        """Sort boxes strictly top-to-bottom."""

        return sorted(boxes, key=lambda b: (b[1], b[0]))

    def _select_single_column(self, boxes: list[RegionBox], roi_width: int) -> list[RegionBox]:
        """Keep the densest x-center cluster (single column list)."""

        if not boxes:
            return []

        xcs = np.array([x + w / 2.0 for (x, _, w, _) in boxes], dtype=np.float32)
        # Use a robust center (median) and keep within a tolerance.
        med = float(np.median(xcs))
        tol = max(12.0, float(roi_width) * 0.18)
        kept = [b for b in boxes if abs((b[0] + b[2] / 2.0) - med) <= tol]

        # If the filter became too strict, fall back to raw boxes.
        return kept if len(kept) >= max(3, int(len(boxes) * 0.5)) else boxes

    def _merge_split_rows(self, boxes: list[RegionBox]) -> list[RegionBox]:
        """Merge vertically-adjacent boxes that likely belong to the same row.

        Some screenshots produce multiple contours per row (e.g., borders split).
        We merge boxes that:
            - overlap strongly in X
            - have small vertical gap
            - produce a combined box still within deck-row aspect ratio bounds
        """

        if len(boxes) <= 1:
            return boxes

        boxes_sorted = sorted(boxes, key=lambda b: (b[1], b[0]))
        hs = [h for (_, _, _, h) in boxes_sorted]
        med_h = float(np.median(np.array(hs))) if hs else 0.0
        max_gap = max(6.0, med_h * 0.25)

        merged: list[RegionBox] = []
        cur = boxes_sorted[0]
        for nxt in boxes_sorted[1:]:
            if self._should_merge_rows(cur, nxt, max_gap=max_gap):
                cur = self._union(cur, nxt)
            else:
                merged.append(cur)
                cur = nxt
        merged.append(cur)

        return merged

    def _should_merge_rows(self, a: RegionBox, b: RegionBox, max_gap: float) -> bool:
        ax, ay, aw, ah = a
        bx, by, bw, bh = b

        # Compute x overlap ratio relative to min width.
        a1, a2 = ax, ax + aw
        b1, b2 = bx, bx + bw
        overlap = max(0, min(a2, b2) - max(a1, b1))
        if overlap <= 0:
            return False
        overlap_ratio = overlap / float(min(aw, bw) + 1e-6)
        if overlap_ratio < 0.65:
            return False

        # Vertical gap between boxes.
        gap = float(by - (ay + ah))
        if gap < -0.15 * float(min(ah, bh)):
            # Overlapping in Y: likely already one box; don't force merge.
            return False
        if gap > max_gap:
            return False

        _ux, _uy, uw, uh = self._union(a, b)
        ar = float(uh) / float(uw) if uw > 0 else 0.0
        return 1.7 <= ar <= 4.0

    def _union(self, a: RegionBox, b: RegionBox) -> RegionBox:
        ax, ay, aw, ah = a
        bx, by, bw, bh = b
        x1 = min(ax, bx)
        y1 = min(ay, by)
        x2 = max(ax + aw, bx + bw)
        y2 = max(ay + ah, by + bh)
        return (int(x1), int(y1), int(x2 - x1), int(y2 - y1))

    # -------------------------
    # Deck extraction API
    # -------------------------

    def extract_deck_from_screenshot(self, image_path: str) -> list[tuple[Card, int]]:
        """Extract a deck list from a deck editor screenshot.

        This method is analogous to :meth:`OCREngine.extract_cards_from_screenshot`
        but returns structured deck entries with quantities.

        Returns:
            List of ``(Card, quantity)`` tuples in top-to-bottom order.

        Error handling:
            - If a region cannot be recognized, it is skipped.
            - If count OCR fails, quantity defaults to 1.
            - Duplicate recognized cards within the same frame are de-duplicated
              by keeping the highest quantity seen.
        """

        try:
            with Image.open(image_path) as img:
                screenshot = img.convert("RGB")
        except Exception as e:
            raise ValueError(f"Failed to load image: {image_path}: {e}") from e

        pre = self._preprocess_image(screenshot)
        regions = self._extract_card_regions(pre)
        if not regions:
            logger.warning("No deck editor regions detected in screenshot: %s", image_path)
            return []

        # Use original screenshot crops for recognition and count parsing.
        region_crops: list[Image.Image] = []
        for r in regions:
            x, y, w, h = r.info.get("region", (0, 0, 0, 0))
            if w <= 0 or h <= 0:
                continue
            crop = screenshot.crop((x, y, x + w, y + h))
            crop.info["region"] = (x, y, w, h)
            region_crops.append(crop)

        # Process regions in parallel similarly to the base engine.
        max_workers = min(8, max(1, (len(region_crops) // 2) or 1))
        recognized: list[tuple[int, Card, int]] = []  # (y, Card, qty)

        def process_region(region_img: Image.Image) -> tuple[int, Card, int] | None:
            region: RegionBox = region_img.info.get("region", (0, 0, 0, 0))
            y = int(region[1])

            if self._is_region_empty(region_img):
                return None

            qty = self._parse_card_count(region_img)
            res = self._recognize_region(region_img)
            if not res:
                return None

            card = self._resolve_card(res)
            if not card:
                return None

            return (y, card, qty)

        with ThreadPoolExecutor(max_workers=max_workers) as ex:
            futures = [ex.submit(process_region, r) for r in region_crops]
            for fut in as_completed(futures):
                try:
                    item = fut.result()
                    if item:
                        recognized.append(item)
                except Exception as e:
                    logger.warning("Deck region processing failed: %s", e)

        recognized.sort(key=lambda t: t[0])

        # De-duplicate within frame: keep first occurrence order but max quantity.
        by_id: dict[str, tuple[Card, int]] = {}
        order: list[str] = []
        for _, card, qty in recognized:
            if card.id not in by_id:
                by_id[card.id] = (card, int(qty))
                order.append(card.id)
            else:
                prev_card, prev_qty = by_id[card.id]
                by_id[card.id] = (prev_card, max(int(prev_qty), int(qty)))

        return [by_id[cid] for cid in order]

    def _recognize_region(self, region_img: Image.Image) -> CardRecognitionResult | None:
        """Recognize a card from a single deck-list row region."""

        # 1) Template matching
        tm_matches = self._template_match_all(region_img)
        if tm_matches:
            best = tm_matches[0]
            if best.get("confidence", 0.0) >= self.confidence_threshold:
                return best

        # 2) OCR fallback on likely name band
        name_area = self._crop_name_area(region_img)
        texts = self._ocr_recognize(name_area)
        for t in texts:
            matched_name = self._fuzzy_match_card_name(t)
            if matched_name:
                cid = self._card_id_by_name_norm.get(self._normalize_text(matched_name))
                if cid:
                    return {
                        "card_id": cid,
                        "card_name": matched_name,
                        "confidence": 0.85,
                        "method": "ocr",
                    }

        return None

    def _resolve_card(self, res: CardRecognitionResult) -> Optional[Card]:
        """Resolve a Card dataclass from a recognition result."""

        cid = (res.get("card_id") or "").strip()
        if not cid:
            return None

        # Database protocol in ocr_engine doesn't guarantee get_card; use getattr.
        get_card = getattr(self.database, "get_card", None)
        if callable(get_card):
            try:
                card_obj = get_card(cid)
                if isinstance(card_obj, Card):
                    return card_obj
            except Exception:
                pass

        # Fallback: construct minimal Card if DB lookup unavailable.
        # (Keeps call sites functional even if database implementation differs.)
        try:
            return Card(
                id=cid,
                name=res.get("card_name", cid),
                cost=0,
                rarity="",
                card_class="",
                card_set="",
                collectible=True,
                card_type="",
                image_url="",
            )
        except Exception:
            return None

    # -------------------------
    # Quantity parsing
    # -------------------------

    def _parse_card_count(self, region_img: Image.Image) -> int:
        """Parse deck list quantity indicator from a row region.

        Heuristic:
            - Crop left ~15% of the row where the "2x" / "1x" indicator appears.
            - OCR with Tesseract PSM 7 (single line) and a tight whitelist.

        Returns:
            Quantity (1 or 2). Defaults to 1 if detection fails.
        """

        try:
            w, h = region_img.size
            if w <= 0 or h <= 0:
                return 1

            x1 = max(1, int(w * 0.15))
            y0 = int(h * 0.18)
            y1 = int(h * 0.82)
            if y1 <= y0:
                y0, y1 = 0, h

            crop = region_img.crop((0, y0, x1, y1))
            proc = self._preprocess_count_for_ocr(crop)

            config = "--oem 3 --psm 7 -c tessedit_char_whitelist=12xX"
            txt = pytesseract.image_to_string(proc, lang="eng", config=config)
            cleaned = (txt or "").strip()
            cleaned = re.sub(r"\s+", "", cleaned)

            m = re.search(r"([12])[xX]", cleaned)
            if m:
                return int(m.group(1))

            # Fallbacks when x is missed
            if "2" in cleaned and "1" not in cleaned:
                return 2
            if "1" in cleaned:
                return 1
            return 1
        except Exception:
            return 1

    def _preprocess_count_for_ocr(self, image: Image.Image) -> Image.Image:
        """Preprocess the count crop for robust OCR."""

        arr = np.array(image.convert("L"))
        if arr.size == 0:
            return image

        # Scale up; count text is small.
        arr = cv2.resize(arr, None, fx=2.2, fy=2.2, interpolation=cv2.INTER_CUBIC)
        arr = cv2.GaussianBlur(arr, (3, 3), 0)

        # Binarize; try to ensure text is dark on white for Tesseract.
        _, th = cv2.threshold(arr, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)

        # If the result is mostly dark, invert.
        white_ratio = float(np.mean(th > 127))
        if white_ratio < 0.45:
            th = cv2.bitwise_not(th)

        th = cv2.morphologyEx(th, cv2.MORPH_OPEN, np.ones((2, 2), np.uint8), iterations=1)
        return Image.fromarray(th)


__all__ = ["DeckEditorOCR"]
