# pyright: reportMissingImports=false, reportMissingTypeStubs=false, reportDeprecated=false, reportUnknownMemberType=false, reportUnknownVariableType=false, reportUnknownArgumentType=false, reportUnknownParameterType=false, reportUnknownLambdaType=false

"""hearthstone_deck_helper.services.ocr_engine

OCR + template matching engine for Hearthstone collection screenshots.

Design goals:
- Prefer template matching against locally cached card thumbnails for speed/accuracy.
- Fall back to OCR (Tesseract) when template matching is inconclusive.
- Keep the pipeline CPU-only and dependency-light (OpenCV + pytesseract).

The engine is intentionally heuristic-based: Hearthstone collection screenshots
vary by resolution, UI scale, and localization. This module therefore:
- Uses image preprocessing (grayscale, contrast, denoise)
- Attempts contour-based region extraction (no fixed coordinates)
- Uses fuzzy matching to correct common OCR errors
"""

from __future__ import annotations

import logging
import re
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import NotRequired, Protocol, Sequence, TypedDict

import cv2  # type: ignore[import-not-found]
import numpy as np  # type: ignore[import-not-found]
import pytesseract  # type: ignore[import-not-found]
from PIL import Image, ImageEnhance  # type: ignore[import-not-found]

import difflib

logger = logging.getLogger(__name__)


RegionBox = tuple[int, int, int, int]  # (x, y, w, h)


class _CardLike(Protocol):
    id: str
    name: str


class _DatabaseLike(Protocol):
    def get_all_cards(self) -> list[_CardLike]:
        ...

    def get_cards_by_name(self, name: str) -> list[_CardLike]:
        ...


class CardRecognitionResult(TypedDict):
	card_id: str
	card_name: str
	confidence: float
	method: str  # "template" | "ocr"
	region: NotRequired[RegionBox]
	quantity: NotRequired[int]


