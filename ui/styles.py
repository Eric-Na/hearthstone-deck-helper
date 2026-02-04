"""
QSS Stylesheets for Hearthstone Deck Helper Overlay

Neo-brutalist gaming aesthetic with sharp geometric elements,
high-contrast neon accents, and dramatic depth.
"""

# Color palette: Deep space blacks with electric cyan/magenta accents
COLORS = {
    "bg_primary": "rgba(12, 12, 18, 235)",          # Deep space black
    "bg_secondary": "rgba(18, 18, 28, 245)",        # Slightly lighter
    "bg_header": "rgba(8, 8, 14, 255)",             # Darkest header
    "bg_footer": "rgba(15, 15, 22, 255)",           # Footer
    "accent_cyan": "#00F0FF",                        # Electric cyan
    "accent_magenta": "#FF00E5",                     # Hot magenta
    "accent_yellow": "#FFE600",                      # Warning yellow
    "text_primary": "#FFFFFF",                       # Pure white
    "text_secondary": "#B8B8D0",                     # Muted lavender
    "border_primary": "rgba(0, 240, 255, 0.6)",     # Cyan glow
    "border_secondary": "rgba(255, 0, 229, 0.4)",   # Magenta glow
    "shadow_deep": "rgba(0, 0, 0, 0.8)",            # Deep shadow
}

