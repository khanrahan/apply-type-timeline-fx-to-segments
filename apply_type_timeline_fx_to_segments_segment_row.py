"""Segment Row Module.

This module provides the SegmentRow class for holding the display values of
one timeline segment, read from Flame once.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, kw_only=True)
class SegmentRow:
    """One segment's values for the segments table.

    Attributes:
        number: 1-based position in the list of found segments.
        sequence: Name of the containing sequence or clip.
        segment: Name of the segment.
        shot_name: Shot name of the segment, empty if unset.
        record_in: Record in timecode.
        record_out: Record out timecode.
    """

    number: int
    sequence: str
    segment: str
    shot_name: str
    record_in: str
    record_out: str

    @property
    def index(self) -> int:
        """Return the 0-based index into the list of found segments."""
        return self.number - 1

    def cells(self) -> dict[str, str]:
        """Return cell text keyed by table column header."""
        return {
            'Segment #': str(self.number).zfill(4),
            'Sequence': self.sequence,
            'Segment': self.segment,
            'Record In': self.record_in,
            'Record Out': self.record_out,
        }

    def matches(self, find: str) -> bool:
        """Return True if find appears in the segment name."""
        return find in self.segment

    def describe(self) -> str:
        """Return a short description for messages."""
        return f'{self.segment} in {self.sequence} at {self.record_in}'
