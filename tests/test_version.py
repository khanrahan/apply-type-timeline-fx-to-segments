"""Tests that the script version matches the version in pyproject.toml."""

import ast
import re
import tomllib
from pathlib import Path

ROOT = Path(__file__).parent.parent
SCRIPT = ROOT / 'apply_type_timeline_fx_to_segments.py'


def _pyproject_version() -> str:
    with (ROOT / 'pyproject.toml').open('rb') as file:
        return tomllib.load(file)['project']['version']


def _script_tree() -> ast.Module:
    return ast.parse(SCRIPT.read_text())


def _header_field(field: str) -> str:
    docstring = ast.get_docstring(_script_tree()) or ''
    match = re.search(rf'^{field}: *(\S+)$', docstring, re.MULTILINE)
    assert match, f'{SCRIPT.name} has no {field} line'
    return match.group(1)


def _version_info() -> tuple[int, ...]:
    # apply_type_timeline_fx_to_segments.py imports flame, so read
    # VERSION_INFO without importing it.
    for node in _script_tree().body:
        if (
            isinstance(node, ast.Assign)
            and isinstance(node.targets[0], ast.Name)
            and node.targets[0].id == 'VERSION_INFO'
        ):
            return ast.literal_eval(node.value)
    raise AssertionError(f'{SCRIPT.name} has no VERSION_INFO')


def test_header_version_matches_pyproject() -> None:
    assert _header_field('Script Version') == _pyproject_version()


def test_version_info_matches_pyproject() -> None:
    assert '.'.join(map(str, _version_info())) == _pyproject_version()
