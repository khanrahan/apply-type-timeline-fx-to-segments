"""
Script Name: Apply Type TimelineFX to Segments
Written By: Kieran Hanrahan

Script Version: 1.0.0
Flame Version: 2026

URL: http://github.com/khanrahan/apply-type-timelinefx-to-segments

Creation Date:
Update Date:

Description:

    Find specific segments in the selected sequences then apply Type TimelineFX
    and load Type setups based on a token pattern.

    Put simply... its for loading Type setups in bulk!

Menus:

    Right-click selected items on the Desktop --> Apply... --> Type TimelineFX
        to Segments
    Right-click selected items in the Media Panel --> Apply... --> Type
        TimelineFX to Segments

To Install:

    For all users, copy this file to:
    /opt/Autodesk/shared/python/

    For a specific user on Linux, copy this file to:
    /home/<user_name>/flame/python/

    For a specific user on Mac, copy this file to:
    /Users/<user_name>/Library/Preferences/Autodesk/flame/python/
"""

import datetime as dt
import os
import re
import xml.etree.ElementTree as Etree
from functools import partial
from typing import Any, Callable, NamedTuple, Optional, Union

import flame
from PySide6 import QtCore, QtGui, QtWidgets

TITLE = 'Apply Type TimelineFX to Segments'
VERSION_INFO = (1, 0, 0)
VERSION = '.'.join([str(num) for num in VERSION_INFO])
TITLE_VERSION = f'{TITLE} v{VERSION}'
MESSAGE_PREFIX = '[PYTHON]'

DEFAULT_PATTERN = 'type/flame/<name>.type_node'
PRESET_FOLDER = '~/.config/apply-type-timelinefx-to-segments'
XML = 'apply_type_timeline_fx_to_segments.xml'


class FlameColors:
    """Centralized color constants for Flame UI styling.

    Provides RGB color values as formatted strings for use in Qt stylesheets.
    Colors are organized by usage category.
    """

    # Text colors
    TEXT_PRIMARY = 'rgb(154, 154, 154)'  # Main text color
    TEXT_SECONDARY = 'rgb(106, 106, 106)'  # Disabled/secondary text
    TEXT_BRIGHT = 'rgb(190, 190, 190)'  # Bright text (blue buttons)
    TEXT_HOVER = 'rgb(159, 159, 159)'  # Hover state text
    TEXT_DISABLED = 'rgb(116, 116, 116)'  # Disabled text
    TEXT_SELECTED = 'rgb(217, 217, 217)'  # Selected/checked text
    TEXT_TOOLTIP = 'rgb(170, 170, 170)'  # Tooltip text
    TEXT_ALTERNATE = 'rgb(137, 137, 137)'  # Alternate text color
    TEXT_PRESSED = 'rgb(187, 187, 187)'  # Pressed state text
    TEXT_TABLE_HEADER = 'rgb(177, 177, 177)'  # Table header text

    # Background colors
    BG_DARK = 'rgb(58, 58, 58)'  # Dark background
    BG_DARKER = 'rgb(36, 36, 36)'  # Darker background
    BG_DARKEST = 'rgb(33, 33, 33)'  # Darkest background
    BG_MEDIUM = 'rgb(71, 71, 71)'  # Medium background
    BG_PRESSED = 'rgb(66, 66, 66)'  # Pressed background
    BG_DISABLED = 'rgb(55, 55, 55)'  # Disabled background
    BG_BLUE = 'rgb(0, 110, 175)'  # Blue button background
    BG_SELECTED = 'rgb(58, 69, 81)'  # Selected item background
    BG_WIDGET = 'rgb(45, 55, 68)'  # Widget background
    BG_WIDGET_LIGHT = 'rgb(55, 65, 75)'  # Light widget background
    BG_LINEEDIT = 'rgb(55, 62, 71)'  # LineEdit background
    BG_LINEEDIT_FOCUS = 'rgb(73, 86, 99)'  # LineEdit focus background
    BG_LINEEDIT_PRESSED = 'rgb(71, 78, 88)'  # LineEdit pressed background
    BG_LABEL = 'rgb(30, 30, 30)'  # Label background
    BG_TABLE_HEADER = 'rgb(19, 21, 23)'  # Table header background

    # Border colors
    BORDER_HOVER = 'rgb(90, 90, 90)'  # Hover border
    BORDER_LABEL = 'rgb(40, 40, 40)'  # Label border
    BORDER_ACCENT = 'rgb(44, 54, 68)'  # Accent border
    BORDER_CHECKED = 'rgb(50, 101, 173)'  # Checked border

    # Selection colors
    SELECTION_TEXT = 'rgb(38, 38, 38)'  # Selection text
    SELECTION_BG = 'rgb(184, 177, 167)'  # Selection background


class FlameButton(QtWidgets.QPushButton):
    """Custom Flame Button Widget.

    A custom push button widget with Flame-style theming that executes a
    callback function when clicked. The widget supports two color styles:
    normal (grey background) and blue (blue background). The widget is
    non-focusable and maintains a consistent height across all instances.

    Examples:
        Basic usage:
            >>> def do_something():
            ...     print('Button clicked')
            >>> button = FlameButton('Click Me', do_something)

        With blue color:
            >>> button = FlameButton(
            ...     'Click Me', do_something, button_color='blue')

        With custom width:
            >>> button = FlameButton(
            ...     'Click Me', do_something, button_width=200)

        With custom width and max width:
            >>> button = FlameButton(
            ...     'Click Me', do_something,
            ...     button_width=200, button_max_width=400)
    """

    _BUTTON_COLORS = ('normal', 'blue')
    _DEFAULT_HEIGHT = 28
    _DEFAULT_WIDTH = 150
    _DEFAULT_MAX_WIDTH = 150

    # Stylesheet constants
    _STYLESHEET_NORMAL = f"""
        QPushButton {{
            color: {FlameColors.TEXT_PRIMARY};
            background-color: {FlameColors.BG_DARK};
            border: none;
            font: 14px 'Discreet'}}
        QPushButton:hover {{
            border: 1px solid {FlameColors.BORDER_HOVER}}}
        QPushButton:pressed {{
            color: {FlameColors.TEXT_HOVER};
            background-color: {FlameColors.BG_PRESSED};
            border: 1px solid {FlameColors.BORDER_HOVER}}}
        QPushButton:disabled {{
            color: {FlameColors.TEXT_DISABLED};
            background-color: {FlameColors.BG_DARK};
            border: none}}
        QToolTip {{
            color: {FlameColors.TEXT_TOOLTIP};
            background-color: {FlameColors.BG_MEDIUM};
            border: 10px solid {FlameColors.BG_MEDIUM}}}"""

    _STYLESHEET_BLUE = f"""
        QPushButton {{
            color: {FlameColors.TEXT_BRIGHT};
            background-color: {FlameColors.BG_BLUE};
            border: none;
            font: 12px 'Discreet'}}
        QPushButton:hover {{
            border: 1px solid {FlameColors.BORDER_HOVER}}}
        QPushButton:pressed {{
            color: {FlameColors.TEXT_HOVER};
            border: 1px solid {FlameColors.BORDER_HOVER}}}
        QPushButton:disabled {{
            color: {FlameColors.TEXT_DISABLED};
            background-color: {FlameColors.BG_DARK};
            border: none}}
        QToolTip {{
            color: {FlameColors.TEXT_TOOLTIP};
            background-color: {FlameColors.BG_MEDIUM};
            border: 10px solid {FlameColors.BG_MEDIUM}}}"""

    def __init__(
            self,
            button_name: str,
            connect: Callable[[], None],
            button_color: str = 'normal',
            button_width: Optional[int] = None,
            button_max_width: Optional[int] = None
    ) -> None:
        """Initialize the FlameButton instance.

        Validates all parameters, applies default values if not provided, and
        initializes the widget properties with Flame-themed styling. The widget
        is configured as a non-focusable push button that executes a callback
        function when clicked.

        Args:
            button_name: Text to display on the button. Must be a non-empty
                string.
            connect: Callback function to execute when the button is clicked.
                Must be callable and cannot be None. The function should take
                no arguments.
            button_color: Style color for the button. Must be one of: 'normal'
                or 'blue'. Defaults to 'normal'. The 'normal' style uses a grey
                background, while 'blue' uses a blue background with slightly
                different font size.
            button_width: Minimum width of the button in pixels. If None,
                defaults to 150. Must be a positive integer.
            button_max_width: Maximum width of the button in pixels. If None,
                defaults to 150. Must be a positive integer and must be >=
                button_width.

        Raises:
            TypeError: If button_name is not a string, if connect is None or
                not callable, if button_color is not a string, or if
                button_width or button_max_width are not integers (when
                provided).
            ValueError: If button_name is empty, if button_color is not one of
                the allowed values, if button_width or button_max_width are not
                positive (when provided), or if button_width >
                button_max_width.
        """
        super().__init__()

        # Use default values if not provided
        if button_width is None:
            button_width = FlameButton._DEFAULT_WIDTH
        if button_max_width is None:
            button_max_width = FlameButton._DEFAULT_MAX_WIDTH

        # Validate parameters
        self._check_button_name(button_name)
        self._check_button_color(button_color)
        self._check_button_width(button_width)
        self._check_button_max_width(button_max_width)
        self._check_button_width_constraints(button_width, button_max_width)
        self._check_connect(connect)

        # Stylesheet mapping for button colors
        self._stylesheets = {
            'normal': FlameButton._STYLESHEET_NORMAL,
            'blue': FlameButton._STYLESHEET_BLUE
        }

        # Dimensions
        self.setMinimumSize(QtCore.QSize(button_width, self._DEFAULT_HEIGHT))
        self.setMaximumSize(QtCore.QSize(button_max_width, self._DEFAULT_HEIGHT))

        # Focus policy
        self.setFocusPolicy(QtCore.Qt.NoFocus)

        # Text
        self.setText(button_name)

        # Signal connection
        self.clicked.connect(connect)

        # Stylesheet
        self.setStyleSheet(
            self._stylesheets.get(button_color, self._stylesheets['normal']))

    def _check_button_name(self, button_name: str) -> None:
        """Validate button_name parameter.

        Args:
            button_name: Button text to validate.

        Raises:
            TypeError: If button_name is not a string.
            ValueError: If button_name is empty.
        """
        if not isinstance(button_name, str):
            raise TypeError(
                f'button_name must be a string, got {type(button_name).__name__}')
        if not button_name:
            raise ValueError('button_name cannot be empty')

    def _check_connect(self, connect: Callable[[], None]) -> None:
        """Validate connect parameter.

        Args:
            connect: Callback function to validate.

        Raises:
            TypeError: If connect is None or not callable.
        """
        if connect is None:
            raise TypeError('connect cannot be None')
        if not callable(connect):
            raise TypeError(
                f'connect must be callable, got {type(connect).__name__}')

    def _check_button_color(self, button_color: str) -> None:
        """Validate button_color parameter.

        Args:
            button_color: Button color to validate.

        Raises:
            TypeError: If button_color is not a string.
            ValueError: If button_color is not one of the allowed values.
        """
        if not isinstance(button_color, str):
            raise TypeError(
                f'button_color must be a string, got {type(button_color).__name__}')
        if button_color not in FlameButton._BUTTON_COLORS:
            raise ValueError(
                f'button_color must be one of: '
                f'{", ".join(FlameButton._BUTTON_COLORS)}. '
                f'Got {button_color}')

    def _check_button_width(self, button_width: int) -> None:
        """Validate button_width parameter.

        Args:
            button_width: Button width to validate.

        Raises:
            TypeError: If button_width is not an integer.
            ValueError: If button_width is not positive.
        """
        if not isinstance(button_width, int):
            raise TypeError(
                f'button_width must be an integer, got {type(button_width).__name__}')
        if button_width <= 0:
            raise ValueError(
                f'button_width must be positive, got {button_width}')

    def _check_button_max_width(self, button_max_width: int) -> None:
        """Validate button_max_width parameter.

        Args:
            button_max_width: Button maximum width to validate.

        Raises:
            TypeError: If button_max_width is not an integer.
            ValueError: If button_max_width is not positive.
        """
        if not isinstance(button_max_width, int):
            raise TypeError(
                f'button_max_width must be an integer, '
                f'got {type(button_max_width).__name__}')
        if button_max_width <= 0:
            raise ValueError(
                f'button_max_width must be positive, got {button_max_width}')

    def _check_button_width_constraints(
            self, button_width: int, button_max_width: int) -> None:
        """Validate button width constraint relationship.

        Args:
            button_width: Button width to validate.
            button_max_width: Button maximum width to validate.

        Raises:
            ValueError: If button_width > button_max_width.
        """
        if button_width > button_max_width:
            raise ValueError(
                f'button_width ({button_width}) must be <= button_max_width '
                f'({button_max_width})')


class FlameLabel(QtWidgets.QLabel):
    """Custom Flame Label Widget.

    A custom label widget with Flame-style theming that displays text with
    customizable styling. The widget supports three style types: normal,
    underline (centered text with bottom border), and background (with
    background color and padding). The widget is non-focusable and maintains
    a consistent height across all instances.

    Examples:
        Basic usage:
            >>> label = FlameLabel('Label Name')

        With underline style:
            >>> label = FlameLabel('Section Title', 'underline')

        With background style and custom width:
            >>> label = FlameLabel('Header', 'background', 300)

        Custom width only:
            >>> label = FlameLabel('Label Text', label_width=250)
    """
    _DEFAULT_WIDTH = 150
    _LABEL_TYPES = ('normal', 'underline', 'background')
    _MINIMUM_HEIGHT = 28

    # Stylesheet constants
    _STYLESHEET_NORMAL = f"""
        QLabel {{
            color: {FlameColors.TEXT_PRIMARY};
            font: 14px 'Discreet'}}
        QLabel:disabled {{
            color: {FlameColors.TEXT_SECONDARY}}}"""

    _STYLESHEET_UNDERLINE = f"""
        QLabel {{
            color: {FlameColors.TEXT_PRIMARY};
            border-bottom: 1px inset {FlameColors.BORDER_LABEL};
            font: 14px 'Discreet'}}
        QLabel:disabled {{
            color: {FlameColors.TEXT_SECONDARY}}}"""

    _STYLESHEET_BACKGROUND = f"""
        QLabel {{
            color: {FlameColors.TEXT_PRIMARY};
            background-color: {FlameColors.BG_LABEL};
            padding-left: 5px;
            font: 14px 'Discreet'}}
        QLabel:disabled {{
            color: {FlameColors.TEXT_SECONDARY}}}"""

    def __init__(
            self,
            label_name: str,
            label_type: str = 'normal',
            label_width: Optional[int] = None
    ) -> None:
        """Initialize the FlameLabel instance.

        Validates all parameters, applies default values if not provided, and
        initializes the widget properties with Flame-themed styling.

        Args:
            label_name: Text to display in the label. Must be a non-empty
                string.
            label_type: Style type for the label. Must be one of: 'normal',
                'underline', or 'background'. Defaults to 'normal'. The
                'underline' type centers the text and adds a bottom border.
                The 'background' type adds a background color and left padding.
            label_width: Minimum width of the label in pixels. If None,
                defaults to 150. Must be a positive integer.

        Raises:
            TypeError: If label_name is not a string, if label_type is not a
                string, or if label_width is not an integer (when provided).
            ValueError: If label_name is empty, if label_type is not one of the
                allowed values, or if label_width is not positive (when
                provided).
        """
        super().__init__()

        # Validate parameters
        self._check_label_name(label_name)
        self._check_label_type(label_type)

        # Use default value if not provided
        if label_width is None:
            label_width = FlameLabel._DEFAULT_WIDTH
        self._check_label_width(label_width)

        # Stylesheet mapping for label types
        self._stylesheets = {
            'normal': FlameLabel._STYLESHEET_NORMAL,
            'underline': FlameLabel._STYLESHEET_UNDERLINE,
            'background': FlameLabel._STYLESHEET_BACKGROUND
        }

        # Dimensions
        self.setMinimumSize(label_width, self._MINIMUM_HEIGHT)
        self.setMaximumHeight(self._MINIMUM_HEIGHT)

        # Focus policy
        self.setFocusPolicy(QtCore.Qt.NoFocus)

        # Text
        self.setText(label_name)

        # Alignment (only for underline type)
        if label_type == 'underline':
            self.setAlignment(QtCore.Qt.AlignCenter)

        # Stylesheet
        self.setStyleSheet(
            self._stylesheets.get(label_type, self._stylesheets['normal']))

    def _check_label_name(self, label_name: str) -> None:
        """Validate label_name parameter.

        Args:
            label_name: Label text to validate.

        Raises:
            TypeError: If label_name is not a string.
            ValueError: If label_name is empty.
        """
        if not isinstance(label_name, str):
            raise TypeError(
                f'label_name must be a string, got {type(label_name).__name__}')
        if not label_name:
            raise ValueError('label_name cannot be empty')

    def _check_label_type(self, label_type: str) -> None:
        """Validate label_type parameter.

        Args:
            label_type: Label type to validate.

        Raises:
            TypeError: If label_type is not a string.
            ValueError: If label_type is not one of the allowed values.
        """
        if not isinstance(label_type, str):
            raise TypeError(
                f'label_type must be a string, got {type(label_type).__name__}')
        if label_type not in FlameLabel._LABEL_TYPES:
            raise ValueError(
                f'label_type must be one of: {", ".join(FlameLabel._LABEL_TYPES)}. '
                f'Got {label_type}')

    def _check_label_width(self, label_width: int) -> None:
        """Validate label_width parameter.

        Args:
            label_width: Label width to validate.

        Raises:
            TypeError: If label_width is not an integer.
            ValueError: If label_width is not positive.
        """
        if not isinstance(label_width, int):
            raise TypeError(
                f'label_width must be an integer, got {type(label_width).__name__}')
        if label_width <= 0:
            raise ValueError(
                f'label_width must be positive, got {label_width}')


