"""Preset Module.

This module provides the PresetApplyTypeTimelineFxToSegments class, the Apply
Type TimelineFX to Segments preset stored by SettingsStore.
"""

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any, Self
from xml.etree.ElementTree import Element

from apply_type_timeline_fx_to_segments_settings_store_preset import Preset

DEFAULT_PATTERN = 'type/flame/<name>.type_node'


@dataclass(kw_only=True)
class PresetApplyTypeTimelineFxToSegments(Preset):
    """A named setups path, filename pattern and find string.

    Attributes:
        name: Unique preset identifier.
        path: Folder holding the Type setups. Empty means the controller
            substitutes the current project's setups folder.
        pattern: Angle-bracket pattern used to form each setup filepath.
        find: Text used to filter segments.
    """

    path: str = ''
    pattern: str = DEFAULT_PATTERN
    find: str = ''

    @classmethod
    def _decode(cls, attrib: Mapping[str, str]) -> dict[str, Any]:
        """Parse path, pattern and find attributes.

        Missing attributes fall back to the same defaults as a newly
        constructed PresetApplyTypeTimelineFxToSegments.
        """
        return {
            'path': attrib.get('path', ''),
            'pattern': attrib.get('pattern', DEFAULT_PATTERN),
            'find': attrib.get('find', ''),
        }

    def _encode(self) -> dict[str, str]:
        """Return path, pattern and find attributes as text."""
        return {
            'path': self.path,
            'pattern': self.pattern,
            'find': self.find,
        }

    @classmethod
    def _migrate(cls, element: Element, version: str) -> Self | None:
        """Convert a preset saved by v1.

        v1 stored the same name, path, pattern and find attributes as this
        version, and its pattern already used angle-bracket tokens, so the
        attributes are read as they are.

        Args:
            element: The v1 preset element.
            version: The v1 version text, e.g. '1.1.0'.

        Returns:
            The converted preset.
        """
        return cls(name=element.get('name', ''), **cls._decode(element.attrib))
