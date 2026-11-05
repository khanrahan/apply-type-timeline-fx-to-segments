"""
Script Name: Apply Type TimelineFX to Segments
Written By: Kieran Hanrahan

Script Version: 1.1.0
Flame Version: 2026

URL: http://github.com/khanrahan/apply-type-timelinefx-to-segments

Creation Date: 01.15.2026
Update Date: 01.15.2026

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
from __future__ import annotations

import datetime as dt
import os
from pathlib import Path
from typing import Any

import flame  # pylint: disable=import-error
from PySide6 import QtCore, QtGui, QtWidgets  # pylint: disable=import-error

from apply_type_timeline_fx_to_segments_preset import (
    PresetApplyTypeTimelineFxToSegments,
)
from apply_type_timeline_fx_to_segments_pyflame_message_window import (
    PyFlameMessageWindow,
)
from apply_type_timeline_fx_to_segments_pyflame_progress_window import (
    PyFlameProgressWindow,
)
from apply_type_timeline_fx_to_segments_segment_row import SegmentRow
from apply_type_timeline_fx_to_segments_settings_store import SettingsStore
from apply_type_timeline_fx_to_segments_token_store_output import TokenStoreOutput
from apply_type_timeline_fx_to_segments_window_main import WindowMain
from apply_type_timeline_fx_to_segments_window_save_preset import WindowSavePreset

TITLE = 'Apply Type TimelineFX to Segments'
VERSION_INFO = (1, 1, 0)
VERSION = '.'.join([str(num) for num in VERSION_INFO])
TITLE_VERSION = f'{TITLE} v{VERSION}'
MESSAGE_PREFIX = '[PYTHON]'

CONFIG_FOLDER = '~/.config/apply-type-timelinefx-to-segments'
XML = 'apply_type_timeline_fx_to_segments.xml'


class ApplyTypeTimelineFxToSegments:
    """Find segments and load Type TimelineFX setups.

    This class provides a GUI interface for finding segments in Flame
    sequences, generating filepaths for Type TimelineFX setups using
    token-based patterns, and applying those setups to selected segments. It
    supports preset management, filtering, and batch processing of segments.

    Attributes:
        selection: Tuple of selected Flame objects (sequences/clips) from the
            API.
        _settings_file: Path to the presets XML file.
        _store: SettingsStore holding the presets.
        _segments: Segments found in the selection.
        _rows: SegmentRow per segment, same index as _segments.
        _now: Timestamp shared by all token stores.
        _token_store_outputs: Lazy cache of TokenStoreOutput by segment index.
        _filepaths: Lazy cache of generated filepaths by segment index.
        _indices_filled: Segment indices whose Filename cell is current.
        _windows: Dictionary containing references to all GUI windows.
    """

    def __init__(self, selection: tuple[object, ...]) -> None:
        """Initialize ApplyTypeTimelineFxToSegments and set up the GUI.

        Load settings, find segments in the selection, create GUI windows,
        connect signals, populate the table, and display the main window.

        Args:
            selection: Tuple of selected Flame objects (PySequence or PyClip)
                provided by the Flame API.
        """
        self.selection = selection

        self._message(TITLE_VERSION)
        self._message(f'Script called from {__file__}')

        # Settings
        self._settings_file = Path(CONFIG_FOLDER).expanduser() / XML
        self._store = SettingsStore(
            self._settings_file, TITLE, VERSION,
            PresetApplyTypeTimelineFxToSegments)
        self._message(f'Settings loaded from {self._settings_file}')

        # Project and user are the same for every segment
        self._project_name = str(flame.project.current_project.name)
        self._user_name = str(flame.users.current_user.name)

        # Data
        self._segments: list = []
        self._rows: list[SegmentRow] = []  # same index as _segments
        self._now: dt.datetime = dt.datetime.now()
        self._token_store_outputs: dict[int, TokenStoreOutput] = {}  # lazy
        self._filepaths: dict[int, str] = {}  # lazy
        self._indices_filled: set[int] = set()  # Filename cell is current
        self._find_segments()

        # Windows
        self._windows = {
            'parent': self._get_flame_parent(),
            'main': None,
            'save': None,
            'progress': None,
        }
        self._windows['main'] = WindowMain(TITLE_VERSION, self._windows['parent'])
        self._windows['save'] = WindowSavePreset(self._windows['main'])

        # Window Starting Values
        self._windows['main'].preset = (
            self._store.preset_names[0] if
            self._store.preset_names else None
        )
        self._windows['main'].presets = self._store.preset_names
        preset = self._selected_preset()
        self._windows['main'].path = preset.path
        self._windows['main'].pattern = preset.pattern
        self._windows['main'].find = preset.find
        self._find_toggle()
        self._windows['main'].tokens = self._populate_token_button()

        # Window Signals
        self._windows['main'].signal_preset.connect(self._on_preset_change)
        self._windows['main'].signal_save.connect(self._on_preset_save)
        self._windows['main'].signal_delete.connect(self._on_preset_delete)
        self._windows['main'].signal_path.connect(self._refresh_filenames)
        self._windows['main'].signal_pattern.connect(self._refresh_filenames)
        self._windows['main'].signal_find_btn.connect(self._on_find_clicked)
        self._windows['main'].signal_find.connect(self._on_find_change)
        self._windows['main'].signal_ok.connect(self._on_ok_clicked)
        self._windows['main'].signal_cancel.connect(self._on_cancel_clicked)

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
    def get_parent_sequence(child: object) -> object | None:
        """Get the sequence or clip that contains the Flame object.

        Traverses up the parent hierarchy and returns the first PySequence or
        PyClip, which may be the object itself. Stops at PyClip as well,
        because clips can contain segments.

        Args:
            child: Flame object to find the parent sequence/clip for.

        Returns:
            The containing PySequence or PyClip object, or None if there is
            none.
        """
        while child is not None and not isinstance(
                child, (flame.PyClip, flame.PySequence)):
            child = child.parent
        return child

    def _selected_preset(self) -> PresetApplyTypeTimelineFxToSegments:
        """Return the preset selected in the main window.

        Returns:
            The selected preset, or a default preset with the project setups
            folder as its path if none is selected or the name is not in the
            store.
        """
        name = self._windows['main'].preset
        preset = self._store.presets.get(name) if name else None
        if preset is None:
            preset = PresetApplyTypeTimelineFxToSegments(
                name=name or '',
                path=flame.projects.current_project.setups_folder,
            )
        return preset

    def _get_flame_parent(self) -> QtWidgets.QWidget | None:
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

    def _find_segments(self) -> None:
        """Find and collect all valid segments from selected sequences.

        Iterates through all sequences, versions, tracks, and segments in the
        selection.  Filters out hidden segments (which can cause crashes) and
        gap segments (which clutter the table). Stores valid segments in
        self._segments, their SegmentRow in self._rows, and
        prints the count found.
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
                        self._segments.append(segment)
                        self._rows.append(self._build_row(
                            len(self._segments), segment))

        self._message(f'Found {len(self._segments)} segments')

    def _build_row(self, number: int, segment: object) -> SegmentRow:
        """Read a segment's display values from Flame.

        Args:
            number: 1-based position of the segment in self._segments.
            segment: Flame PySegment object.

        Returns:
            SegmentRow holding the segment's table values.
        """
        sequence = self.get_parent_sequence(segment)
        try:
            shot_name = str(segment.shot_name.get_value() or '')
        except TypeError:
            shot_name = ''
        return SegmentRow(
            number=number,
            sequence=sequence.name.get_value() if sequence else '',
            segment=segment.name.get_value(),
            shot_name=shot_name,
            record_in=segment.record_in.timecode,
            record_out=segment.record_out.timecode,
        )

    def _get_token_store_output(self, index: int) -> TokenStoreOutput:
        """Get TokenStoreOutput for segment at index, creating if needed.

        Args:
            index: Index of the segment in self._segments

        Returns:
            TokenStoreOutput for the segment at the given index

        Raises:
            IndexError: If index is out of range
        """
        if index < 0 or index >= len(self._segments):
            raise IndexError(f'Segment index {index} out of range')

        if index not in self._token_store_outputs:
            row = self._rows[index]
            self._token_store_outputs[index] = TokenStoreOutput(
                values={
                    'project': self._project_name,
                    'user': self._user_name,
                    'segment name': row.segment,
                    'shot name': row.shot_name,
                    'name': row.sequence,
                },
                now=self._now,
                exclude=['version'],
            )
        return self._token_store_outputs[index]

    def _populate_token_button(self) -> dict[str, str]:
        """Get token name-value pairs for the UI token button menu.

        Uses the first segment to generate tokens that will be available in the
        token menu. This provides a preview of available tokens even if
        segments have different token values.

        Returns:
            Dictionary mapping token names to token values (e.g., patterns).
            Returns empty dict if no segments are available.
        """
        if not self._segments:
            return {}
        return self._get_token_store_output(0).name_token_pairs

    def _generate_filepath(self, index: int) -> str:
        """Generate a filepath by replacing tokens in pattern string.

        Retrieves tokens for the segment at the given index, then replaces all
        token patterns in the pattern string with their values. Handles both
        relative and absolute paths correctly.

        Args:
            index: Segment index (0-based) in self._segments.

        Returns:
            Complete filepath string combining the base path with the
            token-substituted pattern.

        Note:
            The starred expression (*result.split(os.sep)) handles the case
            where the pattern starts with a slash (absolute path). os.path.join
            will not work correctly with two absolute paths, so splitting and
            unpacking is necessary.
        """
        result = self._get_token_store_output(index).resolve(
            self._windows['main'].pattern)

        return os.path.join(self._windows['main'].path, *result.split(os.sep))

    def _get_filepath(self, index: int) -> str:
        """Get or generate filepath for segment at index.

        Args:
            index: Segment index (0-based) in self._segments.

        Returns:
            Generated filepath string for the segment at the given index.
        """
        if index not in self._filepaths:
            self._filepaths[index] = self._generate_filepath(index)
        return self._filepaths[index]

    def _populate_table(self) -> None:
        """Populate the segments table with data and generated filepaths.

        Adds rows to the table with segment number, sequence name, segment
        name and record in/out timecodes, then applies the find filter and
        lazy loads the filepaths of visible rows.

        Each row keeps its segment index on its Segment # item, because sorting
        moves rows. See _segment_index.
        """
        table = self._windows['main'].segments_table
        with table.sorting_paused():
            for row in self._rows:
                for column, text in row.cells().items():
                    table.add_item(row.index, column, text)
                table.get_item(row.index, 'Segment #').setData(
                    QtCore.Qt.UserRole, row.index)

        self._update_rows()

    def _segment_index(self, row: int) -> int:
        """Return the segment index of the segment shown in a table row.

        A row number only says where a segment is displayed right now, so never
        use one as an index into self._segments or self._rows.

        Args:
            row: Row index (0-based) in the table, in its current sort.

        Returns:
            Index of the row's segment in self._segments.
        """
        table = self._windows['main'].segments_table
        return table.get_item(row, 'Segment #').data(QtCore.Qt.UserRole)

    def _set_filename(self, row: int, index: int) -> None:
        """Fill the row's Filename cell, coloring missing files red.

        Args:
            row: Row index (0-based) in the segments table.
            index: Index of the row's segment in self._segments.
        """
        table = self._windows['main'].segments_table
        filepath = self._get_filepath(index)
        table.add_item(row, 'Filename', filepath)
        if not os.path.isfile(filepath):
            table.get_item(row, 'Filename').setData(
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

    def _on_preset_change(self) -> None:
        """Handle preset selection changes.

        Searches for the selected preset in the settings store and updates the
        path, pattern, and find fields in the main window to match the preset
        values.  Toggle the find UI state, then refresh the filenames once.

        The window's signals are blocked while the fields are set, so the
        table is not rebuilt for each field that changes.
        """
        main = self._windows['main']
        if not main.preset:  # empty str if all presets were deleted
            return
        preset = self._store.presets.get(main.preset)
        if preset:
            main.blockSignals(True)
            try:
                main.path = preset.path
                main.pattern = preset.pattern
                main.find = preset.find
            finally:
                main.blockSignals(False)
        self._find_toggle()
        self._refresh_filenames()

    def _segment_visible(self, index: int) -> bool:
        """Return True if the segment passes the find filter.

        All segments pass while the find button is disabled. Otherwise a
        segment passes if the find text appears in its name.

        Args:
            index: Index of the segment in self._segments.
        """
        main = self._windows['main']
        return (
            not main.find_btn_enabled
            or self._rows[index].matches(main.find)
        )

    def _update_rows(self) -> None:
        """Show or hide each row by the find filter and fill in its filename.

        Only visible rows whose Filename cell is out of date since the last
        path or pattern change are filled and verified, so typing in the find
        field does not rebuild cells or recheck files. Sorting is paused so a
        filled cell cannot move its row out from under the loop. Resizes
        columns to fit content.
        """
        table = self._windows['main'].segments_table
        with table.sorting_paused():
            for row in range(table.rowCount()):
                index = self._segment_index(row)
                if not self._segment_visible(index):
                    table.hideRow(row)
                    continue
                table.showRow(row)
                if index not in self._indices_filled:
                    self._set_filename(row, index)
                    self._indices_filled.add(index)
        table.resizeColumnsToContents()

    def _on_find_change(self) -> None:
        """Handle find text changes and update table filtering.

        Provides real-time filtering as the user types in the find field.
        """
        self._update_rows()

    def _refresh_filenames(self) -> None:
        """Refresh filenames after the path or pattern changes.

        Clears all cached filepaths and filled cells, since each depends on
        path and pattern, then updates the rows. Hidden rows regenerate when
        the find filter shows them.
        """
        self._filepaths.clear()
        self._indices_filled.clear()
        self._update_rows()

    def apply_type_fx_to_segment(self, segment: object, type_setup: str) -> bool:
        """Apply Type TimelineFX effect to segment and load setup file.

        Removes any existing Type effects from the segment, creates a new Type
        effect, and loads the setup file. Handles encoding requirements and
        error cases. Prints success/error messages to the console.

        The segment is left untouched if the setup file does not exist or its
        path contains non-ASCII characters. If the setup fails to load, the new
        empty Type effect is removed again.

        Args:
            segment: Flame PySegment object to apply the effect to.
            type_setup: Filepath string to the Type TimelineFX setup file.

        Returns:
            True if the setup loaded, otherwise False.

        Note:
            The setup filepath must be encoded as ASCII (not UTF-8) for the
            load_setup method.
        """
        self._message(f'Loading {type_setup}')

        if not os.path.isfile(type_setup):
            self._message('File does not exist! Segment left unchanged.')
            return False
        if not type_setup.isascii():
            self._message(
                'Path contains non-ASCII characters! Segment left unchanged.'
            )
            return False

        for effect in segment.effects:
            if effect.type == 'Type':
                flame.delete(effect)

        segment_type_fx = segment.create_effect('Type')

        try:
            # load_setup will not take utf-8, only ascii
            segment_type_fx.load_setup(type_setup.encode('ascii'))
        except RuntimeError:
            flame.delete(segment_type_fx)
            self._message('Error loading setup! Empty Type effect removed.')
            return False
        self._message('Successfully loaded!')
        return True

    def _selected_indices(self) -> list[int]:
        """Return segment indices of the selected rows that are not hidden."""
        table = self._windows['main'].segments_table
        return [
            self._segment_index(row) for row in table.selected_row_indices()
            if not table.isRowHidden(row)
        ]

    def _process_segments(self) -> None:
        """Process all selected segments.

        Gets the selected rows from the table, creates a progress window, and
        iterates through each selected segment. For each segment, applies the
        Type TimelineFX setup from the generated filepath. Updates progress and
        handles cancellation.  Prints completion or cancellation message, and
        shows an error window if any segments were skipped.
        """
        indices = self._selected_indices()
        self._windows['progress'] = PyFlameProgressWindow(
            'Progress', len(indices)
        )
        processed = 0
        skipped = 0

        for count, index in enumerate(indices):
            if self._windows['progress'].cancelled:
                break
            row = self._rows[index]
            self._message(f'Proceeding with {row.describe()}')
            self._windows['progress'].set_text(
                f'Apply Type TimelineFX to {row.describe()}')
            loaded = self.apply_type_fx_to_segment(
                self._segments[index], self._get_filepath(index)
            )
            processed += 1
            if not loaded:
                skipped += 1
            self._windows['progress'].set_progress_value(count + 1)

        self._windows['progress'].close()

        if self._windows['progress'].cancelled:
            self._message('Cancelled!')
        else:
            self._message('Done!')

        if skipped:
            self._message(f'{skipped} of {processed} segments skipped')
            PyFlameMessageWindow.error(
                f'{skipped} of {processed} segments skipped.<br/>'
                'See the shell for details.',
                title='Segments Skipped',
            )

    def _on_find_clicked(self) -> None:
        """Find button press.

        Enables or disables the find line edit based on the button's enabled
        state, then updates the rows for the current filter state. Path and
        pattern are unchanged, so cached filepaths are reused.
        """
        self._windows['main'].find_enabled = self._windows['main'].find_btn_enabled
        self._update_rows()

    def _on_preset_save(self) -> None:
        """Preset Save button press.

        Opens the save preset dialog. If accepted, checks for duplicates and
        prompts for overwrite confirmation if needed. Saves the preset with
        current path, pattern, and find values. Updates the preset list and
        selects the newly saved preset.  Handles file permission errors.
        """
        self._windows['save'].name = self._windows['main'].preset

        if self._windows['save'].exec() == QtWidgets.QDialog.Accepted:
            name = self._windows['save'].name
            duplicate = name in self._store.preset_names
            preset = PresetApplyTypeTimelineFxToSegments(
                name=name,
                path=self._windows['main'].path,
                pattern=self._windows['main'].pattern,
                find=self._windows['main'].find,
            )

            if duplicate and PyFlameMessageWindow.confirm(
                    'Overwrite Existing Preset', 'Are you '
                    + 'sure want to permanently overwrite this preset?' + '<br/>'
                    + 'This operation cannot be undone.'):
                self._store.overwrite_preset(preset)

            if not duplicate:
                self._store.add_preset(preset)
                self._store.sort_presets()

            try:
                self._store.save()
                self._message(f'{self._windows["save"].name} preset saved '
                              f'to {self._settings_file}')
            except OSError:  # removed IOError based on linter rule UP024
                PyFlameMessageWindow.error(
                    f'Check permissions on {self._settings_file}')

            self._windows['main'].presets = self._store.preset_names
            self._windows['main'].preset = self._windows['save'].name

    def _on_preset_delete(self) -> None:
        """Preset Delete button press.

        Prompts for confirmation before deleting. If confirmed, deletes the
        preset from the settings store, saves the settings file, reloads the
        preset list, and selects the first available preset (or clears if
        none).  Updates the UI to reflect the deletion.
        """
        if PyFlameMessageWindow.confirm(
                'Confirm Operation',
                'Are you sure you want to permanently delete this preset?<br/>'
                'This operation cannot be undone.'
        ):
            self._store.delete_preset(name=self._windows['main'].preset)
            self._message(
                f'{self._windows["main"].preset} preset deleted from '
                f'{self._settings_file}'
            )
            self._store.save()

        # Reload presets button
        self._store.load()
        self._windows['main'].presets = self._store.preset_names
        if self._windows['main'].presets:
            self._windows['main'].preset = self._windows['main'].presets[0]
        else:
            self._windows['main'].preset = ''

    def _on_ok_clicked(self) -> None:
        """OK button press."""
        if not self._selected_indices():
            PyFlameMessageWindow.error(
                'Please select at least one row/segment to proceed.',
                title='No Segments Selected',
            )
            return
        self._windows['main'].close()
        self._process_segments()

    def _on_cancel_clicked(self) -> None:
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
        'execute': ApplyTypeTimelineFxToSegments,
        'minimumVersion': '2026.0.0.0'
    }
    menu = {'name': menu_name, 'actions': [action]}
    return [menu]
