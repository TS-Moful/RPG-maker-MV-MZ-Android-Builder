"""
Modern DevTool (Linear / Shadcn) Design System Stylesheet for PyQt6.
Supports Dynamic Dark (Zinc / Emerald) & Light themes with clean, sleek developer aesthetics.
"""

LINEAR_DARK_THEME = """
QWidget {
    background-color: #0C0D0E;
    color: #ECEFF1;
    font-family: 'Segoe UI Variable Text', 'Segoe UI', -apple-system, BlinkMacSystemFont, 'Inter', sans-serif;
    font-size: 13px;
}

/* Card Containers */
QFrame.M3Card, QFrame.Card {
    background-color: #141618;
    border: 1px solid #232629;
    border-radius: 10px;
}

QFrame.M3CardElevated, QFrame.CardElevated {
    background-color: #181B1E;
    border: 1px solid #2A2E33;
    border-radius: 12px;
}

/* Section Titles & Labels */
QLabel.CardTitle {
    font-size: 14px;
    font-weight: 600;
    color: #FFFFFF;
    background: transparent;
}

QLabel.FieldLabel {
    font-size: 12px;
    font-weight: 600;
    color: #9CA3AF;
    background: transparent;
}

QLabel.HelperText {
    font-size: 11px;
    color: #8A919A;
    background: transparent;
}

/* Line Inputs */
QLineEdit {
    background-color: #16181B;
    border: 1px solid #272B2F;
    border-radius: 8px;
    padding: 8px 12px;
    font-size: 13px;
    color: #ECEFF1;
    selection-background-color: #10B981;
    selection-color: #042F2E;
}

QLineEdit:focus {
    background-color: #16181B;
    border: 1px solid #10B981;
}

QLineEdit:read-only {
    background-color: #121416;
    color: #6B7280;
    border-color: #1F2225;
}

/* Primary Button (Linear Emerald) */
QPushButton.PrimaryButton {
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #10B981, stop:1 #0E5C3D);
    color: #FFFFFF;
    font-size: 14px;
    font-weight: 700;
    border: 1px solid #10B981;
    border-radius: 8px;
    padding: 10px 24px;
}

QPushButton.PrimaryButton:hover {
    background: #059669;
    border-color: #059669;
}

QPushButton.PrimaryButton:pressed {
    background: #047857;
    border-color: #047857;
}

QPushButton.PrimaryButton:disabled {
    background: #1A1D20;
    color: #4B5563;
    border: 1px solid #23272C;
}

/* Tonal Button (Sleek Compact) */
QPushButton.TonalButton {
    background-color: #181B1E;
    color: #D1D5DB;
    font-size: 13px;
    font-weight: 600;
    border: 1px solid #2A2E33;
    border-radius: 8px;
    padding: 7px 14px;
}

QPushButton.TonalButton:hover {
    background-color: #22262B;
    border-color: #383D44;
    color: #FFFFFF;
}

QPushButton.TonalButton:pressed {
    background-color: #2B3138;
    border-color: #444A53;
}

QPushButton.TonalButton:disabled {
    background-color: #141618;
    color: #4B5563;
    border-color: #1F2327;
}

/* Outlined Button (Sleek Compact) */
QPushButton.OutlinedButton {
    background-color: #181B1E;
    color: #D1D5DB;
    font-size: 13px;
    font-weight: 600;
    border: 1px solid #2A2E33;
    border-radius: 8px;
    padding: 7px 14px;
}

QPushButton.OutlinedButton:hover {
    background-color: #22262B;
    border-color: #383D44;
    color: #FFFFFF;
}

QPushButton.OutlinedButton:pressed {
    background-color: #2B3138;
    border-color: #444A53;
}

QPushButton.OutlinedButton:disabled {
    background-color: #141618;
    color: #4B5563;
    border-color: #1F2327;
}

/* General / Fallback Buttons */
QPushButton {
    background-color: #181B1E;
    color: #D1D5DB;
    font-size: 13px;
    font-weight: 500;
    border: 1px solid #2A2E33;
    border-radius: 8px;
    padding: 7px 14px;
}

QPushButton:hover {
    background-color: #22262B;
    border-color: #383D44;
    color: #FFFFFF;
}

QPushButton:pressed {
    background-color: #2B3138;
}

/* Horizontal Pill Tabs (Linear / Shadcn) */
QTabWidget::pane {
    border: none;
    background: transparent;
}

QTabBar::tab {
    background-color: #141618;
    color: #8A919A;
    font-weight: 600;
    font-size: 13px;
    padding: 8px 18px;
    border: 1px solid #232629;
    border-radius: 8px;
    margin-right: 6px;
}

QTabBar::tab:selected {
    background-color: #22262B;
    color: #FFFFFF;
    border: 1px solid #383D45;
}

QTabBar::tab:hover:!selected {
    background-color: #1A1D20;
    color: #D1D5DB;
    border-color: #2C3035;
}

/* Progress Bar */
QProgressBar {
    background-color: #16181B;
    border: 1px solid #272B2F;
    border-radius: 6px;
    height: 8px;
    text-align: center;
}

QProgressBar::chunk {
    background-color: #10B981;
    border-radius: 5px;
}

/* Log Console */
QPlainTextEdit.LogConsole {
    background-color: #0A0B0C;
    color: #D1D5DB;
    font-family: 'JetBrains Mono', 'Cascadia Code', 'Consolas', monospace;
    font-size: 12px;
    border: 1px solid #232629;
    border-radius: 8px;
    padding: 10px;
    selection-background-color: #10B981;
    selection-color: #042F2E;
}

/* Scrollbars */
QScrollBar:vertical {
    border: none;
    background: transparent;
    width: 6px;
    margin: 0px;
}
QScrollBar::handle:vertical {
    background: #2A2E33;
    min-height: 24px;
    border-radius: 3px;
}
QScrollBar::handle:vertical:hover {
    background: #4B5563;
}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    height: 0px;
}

QScrollBar:horizontal {
    border: none;
    background: transparent;
    height: 6px;
    margin: 0px;
}
QScrollBar::handle:horizontal {
    background: #2A2E33;
    min-width: 24px;
    border-radius: 3px;
}
QScrollBar::handle:horizontal:hover {
    background: #4B5563;
}
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {
    width: 0px;
}

/* Footer Status Bar & Chips */
QFrame#footer_bar, QFrame.FooterBar {
    background-color: #0E1012;
    border-top: 1px solid #232629;
}

QFrame.EnvChip, QLabel.EnvChip {
    background-color: rgba(16, 185, 129, 0.12);
    color: #10B981;
    border: 1px solid rgba(16, 185, 129, 0.28);
    border-radius: 6px;
    padding: 4px 10px;
    font-size: 11px;
    font-weight: 600;
}

QToolTip {
    background-color: #181B1E;
    color: #FFFFFF;
    border: 1px solid #2A2E33;
    border-radius: 6px;
    padding: 5px 8px;
    font-size: 12px;
}
"""