class FlameLineEdit(QtWidgets.QLineEdit):
    """Custom Flame Line Edit Widget.

    A custom line edit widget with Flame-style theming that provides a
    text input field with customizable width constraints. The widget supports
    focus highlighting and hover effects, and is designed to integrate
    seamlessly with Flame's UI styling.

    Examples:
        Basic usage:
            >>> line_edit = FlameLineEdit('Some text here')

        With custom width:
            >>> line_edit = FlameLineEdit('Enter value', width=300)

        With custom width and max width:
            >>> line_edit = FlameLineEdit(
            ...     'Enter value', width=200, max_width=500)

    Note:
        The main window should include this for proper focus behavior:
        window.setFocusPolicy(QtCore.Qt.StrongFocus)
    """

    _DEFAULT_MAX_WIDTH = 2000
    _DEFAULT_WIDTH = 150
    _MINIMUM_HEIGHT = 28
    _STYLESHEET = f"""
        QLineEdit {{
            color: {FlameColors.TEXT_PRIMARY};
            background-color: {FlameColors.BG_WIDGET_LIGHT};
            selection-color: {FlameColors.SELECTION_TEXT};
            selection-background-color: {FlameColors.SELECTION_BG};
            border: 1px solid {FlameColors.BG_WIDGET_LIGHT};
            padding-left: 5px;
            font: 14px 'Discreet'}}
        QLineEdit:focus {{
            background-color: {FlameColors.BG_LINEEDIT_FOCUS}}}
        QLineEdit:hover {{
            border: 1px solid {FlameColors.BORDER_HOVER}}}
        QLineEdit:disabled {{
            color: {FlameColors.TEXT_SECONDARY};
            background-color: {FlameColors.BG_DISABLED};
            border: 1px solid {FlameColors.BG_DISABLED}}}
        QToolTip {{
            color: {FlameColors.TEXT_TOOLTIP};
            background-color: {FlameColors.BG_MEDIUM};
            border: none}}"""

    def _check_text(self, text: str) -> None:
        """Validate text parameter.

        Args:
            text: Text string to validate.

        Raises:
            TypeError: If text is not a string.
        """
        if not isinstance(text, str):
            raise TypeError(
                f'text must be a string, got {type(text).__name__}')

    def _check_width(self, width: int) -> None:
        """Validate width parameter.

        Args:
            width: Widget width to validate.

        Raises:
            TypeError: If width is not an integer.
            ValueError: If width is not positive.
        """
        if not isinstance(width, int):
            raise TypeError(
                f'width must be an integer, got {type(width).__name__}')
        if width <= 0:
            raise ValueError(
                f'width must be positive, got {width}')

    def _check_max_width(self, max_width: int) -> None:
        """Validate max_width parameter.

        Args:
            max_width: Maximum widget width to validate.

        Raises:
            TypeError: If max_width is not an integer.
            ValueError: If max_width is not positive.
        """
        if not isinstance(max_width, int):
            raise TypeError(
                f'max_width must be an integer, got {type(max_width).__name__}')
        if max_width <= 0:
            raise ValueError(
                f'max_width must be positive, got {max_width}')

    def _check_width_constraints(self, width: int, max_width: int) -> None:
        """Validate width constraint relationship.

        Args:
            width: Widget width to validate.
            max_width: Maximum widget width to validate.

        Raises:
            ValueError: If width > max_width.
        """
        if width > max_width:
            raise ValueError(
                f'width ({width}) must be <= max_width ({max_width})')

    def __init__(
            self,
            text: str,
            width: Optional[int] = None,
            max_width: Optional[int] = None
    ) -> None:
        """Initialize the FlameLineEdit instance.

        Validates all parameters, applies default values if not provided, and
        initializes the widget properties with Flame-themed styling. The widget
        is configured as an editable line edit with click focus policy.

        Args:
            text: Initial text to display in the line edit widget. Can be an
                empty string.
            width: Minimum width of the widget in pixels. If None, defaults to
                150. Must be a positive integer.
            max_width: Maximum width of the widget in pixels. If None, defaults
                to 2000. Must be a positive integer and must be >= width.

        Raises:
            TypeError: If text is not a string, or if width or max_width are
                not integers (when provided).
            ValueError: If width or max_width are not positive (when provided),
                or if width > max_width.
        """
        super().__init__()

        # Use default values if not provided
        if width is None:
            width = FlameLineEdit._DEFAULT_WIDTH
        if max_width is None:
            max_width = FlameLineEdit._DEFAULT_MAX_WIDTH

        # Validate parameters
        self._check_text(text)
        self._check_width(width)
        self._check_max_width(max_width)
        self._check_width_constraints(width, max_width)

        # Dimensions
        self.setMinimumHeight(self._MINIMUM_HEIGHT)
        self.setMinimumWidth(width)
        self.setMaximumWidth(max_width)

        # Focus policy
        self.setFocusPolicy(QtCore.Qt.ClickFocus)

        # Text
        self.setText(text)

        # Stylesheet
        self.setStyleSheet(self._STYLESHEET)


class FlameLineEditFileBrowse(QtWidgets.QLineEdit):
    """Custom Flame Clickable Line Edit Widget with File Browser.

    A custom line edit widget with Flame-style theming that displays a file
    or directory path and opens a file browser dialog when clicked. The widget
    is read-only and provides visual feedback when pressed. When a file or
    directory is selected from the browser, the widget's text is updated with
    the selected path.

    Examples:
        Basic usage with file filter:
            >>> line_edit = FlameLineEditFileBrowse('Python (*.py)')

        With initial file path:
            >>> line_edit = FlameLineEditFileBrowse(
            ...     'Python (*.py)', file_path='/opt/Autodesk')

        Directory browser:
            >>> line_edit = FlameLineEditFileBrowse('dir')

        All files filter:
            >>> line_edit = FlameLineEditFileBrowse('All Files (*)')
    """

    # Stylesheet constants
    _NORMAL_STYLESHEET = f"""
        QLineEdit {{
            color: {FlameColors.TEXT_ALTERNATE};
            background-color: {FlameColors.BG_LINEEDIT};
            font: 14px 'Discreet'}}
        QLineEdit:disabled {{
            color: {FlameColors.TEXT_SECONDARY};
            background-color: {FlameColors.BG_DISABLED}}}"""

    _PRESSED_STYLESHEET = f"""
        QLineEdit {{
            color: {FlameColors.TEXT_PRESSED};
            background-color: {FlameColors.BG_LINEEDIT_PRESSED};
            font: 14px 'Discreet'}}
        QLineEdit:disabled {{
            color: {FlameColors.TEXT_SECONDARY};
            background-color: {FlameColors.BG_DISABLED}}}"""

    # Type hints for instance attributes
    filter_type: str

    clicked = QtCore.Signal()

    def __init__(
            self,
            filter_type: str,
            file_path: str = '',
    ) -> None:
        """Initialize the FlameLineEditFileBrowse instance.

        Validates all parameters, stores instance variables, and initializes
        the widget properties with Flame-themed styling. The widget is
        configured as read-only and clickable, opening a file browser dialog
        when clicked.

        Args:
            filter_type: File filter type string for the file browser dialog.
                If set to 'dir', the browser will select directories instead
                of files. For file selection, use a filter string like
                'Python (*.py)' or 'All Files (*)'. Must be a non-empty string.
            file_path: Initial file or directory path to display in the widget.
                Defaults to an empty string. If provided, the widget will
                display this path and the file browser will open to the parent
                directory of this path (if it exists).

        Raises:
            TypeError: If filter_type or file_path are not strings.
            ValueError: If filter_type is empty.
        """
        super().__init__()

        # Validate parameters
        self._check_filter_type(filter_type)
        self._check_file_path(file_path)

        # Store instance variables
        self.filter_type = filter_type

        # Initialize widget properties
        self.setText(file_path)
        self.setMinimumHeight(28)
        self.setReadOnly(True)
        self.setFocusPolicy(QtCore.Qt.NoFocus)

        # Connect signals
        self.clicked.connect(self.file_browse)

        # Apply stylesheet
        self.setStyleSheet(self._NORMAL_STYLESHEET)

    def _check_filter_type(self, filter_type: str) -> None:
        """Validate filter_type parameter.

        Args:
            filter_type: File filter type string to validate.

        Raises:
            TypeError: If filter_type is not a string.
            ValueError: If filter_type is empty.
        """
        if not isinstance(filter_type, str):
            raise TypeError(
                f'filter_type must be a string, got {type(filter_type).__name__}')
        if not filter_type:
            raise ValueError('filter_type cannot be empty')

    def _check_file_path(self, file_path: str) -> None:
        """Validate file_path parameter.

        Args:
            file_path: File path string to validate.

        Raises:
            TypeError: If file_path is not a string.
        """
        if not isinstance(file_path, str):
            raise TypeError(
                f'file_path must be a string, got {type(file_path).__name__}')

    def mousePressEvent(self, event: QtGui.QMouseEvent) -> None:  # noqa: N802 pylint: disable=invalid-name
        """Handle mouse press event on QLineEdit.

        Visually change the widget when the user clicks on it, before the
        clicked signal is emitted.

        Args:
            event: The mouse press event.

        Notes:
            Events occur before signals are emitted, so we need to set the
            stylesheet before emitting the clicked signal.  This is why this
            could not be accomplished in the stylesheet using a pseudo-class
            like ::focus.
        """
        if event.button() == QtCore.Qt.LeftButton:
            self.setStyleSheet(self._PRESSED_STYLESHEET)
            self.clicked.emit()
            self.setStyleSheet(self._NORMAL_STYLESHEET)
        else:
            super().mousePressEvent(event)

    def file_browse(self) -> None:
        """Open file browser dialog and update widget text with selected path.

        Opens a file or directory browser dialog based on filter_type. If a
        file or directory is selected, updates the widget's text with the
        selected path.
        """
        file_browser = self._create_file_dialog()
        self._configure_file_dialog(file_browser)

        if file_browser.exec_():
            selected_files = file_browser.selectedFiles()
            if selected_files:
                self.setText(selected_files[0])

    def _create_file_dialog(self) -> QtWidgets.QFileDialog:
        """Create and configure a file dialog with the appropriate directory.

        Returns:
            A configured QFileDialog instance with the directory set to the
            current text's parent directory (if it exists) or the Flame setups
            folder.
        """
        file_browser = QtWidgets.QFileDialog()
        directory_path = os.path.dirname(self.text())
        file_browser.setDirectory(
            directory_path if os.path.exists(directory_path)
            else flame.projects.current_project.setups_folder
        )
        return file_browser

    def _configure_file_dialog(
            self, file_browser: QtWidgets.QFileDialog) -> None:
        """Configure file dialog mode and filters based on filter_type.

        Sets the file dialog to directory mode if filter_type is 'dir',
        otherwise sets it to file mode with the appropriate name filter.

        Args:
            file_browser: The QFileDialog instance to configure.

        Raises:
            TypeError: If file_browser is not a QFileDialog instance.
        """
        if not isinstance(file_browser, QtWidgets.QFileDialog):
            raise TypeError(
                f'file_browser must be a QFileDialog instance, '
                f'got {type(file_browser).__name__}')
        if self.filter_type == 'dir':
            file_browser.setFileMode(QtWidgets.QFileDialog.Directory)
        else:
            file_browser.setFileMode(QtWidgets.QFileDialog.ExistingFile)
            file_browser.setNameFilter(self.filter_type)


class WindowMixin:
    """Mixin class providing window centering functionality.

    Provides a shared method for centering windows on the primary screen,
    used by multiple window/dialog widget classes.
    """

    def _center_window(self) -> None:
        """Center the window on the primary screen.

        Calculates the center position of the primary screen and moves the
        window to that position.

        Note:
            Important to note this is centering the window BEFORE it is shown.
            frameSize is based on setMinimumSize until the window is shown with
            show(), THEN it will reflect actual size.  Therefore, its important
            to have your setMinimumSize be very close to final size.
        """
        resolution = QtGui.QGuiApplication.primaryScreen().availableGeometry()
        self.move((resolution.width() / 2) - (self.frameSize().width() / 2),
                  (resolution.height() / 2) - (self.frameSize().height() / 2))


