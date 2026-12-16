"""Main Window Module.

This module provides the WindowMain widget class for the main application
interface.
"""
from __future__ import annotations

from PySide6 import QtCore, QtWidgets

from apply_type_timeline_fx_to_segments_pyflame_button import PyFlameButton
from apply_type_timeline_fx_to_segments_pyflame_label import PyFlameLabel
from apply_type_timeline_fx_to_segments_pyflame_line_edit import PyFlameLineEdit
from apply_type_timeline_fx_to_segments_pyflame_line_edit_file_browse import (
    PyFlameLineEditFileBrowse,
)
from apply_type_timeline_fx_to_segments_pyflame_push_button import PyFlamePushButton
from apply_type_timeline_fx_to_segments_pyflame_push_button_menu import (
    PyFlamePushButtonMenu,
)
from apply_type_timeline_fx_to_segments_pyflame_push_button_token import (
    PyFlamePushButtonToken,
)
from apply_type_timeline_fx_to_segments_pyflame_table_widget import PyFlameTableWidget
from apply_type_timeline_fx_to_segments_pyflame_window_mixin import WindowMixin


class WindowMain(WindowMixin, QtWidgets.QWidget):
    """Main application window for ApplyTypeTimelineFxToSegments.

    This class provides the primary interface for the application, including:
    - Preset selection and management (save/delete)
    - Path and pattern input fields for file generation
    - Segment filtering
    - Token insertion for pattern templates
    - Segments table display
    - OK/Cancel action buttons

    The window uses Qt signals to communicate user interactions to the
    controller class (ApplyTypeTimelineFxToSegments), following a
    view-controller pattern.

    Attributes:
        segments_table: PyFlameTableWidget instance with segment information.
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

    _WINDOW_X = 1400
    _WINDOW_Y = 740

    def __init__(
            self,
            title_version: str,
            parent_widget: QtWidgets.QWidget | None = None
    ) -> None:
        """Initialize the main window instance.

        Args:
            title_version: Window title string to display.
            parent_widget: Optional parent Qt widget.

        Note:
            PySide can behave unexpectedly when a parent widget is not
            provided. For example, the WindowMain could get lost behind the
            Flame app window.
        """
        super().__init__(parent=parent_widget)
        self.title_version = title_version
        self._labels = {}
        self._line_edits = {}
        self._buttons = {}
        self.segments_table: PyFlameTableWidget
        self._layouts = {}
        self._init_window()

    def _init_labels(self) -> None:
        """Initialize all label widgets used in the window."""
        self._labels['preset'] = PyFlameLabel('Preset')
        self._labels['path'] = PyFlameLabel('Path')
        self._labels['pattern'] = PyFlameLabel('Pattern')

    def _init_line_edits(self) -> None:
        """Initialize all line edit widgets used in the window."""
        self._line_edits['path'] = PyFlameLineEditFileBrowse('dir')
        self._line_edits['path'].textChanged.connect(self.signal_path.emit)

        self._line_edits['pattern'] = PyFlameLineEdit('')
        self._line_edits['pattern'].textChanged.connect(self.signal_pattern.emit)

        self._line_edits['find'] = PyFlameLineEdit('')
        self._line_edits['find'].textChanged.connect(self.signal_find.emit)

    def _init_buttons(self) -> None:
        """Initialize all button widgets used in the window."""
        self._buttons['preset'] = PyFlamePushButtonMenu()
        self._buttons['preset'].selected_option.connect(
            self._on_preset_selected)
        # over to Save btn
        self._buttons['preset'].setMaximumSize(QtCore.QSize(4000, 28))

        self._buttons['preset_save'] = PyFlameButton('Save', button_width=110)
        self._buttons['preset_save'].clicked.connect(self._on_save_clicked)
        self._buttons['preset_delete'] = PyFlameButton(
            'Delete', button_width=110)
        self._buttons['preset_delete'].clicked.connect(
            self._on_delete_clicked)

        self._buttons['tokens'] = PyFlamePushButtonToken(
            self._line_edits['pattern'], sort=True)

        self._buttons['find_segment'] = PyFlamePushButton(
            'Find Segment',
            bool(self._line_edits['find'].text()),
        )
        self._buttons['find_segment'].clicked.connect(
            self._on_find_segment_clicked)

        self._buttons['ok'] = PyFlameButton('Ok', button_color='blue')
        self._buttons['ok'].clicked.connect(self._on_ok_clicked)
        self._buttons['ok'].setAutoDefault(True)  # doesnt make Enter key work
        self._buttons['cancel'] = PyFlameButton('Cancel')
        self._buttons['cancel'].clicked.connect(self._on_cancel_clicked)

    def _on_preset_selected(self, _option: str) -> None:
        """Emit signal_preset; ignore the option the menu button emits."""
        self.signal_preset.emit()

    def _on_save_clicked(self) -> None:
        """Emit signal_save; ignore the checked state clicked emits."""
        self.signal_save.emit()

    def _on_delete_clicked(self) -> None:
        """Emit signal_delete; ignore the checked state clicked emits."""
        self.signal_delete.emit()

    def _on_find_segment_clicked(self) -> None:
        """Emit signal_find_btn; ignore the checked state clicked emits."""
        self.signal_find_btn.emit()

    def _on_ok_clicked(self) -> None:
        """Emit signal_ok; ignore the checked state clicked emits."""
        self.signal_ok.emit()

    def _on_cancel_clicked(self) -> None:
        """Emit signal_cancel; ignore the checked state clicked emits."""
        self.signal_cancel.emit()

    def _init_tables(self) -> None:
        """Initialize the segments table widget.

        Creates a PyFlameTableWidget with columns for displaying segment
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
        self.segments_table = PyFlameTableWidget(table_columns)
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
        self.setMinimumSize(self._WINDOW_X, self._WINDOW_Y)
        self.setStyleSheet('background-color: #272727')
        self.setWindowTitle(self.title_version)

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
        """The currently selected preset name. Can be set.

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
        """The available preset names. Can be set.

        Returns:
            List of preset name strings currently available in the preset
            dropdown menu. Returns empty list if no presets are available.
        """
        return self._buttons['preset'].menu_options

    @presets.setter
    def presets(self, presets: list[str]) -> None:
        self._buttons['preset'].populate_menu(presets)

    @property
    def path(self) -> str:
        """The current path value. Can be set.

        Returns:
            The directory path string entered in the path line edit field.
        """
        return self._line_edits['path'].text()

    @path.setter
    def path(self, string: str) -> None:
        self._line_edits['path'].setText(string)

    @property
    def pattern(self) -> str:
        """The current pattern value. Can be set.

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
        """The current find filter text. Can be set.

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
        """The enabled/checked state of the Find Segment button. Can be set.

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
        """The enabled state of the Find line edit widget. Can be set.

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
        """The dictionary of available tokens. Can be set.

        Returns:
            Dictionary mapping token display names to token pattern strings
            (e.g., {'Day': '<DD>', 'Project': '<project>'}). These tokens
            can be inserted into the pattern field via the token button menu.
        """
        return self._buttons['tokens'].token_dict

    @tokens.setter
    def tokens(self, tokens_dict: dict[str, str]) -> None:
        self._buttons['tokens'].populate_menu(tokens_dict)
