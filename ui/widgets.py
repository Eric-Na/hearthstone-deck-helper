"""
Custom PyQt6 widgets for Hearthstone Deck Helper overlay.

Provides visually striking deck display with:
- CardWidget: Individual card display with hover effects
- DeckWidget: Complete deck visualization with mana curve, stats, and card grid
"""

import logging
from pathlib import Path
from typing import Any, Dict, Optional

from PyQt6.QtCore import (
    QEasingCurve,
    QPropertyAnimation,
    QRect,
    QRectF,
    QSize,
    Qt,
    QTimer,
    pyqtSignal,
)
from PyQt6.QtGui import (
    QColor,
    QConicalGradient,
    QFont,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
    QPixmap,
    QBrush,
    QRadialGradient,
)
from PyQt6.QtWidgets import (
    QApplication,
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QFrame,
    QGridLayout,
    QPushButton,
    QScrollArea,
    QComboBox,
    QSlider,
    QGraphicsDropShadowEffect,
    QSizePolicy,
    QDialog,
    QListWidget,
    QListWidgetItem,
    QTextEdit,
    QTextBrowser,
)
from PyQt6.QtCore import (
    Qt,
    pyqtSignal,
    QSize,
    QTimer,
    QPropertyAnimation,
    QEasingCurve,
)
from PyQt6.QtGui import (
    QColor,
    QPainter,
    QBrush,
    QPen,
    QLinearGradient,
    QIcon,
    QPixmap,
)
from datetime import datetime

from models.card import Card
from models.deck import Deck
from services.recommendation_formatter import RecommendationFormatter

logger = logging.getLogger(__name__)


class CardWidget(QWidget):
    """
    Individual card display widget with image, badges, and hover effects.
    
    Features:
    - Card image with fallback placeholder
    - Mana cost badge (top-left)
    - Quantity badge (bottom-right)
    - Glow effect on hover
    - Click for detailed tooltip
    """
    
    clicked = pyqtSignal(Card)
    
    def __init__(
        self,
        card: Card,
        quantity: int,
        image_path: Optional[Path] = None,
        parent: Optional[QWidget] = None,
    ):
        """
        Initialize CardWidget.
        
        Args:
            card: Card data object
            quantity: Number of copies in deck (1 or 2)
            image_path: Path to card image file
            parent: Parent widget
        """
        super().__init__(parent)
        self.card = card
        self.quantity = quantity
        self.image_path = image_path
        self.is_hovered = False
        
        self.setFixedSize(140, 200)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setup_ui()
        
    def setup_ui(self) -> None:
        """Create card layout with image and badges."""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        
        # Card image container
        self.image_label = QLabel(self)
        self.image_label.setFixedSize(140, 200)
        self.image_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.image_label.setStyleSheet("""
            QLabel {
                background-color: rgba(20, 20, 30, 255);
                border: 2px solid rgba(0, 240, 255, 0.4);
                border-radius: 0px;
            }
        """)
        
        # Load card image
        self.load_card_image()
        
        # Mana cost badge (top-left overlay)
        self.mana_badge = QLabel(str(self.card.cost), self)
        self.mana_badge.setFixedSize(32, 32)
        self.mana_badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.mana_badge.setStyleSheet(f"""
            QLabel {{
                background-color: rgba(0, 150, 255, 255);
                color: #FFFFFF;
                font-family: 'Consolas', 'Courier New', monospace;
                font-size: 16px;
                font-weight: bold;
                border: 2px solid rgba(0, 240, 255, 1.0);
                border-radius: 0px;
            }}
        """)
        self.mana_badge.move(4, 4)
        
        # Quantity badge (bottom-right overlay) - only show if quantity > 1
        if self.quantity > 1:
            self.quantity_badge = QLabel(f"×{self.quantity}", self)
            self.quantity_badge.setFixedSize(36, 28)
            self.quantity_badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
            self.quantity_badge.setStyleSheet("""
                QLabel {
                    background-color: rgba(255, 0, 229, 255);
                    color: #FFFFFF;
                    font-family: 'Consolas', 'Courier New', monospace;
                    font-size: 14px;
                    font-weight: bold;
                    border: 2px solid rgba(255, 0, 229, 1.0);
                    border-radius: 0px;
                }
            """)
            self.quantity_badge.move(100, 168)
        
        # Add glow effect (initially hidden)
        self.glow_effect = QGraphicsDropShadowEffect(self)
        self.glow_effect.setBlurRadius(0)
        self.glow_effect.setColor(QColor(0, 240, 255, 200))
        self.glow_effect.setOffset(0, 0)
        self.image_label.setGraphicsEffect(self.glow_effect)
        
        layout.addWidget(self.image_label)
        
    def load_card_image(self) -> None:
        """Load card image from path or show placeholder."""
        if self.image_path and self.image_path.exists():
            try:
                pixmap = QPixmap(str(self.image_path))
                if not pixmap.isNull():
                    # Scale to fit while maintaining aspect ratio
                    scaled_pixmap = pixmap.scaled(
                        136, 196,
                        Qt.AspectRatioMode.KeepAspectRatio,
                        Qt.TransformationMode.SmoothTransformation,
                    )
                    self.image_label.setPixmap(scaled_pixmap)
                    return
            except Exception as e:
                logger.warning(f"Failed to load image for {self.card.id}: {e}")
        
        # Fallback: Show placeholder with card name
        self.image_label.setText(self.card.name[:15])
        self.image_label.setStyleSheet("""
            QLabel {
                background: qlineargradient(
                    x1:0, y1:0, x2:1, y2:1,
                    stop:0 rgba(30, 30, 45, 255),
                    stop:1 rgba(20, 20, 30, 255)
                );
                color: rgba(184, 184, 208, 255);
                font-family: 'Consolas', 'Courier New', monospace;
                font-size: 11px;
                font-weight: bold;
                border: 2px solid rgba(0, 240, 255, 0.3);
                border-radius: 0px;
                padding: 10px;
            }
        """)
        
    def enterEvent(self, event) -> None:
        """Handle mouse enter - activate glow effect."""
        self.is_hovered = True
        
        # Animate glow effect
        self.glow_animation = QPropertyAnimation(self.glow_effect, b"blurRadius")
        self.glow_animation.setDuration(200)
        self.glow_animation.setStartValue(0)
        self.glow_animation.setEndValue(25)
        self.glow_animation.start()
        
        # Update border
        self.image_label.setStyleSheet("""
            QLabel {
                background-color: rgba(20, 20, 30, 255);
                border: 3px solid rgba(0, 240, 255, 1.0);
                border-radius: 0px;
            }
        """)
        
        # Show tooltip with card details
        tooltip = f"""
        <b style='color: #00F0FF; font-size: 14px;'>{self.card.name}</b><br>
        <span style='color: #B8B8D0;'>
        Cost: {self.card.cost} | {self.card.rarity}<br>
        Type: {self.card.card_type} | Class: {self.card.card_class}
        </span>
        """
        self.setToolTip(tooltip)
        
        super().enterEvent(event)
        
    def leaveEvent(self, event) -> None:
        """Handle mouse leave - deactivate glow effect."""
        self.is_hovered = False
        
        # Animate glow effect out
        self.glow_animation = QPropertyAnimation(self.glow_effect, b"blurRadius")
        self.glow_animation.setDuration(200)
        self.glow_animation.setStartValue(25)
        self.glow_animation.setEndValue(0)
        self.glow_animation.start()
        
        # Reset border
        self.image_label.setStyleSheet("""
            QLabel {
                background-color: rgba(20, 20, 30, 255);
                border: 2px solid rgba(0, 240, 255, 0.4);
                border-radius: 0px;
            }
        """)
        
        super().leaveEvent(event)
        
    def mousePressEvent(self, event) -> None:
        """Handle click - emit signal."""
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit(self.card)
        super().mousePressEvent(event)


class ManaCurveWidget(QWidget):
    """
    Mana curve visualization with gradient bars.
    
    Displays distribution of cards by mana cost (0-7+).
    """
    
    def __init__(self, mana_distribution: Dict[int, int], parent: Optional[QWidget] = None):
        """
        Initialize ManaCurveWidget.
        
        Args:
            mana_distribution: Dict mapping mana cost to card count
            parent: Parent widget
        """
        super().__init__(parent)
        self.mana_distribution = mana_distribution
        self.max_count = max(mana_distribution.values()) if mana_distribution else 1
        
        self.setFixedHeight(120)
        self.setMinimumWidth(400)
        
    def paintEvent(self, event) -> None:
        """Custom paint event to draw mana curve bars."""
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        
        # Calculate bar dimensions
        width = self.width()
        height = self.height()
        bar_width = width // 9  # 8 bars + spacing
        spacing = 8
        max_bar_height = height - 40  # Leave room for labels
        
        # Draw bars for mana costs 0-7+
        for i in range(8):
            mana_cost = i if i < 7 else "7+"
            count = self.mana_distribution.get(i, 0)
            
            # Calculate bar height (proportional to max)
            bar_height = int((count / self.max_count) * max_bar_height) if count > 0 else 0
            
            # Bar position
            x = i * bar_width + spacing
            y = height - bar_height - 25
            
            # Create gradient (blue to cyan to magenta based on mana cost)
            gradient = QLinearGradient(x, y, x, y + bar_height)
            if i <= 2:
                # Low cost: Blue to cyan
                gradient.setColorAt(0, QColor(0, 150, 255))
                gradient.setColorAt(1, QColor(0, 240, 255))
            elif i <= 4:
                # Mid cost: Cyan
                gradient.setColorAt(0, QColor(0, 240, 255))
                gradient.setColorAt(1, QColor(0, 200, 255))
            else:
                # High cost: Cyan to magenta
                gradient.setColorAt(0, QColor(100, 150, 255))
                gradient.setColorAt(1, QColor(255, 0, 229))
            
            # Draw bar
            painter.setBrush(QBrush(gradient))
            painter.setPen(QPen(QColor(0, 240, 255, 150), 2))
            painter.drawRect(x, y, bar_width - spacing * 2, bar_height)
            
            # Draw mana cost label
            painter.setPen(QPen(QColor(184, 184, 208), 1))
            painter.setFont(QFont("Consolas", 10, QFont.Weight.Bold))
            label = str(mana_cost)
            painter.drawText(
                x, height - 10,
                bar_width - spacing * 2, 20,
                Qt.AlignmentFlag.AlignCenter,
                label
            )
            
            # Draw count label on bar (if count > 0)
            if count > 0:
                painter.setPen(QPen(QColor(255, 255, 255), 1))
                painter.setFont(QFont("Consolas", 9, QFont.Weight.Bold))
                painter.drawText(
                    x, y - 15,
                    bar_width - spacing * 2, 15,
                    Qt.AlignmentFlag.AlignCenter,
                    str(count)
                )


