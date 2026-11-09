"""Tests for preset defaults and XML conversion."""

from xml.etree.ElementTree import Element

from apply_type_timeline_fx_to_segments_preset import (
    DEFAULT_PATTERN,
    PresetApplyTypeTimelineFxToSegments,
)


def test_defaults() -> None:
    preset = PresetApplyTypeTimelineFxToSegments(name='TEST')
    assert preset.path == ''
    assert preset.pattern == DEFAULT_PATTERN
    assert preset.find == ''


def test_from_element_missing_attributes_use_defaults() -> None:
    preset = PresetApplyTypeTimelineFxToSegments.from_element(
        Element('preset', attrib={'name': 'Legacy'}))
    assert preset.name == 'Legacy'
    assert preset.path == ''
    assert preset.pattern == DEFAULT_PATTERN
    assert preset.find == ''


def test_from_element_reads_attributes() -> None:
    preset = PresetApplyTypeTimelineFxToSegments.from_element(
        Element('preset', attrib={
            'name': 'TEST',
            'path': '/some/setups',
            'pattern': 'type/<name>.type_node',
            'find': 'abc',
        }))
    assert preset.path == '/some/setups'
    assert preset.pattern == 'type/<name>.type_node'
    assert preset.find == 'abc'


def test_to_element_from_element_roundtrip() -> None:
    original = PresetApplyTypeTimelineFxToSegments(
        name='TEST',
        path='/some/setups',
        pattern='type/flame/<name>.type_node',
        find='TEST',
    )
    restored = PresetApplyTypeTimelineFxToSegments.from_element(
        original.to_element())
    assert restored == original


def test_migrate_reads_v1_attributes() -> None:
    preset = PresetApplyTypeTimelineFxToSegments._migrate(
        Element('preset', attrib={
            'name': 'TEST',
            'path': '/some/setups',
            'pattern': '<name>_v<version##>.type_node',
            'find': 'TITLE',
        }), '1.1.0')
    assert preset == PresetApplyTypeTimelineFxToSegments(
        name='TEST',
        path='/some/setups',
        pattern='<name>_v<version##>.type_node',
        find='TITLE',
    )


def test_migrate_missing_attributes_use_defaults() -> None:
    preset = PresetApplyTypeTimelineFxToSegments._migrate(
        Element('preset', attrib={'name': 'Bare'}), '1.1.0')
    assert preset.path == ''
    assert preset.pattern == DEFAULT_PATTERN
    assert preset.find == ''
