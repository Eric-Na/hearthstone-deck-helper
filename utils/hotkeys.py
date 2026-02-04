"""
Global hotkey system for Hearthstone Deck Helper overlay.

Provides HotkeyManager class for registering and managing global hotkeys
that work even when Hearthstone has focus. Uses the keyboard library for
cross-platform hotkey support.
"""

import logging
import threading
from typing import Callable, Any
from PyQt6.QtCore import QObject, pyqtSignal
import keyboard

import config

logger = logging.getLogger(__name__)


class HotkeyManager(QObject):
    """
    Manages global hotkey registration and callbacks.
    
    Emits Qt signals when hotkeys are triggered, allowing safe integration
    with Qt UI components. Hotkeys work globally even when other applications
    have focus.
    
    Attributes:
        toggle_overlay: Signal emitted when toggle hotkey is pressed
        refresh_recommendations: Signal emitted when refresh hotkey is pressed
        quit_application: Signal emitted when quit hotkey is pressed
    """
    
    toggle_overlay: Any = pyqtSignal()
    refresh_recommendations: Any = pyqtSignal()
    quit_application: Any = pyqtSignal()
    
    def __init__(self) -> None:
        """Initialize HotkeyManager and register default hotkeys."""
        super().__init__()
        
        self._hotkeys: dict[str, str] = {}
        self._listener_thread: threading.Thread | None = None
        self._is_running: bool = False
        
        logger.info("HotkeyManager initialized")
        self._register_default_hotkeys()
    
    def _register_default_hotkeys(self) -> None:
        """Register default hotkeys from configuration."""
        try:
            self.register_hotkey(
                config.HOTKEY_TOGGLE_OVERLAY,
                lambda: self.toggle_overlay.emit(),
                "Toggle overlay visibility"
            )
            self.register_hotkey(
                config.HOTKEY_REFRESH_RECOMMENDATIONS,
                lambda: self.refresh_recommendations.emit(),
                "Refresh deck recommendations"
            )
            self.register_hotkey(
                config.HOTKEY_QUIT_APPLICATION,
                lambda: self.quit_application.emit(),
                "Quit application"
            )
            logger.info("Default hotkeys registered successfully")
        except Exception as e:
            logger.error(f"Failed to register default hotkeys: {e}")
    
    def register_hotkey(
        self,
        key_combo: str,
        callback: Callable[[], None],
        description: str,
        suppress: bool = True
    ) -> bool:
        """
        Register a global hotkey with a callback.
        
        Args:
            key_combo: Key combination string (e.g., "ctrl+shift+h")
            callback: Callable to execute when hotkey is triggered
            description: Human-readable description of the hotkey
            suppress: If True, prevent hotkey from reaching other applications
        
        Returns:
            True if registration successful, False otherwise
        """
        try:
            key_combo_lower = key_combo.lower()
            
            if key_combo_lower in self._hotkeys:
                logger.warning(
                    f"Hotkey '{key_combo}' already registered. "
                    f"Overwriting: {self._hotkeys[key_combo_lower]}"
                )
            
            keyboard.add_hotkey(key_combo_lower, callback, suppress=suppress)
            self._hotkeys[key_combo_lower] = description
            
            logger.info(f"Hotkey registered: {key_combo} - {description}")
            return True
            
        except ValueError as e:
            logger.warning(f"Invalid key combination '{key_combo}': {e}")
            return False
        except Exception as e:
            logger.error(f"Failed to register hotkey '{key_combo}': {e}")
            return False
    
    def unregister_hotkey(self, key_combo: str) -> bool:
        """
        Unregister a previously registered hotkey.
        
        Args:
            key_combo: Key combination string to unregister
        
        Returns:
            True if unregistration successful, False otherwise
        """
        try:
            key_combo_lower = key_combo.lower()
            
            if key_combo_lower not in self._hotkeys:
                logger.debug(f"Hotkey '{key_combo}' not found in registry")
                return False
            
            keyboard.remove_hotkey(key_combo_lower)
            description = self._hotkeys.pop(key_combo_lower)
            
            logger.info(f"Hotkey unregistered: {key_combo} - {description}")
            return True
            
        except Exception as e:
            logger.debug(f"Error unregistering hotkey '{key_combo}': {e}")
            return False
    
    def start(self) -> None:
        """Start listening for hotkey events."""
        if self._is_running:
            logger.debug("Hotkey listener already running")
            return
        
        self._is_running = True
        logger.info("Hotkey listener started")
    
    def stop(self) -> None:
        """Stop listening for hotkeys and cleanup resources."""
        if not self._is_running:
            logger.debug("Hotkey listener not running")
            return
        
        try:
            keyboard.unhook_all()
            self._hotkeys.clear()
            self._is_running = False
            logger.info("Hotkey listener stopped and cleaned up")
        except Exception as e:
            logger.error(f"Error stopping hotkey listener: {e}")
    
    def get_registered_hotkeys(self) -> dict[str, str]:
        """
        Get all currently registered hotkeys.
        
        Returns:
            Dictionary mapping key combinations to descriptions
        """
        return self._hotkeys.copy()
    
    def __del__(self) -> None:
        """Cleanup on object destruction."""
        self.stop()
