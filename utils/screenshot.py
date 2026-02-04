"""
Screenshot capture utility for Windows.

Provides functions to capture full screen, specific regions, or specific windows.
Supports multi-monitor setups and handles Windows API interactions.

Primary implementation uses mss for fast screen capture with PIL fallback.
Window finding uses pygetwindow (Windows) or win32gui as fallback.
"""

import logging
from pathlib import Path
from typing import Optional, Tuple, List, Dict, Any

from PIL import Image
import mss

# Optional Windows-specific imports
try:
    import pygetwindow as gw
    HAS_PYGETWINDOW = True
except ImportError:
    HAS_PYGETWINDOW = False

try:
    import win32gui
    import win32con
    HAS_WIN32GUI = True
except ImportError:
    HAS_WIN32GUI = False

logger = logging.getLogger(__name__)


def capture_screen(region: Optional[Tuple[int, int, int, int]] = None) -> Image.Image:
    """
    Capture full screen or specific region.
    
    Uses mss for fast multi-monitor aware screen capture.
    
    Args:
        region: Optional tuple of (x, y, width, height) for region capture.
                If None, captures entire screen.
    
    Returns:
        PIL Image object containing the captured screenshot.
    
    Raises:
        RuntimeError: If screen capture fails.
    
    Examples:
        >>> # Capture full screen
        >>> img = capture_screen()
        >>> img.save("full_screen.png")
        
        >>> # Capture specific region (x=100, y=100, width=800, height=600)
        >>> img = capture_screen((100, 100, 800, 600))
        >>> img.save("region.png")
    """
    try:
        with mss.mss() as sct:
            if region is None:
                # Capture entire screen (all monitors)
                monitor = sct.monitors[1]  # Primary monitor
                screenshot = sct.grab(monitor)
                logger.info("Full screen captured successfully")
            else:
                # Capture specific region
                x, y, width, height = region
                monitor = {
                    "top": y,
                    "left": x,
                    "width": width,
                    "height": height
                }
                screenshot = sct.grab(monitor)
                logger.info(f"Region captured: x={x}, y={y}, width={width}, height={height}")
            
            # Convert mss screenshot to PIL Image
            img = Image.frombytes("RGB", screenshot.size, screenshot.rgb)
            return img
    
    except Exception as e:
        logger.error(f"Screen capture failed: {e}")
        raise RuntimeError(f"Failed to capture screen: {e}") from e


def find_window(window_name: str) -> Optional[Dict[str, Any]]:
    """
    Find window by name and return its coordinates.
    
    Searches for window title containing window_name (case-insensitive).
    Tries pygetwindow first, falls back to win32gui.
    
    Args:
        window_name: Partial or full window title to search for.
    
    Returns:
        Dictionary with keys: title, x, y, width, height
        Returns None if window not found.
    
    Examples:
        >>> window = find_window("Hearthstone")
        >>> if window:
        ...     print(f"Found at: ({window['x']}, {window['y']})")
        ...     print(f"Size: {window['width']}x{window['height']}")
    """
    window_name_lower = window_name.lower()
    
    # Try pygetwindow first (more reliable on Windows)
    if HAS_PYGETWINDOW:
        try:
            all_windows = gw.getAllWindows()
            for win in all_windows:
                if win.title and window_name_lower in win.title.lower():
                    result = {
                        "title": win.title,
                        "x": win.left,
                        "y": win.top,
                        "width": win.width,
                        "height": win.height
                    }
                    logger.info(f"Window found: {win.title} at ({win.left}, {win.top})")
                    return result
        except Exception as e:
            logger.warning(f"pygetwindow search failed: {e}")
    
    # Fallback to win32gui
    if HAS_WIN32GUI:
        try:
            found_windows = []
            
            def enum_callback(hwnd, _):
                """Callback for EnumWindows to collect matching windows."""
                try:
                    title = win32gui.GetWindowText(hwnd)
                    if title and window_name_lower in title.lower():
                        # Check if window is visible
                        if win32gui.IsWindowVisible(hwnd):
                            rect = win32gui.GetWindowRect(hwnd)
                            x, y, right, bottom = rect
                            width = right - x
                            height = bottom - y
                            found_windows.append({
                                "title": title,
                                "x": x,
                                "y": y,
                                "width": width,
                                "height": height
                            })
                except Exception:
                    pass
                return True
            
            win32gui.EnumWindows(enum_callback, None)
            
            if found_windows:
                result = found_windows[0]  # Return first match
                logger.info(f"Window found: {result['title']} at ({result['x']}, {result['y']})")
                return result
        except Exception as e:
            logger.warning(f"win32gui search failed: {e}")
    
    logger.warning(f"Window not found: {window_name}")
    return None