class FlameMessageWindow(WindowMixin, QtWidgets.QDialog):
    """Custom Flame Message Window Widget.

    A custom dialog window with Flame-style theming that displays a message
    to the user. The window can be used to show informational messages, errors,
    warnings, or confirmation dialogs. The window type determines which buttons
    are shown and the color of the side bar. The window is frameless and can
    be dragged by clicking and dragging anywhere on the window.

    Examples:
        Error message:
            >>> FlameMessageWindow('Error', 'error', 'An error occurred')

        Confirmation dialog:
            >>> if FlameMessageWindow(
            ...     'Confirm Operation', 'confirm',
            ...     'Are you sure you want to proceed?'):
            ...     print('User confirmed')

        Warning dialog:
            >>> if FlameMessageWindow(
            ...     'Warning', 'warning',
            ...     'This operation cannot be undone'):
            ...     proceed_with_operation()

        Informational message:
            >>> FlameMessageWindow(
            ...     'Information', 'message',
            ...     'Operation completed successfully')

    Note:
        The window is modal and blocks interaction with other windows until
        closed. When used in a boolean context, 'confirm' and 'warning' types
        return True if the user clicked Confirm, False if Cancel. 'message'
        and 'error' types always return True.
    """

    # Side bar color constants
    _BLUE = QtGui.QColor(0, 110, 176)
    _GREY = QtGui.QColor(71, 71, 71)
    _RED = QtGui.QColor(200, 29, 29)
    _YELLOW_GOLD = QtGui.QColor(200, 172, 30)

    # Type hints for instance attributes
    _start_position: QtCore.QPoint
    cancel_button: Optional[FlameButton]
    confirm_button: Optional[FlameButton]
    confirmed: bool
    grid: QtWidgets.QGridLayout
    main_label: FlameLabel
    message_text_edit: QtWidgets.QTextEdit
    message_type: str
    ok_button: Optional[FlameButton]

    def __init__(
            self,
            message_title: str,
            message_type: str,
            message: str,
            parent: Optional[QtWidgets.QWidget] = None
    ) -> None:
        """Initialize the FlameMessageWindow instance.

        Validates all parameters, stores instance variables, and initializes
        the window properties, UI widgets, and layout. The window is
        automatically centered on the primary screen, shown, and executed as
        a modal dialog.

        Args:
            message_title: Text displayed in the top left of the window. Must
                be a non-empty string.
            message_type: Type of message window. Must be one of: 'confirm',
                'message', 'error', or 'warning'. Determines which buttons
                are shown and the color of the side bar. 'confirm' and
                'warning' types show Confirm/Cancel buttons and return True
                or False when used in a boolean context. 'message' and 'error'
                types show an Ok button.
            message: Text to display in the message body of the window. Can
                be an empty string. HTML tags like '<br>', '<center>', and
                '<dd>' are automatically stripped.
            parent: Optional parent widget for the message window. If
                provided, the window will be a child of this widget.

        Raises:
            TypeError: If message_title, message_type, or message are not
                strings.
            ValueError: If message_title is empty, or message_type is not
                one of the allowed values.
        """
        super().__init__()

        # Validate parameters
        self._check_message_title(message_title)
        self._check_message_type(message_type)
        self._check_message(message)

        # Side bar color mapping for message types
        self._side_bar_colors = {
            'confirm': FlameMessageWindow._GREY,
            'error': FlameMessageWindow._YELLOW_GOLD,
            'message': FlameMessageWindow._BLUE,
            'warning': FlameMessageWindow._RED,
        }

        # Store instance variables
        self.message_type = message_type
        self.confirmed = False

        # Initialize window properties
        self._init_window_properties(parent)

        # Initialize widgets
        self._init_widgets(message_title, message_type, message)

        # Initialize layout
        self._init_layout(message_type)

        # Show window
        self._center_window()
        self.show()
        self.exec_()

    def _init_widgets(
            self,
            message_title: str,
            message_type: str,
            message: str
    ) -> None:
        """Initialize UI widgets.

        Args:
            message_title: Text to display in the main label.
            message_type: Type of message window ('confirm', 'warning',
                'message', or 'error').
            message: Text to display in the message text edit.
        """
        self.grid = QtWidgets.QGridLayout()

        self.main_label = FlameLabel(message_title, 'normal', label_width=500)
        self.main_label.setStyleSheet(f"""
            color: {FlameColors.TEXT_PRIMARY};
            font: 18px 'Discreet'""")

        self.message_text_edit = QtWidgets.QTextEdit(message)
        self.message_text_edit.setDisabled(True)
        self.message_text_edit.setStyleSheet(f"""
            QTextEdit {{
                color: {FlameColors.TEXT_PRIMARY};
                background-color: {FlameColors.BG_DARKER};
                selection-color: {FlameColors.TEXT_BRIGHT};
                selection-background-color: {FlameColors.BG_DARKER};
                border: none;
                padding-left: 20px;
                padding-right: 20px;
                font: 12px 'Discreet'}}""")

        # Create buttons based on message type
        if message_type in ('confirm', 'warning'):
            self.confirm_button = FlameButton(
                'Confirm', self.confirm, button_color='blue', button_width=110)
            self.cancel_button = FlameButton('Cancel', self.cancel, button_width=110)
            self.ok_button = None
        else:
            self.ok_button = FlameButton(
                'Ok', self.confirm, button_color='blue', button_width=110)
            self.confirm_button = None
            self.cancel_button = None

    def _init_window_properties(
            self, parent: Optional[QtWidgets.QWidget]) -> None:
        """Initialize window properties.

        Sets window attributes, flags, size, stylesheet, and parent widget.

        Args:
            parent: Optional parent widget.
        """
        self.setWindowFlags(
            QtCore.Qt.FramelessWindowHint | QtCore.Qt.WindowStaysOnTopHint)
        self.setMinimumSize(QtCore.QSize(500, 330))
        self.setMaximumSize(QtCore.QSize(500, 330))
        self.setStyleSheet(f"""
            background-color: {FlameColors.BG_DARKER}""")
        self.setParent(parent)

    def _init_layout(self, message_type: str) -> None:
        """Initialize layout.

        Adds all widgets to the grid layout and sets the layout on the
        window.

        Args:
            message_type: Type of message window ('confirm', 'warning',
                'message', or 'error'). Determines which buttons are added
                to the layout.
        """
        self.grid.addWidget(self.main_label, 0, 0)
        self.grid.setRowMinimumHeight(1, 30)
        self.grid.addWidget(self.message_text_edit, 2, 0, 4, 8)
        self.grid.setRowMinimumHeight(9, 30)

        if message_type in ('confirm', 'warning'):
            self.grid.addWidget(self.cancel_button, 10, 5)
            self.grid.addWidget(self.confirm_button, 10, 6)
        else:
            self.grid.addWidget(self.ok_button, 10, 6)

        self.grid.setRowMinimumHeight(11, 30)
        self.setLayout(self.grid)

    def _check_message_title(self, message_title: str) -> None:
        """Validate message_title parameter.

        Args:
            message_title: Window title to validate.

        Raises:
            TypeError: If message_title is not a string.
            ValueError: If message_title is empty.
        """
        if not isinstance(message_title, str):
            raise TypeError(
                f'message_title must be a string, got {type(message_title).__name__}')
        if not message_title:
            raise ValueError('message_title cannot be empty')

    def _check_message_type(self, message_type: str) -> None:
        """Validate message_type parameter.

        Args:
            message_type: Message type to validate.

        Raises:
            TypeError: If message_type is not a string.
            ValueError: If message_type is not one of the allowed values.
        """
        if not isinstance(message_type, str):
            raise TypeError(
                f'message_type must be a string, got {type(message_type).__name__}')
        if message_type not in ('confirm', 'message', 'error', 'warning'):
            raise ValueError(
                f'message_type must be one of: confirm, message, error, warning. '
                f'Got {message_type}')

    def _check_message(self, message: str) -> None:
        """Validate message parameter.

        Args:
            message: Message text to validate.

        Raises:
            TypeError: If message is not a string.
        """
        if not isinstance(message, str):
            raise TypeError(
                f'message must be a string, got {type(message).__name__}')

    def __bool__(self) -> bool:
        """Return the confirmation state of the dialog.

        Returns:
            Returns True if the user confirmed the dialog (clicked Confirm or
            Ok), False if cancelled (clicked Cancel or closed the dialog).
        """
        return self.confirmed

    def cancel(self) -> None:
        """Cancel the dialog.

        Closes the dialog window and sets the confirmed flag to False.
        """
        self.close()
        self.confirmed = False

    def confirm(self) -> None:
        """Confirm the dialog.

        Closes the dialog window and sets the confirmed flag to True.
        """
        self.close()
        self.confirmed = True

    def paintEvent(self, event: QtGui.QPaintEvent) -> None:  # noqa: N802 pylint: disable=invalid-name,unused-argument
        """Handle paint events for custom window drawing.

        Draws the colored side bar and horizontal line below the title based
        on the message_type setting.

        Args:
            event: Paint event information from Qt.
        """
        painter = QtGui.QPainter(self)

        line_color = self._side_bar_colors.get(
            self.message_type, self._side_bar_colors['confirm'])

        painter.setPen(QtGui.QPen(line_color, 6, QtCore.Qt.SolidLine))
        painter.drawLine(0, 0, 0, 330)

        painter.setPen(QtGui.QPen(QtGui.QColor(71, 71, 71), .5, QtCore.Qt.SolidLine))
        painter.drawLine(0, 40, 500, 40)

    def mousePressEvent(self, event: QtGui.QMouseEvent) -> None:  # noqa: N802 pylint: disable=invalid-name
        """Handle mouse press events.

        Stores the initial mouse position when the mouse button is pressed.
        This is used to enable dragging the frameless window.

        Args:
            event: Mouse event information from Qt.
        """
        self._start_position = event.globalPos()

    def mouseMoveEvent(self, event: QtGui.QMouseEvent) -> None:  # noqa: N802 pylint: disable=invalid-name
        """Handle mouse move event.

        Moves the window when the mouse is dragged while pressed. This
        enables dragging the frameless window by clicking and dragging
        anywhere on the window.

        Args:
            event: Mouse event information from Qt.

        Note:
            Silently handles AttributeError and RuntimeError exceptions
            that may occur if the window is being destroyed or if
            _start_position is not set.
        """
        try:
            delta = QtCore.QPoint(event.globalPos() - self._start_position)
            self.move(self.x() + delta.x(), self.y() + delta.y())
            self._start_position = event.globalPos()
        except (AttributeError, RuntimeError):
            pass


class FlameProgressWindow(WindowMixin, QtWidgets.QDialog):
    """Custom Flame Progress Window Widget.

    A custom dialog window with Flame-style theming that displays a progress
    bar and optional message text. The window can be used to show progress
    for long-running operations and allows users to cancel the operation
    via a cancel button.

    Examples:
        Basic usage:
            >>> progress = FlameProgressWindow('Rendering...', 10)

        With message text:
            >>> progress = FlameProgressWindow(
            ...     'Rendering...', 10,
            ...     text='Rendering: Batch 1 of 5')

        With custom bar color:
            >>> progress = FlameProgressWindow(
            ...     'Processing...', 20,
            ...     window_bar_color='green')

        Update progress:
            >>> progress.set_progress_value(5)

        Enable/disable cancel button:
            >>> progress.enable_cancel_button(False)

    Note:
        The window is frameless and can be dragged by clicking and dragging
        anywhere on the window.
    """

    # Window bar color constants
    _BLUE = QtGui.QColor(0, 110, 176)
    _GRAY = QtGui.QColor(71, 71, 71)
    _GREEN = QtGui.QColor(0, 180, 13)
    _RED = QtGui.QColor(200, 29, 29)
    _TEAL = QtGui.QColor(14, 110, 106)
    _YELLOW = QtGui.QColor(251, 181, 73)

    # Type hints for instance attributes
    cancel_button: FlameButton
    cancelled: bool
    grid: QtWidgets.QGridLayout
    main_label: FlameLabel
    message_text_edit: QtWidgets.QTextEdit
    _start_position: QtCore.QPoint
    progress_bar: QtWidgets.QProgressBar
    window_bar_color: str

    def __init__(
            self,
            window_title: str,
            num_to_do: int,
            text: str = '',
            window_bar_color: str = 'blue',
            enable_cancel_button: bool = True,
            parent: Optional[QtWidgets.QWidget] = None
    ) -> None:
        """Initialize the FlameProgressWindow instance.

        Validates all parameters, stores instance variables, and initializes
        the window properties, UI widgets, and layout. The window is
        automatically centered on the primary screen and shown.

        Args:
            window_title: Text displayed in the top left of the window. Must
                be a non-empty string.
            num_to_do: Total number of operations for the progress bar. Must
                be a positive integer. This sets the maximum value for the
                progress bar.
            text: Initial message text to display in the window body. Defaults
                to an empty string.
            window_bar_color: Color name for the window's side bar and title
                line gradient. Must be one of: 'blue', 'red', 'green',
                'yellow', 'gray', 'teal'. Defaults to 'blue'.
            enable_cancel_button: Whether to enable and show the cancel
                button. Defaults to True.
            parent: Optional parent widget for the progress window. If
                provided, the window will be a child of this widget.

        Raises:
            TypeError: If window_title, text, or enable_cancel_button are not
                of the correct type, or if num_to_do is not an integer.
            ValueError: If window_title is empty, num_to_do is not positive,
                or window_bar_color is not one of the allowed values.
        """
        super().__init__()

        # Validate parameters
        self._check_window_title(window_title)
        self._check_num_to_do(num_to_do)
        self._check_text(text)
        self._check_window_bar_color(window_bar_color)
        self._check_enable_cancel_button(enable_cancel_button)

        # Window bar color mapping for window bar colors
        self._bar_colors = {
            'blue': FlameProgressWindow._BLUE,
            'gray': FlameProgressWindow._GRAY,
            'green': FlameProgressWindow._GREEN,
            'red': FlameProgressWindow._RED,
            'teal': FlameProgressWindow._TEAL,
            'yellow': FlameProgressWindow._YELLOW,
        }

        # Store instance variables
        self.cancelled = False
        self.window_bar_color = window_bar_color

        # Initialize window properties
        self._init_window_properties(parent)

        # Initialize widgets
        self._init_widgets(window_title, text, num_to_do, enable_cancel_button)

        # Initialize layout
        self._init_layout()

        # Show window
        self._center_window()
        self.show()

    def _check_window_title(self, window_title: str) -> None:
        """Validate window_title parameter.

        Args:
            window_title: Window title to validate.

        Raises:
            TypeError: If window_title is not a string.
            ValueError: If window_title is empty.
        """
        if not isinstance(window_title, str):
            raise TypeError(
                f'window_title must be a string, got {type(window_title).__name__}')
        if not window_title:
            raise ValueError('window_title cannot be empty')

    def _check_num_to_do(self, num_to_do: int) -> None:
        """Validate num_to_do parameter.

        Args:
            num_to_do: Number of operations to validate.

        Raises:
            TypeError: If num_to_do is not an integer.
            ValueError: If num_to_do is not positive.
        """
        if not isinstance(num_to_do, int):
            raise TypeError(
                f'num_to_do must be an integer, got {type(num_to_do).__name__}')
        if num_to_do <= 0:
            raise ValueError(
                f'num_to_do must be positive, got {num_to_do}')

    def _check_text(self, text: str) -> None:
        """Validate text parameter.

        Args:
            text: Text string to validate.

        Raises:
            TypeError: If text is not a string.
        """
        if not isinstance(text, str):
            raise TypeError(
                f'text must be a string, got {type(text).__name__}')

    def _check_window_bar_color(self, window_bar_color: str) -> None:
        """Validate window_bar_color parameter.

        Args:
            window_bar_color: Color name to validate.

        Raises:
            ValueError: If window_bar_color is not one of the allowed values.
        """
        if window_bar_color not in ['blue', 'red', 'green', 'yellow', 'gray', 'teal']:
            raise ValueError(
                f'window_bar_color must be one of: blue, red, green, yellow, '
                f'gray, teal. Got {window_bar_color}')

    def _check_enable_cancel_button(self, enable_cancel_button: bool) -> None:
        """Validate enable_cancel_button parameter.

        Args:
            enable_cancel_button: Boolean value to validate.

        Raises:
            TypeError: If enable_cancel_button is not a bool.
        """
        if not isinstance(enable_cancel_button, bool):
            raise TypeError(
                f'enable_cancel_button must be a bool, got '
                f'{type(enable_cancel_button).__name__}')

    def _init_window_properties(
            self, parent: Optional[QtWidgets.QWidget]) -> None:
        """Initialize window properties.

        Sets window attributes, flags, size, stylesheet, and parent widget.

        Args:
            parent: Optional parent widget for the progress window.
        """
        # Mac needs this to close the window
        self.setAttribute(QtCore.Qt.WA_DeleteOnClose)
        self.setWindowFlags(
                QtCore.Qt.FramelessWindowHint | QtCore.Qt.WindowStaysOnTopHint)
        self.setMinimumSize(QtCore.QSize(500, 330))
        self.setMaximumSize(QtCore.QSize(500, 330))
        self.setStyleSheet(f'background-color: {FlameColors.BG_DARKER}')
        self.setParent(parent)

    def _init_widgets(
            self,
            window_title: str,
            text: str,
            num_to_do: int,
            enable_cancel_button: bool
    ) -> None:
        """Initialize UI widgets.

        Creates and configures all UI widgets including the grid layout,
        main label, message text edit, progress bar, and cancel button.

        Args:
            window_title: Text to display in the main label.
            text: Initial text to display in the message text edit.
            num_to_do: Maximum value for the progress bar.
            enable_cancel_button: Whether to enable and show the cancel
                button.
        """
        self.grid = QtWidgets.QGridLayout()

        self.main_label = FlameLabel(window_title, label_width=500)
        self.main_label.setStyleSheet(f"""
            color: {FlameColors.TEXT_PRIMARY};
            font: 18px 'Discreet'""")

        self.message_text_edit = QtWidgets.QTextEdit('')
        self.message_text_edit.setDisabled(True)
        self.message_text_edit.setStyleSheet(f"""
            QTextEdit {{
                color: {FlameColors.TEXT_PRIMARY};
                background-color: {FlameColors.BG_DARKER};
                selection-color: {FlameColors.TEXT_BRIGHT};
                selection-background-color: {FlameColors.BG_DARKER};
                border: none;
                padding-left: 20px;
                padding-right: 20px;
                font: 12px 'Discreet'}}""")
        self.message_text_edit.setText(text)

        self.progress_bar = QtWidgets.QProgressBar()
        self.progress_bar.setMaximum(num_to_do)
        self.progress_bar.setMaximumHeight(5)
        self.progress_bar.setTextVisible(False)
        self.progress_bar.setStyleSheet(f"""
            QProgressBar {{
                color: {FlameColors.TEXT_PRIMARY};
                background-color: {FlameColors.BG_WIDGET};
                font: 14px 'Discreet';
                border: none}}
            QProgressBar:chunk {{
                background-color: {FlameColors.BG_BLUE}}}""")

        self.cancel_button = FlameButton(
                'Cancel',
                self.cancel,
                button_color='normal',
                button_width=110)
        self.cancel_button.setEnabled(enable_cancel_button)
        self.cancel_button.setVisible(enable_cancel_button)

    def _init_layout(self) -> None:
        """Initialize layout.

        Adds all widgets to the grid layout and sets the layout on the
        window.
        """
        self.grid.addWidget(self.main_label, 0, 0)
        self.grid.setRowMinimumHeight(1, 30)
        self.grid.addWidget(self.message_text_edit, 2, 0, 1, 4)
        self.grid.addWidget(self.progress_bar, 8, 0, 1, 7)
        self.grid.setRowMinimumHeight(9, 30)
        self.grid.addWidget(self.cancel_button, 10, 6)
        self.grid.setRowMinimumHeight(11, 30)
        self.setLayout(self.grid)

    def set_text(self, text: str) -> None:
        """Set the message text displayed in the window.

        Updates the text shown in the message text edit widget.

        Args:
            text: Text string to display in the message area.

        Raises:
            TypeError: If text is not a string.
        """
        self._check_text(text)
        self.message_text_edit.setText(text)

    def set_progress_value(self, value: int) -> None:
        """Set the progress bar value.

        Updates the progress bar to show the specified value. The value
        should be between 0 and the maximum value set during initialization.

        Args:
            value: Progress value to set. Should be between 0 and the
                maximum value (num_to_do).

        Raises:
            TypeError: If value is not an integer.
            ValueError: If value is negative or exceeds the maximum value.
        """
        if not isinstance(value, int):
            raise TypeError(
                f'value must be an integer, got {type(value).__name__}')
        max_value = self.progress_bar.maximum()
        if value < 0:
            raise ValueError(
                f'value must be non-negative, got {value}')
        if value > max_value:
            raise ValueError(
                f'value ({value}) exceeds maximum ({max_value})')
        self.progress_bar.setValue(value)

    def enable_cancel_button(self, value: bool) -> None:
        """Enable or disable the cancel button.

        Sets whether the cancel button is enabled and can be clicked.

        Args:
            value: True to enable the button, False to disable it.

        Raises:
            TypeError: If value is not a bool.
        """
        if not isinstance(value, bool):
            raise TypeError(
                f'value must be a bool, got {type(value).__name__}')
        self.cancel_button.setEnabled(value)

    def cancel(self) -> None:
        """Cancel the progress operation and close the window.

        Sets the cancelled flag to True and closes the progress window.
        This method is called when the cancel button is clicked.
        """
        self.cancelled = True
        self.close()

    def paintEvent(self, event: QtGui.QPaintEvent) -> None:  # noqa: N802 pylint: disable=invalid-name,unused-argument
        """Handle paint events for custom window drawing.

        Draws the colored side bar and gradient line below the title based
        on the window_bar_color setting. This method is called automatically
        by Qt when the window needs to be repainted.

        Args:
            event: Paint event information from Qt.
        """
        painter = QtGui.QPainter(self)
        bar_color = self._bar_colors.get(
            self.window_bar_color, self._bar_colors['blue'])

        # Draw line below title that goes from side bar color to grey
        gradient = QtGui.QLinearGradient(0, 0, 500, 40)
        gradient.setColorAt(1, QtGui.QColor(71, 71, 71))
        gradient.setColorAt(0, bar_color)
        painter.setPen(QtGui.QPen(gradient, .5, QtCore.Qt.SolidLine))
        painter.drawLine(0, 40, 500, 40)

        # Draw bar on left side of window
        painter.setPen(QtGui.QPen(bar_color, 6, QtCore.Qt.SolidLine))
        painter.drawLine(0, 0, 0, 330)

    def mousePressEvent(self, event: QtGui.QMouseEvent) -> None:  # noqa: N802 pylint: disable=invalid-name
        """Handle mouse press events for window dragging.

        Stores the initial mouse position when the mouse button is pressed.
        This is used to enable dragging the frameless window.

        Args:
            event: Mouse event information from Qt.
        """
        self._start_position = event.globalPos()

    def mouseMoveEvent(self, event: QtGui.QMouseEvent) -> None:  # noqa: N802 pylint: disable=invalid-name
        """Handle mouse move events for window dragging.

        Moves the window when the mouse is dragged while pressed. This
        enables dragging the frameless window by clicking and dragging
        anywhere on the window.

        Args:
            event: Mouse event information from Qt.

        Note:
            Silently handles AttributeError and RuntimeError exceptions
            that may occur if the window is being destroyed or if
            _start_position is not set.
        """
        try:
            delta = QtCore.QPoint(event.globalPos() - self._start_position)
            self.move(self.x() + delta.x(), self.y() + delta.y())
            self._start_position = event.globalPos()
        except (AttributeError, RuntimeError):
            pass


