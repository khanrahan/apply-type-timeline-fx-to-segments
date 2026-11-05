"""Row to segment pairing, on the real controller and widgets, with fake flame.

Needs PySide6, so it is skipped by the script's own .venv. Run it with the
library's Qt environment, see CLAUDE.md.
"""

from __future__ import annotations

import importlib
import os
import sys
import traceback
import types
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

import pytest

# Must be set before anything imports Qt, so no window is ever shown.
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

QtCore = pytest.importorskip('PySide6.QtCore')
QtTest = pytest.importorskip('PySide6.QtTest')
QtWidgets = pytest.importorskip('PySide6.QtWidgets')

MODULE = 'apply_type_timeline_fx_to_segments'
NAMES = ['delta', 'alpha', 'echo', 'bravo', 'charlie', 'foxtrot']
ASCENDING = QtCore.Qt.AscendingOrder
DESCENDING = QtCore.Qt.DescendingOrder
SORTS = [
    pytest.param('Segment', ASCENDING, id='segment-ascending'),
    pytest.param('Segment', DESCENDING, id='segment-descending'),
    pytest.param('Segment #', DESCENDING, id='number-descending'),
    pytest.param('Filename', ASCENDING, id='filename-ascending'),
    pytest.param('Filename', DESCENDING, id='filename-descending'),
]


class FakeValue:
    """A Flame attribute read with get_value()."""

    def __init__(self, value: object) -> None:
        self.value = value

    def get_value(self) -> object:
        return self.value


class FakeSequence:
    """Stands in for flame.PySequence."""

    def __init__(self, name: str) -> None:
        self.name = FakeValue(name)
        self.parent = None
        self.versions = []


class FakeClip:
    """Stands in for flame.PyClip."""


class FakeEffect:
    """A Type effect that records the setup loaded onto its segment."""

    type = 'Type'

    def __init__(self, segment: FakeSegment) -> None:
        self.segment = segment

    def load_setup(self, path: bytes) -> None:
        self.segment.loaded.append(path.decode('ascii'))


class FakeSegment:
    """A segment that remembers which setups were loaded onto it."""

    def __init__(self, name: str, position: int, parent: FakeSequence) -> None:
        self.name = FakeValue(name)
        self.hidden = FakeValue(False)
        self.type = 'Video'
        self.shot_name = FakeValue(f'shot_{name}')
        self.record_in = types.SimpleNamespace(timecode=f'01:00:{position:02}:00')
        self.record_out = types.SimpleNamespace(timecode=f'01:00:{position + 1:02}:00')
        self.parent = parent
        self.effects = []
        self.loaded = []

    def create_effect(self, _effect_type: str) -> FakeEffect:
        return FakeEffect(self)


@dataclass
class Rig:
    """The running controller and what the tests need to reach."""

    controller: object
    main: QtWidgets.QWidget
    table: QtWidgets.QTableWidget
    setups: Path
    segments: dict[str, FakeSegment]

    def write_setups(self, prefix: str = '') -> None:
        for name in NAMES:
            (self.setups / f'{prefix}{name}.ttg').write_text('', encoding='ascii')

    def filepath(self, name: str, prefix: str = '') -> str:
        return str(self.setups / f'{prefix}{name}.ttg')

    def text(self, row: int, column: str) -> str | None:
        item = self.table.get_item(row, column)
        return item.text() if item else None

    def sort(self, column: str, order: QtCore.Qt.SortOrder) -> None:
        # The same signal a click on the header emits.
        index = self.table.get_column_index(column)
        self.table.horizontalHeader().setSortIndicator(index, order)

    def row_of(self, name: str) -> int:
        for row in range(self.table.rowCount()):
            if self.text(row, 'Segment') == name:
                return row
        raise AssertionError(f'No row shows {name}')

    def select(self, *names: str) -> None:
        model = self.table.selectionModel()
        flags = (
            QtCore.QItemSelectionModel.Select | QtCore.QItemSelectionModel.Rows
        )
        for name in names:
            model.select(self.table.model().index(self.row_of(name), 0), flags)

    def visible_names(self) -> set[str]:
        return {
            self.text(row, 'Segment')
            for row in range(self.table.rowCount())
            if not self.table.isRowHidden(row)
        }

    def press_ok(self) -> None:
        self.main.signal_ok.emit()

    def loaded(self) -> dict[str, list[str]]:
        return {
            name: segment.loaded
            for name, segment in self.segments.items()
            if segment.loaded
        }

    def assert_rows_paired(self, prefix: str = '') -> None:
        """Assert every row shows its own number and its own filename."""
        for row in range(self.table.rowCount()):
            name = self.text(row, 'Segment')
            number = f'{NAMES.index(name) + 1:04}'
            assert self.text(row, 'Segment #') == number
            assert self.text(row, 'Filename') == self.filepath(name, prefix)


