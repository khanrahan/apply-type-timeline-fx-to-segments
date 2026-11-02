# Apply Type TimelineFX to Segments
Plugin for [Autodesk Flame software](http://www.autodesk.com/products/flame).

Find specific segments in selected sequences then apply Type TimelineFX and load Type setups based on a token pattern.  Put simply... its for loading type setups in bulk!

Detailed explanation of this script and how it fits into a complete slate workflow at [this Logik forum post](http://forum.logik.tv/t/another-slate-workflow/9434).

![screenshot](screenshot.png)

## Tokens
- `AM/PM`
- `am/pm`
- `Day`
- `Hour (12hr)`
- `Hour (24hr)`
- `Minute`
- `Month`
- `Project`
- `Segment Name`
- `Sequence Name`
- `Shot Name`
- `User`
- `Year (YY)`
- `Year (YYYY)`

## Compatibility
|Release Version|Flame Version|
|---|---|
|v2.X.X|Flame 2026 and newer|
|v1.X.X|Flame 2026 and newer|

## Installation
Download the latest release from [Github](http://github.com/khanrahan/apply-type-timeline-fx-to-segments/releases).

Extract the zip and copy the `apply-type-timeline-fx-to-segments-#.#.#/` folder to the appropriate location below:

### Flame 2026 and newer
To make available to all users on the workstation, copy the folder to `/opt/Autodesk/shared/python/`

For specific users, copy the folder to the appropriate path below...
|Platform|Path|
|---|---|
|Linux|`/home/<user_name>/flame/python/`|
|Mac|`/Users/<user_name>/Library/Preferences/Autodesk/flame/python/`|

### Last Step
Finally, inside of Flame, go to Flame (fish) menu `->` Python `->` Rescan Python Hooks

### Upgrading from v1.X.X
Presets saved by v1.X.X are copied over the first time v2.X.X is launched. Going back to v1.X.X still finds them, because the v1.X.X presets are left in `~/.config/apply-type-timelinefx-to-segments/apply_type_timeline_fx_to_segments.xml`.

## Menus
- Right-click selected sequences on the Desktop `->` Apply... `->` Type TimelineFX to Segments
- Right-click selected sequences in the Media Panel `->` Apply... `->` Type TimelineFX to Segments

## Acknowledgements
UI Templates courtesy of [pyflame.com](http://www.pyflame.com)