class ButtonMixin:
    """Mixin class providing button dimension validation.

    Provides a shared method for validating button width and max width
    parameters used by multiple button widget classes.
    """

    def _check_button_dimensions(
            self, button_width: int, button_max_width: int) -> None:
        """Validate button dimension parameters.

        Args:
            button_width: Minimum button width to validate.
            button_max_width: Maximum button width to validate.

        Raises:
            ValueError: If dimensions are invalid (non-positive or
                max_width < width).
        """
        if button_width <= 0:
            raise ValueError(
                f'button_width must be positive, got {button_width}')
        if button_max_width <= 0:
            raise ValueError(
                f'button_max_width must be positive, got {button_max_width}')
        if button_max_width < button_width:
            raise ValueError(
                f'button_max_width ({button_max_width}) must be >= '
                f'button_width ({button_width})')


class FlamePushButton(ButtonMixin, QtWidgets.QPushButton):
    """Custom Flame Push Button Widget.

    A custom push button widget with Flame-style theming that can be toggled
    between checked and unchecked states. When clicked, the button executes a
    callback function.

    Examples:
        Basic usage:
            >>> def on_click():
            ...     print('Button clicked')
            >>> button = FlamePushButton('Click Me', False, on_click)

        With checked state:
            >>> button = FlamePushButton('Toggle', True, on_click)

        Custom button dimensions:
            >>> button = FlamePushButton(
            ...     'Toggle', False, on_click, button_width=200,
            ...     button_max_width=300)
    """

    # Type hints for instance attributes
    button_width: int
    button_max_width: int

    def __init__(
            self,
            name: str,
            checked: bool,
            callback: Callable[[], None],
            button_width: int = 150,
            button_max_width: int = 150
    ) -> None:
        """Initialize the FlamePushButton instance.

        Validates all parameters, stores instance variables, and initializes
        the button UI components with Flame-themed styling.

        Args:
            name: Text displayed on the button.
            checked: Initial checked state of the button. If True, the button
                will appear in its checked state (highlighted).
            callback: Function to call when the button is clicked. Must be
                callable and not None.
            button_width: Minimum width of the button in pixels. Defaults to
                150.
            button_max_width: Maximum width of the button in pixels. Defaults
                to 150. Must be >= button_width.

        Raises:
            TypeError: If name is not a string, checked is not a bool, or
                callback is None or not callable.
            ValueError: If name is empty, or button_width or button_max_width
                are non-positive, or button_max_width < button_width.
        """
        super().__init__()

        # Validate parameters
        self._check_name(name)
        self._check_checked(checked)
        self._check_callback(callback)
        self._check_button_dimensions(button_width, button_max_width)

        # Store instance variables
        self.button_width = button_width
        self.button_max_width = button_max_width

        # Initialize UI components
        self._init_button(name, checked, callback, button_width, button_max_width)

    def _check_name(self, name: str) -> None:
        """Validate name parameter.

        Args:
            name: Button text to validate.

        Raises:
            TypeError: If name is not a string.
            ValueError: If name is empty.
        """
        if not isinstance(name, str):
            raise TypeError(
                f'name must be a string, got {type(name).__name__}')
        if not name:
            raise ValueError('name cannot be empty')

    def _check_checked(self, checked: bool) -> None:
        """Validate checked parameter.

        Args:
            checked: Initial checked state to validate.

        Raises:
            TypeError: If checked is not a bool.
        """
        if not isinstance(checked, bool):
            raise TypeError(
                f'checked must be a bool, got {type(checked).__name__}')

    def _check_callback(self, callback: Callable[[], None]) -> None:
        """Validate callback parameter.

        Args:
            callback: Callback function to validate.

        Raises:
            TypeError: If callback is None or not callable.
        """
        if callback is None:
            raise TypeError('callback cannot be None')
        if not callable(callback):
            raise TypeError(
                f'callback must be callable, got {type(callback).__name__}')

    def _init_button(
            self,
            name: str,
            checked: bool,
            callback: Callable[[], None],
            button_width: int,
            button_max_width: int
    ) -> None:
        """Initialize button UI components.

        Sets button properties, connects signals, sets dimensions, and
        applies Flame-themed styling.

        Args:
            name: Text to display on the button.
            checked: Initial checked state of the button.
            callback: Function to call when button is clicked.
            button_width: Minimum width of the button in pixels.
            button_max_width: Maximum width of the button in pixels.
        """
        # Set button properties
        self.setText(name)
        self.setCheckable(True)
        self.setChecked(checked)
        self.setFocusPolicy(QtCore.Qt.NoFocus)

        # Connect signals
        self.clicked.connect(callback)

        # Set button dimensions
        self.setMinimumSize(QtCore.QSize(button_width, 28))
        self.setMaximumSize(QtCore.QSize(button_max_width, 28))

        # Apply stylesheet
        self.setStyleSheet(f"""
            QPushButton {{
                color: {FlameColors.TEXT_PRIMARY};
                background-color: qlineargradient(
                    x1: 0, y1: 0, x2: 1, y2: 0,
                    stop: .93 {FlameColors.BG_DARK},
                    stop: .94 {FlameColors.BORDER_ACCENT});
                text-align: left;
                border-top: qlineargradient(
                    x1: 0, y1: 0, x2: 1, y2: 0,
                    stop: .93 {FlameColors.BG_DARK},
                    stop: .94 {FlameColors.BORDER_ACCENT});
                border-bottom: qlineargradient(
                    x1: 0, y1: 0, x2: 1, y2: 0,
                    stop: .93 {FlameColors.BG_DARK},
                    stop: .94 {FlameColors.BORDER_ACCENT});
                border-left: 1px solid {FlameColors.BG_DARK};
                border-right: 1px solid {FlameColors.BORDER_ACCENT};
                padding-left: 5px;
                font: 14px 'Discreet'}}
            QPushButton:checked {{
                color: {FlameColors.TEXT_SELECTED};
                background-color: qlineargradient(
                    x1: 0, y1: 0, x2: 1, y2: 0,
                    stop: .93 {FlameColors.BG_MEDIUM},
                    stop: .94 {FlameColors.BORDER_CHECKED});
                text-align: left;
                border-top: qlineargradient(
                    x1: 0, y1: 0, x2: 1, y2: 0,
                    stop: .93 {FlameColors.BG_MEDIUM},
                    stop: .94 {FlameColors.BORDER_CHECKED});
                border-bottom: qlineargradient(
                    x1: 0, y1: 0, x2: 1, y2: 0,
                    stop: .93 {FlameColors.BG_MEDIUM},
                    stop: .94 {FlameColors.BORDER_CHECKED});
                border-left: 1px solid {FlameColors.BG_MEDIUM};
                border-right: 1px solid {FlameColors.BORDER_CHECKED};
                padding-left: 5px;
                font: italic}}
            QPushButton:hover {{
                border: 1px solid {FlameColors.BORDER_HOVER}}}
            QPushButton:disabled {{
                color: {FlameColors.TEXT_SECONDARY};
                background-color: qlineargradient(
                    x1: 0, y1: 0, x2: 1, y2: 0,
                    stop: .93 {FlameColors.BG_DARK},
                    stop: .94 {FlameColors.BG_DISABLED});
                font: light;
                border: none}}
            QToolTip {{
                color: {FlameColors.TEXT_TOOLTIP};
                background-color: {FlameColors.BG_MEDIUM};
                border: 10px solid {FlameColors.BG_MEDIUM}}}""")


class FlamePushButtonMenu(QtWidgets.QPushButton):
    """Custom Flame Menu Push Button Widget.

    A custom push button widget with Flame-style theming that displays a
    dropdown menu of options. When a menu item is selected, the button text
    updates to show the selected option, and an optional callback function
    can be executed.

    Examples:
        Basic usage:
            >>> options = ['Option 1', 'Option 2', 'Option 3']
            >>> button = FlamePushButtonMenu('Select', options)

        With callback function:
            >>> def on_selection():
            ...     print('Option selected')
            >>> button = FlamePushButtonMenu(
            ...     'Select', options, menu_action=on_selection)

        Using first option as button name:
            >>> options = ['First', 'Second', 'Third']
            >>> button = FlamePushButtonMenu(options[0], options)

        Custom button dimensions:
            >>> button = FlamePushButtonMenu(
            ...     'Select', options, menu_width=300, menu_max_width=500)

    Note:
        The menu width automatically matches the button width when shown.
    """

    # Type hints for instance attributes
    menu: QtWidgets.QMenu

    def __init__(
            self,
            button_name: str,
            menu_options: list[str],
            menu_width: int = 240,
            menu_max_width: int = 2000,
            menu_action: Optional[Callable[[], None]] = None
    ) -> None:
        """Initialize the FlamePushButtonMenu instance.

        Validates all parameters, stores instance variables, and initializes
        the button and menu widgets.

        Args:
            button_name: Text displayed on the button.
            menu_options: List of menu option strings. Each string will
                appear as a menu item. Can be empty (menu will have no
                items).
            menu_width: Minimum width of the button in pixels. Defaults to
                240.
            menu_max_width: Maximum width of the button in pixels. Defaults
                to 2000. Must be >= menu_width.
            menu_action: Optional callback function to execute when a menu
                item is selected. If provided, will be called after updating
                the button text to the selected option.

        Raises:
            TypeError: If menu_options is not a list or contains
                non-string elements.
            ValueError: If menu_width or menu_max_width are non-positive, or
                menu_max_width < menu_width.
        """
        super().__init__()

        # Validate parameters
        self._check_menu_options(menu_options)
        self._check_menu_dimensions(menu_width, menu_max_width)

        # Store instance variables
        self.menu_options = menu_options
        self.menu_action = menu_action

        # Initialize widgets
        self._init_button(button_name, menu_width, menu_max_width)
        self._init_menu(menu_options)

    def _init_button(
            self, button_name: str, menu_width: int, menu_max_width: int) -> None:
        """Initialize the button widget.

        Sets button text, dimensions, focus policy, and applies
        Flame-themed styling.

        Args:
            button_name: Text to display on the button.
            menu_width: Minimum width of the button in pixels.
            menu_max_width: Maximum width of the button in pixels.
        """
        self.setText(button_name)
        self.setMinimumHeight(28)
        self.setMinimumWidth(menu_width)
        self.setMaximumWidth(menu_max_width)
        self.setFocusPolicy(QtCore.Qt.NoFocus)
        self.setStyleSheet(f"""
            QPushButton {{
                color: {FlameColors.TEXT_PRIMARY};
                background-color: {FlameColors.BG_WIDGET};
                border: none;
                font: 14px 'Discreet';
                padding-left: 9px;
                text-align: left}}
            QPushButton:disabled {{
                color: {FlameColors.TEXT_DISABLED};
                background-color: {FlameColors.BG_WIDGET};
                border: none}}
            QPushButton:hover {{
                border: 1px solid {FlameColors.BORDER_HOVER}}}
            QPushButton::menu-indicator {{image: none}}
            QToolTip {{
                color: {FlameColors.TEXT_TOOLTIP};
                background-color: {FlameColors.BG_MEDIUM};
                border: 10px solid {FlameColors.BG_MEDIUM}}}""")

    def _init_menu(self, menu_options: list[str]) -> None:
        """Initialize the menu widget.

        Creates the menu widget, applies Flame-themed styling, connects
        the width matching signal, populates menu items, and attaches the
        menu to the button.

        Args:
            menu_options: List of menu option strings to populate the
                menu with.
        """
        self.menu = QtWidgets.QMenu(self)
        self.menu.setFocusPolicy(QtCore.Qt.NoFocus)
        self.menu.aboutToShow.connect(self._menu_match_width)
        self.menu.setStyleSheet(f"""
            QMenu {{
                color: {FlameColors.TEXT_PRIMARY};
                background-color: {FlameColors.BG_WIDGET};
                border: none;
                font: 14px 'Discreet'}}
            QMenu::item:selected {{
                color: {FlameColors.TEXT_SELECTED};
                background-color: {FlameColors.BG_SELECTED}}}""")
        self.populate_menu(menu_options)
        self.setMenu(self.menu)

    def _menu_change(
            self,
            option: str,
            menu_action: Optional[Callable[[], None]]
    ) -> None:
        """Handle menu item selection.

        Updates the button text to the selected option and calls the
        optional menu_action callback if provided.

        Args:
            option: The selected menu option text.
            menu_action: Optional callback function to execute when
                option is selected.
        """
        self.setText(option)

        if menu_action:
            menu_action()

    def _menu_match_width(self) -> None:
        """Match menu width to the parent push button width.

        Called automatically when the menu is about to be shown. Ensures
        the menu width matches the current button width for a consistent
        visual appearance.

        Note:
            This method is connected to the menu's aboutToShow signal
            during initialization.
        """
        self.menu.setMinimumWidth(self.size().width())

    def populate_menu(self, menu_options: list[str]) -> None:
        """Empty the menu then reassemble the options.

        Args:
            menu_options: List of menu option strings. Must be a list
                containing only strings.

        Raises:
            TypeError: If menu_options is not a list or contains
                non-string elements.
            RuntimeError: If menu operations fail (e.g., menu widget is
                invalid or deleted).
        """
        self._check_menu_options(menu_options)
        self.menu_options = menu_options

        try:
            self.menu.clear()
        except (AttributeError, RuntimeError) as error:
            raise RuntimeError(
                'Cannot clear menu: menu widget is invalid or deleted') from error

        for option in menu_options:
            try:
                self.menu.addAction(
                    option, partial(self._menu_change, option, self.menu_action))
            except (AttributeError, RuntimeError) as error:
                raise RuntimeError(
                    f'Cannot add menu action for "{option}": menu widget is '
                    f'invalid or deleted') from error

    def _check_menu_options(self, menu_options: list[str]) -> None:
        """Validate menu_options parameter.

        Args:
            menu_options: List of menu option strings to validate.

        Raises:
            TypeError: If menu_options is not a list or contains
                non-string elements.
        """
        if not isinstance(menu_options, list):
            raise TypeError(
                f'menu_options must be a list, got {type(menu_options).__name__}')
        for option in menu_options:
            if not isinstance(option, str):
                raise TypeError(
                    f'menu_options must contain only strings, got '
                    f'{type(option).__name__}')

    def _check_menu_dimensions(
            self, menu_width: int, menu_max_width: int) -> None:
        """Validate menu dimension parameters.

        Args:
            menu_width: Minimum menu width to validate.
            menu_max_width: Maximum menu width to validate.

        Raises:
            ValueError: If dimensions are invalid (non-positive or
                max_width < width).
        """
        if menu_width <= 0:
            raise ValueError(
                f'menu_width must be positive, got {menu_width}')
        if menu_max_width <= 0:
            raise ValueError(
                f'menu_max_width must be positive, got {menu_max_width}')
        if menu_max_width < menu_width:
            raise ValueError(
                f'menu_max_width ({menu_max_width}) must be >= '
                f'menu_width ({menu_width})')


