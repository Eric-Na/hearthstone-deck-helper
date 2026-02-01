"""
Tests for OCR quantity detection in OCREngine.

This module tests the quantity detection functionality for parsing card counts
from Hearthstone collection screenshots. Tests cover:
- Parsing "1x" and "2x" indicators from card rows
- Preprocessing count regions for OCR
- Edge cases and fallback behavior
- Clamping to max quantity of 2

TDD RED Phase: These tests are expected to FAIL until the implementation
is added to services/ocr_engine.py
"""

import pytest
from PIL import Image
import numpy as np
from unittest.mock import Mock, MagicMock, patch


class TestParseCardCount:
    """Tests for _parse_card_count() method."""

    @pytest.fixture
    def mock_ocr_engine(self):
        """Create a mock OCREngine instance for testing."""
        engine = Mock()
        # We'll add the actual method to test
        return engine

    @pytest.fixture
    def sample_image_1x(self):
        """Create a sample PIL Image with "1x" indicator."""
        # Create a simple image with white background
        img = Image.new('RGB', (100, 50), color='white')
        return img

    @pytest.fixture
    def sample_image_2x(self):
        """Create a sample PIL Image with "2x" indicator."""
        # Create a simple image with white background
        img = Image.new('RGB', (100, 50), color='white')
        return img

    @pytest.fixture
    def sample_image_empty(self):
        """Create a sample PIL Image with no clear indicator."""
        # Create a simple image with white background
        img = Image.new('RGB', (100, 50), color='white')
        return img

    def test_parse_card_count_returns_1_for_1x_indicator(self, sample_image_1x):
        """Test that _parse_card_count returns 1 when "1x" is detected."""
        # This test will FAIL until _parse_card_count is implemented
        from services.ocr_engine import OCREngine
        
        # Create a mock database
        mock_db = Mock()
        mock_db.get_all_cards.return_value = []
        
        engine = OCREngine(mock_db, ".")
        
        # Mock the preprocessing and OCR to return "1x"
        with patch.object(engine, '_preprocess_count_for_ocr') as mock_preprocess:
            with patch('pytesseract.image_to_string') as mock_ocr:
                mock_preprocess.return_value = sample_image_1x
                mock_ocr.return_value = "1x"
                
                result = engine._parse_card_count(sample_image_1x)
                assert result == 1, "Should return 1 when '1x' is detected"

    def test_parse_card_count_returns_2_for_2x_indicator(self, sample_image_2x):
        """Test that _parse_card_count returns 2 when "2x" is detected."""
        # This test will FAIL until _parse_card_count is implemented
        from services.ocr_engine import OCREngine
        
        mock_db = Mock()
        mock_db.get_all_cards.return_value = []
        
        engine = OCREngine(mock_db, ".")
        
        with patch.object(engine, '_preprocess_count_for_ocr') as mock_preprocess:
            with patch('pytesseract.image_to_string') as mock_ocr:
                mock_preprocess.return_value = sample_image_2x
                mock_ocr.return_value = "2x"
                
                result = engine._parse_card_count(sample_image_2x)
                assert result == 2, "Should return 2 when '2x' is detected"

    def test_parse_card_count_returns_1_as_fallback(self, sample_image_empty):
        """Test that _parse_card_count returns 1 when no indicator is found."""
        # This test will FAIL until _parse_card_count is implemented
        from services.ocr_engine import OCREngine
        
        mock_db = Mock()
        mock_db.get_all_cards.return_value = []
        
        engine = OCREngine(mock_db, ".")
        
        with patch.object(engine, '_preprocess_count_for_ocr') as mock_preprocess:
            with patch('pytesseract.image_to_string') as mock_ocr:
                mock_preprocess.return_value = sample_image_empty
                mock_ocr.return_value = ""  # No OCR result
                
                result = engine._parse_card_count(sample_image_empty)
                assert result == 1, "Should return 1 as fallback when no indicator detected"

    def test_parse_card_count_handles_exception_gracefully(self, sample_image_empty):
        """Test that _parse_card_count returns 1 when an exception occurs."""
        # This test will FAIL until _parse_card_count is implemented
        from services.ocr_engine import OCREngine
        
        mock_db = Mock()
        mock_db.get_all_cards.return_value = []
        
        engine = OCREngine(mock_db, ".")
        
        with patch.object(engine, '_preprocess_count_for_ocr') as mock_preprocess:
            mock_preprocess.side_effect = Exception("OCR preprocessing failed")
            
            result = engine._parse_card_count(sample_image_empty)
            assert result == 1, "Should return 1 when exception occurs"

    def test_parse_card_count_handles_invalid_image_dimensions(self):
        """Test that _parse_card_count handles invalid image dimensions."""
        # This test will FAIL until _parse_card_count is implemented
        from services.ocr_engine import OCREngine
        
        mock_db = Mock()
        mock_db.get_all_cards.return_value = []
        
        engine = OCREngine(mock_db, ".")
        
        # Create an image with zero or negative dimensions
        invalid_img = Image.new('RGB', (0, 0), color='white')
        
        result = engine._parse_card_count(invalid_img)
        assert result == 1, "Should return 1 for invalid image dimensions"


