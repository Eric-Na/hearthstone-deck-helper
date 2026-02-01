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
    QComboBox,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QSlider,
    QTextBrowser,
    QVBoxLayout,
    QWidget,
    QGraphicsDropShadowEffect,
)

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
        
        explanation_title = QLabel("WHY THIS DECK?")
        explanation_title.setStyleSheet("""
            QLabel {
                color: rgba(255, 0, 229, 255);
                font-family: 'Consolas', 'Courier New', monospace;
                font-size: 12px;
                font-weight: bold;
                letter-spacing: 2px;
                background-color: transparent;
                border: none;
            }
        """)
        explanation_layout.addWidget(explanation_title)
        
        # QTextBrowser for markdown rendering
        self.explanation_text = QTextBrowser()
        self.explanation_text.setOpenExternalLinks(False)
        self.explanation_text.setFixedHeight(150)
        self.explanation_text.setStyleSheet("""
            QTextBrowser {
                background-color: rgba(25, 25, 38, 255);
                color: rgba(220, 220, 235, 255);
                font-family: 'Consolas', 'Courier New', monospace;
                font-size: 11px;
                border: 1px solid rgba(0, 240, 255, 0.2);
                border-radius: 0px;
                padding: 8px;
            }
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
                    stop:0 rgba(18, 18, 28, 245),
                    stop:1 rgba(25, 25, 38, 245)
                );
                border: 2px solid rgba(0, 240, 255, 0.4);
                border-radius: 0px;
            }
        """)
        
        main_layout = QHBoxLayout(self)
        main_layout.setContentsMargins(12, 12, 12, 12)
        main_layout.setSpacing(12)
        
        # Left section: Rank badge + Coverage
        left_section = QVBoxLayout()
        left_section.setSpacing(8)
        
        # Rank badge
        self.rank_badge = RankBadgeWidget(self.rank, self)
        left_section.addWidget(self.rank_badge, alignment=Qt.AlignmentFlag.AlignCenter)
        
        # Coverage indicator
        coverage = self.recommendation.get("coverage", 0.0)
        self.coverage_widget = CircularProgressWidget(coverage, self)
        left_section.addWidget(self.coverage_widget, alignment=Qt.AlignmentFlag.AlignCenter)
        
        # "Coverage" label
        coverage_label = QLabel("Coverage")
        coverage_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        coverage_label.setStyleSheet("""
            QLabel {
                color: rgba(184, 184, 208, 255);
                font-family: 'Consolas', 'Courier New', monospace;
                font-size: 8px;
                letter-spacing: 1px;
            }
        """)
        left_section.addWidget(coverage_label)
        left_section.addStretch()
        
        main_layout.addLayout(left_section)
        
        # Center section: Deck info + Win rate
        center_section = QVBoxLayout()
        center_section.setSpacing(8)
        
        # Deck name
        deck_name = self.recommendation.get("deck_name", "Unknown Deck")
        name_label = QLabel(deck_name[:30])  # Truncate long names
        name_label.setStyleSheet("""
            QLabel {
                color: rgba(0, 240, 255, 255);
                font-family: 'Consolas', 'Courier New', monospace;
                font-size: 13px;
                font-weight: bold;
                letter-spacing: 1px;
            }
        """)
        center_section.addWidget(name_label)
        
        # Class badge
        deck_class = self.recommendation.get("class", "Neutral")
        class_label = QLabel(f"[{deck_class.upper()}]")
        class_label.setStyleSheet("""
            QLabel {
                color: rgba(255, 0, 229, 255);
                font-family: 'Consolas', 'Courier New', monospace;
                font-size: 10px;
                font-weight: bold;
                letter-spacing: 2px;
            }
        """)
        center_section.addWidget(class_label)
        
        # Win rate bar
        win_rate = self.recommendation.get("win_rate", 0.0)
        win_rate_container = QWidget()
        win_rate_layout = QVBoxLayout(win_rate_container)
        win_rate_layout.setContentsMargins(0, 4, 0, 0)
        win_rate_layout.setSpacing(4)
        
        win_rate_label = QLabel(f"Win Rate: {win_rate:.1f}%")
        win_rate_label.setStyleSheet("""
            QLabel {
                color: rgba(184, 184, 208, 255);
                font-family: 'Consolas', 'Courier New', monospace;
                font-size: 9px;
            }
        """)
        win_rate_layout.addWidget(win_rate_label)
        
        # Progress bar (custom painted)
        self.win_rate_bar = QWidget()
        self.win_rate_bar.setFixedHeight(12)
        self.win_rate_bar.setMinimumWidth(200)
        win_rate_layout.addWidget(self.win_rate_bar)
        
        center_section.addWidget(win_rate_container)
        
        # Missing cards info
        missing_count = len(self.recommendation.get("missing_cards", []))
        dust_cost = self.recommendation.get("total_dust_cost", 0)
        
        info_layout = QHBoxLayout()
        info_layout.setSpacing(12)
        
        missing_label = QLabel(f"{missing_count} cards missing")
        missing_label.setStyleSheet("""
            QLabel {
                color: rgba(255, 150, 0, 255);
                font-family: 'Consolas', 'Courier New', monospace;
                font-size: 10px;
                font-weight: bold;
            }
        """)
        info_layout.addWidget(missing_label)
        
        dust_label = QLabel(f"{dust_cost:,}💎")
        dust_label.setStyleSheet("""
            QLabel {
                color: rgba(255, 230, 0, 255);
                font-family: 'Consolas', 'Courier New', monospace;
                font-size: 10px;
                font-weight: bold;
            }
        """)
        info_layout.addWidget(dust_label)
        info_layout.addStretch()
        
        center_section.addLayout(info_layout)
        center_section.addStretch()
        
        main_layout.addLayout(center_section, 1)
        
        # Right section: View Details button
        right_section = QVBoxLayout()
        right_section.setAlignment(Qt.AlignmentFlag.AlignCenter)
        
        view_button = QPushButton("VIEW\nDETAILS")
        view_button.setFixedSize(80, 60)
        view_button.setCursor(Qt.CursorShape.PointingHandCursor)
        view_button.setStyleSheet("""
            QPushButton {
                background-color: rgba(0, 240, 255, 255);
                color: rgba(8, 8, 14, 255);
                font-family: 'Consolas', 'Courier New', monospace;
                font-size: 10px;
                font-weight: bold;
                letter-spacing: 1px;
                border: 2px solid rgba(0, 240, 255, 255);
                border-radius: 0px;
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
        view_button.clicked.connect(lambda: self.view_details.emit(self.recommendation))
        right_section.addWidget(view_button)
        
        main_layout.addLayout(right_section)
        
        # Add glow effect
        self.glow_effect = QGraphicsDropShadowEffect(self)
        self.glow_effect.setBlurRadius(0)
        self.glow_effect.setColor(QColor(0, 240, 255, 150))
        self.glow_effect.setOffset(0, 0)
        self.setGraphicsEffect(self.glow_effect)
        
        # Start coverage animation after a short delay
        QTimer.singleShot(100 * self.rank, self.coverage_widget.start_animation)
        
    def paintEvent(self, event) -> None:
        """Custom paint for win rate bar."""
        super().paintEvent(event)
        
        # Paint win rate bar
        painter = QPainter(self.win_rate_bar)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        
        width = self.win_rate_bar.width()
        height = self.win_rate_bar.height()
        win_rate = self.recommendation.get("win_rate", 0.0)
        
        # Background bar
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QBrush(QColor(40, 40, 55)))
        painter.drawRect(0, 0, width, height)
        
        # Progress bar (green if >= 50%, red otherwise)
        progress_width = int(width * (win_rate / 100.0))
        if win_rate >= 50:
            gradient = QLinearGradient(0, 0, progress_width, 0)
            gradient.setColorAt(0, QColor(0, 200, 100))
            gradient.setColorAt(1, QColor(0, 255, 150))
        else:
            gradient = QLinearGradient(0, 0, progress_width, 0)
            gradient.setColorAt(0, QColor(255, 100, 100))
            gradient.setColorAt(1, QColor(255, 150, 100))
        
        painter.setBrush(QBrush(gradient))
        painter.drawRect(0, 0, progress_width, height)
        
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
        self.placeholder_label = QLabel("Click 'Refresh' to load recommendations")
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
        title = QLabel("⭐ RECOMMENDED FOR YOU")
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
        
        # Refresh button
        self.refresh_button = QPushButton("↻ REFRESH")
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
        class_label = QLabel("Class:")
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
            "All", "Demon Hunter", "Druid", "Hunter", "Mage",
            "Paladin", "Priest", "Rogue", "Shaman", "Warlock", "Warrior"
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
        missing_label = QLabel("Max Missing:")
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
        apply_button = QPushButton("APPLY FILTERS")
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
            if class_filter == "All":
                class_filter = None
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
            no_results = QLabel("No buildable decks found.\nTry relaxing filters.")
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
        """
        Show full deck details for selected recommendation.
        
        Args:
            recommendation: Recommendation dict
        """
        logger.info(f"Showing details for: {recommendation.get('deck_name')}")
        self.deck_selected.emit(recommendation)
        
    def refresh_recommendations(self) -> None:
        """Reload recommendations (requires meta_decks to be passed)."""
        logger.info("Refresh button clicked - emit signal for parent to handle")
        # Parent widget should call load_recommendations() with fresh meta_decks
        self.show_loading_state()
        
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
        loading_label = QLabel("⟳ Loading recommendations...")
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
        error_label = QLabel(f"⚠ Failed to load recommendations\n{error_message}")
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
        retry_button = QPushButton("RETRY")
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
    - Header with title
    - Scrollable card list
    - Card items showing: name, quantity badge (×1/×2), page number
    - Empty state when no cards
    - Emits card_selected signal on click
    """
    
    card_selected = pyqtSignal(dict)
    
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
        self.empty_state_label = QLabel("No cards captured yet")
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
        self.card_layout = QVBoxLayout(self.card_container)
        self.card_layout.setContentsMargins(12, 12, 12, 12)
        self.card_layout.setSpacing(8)
        
        self.scroll_area.setWidget(self.card_container)
        content_layout.addWidget(self.scroll_area, 1)
        
        main_layout.addWidget(content_widget, 1)
        
        self.resize(400, 600)
        self.show()
        
    def create_header(self) -> QWidget:
        """Create header with title."""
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
        title = QLabel("📋 CAPTURED CARDS")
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
        
        return header
        
    def load_cards(self, cards: Optional[list]) -> None:
        """
        Load and display cards.
        
        Args:
            cards: List of card dictionaries with 'name', 'quantity', 'page_number'
        """
        for widget in self.card_widgets:
            widget.deleteLater()
        self.card_widgets.clear()
        
        while self.card_layout.count() > 0:
            item = self.card_layout.takeAt(0)
            if item.widget():
                item.widget().setParent(None)
        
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