@pytest.fixture(scope='session')
def qapp() -> QtWidgets.QApplication:
    return QtWidgets.QApplication.instance() or QtWidgets.QApplication([])


@pytest.fixture
def rig(
    qapp: QtWidgets.QApplication,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> Iterator[Rig]:
    """Open the real script on six segments, with presets kept in tmp_path.

    A slot that raises only prints in PySide6, so sys.excepthook is used to
    fail the test instead. Message windows are replaced, because they block.
    """
    setups = tmp_path / 'setups'
    setups.mkdir()

    sequence = FakeSequence('sequence')
    segments = {
        name: FakeSegment(name, position, sequence)
        for position, name in enumerate(NAMES)
    }
    track = types.SimpleNamespace(segments=list(segments.values()))
    sequence.versions = [types.SimpleNamespace(tracks=[track])]

    flame = types.ModuleType('flame')
    flame.PyClip = FakeClip
    flame.PySequence = FakeSequence
    flame.delete = lambda _item: None
    flame.project = types.SimpleNamespace(
        current_project=types.SimpleNamespace(name='project'))
    flame.projects = types.SimpleNamespace(
        current_project=types.SimpleNamespace(setups_folder=str(setups)))
    flame.users = types.SimpleNamespace(
        current_user=types.SimpleNamespace(name='user'))

    monkeypatch.setitem(sys.modules, 'flame', flame)
    monkeypatch.delitem(sys.modules, MODULE, raising=False)
    module = importlib.import_module(MODULE)
    monkeypatch.setattr(module, 'CONFIG_FOLDER', str(tmp_path / 'config'))
    errors_shown = []
    monkeypatch.setattr(
        module.PyFlameMessageWindow,
        'error',
        lambda *args, **_kwargs: errors_shown.append(args),
    )

    slot_errors = []
    monkeypatch.setattr(
        sys,
        'excepthook',
        lambda *exc_info: slot_errors.append(
            ''.join(traceback.format_exception(*exc_info))),
    )

    controller = module.ApplyTypeTimelineFxToSegments((sequence,))
    main = controller._windows['main']
    rig = Rig(controller, main, main.segments_table, setups, segments)
    rig.write_setups()
    main.path = str(setups)
    main.pattern = '<segment name>.ttg'

    yield rig

    for widget in qapp.topLevelWidgets():
        widget.close()
        widget.deleteLater()
    qapp.processEvents()
    QtCore.QCoreApplication.sendPostedEvents(None, QtCore.QEvent.DeferredDelete)
    assert not slot_errors, 'Exception in a Qt slot:\n' + '\n'.join(slot_errors)
    assert not errors_shown


def test_table_opens_in_segment_order(rig: Rig) -> None:
    assert [
        rig.text(row, 'Segment') for row in range(rig.table.rowCount())
    ] == NAMES
    rig.assert_rows_paired()


def test_find_button_click_runs(rig: Rig) -> None:
    rig.main.find = 'alpha'
    rig.main._buttons['find_segment'].click()
    assert rig.main.find_btn_enabled
    assert rig.visible_names() == {'alpha'}


def test_header_click_sorts(rig: Rig) -> None:
    """Prove a real click reorders rows, as the other tests assume."""
    header = rig.table.horizontalHeader()
    column = rig.table.get_column_index('Segment')
    QtTest.QTest.mouseClick(
        header.viewport(),
        QtCore.Qt.LeftButton,
        QtCore.Qt.NoModifier,
        QtCore.QPoint(header.sectionViewportPosition(column) + 5, 5),
    )
    assert header.sortIndicatorSection() == column
    assert [
        rig.text(row, 'Segment') for row in range(rig.table.rowCount())
    ] != NAMES
    rig.assert_rows_paired()


@pytest.mark.parametrize(('column', 'order'), SORTS)
def test_ok_after_sort_loads_own_setup_on_selected_segment(
    rig: Rig, column: str, order: QtCore.Qt.SortOrder, capsys: pytest.CaptureFixture,
) -> None:
    rig.sort(column, order)
    rig.select('alpha')
    capsys.readouterr()
    rig.press_ok()
    assert rig.loaded() == {'alpha': [rig.filepath('alpha')]}
    assert 'Proceeding with alpha in sequence' in capsys.readouterr().out


@pytest.mark.parametrize(('column', 'order'), SORTS)
def test_ok_after_sort_loads_own_setup_on_every_segment(
    rig: Rig, column: str, order: QtCore.Qt.SortOrder,
) -> None:
    rig.sort(column, order)
    rig.table.selectAll()
    rig.press_ok()
    assert rig.loaded() == {name: [rig.filepath(name)] for name in NAMES}


def test_find_after_sort_shows_the_matching_segment(rig: Rig) -> None:
    rig.sort('Segment', ASCENDING)
    rig.main.find_btn_enabled = True
    rig.main.find = 'delta'
    assert rig.visible_names() == {'delta'}


def test_sort_while_filtered_keeps_the_filter(rig: Rig) -> None:
    rig.main.find_btn_enabled = True
    rig.main.find = 'delta'
    rig.sort('Segment', ASCENDING)
    assert rig.visible_names() == {'delta'}


def test_ok_skips_selected_rows_hidden_by_the_filter(rig: Rig) -> None:
    rig.sort('Segment', DESCENDING)
    rig.table.selectAll()
    rig.main.find_btn_enabled = True
    rig.main.find = 'delta'
    rig.press_ok()
    assert rig.loaded() == {'delta': [rig.filepath('delta')]}


@pytest.mark.parametrize(
    ('order', 'prefix'),
    # Each prefix sorts new names past old ones, so each write moves its row.
    [
        pytest.param(ASCENDING, 'new_', id='up'),
        pytest.param(DESCENDING, 'a_', id='down'),
    ],
)
def test_pattern_change_while_sorted_by_filename_fills_every_row(
    rig: Rig, order: QtCore.Qt.SortOrder, prefix: str,
) -> None:
    rig.sort('Filename', order)
    rig.main.pattern = f'{prefix}<segment name>.ttg'
    rig.assert_rows_paired(prefix)


def test_rows_filled_before_a_sort_are_not_mistaken_after_it(rig: Rig) -> None:
    rig.main.find_btn_enabled = True
    rig.main.find = 'delta'
    rig.main.pattern = 'new_<segment name>.ttg'  # fills only the delta row
    rig.sort('Segment', ASCENDING)
    rig.main.find = ''  # every name matches, so every row needs its filename
    assert rig.visible_names() == set(NAMES)
    rig.assert_rows_paired('new_')


def test_selection_follows_its_segment_through_a_refill(rig: Rig) -> None:
    rig.write_setups('new_')
    rig.sort('Filename', ASCENDING)
    rig.select('echo')
    rig.main.pattern = 'new_<segment name>.ttg'
    rig.press_ok()
    assert rig.loaded() == {'echo': [rig.filepath('echo', 'new_')]}


def test_filename_cell_matches_the_setup_loaded(rig: Rig) -> None:
    rig.sort('Segment', DESCENDING)
    rig.select('bravo')
    row = rig.row_of('bravo')
    shown = rig.text(row, 'Filename')
    rig.press_ok()
    assert rig.loaded() == {'bravo': [shown]}