def capture_window(window_name: str) -> Optional[Image.Image]:
    """
    Capture specific window by name.
    
    Finds window by name and captures its content.
    
    Args:
        window_name: Partial or full window title to capture.
    
    Returns:
        PIL Image object of the window, or None if window not found.
    
    Examples:
        >>> img = capture_window("Hearthstone")
        >>> if img:
        ...     img.save("hearthstone.png")
        ... else:
        ...     print("Window not found")
    """
    window_info = find_window(window_name)
    
    if window_info is None:
        logger.warning(f"Cannot capture window: {window_name} not found")
        return None
    
    try:
        # Capture the window region
        region = (
            window_info["x"],
            window_info["y"],
            window_info["width"],
            window_info["height"]
        )
        img = capture_screen(region)
        logger.info(f"Window captured: {window_info['title']}")
        return img
    except Exception as e:
        logger.error(f"Failed to capture window {window_name}: {e}")
        return None


def list_windows() -> List[Dict[str, str]]:
    """
    List all visible windows on the system.
    
    Returns:
        List of dictionaries with 'title' and 'hwnd' (handle) keys.
        Returns empty list if unable to enumerate windows.
    
    Examples:
        >>> windows = list_windows()
        >>> for win in windows:
        ...     print(f"- {win['title']}")
    """
    windows = []
    
    # Try win32gui first
    if HAS_WIN32GUI:
        try:
            def enum_callback(hwnd, _):
                """Callback for EnumWindows to collect visible windows."""
                try:
                    title = win32gui.GetWindowText(hwnd)
                    if title and win32gui.IsWindowVisible(hwnd):
                        windows.append({
                            "title": title,
                            "hwnd": str(hwnd)
                        })
                except Exception:
                    pass
                return True
            
            win32gui.EnumWindows(enum_callback, None)
            logger.info(f"Found {len(windows)} visible windows")
            return windows
        except Exception as e:
            logger.warning(f"win32gui enumeration failed: {e}")
    
    # Fallback to pygetwindow
    if HAS_PYGETWINDOW:
        try:
            all_windows = gw.getAllWindows()
            for win in all_windows:
                if win.title:  # Only include windows with titles
                    windows.append({
                        "title": win.title,
                        "hwnd": "N/A"
                    })
            logger.info(f"Found {len(windows)} visible windows")
            return windows
        except Exception as e:
            logger.warning(f"pygetwindow enumeration failed: {e}")
    
    logger.warning("Unable to enumerate windows - no Windows API available")
    return []


def save_screenshot(image: Image.Image, filepath: str) -> bool:
    """
    Save screenshot image to file.
    
    Creates parent directories if they don't exist.
    Supports PNG, JPG, BMP, and other PIL-supported formats.
    
    Args:
        image: PIL Image object to save.
        filepath: Path where to save the image.
    
    Returns:
        True if save successful, False otherwise.
    
    Examples:
        >>> img = capture_screen()
        >>> if save_screenshot(img, "screenshots/screen.png"):
        ...     print("Screenshot saved")
        ... else:
        ...     print("Failed to save screenshot")
    """
    try:
        path = Path(filepath)
        
        # Create parent directories if needed
        path.parent.mkdir(parents=True, exist_ok=True)
        
        # Save the image
        image.save(path)
        logger.info(f"Screenshot saved to: {path}")
        return True
    
    except Exception as e:
        logger.error(f"Failed to save screenshot to {filepath}: {e}")
        return False


# Convenience functions for common use cases

def capture_and_save(filepath: str, region: Optional[Tuple[int, int, int, int]] = None) -> bool:
    """
    Capture screen and save to file in one operation.
    
    Args:
        filepath: Path where to save the screenshot.
        region: Optional region tuple (x, y, width, height).
    
    Returns:
        True if successful, False otherwise.
    """
    try:
        img = capture_screen(region)
        return save_screenshot(img, filepath)
    except Exception as e:
        logger.error(f"Capture and save failed: {e}")
        return False


def capture_window_and_save(window_name: str, filepath: str) -> bool:
    """
    Capture specific window and save to file in one operation.
    
    Args:
        window_name: Window title to capture.
        filepath: Path where to save the screenshot.
    
    Returns:
        True if successful, False otherwise.
    """
    try:
        img = capture_window(window_name)
        if img is None:
            return False
        return save_screenshot(img, filepath)
    except Exception as e:
        logger.error(f"Window capture and save failed: {e}")
        return False
