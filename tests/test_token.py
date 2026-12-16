"""Tests for token types used in input and output patterns."""

from apply_type_timeline_fx_to_segments_token import (
    InputToken,
    InputTokenMax,
    Token,
    TokenIncrement,
    TokenIndex,
    TokenPadded,
)


def test_token_replaces_bracket_pattern() -> None:
    assert Token('Day', 'DD', '17').resolve('shot_<DD>') == 'shot_17'


def test_token_replaces_every_occurrence() -> None:
    assert Token('Day', 'DD', '17').resolve('<DD>_<DD>') == '17_17'


def test_token_missing_value_is_empty() -> None:
    assert Token('Day', 'DD', None).resolve('<DD>') == ''


def test_token_string_uses_angle_brackets() -> None:
    assert Token('Day', 'DD', '17').token == '<DD>'


def test_padded_token_uses_hashes() -> None:
    assert TokenPadded('Version', 'version', '4').resolve('<version###>') == (
        '004'
    )


def test_padded_token_without_hashes_is_unpadded() -> None:
    assert TokenPadded('Version', 'version', '4').resolve('<version>') == '4'


def test_increment_with_value() -> None:
    assert TokenIncrement('Version', 'version', '3').resolve('<version>') == (
        '4'
    )


def test_increment_with_no_value_starts_at_1() -> None:
    assert TokenIncrement('Version', 'version', None).resolve('<version>') == (
        '1'
    )


def test_increment_with_padding() -> None:
    assert TokenIncrement('Version', 'version', '9').resolve(
        '<version###>'
    ) == '010'


def test_input_token_consider_last_write_wins() -> None:
    token = InputToken('Year', 'YYYY', r'[0-9]{4}')
    token.consider('2024')
    token.consider('2026')
    assert token.value == '2026'


def test_input_token_max_keeps_highest() -> None:
    token = InputTokenMax('Version', 'version', r'[0-9]+')
    token.consider('2')
    token.consider('10')
    token.consider('abc')
    assert token.value == '10'


def test_input_token_max_ignores_only_non_digits() -> None:
    token = InputTokenMax('Version', 'version', r'[0-9]+')
    token.consider('abc')
    assert token.value is None


def test_input_token_string_uses_curly_braces() -> None:
    assert InputToken('Version', 'version', r'[0-9]+').token == '{version}'


def test_input_token_named_regex() -> None:
    token = InputToken('Version', 'version', r'[0-9]+')
    assert token.named_regex == r'(?P<version>[0-9]+)'


def test_padded_token_pattern_with_space() -> None:
    assert TokenPadded('Shot', 'shot name', '7').resolve('<shot name##>') == '07'


def test_padded_token_escapes_pattern() -> None:
    assert TokenPadded('Test', 'a.b', '1').resolve('<aXb>') == '<aXb>'


def index_token(position: int | None) -> TokenIndex:
    """Return a Custom Index token for an item position."""
    return TokenIndex(
        'Custom Index', 'index', None if position is None else str(position))


def test_index_defaults_count_from_one() -> None:
    assert [index_token(i).resolve('<index>') for i in range(3)] == [
        '1', '2', '3']


def test_index_without_position_is_first() -> None:
    assert index_token(None).resolve('<index>') == '1'


def test_index_padding() -> None:
    assert index_token(1).resolve('<index###>') == '002'


def test_index_start() -> None:
    assert [index_token(i).resolve('<index@0>') for i in range(3)] == [
        '0', '1', '2']


def test_index_step() -> None:
    assert [index_token(i).resolve('<index+5>') for i in range(3)] == [
        '1', '6', '11']


def test_index_all_modifiers() -> None:
    assert [index_token(i).resolve('<index####@10+10>') for i in range(3)] == [
        '0010', '0020', '0030']


def test_index_padding_does_not_truncate() -> None:
    assert index_token(0).resolve('<index#@1234>') == '1234'


def test_index_each_occurrence_uses_its_own_modifiers() -> None:
    assert index_token(2).resolve('<index>_<index##@0+10>_<index>') == (
        '3_20_3')


def test_index_rejects_spaces_and_minus() -> None:
    for text in ('<index ###>', '<index ##@10>', '<index@10 +10>',
                 '<index@100-10>', '<index-10>'):
        assert index_token(1).resolve(text) == text


def test_index_rejects_modifiers_out_of_order() -> None:
    for text in ('<index@10###>', '<index+10@5>'):
        assert index_token(1).resolve(text) == text


def test_index_token_string() -> None:
    assert index_token(0).token == '<index>'