class TestPreprocessCountForOCR:
    """Tests for _preprocess_count_for_ocr() method."""

    @pytest.fixture
    def sample_image(self):
        """Create a sample PIL Image for preprocessing."""
        # Create a simple RGB image
        img = Image.new('RGB', (100, 50), color='white')
        return img

    def test_preprocess_count_for_ocr_returns_pil_image(self, sample_image):
        """Test that _preprocess_count_for_ocr returns a valid PIL Image."""
        # This test will FAIL until _preprocess_count_for_ocr is implemented
        from services.ocr_engine import OCREngine
        
        mock_db = Mock()
        mock_db.get_all_cards.return_value = []
        
        engine = OCREngine(mock_db, ".")
        
        result = engine._preprocess_count_for_ocr(sample_image)
        
        assert isinstance(result, Image.Image), "Should return a PIL Image"
        assert result.size[0] > 0, "Result image should have valid width"
        assert result.size[1] > 0, "Result image should have valid height"

    def test_preprocess_count_for_ocr_converts_to_grayscale(self, sample_image):
        """Test that preprocessing converts image to grayscale."""
        # This test will FAIL until _preprocess_count_for_ocr is implemented
        from services.ocr_engine import OCREngine
        
        mock_db = Mock()
        mock_db.get_all_cards.return_value = []
        
        engine = OCREngine(mock_db, ".")
        
        result = engine._preprocess_count_for_ocr(sample_image)
        
        # Check if result is grayscale (mode 'L') or can be converted to grayscale
        assert result.mode in ['L', 'P', '1'], "Should be grayscale or binary mode"

    def test_preprocess_count_for_ocr_scales_image(self, sample_image):
        """Test that preprocessing scales the image for better OCR."""
        # This test will FAIL until _preprocess_count_for_ocr is implemented
        from services.ocr_engine import OCREngine
        
        mock_db = Mock()
        mock_db.get_all_cards.return_value = []
        
        engine = OCREngine(mock_db, ".")
        
        original_size = sample_image.size
        result = engine._preprocess_count_for_ocr(sample_image)
        result_size = result.size
        
        # Preprocessing should scale up the image (2.2x according to implementation)
        # Allow some tolerance for rounding
        assert result_size[0] >= original_size[0], "Width should be scaled up or equal"
        assert result_size[1] >= original_size[1], "Height should be scaled up or equal"

    def test_preprocess_count_for_ocr_handles_empty_image(self):
        """Test that preprocessing handles empty images gracefully."""
        # This test will FAIL until _preprocess_count_for_ocr is implemented
        from services.ocr_engine import OCREngine
        
        mock_db = Mock()
        mock_db.get_all_cards.return_value = []
        
        engine = OCREngine(mock_db, ".")
        
        # Create an empty image
        empty_img = Image.new('RGB', (0, 0), color='white')
        
        result = engine._preprocess_count_for_ocr(empty_img)
        
        # Should return the original image or a valid result
        assert isinstance(result, Image.Image), "Should return a PIL Image even for empty input"


