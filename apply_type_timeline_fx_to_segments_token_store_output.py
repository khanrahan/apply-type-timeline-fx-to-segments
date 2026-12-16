"""Output token store.

Script Version: 1.3.1
URL: http://www.github.com/khanrahan/token-store
Creation Date: 10.27.26
Update Date: 12.16.26

Description:
    This token store is used to replace tokens for values.  The tokens are
    wrapped in angle brackets, e.g. <DD>, <YYYY>, etc.
"""

from __future__ import annotations

import datetime as dt
from collections.abc import Iterable, Mapping
from typing import TYPE_CHECKING

from apply_type_timeline_fx_to_segments_token import Token, TokenIncrement, TokenIndex

if TYPE_CHECKING:
    from apply_type_timeline_fx_to_segments_token_store_input import TokenStoreInput


class TokenStoreOutput:
    """Store tokens that form the new folder name.

    Angle-bracket tokens (<DD>, <YYYY>, <version>, …) are
    resolved into the output pattern. When a TokenStoreInput is provided,
    values such as version are read from it at resolve time. Optional hashes
    set zero-padding: <version###>. Pass include or exclude to choose tokens.

    Values the library cannot look up itself, such as the project or shot
    name, are passed in through values. Those tokens are only offered when
    their value is given.

    The Path and Root tokens come from the input store instead. They are only
    offered when the TokenStoreInput has them enabled, which it does only when
    they are named in its include.

    The Custom Index token, <index>, numbers each item by its position. It is
    only offered when index is given.
    """

    VALUE_PATTERNS = frozenset({
        'colour space',
        'name',
        'project',
        'segment name',
        'shot name',
        'user',
    })

    INPUT_PATTERNS = frozenset({'path', 'root'})

    def __init__(
            self,
            token_store_input: TokenStoreInput | None = None,
            include: Iterable[str] | None = None,
            exclude: Iterable[str] | None = None,
            values: Mapping[str, str] | None = None,
            now: dt.datetime | None = None,
            index: int | None = None,
    ) -> None:
        """Initialize output tokens.

        Args:
            token_store_input: Optional store used to supply derived values
                (e.g. version) when resolving the output pattern.
            include: Optional token patterns to enable (e.g. ['YYYY', 'MM']).
                All tokens are enabled when omitted.
            exclude: Optional token patterns to disable (e.g. ['version']),
                applied after include.
            values: Optional values for tokens the caller looks up, keyed by
                pattern (e.g. {'project': 'my_project'}). Patterns are listed
                in VALUE_PATTERNS.
            now: Optional moment for the date and time tokens, so several
                stores can share one. The current time is used when omitted.
            index: Optional position of the item being named, counting from
                0, for the Custom Index token. Pass each item's own position
                to its store, e.g. from enumerate().

        Raises:
            ValueError: A pattern does not name a known token, or index is
                negative.
        """
        self.token_store_input = token_store_input
        # Copy into sets: resolve() rebuilds the tokens every call, and a
        # generator would be used up after the first build.
        self.include = None if include is None else set(include)
        self.exclude = None if exclude is None else set(exclude)
        self.values = dict(values or {})
        self.now = now
        self.index = index
        self.tokens: dict[str, Token] = {}
        self._validate_values()
        self._validate_index()
        self._build_tokens()

    def _get_input_token_value(self, token_pattern: str) -> str | None:
        """Get the value of an input token by name."""
        if self.token_store_input is None:
            return None
        return self.token_store_input.captured_token_values.get(token_pattern)

    def _validate_values(self) -> None:
        """Raise ValueError if values names a token it cannot supply."""
        unknown = set(self.values) - self.VALUE_PATTERNS
        if unknown:
            raise ValueError(f'Unknown value patterns: {sorted(unknown)}')

    def _validate_index(self) -> None:
        """Raise ValueError if index is negative."""
        if self.index is not None and self.index < 0:
            raise ValueError(f'Index must be 0 or more, not {self.index}')

    def _validate_filters(self, tokens: list[Token]) -> None:
        """Raise ValueError if include or exclude names an unknown token."""
        known = {token.pattern for token in tokens}
        unknown = ((self.include or set()) | (self.exclude or set())) - known
        if unknown:
            raise ValueError(f'Unknown token patterns: {sorted(unknown)}')

    def _build_tokens(self) -> None:
        """Populate angle-bracket output tokens keyed by pattern."""
        now = self.now if self.now is not None else dt.datetime.now()
        tokens = [
            Token('am/pm', 'pp', now.strftime('%p').lower()),
            Token('AM/PM', 'PP', now.strftime('%p').upper()),
            Token('Colour Space', 'colour space', self.values.get('colour space')),
            TokenIndex(
                'Custom Index',
                'index',
                None if self.index is None else str(self.index),
            ),
            Token('Day', 'DD', now.strftime('%d')),
            Token('Hour (12hr)', 'hh', now.strftime('%I')),
            Token('Hour (24hr)', 'HH', now.strftime('%H')),
            Token('Minute', 'mm', now.strftime('%M')),
            Token('Month', 'MM', now.strftime('%m')),
            Token('Path', 'path', self._get_input_token_value('path')),
            Token('Project', 'project', self.values.get('project')),
            Token('Root', 'root', self._get_input_token_value('root')),
            Token('Segment Name', 'segment name', self.values.get('segment name')),
            Token('Sequence Name', 'name', self.values.get('name')),
            Token('Shot Name', 'shot name', self.values.get('shot name')),
            Token('User', 'user', self.values.get('user')),
            TokenIncrement(
                'Version',
                'version',
                self._get_input_token_value('version'),
            ),
            Token('Year (YY)', 'YY', now.strftime('%y')),
            Token('Year (YYYY)', 'YYYY', now.strftime('%Y')),
        ]
        self._validate_filters(tokens)
        tokens = [
            token for token in tokens
            if token.pattern not in self.VALUE_PATTERNS or token.pattern in self.values
        ]
        tokens = [
            token for token in tokens
            if token.pattern != 'index' or self.index is not None
        ]
        tokens = [
            token for token in tokens
            if token.pattern not in self.INPUT_PATTERNS
            or (self.token_store_input is not None
                and token.pattern in self.token_store_input.tokens)
        ]
        tokens = [
            token for token in tokens
            if self.include is None or token.pattern in self.include
        ]
        tokens = [
            token for token in tokens
            if self.exclude is None or token.pattern not in self.exclude
        ]
        self.tokens = {token.pattern: token for token in tokens}

    def resolve(self, pattern: str) -> str:
        """Replace angle-bracket tokens in pattern with values."""
        self._build_tokens()
        folder_new = pattern
        for token in self.tokens.values():
            folder_new = token.resolve(folder_new)
        return folder_new

    @property
    def name_token_pairs(self) -> dict[str, str]:
        """Map display names to insertable angle-bracket patterns."""
        return {token.name: token.token for token in self.tokens.values()}
