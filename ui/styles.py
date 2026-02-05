"""
QSS Stylesheets for Hearthstone Deck Helper Overlay

Warm Cozy aesthetic with soft creams, peach tones, and terracotta accents.
Light mode design with rounded corners and gentle shadows.
"""

COLORS = {
    "bg_primary": "#FDF8F3",              # Warm cream (main background)
    "bg_secondary": "#FFFFFF",             # Pure white (cards, panels)
    "bg_header": "#FAF5F0",                # Slightly warmer cream (header)
    "bg_footer": "#F5EDE6",                # Soft beige (footer)
    "bg_hover": "#FFF5EE",                 # Light peach (hover states)
    "bg_active": "#FFE8DB",                # Peach highlight (active states)
    
    "accent_primary": "#E07A5F",           # Terracotta (main accent, buttons)
    "accent_secondary": "#81B29A",         # Sage green (secondary accent)
    "accent_tertiary": "#F2CC8F",          # Warm gold/mustard (highlights)
    
    "text_primary": "#3D405B",             # Dark slate (main text)
    "text_secondary": "#6B7280",           # Gray (secondary text)
    "text_muted": "#9CA3AF",               # Light gray (hints, placeholders)
    "text_inverse": "#FFFFFF",             # White (on colored backgrounds)
    
    "border_primary": "#E5DDD5",           # Soft warm gray (borders)
    "border_secondary": "#D1C4B8",         # Darker warm gray (emphasized)
    "border_focus": "#E07A5F",             # Terracotta (focus states)
    
    "shadow": "rgba(61, 64, 91, 0.08)",    # Soft shadow
    "shadow_hover": "rgba(61, 64, 91, 0.12)",
    
    "success": "#81B29A",                  # Sage green
    "warning": "#F2CC8F",                  # Warm gold
    "error": "#E07A5F",                    # Terracotta
    "info": "#7EB8DA",                     # Soft blue
    
    "rarity_common": "#9CA3AF",            # Gray
    "rarity_rare": "#7EB8DA",              # Soft blue
    "rarity_epic": "#B794C7",              # Soft purple
    "rarity_legendary": "#F2CC8F",         # Warm gold
}

FONTS = {
    "heading": "'Malgun Gothic', 'Apple SD Gothic Neo', 'Noto Sans KR', sans-serif",
    "body": "'Malgun Gothic', 'Apple SD Gothic Neo', 'Noto Sans KR', sans-serif",
}

