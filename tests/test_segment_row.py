"""Tests for the segment row model."""

import pytest

from apply_type_timeline_fx_to_segments_segment_row import SegmentRow


@pytest.fixture
def row() -> SegmentRow:
    return SegmentRow(
        number=7,
        sequence='Spot_30',
        segment='Slate_A',
        shot_name='sh010',
        record_in='00:59:50:00',
        record_out='01:00:00:00',
    )


def test_cells(row: SegmentRow) -> None:
    assert row.cells() == {
        'Segment #': '0007',
        'Sequence': 'Spot_30',
        'Segment': 'Slate_A',
        'Record In': '00:59:50:00',
        'Record Out': '01:00:00:00',
    }


def test_index(row: SegmentRow) -> None:
    assert row.index == 6


@pytest.mark.parametrize(
    ('find', 'expected'),
    [
        ('', True),
        ('Slate', True),
        ('slate', False),
        ('Spot', False),
    ],
)
def test_matches(row: SegmentRow, find: str, expected: bool) -> None:
    assert row.matches(find) is expected


def test_describe(row: SegmentRow) -> None:
    assert row.describe() == 'Slate_A in Spot_30 at 00:59:50:00'
