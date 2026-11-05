# TODO

## Script header

- Change `Written By:` to `Written by:` in the `apply_type_timeline_fx_to_segments.py` header. The Logik Portal
  submitter looks for the exact text `Written by: ` when it reads a script's header
  (`logik_portal.py` in `logik-portal`), so it won't find the author here.

## Menu check

- `scope_selection_media_panel` uses `all()`, which is true for an empty selection, so
  the menu item may appear with nothing selected. In `set-in-out-marks`, right-clicking
  empty space in the Media Panel did this. Test it here in Flame. If it happens, change
  the check to `bool(selection) and all(...)`.
