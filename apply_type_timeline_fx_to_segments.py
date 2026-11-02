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

import datetime as dt
import os
from typing import Any, Optional

import flame  # pylint: disable=import-error
from PySide6 import QtCore, QtGui, QtWidgets  # pylint: disable=import-error

from apply_type_timeline_fx_to_segments_flame_message_window import FlameMessageWindow
from apply_type_timeline_fx_to_segments_flame_progress_window import FlameProgressWindow
from apply_type_timeline_fx_to_segments_main_window import MainWindow
from apply_type_timeline_fx_to_segments_save_preset_window import SavePresetWindow
from apply_type_timeline_fx_to_segments_settings_store import SettingsStore
from apply_type_timeline_fx_to_segments_token_store import TokenStore

TITLE = 'Apply Type TimelineFX to Segments'
VERSION_INFO = (1, 1, 0)
VERSION = '.'.join([str(num) for num in VERSION_INFO])
TITLE_VERSION = f'{TITLE} v{VERSION}'
MESSAGE_PREFIX = '[PYTHON]'

DEFAULT_PATTERN = 'type/flame/<name>.type_node'
PRESET_FOLDER = '~/.config/apply-type-timelinefx-to-segments'
XML = 'apply_type_timeline_fx_to_segments.xml'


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
        self._windows['main'] = MainWindow(TITLE_VERSION, self._windows['parent'])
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
        self._settings['store'] = SettingsStore(
            self._settings['file'], TITLE, VERSION)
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
            result = result.replace(token.pattern, token.value)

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

        Called when the path or pattern line edit changes. Clears all cached
        filepaths, since every one depends on path and pattern, then
        regenerates visible rows, verifies files exist, and resizes columns to
        fit the new content. Hidden rows regenerate when the find filter shows
        them.
        """
        self._data['filepaths'].clear()
        for row in range(self._windows['main'].segments_table.rowCount()):
            if not self._windows['main'].segments_table.isRowHidden(row):
                self._windows['main'].segments_table.add_item(
                    row, 'Filename', self._get_filepath(row)
                )
                self._verify_filename_column(row)
        self._windows['main'].segments_table.resizeColumnsToContents()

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

    def _process_segments(self) -> None:
        """Process all selected segments.

        Gets the selected rows from the table, creates a progress window, and
        iterates through each selected segment. For each segment, applies the
        Type TimelineFX setup from the generated filepath. Updates progress and
        handles cancellation.  Prints completion or cancellation message, and
        shows an error window if any segments were skipped.
        """
        row_data = self._windows['main'].segments_table.get_selected_rows()
        self._windows['progress'] = FlameProgressWindow('Progress', len(row_data))
        processed = 0
        skipped = 0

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
            loaded = self.apply_type_fx_to_segment(
                self._data['segments'][int(row['Segment #']) - 1], row['Filename']
            )
            processed += 1
            if not loaded:
                skipped += 1
            self._windows['progress'].set_progress_value(index + 1)

        self._windows['progress'].close()

        if self._windows['progress'].cancelled:
            self._message('Cancelled!')
        else:
            self._message('Done!')

        if skipped:
            self._message(f'{skipped} of {processed} segments skipped')
            FlameMessageWindow(
                'Segments Skipped', 'error',
                f'{skipped} of {processed} segments skipped.<br/>'
                'See the shell for details.')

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
