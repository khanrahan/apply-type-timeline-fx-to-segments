"""Tests for resolving output patterns into a new folder name."""

import datetime as dt
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from apply_type_timeline_fx_to_segments_token_store_input import TokenStoreInput
from apply_type_timeline_fx_to_segments_token_store_output import TokenStoreOutput


def test_resolve_continues_padded_version(tmp_path: Path) -> None:
    (tmp_path / '2025_08_v003').mkdir()
    inputs = TokenStoreInput(str(tmp_path))
    inputs.apply('{YYYY}_{MM}_v{version}')
    outputs = TokenStoreOutput(inputs)
    now = dt.datetime.now()
    expected = f'{now:%Y}_{now:%m}_v004'
    assert outputs.resolve('<YYYY>_<MM>_v<version###>') == expected


def test_resolve_unpadded_version(tmp_path: Path) -> None:
    (tmp_path / 'v003').mkdir()
    inputs = TokenStoreInput(str(tmp_path))
    inputs.apply('v{version}')
    outputs = TokenStoreOutput(inputs)
    assert outputs.resolve('<version>') == '4'


def test_resolve_starts_at_one_when_no_folders(tmp_path: Path) -> None:
    inputs = TokenStoreInput(str(tmp_path))
    inputs.apply('{version}')
    outputs = TokenStoreOutput(inputs)
    assert outputs.resolve('<version>') == '1'
    assert outputs.resolve('<version###>') == '001'


def test_resolve_leaves_non_token_text(tmp_path: Path) -> None:
    (tmp_path / '003').mkdir()
    inputs = TokenStoreInput(str(tmp_path))
    inputs.apply('{version}')
    outputs = TokenStoreOutput(inputs)
    assert outputs.resolve('shot_<version>_final') == 'shot_4_final'


def test_resolve_without_input_store_starts_at_one() -> None:
    outputs = TokenStoreOutput()
    assert outputs.resolve('<version##>') == '01'


def test_date_tokens_are_replaced() -> None:
    outputs = TokenStoreOutput()
    result = outputs.resolve('<YYYY>-<MM>-<DD>')
    assert '<' not in result
    assert result == dt.datetime.now().strftime('%Y-%m-%d')


def test_name_token_pairs_use_display_names() -> None:
    outputs = TokenStoreOutput()
    assert outputs.name_token_pairs['Version'] == '<version>'
    assert outputs.name_token_pairs['Year (YYYY)'] == '<YYYY>'


def test_include_limits_tokens() -> None:
    outputs = TokenStoreOutput(include=['YYYY', 'MM'])
    assert set(outputs.tokens) == {'YYYY', 'MM'}
    assert 'Version' not in outputs.name_token_pairs


def test_disabled_token_is_left_in_place() -> None:
    outputs = TokenStoreOutput(include=['YYYY'])
    expected = f'{dt.datetime.now():%Y}_<version>'
    assert outputs.resolve('<YYYY>_<version>') == expected


def test_input_store_without_version(tmp_path: Path) -> None:
    (tmp_path / '2025').mkdir()
    inputs = TokenStoreInput(str(tmp_path), include=['YYYY'])
    inputs.apply('{YYYY}')
    outputs = TokenStoreOutput(inputs)
    assert outputs.resolve('<version##>') == '01'


def test_unknown_pattern_raises() -> None:
    with pytest.raises(ValueError, match='shot'):
        TokenStoreOutput(include=['YYYY', 'shot'])


def test_exclude_drops_tokens() -> None:
    outputs = TokenStoreOutput(exclude=['version'])
    assert 'Version' not in outputs.name_token_pairs
    assert outputs.resolve('<version>') == '<version>'


def test_include_survives_repeated_resolves() -> None:
    outputs = TokenStoreOutput(include=(p for p in ['YYYY']))
    outputs.resolve('<YYYY>')
    assert set(outputs.tokens) == {'YYYY'}