class FlameTokenPushButton(ButtonMixin, QtWidgets.QPushButton):
    """Custom Flame Token Push Button Widget.

    A custom push button widget with Flame-style theming that displays a
    dropdown menu of tokens. When a token is selected from the menu, it is
    inserted into the specified LineEdit widget at the current cursor
    position.

    Examples:
        Basic usage:
            >>> token_dict = {
            ...     'Project Name': '<project>',
            ...     'Shot Name': '<shot>',
            ...     'User Name': '<user>'
            ... }
            >>> line_edit = QtWidgets.QLineEdit()
            >>> button = FlameTokenPushButton(
            ...     'Add Token', token_dict, line_edit)

        With sorting enabled:
            >>> button = FlameTokenPushButton(
            ...     'Add Token', token_dict, line_edit, sort=True)

        Custom button dimensions:
            >>> button = FlameTokenPushButton(
            ...     'Add Token', token_dict, line_edit,
            ...     button_width=150, button_max_width=400)
    """

    # Type hints for instance attributes
    button_name: str
    token_dict: dict[str, str]
    token_dest: QtWidgets.QLineEdit
    button_width: int
    button_max_width: int
    sort: bool
    token_menu: QtWidgets.QMenu

    def __init__(
            self,
            button_name,
            token_dict,
            token_dest,
            button_width=110,
            button_max_width=300,
            sort=False
    ) -> None:
        """Initialize the FlameTokenPushButton instance.

        Validates all parameters, stores instance variables, and initializes
        the button UI components.

        Args:
            button_name: Text displayed on the button.
            token_dict: Dictionary mapping token display names to token values.
                Keys are the names shown in the menu, values are the tokens
                inserted into the LineEdit. Format: {'Display Name':
                '<Token>'}.
            token_dest: LineEdit widget where selected tokens will be inserted.
            button_width: Minimum width of the button in pixels. Defaults to
                110.
            button_max_width: Maximum width of the button in pixels. Defaults
                to 300. Must be >= button_width.
            sort: If True, sorts tokens in the menu case-insensitively first,
                then by case (lowercase precedes uppercase). Defaults to False.

        Raises:
            ValueError: If token_dest is None, button_width or
                button_max_width are non-positive, or button_max_width <
                button_width.
            TypeError: If token_dict keys or values are not strings.
        """
        super().__init__()

        # Validate parameters
        self._check_token_dict(token_dict)
        self._check_token_dest(token_dest)
        self._check_button_dimensions(button_width, button_max_width)

        # Store instance variables
        self.button_name = button_name
        self.token_dict = token_dict
        self.token_dest = token_dest
        self.button_width = button_width
        self.button_max_width = button_max_width
        self.sort = sort

        # Initialize UI components
        self._init_button()
        self.populate_menu(self.token_dict)

    def _check_token_dict(self, token_dict: dict[str, str]) -> None:
        """Validate token_dict parameter.

        Args:
            token_dict: Dictionary to validate. Can be empty (button will
                have no menu items until populated).

        Raises:
            TypeError: If keys or values are not strings.
        """
        for key, value in token_dict.items():
            if not isinstance(key, str):
                raise TypeError(
                    f'token_dict keys must be strings, got {type(key).__name__}')
            if not isinstance(value, str):
                raise TypeError(
                    f'token_dict values must be strings, got {type(value).__name__}')

    def _check_token_dest(self, token_dest: QtWidgets.QLineEdit) -> None:
        """Validate token_dest parameter.

        Args:
            token_dest: LineEdit widget to validate.

        Raises:
            ValueError: If token_dest is None.
        """
        if token_dest is None:
            raise ValueError('token_dest cannot be None')

    def _get_token_names_sorted(self, item: tuple[str, str]) -> tuple[str, bool]:
        """Get sorted keys for token items.

        Sorts tokens case-insensitively first, then by case (lowercase
        precedes uppercase). For example: aa, AA, bb, BB, cc, CC.

        Args:
            item: Tuple of (token_name, token_value).

        Returns:
            Tuple of (uppercase_name, is_uppercase) for sorting.
        """
        name, _ = item
        return (name.upper(), name.isupper())

    def _init_button(self) -> None:
        """Initialize the button."""
        self.setText(self.button_name)
        self.setMinimumHeight(28)
        self.setMinimumWidth(self.button_width)
        self.setMaximumWidth(self.button_max_width)
        self.setFocusPolicy(QtCore.Qt.NoFocus)
        self.setStyleSheet(f"""
            QPushButton {{
                color: {FlameColors.TEXT_PRIMARY};
                background-color: {FlameColors.BG_WIDGET};
                border: none;
                font: 14px "Discreet";
                padding-left: 6px;
                text-align: left}}
            QPushButton:hover {{
                border: 1px solid {FlameColors.BORDER_HOVER}}}
            QPushButton:disabled {{
                color: {FlameColors.TEXT_SECONDARY};
                background-color: {FlameColors.BG_WIDGET};
                border: none}}
            QToolTip {{
                color: {FlameColors.TEXT_TOOLTIP};
                background-color: {FlameColors.BG_MEDIUM};
                border: 10px solid {FlameColors.BG_MEDIUM}}}""")

    def _insert_token(self, token: str) -> None:
        """Insert token value into token_dest LineEdit.

        If token is found in token_dict, inserts the corresponding value
        into token_dest at the current cursor position.

        Args:
            token: Token name (key) to look up in self.token_dict.

        Raises:
            AttributeError: If token_dest has been deleted or is invalid.
            RuntimeError: If token_dest.insert() fails due to runtime error.
        """
        if token in self.token_dict:
            try:
                self.token_dest.insert(self.token_dict[token])
            except AttributeError as error:
                raise AttributeError(
                    f'Cannot insert token "{token}": token_dest LineEdit widget '
                     'has been deleted or is invalid') from error
            except RuntimeError as error:
                raise RuntimeError(
                    f'Cannot insert token "{token}": token_dest.insert() '
                     'failed due to runtime error') from error

    def populate_menu(self, token_dict: dict[str, str]) -> None:
        """Populate the dropdown menu with tokens from token_dict.

        Creates a new menu widget and adds menu actions for each token in
        token_dict. Each action, when triggered, inserts the corresponding
        token_value into token_dest at the current cursor position.

        If self.sort is True, tokens are sorted case-insensitively first,
        then by case (lowercase precedes uppercase). If False, tokens
        maintain the dictionary's insertion order (Python 3.7+).

        Args:
            token_dict: Dictionary mapping token display names to token
                values. Keys are the names shown in the menu, values are
                the tokens inserted into the LineEdit. Format: {'Display
                Name': '<Token>'}. Can be empty (menu will have no items).
                Must have string keys and values if non-empty.

        Raises:
            TypeError: If token_dict keys or values are not strings.

        Note:
            This method replaces any existing menu. The token_dict is
            stored in self.token_dict and used for future token lookups.
            A parameter is used instead of self.token_dict to allow
            updating the menu with a new dictionary (e.g., from a setter).
        """
        self._check_token_dict(token_dict)
        self.token_dict = token_dict
        self.token_menu = QtWidgets.QMenu(self)
        self.token_menu.setFocusPolicy(QtCore.Qt.NoFocus)
        self.token_menu.setStyleSheet(f"""
            QMenu {{
                color: {FlameColors.TEXT_PRIMARY};
                background-color: {FlameColors.BG_WIDGET};
                border: none;
                font: 14px "Discreet"}}
            QMenu::item:selected {{
                color: {FlameColors.TEXT_SELECTED};
                background-color: {FlameColors.BG_SELECTED}}}""")
        self.setMenu(self.token_menu)

        if self.sort:
            tokens = sorted(self.token_dict.items(), key=self._get_token_names_sorted)
            for name, _token in tokens:
                self.token_menu.addAction(name, partial(self._insert_token, name))
        else:
            for name, _token in self.token_dict.items():
                self.token_menu.addAction(name, partial(self._insert_token, name))


class FlameTableWidget(QtWidgets.QTableWidget):
    """Custom Qt Widget Flame Table Widget.

    A custom table widget with Flame-style theming and enhanced functionality
    for working with tabular data. Provides convenient methods for
    adding/retrieving items by column name or index, and includes built-in
    sorting and row selection.

    Key Features:
        - Flame-themed styling with dark background and custom colors
        - Column access by name (string) or index (integer)
        - Automatic sorting enabled by default
        - Row-based selection behavior
        - Alternating row colors for better readability
        - Efficient O(1) column name lookups
        - Input validation for column headers and indices

    Usage:
        Basic initialization:
            >>> table = FlameTableWidget(['Name', 'Age', 'City'])
            >>> table.add_item(0, 'Name', 'John')
            >>> table.add_item(0, 'Age', '30')
            >>> table.add_item(0, 'City', 'New York')

        Accessing items by column name:
            >>> table.add_item(1, 'Name', 'Jane')  # Using column name
            >>> item = table.get_item(0, 'Name')   # Get by column name

        Accessing items by column index:
            >>> table.add_item(2, 0, 'Bob')        # Using column index
            >>> item = table.get_item(1, 0)        # Get by column index

        Getting selected rows:
            >>> selected = table.get_selected_rows()
            >>> # Returns: [{'Name': 'John', 'Age': '30', ...]

    Note:
        - Column headers must be unique, non-empty strings
        - Row and column indices are 0-based
        - All cell values are stored as strings
        - Vertical header is hidden by default
    """

    def __init__(self, column_headers: list[str]) -> None:
        """Initialize the FlameTableWidget instance.

        Sets up the table widget with the specified column headers, validates
        the input, initializes table properties, applies Flame-themed styling,
        and configures headers.

        Args:
            column_headers: List of column header names. Must be non-empty,
                contain no duplicates, and all elements must be non-empty
                strings. The order of headers determines the column order in
                the table.

        Raises:
            ValueError: If column_headers is empty, contains duplicates, or
                contains non-empty strings.

        Attributes:
            _column_headers (list[str]): List of column header names in order.
                Maintains the original order of columns as specified during
                initialization. Used for column ordering and header labels.

            _column_headers_map (dict[str, int]): Dictionary mapping column
                header names to their zero-based indices. Provides O(1) lookup
                performance for column name to index conversion. Created during
                initialization from _column_headers.

            _header_horiz (QHeaderView): Horizontal header widget. Configured
                with left alignment and custom Flame-themed styling.

            _header_vert (QHeaderView): Vertical header widget. Hidden by
                default and configured with custom styling.
        """
        super().__init__()

        self._check_column_headers(column_headers)
        self._column_headers = column_headers
        self._column_headers_map = {
            name: index for index, name in enumerate(column_headers)
        }
        self._init_table_properties()
        self._init_table_stylesheet()
        self._init_headers()

    def _check_column_headers(self, column_headers: list[str]) -> None:
        """Check column headers for validity.

        Args:
            column_headers: List of column header names to validate.

        Raises:
            ValueError: If column_headers is empty, contains duplicates, or
                contains non-empty strings.
        """
        if not column_headers:
            raise ValueError('column_headers cannot be empty')
        if len(column_headers) != len(set(column_headers)):
            raise ValueError('column_headers contains duplicates')
        if any(not header or not isinstance(header, str) for header in column_headers):
            raise ValueError('All column headers must be non-empty strings')

    def _init_table_properties(self) -> None:
        """Initialize basic table widget properties.

        Sets up size, column count, sorting, selection behavior, and
        header labels.
        """
        self.setMinimumSize(500, 250)
        self.setColumnCount(len(self._column_headers))
        self.setAlternatingRowColors(True)
        self.setSortingEnabled(True)
        self.setSelectionBehavior(QtWidgets.QAbstractItemView.SelectRows)
        self.setHorizontalHeaderLabels(self._column_headers)

    def _init_table_stylesheet(self) -> None:
        """Initialize all stylesheets for the table widget."""
        self.setStyleSheet(f"""
            QTableWidget {{
                background-color: {FlameColors.BG_DARKEST};
                alternate-background-color: {FlameColors.BG_DARKER};
                color: {FlameColors.TEXT_BRIGHT};
                font: 14px 'Discreet';
                gridline-color: {FlameColors.BG_DARKEST}}}
            QTableWidget::item {{
                border: 0px 10px 0px 0px;
                padding: 0px 15px 0px 5px}}
            QTableWidget::item:selected {{
                color: {FlameColors.TEXT_SELECTED};
                background-color: {FlameColors.BG_MEDIUM}}}
            QHeaderView::section {{
                color: black;
                font: 14px 'Discreet'}}""")

    def _init_headers(self) -> None:
        """Initialize horizontal and vertical headers.

        Sets up header properties, stylesheets, and visibility.
        """
        self._header_horiz = self.horizontalHeader()
        self._header_horiz.setDefaultAlignment(QtCore.Qt.AlignLeft)
        self._header_horiz.setStyleSheet(f"""
            ::section {{
                border: 0px;
                color: {FlameColors.TEXT_TABLE_HEADER};
                background-color: {FlameColors.BG_TABLE_HEADER};
                padding: 3px 3px 0px 8px}}""")

        self._header_vert = self.verticalHeader()
        self._header_vert.setDefaultSectionSize(24)
        self._header_vert.setVisible(False)
        self._header_vert.setStyleSheet("""
            ::section {
                border: 0px;
                padding: 0px}""")

    def get_column_index(self, column_name: str) -> int:
        """Get column index by column name.

        Args:
            column_name: Name of the column header.

        Returns:
            Column index (0-based).

        Raises:
            ValueError: If column name is not found.
        """
        if column_name not in self._column_headers_map:
            raise ValueError(
                f'Column "{column_name}" not found. '
                f'Available columns: {", ".join(self._column_headers)}'
            )
        return self._column_headers_map[column_name]

    def _get_column(self, column: Union[int, str]) -> int:
        """Resolve column identifier to column index.

        Converts a column name string to its index, or returns the column
        index directly if an integer is provided.

        Args:
            column: Column index (0-based) or column name string.

        Returns:
            Column index (0-based).

        Raises:
            ValueError: If column name is not found when using string.
        """
        return (
            self.get_column_index(column) if isinstance(column, str) else column
        )

    def add_item(
        self, row: int, column: Union[int, str], item: str
    ) -> None:
        """Add row if necessary, then add item to column.

        Args:
            row: Row index (0-based).
            column: Column index (0-based) or column name string.
            item: Text content for the cell.

        Raises:
            ValueError: If row index is negative, column name is not found when
                using string, or if column index is out of range.
        """
        if row < 0:
            raise ValueError(f'Row index must be non-negative, got {row}')
        if row + 1 > self.rowCount():
            self.insertRow(row)

        column_index = self._get_column(column)
        if column_index < 0 or column_index >= self.columnCount():
            raise ValueError(
                f'Column index {column_index} is out of range. '
                f'Valid range: 0 to {self.columnCount() - 1}'
            )
        self.setItem(row, column_index, QtWidgets.QTableWidgetItem(item))

    def get_item(
        self, row: int, column: Union[int, str]
    ) -> Optional[QtWidgets.QTableWidgetItem]:
        """Get item at specified row and column.

        Args:
            row: Row index (0-based).
            column: Column index (0-based) or column name string.

        Returns:
            QTableWidgetItem at the specified position, or None if not found.

        Raises:
            ValueError: If column name is not found when using string.
        """
        column_index = self._get_column(column)
        return self.item(row, column_index)

    def _get_row_dict(self, row: int) -> dict[str, str]:
        """Get a single row's data as a dictionary.

        Args:
            row: The row index (0-based).

        Returns:
            Dictionary with column headers as keys and cell values as values.
            All values are strings (empty string if cell is None).
        """
        return {
            self._column_headers[col]: (
                self.item(row, col).text()
                if self.item(row, col)
                else ''
            )
            for col in range(self.columnCount())
        }

    def get_selected_rows(self) -> list[dict[str, str]]:
        """Get data from selected visible rows as dictionaries.

        Returns:
            List of dictionaries, one per selected row. Each dictionary uses
            column header names as keys and cell values as values. All values
            are strings (empty string if cell is None).
        """
        result = []
        selected_rows = self.selectionModel().selectedRows()

        if not selected_rows:
            return result

        for row_index_model in selected_rows:
            row_index = row_index_model.row()
            if not self.isRowHidden(row_index):
                result.append(self._get_row_dict(row_index))
        return result


class Preset:
    """An single Preset object.

    The Element Tree element would appear as below:
    <preset name="preset name"></preset>
    """

    def __init__(self, *, name: str, **kwargs: Any) -> None:
        """Initialize the object.

        Args:
            name: Name of the preset. Must be a non-empty string.
            **kwargs: Additional preset attributes to store.

        Raises:
            TypeError: If name is not a string.
            ValueError: If name is empty.
        """
        if not isinstance(name, str):
            raise TypeError(
                f'name must be a string, got {type(name).__name__}')
        if not name:
            raise ValueError('name cannot be empty')
        self.name = name
        for key, value in kwargs.items():
            setattr(self, key, value)

    @property
    def element(self) -> Etree.Element:
        """Add preset Element object to the presets Element Tree."""
        preset = Etree.Element(
            'preset',
            attrib=self.__dict__,
        )
        return preset

    @element.setter
    def element(self, element: Etree.Element) -> None:
        for attribute, value in element.attrib.items():
            setattr(self, attribute, value)


