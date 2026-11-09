# Apply Type TimelineFX to Segments

Autodesk Flame 2026+ plugin (Python 3.11, PySide6). It finds segments in the
selected sequences, builds a Type setup filepath for each from a token
pattern, and applies Type TimelineFX with that setup. It follows the
continue-folder layout (see `../continue-folder/` and the
`flame-script-refactor` skill).

## Running things

- Tests: `.venv/bin/python -m pytest -q` (`python` is not on PATH).
- Lint: `ruff check .` (ruff is installed globally, not in `.venv`).
- Qt tests: `tests/test_segments_table.py` runs the real controller and
  widgets offscreen with a fake `flame`. The `.venv` has no PySide6, so it
  skips them. Run them with the library's environment:
  `../pyflame-lib-knhn/.venv/bin/python -m pytest -q tests/test_segments_table.py`
- `flame` only imports inside Flame, and everything else under test only
  covers the Flame-free modules. Say what was not run in Flame when a change
  touches the real API calls, such as `load_setup`.

## Segments table

Sorting moves rows, so a table row number is never an index into `_segments`,
`_rows` or the filepath caches. Get it from `_segment_index(row)`, which reads
the index kept on the row's `Segment #` item. Fill cells inside
`table.sorting_paused()`.

## Layout

All modules sit flat in the repo root, prefixed
`apply_type_timeline_fx_to_segments_`, because Flame loads every `.py` file
from one folder.

- `apply_type_timeline_fx_to_segments.py`: entry point and controller
  (`ApplyTypeTimelineFxToSegments`), the Flame menu hooks, and `TITLE` /
  `VERSION_INFO` constants.
- Model, no Qt or Flame: `_preset`, `_segment_row`, plus the settings and
  token stores below. All are tested.
- Token store: `_token`, `_token_store_input`, `_token_store_output` are
  copies of the token-store library (`../token-store/`), with only their
  imports renamed. Their tests are copied from it too. Fix them there first,
  then copy across.
- Settings store: `_settings_store`, `_settings_store_preset` are copies of
  the settings-store library (`../settings-store/`), with only their imports
  renamed. Fix them there first, then copy across.
- Windows: `_window_main`, `_window_save_preset`. They emit Qt signals; the
  controller connects them and pushes data in through properties.
- Widgets: `_pyflame_*` (`PyFlameButton`, `PyFlameTableWidget`,
  `PyFlameWindowMessage`, `PyFlamePushButtonToken`, …) plus
  `_pyflame_button_mixin` and `_pyflame_window_mixin` are copies of the
  pyflame-lib-knhn library (`../pyflame-lib-knhn/`), with only their imports
  renamed (`pyflame_button_mixin` → `_pyflame_button_mixin`,
  `pyflame_window_mixin` → `_pyflame_window_mixin`). Fix them there first,
  then copy across. ruff skips line length and import sorting in the
  copies (`pyproject.toml`), so they stay identical to the libraries even
  where a renamed import runs past 88 characters.
- Library copies come from each library's `master` branch. To check one,
  apply the same import renames to the library file and `diff` it against
  the copy; only an empty diff means it is current.

## Conventions

- Module and class names use the same word order: `<script>_<group>_<thing>`
  → `<Group><Thing>` (`window_main` → `WindowMain`, `token_store_output` →
  `TokenStoreOutput`). Attributes follow suit.
- Style is set in `pyproject.toml`: single quotes, Google docstrings, code
  lines ≤ 88, docstring lines ≤ 79.
- Rename files with `git mv`, never a plain move.

## Leave as is

- The `apply_type_timeline_fx_to_segments.py` module docstring is a fixed
  Flame script header and carries `# noqa: D205, D212, D415`. Don't
  reformat it.
- The version appears in that header, in `VERSION_INFO` and in
  `pyproject.toml`. Bump all three together, along with `Update Date`.
  `tests/test_version.py` checks they match.
- `ApplyTypeTimelineFxToSegments._windows` stays a dict keyed `'parent'`,
  `'main'`, `'save'`, `'progress'`.
- Token patterns, including `<name>` for the sequence name, are what saved
  presets contain. Don't rename them.

## Settings

Presets live in
`~/.config/apply-type-timelinefx-to-segments/apply_type_timeline_fx_to_segments.xml`
under `<script_name>/<version>/<presets>`. `SettingsStore` loads the highest
saved `<version>` with the running major version; other major versions'
blocks stay in the file untouched.

`PresetApplyTypeTimelineFxToSegments` (in `_preset`) subclasses the
library's `Preset` with `path`, `pattern` and `find` fields. An empty saved
`path` stays empty; the controller uses the project setups folder only when
no preset is selected.

v1 saved the same `name`, `path`, `pattern` and `find` attributes under its
own `<version>` block. The first time v2 runs, the library's
`Preset._migrate` hook calls `PresetApplyTypeTimelineFxToSegments._migrate`,
which copies the v1 presets into the v2 block. The v1 block is left
untouched, so going back to v1 still finds its presets.