class OCREngine:
    """Recognize Hearthstone cards from collection screenshots.

    Args:
        database: Database-like object providing at least `get_all_cards()`,
            `get_card(card_id)`, and `get_cards_by_name(text)`.
        template_dir: Directory containing card templates (typically thumbnails).
            Expected filenames: <CARD_ID>.png or <CARD_ID>_golden.png.
        confidence_threshold: Template match score threshold (TM_CCOEFF_NORMED).
    """

    def __init__(
        self,
        database: _DatabaseLike,
        template_dir: str,
        confidence_threshold: float = 0.8,
    ):
        self.database: _DatabaseLike = database
        self.template_dir: Path = Path(template_dir)
        self.confidence_threshold: float = float(confidence_threshold)

        if not self.template_dir.exists():
            logger.warning("Template directory does not exist: %s", self.template_dir)

        # Card name caches for fuzzy matching.
        self._cards: list[_CardLike] = list(self.database.get_all_cards())
        self._card_name_by_id: dict[str, str] = {c.id: c.name for c in self._cards}
        self._card_id_by_name_norm: dict[str, str] = {
            self._normalize_text(c.name): c.id for c in self._cards
        }
        self._card_names: list[str] = [c.name for c in self._cards]

        # Template cache:
        # - _templates[card_id] = [np.ndarray(gray), ...] (variants)
        # - _index_vectors: normalized 32x32 vectors for fast prefilter
        self._templates: dict[str, list[np.ndarray]] = {}
        self._index_card_ids: list[str] = []
        self._index_template_idx: list[int] = []
        self._index_vectors: np.ndarray | None = None
        self._template_aspect_ratio: float = 1.4  # fallback
        self._load_templates()

        logger.info(
            "OCREngine initialized (cards=%s, templates=%s, threshold=%.2f)",
            len(self._cards),
            sum(len(v) for v in self._templates.values()),
            self.confidence_threshold,
        )

    # -------------------------
    # Public API
    # -------------------------

    def extract_cards_from_screenshot(self, image_path: str) -> list[CardRecognitionResult]:
        """Extract cards from a collection screenshot.

        Processing pipeline:
        1) Load screenshot
        2) Preprocess for recognition
        3) Extract candidate card regions
        4) For each region:
           a) Template matching
           b) OCR fallback + fuzzy name match

        Returns:
            List of dicts:
            {
              "card_id": str,
              "card_name": str,
              "confidence": float,
              "method": "template"|"ocr",
              "region": (x, y, w, h)
            }
        """

        try:
            with Image.open(image_path) as img:
                screenshot = img.convert("RGB")
        except Exception as e:
            raise ValueError(f"Failed to load image: {image_path}: {e}") from e

        pre = self._preprocess_image(screenshot)
        regions = self._extract_card_regions(pre)
        if not regions:
            logger.warning("No card regions detected in screenshot: %s", image_path)
            return []

        results: list[CardRecognitionResult] = []

        def process_region(region_img: Image.Image) -> CardRecognitionResult | None:
            region: RegionBox = region_img.info.get("region", (0, 0, 0, 0))

            if self._is_region_empty(region_img):
                logger.debug("Skipping empty region: %s", region)
                return None

            # 1) Template matching
            tm_matches = self._template_match_all(region_img)
            if tm_matches:
                best = tm_matches[0]
                if best["confidence"] >= self.confidence_threshold:
                    best["region"] = region
                    quantity = self._parse_card_count(region_img)
                    best["quantity"] = min(quantity, 2)
                    return best

            logger.warning(
                "Template match below threshold; falling back to OCR (region=%s)",
                region,
            )

            # 2) OCR fallback on top portion (name ribbon area)
            name_area = self._crop_name_area(region_img)
            texts = self._ocr_recognize(name_area)
            for t in texts:
                matched_name = self._fuzzy_match_card_name(t)
                if matched_name:
                    cid = self._card_id_by_name_norm.get(self._normalize_text(matched_name))
                    if not cid:
                        continue
                    quantity = self._parse_card_count(region_img)
                    return {
                        "card_id": cid,
                        "card_name": matched_name,
                        "confidence": 0.85,
                        "method": "ocr",
                        "region": region,
                        "quantity": min(quantity, 2),
                    }
            return None

        # Parallelize per-region processing.
        max_workers = min(8, max(1, (len(regions) // 2) or 1))
        with ThreadPoolExecutor(max_workers=max_workers) as ex:
            futures = [ex.submit(process_region, r) for r in regions]
            for fut in as_completed(futures):
                try:
                    item = fut.result()
                    if item:
                        results.append(item)
                except Exception as e:
                    logger.warning("Region processing failed: %s", e)

        # Sort results by original reading order (y, x) if possible.
        results.sort(key=lambda d: (d.get("region", (0, 0, 0, 0))[1], d.get("region", (0, 0, 0, 0))[0]))

        tm_count = sum(1 for r in results if r.get("method") == "template")
        ocr_count = sum(1 for r in results if r.get("method") == "ocr")
        logger.info(
            "Extracted %s cards (template=%s, ocr=%s) from %s",
            len(results),
            tm_count,
            ocr_count,
            image_path,
        )
        return results

    # -------------------------
    # Image preprocessing
    # -------------------------

    def _preprocess_image(self, image: Image.Image) -> Image.Image:
        """Enhance screenshot for better region detection and OCR."""

        # Convert to grayscale
        gray = image.convert("L")

        # Contrast boost (helps edges + OCR)
        gray = ImageEnhance.Contrast(gray).enhance(1.4)

        # OpenCV denoise + CLAHE
        arr = np.array(gray)
        try:
            arr = cv2.fastNlMeansDenoising(arr, None, h=12, templateWindowSize=7, searchWindowSize=21)
        except Exception:
            # fastNlMeansDenoising isn't critical; keep going.
            pass

        try:
            clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
            arr = clahe.apply(arr)
        except Exception:
            pass

        return Image.fromarray(arr)

    # -------------------------
    # Template matching
    # -------------------------

    def _template_match(
        self,
        image: Image.Image,
        card_id: str,
        template_img: Image.Image,
    ) -> float | None:
        """Match a single template against a region.

        Uses cv2.matchTemplate(TM_CCOEFF_NORMED) on resized grayscale images.

        Returns:
            Match score in [-1, 1] or None on failure.
        """

        try:
            region_gray = self._to_gray_np(image)
            templ_gray = self._to_gray_np(template_img)

            # Resize region to template size (thumbnails are typically fixed size).
            th, tw = templ_gray.shape[:2]
            if th < 4 or tw < 4:
                return None

            region_resized = cv2.resize(region_gray, (tw, th), interpolation=cv2.INTER_AREA)

            # Use both raw gray and edge map; take best.
            score_gray = float(
                cv2.matchTemplate(region_resized, templ_gray, cv2.TM_CCOEFF_NORMED)[0][0]
            )
            try:
                e1 = cv2.Canny(region_resized, 60, 120)
                e2 = cv2.Canny(templ_gray, 60, 120)
                score_edge = float(cv2.matchTemplate(e1, e2, cv2.TM_CCOEFF_NORMED)[0][0])
                score = max(score_gray, score_edge)
            except Exception:
                score = score_gray

            if np.isnan(score):
                return None
            return float(score)
        except Exception as e:
            logger.debug("Template match failed for %s: %s", card_id, e)
            return None

    def _template_match_all(self, image: Image.Image) -> list[CardRecognitionResult]:
        """Try all templates against a region and return sorted matches."""

        if self._index_vectors is None or self._index_vectors.size == 0:
            return []

        region_vec = self._vectorize_for_index(image)
        if region_vec is None:
            return []

        # Prefilter candidates via cosine similarity in 32x32 space.
        scores = self._index_vectors @ region_vec
        top_k = int(min(30, max(5, scores.shape[0] // 200)))
        idxs = np.argpartition(scores, -top_k)[-top_k:]
        idxs = idxs[np.argsort(scores[idxs])[::-1]]

        best_by_card: dict[str, float] = {}

        # Run cv2.matchTemplate only on top candidates.
        for idx in idxs.tolist():
            cid = self._index_card_ids[idx]
            t_idx = self._index_template_idx[idx]
            templ_arr = self._templates.get(cid, [])
            if t_idx >= len(templ_arr):
                continue
            templ_np = templ_arr[t_idx]
            templ_pil = Image.fromarray(templ_np)
            score = self._template_match(image, cid, templ_pil)
            if score is None:
                continue
            prev = best_by_card.get(cid)
            if prev is None or score > prev:
                best_by_card[cid] = float(score)

        matches: list[CardRecognitionResult] = []
        for cid, score in best_by_card.items():
            name = self._card_name_by_id.get(cid)
            if not name:
                # Don't crash on missing DB entries; keep going.
                name = cid
            matches.append(
                {
                    "card_id": cid,
                    "card_name": name,
                    "confidence": float(score),
                    "method": "template",
                }
            )

        matches.sort(key=lambda d: d.get("confidence", 0.0), reverse=True)
        return matches

    # -------------------------
    # OCR + fuzzy matching
    # -------------------------

    def _ocr_recognize(self, image: Image.Image) -> list[str]:
        """Extract candidate text strings from a (cropped) name area."""

        try:
            proc = self._preprocess_for_ocr(image)
            config = "--oem 3 --psm 7"
            txt = pytesseract.image_to_string(proc, lang="eng", config=config)
            cleaned = self._cleanup_ocr_text(txt)
            if cleaned:
                return [cleaned]
            return []
        except Exception as e:
            logger.warning("OCR failed: %s", e)
            return []

    def _fuzzy_match_card_name(self, text: str) -> str | None:
        """Fuzzy match OCR text to a known card name.

        Returns:
            Best-matching canonical card name, or None if below similarity cutoff.
        """

        raw = (text or "").strip()
        if not raw:
            return None

        norm = self._normalize_text(raw)
        if not norm:
            return None

        # Exact match (normalized)
        cid = self._card_id_by_name_norm.get(norm)
        if cid:
            return self._card_name_by_id.get(cid, None)

        # Narrow candidates using DB LIKE search on the best token.
        candidates: Sequence[str] = self._card_names
        token = self._best_query_token(raw)
        if token:
            try:
                db_cards = self.database.get_cards_by_name(token)
                if db_cards:
                    candidates = [c.name for c in db_cards]
            except Exception:
                pass

        best_name: str | None = None
        best_score = 0.0
        for cand in candidates:
            s = difflib.SequenceMatcher(None, norm, self._normalize_text(cand)).ratio()
            if s > best_score:
                best_score = s
                best_name = cand

        if best_name and best_score >= 0.85:
            if best_score < 0.92:
                logger.warning(
                    "Fuzzy OCR match near threshold: '%s' -> '%s' (%.2f)",
                    raw,
                    best_name,
                    best_score,
                )
            return best_name

        logger.debug("No fuzzy match for OCR text '%s' (best=%.2f)", raw, best_score)
        return None

    # -------------------------
    # Region extraction
    # -------------------------

    def _extract_card_regions(self, image: Image.Image) -> list[Image.Image]:
        """Split screenshot into candidate card regions.

        Uses contour detection to find rectangular card-like regions.

        Returns:
            List of cropped PIL images. Each returned image has `image.info['region']`
            set to (x, y, w, h) relative to the original screenshot.
        """

        boxes = self._detect_card_boxes(image)
        if not boxes:
            return []

        out: list[Image.Image] = []
        for (x, y, w, h) in boxes:
            if w <= 0 or h <= 0:
                logger.debug("Invalid region skipped: %s", (x, y, w, h))
                continue
            crop = image.crop((x, y, x + w, y + h))
            crop.info["region"] = (x, y, w, h)
            out.append(crop)

        logger.debug("Extracted %s regions via contour detection", len(out))
        return out

    # -------------------------
    # Internals
    # -------------------------

    def _load_templates(self) -> None:
        templates: dict[str, list[np.ndarray]] = {}
        vectors: list[np.ndarray] = []
        idx_card_ids: list[str] = []
        idx_template_idx: list[int] = []
        aspect_ratios: list[float] = []

        exts = {".png", ".jpg", ".jpeg"}
        if not self.template_dir.exists():
            self._templates = {}
            self._index_vectors = np.empty((0, 1024), dtype=np.float32)
            return

        paths = [p for p in self.template_dir.rglob("*") if p.suffix.lower() in exts]
        if not paths:
            logger.warning("No templates found in %s", self.template_dir)
            self._templates = {}
            self._index_vectors = np.empty((0, 1024), dtype=np.float32)
            return

        for p in paths:
            cid = self._parse_card_id_from_template_path(p)
            if not cid:
                continue
            try:
                img = cv2.imread(str(p), cv2.IMREAD_GRAYSCALE)
                if img is None or img.size == 0:
                    continue
                img = self._ensure_uint8(img)
            except Exception:
                continue

            templates.setdefault(cid, []).append(img)
            t_idx = len(templates[cid]) - 1

            vec = self._vectorize_np(img)
            if vec is not None:
                vectors.append(vec)
                idx_card_ids.append(cid)
                idx_template_idx.append(t_idx)

            h, w = img.shape[:2]
            if w > 0:
                aspect_ratios.append(float(h) / float(w))

        self._templates = templates
        self._index_card_ids = idx_card_ids
        self._index_template_idx = idx_template_idx
        self._index_vectors = (
            np.stack(vectors).astype(np.float32) if vectors else np.empty((0, 1024), dtype=np.float32)
        )
        if aspect_ratios:
            self._template_aspect_ratio = float(np.median(np.array(aspect_ratios)))

    def _parse_card_id_from_template_path(self, path: Path) -> str | None:
        stem = path.stem
        # Accept <ID>, <ID>_golden, <ID>-golden
        stem = re.sub(r"[_-](golden|normal)$", "", stem, flags=re.IGNORECASE)
        # Hearthstone IDs typically include underscore and alnum, but keep permissive.
        if not stem:
            return None
        return stem

    def _detect_card_boxes(self, image: Image.Image) -> list[RegionBox]:
        arr = np.array(image)
        if arr.ndim == 3:
            gray = cv2.cvtColor(arr, cv2.COLOR_RGB2GRAY)
        else:
            gray = arr

        # Edge detection for UI rectangles.
        blur = cv2.GaussianBlur(gray, (5, 5), 0)
        v = float(np.median(blur))
        lower = int(max(0, 0.66 * v))
        upper = int(min(255, 1.33 * v))
        edges = cv2.Canny(blur, lower, upper)
        edges = cv2.dilate(edges, np.ones((3, 3), np.uint8), iterations=1)

        contours, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

        img_h, img_w = gray.shape[:2]
        img_area = float(img_h * img_w)
        boxes: list[RegionBox] = []

        for c in contours:
            x, y, w, h = cv2.boundingRect(c)
            if w <= 0 or h <= 0:
                continue
            area = float(w * h)
            if area < 0.004 * img_area or area > 0.35 * img_area:
                continue

            ar = float(h) / float(w)
            # Card-like aspect ratio range (relative, not fixed pixels)
            if ar < 1.1 or ar > 2.2:
                continue

            # Prefer shapes near template aspect ratio.
            if abs(ar - self._template_aspect_ratio) > 0.9:
                continue

            boxes.append((x, y, w, h))

        boxes = self._non_max_suppression(boxes)
        boxes = self._sort_boxes_grid_order(boxes)

        logger.debug("Detected %s candidate card boxes", len(boxes))
        return boxes

    def _non_max_suppression(self, boxes: list[RegionBox], iou_threshold: float = 0.3) -> list[RegionBox]:
        if not boxes:
            return []
        b = np.array(boxes, dtype=np.float32)
        x1 = b[:, 0]
        y1 = b[:, 1]
        x2 = b[:, 0] + b[:, 2]
        y2 = b[:, 1] + b[:, 3]
        areas = (x2 - x1) * (y2 - y1)
        order = areas.argsort()[::-1]

        keep: list[int] = []
        while order.size > 0:
            i = int(order[0])
            keep.append(i)

            xx1 = np.maximum(x1[i], x1[order[1:]])
            yy1 = np.maximum(y1[i], y1[order[1:]])
            xx2 = np.minimum(x2[i], x2[order[1:]])
            yy2 = np.minimum(y2[i], y2[order[1:]])

            w = np.maximum(0.0, xx2 - xx1)
            h = np.maximum(0.0, yy2 - yy1)
            inter = w * h
            iou = inter / (areas[i] + areas[order[1:]] - inter + 1e-6)

            inds = np.where(iou <= iou_threshold)[0]
            order = order[inds + 1]

        return [boxes[i] for i in keep]

    def _sort_boxes_grid_order(self, boxes: list[RegionBox]) -> list[RegionBox]:
        if not boxes:
            return []

        # Group into rows by y-center using a tolerance derived from median height.
        hs = [h for (_, _, _, h) in boxes]
        tol = max(10, int(np.median(np.array(hs)) * 0.6))

        items = [(x, y, w, h, y + h // 2, x + w // 2) for (x, y, w, h) in boxes]
        items.sort(key=lambda t: t[4])

        rows: list[list[tuple[int, int, int, int, int, int]]] = []
        for it in items:
            if not rows:
                rows.append([it])
                continue
            if abs(it[4] - rows[-1][0][4]) <= tol:
                rows[-1].append(it)
            else:
                rows.append([it])

        out: list[RegionBox] = []
        for row in rows:
            row.sort(key=lambda t: t[5])
            out.extend([(x, y, w, h) for (x, y, w, h, _, _) in row])
        return out

    def _is_region_empty(self, image: Image.Image) -> bool:
        arr = np.array(image.convert("L"))
        if arr.size == 0:
            return True
        # Low variance = likely background or blank.
        return float(np.var(arr)) < 40.0

    def _crop_name_area(self, image: Image.Image) -> Image.Image:
        w, h = image.size
        # Crop top portion relative to region size (not absolute pixels).
        top_h = max(12, int(h * 0.22))
        return image.crop((0, 0, w, top_h))

    def _preprocess_for_ocr(self, image: Image.Image) -> Image.Image:
        # Stronger binarization + morphology for OCR.
        gray = image.convert("L")
        arr = np.array(gray)
        arr = cv2.GaussianBlur(arr, (3, 3), 0)
        arr = cv2.adaptiveThreshold(
            arr,
            255,
            cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
            cv2.THRESH_BINARY,
            31,
            3,
        )
        kernel = np.ones((2, 2), np.uint8)
        arr = cv2.morphologyEx(arr, cv2.MORPH_OPEN, kernel, iterations=1)
        return Image.fromarray(arr)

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

    def _cleanup_ocr_text(self, text: str) -> str:
        s = (text or "").strip()
        s = re.sub(r"\s+", " ", s)
        # Remove leading/trailing punctuation often produced by OCR.
        s = s.strip("-_:;|[](){}'\"`~.,")
        return s

    def _best_query_token(self, text: str) -> str:
        # Use the longest alphabetic token as the DB LIKE query seed.
        toks = re.findall(r"[A-Za-z]{3,}", text)
        toks.sort(key=len, reverse=True)
        return toks[0] if toks else ""

    def _normalize_text(self, text: str) -> str:
        s = (text or "").strip().lower()
        # Common OCR confusions
        s = s.replace("0", "o").replace("1", "l")
        s = s.replace("|", "l")
        s = s.replace("'", "")
        # Collapse spaces and remove non-alnum
        s = re.sub(r"\s+", " ", s)
        s = re.sub(r"[^a-z0-9 ]+", "", s)
        s = s.replace(" ", "")
        return s

    def _to_gray_np(self, image: Image.Image) -> np.ndarray:
        arr = np.array(image)
        if arr.ndim == 3:
            arr = cv2.cvtColor(arr, cv2.COLOR_RGB2GRAY)
        return self._ensure_uint8(arr)

    def _ensure_uint8(self, arr: np.ndarray) -> np.ndarray:
        if arr.dtype == np.uint8:
            return arr
        arr = np.clip(arr, 0, 255)
        return arr.astype(np.uint8)

    def _vectorize_for_index(self, image: Image.Image) -> np.ndarray | None:
        try:
            arr = self._to_gray_np(image)
            return self._vectorize_np(arr)
        except Exception:
            return None

    def _vectorize_np(self, gray_np: np.ndarray) -> np.ndarray | None:
        if gray_np is None or gray_np.size == 0:
            return None
        small = cv2.resize(gray_np, (32, 32), interpolation=cv2.INTER_AREA).astype(np.float32)
        small -= float(np.mean(small))
        norm = float(np.linalg.norm(small))
        if norm < 1e-6:
            return None
        vec = (small / norm).reshape(-1).astype(np.float32)
        return vec