class SettingsStore:
    """Manages application settings stored as XML.

    This class provides a high-level interface for reading, writing, and
    managing preset configurations stored in an XML file. It handles XML
    parsing, validation, and provides methods to add, delete, update, and query
    presets.

    The XML structure follows this hierarchy:

    .. code-block:: xml

        <settings>
            <script_name>Script Name
                <version>X.X.X
                    <presets>
                        <preset name="preset_name" path="..." pattern="..." find="...">
                        </preset>
                    </presets>
                </version>
            </script_name>
        </settings>

    Each preset element can have the following attributes:
        - name: Unique identifier for the preset (required)
        - path: File path template
        - pattern: Filename pattern template
        - find: Search pattern

    Example:
        >>> store = SettingsStore('/path/to/settings.xml')
        >>> store.add_preset(name='My Preset', path='/some/path', pattern='<DD>')
        >>> store.save()
        >>> presets = store.preset_names
        >>> store.delete(name='My Preset')
    """  # noqa: W505

    # XML tree element names
    ELEMENT_ROOT = 'settings'
    ELEMENT_SCRIPT_NAME = 'script_name'
    ELEMENT_VERSION = 'version'
    ELEMENT_PRESETS = 'presets'
    ELEMENT_PRESET = 'preset'

    # Preset attribute names
    PRESET_TAG_NAME = 'name'
    PRESET_TAG_PATH = 'path'
    PRESET_TAG_PATTERN = 'pattern'
    PRESET_TAG_FIND = 'find'

    def __init__(self, file: str) -> None:
        """Initialize the instance.

        Args:
            file: Filepath of existing or to be created XML file of settings.
        """
        self.file = file
        self.root = None
        self.tree = None
        self._presets = None
        self.load()

    def load(self) -> None:
        """Load settings from XML file and initialize the XML tree.

        If the file exists, attempts to parse it. If parsing fails (corrupted
        or malformed XML), creates a new empty XML tree structure. If the file
        doesn't exist, creates a new empty XML tree structure.

        After loading or creating the tree, initializes the root element and
        presets container element.
        """
        if os.path.isfile(self.file):
            try:
                self.tree = Etree.parse(self.file)
            except (Etree.ParseError, OSError) as error:
                print(f'Error parsing settings file: {error}. Creating new file.')
                self._init_tree()
        else:
            self._init_tree()

        self._get_settings_root()
        self._get_settings_presets()

    def _init_tree(self) -> None:
        """Create a new empty XML tree with the required structure.

        See class docstring for XML structure.
        """
        settings = Etree.Element(self.ELEMENT_ROOT)

        name = Etree.SubElement(settings, self.ELEMENT_SCRIPT_NAME)
        name.text = TITLE

        version = Etree.SubElement(name, self.ELEMENT_VERSION)
        version.text = VERSION

        _presets = Etree.SubElement(version, self.ELEMENT_PRESETS)
        self.tree = Etree.ElementTree(settings)

    def _get_settings_root(self) -> None:
        """Store the root element of the XML tree.

        Retrieves and stores the root element ('settings') from the
        ElementTree.
        """
        self.root = self.tree.getroot()

    def _get_presets_path(self) -> str:
        """Get the XPath to the presets element."""
        return (
            f'{self.ELEMENT_SCRIPT_NAME}/'
            f'{self.ELEMENT_VERSION}/'
            f'{self.ELEMENT_PRESETS}'
        )

    def _get_presets_element(self) -> Optional[Etree.Element]:
        """Get the presets container element from the XML tree.

        Returns:
            The presets element, or None if the XML structure is invalid.
        """
        return self.root.find(self._get_presets_path())

    def _get_settings_presets(self) -> None:
        """Store the presets container element from the XML tree.

        Locates and stores the presets container element. If the element cannot
        be found (invalid XML structure), rebuilds the entire tree structure
        and then locates the presets element again.
        """
        self._presets = self._get_presets_element()
        if self._presets is None:
            # Rebuild tree if structure is invalid
            self._init_tree()
            self._get_settings_root()
            self._presets = self._get_presets_element()

    def get_presets(self) -> list[Etree.Element]:
        """Return a list of preset Element objects.

        Returns:
            List of ElementTree Element objects representing presets.
            Returns empty list if no presets exist or XML structure is invalid.

        Note:
            The returned elements are mutable references to the XML tree.
            Modifications to these elements will affect the underlying tree.
        """
        return self._presets.findall(self.ELEMENT_PRESET)

    def find_preset(self, name: str) -> Optional[Etree.Element]:
        """Find a preset element by name.

        Args:
            name: The preset name to search for.

        Returns:
            The preset element if found, None otherwise.
        """
        for preset in self.get_presets():
            if preset.get(self.PRESET_TAG_NAME) == name:
                return preset
        return None

    def delete(self, *ignore: Any, name: str) -> None:
        """Delete a preset element from the XML tree by name.

        Args:
            *ignore: Additional positional arguments are not allowed.
            name: The name of the preset to delete.

        Raises:
            ValueError: If additional positional arguments are provided, or if
                a preset with the given name does not exist.

        Note:
            Changes are not persisted to disk until save() is called.
        """
        if ignore:
            raise ValueError(
                'SettingsStore.delete() only accepts "name" keyword argument.')
        preset = self.find_preset(name)
        if preset is None:
            raise ValueError(f'Preset "{name}" does not exist.')
        self._presets.remove(preset)

    def sort(self) -> None:
        """Alphabetically sort presets by name attribute.

        Sorts all preset elements in-place based on their 'name' attribute.
        The sorting is case-sensitive and uses the default string comparison.
        Presets without a name attribute are sorted as empty strings.

        Note:
            This modifies the XML tree structure directly. Changes are not
            persisted to disk until save() is called.
        """
        self._presets[:] = sorted(
            self._presets,
            key=lambda preset: preset.get(self.PRESET_TAG_NAME, '')
        )

    def add_preset(self, **kwargs: Any) -> None:
        """Add preset Element object to the presets Element Tree.

        Args:
            **kwargs: Preset attributes. Must include 'name' at minimum.

        Raises:
            ValueError: If 'name' attribute is missing or empty.
        """
        if self.PRESET_TAG_NAME not in kwargs or not kwargs[self.PRESET_TAG_NAME]:
            raise ValueError(
                f'Preset must have a non-empty "{self.PRESET_TAG_NAME}" attribute'
            )
        preset = Preset(**kwargs)
        self._presets.append(preset.element)

    def overwrite_preset(
            self,
            name: Optional[str] = None,
            path: Optional[str] = None,
            pattern: Optional[str] = None,
            find: Optional[str] = None
    ) -> None:
        """Update attributes of an existing preset in the XML tree.

        Args:
            name: The name of the preset to update. Required to locate the
                preset.
            path: New path value to set (optional).
            pattern: New pattern value to set (optional).
            find: New find value to set (optional).

        Note:
            If a preset with the given name doesn't exist, this method
            silently does nothing (no error is raised). Only provided
            attributes are updated; None values are ignored.
        """
        preset = self.find_preset(name)
        if preset is not None:
            preset.set(self.PRESET_TAG_PATH, path)
            preset.set(self.PRESET_TAG_PATTERN, pattern)
            preset.set(self.PRESET_TAG_FIND, find)

    def save(self) -> None:
        """Write the XML tree to the settings file.

        Creates the directory path if it doesn't exist, then writes the
        current XML tree structure to the file specified during initialization.

        Raises:
            OSError: If the file cannot be written (e.g., permission denied,
                disk full, or invalid path).
        """
        try:
            dirpath = os.path.dirname(self.file)
            if not os.path.exists(dirpath):
                os.makedirs(dirpath)
            self.tree.write(self.file)
        except OSError as error:
            raise OSError(f'Failed to save settings to {self.file}: {error}') from error

    @property
    def preset_names(self) -> list[str]:
        """Return a list of all preset names.

        Returns:
            List of preset name strings.  Returns empty list if no valid
            presets exist.
        """
        return [
            preset.get(self.PRESET_TAG_NAME, '')
            for preset in self.get_presets()
            if preset.get(self.PRESET_TAG_NAME)
        ]

    @property
    def presets(self) -> dict[str, Preset]:
        """Return a dictionary of Preset objects keyed by preset name.

        Returns:
            Dictionary mapping preset names to Preset objects. Each Preset
            object wraps an ElementTree Element and provides convenient
            attribute access.
        """
        results = {}
        for preset_element in self._presets:
            preset_name = preset_element.get(self.PRESET_TAG_NAME, '')
            if preset_name:
                preset = Preset(name=preset_name)
                preset.element = preset_element
                results[preset.name] = preset
        return results


class Token(NamedTuple):
    """Represents a token with its pattern and value.

    Attributes:
        pattern: The token pattern string (e.g., '<DD>', '<project>')
        value: The actual value to substitute (e.g., '15', 'MyProject')
    """
    pattern: str
    value: str


class TokenStore:
    """Store all available tokens for a Flame API object.

    This class generates and stores token patterns and values that can be used
    for string substitution in file paths and names. Tokens include generic
    tokens (date/time, project, user) and object-specific tokens based on the
    type of Flame object (media panel objects or timeline objects).

    Attributes:
        flame_object: The Flame API object (PyClip, PySequence, or PySegment)
        now: Datetime object used for all time-based tokens
        tokens: Dictionary mapping token names to Token objects containing
            pattern and value

    Example:
        >>> store = TokenStore(flame_segment, epoch=datetime.now())
        >>> store.tokens['Day'].pattern  # '<DD>'
        >>> store.tokens['Day'].value     # '15'
        >>> store.name_token_pairs        # {'Day': '<DD>', ...}
    """
    flame_object: Union[
        flame.PyClip,
        flame.PySequence,
        flame.PySegment,
    ]

    MEDIA_PANEL_OBJECTS = (
        flame.PyClip,
        flame.PySequence,
    )

    TIMELINE_OBJECTS = (
        flame.PySegment,
    )

    def __init__(
            self,
            flame_object,
            epoch: Optional[dt.datetime] = None
    ) -> None:
        """Initialize the TokenStore instance.

        Args:
            flame_object: Flame API object (PyClip, PySequence, PySegment,
                etc).  Determines which object-specific tokens will be
                available.
            epoch: Optional datetime object. If provided, all time-based tokens
                will use this exact moment, ensuring consistency across
                multiple token generations.  If None, uses the current
                datetime.

        Note:
            Tokens are generated immediately upon initialization. This includes
            generic tokens (date/time, project, user) and object-specific
            tokens based on the flame_object type.
        """
        self.flame_object = flame_object
        self.now = epoch if epoch is not None else dt.datetime.now()
        self.tokens: dict[str, Token] = {}
        self.get_tokens()

    def _get_parent_sequence(self) -> object:
        """Get the parent PySequence or PyClip.

        Traverses up the parent hierarchy until finding a PySequence or PyClip
        that contains the current flame object.

        Returns:
            The parent PySequence or PyClip object.

        Note:
            A PyClip can contain segments but may not be a PySequence, so both
            types are checked during traversal.
        """
        parents = []
        child = self.flame_object

        while child:
            # a PyClip can contain segments but not be a PySequence
            if isinstance(child, flame.PyClip):
                break
            if isinstance(child, flame.PySequence):
                break
            child = child.parent
            parents.append(child)

        parent_sequence = parents[-1]
        return parent_sequence

    def get_tokens(self) -> None:
        """Generate all available tokens for the flame object.

        Populates the tokens dictionary with:
        - Generic tokens: date/time, project, user (always available)
        - Media panel tokens: colour space (for PyClip, PySequence)
        - Timeline tokens: shot name, segment name, sequence name (for
              PySegment)

        Note:
            This method is called automatically during initialization. It
            determines which object-specific tokens to generate based on the
            flame_object type.
        """
        self._get_tokens_generic()

        if isinstance(self.flame_object, self.MEDIA_PANEL_OBJECTS):
            self._get_tokens_media_panel()
        if isinstance(self.flame_object, self.TIMELINE_OBJECTS):
            self._get_tokens_timeline()

    def _get_tokens_generic(self) -> None:
        """Generate generic tokens available for all Flame objects.

        Creates tokens for:
        - Date/time: Day, Month, Year (YYYY/YY), Hour (12hr/24hr), Minute,
              AM/PM
        - Project: Current project name
        - User: Current user name

        All time-based tokens use the same datetime (self.now) to ensure
        consistency.
        """
        self.tokens['am/pm'] = Token('<pp>', self.now.strftime('%p').lower())
        self.tokens['AM/PM'] = Token('<PP>', self.now.strftime('%p').upper())
        self.tokens['Day'] = Token('<DD>', self.now.strftime('%d'))
        self.tokens['Hour (12hr)'] = Token('<hh>', self.now.strftime('%I'))
        self.tokens['Hour (24hr)'] = Token('<HH>', self.now.strftime('%H'))
        self.tokens['Minute'] = Token('<mm>', self.now.strftime('%M'))
        self.tokens['Month'] = Token('<MM>', self.now.strftime('%m'))
        self.tokens['Project'] = Token('<project>', flame.project.current_project.name)
        self.tokens['User'] = Token('<user>', flame.users.current_user.name)
        self.tokens['Year (YYYY)'] = Token('<YYYY>', self.now.strftime('%Y'))
        self.tokens['Year (YY)'] = Token('<YY>', self.now.strftime('%y'))

    def _get_tokens_media_panel(self) -> None:
        """Generate tokens specific to media panel objects.

        Creates tokens for:
        - Colour Space: The color space of the media panel object

        Note:
            This method is only called for PyClip and PySequence objects.  If
            the colour space cannot be retrieved, an empty string is used.
        """
        self.tokens['Colour Space'] = Token(
            '<colour space>',
            self._get_token_colour_space() or ''
        )

    def _get_tokens_timeline(self) -> None:
        """Generate tokens specific to timeline objects (PySegment).

        Creates tokens for:
        - Shot Name: The shot name from the segment
        - Segment Name: The name of the segment itself
        - Sequence Name: The name of the parent sequence containing the segment

        Note:
            This method is only called for PySegment objects.  If any token
            value cannot be retrieved, an empty string is used.
        """
        self.tokens['Shot Name'] = Token(
            '<shot name>',
            self._get_token_shot_name() or ''
        )
        self.tokens['Segment Name'] = Token(
            '<segment name>',
            self._get_token_segment_name() or ''
        )
        self.tokens['Sequence Name'] = Token(
            '<name>',
            self._get_token_sequence_name() or ''
        )

    def _get_token(self, getter: Callable[[], Any]) -> Optional[str]:
        """Safely retrieve a token value with error handling.

        Executes the provided callable and handles TypeError exceptions that
        may occur when accessing Flame API attributes that don't exist or
        aren't available for the current object type.

        Args:
            getter: Callable (typically a method reference) that returns the
                token value when called. Should not take any arguments.

        Returns:
            Token value converted to string, or None if TypeError occurs or the
            result is None.

        Example:
            >>> self._get_token(self.flame_object.get_colour_space)
            'Rec.709'
            >>> self._get_token(invalid_object.method)
            None
        """
        try:
            result = getter()
            return str(result) if result is not None else None
        except TypeError:
            return None

    def _get_token_colour_space(self) -> Optional[str]:
        """Get the color space of the media panel object.

        Returns:
            Color space name as string (e.g., 'Rec.709', 'sRGB'), or None if
            the color space cannot be retrieved or the object doesn't support
            it.

        Note:
            Only available for PyClip and PySequence objects. Returns None for
            other object types.
        """
        return self._get_token(self.flame_object.get_colour_space)

    def _get_token_shot_name(self) -> Optional[str]:
        """Get the shot name from the segment.

        Returns:
            Shot name as string, or None if the shot name cannot be retrieved
            or the segment doesn't have a shot name attribute.

        Note:
            Only available for PySegment objects. Returns None for other object
            types.
        """
        return self._get_token(self.flame_object.shot_name.get_value)

    def _get_token_segment_name(self) -> Optional[str]:
        """Get the name of the segment.

        Returns:
            Segment name as string, or None if the name cannot be retrieved or
            the object doesn't have a name attribute.

        Note:
            Only available for PySegment objects. Returns None for other object
            types.
        """
        return self._get_token(self.flame_object.name.get_value)

    def _get_token_sequence_name(self) -> Optional[str]:
        """Get the name of the parent sequence containing the segment.

        Traverses up the parent hierarchy to find the containing sequence or
        clip, then retrieves its name.

        Returns:
            Parent sequence/clip name as string, or None if the parent sequence
            cannot be found or its name cannot be retrieved.

        Note:
            Only available for PySegment objects. Returns None for other object
            types.
        """
        return self._get_token(self._get_parent_sequence().name.get_value)

    @property
    def name_token_pairs(self) -> dict[str, str]:
        """Get token names mapped to their pattern strings.

        Returns a simplified dictionary containing only token names and their
        pattern strings (e.g., '<DD>', '<project>'), suitable for use with
        FlameTokenPushButton and other UI components that need token patterns.

        Returns:
            Dictionary mapping token display names to pattern strings.

        Example:
            {'Day': '<DD>', 'Project': '<project>', 'Shot Name': '<shot name>'}

        Note:
            This property extracts only the pattern from each Token object,
            discarding the actual values. Use self.tokens to access full Token
            objects with both pattern and value.
        """
        return {name: token.pattern for name, token in self.tokens.items()}