OVERLAY_STYLESHEET = f"""
/* ==================== MAIN WINDOW ==================== */
QMainWindow {{
    background-color: {COLORS['bg_primary']};
    border: 1px solid {COLORS['border_primary']};
    border-radius: 16px;
}}

/* ==================== HEADER ==================== */
QWidget#headerWidget {{
    background-color: {COLORS['bg_header']};
    border-bottom: 1px solid {COLORS['border_primary']};
    border-top-left-radius: 16px;
    border-top-right-radius: 16px;
    min-height: 48px;
    max-height: 48px;
}}

QLabel#titleLabel {{
    color: {COLORS['text_primary']};
    font-family: {FONTS['heading']};
    font-size: 16px;
    font-weight: 700;
    padding: 12px 16px;
    background-color: transparent;
}}

/* ==================== CONTROL BUTTONS ==================== */
QPushButton#controlButton {{
    background-color: transparent;
    color: {COLORS['text_secondary']};
    font-family: {FONTS['body']};
    font-size: 14px;
    font-weight: 500;
    border: none;
    border-radius: 8px;
    min-width: 32px;
    max-width: 32px;
    min-height: 32px;
    max-height: 32px;
    margin: 8px 4px;
}}

QPushButton#controlButton:hover {{
    background-color: {COLORS['bg_hover']};
    color: {COLORS['text_primary']};
}}

QPushButton#controlButton:pressed {{
    background-color: {COLORS['bg_active']};
}}

QPushButton#closeButton {{
    background-color: transparent;
    color: {COLORS['text_secondary']};
    font-family: {FONTS['body']};
    font-size: 14px;
    font-weight: 500;
    border: none;
    border-radius: 8px;
    min-width: 32px;
    max-width: 32px;
    min-height: 32px;
    max-height: 32px;
    margin: 8px 4px;
}}

QPushButton#closeButton:hover {{
    background-color: #FECACA;
    color: #DC2626;
}}

QPushButton#closeButton:pressed {{
    background-color: #FCA5A5;
}}

/* ==================== CONTENT AREA ==================== */
QScrollArea {{
    background-color: {COLORS['bg_primary']};
    border: none;
}}

QScrollArea > QWidget > QWidget {{
    background-color: transparent;
}}

/* ==================== SCROLLBAR ==================== */
QScrollBar:vertical {{
    background-color: {COLORS['bg_primary']};
    width: 8px;
    border-radius: 4px;
    margin: 4px;
}}

QScrollBar::handle:vertical {{
    background-color: {COLORS['border_secondary']};
    min-height: 40px;
    border-radius: 4px;
}}

QScrollBar::handle:vertical:hover {{
    background-color: {COLORS['accent_primary']};
}}

QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
    height: 0px;
}}

QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{
    background: none;
}}

/* ==================== FOOTER ==================== */
QWidget#footerWidget {{
    background-color: {COLORS['bg_footer']};
    border-top: 1px solid {COLORS['border_primary']};
    border-bottom-left-radius: 16px;
    border-bottom-right-radius: 16px;
    min-height: 36px;
    max-height: 36px;
}}

QLabel#statusLabel {{
    color: {COLORS['text_secondary']};
    font-family: {FONTS['body']};
    font-size: 12px;
    padding: 8px 16px;
    background-color: transparent;
}}

QLabel#timestampLabel {{
    color: {COLORS['text_muted']};
    font-family: {FONTS['body']};
    font-size: 11px;
    padding: 8px 16px;
    background-color: transparent;
}}

/* ==================== TAB BUTTONS ==================== */
QPushButton#tabButton {{
    background-color: transparent;
    color: {COLORS['text_secondary']};
    font-family: {FONTS['body']};
    font-size: 13px;
    font-weight: 500;
    border: none;
    border-bottom: 2px solid transparent;
    padding: 10px 16px;
    margin: 0;
}}

QPushButton#tabButton:hover {{
    background-color: {COLORS['bg_hover']};
    color: {COLORS['text_primary']};
}}

QPushButton#tabButton:checked {{
    color: {COLORS['accent_primary']};
    border-bottom: 2px solid {COLORS['accent_primary']};
    background-color: transparent;
}}

/* ==================== PRIMARY BUTTONS ==================== */
QPushButton#primaryButton {{
    background-color: {COLORS['accent_primary']};
    color: {COLORS['text_inverse']};
    font-family: {FONTS['body']};
    font-size: 13px;
    font-weight: 600;
    border: none;
    border-radius: 8px;
    padding: 8px 16px;
}}

QPushButton#primaryButton:hover {{
    background-color: #C96A52;
}}

QPushButton#primaryButton:pressed {{
    background-color: #B55D47;
}}

QPushButton#primaryButton:disabled {{
    background-color: {COLORS['border_primary']};
    color: {COLORS['text_muted']};
}}

/* ==================== SECONDARY BUTTONS ==================== */
QPushButton#secondaryButton {{
    background-color: {COLORS['bg_secondary']};
    color: {COLORS['text_primary']};
    font-family: {FONTS['body']};
    font-size: 13px;
    font-weight: 500;
    border: 1px solid {COLORS['border_primary']};
    border-radius: 8px;
    padding: 8px 16px;
}}

QPushButton#secondaryButton:hover {{
    background-color: {COLORS['bg_hover']};
    border-color: {COLORS['border_secondary']};
}}

QPushButton#secondaryButton:pressed {{
    background-color: {COLORS['bg_active']};
}}

/* ==================== ICON BUTTONS ==================== */
QPushButton#iconButton {{
    background-color: transparent;
    color: {COLORS['text_secondary']};
    font-family: {FONTS['body']};
    font-size: 16px;
    border: 1px solid {COLORS['border_primary']};
    border-radius: 8px;
    min-width: 36px;
    max-width: 36px;
    min-height: 36px;
    max-height: 36px;
}}

QPushButton#iconButton:hover {{
    background-color: {COLORS['bg_hover']};
    border-color: {COLORS['border_secondary']};
    color: {COLORS['text_primary']};
}}

/* ==================== CARDS ==================== */
QFrame#card {{
    background-color: {COLORS['bg_secondary']};
    border: 1px solid {COLORS['border_primary']};
    border-radius: 12px;
}}

QFrame#card:hover {{
    border-color: {COLORS['accent_primary']};
    background-color: {COLORS['bg_hover']};
}}

/* ==================== INPUT FIELDS ==================== */
QLineEdit {{
    background-color: {COLORS['bg_secondary']};
    color: {COLORS['text_primary']};
    font-family: {FONTS['body']};
    font-size: 13px;
    border: 1px solid {COLORS['border_primary']};
    border-radius: 8px;
    padding: 10px 12px;
}}

QLineEdit:focus {{
    border-color: {COLORS['accent_primary']};
    outline: none;
}}

QLineEdit::placeholder {{
    color: {COLORS['text_muted']};
}}

/* ==================== COMBO BOX ==================== */
QComboBox {{
    background-color: {COLORS['bg_secondary']};
    color: {COLORS['text_primary']};
    font-family: {FONTS['body']};
    font-size: 12px;
    border: 1px solid {COLORS['border_primary']};
    border-radius: 8px;
    padding: 6px 12px;
}}

QComboBox::drop-down {{
    border: none;
    width: 20px;
}}

QComboBox::down-arrow {{
    width: 0;
    height: 0;
}}

QComboBox QAbstractItemView {{
    background-color: {COLORS['bg_secondary']};
    color: {COLORS['text_primary']};
    selection-background-color: {COLORS['bg_active']};
    selection-color: {COLORS['text_primary']};
    border: 1px solid {COLORS['border_primary']};
    border-radius: 8px;
}}

/* ==================== SLIDER ==================== */
QSlider::groove:horizontal {{
    background: {COLORS['border_primary']};
    height: 4px;
    border-radius: 2px;
}}

QSlider::handle:horizontal {{
    background: {COLORS['accent_primary']};
    width: 16px;
    height: 16px;
    margin: -6px 0;
    border-radius: 8px;
}}

QSlider::handle:horizontal:hover {{
    background: #C96A52;
}}

/* ==================== TEXT BROWSER ==================== */
QTextBrowser {{
    background-color: {COLORS['bg_secondary']};
    color: {COLORS['text_primary']};
    font-family: {FONTS['body']};
    font-size: 13px;
    border: 1px solid {COLORS['border_primary']};
    border-radius: 8px;
    padding: 12px;
}}

/* ==================== LABELS ==================== */
QLabel#sectionTitle {{
    color: {COLORS['text_primary']};
    font-family: {FONTS['heading']};
    font-size: 15px;
    font-weight: 600;
}}

QLabel#cardTitle {{
    color: {COLORS['text_primary']};
    font-family: {FONTS['heading']};
    font-size: 14px;
    font-weight: 600;
}}

QLabel#subtitle {{
    color: {COLORS['text_secondary']};
    font-family: {FONTS['body']};
    font-size: 12px;
}}

QLabel#badge {{
    background-color: {COLORS['bg_active']};
    color: {COLORS['accent_primary']};
    font-family: {FONTS['body']};
    font-size: 11px;
    font-weight: 600;
    border-radius: 4px;
    padding: 2px 6px;
}}

QLabel#successBadge {{
    background-color: #D1FAE5;
    color: #065F46;
    font-family: {FONTS['body']};
    font-size: 11px;
    font-weight: 600;
    border-radius: 4px;
    padding: 2px 6px;
}}

QLabel#warningBadge {{
    background-color: #FEF3C7;
    color: #92400E;
    font-family: {FONTS['body']};
    font-size: 11px;
    font-weight: 600;
    border-radius: 4px;
    padding: 2px 6px;
}}

QLabel#errorBadge {{
    background-color: #FEE2E2;
    color: #991B1B;
    font-family: {FONTS['body']};
    font-size: 11px;
    font-weight: 600;
    border-radius: 4px;
    padding: 2px 6px;
}}

/* ==================== DIALOGS ==================== */
QDialog {{
    background-color: {COLORS['bg_primary']};
    border-radius: 16px;
}}

QListWidget {{
    background-color: {COLORS['bg_secondary']};
    color: {COLORS['text_primary']};
    border: 1px solid {COLORS['border_primary']};
    border-radius: 8px;
    font-family: {FONTS['body']};
    font-size: 13px;
}}

QListWidget::item {{
    padding: 10px;
    border-bottom: 1px solid {COLORS['border_primary']};
}}

QListWidget::item:selected {{
    background-color: {COLORS['bg_active']};
    color: {COLORS['text_primary']};
}}

QListWidget::item:hover {{
    background-color: {COLORS['bg_hover']};
}}
"""


def get_stylesheet(theme: str = "default") -> str:
    """
    Get stylesheet by theme name.
    
    Args:
        theme: Theme name ('default' for warm cozy light theme)
        
    Returns:
        QSS stylesheet string
    """
    return OVERLAY_STYLESHEET
