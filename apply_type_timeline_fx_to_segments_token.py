"""Token Module.

This module provides the Token NamedTuple class for representing token patterns
and values.
"""

from typing import NamedTuple


class Token(NamedTuple):
    """Represents a token with its pattern and value.

    Attributes:
        pattern: The token pattern string (e.g., '<DD>', '<project>')
        value: The actual value to substitute (e.g., '15', 'MyProject')
    """
    pattern: str
    value: str
