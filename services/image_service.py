"""
Image service for downloading and caching Hearthstone card images.

Provides functionality to:
- Download card images from HearthstoneJSON CDN
- Cache images locally with validation
- Generate thumbnails for overlay UI
- Manage image cache with parallel downloads
"""

import logging
import shutil
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import requests
from PIL import Image

logger = logging.getLogger(__name__)


class ImageService:
    """Service for downloading and caching Hearthstone card images."""

    # Image validation constants
    MIN_IMAGE_SIZE = 1024  # 1KB minimum
    VALID_FORMATS = {"PNG", "JPEG"}
    DOWNLOAD_TIMEOUT = 10  # seconds
    MAX_RETRIES = 2

    def __init__(
        self,
        image_dir: str,
        thumbnail_size: Tuple[int, int] = (128, 128),
    ):
        """
        Initialize ImageService with image storage paths.

        Args:
            image_dir: Base directory for image storage (e.g., 'data/images/cards')
            thumbnail_size: Target size for thumbnails as (width, height)
        """
        self.image_dir = Path(image_dir)
        self.full_dir = self.image_dir / "full"
        self.thumbnail_dir = self.image_dir / "thumbnails"
        self.thumbnail_size = thumbnail_size

        # Create directories if they don't exist
        self.full_dir.mkdir(parents=True, exist_ok=True)
        self.thumbnail_dir.mkdir(parents=True, exist_ok=True)

        logger.info(
            f"ImageService initialized: {self.image_dir} "
            f"(thumbnails: {self.thumbnail_size})"
        )

    def download_card_image(
        self,
        card_id: str,
        image_url: str,
        force: bool = False,
    ) -> Optional[Path]:
        """
        Download a single card image from URL and cache it locally.

        Args:
            card_id: Unique card identifier (e.g., 'CS2_189')
            image_url: Full URL to card image
            force: If True, re-download even if cached

        Returns:
            Path to saved image file, or None if download failed
        """
        image_path = self.full_dir / f"{card_id}.png"

        # Skip if already cached (unless force=True)
        if image_path.exists() and not force:
            logger.debug(f"Image already cached: {card_id}")
            return image_path

        # Attempt download with retries
        for attempt in range(self.MAX_RETRIES + 1):
            try:
                response = requests.get(
                    image_url,
                    timeout=self.DOWNLOAD_TIMEOUT,
                    stream=True,
                )
                response.raise_for_status()

                # Validate image before saving
                image_data = response.content
                if not self._validate_image(image_data):
                    logger.error(
                        f"Invalid image format/size for {card_id} "
                        f"(size: {len(image_data)} bytes)"
                    )
                    return None

                # Save image
                image_path.write_bytes(image_data)
                logger.debug(f"Downloaded image: {card_id}")
                return image_path

            except requests.RequestException as e:
                if attempt < self.MAX_RETRIES:
                    logger.warning(
                        f"Download failed for {card_id} (attempt {attempt + 1}/"
                        f"{self.MAX_RETRIES + 1}): {e}"
                    )
                else:
                    logger.error(
                        f"Failed to download {card_id} after {self.MAX_RETRIES + 1} "
                        f"attempts: {e}"
                    )
                    return None

            except IOError as e:
                logger.error(f"Disk error saving {card_id}: {e}")
                return None

        return None

    def download_card_images_batch(
        self,
        card_data: List[Tuple[str, str]],
        max_workers: int = 5,
    ) -> Dict[str, bool]:
        """
        Download multiple card images in parallel.

        Args:
            card_data: List of (card_id, image_url) tuples
            max_workers: Maximum number of concurrent downloads

        Returns:
            Dictionary mapping card_id to success boolean
        """
        results = {}
        total = len(card_data)

        logger.info(f"Starting batch download of {total} images")

        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            # Submit all download tasks
            future_to_card = {
                executor.submit(self.download_card_image, card_id, url): card_id
                for card_id, url in card_data
            }

            # Process completed downloads
            completed = 0
            for future in as_completed(future_to_card):
                card_id = future_to_card[future]
                try:
                    result = future.result()
                    results[card_id] = result is not None
                    completed += 1

                    # Log progress every 50 images
                    if completed % 50 == 0:
                        logger.info(f"Downloaded {completed}/{total} images")

                except Exception as e:
                    logger.error(f"Unexpected error downloading {card_id}: {e}")
                    results[card_id] = False

        # Final summary
        successful = sum(1 for v in results.values() if v)
        logger.info(
            f"Batch download complete: {successful}/{total} images "
            f"({100 * successful // total}%)"
        )

        return results

    def get_card_image_path(self, card_id: str) -> Optional[Path]:
        """
        Get the local path to a cached card image.

        Args:
            card_id: Unique card identifier

        Returns:
            Path to image file if cached, None otherwise
        """
        image_path = self.full_dir / f"{card_id}.png"
        if image_path.exists():
            return image_path
        return None

    def generate_thumbnail(self, card_id: str) -> Optional[Path]:
        """
        Generate a thumbnail from the full card image.

        Args:
            card_id: Unique card identifier

        Returns:
            Path to thumbnail file, or None if source image not found
        """
        source_path = self.full_dir / f"{card_id}.png"
        thumbnail_path = self.thumbnail_dir / f"{card_id}.png"

        # Skip if thumbnail already exists
        if thumbnail_path.exists():
            logger.debug(f"Thumbnail already exists: {card_id}")
            return thumbnail_path

        # Check if source image exists
        if not source_path.exists():
            logger.warning(f"Source image not found for thumbnail: {card_id}")
            return None

        try:
            # Open image and create thumbnail
            with Image.open(source_path) as img:
                # Convert to RGB if necessary (handles RGBA, etc.)
                if img.mode != "RGB":
                    img = img.convert("RGB")

                # Create thumbnail maintaining aspect ratio
                img.thumbnail(self.thumbnail_size, Image.Resampling.LANCZOS)

                # Save thumbnail
                thumbnail_path.save(img, "PNG", quality=85)
                logger.debug(f"Generated thumbnail: {card_id}")
                return thumbnail_path

        except Exception as e:
            logger.error(f"Failed to generate thumbnail for {card_id}: {e}")
            return None

    def is_image_cached(self, card_id: str) -> bool:
        """
        Check if a card image is cached locally.

        Args:
            card_id: Unique card identifier

        Returns:
            True if image exists, False otherwise
        """
        return (self.full_dir / f"{card_id}.png").exists()

    def clear_cache(self) -> None:
        """Delete all cached images (both full and thumbnails)."""
        try:
            if self.full_dir.exists():
                shutil.rmtree(self.full_dir)
                self.full_dir.mkdir(parents=True, exist_ok=True)
                logger.info("Cleared full image cache")

            if self.thumbnail_dir.exists():
                shutil.rmtree(self.thumbnail_dir)
                self.thumbnail_dir.mkdir(parents=True, exist_ok=True)
                logger.info("Cleared thumbnail cache")

        except IOError as e:
            logger.error(f"Failed to clear cache: {e}")
            raise

    def _validate_image(self, image_data: bytes) -> bool:
        """
        Validate downloaded image data.

        Args:
            image_data: Raw image bytes

        Returns:
            True if image is valid, False otherwise
        """
        # Check minimum size
        if len(image_data) < self.MIN_IMAGE_SIZE:
            return False

        # Check format by reading with PIL
        try:
            with Image.open(__import__("io").BytesIO(image_data)) as img:
                # Verify it's a valid image format
                if img.format not in self.VALID_FORMATS:
                    return False
                return True
        except Exception:
            return False
