"""PyFlame Line Edit File Browse Widget Module.

Script Version: 1.1.0
URL: http://www.github.com/khanrahan/
Creation Date: 11.02.26
Update Date: 11.02.26

Description:
    This module provides the PyFlameLineEditFileBrowse widget class for
    creating Flame-themed line edit widgets with file browser functionality.

Credits:
    All the credit goes to Mike Vaglienty and his incredible PyFlame Library
    that he has very generously shared with us. You can find more information
    about the library and its usage at http://logik-portal.com/#pyflame/
"""

import os

import flame
from PySide6 import QtCore, QtGui, QtWidgets

from apply_type_timeline_fx_to_segments_pyflame_colors import PyFlameColors


class PyFlameLineEditFileBrowse(QtWidgets.QLineEdit):
    """Custom Flame Clickable Line Edit Widget with File Browser.

    A custom line edit widget with Flame-style theming that displays a file
    or directory path and opens a file browser dialog when clicked. The widget
    is read-only and provides visual feedback when pressed. When a file or
    directory is selected from the browser, the widget's text is updated with
    the selected path.

    Examples:
        Basic usage with file filter:
            >>> line_edit = PyFlameLineEditFileBrowse('Python (*.py)')

        With initial file path:
            >>> line_edit = PyFlameLineEditFileBrowse(
            ...     'Python (*.py)', file_path='/opt/Autodesk')

        Directory browser:
            >>> line_edit = PyFlameLineEditFileBrowse('dir')

        All files filter:
            >>> line_edit = PyFlameLineEditFileBrowse('All Files (*)')
    """

    # Stylesheet constants
    _NORMAL_STYLESHEET = f"""
        QLineEdit {{
            color: {PyFlameColors.TEXT_ALTERNATE};
            background-color: {PyFlameColors.BG_LINEEDIT};
            font: 14px 'Discreet'}}
        QLineEdit:disabled {{
            color: {PyFlameColors.TEXT_SECONDARY};
            background-color: {PyFlameColors.BG_DISABLED}}}"""

    _PRESSED_STYLESHEET = f"""
        QLineEdit {{
            color: {PyFlameColors.TEXT_PRESSED};
            background-color: {PyFlameColors.BG_LINEEDIT_PRESSED};
            font: 14px 'Discreet'}}
        QLineEdit:disabled {{
            color: {PyFlameColors.TEXT_SECONDARY};
            background-color: {PyFlameColors.BG_DISABLED}}}"""

    # Type hints for instance attributes
    filter_type: str

    clicked = QtCore.Signal()

    def __init__(
            self,
            filter_type: str,
            file_path: str = '',
    ) -> None:
        """Initialize the PyFlameLineEditFileBrowse instance.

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

    def mousePressEvent(self, event: QtGui.QMouseEvent) -> None:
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

        if file_browser.exec():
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