class DeckWidget(QWidget):
    """
    Complete deck display widget with cards, stats, and mana curve.
    
    Features:
    - Deck header with name, class, win/play rates
    - Mana curve visualization
    - 30-card grid (5 columns × 6 rows)
    - Stats panel with dust cost
    - Deck code copy button
    """
    
    def __init__(
        self,
        deck_data: Dict[str, Any],
        database,
        image_service,
        parent: Optional[QWidget] = None,
    ):
        """
        Initialize DeckWidget.
        
        Args:
            deck_data: Dictionary containing deck analysis data
            database: Database instance for card lookups
            image_service: ImageService instance for card images
            parent: Parent widget
        """
        super().__init__(parent)
        self.deck_data = deck_data
        self.database = database
        self.image_service = image_service
        self.deck: Optional[Deck] = None
        self.card_widgets = []
        
        self.setup_ui()
        self.load_deck_cards()
        
    def setup_ui(self) -> None:
        """Create complete deck layout."""
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(15, 15, 15, 15)
        main_layout.setSpacing(12)
        
        # === HEADER SECTION ===
        header_widget = self.create_header()
        main_layout.addWidget(header_widget)
        
        # === MANA CURVE SECTION ===
        self.mana_curve_container = QWidget()
        self.mana_curve_container.setStyleSheet("""
            QWidget {
                background-color: rgba(18, 18, 28, 245);
                border: 2px solid rgba(0, 240, 255, 0.3);
                border-radius: 0px;
                padding: 10px;
            }
        """)
        mana_curve_layout = QVBoxLayout(self.mana_curve_container)
        
        curve_title = QLabel("MANA CURVE")
        curve_title.setStyleSheet("""
            QLabel {
                color: rgba(0, 240, 255, 255);
                font-family: 'Consolas', 'Courier New', monospace;
                font-size: 12px;
                font-weight: bold;
                letter-spacing: 2px;
                background-color: transparent;
                border: none;
            }
        """)
        mana_curve_layout.addWidget(curve_title)
        
        # Placeholder for mana curve (will be populated after loading cards)
        self.mana_curve_widget = QWidget()
        self.mana_curve_widget.setFixedHeight(120)
        mana_curve_layout.addWidget(self.mana_curve_widget)
        
        main_layout.addWidget(self.mana_curve_container)
        
        # === RECOMMENDATION EXPLANATION SECTION ===
        self.explanation_container = QWidget()
        self.explanation_container.setStyleSheet("""
            QWidget {
                background-color: rgba(18, 18, 28, 245);
                border: 2px solid rgba(255, 0, 229, 0.3);
                border-radius: 0px;
                padding: 10px;
            }
        """)
        explanation_layout = QVBoxLayout(self.explanation_container)
        
        explanation_title = QLabel("AI 분석 보고서")
        explanation_title.setStyleSheet("""
            QLabel {
                color: rgba(255, 0, 229, 255);
                font-family: 'Consolas', 'Courier New', monospace;
                font-size: 14px;
                font-weight: bold;
                letter-spacing: 2px;
                background-color: transparent;
                border: none;
            }
        """)
        explanation_layout.addWidget(explanation_title)
        
        self.explanation_text = QTextBrowser()
        self.explanation_text.setOpenExternalLinks(False)
        self.explanation_text.setMinimumHeight(300)
        self.explanation_text.setStyleSheet("""
            QTextBrowser {
                background-color: rgba(25, 25, 38, 255);
                color: rgba(220, 220, 235, 255);
                font-family: 'Consolas', 'Courier New', monospace;
                font-size: 12px;
                line-height: 1.5;
                border: 1px solid rgba(0, 240, 255, 0.2);
                border-radius: 0px;
                padding: 12px;
            }
            QTextBrowser h1 { color: rgba(0, 240, 255, 255); font-size: 18px; margin-bottom: 8px; }
            QTextBrowser h2 { color: rgba(255, 0, 229, 255); font-size: 14px; margin-top: 12px; margin-bottom: 6px; }
            QTextBrowser table { border-collapse: collapse; width: 100%; margin: 8px 0; }
            QTextBrowser th, QTextBrowser td { border: 1px solid rgba(100, 100, 120, 255); padding: 4px 8px; text-align: left; }
            QTextBrowser th { background-color: rgba(40, 40, 55, 255); color: rgba(0, 240, 255, 255); }
            QTextBrowser strong { color: rgba(255, 230, 0, 255); }
            QTextBrowser hr { border: 1px solid rgba(0, 240, 255, 0.3); margin: 12px 0; }
        """)
        explanation_layout.addWidget(self.explanation_text)
        
        main_layout.addWidget(self.explanation_container)
        
        # === CARD GRID SECTION ===
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll_area.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        scroll_area.setStyleSheet("""
            QScrollArea {
                background-color: rgba(18, 18, 28, 245);
                border: 2px solid rgba(0, 240, 255, 0.3);
                border-radius: 0px;
            }
        """)
        
        self.card_grid_container = QWidget()
        self.card_grid_layout = QGridLayout(self.card_grid_container)
        self.card_grid_layout.setSpacing(10)
        self.card_grid_layout.setContentsMargins(10, 10, 10, 10)
        
        scroll_area.setWidget(self.card_grid_container)
        main_layout.addWidget(scroll_area, 1)  # Stretch factor 1
        
        # === STATS/FOOTER SECTION ===
        footer_widget = self.create_footer()
        main_layout.addWidget(footer_widget)
        
    def create_header(self) -> QWidget:
        """Create deck header with name, class, and stats."""
        header = QFrame()
        header.setStyleSheet("""
            QFrame {
                background: qlineargradient(
                    x1:0, y1:0, x2:1, y2:0,
                    stop:0 rgba(8, 8, 14, 255),
                    stop:0.5 rgba(18, 8, 24, 255),
                    stop:1 rgba(8, 8, 14, 255)
                );
                border: 2px solid rgba(0, 240, 255, 0.6);
                border-radius: 0px;
                padding: 12px;
            }
        """)
        
        layout = QVBoxLayout(header)
        layout.setSpacing(8)
        
        # Deck name and class
        title_layout = QHBoxLayout()
        
        deck_name = self.deck_data.get("name", "Unknown Deck")
        deck_class = self.deck_data.get("class_name", "Neutral")
        
        title_label = QLabel(f"⚔ {deck_name}")
        title_label.setStyleSheet("""
            QLabel {
                color: rgba(0, 240, 255, 255);
                font-family: 'Consolas', 'Courier New', monospace;
                font-size: 16px;
                font-weight: bold;
                letter-spacing: 1px;
                background-color: transparent;
                border: none;
            }
        """)
        
        class_label = QLabel(f"[{deck_class.upper()}]")
        class_label.setStyleSheet("""
            QLabel {
                color: rgba(255, 0, 229, 255);
                font-family: 'Consolas', 'Courier New', monospace;
                font-size: 14px;
                font-weight: bold;
                letter-spacing: 2px;
                background-color: transparent;
                border: none;
            }
        """)
        
        title_layout.addWidget(title_label)
        title_layout.addWidget(class_label)
        title_layout.addStretch()
        
        layout.addLayout(title_layout)
        
        # Win rate and play rate
        stats_layout = QHBoxLayout()
        
        win_rate = self.deck_data.get("win_rate", 0.0)
        play_rate = self.deck_data.get("play_rate", 0.0)
        archetype = self.deck_data.get("archetype", "Unknown")
        
        win_rate_label = QLabel(f"Win Rate: {win_rate:.1f}%")
        win_rate_label.setStyleSheet(f"""
            QLabel {{
                color: {'rgba(0, 255, 100, 255)' if win_rate >= 50 else 'rgba(255, 100, 100, 255)'};
                font-family: 'Consolas', 'Courier New', monospace;
                font-size: 12px;
                font-weight: bold;
                background-color: transparent;
                border: none;
            }}
        """)
        
        separator = QLabel("|")
        separator.setStyleSheet("""
            QLabel {
                color: rgba(184, 184, 208, 255);
                font-family: 'Consolas', 'Courier New', monospace;
                font-size: 12px;
                background-color: transparent;
                border: none;
            }
        """)
        
        play_rate_label = QLabel(f"Play Rate: {play_rate:.1f}%")
        play_rate_label.setStyleSheet("""
            QLabel {
                color: rgba(184, 184, 208, 255);
                font-family: 'Consolas', 'Courier New', monospace;
                font-size: 12px;
                font-weight: bold;
                background-color: transparent;
                border: none;
            }
        """)
        
        archetype_label = QLabel(f"| {archetype}")
        archetype_label.setStyleSheet("""
            QLabel {
                color: rgba(255, 230, 0, 255);
                font-family: 'Consolas', 'Courier New', monospace;
                font-size: 12px;
                font-weight: bold;
                background-color: transparent;
                border: none;
            }
        """)
        
        stats_layout.addWidget(win_rate_label)
        stats_layout.addWidget(separator)
        stats_layout.addWidget(play_rate_label)
        stats_layout.addWidget(archetype_label)
        stats_layout.addStretch()
        
        layout.addLayout(stats_layout)
        
        return header
        
    def create_footer(self) -> QWidget:
        """Create footer with dust cost and copy button."""
        footer = QFrame()
        footer.setStyleSheet("""
            QFrame {
                background: qlineargradient(
                    x1:0, y1:0, x2:1, y2:0,
                    stop:0 rgba(15, 15, 22, 255),
                    stop:1 rgba(18, 18, 28, 255)
                );
                border: 2px solid rgba(255, 0, 229, 0.4);
                border-radius: 0px;
                padding: 10px;
            }
        """)
        
        layout = QHBoxLayout(footer)
        
        # Dust cost
        dust_cost = self.deck_data.get("dust_cost", 0)
        self.dust_label = QLabel(f"💎 Dust Cost: {dust_cost:,}")
        self.dust_label.setStyleSheet("""
            QLabel {
                color: rgba(255, 230, 0, 255);
                font-family: 'Consolas', 'Courier New', monospace;
                font-size: 13px;
                font-weight: bold;
                background-color: transparent;
                border: none;
            }
        """)
        
        layout.addWidget(self.dust_label)
        layout.addStretch()
        
        # Copy deck code button
        self.copy_button = QPushButton("COPY DECK CODE")
        self.copy_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.copy_button.setStyleSheet("""
            QPushButton {
                background-color: rgba(0, 240, 255, 255);
                color: rgba(8, 8, 14, 255);
                font-family: 'Consolas', 'Courier New', monospace;
                font-size: 12px;
                font-weight: bold;
                letter-spacing: 1px;
                border: 2px solid rgba(0, 240, 255, 255);
                border-radius: 0px;
                padding: 8px 20px;
            }
            QPushButton:hover {
                background-color: rgba(255, 0, 229, 255);
                border: 2px solid rgba(255, 0, 229, 255);
                color: #FFFFFF;
            }
            QPushButton:pressed {
                background-color: rgba(255, 230, 0, 255);
                border: 2px solid rgba(255, 230, 0, 255);
            }
        """)
        self.copy_button.clicked.connect(self.copy_deck_code)
        
        layout.addWidget(self.copy_button)
        
        return footer
        
    def load_deck_cards(self) -> None:
        """Parse deck code and load Card objects from database."""
        try:
            # For now, use deck_data directly (deck code parsing would be implemented separately)
            # Assuming deck_data contains a 'cards' list with card info
            cards_data = self.deck_data.get("cards", [])
            
            if not cards_data:
                logger.warning("No cards found in deck_data")
                self.show_error_message("No cards found in deck")
                return
            
            # Create Deck object
            self.deck = Deck(
                name=self.deck_data.get("name", "Unknown Deck"),
                deck_code=self.deck_data.get("deck_code", ""),
                class_name=self.deck_data.get("class_name", "Neutral"),
                win_rate=self.deck_data.get("win_rate"),
                play_rate=self.deck_data.get("play_rate"),
                archetype=self.deck_data.get("archetype"),
            )
            
            # Load cards (assuming cards_data is list of dicts with 'card' and 'quantity')
            for card_info in cards_data:
                card = Card.from_dict(card_info["card"])
                quantity = card_info["quantity"]
                self.deck.cards.append((card, quantity))
            
            # Update dust cost
            if self.deck:
                dust_cost = self.deck.dust_cost()
                self.dust_label.setText(f"💎 Dust Cost: {dust_cost:,}")
            
            # Create card grid
            self.create_card_grid()
            
            # Create mana curve
            self.create_mana_curve()
            
            # Render markdown explanation
            self.render_explanation()
            
        except Exception as e:
            logger.error(f"Failed to load deck cards: {e}")
            self.show_error_message(f"Error loading deck: {str(e)}")
            
    def create_card_grid(self) -> None:
        """Create 5-column grid of CardWidgets."""
        if not self.deck:
            return
        if not self.deck.cards:
            return
        
        # Clear existing widgets
        for widget in self.card_widgets:
            widget.deleteLater()
        self.card_widgets.clear()
        
        # Sort cards by mana cost, then name
        sorted_cards = sorted(self.deck.cards, key=lambda x: (x[0].cost, x[0].name))
        
        # Create card widgets in 5-column grid
        row = 0
        col = 0
        for card, quantity in sorted_cards:
            # Get image path from image service
            image_path = self.image_service.get_card_image_path(card.id)
            
            # Create card widget
            card_widget = CardWidget(card, quantity, image_path, self)
            card_widget.clicked.connect(self.on_card_clicked)
            
            # Add to grid
            self.card_grid_layout.addWidget(card_widget, row, col)
            self.card_widgets.append(card_widget)
            
            # Update position
            col += 1
            if col >= 5:
                col = 0
                row += 1
        
        logger.info(f"Created grid with {len(self.card_widgets)} cards")
        
    def create_mana_curve(self) -> None:
        """Generate bar chart of mana costs."""
        if not self.deck or not self.deck.cards:
            return
        
        # Calculate mana distribution
        mana_distribution = {}
        for card, quantity in self.deck.cards:
            cost = min(card.cost, 7)  # Cap at 7+ for display
            mana_distribution[cost] = mana_distribution.get(cost, 0) + quantity
        
        # Create mana curve widget
        mana_curve = ManaCurveWidget(mana_distribution, self)
        
        # Replace placeholder
        old_widget = self.mana_curve_widget
        layout = old_widget.parent().layout()
        layout.replaceWidget(old_widget, mana_curve)
        old_widget.deleteLater()
        self.mana_curve_widget = mana_curve
        
    def copy_deck_code(self) -> None:
        """Copy deck code to clipboard with visual feedback."""
        if not self.deck or not self.deck.deck_code:
            logger.warning("No deck code to copy")
            return
        
        try:
            # Copy to clipboard
            clipboard = QApplication.clipboard()
            clipboard.setText(self.deck.deck_code)
            
            # Visual feedback
            original_text = self.copy_button.text()
            self.copy_button.setText("✓ COPIED!")
            self.copy_button.setStyleSheet("""
                QPushButton {
                    background-color: rgba(0, 255, 100, 255);
                    color: rgba(8, 8, 14, 255);
                    font-family: 'Consolas', 'Courier New', monospace;
                    font-size: 12px;
                    font-weight: bold;
                    letter-spacing: 1px;
                    border: 2px solid rgba(0, 255, 100, 255);
                    border-radius: 0px;
                    padding: 8px 20px;
                }
            """)
            
            # Reset after 2 seconds
            QTimer.singleShot(2000, lambda: self.reset_copy_button(original_text))
            
            logger.info("Deck code copied to clipboard")
            
        except Exception as e:
            logger.error(f"Failed to copy deck code: {e}")
            
    def reset_copy_button(self, original_text: str) -> None:
        """Reset copy button to original state."""
        self.copy_button.setText(original_text)
        self.copy_button.setStyleSheet("""
            QPushButton {
                background-color: rgba(0, 240, 255, 255);
                color: rgba(8, 8, 14, 255);
                font-family: 'Consolas', 'Courier New', monospace;
                font-size: 12px;
                font-weight: bold;
                letter-spacing: 1px;
                border: 2px solid rgba(0, 240, 255, 255);
                border-radius: 0px;
                padding: 8px 20px;
            }
            QPushButton:hover {
                background-color: rgba(255, 0, 229, 255);
                border: 2px solid rgba(255, 0, 229, 255);
                color: #FFFFFF;
            }
            QPushButton:pressed {
                background-color: rgba(255, 230, 0, 255);
                border: 2px solid rgba(255, 230, 0, 255);
            }
        """)
        
    def render_explanation(self) -> None:
        """Render markdown explanation for the deck recommendation."""
        try:
            formatter = RecommendationFormatter()
            markdown_text = formatter.format_recommendation(self.deck_data)
            
            try:
                self.explanation_text.setMarkdown(markdown_text)
                logger.info("Markdown rendered successfully with setMarkdown()")
            except (AttributeError, Exception) as e:
                logger.warning(f"setMarkdown() failed: {e}, falling back to setPlainText()")
                self.explanation_text.setPlainText(markdown_text)
                
        except Exception as e:
            logger.error(f"Failed to render explanation: {e}")
            self.explanation_text.setPlainText("Unable to load recommendation details.")
        
    def update_deck(self, new_deck_data: Dict[str, Any]) -> None:
        """
        Update display with new deck data.
        
        Args:
            new_deck_data: New deck analysis data
        """
        self.deck_data = new_deck_data
        self.load_deck_cards()
        
    def on_card_clicked(self, card: Card) -> None:
        """Handle card click event."""
        logger.info(f"Card clicked: {card.name}")
        # Could emit signal or show detailed card info dialog
        
    def show_error_message(self, message: str) -> None:
        """Display error message in card grid area."""
        error_label = QLabel(f"⚠ {message}")
        error_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        error_label.setStyleSheet("""
            QLabel {
                color: rgba(255, 100, 100, 255);
                font-family: 'Consolas', 'Courier New', monospace;
                font-size: 14px;
                font-weight: bold;
                background-color: rgba(30, 30, 45, 200);
                border: 2px solid rgba(255, 50, 50, 0.6);
                border-radius: 0px;
                padding: 20px;
            }
        """)
        self.card_grid_layout.addWidget(error_label, 0, 0, 1, 5)