LINEAR_LIGHT_THEME = """
QWidget {
    background-color: #F8F9FA;
    color: #1F2937;
    font-family: 'Segoe UI Variable Text', 'Segoe UI', -apple-system, BlinkMacSystemFont, 'Inter', sans-serif;
    font-size: 13px;
}

/* Card Containers */
QFrame.M3Card, QFrame.Card {
    background-color: #FFFFFF;
    border: 1px solid #E2E4E8;
    border-radius: 10px;
}

QFrame.M3CardElevated, QFrame.CardElevated {
    background-color: #FFFFFF;
    border: 1px solid #D5D8DF;
    border-radius: 12px;
}

/* Section Titles & Labels */
QLabel.CardTitle {
    font-size: 14px;
    font-weight: 600;
    color: #111827;
    background: transparent;
}

QLabel.FieldLabel {
    font-size: 12px;
    font-weight: 600;
    color: #4B5563;
    background: transparent;
}

QLabel.HelperText {
    font-size: 11px;
    color: #9CA3AF;
    background: transparent;
}

/* Line Inputs */
QLineEdit {
    background-color: #F4F5F7;
    border: 1px solid #E2E4E8;
    border-radius: 8px;
    padding: 8px 12px;
    font-size: 13px;
    color: #111827;
    selection-background-color: #10B981;
    selection-color: #FFFFFF;
}

QLineEdit:focus {
    background-color: #FFFFFF;
    border: 1px solid #10B981;
}

QLineEdit:read-only {
    background-color: #EBEDF0;
    color: #6B7280;
    border-color: #D5D8DF;
}

/* Primary Button (Linear Emerald) */
QPushButton.PrimaryButton {
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #10B981, stop:1 #0E5C3D);
    color: #FFFFFF;
    font-size: 14px;
    font-weight: 700;
    border: 1px solid #10B981;
    border-radius: 8px;
    padding: 10px 24px;
}

QPushButton.PrimaryButton:hover {
    background: #059669;
    border-color: #059669;
}

QPushButton.PrimaryButton:pressed {
    background: #047857;
    border-color: #047857;
}

QPushButton.PrimaryButton:disabled {
    background: #E5E7EB;
    color: #9CA3AF;
    border: 1px solid #D1D5DB;
}

/* Tonal Button (Sleek Compact) */
QPushButton.TonalButton {
    background-color: #FFFFFF;
    color: #374151;
    font-size: 13px;
    font-weight: 600;
    border: 1px solid #D5D8DF;
    border-radius: 8px;
    padding: 7px 14px;
}

QPushButton.TonalButton:hover {
    background-color: #F3F4F6;
    border-color: #C0C4CC;
    color: #111827;
}

QPushButton.TonalButton:pressed {
    background-color: #E5E7EB;
    border-color: #9CA3AF;
}

QPushButton.TonalButton:disabled {
    background-color: #F9FAFB;
    color: #9CA3AF;
    border-color: #E5E7EB;
}

/* Outlined Button (Sleek Compact) */
QPushButton.OutlinedButton {
    background-color: #FFFFFF;
    color: #374151;
    font-size: 13px;
    font-weight: 600;
    border: 1px solid #D5D8DF;
    border-radius: 8px;
    padding: 7px 14px;
}

QPushButton.OutlinedButton:hover {
    background-color: #F3F4F6;
    border-color: #C0C4CC;
    color: #111827;
}

QPushButton.OutlinedButton:pressed {
    background-color: #E5E7EB;
    border-color: #9CA3AF;
}

QPushButton.OutlinedButton:disabled {
    background-color: #F9FAFB;
    color: #9CA3AF;
    border-color: #E5E7EB;
}

/* General / Fallback Buttons */
QPushButton {
    background-color: #FFFFFF;
    color: #374151;
    font-size: 13px;
    font-weight: 500;
    border: 1px solid #D5D8DF;
    border-radius: 8px;
    padding: 7px 14px;
}

QPushButton:hover {
    background-color: #F3F4F6;
    border-color: #C0C4CC;
    color: #111827;
}

QPushButton:pressed {
    background-color: #E5E7EB;
}

/* Horizontal Pill Tabs (Linear / Shadcn) */
QTabWidget::pane {
    border: none;
    background: transparent;
}

QTabBar::tab {
    background-color: #F3F4F6;
    color: #6B7280;
    font-weight: 600;
    font-size: 13px;
    padding: 8px 18px;
    border: 1px solid #E5E7EB;
    border-radius: 8px;
    margin-right: 6px;
}

QTabBar::tab:selected {
    background-color: #FFFFFF;
    color: #111827;
    border: 1px solid #D1D5DB;
}

QTabBar::tab:hover:!selected {
    background-color: #EAECEF;
    color: #1F2937;
    border-color: #D1D5DB;
}

/* Progress Bar */
QProgressBar {
    background-color: #E5E7EB;
    border: none;
    border-radius: 6px;
    height: 8px;
    text-align: center;
}

QProgressBar::chunk {
    background-color: #10B981;
    border-radius: 5px;
}

/* Log Console */
QPlainTextEdit.LogConsole {
    background-color: #1A1D20;
    color: #E5E7EB;
    font-family: 'JetBrains Mono', 'Cascadia Code', 'Consolas', monospace;
    font-size: 12px;
    border: 1px solid #33363F;
    border-radius: 8px;
    padding: 10px;
    selection-background-color: #10B981;
    selection-color: #042F2E;
}

/* Scrollbars */
QScrollBar:vertical {
    border: none;
    background: transparent;
    width: 6px;
    margin: 0px;
}
QScrollBar::handle:vertical {
    background: #D1D5DB;
    min-height: 24px;
    border-radius: 3px;
}
QScrollBar::handle:vertical:hover {
    background: #9CA3AF;
}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    height: 0px;
}

QScrollBar:horizontal {
    border: none;
    background: transparent;
    height: 6px;
    margin: 0px;
}
QScrollBar::handle:horizontal {
    background: #D1D5DB;
    min-width: 24px;
    border-radius: 3px;
}
QScrollBar::handle:horizontal:hover {
    background: #9CA3AF;
}
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {
    width: 0px;
}

/* Footer Status Bar & Chips */
QFrame#footer_bar, QFrame.FooterBar {
    background-color: #ECEFF2;
    border-top: 1px solid #E2E4E8;
}

QFrame.EnvChip, QLabel.EnvChip {
    background-color: rgba(16, 185, 129, 0.12);
    color: #059669;
    border: 1px solid rgba(16, 185, 129, 0.28);
    border-radius: 6px;
    padding: 4px 10px;
    font-size: 11px;
    font-weight: 600;
}

QToolTip {
    background-color: #FFFFFF;
    color: #111827;
    border: 1px solid #D1D5DB;
    border-radius: 6px;
    padding: 5px 8px;
    font-size: 12px;
}
"""

# Backward compatibility aliases
M3_DARK_THEME = LINEAR_DARK_THEME
M3_LIGHT_THEME = LINEAR_LIGHT_THEME

__all__ = [
    "LINEAR_DARK_THEME",
    "LINEAR_LIGHT_THEME",
    "M3_DARK_THEME",
    "M3_LIGHT_THEME",
]
