"""Flame Progress Window Widget Module.

This module provides the FlameProgressWindow widget class for creating
Flame-themed progress dialog windows.
"""

from typing import Optional

from PySide6 import QtCore, QtGui, QtWidgets  # pylint: disable=import-error

from apply_type_timeline_fx_to_segments_flame_button import FlameButton
from apply_type_timeline_fx_to_segments_flame_colors import FlameColors
from apply_type_timeline_fx_to_segments_flame_label import FlameLabel
from apply_type_timeline_fx_to_segments_window_mixin import WindowMixin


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