OVERLAY_STYLESHEET = f"""
/* Main Window - Neo-brutalist container with dramatic borders */
QMainWindow {{
    background-color: {COLORS['bg_primary']};
    border: 3px solid {COLORS['border_primary']};
    border-radius: 0px;  /* Sharp corners for brutalist feel */
}}

/* Header - Command center aesthetic */
QWidget#headerWidget {{
    background: qlineargradient(
        x1:0, y1:0, x2:1, y2:0,
        stop:0 {COLORS['bg_header']},
        stop:0.5 rgba(8, 8, 14, 255),
        stop:1 rgba(18, 8, 24, 255)
    );
    border-bottom: 2px solid {COLORS['accent_cyan']};
    min-height: 50px;
    max-height: 50px;
}}

/* Title Label - Bold, geometric */
QLabel#titleLabel {{
    color: {COLORS['accent_cyan']};
    font-family: 'Consolas', 'Courier New', monospace;
    font-size: 18px;
    font-weight: bold;
    letter-spacing: 2px;
    text-transform: uppercase;
    padding: 15px 20px;
    background-color: transparent;
}}

/* Control Buttons - Sharp geometric buttons */
QPushButton#controlButton {{
    background-color: rgba(30, 30, 45, 200);
    color: {COLORS['text_primary']};
    border: 2px solid {COLORS['border_primary']};
    border-radius: 0px;
    min-width: 40px;
    max-width: 40px;
    min-height: 40px;
    max-height: 40px;
    font-size: 18px;
    font-weight: bold;
    margin: 5px;
}}

QPushButton#controlButton:hover {{
    background-color: {COLORS['accent_cyan']};
    color: {COLORS['bg_header']};
    border: 2px solid {COLORS['accent_magenta']};
    box-shadow: 0 0 20px {COLORS['border_primary']};
}}

QPushButton#controlButton:pressed {{
    background-color: {COLORS['accent_magenta']};
    border: 2px solid {COLORS['accent_cyan']};
}}

/* Close button - Danger state */
QPushButton#closeButton {{
    background-color: rgba(30, 30, 45, 200);
    color: {COLORS['text_primary']};
    border: 2px solid rgba(255, 50, 50, 0.6);
    border-radius: 0px;
    min-width: 40px;
    max-width: 40px;
    min-height: 40px;
    max-height: 40px;
    font-size: 18px;
    font-weight: bold;
    margin: 5px;
}}

QPushButton#closeButton:hover {{
    background-color: rgba(255, 50, 50, 0.9);
    color: #FFFFFF;
    border: 2px solid {COLORS['accent_yellow']};
    box-shadow: 0 0 20px rgba(255, 50, 50, 0.8);
}}

/* Content Area - Deep space with subtle grid */
QScrollArea {{
    background-color: {COLORS['bg_primary']};
    border: none;
    border-top: 1px solid rgba(0, 240, 255, 0.2);
    border-bottom: 1px solid rgba(0, 240, 255, 0.2);
}}

QScrollArea > QWidget > QWidget {{
    background-color: transparent;
}}

/* Scrollbar - Neon accent */
QScrollBar:vertical {{
    background-color: rgba(20, 20, 30, 200);
    width: 12px;
    border-left: 1px solid {COLORS['border_primary']};
}}

QScrollBar::handle:vertical {{
    background-color: {COLORS['accent_cyan']};
    min-height: 30px;
    border-radius: 0px;
}}

QScrollBar::handle:vertical:hover {{
    background-color: {COLORS['accent_magenta']};
}}

QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
    height: 0px;
}}

QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{
    background: none;
}}

/* Footer - Status bar with gradient */
QWidget#footerWidget {{
    background: qlineargradient(
        x1:0, y1:0, x2:1, y2:0,
        stop:0 {COLORS['bg_footer']},
        stop:1 rgba(15, 15, 22, 255)
    );
    border-top: 2px solid {COLORS['border_secondary']};
    min-height: 35px;
    max-height: 35px;
}}

/* Status Labels - Monospace tech aesthetic */
QLabel#statusLabel {{
    color: {COLORS['text_secondary']};
    font-family: 'Consolas', 'Courier New', monospace;
    font-size: 11px;
    padding: 8px 15px;
    background-color: transparent;
}}

QLabel#timestampLabel {{
    color: {COLORS['accent_cyan']};
    font-family: 'Consolas', 'Courier New', monospace;
    font-size: 11px;
    padding: 8px 15px;
    background-color: transparent;
}}

/* Placeholder content - Grid pattern background */
QWidget#contentPlaceholder {{
    background-color: {COLORS['bg_secondary']};
    background-image: 
        linear-gradient(rgba(0, 240, 255, 0.03) 1px, transparent 1px),
        linear-gradient(90deg, rgba(0, 240, 255, 0.03) 1px, transparent 1px);
    background-size: 20px 20px;
}}

/* Resize handle indicator (visual only) */
QLabel#resizeIndicator {{
    color: {COLORS['border_primary']};
    font-size: 16px;
    padding: 5px;
    background-color: transparent;
}}

/* === DECK WIDGET STYLES === */

/* Card Widget - Individual card display */
CardWidget {{
    background-color: transparent;
}}

/* Mana Curve Container */
QWidget#manaCurveContainer {{
    background-color: {COLORS['bg_secondary']};
    border: 2px solid {COLORS['border_primary']};
    border-radius: 0px;
}}

/* Deck Header - Bold title section */
QFrame#deckHeader {{
    background: qlineargradient(
        x1:0, y1:0, x2:1, y2:0,
        stop:0 {COLORS['bg_header']},
        stop:0.5 rgba(18, 8, 24, 255),
        stop:1 {COLORS['bg_header']}
    );
    border: 2px solid {COLORS['border_primary']};
    border-radius: 0px;
}}

/* Deck Footer - Stats and actions */
QFrame#deckFooter {{
    background: qlineargradient(
        x1:0, y1:0, x2:1, y2:0,
        stop:0 {COLORS['bg_footer']},
        stop:1 {COLORS['bg_secondary']}
    );
    border: 2px solid {COLORS['border_secondary']};
    border-radius: 0px;
}}

/* Card Grid Scroll Area */
QScrollArea#cardGridScroll {{
    background-color: {COLORS['bg_secondary']};
    border: 2px solid {COLORS['border_primary']};
    border-radius: 0px;
}}

/* Deck Stats Labels */
QLabel#deckTitle {{
    color: {COLORS['accent_cyan']};
    font-family: 'Consolas', 'Courier New', monospace;
    font-size: 16px;
    font-weight: bold;
    letter-spacing: 1px;
}}

QLabel#deckClass {{
    color: {COLORS['accent_magenta']};
    font-family: 'Consolas', 'Courier New', monospace;
    font-size: 14px;
    font-weight: bold;
    letter-spacing: 2px;
}}

QLabel#winRate {{
    color: rgba(0, 255, 100, 255);
    font-family: 'Consolas', 'Courier New', monospace;
    font-size: 12px;
    font-weight: bold;
}}

QLabel#winRateLow {{
    color: rgba(255, 100, 100, 255);
    font-family: 'Consolas', 'Courier New', monospace;
    font-size: 12px;
    font-weight: bold;
}}

QLabel#dustCost {{
    color: {COLORS['accent_yellow']};
    font-family: 'Consolas', 'Courier New', monospace;
    font-size: 13px;
    font-weight: bold;
}}

/* Copy Deck Code Button - Electric action button */
QPushButton#copyDeckButton {{
    background-color: {COLORS['accent_cyan']};
    color: {COLORS['bg_header']};
    font-family: 'Consolas', 'Courier New', monospace;
    font-size: 12px;
    font-weight: bold;
    letter-spacing: 1px;
    border: 2px solid {COLORS['accent_cyan']};
    border-radius: 0px;
    padding: 8px 20px;
}}

QPushButton#copyDeckButton:hover {{
    background-color: {COLORS['accent_magenta']};
    border: 2px solid {COLORS['accent_magenta']};
    color: #FFFFFF;
    box-shadow: 0 0 15px {COLORS['border_secondary']};
}}

QPushButton#copyDeckButton:pressed {{
    background-color: {COLORS['accent_yellow']};
    border: 2px solid {COLORS['accent_yellow']};
}}

/* Card Badge Styles */
QLabel#manaBadge {{
    background-color: rgba(0, 150, 255, 255);
    color: #FFFFFF;
    font-family: 'Consolas', 'Courier New', monospace;
    font-size: 16px;
    font-weight: bold;
    border: 2px solid {COLORS['accent_cyan']};
    border-radius: 0px;
}}

QLabel#quantityBadge {{
    background-color: {COLORS['accent_magenta']};
    color: #FFFFFF;
    font-family: 'Consolas', 'Courier New', monospace;
    font-size: 14px;
    font-weight: bold;
    border: 2px solid {COLORS['accent_magenta']};
    border-radius: 0px;
}}

/* === RECOMMENDATION PANEL STYLES === */

/* Recommendation Panel Container */
RecommendationPanel {{
    background-color: {COLORS['bg_primary']};
}}

/* Recommendation Card - Compact deck overview */
DeckRecommendationCard {{
    background: qlineargradient(
        x1:0, y1:0, x2:1, y2:1,
        stop:0 rgba(18, 18, 28, 245),
        stop:1 rgba(25, 25, 38, 245)
    );
    border: 2px solid {COLORS['border_primary']};
    border-radius: 0px;
}}

DeckRecommendationCard:hover {{
    border: 3px solid {COLORS['accent_cyan']};
    background: qlineargradient(
        x1:0, y1:0, x2:1, y2:1,
        stop:0 rgba(25, 25, 38, 255),
        stop:1 rgba(30, 30, 45, 255)
    );
}}

/* Circular Progress Widget */
CircularProgressWidget {{
    background-color: transparent;
}}

/* Rank Badge Widget */
RankBadgeWidget {{
    background-color: transparent;
}}

/* Missing Cards Widget */
MissingCardsWidget {{
    background-color: {COLORS['bg_secondary']};
    border: 2px solid {COLORS['border_secondary']};
    border-radius: 0px;
}}

/* Recommendation Panel Header */
QFrame#recommendationHeader {{
    background: qlineargradient(
        x1:0, y1:0, x2:1, y2:0,
        stop:0 {COLORS['bg_header']},
        stop:0.5 rgba(18, 8, 24, 255),
        stop:1 {COLORS['bg_header']}
    );
    border-bottom: 2px solid {COLORS['accent_cyan']};
}}

/* Recommendation Panel Footer (Filters) */
QFrame#recommendationFooter {{
    background: qlineargradient(
        x1:0, y1:0, x2:1, y2:0,
        stop:0 {COLORS['bg_footer']},
        stop:1 {COLORS['bg_secondary']}
    );
    border-top: 2px solid {COLORS['border_secondary']};
}}

/* Filter Controls */
QComboBox#classFilter {{
    background-color: rgba(30, 30, 45, 200);
    color: {COLORS['text_primary']};
    font-family: 'Consolas', 'Courier New', monospace;
    font-size: 10px;
    border: 2px solid {COLORS['border_primary']};
    border-radius: 0px;
    padding: 4px 8px;
}}

QComboBox#classFilter::drop-down {{
    border: none;
}}

QComboBox#classFilter QAbstractItemView {{
    background-color: rgba(30, 30, 45, 255);
    color: {COLORS['text_primary']};
    selection-background-color: {COLORS['accent_cyan']};
    selection-color: {COLORS['bg_header']};
}}

QSlider#missingSlider::groove:horizontal {{
    background: rgba(40, 40, 55, 255);
    height: 6px;
    border-radius: 0px;
}}

QSlider#missingSlider::handle:horizontal {{
    background: {COLORS['accent_cyan']};
    width: 14px;
    height: 14px;
    margin: -4px 0;
    border-radius: 0px;
    border: 2px solid {COLORS['accent_cyan']};
}}

QSlider#missingSlider::handle:horizontal:hover {{
    background: {COLORS['accent_magenta']};
    border: 2px solid {COLORS['accent_magenta']};
}}

/* Refresh Button */
QPushButton#refreshButton {{
    background-color: {COLORS['accent_cyan']};
    color: {COLORS['bg_header']};
    font-family: 'Consolas', 'Courier New', monospace;
    font-size: 11px;
    font-weight: bold;
    letter-spacing: 1px;
    border: 2px solid {COLORS['accent_cyan']};
    border-radius: 0px;
    padding: 6px 16px;
}}

QPushButton#refreshButton:hover {{
    background-color: {COLORS['accent_magenta']};
    border: 2px solid {COLORS['accent_magenta']};
    color: #FFFFFF;
}}

QPushButton#refreshButton:pressed {{
    background-color: {COLORS['accent_yellow']};
    border: 2px solid {COLORS['accent_yellow']};
}}

/* Apply Filters Button */
QPushButton#applyFiltersButton {{
    background-color: {COLORS['accent_magenta']};
    color: #FFFFFF;
    font-family: 'Consolas', 'Courier New', monospace;
    font-size: 10px;
    font-weight: bold;
    letter-spacing: 1px;
    border: 2px solid {COLORS['accent_magenta']};
    border-radius: 0px;
    padding: 6px 16px;
}}

QPushButton#applyFiltersButton:hover {{
    background-color: {COLORS['accent_yellow']};
    border: 2px solid {COLORS['accent_yellow']};
    color: {COLORS['bg_header']};
}}

/* View Details Button */
QPushButton#viewDetailsButton {{
    background-color: {COLORS['accent_cyan']};
    color: {COLORS['bg_header']};
    font-family: 'Consolas', 'Courier New', monospace;
    font-size: 10px;
    font-weight: bold;
    letter-spacing: 1px;
    border: 2px solid {COLORS['accent_cyan']};
    border-radius: 0px;
}}

QPushButton#viewDetailsButton:hover {{
    background-color: {COLORS['accent_magenta']};
    border: 2px solid {COLORS['accent_magenta']};
    color: #FFFFFF;
}}

QPushButton#viewDetailsButton:pressed {{
    background-color: {COLORS['accent_yellow']};
    border: 2px solid {COLORS['accent_yellow']};
}}

/* Recommendation Labels */
QLabel#recommendationTitle {{
    color: {COLORS['accent_cyan']};
    font-family: 'Consolas', 'Courier New', monospace;
    font-size: 14px;
    font-weight: bold;
    letter-spacing: 2px;
}}

QLabel#deckNameLabel {{
    color: {COLORS['accent_cyan']};
    font-family: 'Consolas', 'Courier New', monospace;
    font-size: 13px;
    font-weight: bold;
    letter-spacing: 1px;
}}

QLabel#classLabel {{
    color: {COLORS['accent_magenta']};
    font-family: 'Consolas', 'Courier New', monospace;
    font-size: 10px;
    font-weight: bold;
    letter-spacing: 2px;
}}

QLabel#coverageLabel {{
    color: {COLORS['text_secondary']};
    font-family: 'Consolas', 'Courier New', monospace;
    font-size: 8px;
    letter-spacing: 1px;
}}

QLabel#missingCardsLabel {{
    color: rgba(255, 150, 0, 255);
    font-family: 'Consolas', 'Courier New', monospace;
    font-size: 10px;
    font-weight: bold;
}}

QLabel#dustCostLabel {{
    color: {COLORS['accent_yellow']};
    font-family: 'Consolas', 'Courier New', monospace;
    font-size: 10px;
    font-weight: bold;
}}

QLabel#winRateLabel {{
    color: {COLORS['text_secondary']};
    font-family: 'Consolas', 'Courier New', monospace;
    font-size: 9px;
}}

/* Loading/Error States */
QLabel#loadingLabel {{
    color: {COLORS['accent_cyan']};
    font-family: 'Consolas', 'Courier New', monospace;
    font-size: 12px;
    padding: 40px;
}}

QLabel#errorLabel {{
    color: rgba(255, 100, 100, 255);
    font-family: 'Consolas', 'Courier New', monospace;
    font-size: 12px;
    padding: 20px;
}}

QLabel#noResultsLabel {{
    color: rgba(255, 150, 0, 255);
    font-family: 'Consolas', 'Courier New', monospace;
    font-size: 12px;
    padding: 40px;
}}
"""

# Alternative theme: Organic/Natural (for future use)
ORGANIC_THEME = """
/* Warm, earthy tones with soft gradients */
QMainWindow {
    background-color: rgba(45, 35, 30, 230);
    border: 2px solid rgba(120, 90, 70, 180);
    border-radius: 15px;
}
"""

# Alternative theme: Luxury/Refined (for future use)
LUXURY_THEME = """
/* Gold accents on deep navy */
QMainWindow {
    background-color: rgba(15, 20, 35, 240);
    border: 2px solid rgba(200, 170, 100, 200);
    border-radius: 8px;
}
"""


def get_stylesheet(theme: str = "default") -> str:
    """
    Get stylesheet by theme name.
    
    Args:
        theme: Theme name ('default', 'organic', 'luxury')
        
    Returns:
        QSS stylesheet string
    """
    themes = {
        "default": OVERLAY_STYLESHEET,
        "organic": ORGANIC_THEME,
        "luxury": LUXURY_THEME,
    }
    return themes.get(theme, OVERLAY_STYLESHEET)
