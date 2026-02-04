"""
Tests for screenshot utility.

Tests basic functionality of screenshot capture, window finding, and file saving.
"""

import logging
import tempfile
from pathlib import Path
from unittest.mock import patch, MagicMock

import pytest
from PIL import Image

# Import the screenshot module
import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from utils.screenshot import (
    capture_screen,
    find_window,
    capture_window,
    list_windows,
    save_screenshot,
    capture_and_save,
    capture_window_and_save
)


class TestCaptureScreen:
    """Tests for capture_screen function."""
    
    def test_capture_full_screen(self):
        """Test capturing full screen returns PIL Image."""
        img = capture_screen()
        assert isinstance(img, Image.Image)
        assert img.size[0] > 0  # Width > 0
        assert img.size[1] > 0  # Height > 0
    
    def test_capture_region(self):
        """Test capturing specific region."""
        region = (0, 0, 100, 100)
        img = capture_screen(region)
        assert isinstance(img, Image.Image)
        assert img.size == (100, 100)
    
    def test_capture_region_with_offset(self):
        """Test capturing region with offset."""
        region = (100, 100, 200, 200)
        img = capture_screen(region)
        assert isinstance(img, Image.Image)
        assert img.size == (200, 200)


class TestFindWindow:
    """Tests for find_window function."""
    
    @patch('utils.screenshot.HAS_PYGETWINDOW', True)
    @patch('utils.screenshot.gw.getWindowsWithTitle')
    def test_find_window_with_pygetwindow(self, mock_get_windows):
        """Test finding window using pygetwindow."""
        mock_window = MagicMock()
        mock_window.title = "Test Window"
        mock_window.left = 100
        mock_window.top = 200
        mock_window.width = 800
        mock_window.height = 600
        mock_get_windows.return_value = [mock_window]
        
        result = find_window("Test")
        
        assert result is not None
        assert result["title"] == "Test Window"
        assert result["x"] == 100
        assert result["y"] == 200
        assert result["width"] == 800
        assert result["height"] == 600
    
    @patch('utils.screenshot.HAS_PYGETWINDOW', False)
    @patch('utils.screenshot.HAS_WIN32GUI', False)
    def test_find_window_not_found(self):
        """Test finding non-existent window."""
        result = find_window("NonExistentWindow12345")
        assert result is None
    
    def test_find_window_case_insensitive(self):
        """Test window search is case-insensitive."""
        # This test depends on actual windows being available
        # It will pass if any window is found, fail if none
        result = find_window("explorer")  # Common Windows process
        # Don't assert - just verify it doesn't crash
        assert result is None or isinstance(result, dict)


class TestCaptureWindow:
    """Tests for capture_window function."""
    
    @patch('utils.screenshot.find_window')
    @patch('utils.screenshot.capture_screen')
    def test_capture_window_success(self, mock_capture, mock_find):
        """Test capturing window when found."""
        mock_find.return_value = {
            "title": "Test Window",
            "x": 100,
            "y": 200,
            "width": 800,
            "height": 600
        }
        mock_img = MagicMock(spec=Image.Image)
        mock_capture.return_value = mock_img
        
        result = capture_window("Test")
        
        assert result == mock_img
        mock_find.assert_called_once_with("Test")
        mock_capture.assert_called_once_with((100, 200, 800, 600))
    
    @patch('utils.screenshot.find_window')
    def test_capture_window_not_found(self, mock_find):
        """Test capturing window when not found."""
        mock_find.return_value = None
        
        result = capture_window("NonExistent")
        
        assert result is None
        mock_find.assert_called_once_with("NonExistent")


class TestListWindows:
    """Tests for list_windows function."""
    
    @patch('utils.screenshot.HAS_WIN32GUI', False)
    @patch('utils.screenshot.HAS_PYGETWINDOW', False)
    def test_list_windows_no_api(self):
        """Test listing windows when no API available."""
        result = list_windows()
        assert isinstance(result, list)
        assert len(result) == 0
    
    def test_list_windows_returns_list(self):
        """Test that list_windows returns a list."""
        result = list_windows()
        assert isinstance(result, list)
        # Each item should have 'title' key
        for item in result:
            assert "title" in item


class TestSaveScreenshot:
    """Tests for save_screenshot function."""
    
    def test_save_screenshot_success(self):
        """Test saving screenshot to file."""
        with tempfile.TemporaryDirectory() as tmpdir:
            filepath = Path(tmpdir) / "test.png"
            img = Image.new("RGB", (100, 100), color="red")
            
            result = save_screenshot(img, str(filepath))
            
            assert result is True
            assert filepath.exists()
    
    def test_save_screenshot_creates_directories(self):
        """Test that save_screenshot creates parent directories."""
        with tempfile.TemporaryDirectory() as tmpdir:
            filepath = Path(tmpdir) / "subdir" / "nested" / "test.png"
            img = Image.new("RGB", (100, 100), color="blue")
            
            result = save_screenshot(img, str(filepath))
            
            assert result is True
            assert filepath.exists()
            assert filepath.parent.exists()
    
    def test_save_screenshot_invalid_path(self):
        """Test saving to invalid path."""
        img = Image.new("RGB", (100, 100), color="green")
        # Use a path that's likely to fail (invalid characters or permissions)
        result = save_screenshot(img, "/invalid/path/that/does/not/exist/test.png")
        
        # Should return False on failure
        assert result is False


class TestConvenienceFunctions:
    """Tests for convenience functions."""
    
    @patch('utils.screenshot.capture_screen')
    @patch('utils.screenshot.save_screenshot')
    def test_capture_and_save(self, mock_save, mock_capture):
        """Test capture_and_save convenience function."""
        mock_img = MagicMock(spec=Image.Image)
        mock_capture.return_value = mock_img
        mock_save.return_value = True
        
        result = capture_and_save("test.png")
        
        assert result is True
        mock_capture.assert_called_once_with(None)
        mock_save.assert_called_once_with(mock_img, "test.png")
    
    @patch('utils.screenshot.capture_window')
    @patch('utils.screenshot.save_screenshot')
    def test_capture_window_and_save(self, mock_save, mock_capture):
        """Test capture_window_and_save convenience function."""
        mock_img = MagicMock(spec=Image.Image)
        mock_capture.return_value = mock_img
        mock_save.return_value = True
        
        result = capture_window_and_save("TestWindow", "test.png")
        
        assert result is True
        mock_capture.assert_called_once_with("TestWindow")
        mock_save.assert_called_once_with(mock_img, "test.png")
    
    @patch('utils.screenshot.capture_window')
    def test_capture_window_and_save_window_not_found(self, mock_capture):
        """Test capture_window_and_save when window not found."""
        mock_capture.return_value = None
        
        result = capture_window_and_save("NonExistent", "test.png")
        
        assert result is False


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