class SavePresetWindow(QtWidgets.QDialog):
    """Dialog window for saving presets with a name.

    This dialog provides a simple interface for users to enter a name when
    saving a preset configuration. It displays a text input field for the
    preset name and Save/Cancel buttons.

    The dialog is modal, meaning it blocks interaction with the parent window
    until the user either accepts (Save) or rejects (Cancel) the dialog.

    Usage:
        The dialog should be shown using exec() or exec_(). After the dialog
        closes, check the return value:
        - QDialog.Accepted: User clicked Save
        - QDialog.Rejected: User clicked Cancel

        Access the entered name via the `name` property.

    Example:
        >>> window = SavePresetWindow(parent_widget)
        >>> window.name = 'Default Preset'  # Pre-fill the name
        >>> if window.exec() == QtWidgets.QDialog.Accepted:
        ...     preset_name = window.name
        ...     # Save the preset with this name
    """

    def __init__(self, parent: Optional[QtWidgets.QWidget]) -> None:
        """Initialize the save preset dialog window.

        Args:
            parent: Optional parent Qt widget.

        Note:
            PySide can behave unexpectedly when a parent widget is not
            provided. For example, the MainWindow could get lost behind the
            Flame app window.
        """
        super().__init__(parent)
        self.dimensions = {'x': 500, 'y': 100}
        self._labels = {}
        self._line_edits = {}
        self._buttons = {}
        self._layouts = {}
        self._init_window()

    def _init_widgets(self) -> None:
        """Initialize all widgets used in the window."""
        # Labels
        self._labels['preset_name'] = FlameLabel('Preset Name', 'normal')

        # Line Edits
        self._line_edits['preset_name'] = FlameLineEdit('')

        # Buttons
        self._buttons['save'] = FlameButton(
            'Save', self.accept, button_color='blue', button_width=110)
        self._buttons['cancel'] = FlameButton(
            'Cancel', self.reject, button_width=110)

    def _init_layouts(self):
        """Initialize all layouts used in the window."""
        self._layouts['grid'] = QtWidgets.QGridLayout()
        self._layouts['grid'].setVerticalSpacing(10)
        self._layouts['grid'].setHorizontalSpacing(10)
        self._layouts['grid'].addWidget(self._labels['preset_name'], 0, 0)
        self._layouts['grid'].addWidget(self._line_edits['preset_name'], 0, 1)

        self._layouts['hbox'] = QtWidgets.QHBoxLayout()
        self._layouts['hbox'].addStretch(1)
        self._layouts['hbox'].addWidget(self._buttons['cancel'])
        self._layouts['hbox'].addWidget(self._buttons['save'])

        self._layouts['vbox'] = QtWidgets.QVBoxLayout()
        self._layouts['vbox'].setContentsMargins(20, 20, 20, 20)
        self._layouts['vbox'].addLayout(self._layouts['grid'])
        self._layouts['vbox'].addSpacing(20)
        self._layouts['vbox'].addLayout(self._layouts['hbox'])

    def _init_window(self) -> None:
        """Initialize the window."""
        self.setMinimumSize(
                self.dimensions['x'], self.dimensions['y'])

        self.setStyleSheet('background-color: #272727')
        self.setWindowTitle('Save Preset As...')

        # Center Window
        resolution = QtGui.QGuiApplication.primaryScreen().screenGeometry()
        self.move(
            (resolution.width() / 2) - (self.dimensions['x'] / 2),
            (resolution.height() / 2) - (self.dimensions['y'] / 2 + 44))

        self._init_widgets()
        self._init_layouts()
        self.setLayout(self._layouts['vbox'])

    @property
    def name(self) -> str:
        """Get the preset name."""
        return self._line_edits['preset_name'].text()

    @name.setter
    def name(self, string: str) -> None:
        """Set the present name."""
        self._line_edits['preset_name'].setText(string)


class MainWindow(WindowMixin, QtWidgets.QWidget):
    """Main application window for FindSegmentApplyType.

    This class provides the primary interface for the application, including:
    - Preset selection and management (save/delete)
    - Path and pattern input fields for file generation
    - Segment filtering
    - Token insertion for pattern templates
    - Segments table display
    - OK/Cancel action buttons

    The window uses Qt signals to communicate user interactions to the
    controller class (FindSegmentApplyType), following a view-controller
    pattern.

    Attributes:
        segments_table: FlameTableWidget instance with segment information.
        signal_preset: Emitted when preset selection changes.
        signal_save: Emitted when Save preset button is clicked.
        signal_delete: Emitted when Delete preset button is clicked.
        signal_path: Emitted when path line edit text changes.
        signal_pattern: Emitted when pattern line edit text changes.
        signal_find: Emitted when find line edit text changes.
        signal_find_btn: Emitted when Find Segment button is toggled.
        signal_ok: Emitted when OK button is clicked.
        signal_cancel: Emitted when Cancel button is clicked.
    """
    signal_preset = QtCore.Signal()
    signal_save = QtCore.Signal()
    signal_delete = QtCore.Signal()
    signal_path = QtCore.Signal(str)
    signal_pattern = QtCore.Signal(str)
    signal_find = QtCore.Signal(str)
    signal_find_btn = QtCore.Signal()
    signal_ok = QtCore.Signal()
    signal_cancel = QtCore.Signal()

    def __init__(self, parent_widget: Optional[QtWidgets.QWidget] = None) -> None:
        """Initialize the main window instance.

        Args:
            parent_widget: Optional parent Qt widget.

        Note:
            PySide can behave unexpectedly when a parent widget is not
            provided. For example, the MainWindow could get lost behind the
            Flame app window.
        """
        super().__init__(parent=parent_widget)
        self._labels = {}
        self._line_edits = {}
        self._buttons = {}
        self.segments_table: FlameTableWidget
        self._layouts = {}
        self._init_window()

    def _init_labels(self) -> None:
        """Initialize all label widgets used in the window."""
        self._labels['preset'] = FlameLabel('Preset')
        self._labels['path'] = FlameLabel('Path')
        self._labels['pattern'] = FlameLabel('Pattern')

    def _init_line_edits(self) -> None:
        """Initialize all line edit widgets used in the window."""
        self._line_edits['path'] = FlameLineEditFileBrowse('dir')
        self._line_edits['path'].textChanged.connect(self.signal_path.emit)

        self._line_edits['pattern'] = FlameLineEdit('')
        self._line_edits['pattern'].textChanged.connect(self.signal_pattern.emit)

        self._line_edits['find'] = FlameLineEdit('')
        self._line_edits['find'].textChanged.connect(self.signal_find.emit)

    def _init_buttons(self) -> None:
        """Initialize all button widgets used in the window."""
        self._buttons['preset'] = FlamePushButtonMenu(
            '',
            [],
            menu_action=self.signal_preset.emit,
        )
        # over to Save btn
        self._buttons['preset'].setMaximumSize(QtCore.QSize(4000, 28))

        self._buttons['preset_save'] = FlameButton(
            'Save', self.signal_save.emit, button_width=110)
        self._buttons['preset_delete'] = FlameButton(
            'Delete', self.signal_delete.emit, button_width=110)

        self._buttons['tokens'] = FlameTokenPushButton(
            'Add Token', {}, self._line_edits['pattern'], sort=True)

        self._buttons['find_segment'] = FlamePushButton(
            'Find Segment',
            bool(self._line_edits['find'].text()),
            self.signal_find_btn.emit
        )

        self._buttons['ok'] = FlameButton(
             'Ok', self.signal_ok.emit, button_color='blue')
        self._buttons['ok'].setAutoDefault(True)  # doesnt make Enter key work
        self._buttons['cancel'] = FlameButton('Cancel', self.signal_cancel.emit)

    def _init_tables(self) -> None:
        """Initialize the segments table widget.

        Creates a FlameTableWidget with columns for displaying segment
        information:
        - Segment #: Sequential number for each segment
        - Sequence: Name of the parent sequence
        - Segment: Name of the segment
        - Record In: Timecode for segment start
        - Record Out: Timecode for segment end
        - Filename: Generated filepath for the Type TimelineFX setup file

        The table is not editable by the user.
        """
        table_columns = [
            'Segment #',
            'Sequence',
            'Segment',
            'Record In',
            'Record Out',
            'Filename',
        ]
        self.segments_table = FlameTableWidget(table_columns)
        self.segments_table.setEditTriggers(QtWidgets.QAbstractItemView.NoEditTriggers)

    def _init_layouts(self) -> None:
        """Initialize and configure all layout managers for the window."""
        self._layouts['grid'] = QtWidgets.QGridLayout()
        self._layouts['grid'].setHorizontalSpacing(10)
        self._layouts['grid'].setVerticalSpacing(10)

        self._layouts['grid'].addWidget(self._labels['preset'], 0, 0)
        self._layouts['grid'].addWidget(self._buttons['preset'], 0, 1)
        self._layouts['grid'].addWidget(self._buttons['preset_save'], 0, 2)
        self._layouts['grid'].addWidget(self._buttons['preset_delete'], 0, 3)
        self._layouts['grid'].addWidget(self._labels['path'], 1, 0)
        self._layouts['grid'].addWidget(self._line_edits['path'], 1, 1)
        self._layouts['grid'].addWidget(self._labels['pattern'], 2, 0)
        self._layouts['grid'].addWidget(self._line_edits['pattern'], 2, 1)
        self._layouts['grid'].addWidget(self._buttons['tokens'], 2, 2)
        self._layouts['grid'].addWidget(self._buttons['find_segment'], 3, 0)
        self._layouts['grid'].addWidget(self._line_edits['find'], 3, 1)

        self._layouts['hbox'] = QtWidgets.QHBoxLayout()
        self._layouts['hbox'].addWidget(self.segments_table)

        self._layouts['hbox2'] = QtWidgets.QHBoxLayout()
        self._layouts['hbox2'].addStretch(1)
        self._layouts['hbox2'].addWidget(self._buttons['cancel'])
        self._layouts['hbox2'].addWidget(self._buttons['ok'])

        self._layouts['vbox'] = QtWidgets.QVBoxLayout()
        self._layouts['vbox'].setContentsMargins(20, 20, 20, 20)
        self._layouts['vbox'].addLayout(self._layouts['grid'])
        self._layouts['vbox'].addSpacing(20)
        self._layouts['vbox'].addLayout(self._layouts['hbox'])
        self._layouts['vbox'].addSpacing(20)
        self._layouts['vbox'].addLayout(self._layouts['hbox2'])

    def _init_window(self) -> None:
        """Build and configure the complete window interface.

        Sets window properties (size, style, title, flags), initializes all
        widgets (labels, line edits, buttons, tables), arranges them in
        layouts, sets the main layout, and centers the window on screen.

        This method is called during initialization to set up the entire GUI.
        """
        self.setMinimumSize(1400, 740)
        self.setStyleSheet('background-color: #272727')
        self.setWindowTitle(TITLE_VERSION)

        # Mac needs this to close the window
        self.setAttribute(QtCore.Qt.WA_DeleteOnClose)

        # Keeps on top of Flame but not other windows
        self.setWindowFlags(QtCore.Qt.Tool)

        # Widgets
        self._init_labels()
        self._init_line_edits()
        self._init_tables()
        self._init_buttons()

        # Layouts
        self._init_layouts()
        self.setLayout(self._layouts['vbox'])
        self._center_window()

    @property
    def preset(self) -> str:
        """Get or set the currently selected preset name.

        Returns:
            String of the currently selected preset name.  Returns empty string
            if no preset is selected.
        """
        return self._buttons['preset'].text()

    @preset.setter
    def preset(self, string: str) -> None:
        self._buttons['preset'].setText(string)

    @property
    def presets(self) -> list[str]:
        """Get or set a list of available preset names.

        Returns:
            List of preset name strings currently available in the preset
            dropdown menu. Returns empty list if no presets are available.
        """
        return [
            action.text() for action in
            self._buttons['preset'].menu.actions()
        ]

    @presets.setter
    def presets(self, presets: list[str]) -> None:
        self._buttons['preset'].populate_menu(presets)

    @property
    def path(self) -> str:
        """Get or set the current path value.

        Returns:
            The directory path string entered in the path line edit field.
        """
        return self._line_edits['path'].text()

    @path.setter
    def path(self, string: str) -> None:
        self._line_edits['path'].setText(string)

    @property
    def pattern(self) -> str:
        """Get or set the current pattern value.

        Returns:
            The filename pattern template string entered in the pattern line
            edit field.
        """
        return self._line_edits['pattern'].text()

    @pattern.setter
    def pattern(self, string: str) -> None:
        self._line_edits['pattern'].setText(string)

    @property
    def find(self) -> str:
        """Get or set the current find filter text.

        Returns:
            The search string entered in the find line edit field, used to
            filter segments by name.
        """
        return self._line_edits['find'].text()

    @find.setter
    def find(self, string: str) -> None:
        self._line_edits['find'].setText(string)

    @property
    def find_btn_enabled(self) -> bool:
        """Get or set the enabled/checked state of the Find Segment button.

        Returns:
            True if the Find Segment button is checked (filtering enabled),
            False otherwise.
        """
        return self._buttons['find_segment'].isChecked()

    @find_btn_enabled.setter
    def find_btn_enabled(self, boolean: bool) -> None:
        self._buttons['find_segment'].setChecked(boolean)

    @property
    def find_enabled(self) -> bool:
        """Get or set the enabled state of the Find line edit widget.

        Returns:
            True if the find line edit is enabled (user can type), False if
            it is disabled (grayed out).
        """
        return self._line_edits['find'].isEnabled()

    @find_enabled.setter
    def find_enabled(self, boolean: bool) -> None:
        self._line_edits['find'].setEnabled(boolean)

    @property
    def tokens(self) -> dict[str, str]:
        """Get or set the dictionary of available tokens.

        Returns:
            Dictionary mapping token display names to token pattern strings
            (e.g., {'Day': '<DD>', 'Project': '<project>'}). These tokens
            can be inserted into the pattern field via the token button menu.
        """
        return self._buttons['tokens'].token_dict

    @tokens.setter
    def tokens(self, tokens_dict: dict[str, str]) -> None:
        self._buttons['tokens'].populate_menu(tokens_dict)


