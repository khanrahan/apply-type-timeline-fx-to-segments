"""Token types for token store patterns.

Script Version: 1.3.1
URL: http://www.github.com/khanrahan/token-store
Creation Date: 10.27.26
Update Date: 12.16.26

Description:
    Various token types used in the token store to represent input and output
    tokens.
"""

import re
from dataclasses import dataclass


@dataclass
class Token:
    """Output token to be replaced in a new folder name.

    Token delimited with angle brackets that will be resolved to values when
    forming the new result name.

    Attributes:
        name: Display name for the Add Token menu.
        pattern: Token excluding the angle bracket delimiters.
        input_value: Value the token is built from.
    """

    name: str
    pattern: str
    input_value: str | None

    @property
    def token(self) -> str:
        """The token string."""
        return f'<{self.pattern}>'

    @property
    def value(self) -> str:
        """Value to emit in the new folder name."""
        return self.input_value or ''

    def resolve(self, text: str) -> str:
        """Return text with every occurrence of this token replaced."""
        return text.replace(self.token, self.value)


@dataclass
class TokenPadded(Token):
    """Output token with optional zero-padding, e.g. <frame####>."""

    def resolve(self, text: str) -> str:
        """Return text with this token replaced and zero-padded per hash."""
        return re.sub(
            rf'<{re.escape(self.pattern)}(?P<padding>#*)>',
            lambda match: self.value.zfill(len(match['padding'])),
            text,
        )


@dataclass
class TokenIncrement(TokenPadded):
    """Padded output token whose value is one more than its input value."""

    @property
    def value(self) -> str:
        """Input value plus one, or 1 when there is no input value."""
        return str(int(self.input_value) + 1) if self.input_value else '1'


@dataclass
class TokenIndex(Token):
    """Output token numbering items by position, e.g. <index####@10+10>.

    Its input value is the item's position, counting from 0. Optional
    modifiers follow the pattern with no spaces, in this order: hashes for
    zero-padding, @ and the number of the first item, and + and the amount
    added for each item after it. Without them the first item is 1, the next
    2, and so on, unpadded.
    """

    def number(self, start: int = 1, step: int = 1) -> int:
        """Return this item's number for a start and step."""
        return start + int(self.input_value or 0) * step

    @property
    def value(self) -> str:
        """This item's number with the default start and step."""
        return str(self.number())

    def resolve(self, text: str) -> str:
        """Return text with this token replaced per its modifiers."""
        return re.sub(
            rf'<{re.escape(self.pattern)}(?P<padding>#*)'
            r'(?:@(?P<start>\d+))?(?:\+(?P<step>\d+))?>',
            lambda match: str(self.number(
                int(match['start'] or 1), int(match['step'] or 1),
            )).zfill(len(match['padding'])),
            text,
        )


@dataclass
class InputToken:
    """Input token delimited with curly braces.

    Used with a TokenStoreInput to store sections of a common string pattern.

    Attributes:
        name: Display name for the Add Token menu.
        pattern: Token excluding the curly-brace delimiters (e.g. version).
        regex: Capture regex used when scanning folder names.
        value: Result after considering all captures.
    """

    name: str
    pattern: str
    regex: str
    value: str | None = None  # filled after scan

    def consider(self, captured: str) -> None:
        """Consider a capture; last write wins."""
        self.value = captured

    @property
    def token(self) -> str:
        """The token string."""
        return rf'{{{self.pattern}}}'

    @property
    def named_regex(self) -> str:
        """The pattern as a named group regex."""
        return rf'(?P<{self.pattern}>{self.regex})'


@dataclass
class InputTokenMax(InputToken):
    """Input token that keeps the numeric max of all captures."""

    def consider(self, captured: str) -> None:
        """Keep the highest integer capture; ignore non-digits."""
        if not captured.isdigit():
            return
        number = int(captured)
        if self.value is None or number > int(self.value):
            self.value = str(number)