def test_works_without_input_module(tmp_path: Path) -> None:
    root = Path(__file__).parent.parent
    for name in ['apply_type_timeline_fx_to_segments_token_store_output.py', 'apply_type_timeline_fx_to_segments_token.py']:
        shutil.copy(root / name, tmp_path)
    code = (
        'from apply_type_timeline_fx_to_segments_token_store_output import TokenStoreOutput; '
        "print(TokenStoreOutput().resolve('<version##>'))"
    )
    result = subprocess.run(
        [sys.executable, '-c', code],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == '01'


def test_values_resolve() -> None:
    outputs = TokenStoreOutput(values={'project': 'my_project', 'user': 'kieran'})
    assert outputs.resolve('<project>_<user>') == 'my_project_kieran'


def test_value_tokens_hidden_without_values() -> None:
    outputs = TokenStoreOutput()
    assert not set(outputs.tokens) & TokenStoreOutput.VALUE_PATTERNS
    assert outputs.resolve('<project>') == '<project>'


def test_only_passed_value_tokens_offered() -> None:
    outputs = TokenStoreOutput(values={'shot name': 'sh010'})
    assert 'Shot Name' in outputs.name_token_pairs
    assert 'Segment Name' not in outputs.name_token_pairs


def test_value_tokens_patterns() -> None:
    values = dict.fromkeys(TokenStoreOutput.VALUE_PATTERNS, '')
    outputs = TokenStoreOutput(values=values)
    assert outputs.name_token_pairs['Colour Space'] == '<colour space>'
    assert outputs.name_token_pairs['Segment Name'] == '<segment name>'
    assert outputs.name_token_pairs['Sequence Name'] == '<name>'
    assert outputs.name_token_pairs['Shot Name'] == '<shot name>'


def test_empty_value_resolves_empty() -> None:
    outputs = TokenStoreOutput(values={'shot name': ''})
    assert outputs.resolve('<shot name>_v1') == '_v1'


def test_unknown_value_pattern_raises() -> None:
    with pytest.raises(ValueError, match='shot'):
        TokenStoreOutput(values={'shot': 'sh010'})


def test_date_pattern_in_values_raises() -> None:
    with pytest.raises(ValueError, match='DD'):
        TokenStoreOutput(values={'DD': '01'})


def test_exclude_value_token_without_values() -> None:
    outputs = TokenStoreOutput(exclude=['shot name'])
    assert 'Shot Name' not in outputs.name_token_pairs


def test_exclude_drops_passed_value_token() -> None:
    outputs = TokenStoreOutput(values={'user': 'kieran'}, exclude=['user'])
    assert outputs.resolve('<user>') == '<user>'


def test_values_are_copied() -> None:
    values = {'project': 'my_project'}
    outputs = TokenStoreOutput(values=values)
    values['project'] = 'changed'
    assert outputs.resolve('<project>') == 'my_project'


def test_fixed_now() -> None:
    now = dt.datetime(2026, 1, 2, 3, 4)
    outputs = TokenStoreOutput(now=now)
    assert outputs.resolve('<YYYY>-<MM>-<DD> <HH>:<mm>') == '2026-01-02 03:04'
    assert outputs.resolve('<YYYY>-<MM>-<DD> <HH>:<mm>') == '2026-01-02 03:04'


def _path_input(path: str = 'x') -> TokenStoreInput:
    return TokenStoreInput(path, include=['root', 'path'])


def test_no_path_tokens_without_input_store() -> None:
    outputs = TokenStoreOutput()
    assert 'path' not in outputs.tokens
    assert 'root' not in outputs.tokens


def test_no_path_tokens_with_default_input_store() -> None:
    outputs = TokenStoreOutput(TokenStoreInput('x'))
    assert 'path' not in outputs.tokens
    assert 'root' not in outputs.tokens


def test_path_tokens_offered_when_input_has_them() -> None:
    outputs = TokenStoreOutput(_path_input())
    assert outputs.name_token_pairs['Path'] == '<path>'
    assert outputs.name_token_pairs['Root'] == '<root>'


def test_path_tokens_include_and_exclude_do_not_raise() -> None:
    assert TokenStoreOutput(include=['path']).tokens == {}
    assert TokenStoreOutput(exclude=['root']).tokens
    outputs = TokenStoreOutput(_path_input(), exclude=['root'])
    assert 'path' in outputs.tokens
    assert 'root' not in outputs.tokens


def test_resolve_path_token() -> None:
    inputs = _path_input('J:\\dir\\file')
    inputs.apply_path('J:\\{path}')
    outputs = TokenStoreOutput(inputs)
    assert outputs.resolve('/mnt/<path>') == '/mnt/dir\\file'


def test_resolve_path_without_match_is_empty() -> None:
    inputs = _path_input('/other/file')
    inputs.apply_path('J:\\{path}')
    outputs = TokenStoreOutput(inputs)
    assert outputs.resolve('/mnt/<path>') == '/mnt/'


def test_resolve_reads_path_live() -> None:
    inputs = _path_input('J:\\one')
    inputs.apply_path('J:\\{path}')
    outputs = TokenStoreOutput(inputs)
    assert outputs.resolve('<path>') == 'one'
    inputs.path = 'J:\\two'
    inputs.apply_path('J:\\{path}')
    assert outputs.resolve('<path>') == 'two'


def test_index_resolves_by_position() -> None:
    names = [
        TokenStoreOutput(index=index).resolve('shot_<index###@10+10>')
        for index in range(3)]
    assert names == ['shot_010', 'shot_020', 'shot_030']


def test_index_same_on_every_resolve() -> None:
    outputs = TokenStoreOutput(index=1)
    assert outputs.resolve('<index>') == '2'
    assert outputs.resolve('<index>') == '2'


def test_index_offered_as_custom_index() -> None:
    outputs = TokenStoreOutput(index=0)
    assert outputs.name_token_pairs['Custom Index'] == '<index>'


def test_index_hidden_without_index() -> None:
    outputs = TokenStoreOutput()
    assert 'Custom Index' not in outputs.name_token_pairs
    assert outputs.resolve('<index>') == '<index>'


def test_index_include_and_exclude() -> None:
    assert list(TokenStoreOutput(index=0, include=['index']).tokens) == [
        'index']
    assert 'index' not in TokenStoreOutput(index=0, exclude=['index']).tokens
    assert TokenStoreOutput(include=['index']).tokens == {}


def test_negative_index_raises() -> None:
    with pytest.raises(ValueError, match='Index'):
        TokenStoreOutput(index=-1)
