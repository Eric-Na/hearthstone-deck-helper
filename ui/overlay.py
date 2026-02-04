"""
Hearthstone Deck Helper Overlay Window

Neo-brutalist gaming overlay with transparent background, always-on-top,
and draggable/resizable capabilities. Designed to overlay Hearthstone
with high visual impact and professional polish.
"""

import logging
from typing import Optional
from datetime import datetime

from PyQt6.QtWidgets import (
    QMainWindow,
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QSizeGrip,
    QStackedWidget,
)
from PyQt6.QtCore import Qt, QPoint, QSize, QTimer, pyqtSignal
from PyQt6.QtGui import QMouseEvent, QCloseEvent

from ui.styles import get_stylesheet
from config import (
    OVERLAY_DEFAULT_X,
    OVERLAY_DEFAULT_Y,
    OVERLAY_DEFAULT_WIDTH,
    OVERLAY_DEFAULT_HEIGHT,
    APP_NAME,
)

logger = logging.getLogger(__name__)


class OverlayWindow(QMainWindow):
    """
    Main overlay window for Hearthstone Deck Helper.
    
    Features:
    - Transparent background with semi-transparent panels
    - Always stays on top of Hearthstone
    - Draggable by header
    - Resizable with handles
    - Minimize/close buttons
    - Neo-brutalist gaming aesthetic
    """
    
    # Signals for thread-safe UI updates
    analysis_finished = pyqtSignal(dict)
    analysis_failed = pyqtSignal(str)
    
    def __init__(self) -> None:
        """Initialize the overlay window with transparent flags and UI setup."""
        super().__init__()
        
        # Drag state
        self.drag_position: Optional[QPoint] = None
        self.is_minimized: bool = False
        self.normal_size: QSize = QSize(OVERLAY_DEFAULT_WIDTH, OVERLAY_DEFAULT_HEIGHT)
        
        # Panel references (will be set by main.py)
        self.recommendation_panel = None
        self.captured_cards_panel = None
        
        # Setup window properties BEFORE showing
        self._setup_window_flags()
        self._setup_ui()
        self._load_stylesheet()
        
        # Position window
        self.setGeometry(
            OVERLAY_DEFAULT_X,
            OVERLAY_DEFAULT_Y,
            OVERLAY_DEFAULT_WIDTH,
            OVERLAY_DEFAULT_HEIGHT
        )
        
        # Start status update timer
        self._start_status_timer()
        
        logger.info(
            f"Overlay window initialized at ({OVERLAY_DEFAULT_X}, {OVERLAY_DEFAULT_Y}) "
            f"with size {OVERLAY_DEFAULT_WIDTH}x{OVERLAY_DEFAULT_HEIGHT}"
        )
    
    def _setup_window_flags(self) -> None:
        """
        Configure window flags for overlay behavior.
        
        Critical flags:
        - FramelessWindowHint: No title bar
        - WindowStaysOnTopHint: Always on top
        - Tool: No taskbar entry
        - WA_TranslucentBackground: Transparent background
        """
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint |
            Qt.WindowType.WindowStaysOnTopHint |
            Qt.WindowType.Tool
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        
        logger.debug("Window flags configured for overlay mode")
    
    def _setup_ui(self) -> None:
        """
        Create the UI layout with header, panel tabs, content area, and footer.
        
        Layout structure:
        ┌─────────────────────────────────────┐
        │  Header (draggable)          [-][X] │
        ├─────────────────────────────────────┤
        │  [📊 Recommendations] [📋 Captured] │
        ├─────────────────────────────────────┤
        │  Content Area (stacked panels)      │
        ├─────────────────────────────────────┤
        │  Footer: Status bar                 │
        └─────────────────────────────────────┘
        """
        # Central widget
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # Main layout
        main_layout = QVBoxLayout(central_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)
        
        # Header
        header_widget = self._create_header()
        main_layout.addWidget(header_widget)
        
        # Panel toggle buttons
        panel_tabs_widget = self._create_panel_tabs()
        main_layout.addWidget(panel_tabs_widget)
        
        # Content area (QStackedWidget for panel switching)
        content_widget = self._create_content_area()
        main_layout.addWidget(content_widget, stretch=1)
        
        # Footer
        footer_widget = self._create_footer()
        main_layout.addWidget(footer_widget)
        
        # Size constraints
        self.setMinimumSize(400, 600)
        self.setMaximumSize(800, 1200)
        
        logger.debug("UI layout created successfully")
    
    def _create_header(self) -> QWidget:
        """
        Create header with title and control buttons.
        
        Returns:
            Header widget with draggable area and buttons
        """
        header = QWidget()
        header.setObjectName("headerWidget")
        
        layout = QHBoxLayout(header)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        
        # Title label (draggable area)
        self.title_label = QLabel(APP_NAME)
        self.title_label.setObjectName("titleLabel")
        layout.addWidget(self.title_label, stretch=1)
        
        # Minimize button
        minimize_btn = QPushButton("━")
        minimize_btn.setObjectName("controlButton")
        minimize_btn.setFixedSize(32, 32)
        minimize_btn.clicked.connect(self.toggle_minimize)
        minimize_btn.setToolTip("최소화")
        minimize_btn.setStyleSheet("""
            QPushButton#controlButton {
                background-color: rgba(30, 30, 45, 200);
                color: rgba(184, 184, 208, 255);
                font-family: 'Consolas', 'Courier New', monospace;
                font-size: 16px;
                font-weight: bold;
                border: 2px solid rgba(0, 240, 255, 0.3);
                border-radius: 4px;
                padding: 0px;
            }
            QPushButton#controlButton:hover {
                background-color: rgba(0, 240, 255, 255);
                color: rgba(8, 8, 14, 255);
                border: 2px solid rgba(0, 240, 255, 1.0);
            }
            QPushButton#controlButton:pressed {
                background-color: rgba(0, 200, 220, 255);
            }
        """)
        layout.addWidget(minimize_btn)
        
        # Close button
        close_btn = QPushButton("✕")
        close_btn.setObjectName("closeButton")
        close_btn.setFixedSize(32, 32)
        close_btn.clicked.connect(self.close)
        close_btn.setToolTip("닫기")
        close_btn.setStyleSheet("""
            QPushButton#closeButton {
                background-color: rgba(30, 30, 45, 200);
                color: rgba(184, 184, 208, 255);
                font-family: 'Consolas', 'Courier New', monospace;
                font-size: 16px;
                font-weight: bold;
                border: 2px solid rgba(255, 0, 229, 0.3);
                border-radius: 4px;
                padding: 0px;
            }
            QPushButton#closeButton:hover {
                background-color: rgba(255, 50, 50, 255);
                color: #FFFFFF;
                border: 2px solid rgba(255, 50, 50, 1.0);
            }
            QPushButton#closeButton:pressed {
                background-color: rgba(220, 30, 30, 255);
            }
        """)
        layout.addWidget(close_btn)
        
        return header
    
    def _create_panel_tabs(self) -> QWidget:
        """
        Create panel toggle buttons for switching between views.
        
        Returns:
            Widget with toggle buttons
        """
        tabs_container = QWidget()
        tabs_container.setObjectName("panelTabsWidget")
        tabs_container.setStyleSheet("""
            QWidget#panelTabsWidget {
                background-color: rgba(15, 15, 22, 255);
                border-bottom: 2px solid rgba(0, 240, 255, 0.3);
            }
        """)
        tabs_container.setFixedHeight(40)
        
        layout = QHBoxLayout(tabs_container)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        
        # Recommendations button
        self.recommendations_tab_btn = QPushButton("📊 추천")
        self.recommendations_tab_btn.setObjectName("tabButton")
        self.recommendations_tab_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.recommendations_tab_btn.clicked.connect(lambda: self.switch_panel(0))
        self.recommendations_tab_btn.setCheckable(True)
        self.recommendations_tab_btn.setChecked(True)
        
        # Captured Cards button
        self.captured_cards_tab_btn = QPushButton("📋 캡처된 카드")
        self.captured_cards_tab_btn.setObjectName("tabButton")
        self.captured_cards_tab_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.captured_cards_tab_btn.clicked.connect(lambda: self.switch_panel(1))
        self.captured_cards_tab_btn.setCheckable(True)
        
        # Apply tab button styles
        tab_style = """
            QPushButton#tabButton {
                background-color: rgba(20, 20, 30, 255);
                color: rgba(184, 184, 208, 255);
                font-family: 'Consolas', 'Courier New', monospace;
                font-size: 11px;
                font-weight: bold;
                letter-spacing: 1px;
                border: none;
                border-right: 1px solid rgba(0, 240, 255, 0.2);
                padding: 8px 16px;
            }
            QPushButton#tabButton:hover {
                background-color: rgba(30, 30, 45, 255);
                color: rgba(0, 240, 255, 255);
            }
            QPushButton#tabButton:checked {
                background-color: rgba(0, 240, 255, 255);
                color: rgba(8, 8, 14, 255);
                border-bottom: 3px solid rgba(255, 0, 229, 255);
            }
        """
        self.recommendations_tab_btn.setStyleSheet(tab_style)
        self.captured_cards_tab_btn.setStyleSheet(tab_style)
        
        layout.addWidget(self.recommendations_tab_btn)
        layout.addWidget(self.captured_cards_tab_btn)
        layout.addStretch()
        
        return tabs_container
    
    def _create_content_area(self) -> QWidget:
        """
        Create stacked widget for panel switching.
        
        Returns:
            QStackedWidget containing panels
        """
        # Create stacked widget for panel switching
        self.panel_stack = QStackedWidget()
        self.panel_stack.setObjectName("panelStack")
        
        # Placeholder widgets (will be replaced by main.py with actual panels)
        # Index 0: Recommendations panel placeholder
        recommendations_placeholder = QWidget()
        recommendations_placeholder.setObjectName("recommendationsPlaceholder")
        placeholder_layout = QVBoxLayout(recommendations_placeholder)
        placeholder_layout.setContentsMargins(20, 20, 20, 20)
        placeholder_label = QLabel("추천 패널\n(main.py에서 초기화됩니다)")
        placeholder_label.setObjectName("titleLabel")
        placeholder_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        placeholder_layout.addWidget(placeholder_label)
        placeholder_layout.addStretch()
        
        # Index 1: Captured Cards panel placeholder
        captured_placeholder = QWidget()
        captured_placeholder.setObjectName("capturedPlaceholder")
        captured_layout = QVBoxLayout(captured_placeholder)
        captured_layout.setContentsMargins(20, 20, 20, 20)
        captured_label = QLabel("캡처된 카드 패널\n(main.py에서 초기화됩니다)")
        captured_label.setObjectName("titleLabel")
        captured_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        captured_layout.addWidget(captured_label)
        captured_layout.addStretch()
        
        self.panel_stack.addWidget(recommendations_placeholder)
        self.panel_stack.addWidget(captured_placeholder)
        
        return self.panel_stack
    
    def _create_footer(self) -> QWidget:
        """
        Create footer with status information.
        
        Returns:
            Footer widget with status labels
        """
        footer = QWidget()
        footer.setObjectName("footerWidget")
        
        layout = QHBoxLayout(footer)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        
        # Status label
        self.status_label = QLabel("● 준비됨")
        self.status_label.setObjectName("statusLabel")
        layout.addWidget(self.status_label, stretch=1)
        
        # Timestamp label
        self.timestamp_label = QLabel(self._get_timestamp())
        self.timestamp_label.setObjectName("timestampLabel")
        layout.addWidget(self.timestamp_label)
        
        # Add QSizeGrip for resizing
        size_grip = QSizeGrip(self)
        size_grip.setFixedSize(16, 16)
        size_grip.setStyleSheet("""
            QSizeGrip {
                background-color: transparent;
                image: none;
            }
        """)
        layout.addWidget(size_grip)
        
        return footer
    
    def _load_stylesheet(self) -> None:
        """
        Load and apply QSS stylesheet.
        
        Falls back to default styles on error.
        """
        try:
            stylesheet = get_stylesheet("default")
            self.setStyleSheet(stylesheet)
            logger.debug("Stylesheet loaded successfully")
        except Exception as e:
            logger.warning(f"Failed to load stylesheet: {e}. Using default styles.")
            # Minimal fallback style
            self.setStyleSheet("""
                QMainWindow {
                    background-color: rgba(20, 20, 30, 220);
                    border: 2px solid rgba(100, 100, 150, 180);
                }
            """)
    
    def _start_status_timer(self) -> None:
        """Start timer to update timestamp every second."""
        self.status_timer = QTimer(self)
        self.status_timer.timeout.connect(self._update_timestamp)
        self.status_timer.start(1000)  # Update every second
    
    def _update_timestamp(self) -> None:
        """Update timestamp label with current time."""
        self.timestamp_label.setText(self._get_timestamp())
    
    def _get_timestamp(self) -> str:
        """
        Get formatted timestamp string.
        
        Returns:
            Timestamp in HH:MM:SS format
        """
        return datetime.now().strftime("%H:%M:%S")
    
    def toggle_visibility(self) -> None:
        """Toggle window visibility (show/hide)."""
        if self.isVisible():
            self.hide()
            logger.info("Overlay hidden")
        else:
            self.show()
            logger.info("Overlay shown")
    
    def toggle_minimize(self) -> None:
        """
        Toggle minimize state (collapse to header only).
        
        Minimized state shows only header for minimal screen space.
        """
        if self.is_minimized:
            # Restore to normal size
            self.resize(self.normal_size)
            self.is_minimized = False
            logger.info("Overlay restored")
        else:
            # Save current size and minimize
            self.normal_size = self.size()
            self.setFixedHeight(50)  # Header height only
            self.is_minimized = True
            logger.info("Overlay minimized")
    
    def update_status(self, status: str, is_error: bool = False) -> None:
        """
        Update status label text.
        
        Args:
            status: Status message to display
            is_error: Whether this is an error status (changes color)
        """
        if is_error:
            self.status_label.setText(f"⚠ {status}")
            self.status_label.setStyleSheet("color: #FFE600;")
        else:
            self.status_label.setText(f"● {status}")
            self.status_label.setStyleSheet("")
        
        logger.debug(f"Status updated: {status}")
    
    def switch_panel(self, index: int) -> None:
        """
        Switch between panels in the stacked widget.
        
        Args:
            index: Panel index (0=Recommendations, 1=Captured Cards)
        """
        self.panel_stack.setCurrentIndex(index)
        
        self.recommendations_tab_btn.setChecked(index == 0)
        self.captured_cards_tab_btn.setChecked(index == 1)
        
        panel_names = ["추천", "캡처된 카드"]
        logger.info(f"Switched to {panel_names[index]} panel")
    
    def set_panels(self, recommendation_panel, captured_cards_panel) -> None:
        """
        Replace placeholder widgets with actual panel instances.
        
        Args:
            recommendation_panel: RecommendationPanel instance
            captured_cards_panel: CapturedCardsPanel instance
        """
        self.recommendation_panel = recommendation_panel
        self.captured_cards_panel = captured_cards_panel
        
        self.panel_stack.removeWidget(self.panel_stack.widget(0))
        self.panel_stack.removeWidget(self.panel_stack.widget(0))
        
        self.panel_stack.insertWidget(0, recommendation_panel)
        self.panel_stack.insertWidget(1, captured_cards_panel)
        
        self.panel_stack.setCurrentIndex(0)
        
        logger.info("Panels set successfully")
    
    def refresh(self) -> None:
        """
        Refresh the recommendations panel.
        
        Called by hotkey manager when refresh hotkey is pressed.
        """
        if self.recommendation_panel is not None:
            self.recommendation_panel.refresh_recommendations()
            logger.info("Recommendations refreshed via hotkey")
        else:
            logger.warning("Cannot refresh: recommendation_panel not set")
    
    # ========== Drag Functionality ==========
    
    def mousePressEvent(self, event: QMouseEvent) -> None:
        """
        Handle mouse press for dragging.
        
        Only allows dragging from header area.
        
        Args:
            event: Mouse press event
        """
        if event.button() == Qt.MouseButton.LeftButton:
            # Check if click is in header area (top 50px)
            if event.position().y() <= 50:
                self.drag_position = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
                event.accept()
                logger.debug("Drag started")
            else:
                event.ignore()
        else:
            event.ignore()
    
    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        """
        Handle mouse move for dragging.
        
        Args:
            event: Mouse move event
        """
        if event.buttons() == Qt.MouseButton.LeftButton and self.drag_position:
            new_pos = event.globalPosition().toPoint() - self.drag_position
            self.move(new_pos)
            event.accept()
        else:
            event.ignore()
    
    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        """
        Handle mouse release to end dragging.
        
        Args:
            event: Mouse release event
        """
        if event.button() == Qt.MouseButton.LeftButton and self.drag_position:
            self.drag_position = None
            logger.info(f"Overlay moved to ({self.x()}, {self.y()})")
            event.accept()
        else:
            event.ignore()
    
    # ========== Window Events ==========
    
    def closeEvent(self, event: QCloseEvent) -> None:
        """
        Handle window close event.
        
        Args:
            event: Close event
        """
        logger.info("Overlay window closing")
        
        # Stop timer
        if hasattr(self, 'status_timer'):
            self.status_timer.stop()
        
        event.accept()
        
        from PyQt6.QtWidgets import QApplication
        QApplication.quit()
    
    def showEvent(self, event) -> None:
        """
        Handle window show event.
        
        Args:
            event: Show event
        """
        super().showEvent(event)
        logger.info("Overlay window shown")
        self.update_status("준비됨")
    
    def hideEvent(self, event) -> None:
        """
        Handle window hide event.
        
        Args:
            event: Hide event
        """
        super().hideEvent(event)
        logger.info("Overlay window hidden")
