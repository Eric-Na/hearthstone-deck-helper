#!/usr/bin/env python3
"""
Test script for overlay window.

Run this to see the overlay in action:
    python test_overlay.py
"""

import sys
import logging
from PyQt6.QtWidgets import QApplication

from ui.overlay import OverlayWindow

# Setup logging
logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)


def main():
    """Run the overlay window test."""
    logger.info("Starting overlay window test...")
    
    # Create Qt application
    app = QApplication(sys.argv)
    
    # Create and show overlay
    overlay = OverlayWindow()
    overlay.show()
    
    logger.info("Overlay window displayed. Press Ctrl+C or close window to exit.")
    
    # Run event loop
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
