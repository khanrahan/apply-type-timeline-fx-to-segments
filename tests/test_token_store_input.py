"""Tests for scanning destination folders with input patterns."""

from pathlib import Path

import pytest

from apply_type_timeline_fx_to_segments_token_store_input import TokenStoreInput


def _make_dirs(root: Path, names: list[str]) -> None:
    for name in names:
        (root / name).mkdir()


def test_literal_dot_is_not_a_wildcard(tmp_path: Path) -> None:
    _make_dirs(tmp_path, ['v1.003', 'v1X003'])
    store = TokenStoreInput(str(tmp_path))
    store.apply('v1.{version}')
    assert [name for name, _ in store.folders] == ['v1.003']


def test_version_is_numeric_max(tmp_path: Path) -> None:
    _make_dirs(tmp_path, ['2026_08_v001', '2026_08_v003', '2026_08_v002'])
    (tmp_path / 'notes.txt').write_text('')
    store = TokenStoreInput(str(tmp_path))
    store.apply('{YYYY}_{MM}_v{version}')
    assert store.captured_token_values['version'] == '3'
    assert store.captured_token_values['YYYY'] == '2026'
    assert store.captured_token_values['MM'] == '08'


def test_repeated_token_must_match_same_value(tmp_path: Path) -> None:
    _make_dirs(tmp_path, ['aa_aa', 'aa_bb'])
    store = TokenStoreInput(str(tmp_path))
    store.apply('{pp}_{pp}')
    assert [name for name, _ in store.folders] == ['aa_aa']


def test_unknown_token_is_literal(tmp_path: Path) -> None:
    _make_dirs(tmp_path, ['{foo}_12', 'bar_12'])
    store = TokenStoreInput(str(tmp_path))
    store.apply('{foo}_{version}')
    assert [name for name, _ in store.folders] == ['{foo}_12']


def test_missing_directory_returns_no_folders(tmp_path: Path) -> None:
    store = TokenStoreInput(str(tmp_path / 'does_not_exist'))
    store.apply('{version}')
    assert store.folders == []
    assert store.captured_token_values['version'] is None


def test_date_token_last_write_wins_in_name_order(tmp_path: Path) -> None:
    _make_dirs(tmp_path, ['2025_shot', '2024_shot'])
    store = TokenStoreInput(str(tmp_path))
    store.apply('{YYYY}_shot')
    assert store.captured_token_values['YYYY'] == '2025'


def test_non_matching_folders_are_ignored(tmp_path: Path) -> None:
    _make_dirs(tmp_path, ['001', 'not_a_version'])
    store = TokenStoreInput(str(tmp_path))
    store.apply('{version}')
    assert [name for name, _ in store.folders] == ['001']


def test_name_token_pairs_use_display_names(tmp_path: Path) -> None:
    store = TokenStoreInput(str(tmp_path))
    assert store.name_token_pairs['Version'] == '{version}'
    assert store.name_token_pairs['Year (YYYY)'] == '{YYYY}'


def test_include_limits_tokens(tmp_path: Path) -> None:
    store = TokenStoreInput(str(tmp_path), include=['YYYY', 'MM'])
    assert set(store.tokens) == {'YYYY', 'MM'}
    assert 'Version' not in store.name_token_pairs


def test_disabled_token_is_literal(tmp_path: Path) -> None:
    _make_dirs(tmp_path, ['2026_{version}', '2026_003'])
    store = TokenStoreInput(str(tmp_path), include=['YYYY'])
    store.apply('{YYYY}_{version}')
    assert [name for name, _ in store.folders] == ['2026_{version}']


def test_unknown_pattern_raises(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match='shot'):
        TokenStoreInput(str(tmp_path), include=['YYYY', 'shot'])


def test_exclude_drops_tokens(tmp_path: Path) -> None:
    store = TokenStoreInput(str(tmp_path), exclude=['version'])
    assert 'version' not in store.tokens
    assert 'YYYY' in store.tokens


def test_exclude_applies_after_include(tmp_path: Path) -> None:
    store = TokenStoreInput(
        str(tmp_path), include=['YYYY', 'MM'], exclude=['MM'])
    assert set(store.tokens) == {'YYYY'}


def test_unknown_exclude_raises(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match='shot'):
        TokenStoreInput(str(tmp_path), exclude=['shot'])


def test_default_store_has_no_path_tokens() -> None:
    store = TokenStoreInput('x')
    assert 'path' not in store.tokens
    assert 'root' not in store.tokens
    assert 'version' in store.tokens


def test_path_tokens_enabled_when_included() -> None:
    store = TokenStoreInput('x', include=['root', 'path'])
    assert set(store.tokens) == {'root', 'path'}


def test_path_tokens_can_be_excluded() -> None:
    store = TokenStoreInput('x', include=['root', 'path'], exclude=['root'])
    assert set(store.tokens) == {'path'}


def test_path_tokens_accepted_in_exclude_by_default() -> None:
    store = TokenStoreInput('x', exclude=['path', 'root'])
    assert 'path' not in store.tokens


def test_root_and_path_keep_spaces() -> None:
    store = TokenStoreInput('J:\\my dir\\sub dir\\shot', include=['root', 'path'])
    store.apply_path('{root}{path}')
    assert store.captured_token_values['root'] == 'J:\\'
    assert store.captured_token_values['path'] == 'my dir\\sub dir\\shot'


@pytest.mark.parametrize('folder', ['/mnt/a (1)/b', '/mnt/show/ünï/x'])
def test_path_matches_whole_path(folder: str) -> None:
    store = TokenStoreInput(folder, include=['path'])
    store.apply_path('{path}')
    assert store.captured_token_values['path'] == folder


def test_trailing_text_after_match_is_ignored() -> None:
    store = TokenStoreInput('J:\\job\\shot\\plates', include=['path'])
    store.apply_path('J:\\{path}\\shot')
    assert store.captured_token_values['path'] == 'job'


def test_apply_path_matches_from_start_only() -> None:
    store = TokenStoreInput('/old/mnt/show/a', include=['path'])
    store.apply_path('/mnt/{path}')
    assert store.captured_token_values['path'] is None
    assert store.folders == []


@pytest.mark.parametrize('pattern', ['(', '[a', '*'])
def test_apply_path_regex_characters_are_literal(pattern: str) -> None:
    store = TokenStoreInput('x', include=['path'])
    store.apply_path(pattern)
    assert store.folders == []


def test_apply_path_literal_dot_is_not_a_wildcard() -> None:
    store = TokenStoreInput('J:\\jobsXdir', include=['path'])
    store.apply_path('J:\\jobs.{path}')
    assert store.captured_token_values['path'] is None
    store.path = 'J:\\jobs.dir'
    store.apply_path('J:\\jobs.{path}')
    assert store.captured_token_values['path'] == 'dir'


def test_repeated_path_token_must_match_same_value() -> None:
    store = TokenStoreInput('a/a', include=['path'])
    store.apply_path('{path}/{path}')
    assert store.captured_token_values['path'] == 'a'


def test_apply_path_resets_values_when_no_match() -> None:
    store = TokenStoreInput('/mnt/show', include=['path'])
    store.apply_path('/mnt/{path}')
    assert store.captured_token_values['path'] == 'show'
    store.path = '/other/show'
    store.apply_path('/mnt/{path}')
    assert store.captured_token_values['path'] is None
