"""Preset Module.

Script Version: 1.1.1
URL: http://www.github.com/khanrahan/settings-store
Creation Date: 10.27.26
Update Date: 12.16.26

Description:
    This module provides the Preset base class for representing preset
    configuration objects with XML serialization support.
"""

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any, Self
from xml.etree.ElementTree import Element


@dataclass(kw_only=True)
class Preset:
    """A named preset stored as one XML preset element.

    Scripts subclass Preset as a dataclass, add their own typed fields, and
    override _decode and _encode to convert those fields to and from XML
    attribute text. The base class always stores the name as the name
    attribute, which SettingsStore uses to find presets.

    Scripts can also override _migrate to convert presets saved by an older
    major version of the script, whose XML layout may differ from the
    current one. SettingsStore finds the old elements and calls the hook;
    the subclass does the conversion.

    Attributes:
        name: Unique preset identifier.
    """

    name: str

    @classmethod
    def from_element(cls, element: Element) -> Self:
        """Build a preset from an XML preset element."""
        return cls(name=element.get('name', ''), **cls._decode(element.attrib))

    def to_element(self) -> Element:
        """Return a new XML preset element for this preset."""
        attrib = {'name': self.name}
        attrib.update(
            (key, value) for key, value in self._encode().items() if key != 'name'
        )
        return Element('preset', attrib=attrib)

    @classmethod
    def _decode(cls, attrib: Mapping[str, str]) -> dict[str, Any]:
        """Return subclass field values parsed from XML attributes.

        Args:
            attrib: Every attribute of the preset element, including name.

        Returns:
            Keyword arguments for the subclass fields other than name.
        """
        return {}

    def _encode(self) -> dict[str, str]:
        """Return subclass field values as XML attribute text.

        Returns:
            Attribute names mapped to text, excluding name.
        """
        return {}

    @classmethod
    def _migrate(cls, element: Element, version: str) -> Self | None:
        """Return a preset converted from an older major version, or None.

        SettingsStore calls this for each preset saved under the newest
        older major version when the running major version has no saved
        block yet. The old layout may differ from the current one, so the
        element is passed untouched; read whichever attributes or child
        elements that version wrote.

        Args:
            element: The old preset element, exactly as saved (read its
                attributes or child elements, whichever the old version
                wrote).
            version: The old <version> block's text, for example '2.1.2'.

        Returns:
            The converted preset, or None to skip this element. The base
            class returns None, meaning nothing is migrated.
        """
        return None
