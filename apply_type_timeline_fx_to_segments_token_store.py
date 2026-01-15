"""Token Store Module.

This module provides the TokenStore class for managing token patterns and
values for Flame API objects.
"""

import datetime as dt
from typing import Any, Callable, Optional, Union

import flame  # pylint: disable=import-error

from apply_type_timeline_fx_to_segments_token import Token


class TokenStore:
    """Store all available tokens for a Flame API object.

    This class generates and stores token patterns and values that can be used
    for string substitution in file paths and names. Tokens include generic
    tokens (date/time, project, user) and object-specific tokens based on the
    type of Flame object (media panel objects or timeline objects).

    Attributes:
        flame_object: The Flame API object (PyClip, PySequence, or PySegment)
        now: Datetime object used for all time-based tokens
        tokens: Dictionary mapping token names to Token objects containing
            pattern and value

    Example:
        >>> store = TokenStore(flame_segment, epoch=datetime.now())
        >>> store.tokens['Day'].pattern  # '<DD>'
        >>> store.tokens['Day'].value     # '15'
        >>> store.name_token_pairs        # {'Day': '<DD>', ...}
    """
    flame_object: Union[
        flame.PyClip,
        flame.PySequence,
        flame.PySegment,
    ]

    MEDIA_PANEL_OBJECTS = (
        flame.PyClip,
        flame.PySequence,
    )

    TIMELINE_OBJECTS = (
        flame.PySegment,
    )

    def __init__(
            self,
            flame_object,
            epoch: Optional[dt.datetime] = None
    ) -> None:
        """Initialize the TokenStore instance.

        Args:
            flame_object: Flame API object (PyClip, PySequence, PySegment,
                etc).  Determines which object-specific tokens will be
                available.
            epoch: Optional datetime object. If provided, all time-based tokens
                will use this exact moment, ensuring consistency across
                multiple token generations.  If None, uses the current
                datetime.

        Note:
            Tokens are generated immediately upon initialization. This includes
            generic tokens (date/time, project, user) and object-specific
            tokens based on the flame_object type.
        """
        self.flame_object = flame_object
        self.now = epoch if epoch is not None else dt.datetime.now()
        self.tokens: dict[str, Token] = {}
        self.get_tokens()

    def _get_parent_sequence(self) -> object:
        """Get the parent PySequence or PyClip.

        Traverses up the parent hierarchy until finding a PySequence or PyClip
        that contains the current flame object.

        Returns:
            The parent PySequence or PyClip object.

        Note:
            A PyClip can contain segments but may not be a PySequence, so both
            types are checked during traversal.
        """
        parents = []
        child = self.flame_object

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

    def get_tokens(self) -> None:
        """Generate all available tokens for the flame object.

        Populates the tokens dictionary with:
        - Generic tokens: date/time, project, user (always available)
        - Media panel tokens: colour space (for PyClip, PySequence)
        - Timeline tokens: shot name, segment name, sequence name (for
              PySegment)

        Note:
            This method is called automatically during initialization. It
            determines which object-specific tokens to generate based on the
            flame_object type.
        """
        self._get_tokens_generic()

        if isinstance(self.flame_object, self.MEDIA_PANEL_OBJECTS):
            self._get_tokens_media_panel()
        if isinstance(self.flame_object, self.TIMELINE_OBJECTS):
            self._get_tokens_timeline()

    def _get_tokens_generic(self) -> None:
        """Generate generic tokens available for all Flame objects.

        Creates tokens for:
        - Date/time: Day, Month, Year (YYYY/YY), Hour (12hr/24hr), Minute,
              AM/PM
        - Project: Current project name
        - User: Current user name

        All time-based tokens use the same datetime (self.now) to ensure
        consistency.
        """
        self.tokens['am/pm'] = Token('<pp>', self.now.strftime('%p').lower())
        self.tokens['AM/PM'] = Token('<PP>', self.now.strftime('%p').upper())
        self.tokens['Day'] = Token('<DD>', self.now.strftime('%d'))
        self.tokens['Hour (12hr)'] = Token('<hh>', self.now.strftime('%I'))
        self.tokens['Hour (24hr)'] = Token('<HH>', self.now.strftime('%H'))
        self.tokens['Minute'] = Token('<mm>', self.now.strftime('%M'))
        self.tokens['Month'] = Token('<MM>', self.now.strftime('%m'))
        self.tokens['Project'] = Token('<project>', flame.project.current_project.name)
        self.tokens['User'] = Token('<user>', flame.users.current_user.name)
        self.tokens['Year (YYYY)'] = Token('<YYYY>', self.now.strftime('%Y'))
        self.tokens['Year (YY)'] = Token('<YY>', self.now.strftime('%y'))

    def _get_tokens_media_panel(self) -> None:
        """Generate tokens specific to media panel objects.

        Creates tokens for:
        - Colour Space: The color space of the media panel object

        Note:
            This method is only called for PyClip and PySequence objects.  If
            the colour space cannot be retrieved, an empty string is used.
        """
        self.tokens['Colour Space'] = Token(
            '<colour space>',
            self._get_token_colour_space() or ''
        )

    def _get_tokens_timeline(self) -> None:
        """Generate tokens specific to timeline objects (PySegment).

        Creates tokens for:
        - Shot Name: The shot name from the segment
        - Segment Name: The name of the segment itself
        - Sequence Name: The name of the parent sequence containing the segment

        Note:
            This method is only called for PySegment objects.  If any token
            value cannot be retrieved, an empty string is used.
        """
        self.tokens['Shot Name'] = Token(
            '<shot name>',
            self._get_token_shot_name() or ''
        )
        self.tokens['Segment Name'] = Token(
            '<segment name>',
            self._get_token_segment_name() or ''
        )
        self.tokens['Sequence Name'] = Token(
            '<name>',
            self._get_token_sequence_name() or ''
        )

    def _get_token(self, getter: Callable[[], Any]) -> Optional[str]:
        """Safely retrieve a token value with error handling.

        Executes the provided callable and handles TypeError exceptions that
        may occur when accessing Flame API attributes that don't exist or
        aren't available for the current object type.

        Args:
            getter: Callable (typically a method reference) that returns the
                token value when called. Should not take any arguments.

        Returns:
            Token value converted to string, or None if TypeError occurs or the
            result is None.

        Example:
            >>> self._get_token(self.flame_object.get_colour_space)
            'Rec.709'
            >>> self._get_token(invalid_object.method)
            None
        """
        try:
            result = getter()
            return str(result) if result is not None else None
        except TypeError:
            return None

    def _get_token_colour_space(self) -> Optional[str]:
        """Get the color space of the media panel object.

        Returns:
            Color space name as string (e.g., 'Rec.709', 'sRGB'), or None if
            the color space cannot be retrieved or the object doesn't support
            it.

        Note:
            Only available for PyClip and PySequence objects. Returns None for
            other object types.
        """
        return self._get_token(self.flame_object.get_colour_space)

    def _get_token_shot_name(self) -> Optional[str]:
        """Get the shot name from the segment.

        Returns:
            Shot name as string, or None if the shot name cannot be retrieved
            or the segment doesn't have a shot name attribute.

        Note:
            Only available for PySegment objects. Returns None for other object
            types.
        """
        return self._get_token(self.flame_object.shot_name.get_value)

    def _get_token_segment_name(self) -> Optional[str]:
        """Get the name of the segment.

        Returns:
            Segment name as string, or None if the name cannot be retrieved or
            the object doesn't have a name attribute.

        Note:
            Only available for PySegment objects. Returns None for other object
            types.
        """
        return self._get_token(self.flame_object.name.get_value)

    def _get_token_sequence_name(self) -> Optional[str]:
        """Get the name of the parent sequence containing the segment.

        Traverses up the parent hierarchy to find the containing sequence or
        clip, then retrieves its name.

        Returns:
            Parent sequence/clip name as string, or None if the parent sequence
            cannot be found or its name cannot be retrieved.

        Note:
            Only available for PySegment objects. Returns None for other object
            types.
        """
        return self._get_token(self._get_parent_sequence().name.get_value)

    @property
    def name_token_pairs(self) -> dict[str, str]:
        """Get token names mapped to their pattern strings.

        Returns a simplified dictionary containing only token names and their
        pattern strings (e.g., '<DD>', '<project>'), suitable for use with
        FlameTokenPushButton and other UI components that need token patterns.

        Returns:
            Dictionary mapping token display names to pattern strings.

        Example:
            {'Day': '<DD>', 'Project': '<project>', 'Shot Name': '<shot name>'}

        Note:
            This property extracts only the pattern from each Token object,
            discarding the actual values. Use self.tokens to access full Token
            objects with both pattern and value.
        """
        return {name: token.pattern for name, token in self.tokens.items()}
