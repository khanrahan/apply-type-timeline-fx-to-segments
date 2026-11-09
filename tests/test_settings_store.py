"""Tests for XML preset persistence."""

import xml.etree.ElementTree as Etree
from pathlib import Path

from apply_type_timeline_fx_to_segments_preset import (
    PresetApplyTypeTimelineFxToSegments,
)
from apply_type_timeline_fx_to_segments_settings_store import SettingsStore

TITLE = 'Apply Type TimelineFX to Segments'

LEGACY_XML = (
    '<settings><script_name>Apply Type TimelineFX to Segments'
    '<version>1.1.0<presets>'
    '<preset name="TEST" path="/some/setups"'
    ' pattern="type/flame/&lt;name&gt;.type_node" find="TEST" />'
    '</presets></version></script_name></settings>'
)


def _store(path: Path, version: str = '2.0.0') -> SettingsStore:
    return SettingsStore(
        path, TITLE, version, PresetApplyTypeTimelineFxToSegments)


def _test_preset() -> PresetApplyTypeTimelineFxToSegments:
    return PresetApplyTypeTimelineFxToSegments(
        name='TEST',
        path='/some/setups',
        pattern='type/flame/<name>.type_node',
        find='TEST',
    )


def test_missing_file_starts_empty(tmp_path: Path) -> None:
    store = _store(tmp_path / 'settings.xml')
    assert store.preset_names == []
    assert store.presets == {}


def test_add_save_reload_roundtrip(tmp_path: Path) -> None:
    path = tmp_path / 'settings.xml'
    store = _store(path)
    store.add_preset(_test_preset())
    store.save()

    assert _store(path).presets['TEST'] == _test_preset()


def test_overwrite_and_delete_preset(tmp_path: Path) -> None:
    path = tmp_path / 'settings.xml'
    store = _store(path)
    store.add_preset(_test_preset())
    store.overwrite_preset(PresetApplyTypeTimelineFxToSegments(
        name='TEST', path='/other', pattern='<name>', find=''))
    store.save()
    preset = _store(path).presets['TEST']
    assert preset.path == '/other'
    assert preset.pattern == '<name>'
    assert preset.find == ''

    store.delete_preset(name='TEST')
    assert store.preset_names == []


def test_sort_presets(tmp_path: Path) -> None:
    store = _store(tmp_path / 'settings.xml')
    store.add_preset(PresetApplyTypeTimelineFxToSegments(name='b'))
    store.add_preset(PresetApplyTypeTimelineFxToSegments(name='A'))
    store.sort_presets()
    assert store.preset_names == ['A', 'b']


def test_existing_1_1_0_file_loads(tmp_path: Path) -> None:
    path = tmp_path / 'settings.xml'
    path.write_text(LEGACY_XML)
    store = _store(path, '1.1.0')
    assert store.preset_names == ['TEST']
    preset = store.presets['TEST']
    assert preset.path == '/some/setups'
    assert preset.pattern == 'type/flame/<name>.type_node'
    assert preset.find == 'TEST'


def test_1_x_presets_migrate_for_2_0_0(tmp_path: Path) -> None:
    path = tmp_path / 'settings.xml'
    path.write_text(LEGACY_XML)
    store = _store(path, '2.0.0')

    assert store.migrated_from == '1.1.0'
    assert store.preset_names == ['TEST']
    assert store.presets['TEST'] == _test_preset()


def test_1_x_migration_saves_alongside_the_v1_block(tmp_path: Path) -> None:
    path = tmp_path / 'settings.xml'
    path.write_text(LEGACY_XML)
    store = _store(path, '2.0.0')
    store.save()

    script = Etree.parse(path).find('script_name')
    versions = script.findall('version')
    assert [element.text.strip() for element in versions] == ['1.1.0', '2.0.0']
    old = versions[0].find('presets/preset')
    assert old.attrib == {
        'name': 'TEST',
        'path': '/some/setups',
        'pattern': 'type/flame/<name>.type_node',
        'find': 'TEST',
    }

    reloaded = _store(path, '2.0.0')
    assert reloaded.migrated_from is None
    assert reloaded.presets['TEST'] == _test_preset()