# ============================================================================
# RECOMMENDATION PANEL WIDGETS
# ============================================================================


class CircularProgressWidget(QWidget):
    """
    Animated circular progress indicator for collection coverage.
    
    Features:
    - Smooth arc rendering with gradient
    - Animated progress (0% → target over 500ms)
    - Center percentage text
    - Glowing effect on high coverage
    """
    
    def __init__(self, percentage: float = 0.0, parent: Optional[QWidget] = None):
        """
        Initialize CircularProgressWidget.
        
        Args:
            percentage: Coverage percentage (0.0 to 1.0)
            parent: Parent widget
        """
        super().__init__(parent)
        self._percentage = 0.0
        self._target_percentage = max(0.0, min(1.0, percentage))
        
        self.setFixedSize(70, 70)
        
        # Animation for smooth progress reveal
        self._animation = QPropertyAnimation(self, b"percentage")
        self._animation.setDuration(500)
        self._animation.setEasingCurve(QEasingCurve.Type.OutCubic)
        
    def get_percentage(self) -> float:
        """Get current percentage (for animation)."""
        return self._percentage
        
    def set_percentage(self, value: float) -> None:
        """Set current percentage and trigger repaint."""
        self._percentage = max(0.0, min(1.0, value))
        self.update()
        
    percentage = property(get_percentage, set_percentage)
    
    def start_animation(self) -> None:
        """Animate from 0% to target percentage."""
        self._animation.setStartValue(0.0)
        self._animation.setEndValue(self._target_percentage)
        self._animation.start()
        
    def paintEvent(self, event) -> None:
        """Custom paint event to draw circular progress arc."""
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        
        # Center and radius
        center_x = self.width() // 2
        center_y = self.height() // 2
        radius = 28
        
        # Background arc (full circle, gray)
        painter.setPen(QPen(QColor(40, 40, 55), 6, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        painter.drawArc(
            center_x - radius, center_y - radius,
            radius * 2, radius * 2,
            90 * 16,  # Start at top (90 degrees)
            -360 * 16  # Full circle
        )
        
        # Progress arc (colored based on percentage)
        if self._percentage > 0:
            # Color gradient: red → yellow → green
            if self._percentage < 0.5:
                # Red to yellow
                color = QColor(255, int(self._percentage * 2 * 255), 0)
            else:
                # Yellow to green
                color = QColor(int((1 - self._percentage) * 2 * 255), 255, 0)
            
            # Add glow for high coverage
            if self._percentage >= 0.8:
                painter.setPen(QPen(QColor(0, 255, 100, 100), 12, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
                painter.drawArc(
                    center_x - radius, center_y - radius,
                    radius * 2, radius * 2,
                    90 * 16,
                    int(-360 * 16 * self._percentage)
                )
            
            # Main arc
            painter.setPen(QPen(color, 6, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
            painter.drawArc(
                center_x - radius, center_y - radius,
                radius * 2, radius * 2,
                90 * 16,  # Start at top
                int(-360 * 16 * self._percentage)  # Sweep clockwise
            )
        
        # Center text (percentage)
        painter.setPen(QPen(QColor(255, 255, 255), 1))
        painter.setFont(QFont("Consolas", 13, QFont.Weight.Bold))
        text = f"{int(self._percentage * 100)}%"
        painter.drawText(
            QRect(0, 0, self.width(), self.height()),
            Qt.AlignmentFlag.AlignCenter,
            text
        )


class RankBadgeWidget(QWidget):
    """
    Metallic rank badge with gradient (gold/silver/bronze).
    
    Features:
    - Hexagonal shape with metallic gradient
    - Rank number (#1, #2, #3)
    - Subtle glow effect
    """
    
    def __init__(self, rank: int, parent: Optional[QWidget] = None):
        """
        Initialize RankBadgeWidget.
        
        Args:
            rank: Rank number (1, 2, or 3)
            parent: Parent widget
        """
        super().__init__(parent)
        self.rank = rank
        self.setFixedSize(50, 50)
        
    def paintEvent(self, event) -> None:
        """Custom paint event to draw metallic badge."""
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        
        # Define colors based on rank
        if self.rank == 1:
            # Gold gradient
            color1 = QColor(255, 215, 0)  # Gold
            color2 = QColor(255, 185, 0)  # Darker gold
            glow_color = QColor(255, 215, 0, 100)
        elif self.rank == 2:
            # Silver gradient
            color1 = QColor(220, 220, 220)  # Silver
            color2 = QColor(180, 180, 180)  # Darker silver
            glow_color = QColor(220, 220, 220, 100)
        else:
            # Bronze gradient
            color1 = QColor(205, 127, 50)  # Bronze
            color2 = QColor(180, 100, 40)  # Darker bronze
            glow_color = QColor(205, 127, 50, 100)
        
        center_x = self.width() // 2
        center_y = self.height() // 2
        
        # Glow effect (outer circle)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QBrush(glow_color))
        painter.drawEllipse(center_x - 24, center_y - 24, 48, 48)
        
        # Main circle with radial gradient
        gradient = QRadialGradient(center_x, center_y - 5, 20)
        gradient.setColorAt(0, color1)
        gradient.setColorAt(1, color2)
        
        painter.setBrush(QBrush(gradient))
        painter.setPen(QPen(color2, 2))
        painter.drawEllipse(center_x - 20, center_y - 20, 40, 40)
        
        # Rank number
        painter.setPen(QPen(QColor(20, 20, 30), 1))
        painter.setFont(QFont("Consolas", 16, QFont.Weight.Bold))
        painter.drawText(
            QRect(0, 0, self.width(), self.height()),
            Qt.AlignmentFlag.AlignCenter,
            f"#{self.rank}"
        )


class MissingCardsWidget(QWidget):
    """
    Scrollable list of missing cards with dust costs and crafting priority.
    
    Features:
    - Compact card list with rarity badges
    - Dust cost per card (colored by rarity)
    - Total dust cost at bottom
    - Crafting priority stars (⭐⭐⭐)
    """
    
    def __init__(self, missing_cards: list[Dict[str, Any]], parent: Optional[QWidget] = None):
        """
        Initialize MissingCardsWidget.
        
        Args:
            missing_cards: List of missing card dicts from DeckAnalyzer
            parent: Parent widget
        """
        super().__init__(parent)
        self.missing_cards = missing_cards
        self.setup_ui()
        
    def setup_ui(self) -> None:
        """Create scrollable missing cards list."""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        
        # Header
        header = QLabel(f"Missing Cards ({len(self.missing_cards)})")
        header.setStyleSheet("""
            QLabel {
                color: rgba(255, 0, 229, 255);
                font-family: 'Consolas', 'Courier New', monospace;
                font-size: 11px;
                font-weight: bold;
                letter-spacing: 1px;
                padding: 8px;
                background-color: rgba(30, 30, 45, 200);
                border-bottom: 2px solid rgba(255, 0, 229, 0.4);
            }
        """)
        layout.addWidget(header)
        
        # Scrollable card list
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll_area.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        scroll_area.setMaximumHeight(200)
        scroll_area.setStyleSheet("""
            QScrollArea {
                background-color: rgba(18, 18, 28, 245);
                border: none;
            }
        """)
        
        card_list_widget = QWidget()
        card_list_layout = QVBoxLayout(card_list_widget)
        card_list_layout.setContentsMargins(8, 4, 8, 4)
        card_list_layout.setSpacing(4)
        
        total_dust = 0
        
        # Add each missing card
        for card_info in self.missing_cards:
            card = card_info.get("card")
            quantity = card_info.get("quantity_needed", 1)
            rarity = card_info.get("rarity", "Common")
            dust_cost = card_info.get("dust_cost", 0)
            
            total_dust += dust_cost
            
            # Card row
            card_row = QWidget()
            card_row_layout = QHBoxLayout(card_row)
            card_row_layout.setContentsMargins(4, 4, 4, 4)
            card_row_layout.setSpacing(8)
            
            # Card name
            card_name = QLabel(card.name if card else "Unknown")
            card_name.setStyleSheet("""
                QLabel {
                    color: rgba(255, 255, 255, 255);
                    font-family: 'Consolas', 'Courier New', monospace;
                    font-size: 10px;
                    font-weight: bold;
                }
            """)
            card_row_layout.addWidget(card_name, 1)
            
            # Quantity badge
            qty_label = QLabel(f"×{quantity}")
            qty_label.setFixedWidth(30)
            qty_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            qty_label.setStyleSheet("""
                QLabel {
                    color: rgba(184, 184, 208, 255);
                    font-family: 'Consolas', 'Courier New', monospace;
                    font-size: 10px;
                }
            """)
            card_row_layout.addWidget(qty_label)
            
            # Rarity badge
            rarity_color = self._get_rarity_color(rarity)
            rarity_label = QLabel(rarity)
            rarity_label.setFixedWidth(70)
            rarity_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            rarity_label.setStyleSheet(f"""
                QLabel {{
                    color: {rarity_color};
                    font-family: 'Consolas', 'Courier New', monospace;
                    font-size: 9px;
                    font-weight: bold;
                    background-color: rgba(30, 30, 45, 150);
                    border: 1px solid {rarity_color};
                    padding: 2px;
                }}
            """)
            card_row_layout.addWidget(rarity_label)
            
            # Dust cost
            dust_label = QLabel(f"{dust_cost}💎")
            dust_label.setFixedWidth(60)
            dust_label.setAlignment(Qt.AlignmentFlag.AlignRight)
            dust_label.setStyleSheet(f"""
                QLabel {{
                    color: {rarity_color};
                    font-family: 'Consolas', 'Courier New', monospace;
                    font-size: 10px;
                    font-weight: bold;
                }}
            """)
            card_row_layout.addWidget(dust_label)
            
            card_list_layout.addWidget(card_row)
        
        card_list_layout.addStretch()
        scroll_area.setWidget(card_list_widget)
        layout.addWidget(scroll_area)
        
        # Total dust footer
        footer = QWidget()
        footer.setStyleSheet("""
            QWidget {
                background-color: rgba(30, 30, 45, 200);
                border-top: 2px solid rgba(255, 230, 0, 0.6);
            }
        """)
        footer_layout = QHBoxLayout(footer)
        footer_layout.setContentsMargins(8, 6, 8, 6)
        
        total_label = QLabel("Total Crafting Cost:")
        total_label.setStyleSheet("""
            QLabel {
                color: rgba(184, 184, 208, 255);
                font-family: 'Consolas', 'Courier New', monospace;
                font-size: 10px;
                font-weight: bold;
            }
        """)
        footer_layout.addWidget(total_label)
        
        total_dust_label = QLabel(f"{total_dust:,}💎")
        total_dust_label.setStyleSheet("""
            QLabel {
                color: rgba(255, 230, 0, 255);
                font-family: 'Consolas', 'Courier New', monospace;
                font-size: 11px;
                font-weight: bold;
            }
        """)
        footer_layout.addWidget(total_dust_label)
        
        layout.addWidget(footer)
        
    def _get_rarity_color(self, rarity: str) -> str:
        """Get color for rarity badge."""
        rarity_colors = {
            "Common": "rgba(200, 200, 200, 255)",
            "Rare": "rgba(0, 150, 255, 255)",
            "Epic": "rgba(200, 100, 255, 255)",
            "Legendary": "rgba(255, 150, 0, 255)",
        }
        return rarity_colors.get(rarity, "rgba(200, 200, 200, 255)")


class DeckRecommendationCard(QWidget):
    """
    Compact recommendation card showing deck overview.
    
    Features:
    - Rank badge (gold/silver/bronze)
    - Deck name and class
    - Win rate progress bar
    - Circular coverage indicator
    - Missing cards count
    - Dust cost badge
    - "View Details" button
    - Hover glow effect
    """
    
    clicked = pyqtSignal()
    view_details = pyqtSignal(dict)
    
    def __init__(self, recommendation: Dict[str, Any], rank: int, parent: Optional[QWidget] = None):
        """
        Initialize DeckRecommendationCard.
        
        Args:
            recommendation: Recommendation dict from DeckAnalyzer
            rank: Rank position (1, 2, or 3)
            parent: Parent widget
        """
        super().__init__(parent)
        self.recommendation = recommendation
        self.rank = rank
        self.is_hovered = False
        
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setMinimumHeight(140)
        self.setup_ui()
        
    def setup_ui(self) -> None:
        """Create compact card layout."""
        # Main container with gradient background
        self.setStyleSheet("""
            DeckRecommendationCard {
                background: qlineargradient(
                    x1:0, y1:0, x2:1, y2:1,
                    stop:0 rgba(25, 25, 35, 245),
                    stop:1 rgba(30, 30, 40, 245)
                );
                border: 1px solid rgba(0, 240, 255, 0.3);
                border-radius: 4px;
            }
        """)
        
        main_layout = QHBoxLayout(self)
        main_layout.setContentsMargins(10, 10, 10, 10)
        main_layout.setSpacing(10)
        
        # 1. Rank Badge (Left)
        self.rank_badge = RankBadgeWidget(self.rank, self)
        main_layout.addWidget(self.rank_badge)
        
        # 2. Deck Info (Center - Expanded)
        info_layout = QVBoxLayout()
        info_layout.setSpacing(4)
        info_layout.setContentsMargins(0, 0, 0, 0)
        
        # Deck Name
        deck_name = self.recommendation.get("deck_name", "Unknown Deck")
        name_label = QLabel(deck_name)
        name_label.setWordWrap(True)
        name_label.setStyleSheet("""
            color: #00f0ff;
            font-family: 'Consolas', sans-serif;
            font-size: 14px;
            font-weight: bold;
        """)
        info_layout.addWidget(name_label)
        
        # Details Row (Class | Dust | Missing)
        details_layout = QHBoxLayout()
        details_layout.setSpacing(10)
        
        # Class
        deck_class = self.recommendation.get("class", "Neutral")
        class_label = QLabel(deck_class)
        class_label.setStyleSheet("color: #cccccc; font-size: 11px;")
        details_layout.addWidget(class_label)
        
        # Dust
        dust = self.recommendation.get("total_dust_cost", 0)
        dust_label = QLabel(f"{dust:,} 가루")
        dust_label.setStyleSheet("color: #00aaff; font-size: 11px;")
        details_layout.addWidget(dust_label)
        
        # Missing
        missing = len(self.recommendation.get("missing_cards", []))
        missing_label = QLabel(f"{missing}장 부족")
        missing_label.setStyleSheet("color: #ff5555; font-size: 11px;")
        details_layout.addWidget(missing_label)
        
        details_layout.addStretch()
        info_layout.addLayout(details_layout)
        
        main_layout.addLayout(info_layout, 1) # Give all space to info
        
        # 3. Action Button (Right)
        view_btn = QPushButton("상세")
        view_btn.setFixedSize(50, 30)
        view_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        view_btn.setStyleSheet("""
            QPushButton {
                background-color: rgba(0, 240, 255, 0.2);
                border: 1px solid rgba(0, 240, 255, 0.5);
                color: #00f0ff;
                border-radius: 4px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: rgba(0, 240, 255, 0.4);
                color: white;
            }
        """)
        view_btn.clicked.connect(lambda: self.view_details.emit(self.recommendation))
        main_layout.addWidget(view_btn)
        
        # Add glow effect
        self.glow_effect = QGraphicsDropShadowEffect(self)
        self.glow_effect.setBlurRadius(0)
        self.glow_effect.setColor(QColor(0, 240, 255, 100))
        self.glow_effect.setOffset(0, 0)
        self.setGraphicsEffect(self.glow_effect)
        
    def enterEvent(self, event) -> None:
        """Handle mouse enter - activate glow."""
        self.is_hovered = True
        
        # Animate glow
        self.glow_animation = QPropertyAnimation(self.glow_effect, b"blurRadius")
        self.glow_animation.setDuration(200)
        self.glow_animation.setStartValue(0)
        self.glow_animation.setEndValue(20)
        self.glow_animation.start()
        
        # Update border
        self.setStyleSheet("""
            DeckRecommendationCard {
                background: qlineargradient(
                    x1:0, y1:0, x2:1, y2:1,
                    stop:0 rgba(18, 18, 28, 245),
                    stop:1 rgba(25, 25, 38, 245)
                );
                border: 3px solid rgba(0, 240, 255, 1.0);
                border-radius: 0px;
            }
        """)
        
        super().enterEvent(event)
        
    def leaveEvent(self, event) -> None:
        """Handle mouse leave - deactivate glow."""
        self.is_hovered = False
        
        # Animate glow out
        self.glow_animation = QPropertyAnimation(self.glow_effect, b"blurRadius")
        self.glow_animation.setDuration(200)
        self.glow_animation.setStartValue(20)
        self.glow_animation.setEndValue(0)
        self.glow_animation.start()
        
        # Reset border
        self.setStyleSheet("""
            DeckRecommendationCard {
                background: qlineargradient(
                    x1:0, y1:0, x2:1, y2:1,
                    stop:0 rgba(18, 18, 28, 245),
                    stop:1 rgba(25, 25, 38, 245)
                );
                border: 2px solid rgba(0, 240, 255, 0.4);
                border-radius: 0px;
            }
        """)
        
        super().leaveEvent(event)
        
    def mousePressEvent(self, event) -> None:
        """Handle click."""
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit()
        super().mousePressEvent(event)


class RecommendationPanel(QWidget):
    """
    Main recommendation panel displaying top 3 recommended decks.
    
    Features:
    - Header with title and refresh button
    - 3 stacked DeckRecommendationCards
    - Collapsible deck details panel
    - Filter controls (class, max missing, format)
    - Loading states and error handling
    """
    
    deck_selected = pyqtSignal(dict)
    refresh_requested = pyqtSignal()
    history_requested = pyqtSignal()
    
    def __init__(
        self,
        deck_analyzer,
        database,
        image_service,
        parent: Optional[QWidget] = None,
    ):
        """
        Initialize RecommendationPanel.
        
        Args:
            deck_analyzer: DeckAnalyzer instance
            database: Database instance
            image_service: ImageService instance
            parent: Parent widget
        """
        super().__init__(parent)
        self.deck_analyzer = deck_analyzer
        self.database = database
        self.image_service = image_service
        
        self.recommendations = []
        self.recommendation_cards = []
        self.is_loading = False
        
        self.setup_ui()
        
    def setup_ui(self) -> None:
        """Create main panel layout."""
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)
        
        # === HEADER ===
        header = self.create_header()
        main_layout.addWidget(header)
        
        # === RECOMMENDATIONS CONTAINER ===
        self.recommendations_scroll = QScrollArea()
        self.recommendations_scroll.setWidgetResizable(True)
        self.recommendations_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.recommendations_scroll.setStyleSheet("""
            QScrollArea {
                background-color: rgba(12, 12, 18, 235);
                border: none;
            }
        """)
        
        self.recommendations_container = QWidget()
        self.recommendations_layout = QVBoxLayout(self.recommendations_container)
        self.recommendations_layout.setContentsMargins(12, 12, 12, 12)
        self.recommendations_layout.setSpacing(12)
        
        # Placeholder message
        self.placeholder_label = QLabel("'새로고침'을 클릭하여 추천 덱을 불러오세요")
        self.placeholder_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.placeholder_label.setStyleSheet("""
            QLabel {
                color: rgba(184, 184, 208, 255);
                font-family: 'Consolas', 'Courier New', monospace;
                font-size: 12px;
                padding: 40px;
            }
        """)
        self.recommendations_layout.addWidget(self.placeholder_label)
        self.recommendations_layout.addStretch()
        
        self.recommendations_scroll.setWidget(self.recommendations_container)
        main_layout.addWidget(self.recommendations_scroll, 1)
        
        # === FILTER CONTROLS ===
        filters = self.create_filters()
        main_layout.addWidget(filters)
        
    def create_header(self) -> QWidget:
        """Create header with title and refresh button."""
        header = QFrame()
        header.setStyleSheet("""
            QFrame {
                background: qlineargradient(
                    x1:0, y1:0, x2:1, y2:0,
                    stop:0 rgba(8, 8, 14, 255),
                    stop:0.5 rgba(18, 8, 24, 255),
                    stop:1 rgba(8, 8, 14, 255)
                );
                border-bottom: 2px solid rgba(0, 240, 255, 0.6);
                padding: 12px;
            }
        """)
        
        layout = QHBoxLayout(header)
        
        # Title
        title = QLabel("⭐ 추천 덱")
        title.setStyleSheet("""
            QLabel {
                color: rgba(0, 240, 255, 255);
                font-family: 'Consolas', 'Courier New', monospace;
                font-size: 14px;
                font-weight: bold;
                letter-spacing: 2px;
            }
        """)
        layout.addWidget(title)
        layout.addStretch()
        
        # History button
        history_btn = QPushButton("📜 기록")
        history_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        history_btn.setStyleSheet("""
            QPushButton {
                background-color: rgba(60, 60, 80, 255);
                color: #FFFFFF;
                font-family: 'Consolas', 'Courier New', monospace;
                font-size: 11px;
                font-weight: bold;
                border: 1px solid rgba(100, 100, 120, 255);
                padding: 6px 12px;
                margin-right: 8px;
            }
            QPushButton:hover {
                background-color: rgba(80, 80, 100, 255);
                border: 1px solid rgba(255, 255, 255, 0.5);
            }
        """)
        history_btn.clicked.connect(self.history_requested.emit)
        layout.addWidget(history_btn)
        
        # Refresh button
        self.refresh_button = QPushButton("↻ 새로고침")
        self.refresh_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.refresh_button.setStyleSheet("""
            QPushButton {
                background-color: rgba(0, 240, 255, 255);
                color: rgba(8, 8, 14, 255);
                font-family: 'Consolas', 'Courier New', monospace;
                font-size: 11px;
                font-weight: bold;
                letter-spacing: 1px;
                border: 2px solid rgba(0, 240, 255, 255);
                border-radius: 0px;
                padding: 6px 16px;
            }
            QPushButton:hover {
                background-color: rgba(255, 0, 229, 255);
                border: 2px solid rgba(255, 0, 229, 255);
                color: #FFFFFF;
            }
            QPushButton:pressed {
                background-color: rgba(255, 230, 0, 255);
                border: 2px solid rgba(255, 230, 0, 255);
            }
        """)
        self.refresh_button.clicked.connect(self.refresh_recommendations)
        layout.addWidget(self.refresh_button)
        
        return header
        
    def create_filters(self) -> QWidget:
        """Create filter controls footer."""
        footer = QFrame()
        footer.setStyleSheet("""
            QFrame {
                background: qlineargradient(
                    x1:0, y1:0, x2:1, y2:0,
                    stop:0 rgba(15, 15, 22, 255),
                    stop:1 rgba(18, 18, 28, 255)
                );
                border-top: 2px solid rgba(255, 0, 229, 0.4);
                padding: 10px;
            }
        """)
        
        layout = QHBoxLayout(footer)
        layout.setSpacing(12)
        
        # Class filter
        class_label = QLabel("직업:")
        class_label.setStyleSheet("""
            QLabel {
                color: rgba(184, 184, 208, 255);
                font-family: 'Consolas', 'Courier New', monospace;
                font-size: 10px;
            }
        """)
        layout.addWidget(class_label)
        
        self.class_combo = QComboBox()
        self.class_combo.addItems([
            "전체", "악마사냥꾼", "드루이드", "사냥꾼", "마법사",
            "성기사", "사제", "도적", "주술사", "흑마법사", "전사"
        ])
        self.class_combo.setStyleSheet("""
            QComboBox {
                background-color: rgba(30, 30, 45, 200);
                color: rgba(255, 255, 255, 255);
                font-family: 'Consolas', 'Courier New', monospace;
                font-size: 10px;
                border: 2px solid rgba(0, 240, 255, 0.4);
                padding: 4px 8px;
            }
            QComboBox::drop-down {
                border: none;
            }
            QComboBox QAbstractItemView {
                background-color: rgba(30, 30, 45, 255);
                color: rgba(255, 255, 255, 255);
                selection-background-color: rgba(0, 240, 255, 255);
                selection-color: rgba(8, 8, 14, 255);
            }
        """)
        layout.addWidget(self.class_combo)
        
        # Max missing cards slider
        missing_label = QLabel("최대 부족:")
        missing_label.setStyleSheet("""
            QLabel {
                color: rgba(184, 184, 208, 255);
                font-family: 'Consolas', 'Courier New', monospace;
                font-size: 10px;
            }
        """)
        layout.addWidget(missing_label)
        
        self.missing_slider = QSlider(Qt.Orientation.Horizontal)
        self.missing_slider.setMinimum(0)
        self.missing_slider.setMaximum(10)
        self.missing_slider.setValue(5)
        self.missing_slider.setFixedWidth(100)
        self.missing_slider.setStyleSheet("""
            QSlider::groove:horizontal {
                background: rgba(40, 40, 55, 255);
                height: 6px;
            }
            QSlider::handle:horizontal {
                background: rgba(0, 240, 255, 255);
                width: 14px;
                margin: -4px 0;
            }
        """)
        layout.addWidget(self.missing_slider)
        
        self.missing_value_label = QLabel("5")
        self.missing_value_label.setFixedWidth(20)
        self.missing_value_label.setStyleSheet("""
            QLabel {
                color: rgba(0, 240, 255, 255);
                font-family: 'Consolas', 'Courier New', monospace;
                font-size: 10px;
                font-weight: bold;
            }
        """)
        self.missing_slider.valueChanged.connect(
            lambda v: self.missing_value_label.setText(str(v))
        )
        layout.addWidget(self.missing_value_label)
        
        layout.addStretch()
        
        # Apply filters button
        apply_button = QPushButton("적용")
        apply_button.setCursor(Qt.CursorShape.PointingHandCursor)
        apply_button.setStyleSheet("""
            QPushButton {
                background-color: rgba(255, 0, 229, 255);
                color: #FFFFFF;
                font-family: 'Consolas', 'Courier New', monospace;
                font-size: 10px;
                font-weight: bold;
                letter-spacing: 1px;
                border: 2px solid rgba(255, 0, 229, 255);
                border-radius: 0px;
                padding: 6px 16px;
            }
            QPushButton:hover {
                background-color: rgba(255, 230, 0, 255);
                border: 2px solid rgba(255, 230, 0, 255);
                color: rgba(8, 8, 14, 255);
            }
        """)
        apply_button.clicked.connect(self.apply_filters)
        layout.addWidget(apply_button)
        
        return footer
        
    def load_recommendations(self, meta_decks: list[Dict[str, Any]]) -> None:
        """
        Fetch and display top 3 recommendations.
        
        Args:
            meta_decks: List of meta deck dicts from scraper
        """
        if self.is_loading:
            return
            
        self.is_loading = True
        self.show_loading_state()
        
        try:
            # Get filters
            class_filter = self.class_combo.currentText()
            if class_filter == "전체":
                class_filter = None
            elif class_filter:
                # Map Korean class names to English for backend
                class_map = {
                    "악마사냥꾼": "Demon Hunter",
                    "드루이드": "Druid",
                    "사냥꾼": "Hunter",
                    "마법사": "Mage",
                    "성기사": "Paladin",
                    "사제": "Priest",
                    "도적": "Rogue",
                    "주술사": "Shaman",
                    "흑마법사": "Warlock",
                    "전사": "Warrior"
                }
                class_filter = class_map.get(class_filter, class_filter)
            max_missing = self.missing_slider.value()
            
            # Get recommendations from analyzer
            self.recommendations = self.deck_analyzer.get_recommendations(
                meta_decks=meta_decks,
                class_filter=class_filter,
                limit=3,
                max_missing_cards=max_missing,
            )
            
            # Display recommendations
            self.display_recommendations()
            
        except Exception as e:
            logger.error(f"Failed to load recommendations: {e}")
            self.show_error_state(str(e))
        finally:
            self.is_loading = False
            
    def display_recommendations(self) -> None:
        """Display recommendation cards."""
        # Clear existing cards
        for card in self.recommendation_cards:
            card.deleteLater()
        self.recommendation_cards.clear()
        
        # Remove placeholder
        if self.placeholder_label:
            self.placeholder_label.deleteLater()
            self.placeholder_label = None
        
        # Clear layout
        while self.recommendations_layout.count():
            item = self.recommendations_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        
        if not self.recommendations:
            # Show "no results" message
            no_results = QLabel("구성 가능한 덱을 찾을 수 없습니다.\n필터를 조정해보세요.")
            no_results.setAlignment(Qt.AlignmentFlag.AlignCenter)
            no_results.setStyleSheet("""
                QLabel {
                    color: rgba(255, 150, 0, 255);
                    font-family: 'Consolas', 'Courier New', monospace;
                    font-size: 12px;
                    padding: 40px;
                }
            """)
            self.recommendations_layout.addWidget(no_results)
            self.recommendations_layout.addStretch()
            return
        
        # Create recommendation cards
        for i, rec in enumerate(self.recommendations[:3], start=1):
            card = DeckRecommendationCard(rec, i, self)
            card.view_details.connect(self.show_deck_details)
            self.recommendation_cards.append(card)
            self.recommendations_layout.addWidget(card)
        
        self.recommendations_layout.addStretch()
        
        logger.info(f"Displayed {len(self.recommendation_cards)} recommendation cards")
        
    def show_deck_details(self, recommendation: Dict[str, Any]) -> None:
        logger.info(f"Showing details for: {recommendation.get('deck_name')}")
        
        from PyQt6.QtWidgets import QDialog
        from services.recommendation_formatter import RecommendationFormatter
        
        dialog = QDialog(self)
        dialog.setWindowTitle("AI 분석 보고서")
        dialog.setMinimumSize(700, 800)
        dialog.setWindowFlags(Qt.WindowType.Dialog)
        dialog.setStyleSheet("""
            QDialog {
                background-color: #12121c;
                color: white;
            }
        """)
        
        layout = QVBoxLayout(dialog)
        layout.setContentsMargins(0, 0, 0, 10)
        
        report_browser = QTextBrowser()
        report_browser.setOpenExternalLinks(False)
        report_browser.setStyleSheet("""
            QTextBrowser {
                background-color: #1a1a28;
                color: #e8e8f0;
                font-family: 'Consolas', 'Malgun Gothic', monospace;
                font-size: 12px;
                border: none;
                padding: 20px;
            }
        """)
        
        formatter = RecommendationFormatter()
        markdown_report = formatter.format_recommendation(recommendation)
        
        try:
            report_browser.setMarkdown(markdown_report)
        except Exception:
            report_browser.setPlainText(markdown_report)
        
        layout.addWidget(report_browser, 1)
        
        close_btn = QPushButton("닫기")
        close_btn.setStyleSheet("""
            QPushButton {
                background-color: #333340;
                color: white;
                padding: 12px 40px;
                border-radius: 4px;
                font-size: 14px;
                margin: 0 20px;
            }
            QPushButton:hover {
                background-color: #00f0ff;
                color: #000;
            }
        """)
        close_btn.clicked.connect(dialog.accept)
        layout.addWidget(close_btn, 0, Qt.AlignmentFlag.AlignCenter)
        
        dialog.exec()
        
        # Emit signal for compatibility (though we handled it here)
        self.deck_selected.emit(recommendation)
        
    def refresh_recommendations(self) -> None:
        """Reload recommendations by emitting refresh_requested signal."""
        logger.info("Refresh button clicked - emitting refresh_requested signal")
        self.show_loading_state()
        self.refresh_requested.emit()
        
    def apply_filters(self) -> None:
        """Apply filter changes and reload recommendations."""
        logger.info("Applying filters")
        # Parent widget should call load_recommendations() with current filters
        self.show_loading_state()
        
    def update_filters(self, class_filter: str, max_missing: int) -> None:
        """
        Update filter controls programmatically.
        
        Args:
            class_filter: Class name or "All"
            max_missing: Maximum missing cards
        """
        self.class_combo.setCurrentText(class_filter)
        self.missing_slider.setValue(max_missing)
        
    def show_loading_state(self) -> None:
        """Display loading spinner."""
        # Clear existing cards
        for card in self.recommendation_cards:
            card.deleteLater()
        self.recommendation_cards.clear()
        
        # Clear layout
        while self.recommendations_layout.count():
            item = self.recommendations_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        
        # Show loading message
        loading_label = QLabel("⟳ 추천 덱 불러오는 중...")
        loading_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        loading_label.setStyleSheet("""
            QLabel {
                color: rgba(0, 240, 255, 255);
                font-family: 'Consolas', 'Courier New', monospace;
                font-size: 12px;
                padding: 40px;
            }
        """)
        self.recommendations_layout.addWidget(loading_label)
        self.recommendations_layout.addStretch()
        
    def show_error_state(self, error_message: str) -> None:
        """Display error message with retry button."""
        # Clear layout
        while self.recommendations_layout.count():
            item = self.recommendations_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        
        # Error message
        error_label = QLabel(f"⚠ 추천 덱을 불러오지 못했습니다\n{error_message}")
        error_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        error_label.setStyleSheet("""
            QLabel {
                color: rgba(255, 100, 100, 255);
                font-family: 'Consolas', 'Courier New', monospace;
                font-size: 12px;
                padding: 20px;
            }
        """)
        self.recommendations_layout.addWidget(error_label)
        
        # Retry button
        retry_button = QPushButton("재시도")
        retry_button.setCursor(Qt.CursorShape.PointingHandCursor)
        retry_button.setFixedWidth(120)
        retry_button.setStyleSheet("""
            QPushButton {
                background-color: rgba(255, 0, 229, 255);
                color: #FFFFFF;
                font-family: 'Consolas', 'Courier New', monospace;
                font-size: 11px;
                font-weight: bold;
                border: 2px solid rgba(255, 0, 229, 255);
                padding: 8px;
            }
            QPushButton:hover {
                background-color: rgba(0, 240, 255, 255);
                border: 2px solid rgba(0, 240, 255, 255);
                color: rgba(8, 8, 14, 255);
            }
        """)
        retry_button.clicked.connect(self.refresh_recommendations)
        
        button_container = QWidget()
        button_layout = QHBoxLayout(button_container)
        button_layout.addStretch()
        button_layout.addWidget(retry_button)
        button_layout.addStretch()
        
        self.recommendations_layout.addWidget(button_container)
        self.recommendations_layout.addStretch()


class CapturedCardsPanel(QWidget):
    """
    Panel displaying captured cards from OCR scan results.
    
    Features:
    - Header with title and scan button
    - Scrollable card list
    - Card items showing: name, quantity badge (×1/×2), page number
    - Empty state when no cards
    - Emits card_selected and scan_requested signals
    """
    
    card_selected = pyqtSignal(dict)
    scan_start_requested = pyqtSignal()
    scan_stop_requested = pyqtSignal()
    scan_manual_requested = pyqtSignal()
    file_load_requested = pyqtSignal()
    analyze_requested = pyqtSignal(str)
    image_remove_requested = pyqtSignal(int)
    history_requested = pyqtSignal()
    
    def __init__(
        self,
        database,
        image_service,
        parent: Optional[QWidget] = None,
    ):
        """
        Initialize CapturedCardsPanel.
        
        Args:
            database: Database instance for card lookups
            image_service: ImageService instance for card images
            parent: Parent widget
        """
        super().__init__(parent)
        self.database = database
        self.image_service = image_service
        self.card_widgets = []
        self.capture_count = 0
        self.is_scanning = False
        
        self.setup_ui()
        
    def setup_ui(self) -> None:
        """Create main panel layout."""
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)
        
        # === HEADER ===
        header = self.create_header()
        main_layout.addWidget(header)
        
        # === CONTENT AREA (SCROLL + EMPTY STATE) ===
        content_widget = QWidget()
        content_layout = QVBoxLayout(content_widget)
        content_layout.setContentsMargins(0, 0, 0, 0)
        content_layout.setSpacing(0)
        
        # Empty state label
        self.empty_state_label = QLabel("캡처된 카드 없음")
        self.empty_state_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.empty_state_label.setStyleSheet("""
            QLabel {
                color: rgba(184, 184, 208, 255);
                font-family: 'Consolas', 'Courier New', monospace;
                font-size: 12px;
                padding: 40px;
                background-color: rgba(12, 12, 18, 235);
            }
        """)
        content_layout.addWidget(self.empty_state_label)
        
        # Scroll area for cards
        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.scroll_area.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.scroll_area.setStyleSheet("""
            QScrollArea {
                background-color: rgba(12, 12, 18, 235);
                border: none;
            }
        """)
        self.scroll_area.setVisible(False)
        
        # Card container
        self.card_container = QWidget()
        # Use Grid Layout for compact display (3 columns)
        self.card_layout = QGridLayout(self.card_container)
        self.card_layout.setContentsMargins(12, 12, 12, 12)
        self.card_layout.setSpacing(10)
        self.card_layout.setAlignment(Qt.AlignmentFlag.AlignTop)
        
        self.scroll_area.setWidget(self.card_container)
        content_layout.addWidget(self.scroll_area, 1)
        
        main_layout.addWidget(content_widget, 1)
        
        prompt_section = self.create_prompt_section()
        main_layout.addWidget(prompt_section)
        
        self.resize(400, 600)
        self.show()
        
    def create_header(self) -> QWidget:
        """Create header with title, scan toggle button, and analyze button."""
        header = QFrame()
        header.setStyleSheet("""
            QFrame {
                background: qlineargradient(
                    x1:0, y1:0, x2:1, y2:0,
                    stop:0 rgba(8, 8, 14, 255),
                    stop:0.5 rgba(18, 8, 24, 255),
                    stop:1 rgba(8, 8, 14, 255)
                );
                border-bottom: 2px solid rgba(0, 240, 255, 0.6);
                padding: 12px;
            }
        """)
        
        layout = QHBoxLayout(header)
        
        title = QLabel("📋 캡처된 카드")
        title.setStyleSheet("""
            QLabel {
                color: rgba(0, 240, 255, 255);
                font-family: 'Consolas', 'Courier New', monospace;
                font-size: 14px;
                font-weight: bold;
                letter-spacing: 2px;
            }
        """)
        layout.addWidget(title)
        
        self.capture_count_label = QLabel("0장")
        self.capture_count_label.setStyleSheet("""
            QLabel {
                color: rgba(255, 230, 0, 255);
                font-family: 'Consolas', 'Courier New', monospace;
                font-size: 12px;
                font-weight: bold;
                padding: 0 10px;
            }
        """)
        layout.addWidget(self.capture_count_label)
        
        layout.addStretch()
        
        # Manual capture button (small camera icon)
        manual_btn = QPushButton("📸")
        manual_btn.setToolTip("수동 캡처 (현재 화면 1장 저장)")
        manual_btn.setFixedSize(30, 30)
        manual_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        manual_btn.setStyleSheet("""
            QPushButton {
                background-color: rgba(60, 60, 80, 255);
                color: #FFFFFF;
                font-size: 16px;
                border: 1px solid rgba(100, 100, 120, 255);
                border-radius: 4px;
            }
            QPushButton:hover {
                background-color: rgba(80, 80, 100, 255);
                border: 1px solid rgba(255, 255, 255, 0.5);
            }
            QPushButton:pressed {
                background-color: rgba(100, 100, 120, 255);
            }
        """)
        manual_btn.clicked.connect(lambda: self.scan_manual_requested.emit())
        layout.addWidget(manual_btn)
        
        # File load button (folder icon)
        load_btn = QPushButton("📂")
        load_btn.setToolTip("이미지 파일 불러오기")
        load_btn.setFixedSize(30, 30)
        load_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        load_btn.setStyleSheet("""
            QPushButton {
                background-color: rgba(60, 60, 80, 255);
                color: #FFFFFF;
                font-size: 16px;
                border: 1px solid rgba(100, 100, 120, 255);
                border-radius: 4px;
            }
            QPushButton:hover {
                background-color: rgba(80, 80, 100, 255);
                border: 1px solid rgba(255, 255, 255, 0.5);
            }
            QPushButton:pressed {
                background-color: rgba(100, 100, 120, 255);
            }
        """)
        load_btn.clicked.connect(lambda: self.file_load_requested.emit())
        layout.addWidget(load_btn)
        
        self.scan_button = QPushButton("📷 자동 스캔 시작")
        self.scan_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.scan_button.setStyleSheet("""
            QPushButton {
                background-color: rgba(0, 240, 255, 255);
                color: rgba(8, 8, 14, 255);
                font-family: 'Consolas', 'Courier New', monospace;
                font-size: 11px;
                font-weight: bold;
                letter-spacing: 1px;
                border: 2px solid rgba(0, 240, 255, 255);
                border-radius: 0px;
                padding: 6px 16px;
            }
            QPushButton:hover {
                background-color: rgba(255, 0, 229, 255);
                border: 2px solid rgba(255, 0, 229, 255);
                color: #FFFFFF;
            }
            QPushButton:pressed {
                background-color: rgba(255, 230, 0, 255);
                border: 2px solid rgba(255, 230, 0, 255);
            }
        """)
        self.scan_button.clicked.connect(self._toggle_scan)
        layout.addWidget(self.scan_button)
        
        self.analyze_button = QPushButton("🔍 분석")
        self.analyze_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.analyze_button.setEnabled(False)
        self.analyze_button.setStyleSheet("""
            QPushButton {
                background-color: rgba(255, 0, 229, 255);
                color: #FFFFFF;
                font-family: 'Consolas', 'Courier New', monospace;
                font-size: 11px;
                font-weight: bold;
                letter-spacing: 1px;
                border: 2px solid rgba(255, 0, 229, 255);
                border-radius: 0px;
                padding: 6px 16px;
            }
            QPushButton:hover {
                background-color: rgba(255, 230, 0, 255);
                border: 2px solid rgba(255, 230, 0, 255);
                color: rgba(8, 8, 14, 255);
            }
            QPushButton:disabled {
                background-color: rgba(80, 80, 100, 255);
                border: 2px solid rgba(80, 80, 100, 255);
                color: rgba(150, 150, 150, 255);
            }
        """)
        self.analyze_button.clicked.connect(self._on_analyze_clicked)
        layout.addWidget(self.analyze_button)
        
        return header
    
    def create_prompt_section(self) -> QWidget:
        section = QFrame()
        section.setStyleSheet("""
            QFrame {
                background-color: rgba(18, 18, 28, 245);
                border-top: 1px solid rgba(0, 240, 255, 0.3);
                padding: 8px;
            }
        """)
        
        layout = QVBoxLayout(section)
        layout.setContentsMargins(12, 8, 12, 8)
        layout.setSpacing(6)
        
        prompt_label = QLabel("AI 프롬프트 (선택사항)")
        prompt_label.setStyleSheet("""
            QLabel {
                color: rgba(184, 184, 208, 255);
                font-family: 'Consolas', 'Courier New', monospace;
                font-size: 10px;
            }
        """)
        layout.addWidget(prompt_label)
        
        from PyQt6.QtWidgets import QLineEdit
        self.prompt_input = QLineEdit()
        self.prompt_input.setPlaceholderText("예: 어그로 덱 추천해줘, 드루이드 덱으로 만들어줘...")
        self.prompt_input.setStyleSheet("""
            QLineEdit {
                background-color: rgba(30, 30, 45, 255);
                color: rgba(255, 255, 255, 255);
                font-family: 'Consolas', 'Courier New', monospace;
                font-size: 11px;
                border: 2px solid rgba(0, 240, 255, 0.4);
                border-radius: 4px;
                padding: 8px;
            }
            QLineEdit:focus {
                border: 2px solid rgba(0, 240, 255, 0.8);
            }
            QLineEdit::placeholder {
                color: rgba(120, 120, 140, 255);
            }
        """)
        layout.addWidget(self.prompt_input)
        
        return section
    
    def set_analyzing_state(self, is_analyzing: bool) -> None:
        """Set UI state during analysis."""
        if is_analyzing:
            self.analyze_button.setText("⏳ 분석 중...")
            self.analyze_button.setEnabled(False)
            self.scan_button.setEnabled(False)
            # Change style to indicate loading
            self.analyze_button.setStyleSheet("""
                QPushButton {
                    background-color: rgba(100, 100, 120, 255);
                    color: #FFFFFF;
                    font-family: 'Consolas', 'Courier New', monospace;
                    font-size: 11px;
                    font-weight: bold;
                    letter-spacing: 1px;
                    border: 2px solid rgba(100, 100, 120, 255);
                    border-radius: 0px;
                    padding: 6px 16px;
                }
            """)
        else:
            self.analyze_button.setText("🔍 분석")
            self.analyze_button.setEnabled(True)
            self.scan_button.setEnabled(True)
            # Restore original style
            self.analyze_button.setStyleSheet("""
                QPushButton {
                    background-color: rgba(255, 0, 229, 255);
                    color: #FFFFFF;
                    font-family: 'Consolas', 'Courier New', monospace;
                    font-size: 11px;
                    font-weight: bold;
                    letter-spacing: 1px;
                    border: 2px solid rgba(255, 0, 229, 255);
                    border-radius: 0px;
                    padding: 6px 16px;
                }
                QPushButton:hover {
                    background-color: rgba(255, 230, 0, 255);
                    border: 2px solid rgba(255, 230, 0, 255);
                    color: rgba(8, 8, 14, 255);
                }
                QPushButton:disabled {
                    background-color: rgba(80, 80, 100, 255);
                    border: 2px solid rgba(80, 80, 100, 255);
                    color: rgba(150, 150, 150, 255);
                }
            """)

    def _toggle_scan(self) -> None:
        """Toggle auto-scanning state."""
        if self.is_scanning:
            self.stop_scanning()
        else:
            self.start_scanning()
    
    def _on_analyze_clicked(self) -> None:
        if self.is_scanning:
            self.stop_scanning()
        user_prompt = self.prompt_input.text().strip()
        self.analyze_requested.emit(user_prompt)
            
    def start_scanning(self) -> None:
        """Start auto-scanning mode."""
        self.is_scanning = True
        self.scan_button.setText("⏹ 스캔 중지")
        self.scan_button.setStyleSheet("""
            QPushButton {
                background-color: rgba(255, 100, 100, 255);
                color: #FFFFFF;
                font-family: 'Consolas', 'Courier New', monospace;
                font-size: 11px;
                font-weight: bold;
                letter-spacing: 1px;
                border: 2px solid rgba(255, 100, 100, 255);
                border-radius: 0px;
                padding: 6px 16px;
            }
            QPushButton:hover {
                background-color: rgba(255, 50, 50, 255);
                border: 2px solid rgba(255, 50, 50, 255);
            }
        """)
        self.scan_start_requested.emit()
    
    def stop_scanning(self) -> None:
        """Stop auto-scanning mode."""
        self.is_scanning = False
        self.scan_button.setText("📷 자동 스캔 시작")
        self.scan_button.setStyleSheet("""
            QPushButton {
                background-color: rgba(0, 240, 255, 255);
                color: rgba(8, 8, 14, 255);
                font-family: 'Consolas', 'Courier New', monospace;
                font-size: 11px;
                font-weight: bold;
                letter-spacing: 1px;
                border: 2px solid rgba(0, 240, 255, 255);
                border-radius: 0px;
                padding: 6px 16px;
            }
            QPushButton:hover {
                background-color: rgba(255, 0, 229, 255);
                border: 2px solid rgba(255, 0, 229, 255);
                color: #FFFFFF;
            }
        """)
        self.scan_stop_requested.emit()
    
    def update_capture_count(self, count: int) -> None:
        """Update the capture count display."""
        self.capture_count = count
        self.capture_count_label.setText(f"{count}장")
        if count > 0:
            self.empty_state_label.setVisible(False)
            self.scroll_area.setVisible(True)
            self.analyze_button.setEnabled(True)
        else:
            self.empty_state_label.setVisible(True)
            self.scroll_area.setVisible(False)
            self.analyze_button.setEnabled(False)
    
    def reset_captures(self) -> None:
        """Reset capture count and disable analyze button."""
        self.capture_count = 0
        self.capture_count_label.setText("0장")
        self.analyze_button.setEnabled(False)
        
    def add_screenshot_thumbnail(self, image_path: str, index: int) -> None:
        """Add a thumbnail of the captured screenshot to the grid."""
        try:
            from PyQt6.QtGui import QPixmap, QIcon
            from PyQt6.QtCore import Qt, QSize
            
            # Create thumbnail container (clickable)
            container = QPushButton()
            container.setFixedSize(140, 100)
            container.setCursor(Qt.CursorShape.PointingHandCursor)
            
            # Load and scale image safely
            pixmap = QPixmap(image_path)
            if pixmap.isNull():
                logger.warning(f"Failed to load image: {image_path}")
                return
                
            scaled_pixmap = pixmap.scaled(140, 100, Qt.AspectRatioMode.KeepAspectRatioByExpanding, Qt.TransformationMode.SmoothTransformation)
            
            # Crop center to fill 140x100
            cropped = scaled_pixmap.copy(
                (scaled_pixmap.width() - 140) // 2,
                (scaled_pixmap.height() - 100) // 2,
                140, 100
            )
            container.setIcon(QIcon(cropped))
            container.setIconSize(QSize(140, 100))
            
            container.setStyleSheet("""
                QPushButton {
                    border: 1px solid rgba(0, 240, 255, 0.3);
                    border-radius: 6px;
                    background-color: #000;
                }
                QPushButton:hover {
                    border: 2px solid rgba(0, 240, 255, 0.8);
                }
            """)
            
            # Click to zoom
            container.clicked.connect(lambda: self._show_image_zoom(image_path))
            
            # Layout inside button for badge and delete button
            layout = QVBoxLayout(container)
            layout.setContentsMargins(4, 4, 4, 4)
            
            # Top row: Badge (Left) and Delete (Right)
            top_row = QHBoxLayout()
            top_row.setContentsMargins(0, 0, 0, 0)
            
            # Badge
            badge = QLabel(f"#{index}")
            badge.setFixedSize(24, 20)
            badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
            badge.setStyleSheet("""
                background-color: rgba(0, 0, 0, 180);
                color: #00f0ff;
                border-radius: 3px;
                font-weight: bold;
                font-size: 10px;
            """)
            top_row.addWidget(badge)
            top_row.addStretch()
            
            # Delete button
            del_btn = QPushButton("✕")
            del_btn.setFixedSize(20, 20)
            del_btn.setCursor(Qt.CursorShape.PointingHandCursor)
            del_btn.setStyleSheet("""
                QPushButton {
                    background-color: rgba(0, 0, 0, 150);
                    color: #ff5555;
                    border-radius: 10px;
                    font-weight: bold;
                    font-size: 10px;
                    border: none;
                }
                QPushButton:hover {
                    background-color: rgba(255, 50, 50, 200);
                    color: white;
                }
            """)
            del_btn.clicked.connect(lambda checked=False, idx=index: self.image_remove_requested.emit(idx))
            top_row.addWidget(del_btn)
            
            layout.addLayout(top_row)
            layout.addStretch()
            
            # Add to grid
            # Calculate row and column (3 items per row)
            count = self.card_layout.count()
            row = count // 3
            col = count % 3
            
            self.card_layout.addWidget(container, row, col)
            
            self.empty_state_label.setVisible(False)
            self.scroll_area.setVisible(True)
            
            QTimer.singleShot(50, lambda: self.scroll_area.verticalScrollBar().setValue(
                self.scroll_area.verticalScrollBar().maximum()
            ))
            
        except Exception as e:
            logger.error(f"Error adding thumbnail for {image_path}: {e}")

    def _show_image_zoom(self, image_path: str) -> None:
        """Show full-size image in a dialog."""
        from PyQt6.QtWidgets import QDialog
        from PyQt6.QtGui import QPixmap
        
        dialog = QDialog(self)
        dialog.setWindowTitle("이미지 확대")
        dialog.setWindowFlags(Qt.WindowType.Dialog | Qt.WindowType.FramelessWindowHint)
        dialog.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        
        layout = QVBoxLayout(dialog)
        layout.setContentsMargins(0, 0, 0, 0)
        
        # Image label
        label = QLabel()
        pixmap = QPixmap(image_path)
        
        # Scale to fit screen if needed (max 800x600 for now)
        scaled = pixmap.scaled(800, 600, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
        label.setPixmap(scaled)
        label.setStyleSheet("border: 2px solid #00f0ff; border-radius: 4px;")
        layout.addWidget(label)
        
        # Click to close
        # Using event filter or button would be better, but simple click on dialog works?
        # Actually QLabel eats clicks. Let's add a close button or just make it click-to-close.
        
        # Close button overlay logic is complex, simpler:
        # Just standard dialog behavior (Esc to close)
        # Or add a close button at bottom
        
        close_btn = QPushButton("닫기")
        close_btn.setStyleSheet("""
            background-color: rgba(0, 0, 0, 200);
            color: white;
            padding: 8px;
            border: none;
        """)
        close_btn.clicked.connect(dialog.accept)
        layout.addWidget(close_btn)
        
        dialog.exec()

    def load_cards(self, cards: Optional[list]) -> None:
        """
        Load and display cards.
        
        Args:
            cards: List of card dictionaries with 'name', 'quantity', 'page_number'
        """
        for widget in self.card_widgets:
            widget.deleteLater()
        self.card_widgets.clear()
        
        # Clear layout but keep stretch if possible, or just clear all
        while self.card_layout.count() > 0:
            item = self.card_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        
        if not cards:
            self.empty_state_label.setVisible(True)
            self.scroll_area.setVisible(False)
            return
        
        self.empty_state_label.setVisible(False)
        self.scroll_area.setVisible(True)
        
        for card_data in cards:
            card_widget = self.create_card_widget(card_data)
            self.card_widgets.append(card_widget)
            self.card_layout.addWidget(card_widget)
        
        self.card_layout.addStretch()
        
        self.card_container.adjustSize()
        self.scroll_area.updateGeometry()
        QApplication.processEvents()
        QApplication.processEvents()
        
    def create_card_widget(self, card_data: dict) -> QWidget:
        """
        Create a single card item widget.
        
        Args:
            card_data: Dictionary with 'name', 'quantity', 'page_number'
            
        Returns:
            QWidget representing the card item
        """
        card_widget = QFrame()
        card_widget.setCursor(Qt.CursorShape.PointingHandCursor)
        card_widget.setStyleSheet("""
            QFrame {
                background-color: rgba(18, 18, 28, 245);
                border: 2px solid rgba(0, 240, 255, 0.3);
                border-radius: 0px;
                padding: 10px;
            }
            QFrame:hover {
                background-color: rgba(28, 28, 38, 255);
                border: 2px solid rgba(0, 240, 255, 0.8);
            }
        """)
        
        layout = QHBoxLayout(card_widget)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(12)
        
        # Card name (left)
        name_label = QLabel(card_data.get("name", "Unknown"))
        name_label.setStyleSheet("""
            QLabel {
                color: rgba(255, 255, 255, 255);
                font-family: 'Consolas', 'Courier New', monospace;
                font-size: 12px;
                font-weight: bold;
                background-color: transparent;
                border: none;
            }
        """)
        layout.addWidget(name_label, 1)  # Stretch factor 1
        
        # Quantity badge (middle)
        quantity = card_data.get("quantity", 1)
        quantity_label = QLabel(f"{quantity}x")
        quantity_label.setStyleSheet("""
            QLabel {
                color: rgba(255, 0, 229, 255);
                font-family: 'Consolas', 'Courier New', monospace;
                font-size: 11px;
                font-weight: bold;
                background-color: rgba(255, 0, 229, 0.2);
                border: 1px solid rgba(255, 0, 229, 0.6);
                border-radius: 0px;
                padding: 4px 8px;
            }
        """)
        quantity_label.setFixedWidth(40)
        quantity_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(quantity_label)
        
        # Page number (right)
        page_number = card_data.get("page_number", 0)
        page_label = QLabel(f"Page {page_number}")
        page_label.setStyleSheet("""
            QLabel {
                color: rgba(184, 184, 208, 255);
                font-family: 'Consolas', 'Courier New', monospace;
                font-size: 10px;
                background-color: transparent;
                border: none;
            }
        """)
        page_label.setFixedWidth(60)
        page_label.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        layout.addWidget(page_label)
        
        # Store labels as attributes for testing
        card_widget.name_label = name_label
        card_widget.quantity_label = quantity_label
        card_widget.page_label = page_label
        
        # Store card data for signal emission
        card_widget.card_data = card_data
        
        # Connect click event
        card_widget.mousePressEvent = lambda event: self.on_card_clicked(card_data)
        
        return card_widget
        
    def on_card_clicked(self, card_data: dict) -> None:
        """
        Handle card click event.
        
        Args:
            card_data: Dictionary with card information
        """
        self.card_selected.emit(card_data)

class HistoryDialog(QDialog):
    """Dialog to show and select saved analysis history."""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("분석 기록")
        self.setFixedSize(400, 500)
        self.setWindowFlags(Qt.WindowType.Dialog)
        self.selected_file = None
        
        self.setStyleSheet("""
            QDialog {
                background-color: #1a1a24;
                color: white;
            }
            QListWidget {
                background-color: #252530;
                color: #e0e0e0;
                border: 1px solid #444;
                font-family: 'Consolas', sans-serif;
                font-size: 12px;
            }
            QListWidget::item {
                padding: 8px;
                border-bottom: 1px solid #333;
            }
            QListWidget::item:selected {
                background-color: #3d3d5c;
                color: white;
            }
            QPushButton {
                background-color: #444;
                color: white;
                padding: 8px;
                border-radius: 4px;
            }
            QPushButton:hover {
                background-color: #555;
            }
        """)
        
        layout = QVBoxLayout(self)
        
        self.list_widget = QListWidget()
        layout.addWidget(self.list_widget)
        
        btn_layout = QHBoxLayout()
        load_btn = QPushButton("불러오기")
        load_btn.clicked.connect(self._on_load)
        load_btn.setStyleSheet("background-color: #00aaff; font-weight: bold;")
        
        cancel_btn = QPushButton("취소")
        cancel_btn.clicked.connect(self.reject)
        
        btn_layout.addWidget(load_btn)
        btn_layout.addWidget(cancel_btn)
        layout.addLayout(btn_layout)
        
        self._load_files()
        
    def _load_files(self):
        from pathlib import Path
        # DATA_DIR is not imported here, pass it or use relative
        # Assuming run from project root
        data_dir = Path("data/scans")
        if not data_dir.exists():
            return
            
        files = sorted(data_dir.glob("analysis_*.json"), reverse=True)
        for f in files:
            # Parse timestamp from filename: analysis_20260202_014130.json
            name = f.stem.replace("analysis_", "")
            try:
                dt = datetime.strptime(name, "%Y%m%d_%H%M%S")
                display = dt.strftime("%Y-%m-%d %H:%M:%S")
            except:
                display = name
                
            item = QListWidgetItem(f"📄 {display}")
            item.setData(Qt.ItemDataRole.UserRole, str(f))
            self.list_widget.addItem(item)
            
    def _on_load(self):
        if not self.list_widget.currentItem():
            return
        self.selected_file = self.list_widget.currentItem().data(Qt.ItemDataRole.UserRole)
        self.accept()