class FindSegmentApplyType:
    """Find segments and load Type TimelineFX setups.

    This class provides a GUI interface for finding segments in Flame
    sequences, generating filepaths for Type TimelineFX setups using
    token-based patterns, and applying those setups to selected segments. It
    supports preset management, filtering, and batch processing of segments.

    Attributes:
        selection: Tuple of selected Flame objects (sequences/clips) from the
            API.
        _settings: Dictionary containing settings file path and SettingsStore
            instance.
        _data: Dictionary containing segments list, timestamp, token cache, and
            filepaths.
        _windows: Dictionary containing references to all GUI windows.
    """

    def __init__(self, selection: tuple[object, ...]) -> None:
        """Initialize FindSegmentApplyType and set up the GUI.

        Load settings, find segments in the selection, creates GUI windows,
        connect signals, populate the table, and display the main window.

        Args:
            selection: Tuple of selected Flame objects (PySequence or PyClip)
                provided by the Flame API.
        """
        self.selection = selection

        self._message(TITLE_VERSION)
        self._message(f'Script called from {__file__}')

        # Settings
        self._settings = {
            'file': None,
            'store': None,
        }
        self._get_settings_file()
        self._load_settings()

        # Data
        self._data = {
            'segments': [],
            'now': dt.datetime.now(),
            'segment_tokens': {},  # dict mapping index for lazy loading and caching
            'filepaths': {},  # dict mapping index
        }
        self._find_segments()

        # Windows
        self._windows = {
            'parent': self._get_flame_main_window(),
            'main': None,
            'save': None,
            'progress': None,
        }
        self._windows['main'] = MainWindow(self._windows['parent'])
        self._windows['save'] = SavePresetWindow(self._windows['main'])

        # Window Starting Values
        self._windows['main'].preset = (
            self._settings['store'].preset_names[0] if
            self._settings['store'].preset_names else None
        )
        self._windows['main'].presets = self._settings['store'].preset_names
        self._windows['main'].path = self._get_path()
        self._windows['main'].pattern = self._get_pattern()
        self._windows['main'].find = self._get_find()
        self._find_toggle()
        self._windows['main'].tokens = self._populate_token_button()

        # Window Signals
        self._windows['main'].signal_preset.connect(self._preset_update)
        self._windows['main'].signal_save.connect(self._preset_save_button)
        self._windows['main'].signal_delete.connect(self._preset_delete_button)
        self._windows['main'].signal_path.connect(self._refresh_filenames)
        self._windows['main'].signal_pattern.connect(self._refresh_filenames)
        self._windows['main'].signal_find_btn.connect(self._find_button)
        self._windows['main'].signal_find.connect(self._find_update)
        self._windows['main'].signal_ok.connect(self.ok_button)
        self._windows['main'].signal_cancel.connect(self.cancel_button)

        # Table
        self._populate_table()

        self._windows['main'].show()

    @staticmethod
    def _message(string: str) -> None:
        """Print message to shell window with prefix.

        Args:
            string: Message string to print. The global MESSAGE_PREFIX is
                prepended to the message.
        """
        print(' '.join([MESSAGE_PREFIX, string]))

    @staticmethod
    def get_parent_sequence(child: object) -> object:
        """Get the parent sequence or clip containing the Flame object.

        Traverses up the parent hierarchy until finding a PySequence or PyClip.
        Stops at PyClip as well, because clips can contain segments.

        Args:
            child: Flame object to find the parent sequence/clip for.

        Returns:
            The parent PySequence or PyClip object.
        """
        parents = []

        while child:
            # a PyClip can contain segments but not be a PySequence
            if isinstance(child, flame.PyClip):
                break
            if isinstance(child, flame.PySequence):
                break
            child = child.parent
            parents.append(child)

        parent_sequence = parents[-1]
        return parent_sequence

    def _get_preset_value(self, attribute: str, default: str) -> str:
        """Get a preset attribute value or return default.

        Args:
            attribute: Name of the preset attribute ('path', 'pattern', etc).
            default: Default value if preset not found.

        Returns:
            The preset attribute value or default.
        """
        preset_name = self._windows['main'].preset
        if not preset_name:
            return default

        preset = self._settings['store'].presets.get(preset_name)
        if preset:
            return getattr(preset, attribute, default)
        return default

    def _get_find(self) -> str:
        """Get the find string from settings or default to empty string.

        Returns:
            The find string from the selected preset in settings, or an empty
            string if no preset is selected or found.
        """
        return self._get_preset_value('find', '')

    def _get_flame_main_window(self) -> Optional[QtWidgets.QWidget]:
        """Get the Flame main window QtWidget for use as parent window.

        Searches through all top-level Qt widgets to find the Flame main window
        by its object name 'CF Main Window'.

        Returns:
            The Flame main window QtWidget if found, otherwise None and prints
            a warning.

        Note:
            QtWidgets can accept None as a parent, so returning None is safe.
        """
        for widget in QtWidgets.QApplication.topLevelWidgets():
            if widget.objectName() == 'CF Main Window':
                return widget
        self._message('Could not find Flame main window!')
        return None

    def _get_path(self) -> str:
        """Get the path from settings or project setups folder.

        Returns:
            The path string from the selected preset in settings, or the
            current project's setups folder if no preset is selected or found.
        """
        return self._get_preset_value(
            'path', flame.projects.current_project.setups_folder
        )

    def _get_pattern(self) -> str:
        """Get the pattern from settings or global DEFAULT_PATTERN.

        Returns:
            The pattern string from the selected preset in settings, or the
            default pattern if no preset is selected or found.
        """
        return self._get_preset_value('pattern', DEFAULT_PATTERN)

    def _get_settings_file(self) -> None:
        """Generate and store the filepath for the settings XML file.

        Expands the user's home directory path and constructs the full path to
        the settings XML file.
        """
        user_folder = os.path.expanduser(PRESET_FOLDER)
        self._settings['file'] = os.path.join(user_folder, XML)

    def _load_settings(self) -> None:
        """Load settings from XML file & create SettingsStore instance.

        Creates a SettingsStore object using the settings file path. The
        SettingsStore will create the file if it doesn't exist. Prints a
        message indicating where settings were loaded from.
        """
        self._settings['store'] = SettingsStore(self._settings['file'])
        self._message(f'Settings loaded from {self._settings["file"]}')

    def _find_segments(self) -> None:
        """Find and collect all valid segments from selected sequences.

        Iterates through all sequences, versions, tracks, and segments in the
        selection.  Filters out hidden segments (which can cause crashes) and
        gap segments (which clutter the table). Stores valid segments in
        self._data['segments'] and prints the count found.
        vely
        """
        self._message('Scanning for segments...')

        for sequence in self.selection:
            for version in sequence.versions:
                for track in version.tracks:
                    for segment in track.segments:
                        # Skip hidden segments.
                        # Would cause crash when adding TextFX.
                        if segment.hidden.get_value() is True:
                            continue
                        # Skip gaps.
                        # Clutters the segments listed in the table.
                        if segment.type == 'Gap':
                            continue
                        self._data['segments'].append(segment)

        self._message(f'Found {len(self._data["segments"])} segments')

    def _get_token_store(self, index: int) -> TokenStore:
        """Get TokenStore for segment at index, creating if needed.

        Args:
            index: Index of the segment in self._data['segments']

        Returns:
            TokenStore object for the segment at the given index

        Raises:
            IndexError: If index is out of range
        """
        if index < 0 or index >= len(self._data['segments']):
            raise IndexError(f'Segment index {index} out of range')

        if index not in self._data['segment_tokens']:
            self._data['segment_tokens'][index] = TokenStore(
                self._data['segments'][index],
                epoch=self._data['now']
            )
        return self._data['segment_tokens'][index]

    def _populate_token_button(self) -> dict[str, str]:
        """Get token name-value pairs for the UI token button menu.

        Uses the first segment to generate tokens that will be available in the
        token menu. This provides a preview of available tokens even if
        segments have different token values.

        Returns:
            Dictionary mapping token names to token values (e.g., patterns).
            Returns empty dict if no segments are available.
        """
        if not self._data['segments']:
            return {}
        return self._get_token_store(0).name_token_pairs

    def _generate_filepath(self, index: int) -> str:
        """Generate a filepath by replacing tokens in pattern string.

        Retrieves tokens for the segment at the given index, then replaces all
        token patterns in the pattern string with their values. Handles both
        relative and absolute paths correctly.

        Args:
            index: Segment index (0-based) in self._data['segments'].

        Returns:
            Complete filepath string combining the base path with the
            token-substituted pattern.

        Note:
            The starred expression (*result.split(os.sep)) handles the case
            where the pattern starts with a slash (absolute path). os.path.join
            will not work correctly with two absolute paths, so splitting and
            unpacking is necessary.
        """
        result = self._windows['main'].pattern

        for _name, token in self._get_token_store(index).tokens.items():
            result = re.sub(token.pattern, token.value, result)

        return os.path.join(self._windows['main'].path, *result.split(os.sep))

    def _get_filepath(self, index: int) -> str:
        """Get or generate filepath for segment at index.

        Args:
            index: Segment index (0-based) in self._data['segments'].

        Returns:
            Generated filepath string for the segment at the given index.
        """
        if index not in self._data['filepaths']:
            self._data['filepaths'][index] = self._generate_filepath(index)
        return self._data['filepaths'][index]

    def _populate_table(self) -> None:
        """Populate the segments table with data and generated filepaths.

        Adds rows to the table with segment number, sequence name, segment
        name, record in/out timecodes, and lazy load of filepath. Verifies
        filepaths exist and resizes columns to fit content.
        """
        for index, segment in enumerate(self._data['segments']):
            # Segment #
            self._windows['main'].segments_table.add_item(
                    index, 'Segment #', str(index + 1).zfill(4))
            # Sequence Name
            self._windows['main'].segments_table.add_item(
                    index,
                    'Sequence',
                    self.get_parent_sequence(segment).name.get_value()
            )
            # Segment Name
            self._windows['main'].segments_table.add_item(
                    index, 'Segment', segment.name.get_value())
            # Record In/Out
            self._windows['main'].segments_table.add_item(
                    index, 'Record In', segment.record_in.timecode)
            self._windows['main'].segments_table.add_item(
                    index, 'Record Out', segment.record_out.timecode)
            # Filepath (Lazy Load)
            condition_one = not self._windows['main'].find
            condition_two = (
                self._windows['main'].find_btn_enabled and
                self._windows['main'].find in
                self._windows['main'].segments_table.get_item(index, 'Segment').text()
            )
            if condition_one or condition_two:
                # Generate filepath on demand if not already generated
                self._windows['main'].segments_table.add_item(
                    index, 'Filename', self._get_filepath(index)
                )
                self._verify_filename_column(index)
            # Visibility
            if condition_one or condition_two:
                self._windows['main'].segments_table.showRow(index)
            else:
                self._windows['main'].segments_table.hideRow(index)

        self._windows['main'].segments_table.resizeColumnsToContents()

    def _verify_filename_column(self, row: int) -> None:
        """Verify filename for a row exists, coloring missing files red.

        Args:
            row: Row index (0-based) to check in the segments table.

        Checks if the filepath in column 5 (Filename column) for the specified
        row exists. If the file doesn't exist, sets the cell text color to red
        (RGB 190, 34, 34) to indicate an error.
        """
        if not os.path.isfile(
                self._windows['main'].segments_table.get_item(row, 'Filename').text()
        ):
            self._windows['main'].segments_table.get_item(row, 'Filename').setData(
                    QtCore.Qt.ForegroundRole, QtGui.QColor(190, 34, 34))

    def _find_toggle(self) -> None:
        """Enable or disable find-related UI elements.

        If find text is present, enables both the find button and find line
        edit.  If find text is empty, disables both elements. This provides
        visual feedback about the find filter state.
        """
        find_available = bool(self._windows['main'].find)
        self._windows['main'].find_btn_enabled = find_available
        self._windows['main'].find_enabled = find_available

    def _preset_update(self) -> None:
        """Handle preset selection changes.

        Searches for the selected preset in the settings store and updates the
        path, pattern, and find fields in the main window to match the preset
        values.  Toggle the find UI state, filter segments if necessary, and
        finally refresh the filenames.
        """
        if self._windows['main'].preset:  # empty str if all presets were deleted
            preset = self._settings['store'].presets.get(self._windows['main'].preset)
            if preset:
                self._windows['main'].path = preset.path
                self._windows['main'].pattern = preset.pattern
                self._windows['main'].find = preset.find
            self._find_toggle()
            self._find_update()
            self._refresh_filenames()

    def _find_update(self) -> None:
        """Handle find text changes and update table filtering.

        If find filtering is disabled, shows all rows and regenerates
        filepaths.  If enabled, shows only rows where the find text appears in
        the segment name (column 2), hiding all others. Regenerates filepaths
        for visible rows and verifies they exist. This provides real-time
        filtering as the user types in the find field.
        """
        for row in range(self._windows['main'].segments_table.rowCount()):
            if not self._windows['main'].find_btn_enabled:
                self._windows['main'].segments_table.showRow(row)
                self._windows['main'].segments_table.add_item(
                    row, 'Filename', self._get_filepath(row)
                )
                self._verify_filename_column(row)
                continue
            if (
                self._windows['main'].find_btn_enabled and
                self._windows['main'].find in
                self._windows['main'].segments_table.get_item(row, 'Segment').text()
            ):
                self._windows['main'].segments_table.showRow(row)
                self._windows['main'].segments_table.add_item(
                    row, 'Filename', self._get_filepath(row)
                )
                self._verify_filename_column(row)
            else:
                self._windows['main'].segments_table.hideRow(row)

    def _refresh_filenames(self) -> None:
        """Refresh filenames for all visible rows.

        Called when the path or pattern line edit changes. Clears cached
        filepaths for visible rows, regenerates them, updates the table cells,
        verifies files exist, and resizes columns to fit the new content.
        """
        for row in range(self._windows['main'].segments_table.rowCount()):
            if not self._windows['main'].segments_table.isRowHidden(row):
                # Clear cache for this row since path/pattern changed
                if row in self._data['filepaths']:
                    del self._data['filepaths'][row]
                self._windows['main'].segments_table.add_item(
                    row, 'Filename', self._get_filepath(row)
                )
                self._verify_filename_column(row)
        self._windows['main'].segments_table.resizeColumnsToContents()

    def apply_type_fx_to_segment(self, segment: object, type_setup: str) -> None:
        """Apply Type TimelineFX effect to segment and load setup file.

        Removes any existing Type effects from the segment, creates a new Type
        effect, and loads the setup file. Handles encoding requirements and
        error cases. Prints success/error messages to the console.

        Args:
            segment: Flame PySegment object to apply the effect to.
            type_setup: Filepath string to the Type TimelineFX setup file.

        Note:
            The setup file must be encoded as ASCII (not UTF-8) for the
            load_setup method.
        """
        for effect in segment.effects:
            if effect.type == 'Type':
                flame.delete(effect)

        segment_type_fx = segment.create_effect('Type')

        self._message(f'Loading {type_setup}')

        if os.path.isfile(type_setup):
            try:
                # load_setup will not take utf-8, only ascii
                segment_type_fx.load_setup(type_setup.encode('ascii', 'ignore'))
            except RuntimeError:
                self._message('Error loading setup!')
            else:
                self._message('Successfully loaded!')
        else:
            self._message('File does not exist!')

    def _process_segments(self) -> None:
        """Process all selected segments.

        Gets the selected rows from the table, creates a progress window, and
        iterates through each selected segment. For each segment, applies the
        Type TimelineFX setup from the generated filepath. Updates progress and
        handles cancellation.  Prints completion or cancellation message.
        """
        row_data = self._windows['main'].segments_table.get_selected_rows()
        self._windows['progress'] = FlameProgressWindow('Progress', len(row_data))

        for index, row in enumerate(row_data):
            if self._windows['progress'].cancelled:
                break
            self._message(
                f'Proceeding with {row["Segment"]} in {row["Sequence"]} ' +
                f'at {row["Record In"]}'
            )
            self._windows['progress'].set_text(
                f'Apply Type TimelineFX to {row["Segment"]} in {row["Sequence"]} ' +
                f'at {row["Record In"]}'
            )
            self.apply_type_fx_to_segment(
                self._data['segments'][int(row['Segment #']) - 1], row['Filename']
            )
            self._windows['progress'].set_progress_value(index + 1)

        self._windows['progress'].close()

        if self._windows['progress'].cancelled:
            self._message('Cancelled!')
        else:
            self._message('Done!')

    def _find_button(self) -> None:
        """Find button press.

        Enables or disables the find line edit based on the button's enabled
        state, then triggers a find update to refresh the table display with
        the current filter state, then refreshes filenames.
        """
        if self._windows['main'].find_btn_enabled:
            self._windows['main'].find_enabled = True
        else:
            self._windows['main'].find_enabled = False
        self._find_update()
        self._refresh_filenames()

    def _preset_save_button(self) -> None:
        """Preset Save button press.

        Opens the save preset dialog. If accepted, checks for duplicates and
        prompts for overwrite confirmation if needed. Saves the preset with
        current path, pattern, and find values. Updates the preset list and
        selects the newly saved preset.  Handles file permission errors.
        """
        self._windows['save'].name = self._windows['main'].preset

        if self._windows['save'].exec() == QtWidgets.QDialog.Accepted:
            duplicate = self._settings['store'].find_preset(
                self._windows['save'].name
            ) is not None

            if duplicate and FlameMessageWindow(
                    'Overwrite Existing Preset', 'confirm', 'Are you '
                    + 'sure want to permanently overwrite this preset?' + '<br/>'
                    + 'This operation cannot be undone.'):
                self._settings['store'].overwrite_preset(
                        name=self._windows['save'].name,
                        path=self._windows['main'].path,
                        pattern=self._windows['main'].pattern,
                        find=self._windows['main'].find,
                )

            if not duplicate:
                self._settings['store'].add_preset(
                        name=self._windows['save'].name,
                        path=self._windows['main'].path,
                        pattern=self._windows['main'].pattern,
                        find=self._windows['main'].find,
                )
                self._settings['store'].sort()

            try:
                self._settings['store'].save()
                self._message(f'{self._windows["save"].name} preset saved '
                              f'to {self._settings["file"]}')
            except OSError:  # removed IOError based on linter rule UP024
                FlameMessageWindow(
                    'Error', 'error',
                    f'Check permissions on {self._settings["file"]}')

            self._windows['main'].presets = self._settings['store'].preset_names
            self._windows['main'].preset = self._windows['save'].name

    def _preset_delete_button(self) -> None:
        """Preset Delete button press.

        Prompts for confirmation before deleting. If confirmed, deletes the
        preset from the settings store, saves the settings file, reloads the
        preset list, and selects the first available preset (or clears if
        none).  Updates the UI to reflect the deletion.
        """
        if FlameMessageWindow(
                'Confirm Operation', 'confirm',
                'Are you sure you want to permanently delete this preset?<br/>'
                'This operation cannot be undone.'
        ):
            self._settings['store'].delete(name=self._windows['main'].preset)
            self._message(
                f'{self._windows["main"].preset} preset deleted from '
                f'{self._settings["file"]}'
            )
            self._settings['store'].save()

        # Reload presets button
        self._settings['store'].load()
        self._windows['main'].presets = self._settings['store'].preset_names
        if self._windows['main'].presets:
            self._windows['main'].preset = self._windows['main'].presets[0]
        else:
            self._windows['main'].preset = ''

    def ok_button(self) -> None:
        """OK button press."""
        if not self._windows['main'].segments_table.get_selected_rows():
            FlameMessageWindow(
                'No Segments Selected', 'error',
                'Please select at least one row/segment to proceed.')
            return
        self._windows['main'].close()
        self._process_segments()

    def cancel_button(self) -> None:
        """Cancel button press."""
        self._windows['main'].close()
        self._message('Cancelled!')


def scope_selection_media_panel(selection: tuple[object, ...]) -> bool:
    """Return bool for whether selection contains only valid objects."""
    valid_objects = (
            flame.PyClip,
            flame.PySequence,
    )

    return all(isinstance(item, valid_objects) for item in selection)


def get_media_panel_custom_ui_actions() -> list[dict[str, Any]]:
    """Add right click menu item to Media Panel or Desktop."""
    menu_name = 'Apply...'
    action = {
        'name': 'Type TimelineFX to Segments',
        'isVisible': scope_selection_media_panel,
        'execute': FindSegmentApplyType,
        'minimumVersion': '2026.0.0.0'
    }
    menu = {'name': menu_name, 'actions': [action]}
    return [menu]
