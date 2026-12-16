"""PyFlame Colors Module.

Script Version: 3.1.0
URL: http://www.github.com/khanrahan/
Creation Date: 10.28.26
Update Date: 12.14.26

Description:
    This module provides centralized color constants for PyFlame UI styling.

Credits:
    All the credit goes to Mike Vaglienty and his incredible PyFlame Library
    that he has very generously shared with us. You can find more information
    about the library and its usage at http://logik-portal.com/#pyflame/
"""

from dataclasses import dataclass

from PySide6 import QtGui


@dataclass(frozen=True)
class PyFlameColor:
    """An RGB color, usable in Qt stylesheets and when painting.

    In an f-string it gives the stylesheet form, e.g. 'rgb(71, 71, 71)'.

    Attributes:
        red: Red channel, 0 to 255.
        green: Green channel, 0 to 255.
        blue: Blue channel, 0 to 255.
    """

    red: int
    green: int
    blue: int

    def __str__(self) -> str:
        """Return the color as stylesheet text, e.g. 'rgb(71, 71, 71)'."""
        return f'rgb({self.red}, {self.green}, {self.blue})'

    @property
    def hex(self) -> str:
        """The color as hex, e.g. '#474747'."""
        return f'#{self.red:02x}{self.green:02x}{self.blue:02x}'

    @property
    def qcolor(self) -> QtGui.QColor:
        """A new QColor of the color, for use with QPainter."""
        return QtGui.QColor(self.red, self.green, self.blue)


class PyFlameColors:
    """Centralized color constants for PyFlame UI styling.

    Each is a PyFlameColor, which gives its stylesheet form in an f-string.
    Colors are organized by usage category.
    """

    # Text colors
    TEXT_PRIMARY = PyFlameColor(154, 154, 154)  # Main text color
    TEXT_SECONDARY = PyFlameColor(106, 106, 106)  # Disabled/secondary text
    TEXT_BRIGHT = PyFlameColor(190, 190, 190)  # Bright text (blue buttons)
    TEXT_HOVER = PyFlameColor(159, 159, 159)  # Hover state text
    TEXT_DISABLED = PyFlameColor(116, 116, 116)  # Disabled text
    TEXT_SELECTED = PyFlameColor(217, 217, 217)  # Selected/checked text
    TEXT_TOOLTIP = PyFlameColor(170, 170, 170)  # Tooltip text
    TEXT_ALTERNATE = PyFlameColor(137, 137, 137)  # Alternate text color
    TEXT_PRESSED = PyFlameColor(187, 187, 187)  # Pressed state text
    TEXT_TABLE_HEADER = PyFlameColor(177, 177, 177)  # Table header text

    # Background colors
    BG_DARK = PyFlameColor(58, 58, 58)  # Dark background
    BG_DARKER = PyFlameColor(36, 36, 36)  # Darker background
    BG_DARKEST = PyFlameColor(33, 33, 33)  # Darkest background
    BG_MEDIUM = PyFlameColor(71, 71, 71)  # Medium background
    BG_PRESSED = PyFlameColor(66, 66, 66)  # Pressed background
    BG_DISABLED = PyFlameColor(55, 55, 55)  # Disabled background
    BG_BLUE = PyFlameColor(0, 110, 175)  # Blue button background
    BG_SELECTED = PyFlameColor(58, 69, 81)  # Selected item background
    BG_WIDGET = PyFlameColor(45, 55, 68)  # Widget background
    BG_WIDGET_LIGHT = PyFlameColor(55, 65, 75)  # Light widget background
    BG_LINEEDIT = PyFlameColor(55, 62, 71)  # LineEdit background
    BG_LINEEDIT_FOCUS = PyFlameColor(73, 86, 99)  # LineEdit focus background
    BG_LINEEDIT_PRESSED = PyFlameColor(71, 78, 88)  # LineEdit pressed background
    BG_LABEL = PyFlameColor(30, 30, 30)  # Label background
    BG_TABLE_HEADER = PyFlameColor(19, 21, 23)  # Table header background
    BG_LIST = PyFlameColor(42, 42, 42)  # List rows
    BG_LIST_ALTERNATE = PyFlameColor(45, 45, 45)  # List alternate rows
    BG_TEXT_EDIT = PyFlameColor(28, 28, 28)  # Read-only TextEdit background

    # Border colors
    BORDER_HOVER = PyFlameColor(90, 90, 90)  # Hover border
    BORDER_LABEL = PyFlameColor(40, 40, 40)  # Label border
    BORDER_ACCENT = PyFlameColor(44, 54, 68)  # Accent border
    BORDER_CHECKED = PyFlameColor(50, 101, 173)  # Checked border
    BORDER_TEXT_EDIT = PyFlameColor(55, 55, 55)  # Read-only TextEdit border

    # Selection colors
    SELECTION_TEXT = PyFlameColor(38, 38, 38)  # Selection text
    SELECTION_BG = PyFlameColor(184, 177, 167)  # Selection background

    # Scroll bar colors
    SCROLLBAR_BG = PyFlameColor(49, 49, 49)  # Scroll bar background
    SCROLLBAR_HANDLE = PyFlameColor(17, 17, 17)  # Scroll bar handle

    # Slider colors
    SLIDER_BAR_BG = PyFlameColor(39, 45, 53)  # Slider progress bar background
    SLIDER_BAR_HANDLE = PyFlameColor(102, 102, 102)  # Slider progress bar handle

    # Ribbon colors
    RIBBON_BG_SOURCE = PyFlameColor(6, 56, 52)  # Source FX ribbon unchecked
    RIBBON_BG_SOURCE_CHECKED = PyFlameColor(17, 90, 82)  # Source FX ribbon checked
    RIBBON_BG_DISABLED = PyFlameColor(50, 50, 50)  # Ribbon disabled gradient stop
    RIBBON_TEXT_BUTTON = PyFlameColor(171, 171, 171)  # Ribbon button text
    RIBBON_TEXT_BUTTON_CHECKED = PyFlameColor(221, 221, 221)  # Ribbon checked text
    RIBBON_TEXT_LABEL = PyFlameColor(174, 174, 174)  # Ribbon effect name text
    RIBBON_TEXT_DISABLED = PyFlameColor(109, 109, 109)  # Ribbon disabled text

    # Window bar colors, for PyFlameWindowMessage and PyFlameWindowProgress
    WINDOW_BAR_GOLD = PyFlameColor(200, 172, 30)  # Gold window bar (error)
    WINDOW_BAR_GREEN = PyFlameColor(0, 180, 13)  # Green window bar
    WINDOW_BAR_RED = PyFlameColor(200, 29, 29)  # Red window bar
    WINDOW_BAR_TEAL = PyFlameColor(14, 110, 106)  # Teal window bar
    WINDOW_BAR_YELLOW = PyFlameColor(251, 181, 73)  # Yellow window bar
