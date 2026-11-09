"""PyFlame Push Button Menu Widget Module.

Script Version: 3.0.1
URL: http://www.github.com/khanrahan/
Creation Date: 10.28.26
Update Date: 11.09.26

Description:
    This module provides the PyFlamePushButtonMenu widget class for creating
    Flame-themed push buttons with dropdown menus.

Credits:
    All the credit goes to Mike Vaglienty and his incredible PyFlame Library
    that he has very generously shared with us. You can find more information
    about the library and its usage at http://logik-portal.com/#pyflame/
"""

from functools import partial

from PySide6 import QtCore, QtWidgets

from apply_type_timeline_fx_to_segments_pyflame_colors import PyFlameColors


class PyFlamePushButtonMenu(QtWidgets.QPushButton):
    """Custom PyFlame Menu Push Button Widget.

    A custom push button widget with Flame-style theming that displays a
    dropdown menu of options. When a menu item is selected, the button text
    updates to show the selected option and the selected_option signal is
    emitted.

    Examples:
        Basic usage:
            >>> options = ['Option 1', 'Option 2', 'Option 3']
            >>> button = PyFlamePushButtonMenu('Select', options)

        With no arguments, to set the text and options later:
            >>> button = PyFlamePushButtonMenu()

        Reacting to the user picking an option:
            >>> def on_selection(option):
            ...     print('Selected', option, button.selected_index)
            >>> button = PyFlamePushButtonMenu('Select', options)
            >>> button.selected_option.connect(on_selection)

        Using first option as button name:
            >>> options = ['First', 'Second', 'Third']
            >>> button = PyFlamePushButtonMenu(options[0], options)

        Custom button dimensions:
            >>> button = PyFlamePushButtonMenu(
            ...     'Select', options, menu_width=300, menu_max_width=500)

        Finding the chosen position, even when options share the same text:
            >>> button = PyFlamePushButtonMenu('Clip', ['Clip', 'Clip'])
            >>> button.selected_index = 1
            >>> button.selected_index
            1

    Attributes:
        selected_option: Signal emitted with the text of the option the user
            picked, after the button text and selected_index are updated.
            It is not emitted by populate_menu, setText or setting
            selected_index.
        menu_options: The list of menu option strings.

    Note:
        The menu width automatically matches the button width when shown.
    """

    selected_option = QtCore.Signal(str)

    def __init__(
            self,
            button_name: str = '',
            menu_options: list[str] | None = None,
            menu_width: int = 240,
            menu_max_width: int = 2000
    ) -> None:
        """Initialize the PyFlamePushButtonMenu instance.

        Validates all parameters, stores instance variables, and initializes
        the button and menu widgets.

        Args:
            button_name: Text displayed on the button. Defaults to an empty
                string.
            menu_options: List of menu option strings. Each string will
                appear as a menu item. Defaults to None, which gives an
                empty list (menu will have no items).
            menu_width: Minimum width of the button in pixels. Defaults to
                240.
            menu_max_width: Maximum width of the button in pixels. Defaults
                to 2000. Must be >= menu_width.

        Raises:
            TypeError: If menu_options is not a list or contains
                non-string elements.
            ValueError: If menu_width or menu_max_width are non-positive, or
                menu_max_width < menu_width.
        """
        super().__init__()

        if menu_options is None:
            menu_options = []

        # Validate parameters
        self._check_menu_options(menu_options)
        self._check_menu_dimensions(menu_width, menu_max_width)

        # Store instance variables
        self.menu_options = menu_options
        self._selected_index: int | None = None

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
                color: {PyFlameColors.TEXT_PRIMARY};
                background-color: {PyFlameColors.BG_WIDGET};
                border: none;
                font: 14px 'Discreet';
                padding-left: 9px;
                text-align: left}}
            QPushButton:disabled {{
                color: {PyFlameColors.TEXT_DISABLED};
                background-color: {PyFlameColors.BG_WIDGET};
                border: none}}
            QPushButton:hover {{
                border: 1px solid {PyFlameColors.BORDER_HOVER}}}
            QPushButton::menu-indicator {{image: none}}
            QToolTip {{
                color: {PyFlameColors.TEXT_TOOLTIP};
                background-color: {PyFlameColors.BG_MEDIUM};
                border: 10px solid {PyFlameColors.BG_MEDIUM}}}""")

    def _init_menu(self, menu_options: list[str]) -> None:
        """Initialize the menu widget.

        Creates the menu widget, applies Flame-themed styling, connects
        the width matching signal, attaches the menu to the button, and
        populates menu items. The button keeps the menu, available through
        QPushButton.menu().

        Args:
            menu_options: List of menu option strings to populate the
                menu with.
        """
        menu = QtWidgets.QMenu(self)
        menu.setFocusPolicy(QtCore.Qt.NoFocus)
        menu.aboutToShow.connect(self._menu_match_width)
        menu.setStyleSheet(f"""
            QMenu {{
                color: {PyFlameColors.TEXT_PRIMARY};
                background-color: {PyFlameColors.BG_WIDGET};
                border: none;
                font: 14px 'Discreet'}}
            QMenu::item:selected {{
                color: {PyFlameColors.TEXT_SELECTED};
                background-color: {PyFlameColors.BG_SELECTED}}}""")
        self.setMenu(menu)
        self.populate_menu(menu_options)

    def _menu_change(
            self,
            option: str,
            index: int
    ) -> None:
        """Handle menu item selection.

        Updates the selected index and button text to the selected option,
        then emits selected_option with the option text.

        Args:
            option: The selected menu option text.
            index: Index of the selected option in menu_options.
        """
        self._selected_index = index
        self.setText(option)

        self.selected_option.emit(option)

    def _menu_match_width(self) -> None:
        """Match menu width to the parent push button width.

        Called automatically when the menu is about to be shown. Ensures
        the menu width matches the current button width for a consistent
        visual appearance.

        Note:
            This method is connected to the menu's aboutToShow signal
            during initialization.
        """
        self.menu().setMinimumWidth(self.size().width())

    def populate_menu(self, menu_options: list[str]) -> None:
        """Empty the menu then reassemble the options.

        Args:
            menu_options: List of menu option strings. Must be a list
                containing only strings.

        Raises:
            TypeError: If menu_options is not a list or contains
                non-string elements.
        """
        self._check_menu_options(menu_options)
        self.menu_options = menu_options

        self.menu().clear()

        for index, option in enumerate(menu_options):
            self.menu().addAction(
                option,
                partial(self._menu_change, option, index))

        if menu_options:
            try:
                self._selected_index = menu_options.index(self.text())
            except ValueError:
                self._selected_index = 0
        else:
            self._selected_index = None

    @property
    def selected_index(self) -> int | None:
        """Get or set the index of the currently selected menu option.

        Menu options can share the same text, for example two clips with the
        same name, so the text alone cannot tell which one was chosen. Use the
        index instead of looking the text up in menu_options.

        Returns:
            The position of the selected option in menu_options, or None when
            the menu has no options.

        Raises:
            ValueError: When setting on an empty menu, or if the index is out
                of range.
            TypeError: When setting a value that is not an int, or a bool.
        """
        return self._selected_index

    @selected_index.setter
    def selected_index(self, index: int) -> None:
        if not self.menu_options:
            raise ValueError('Cannot set selected_index on an empty menu')
        if not isinstance(index, int) or isinstance(index, bool):
            raise TypeError(
                f'selected_index must be an integer, got {type(index).__name__}')
        if index < 0 or index >= len(self.menu_options):
            raise ValueError(
                f'selected_index must be between 0 and '
                f'{len(self.menu_options) - 1}, got {index}')
        self._selected_index = index
        self.setText(self.menu_options[index])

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