class TestQuantityDetectionEdgeCases:
    """Tests for edge cases in quantity detection."""

    def test_parse_card_count_clamps_to_max_2(self):
        """Test that quantity is clamped to max 2 if "3x" or higher is detected."""
        # This test will FAIL until _parse_card_count is implemented
        from services.ocr_engine import OCREngine
        
        mock_db = Mock()
        mock_db.get_all_cards.return_value = []
        
        engine = OCREngine(mock_db, ".")
        
        # Create a test image
        test_img = Image.new('RGB', (100, 50), color='white')
        
        with patch.object(engine, '_preprocess_count_for_ocr') as mock_preprocess:
            with patch('pytesseract.image_to_string') as mock_ocr:
                mock_preprocess.return_value = test_img
                mock_ocr.return_value = "3x"  # Invalid quantity
                
                result = engine._parse_card_count(test_img)
                assert result <= 2, "Should clamp quantity to max 2"

    def test_parse_card_count_handles_case_insensitive_x(self):
        """Test that quantity detection handles both 'x' and 'X' indicators."""
        # This test will FAIL until _parse_card_count is implemented
        from services.ocr_engine import OCREngine
        
        mock_db = Mock()
        mock_db.get_all_cards.return_value = []
        
        engine = OCREngine(mock_db, ".")
        
        test_img = Image.new('RGB', (100, 50), color='white')
        
        with patch.object(engine, '_preprocess_count_for_ocr') as mock_preprocess:
            with patch('pytesseract.image_to_string') as mock_ocr:
                mock_preprocess.return_value = test_img
                mock_ocr.return_value = "2X"  # Uppercase X
                
                result = engine._parse_card_count(test_img)
                assert result == 2, "Should handle uppercase 'X' indicator"

    def test_parse_card_count_handles_whitespace(self):
        """Test that quantity detection handles OCR results with whitespace."""
        # This test will FAIL until _parse_card_count is implemented
        from services.ocr_engine import OCREngine
        
        mock_db = Mock()
        mock_db.get_all_cards.return_value = []
        
        engine = OCREngine(mock_db, ".")
        
        test_img = Image.new('RGB', (100, 50), color='white')
        
        with patch.object(engine, '_preprocess_count_for_ocr') as mock_preprocess:
            with patch('pytesseract.image_to_string') as mock_ocr:
                mock_preprocess.return_value = test_img
                mock_ocr.return_value = "  1  x  "  # Whitespace around indicator
                
                result = engine._parse_card_count(test_img)
                assert result == 1, "Should handle whitespace in OCR result"


class TestQuantityDetectionIntegration:
    """Integration tests for quantity detection workflow."""

    def test_quantity_detection_workflow(self):
        """Test the complete workflow of quantity detection."""
        # This test will FAIL until both methods are implemented
        from services.ocr_engine import OCREngine
        
        mock_db = Mock()
        mock_db.get_all_cards.return_value = []
        
        engine = OCREngine(mock_db, ".")
        
        # Create a test image
        test_img = Image.new('RGB', (100, 50), color='white')
        
        with patch.object(engine, '_preprocess_count_for_ocr') as mock_preprocess:
            with patch('pytesseract.image_to_string') as mock_ocr:
                mock_preprocess.return_value = test_img
                mock_ocr.return_value = "2x"
                
                # Test the full workflow
                result = engine._parse_card_count(test_img)
                
                # Verify preprocessing was called
                mock_preprocess.assert_called_once()
                
                # Verify OCR was called
                mock_ocr.assert_called_once()
                
                # Verify result is valid
                assert result in [1, 2], "Result should be 1 or 2"
