# Handoff 4 - UI, Menus and Audio

## Status
Done: interface kit (`scripts/ui/kit`), theme, fonts, 140 icons, logo, painted forest backdrop, main menu, weapon store, dinosaur market, save system, settings core
(device detection, language, adaptive resolution, FPS counter).
In progress (M1): HUDs, settings page, pause menu, loading screen, first sound set.
Next (M2): collection, journal, map, unlocking sequence, translation, full audio, rendered weapon and dinosaur pictures, app icon.

## Public API
* `Save`: as in the contract, plus `recovered`, `last_error`. Format and checksum in `scripts/save/save_file.gd`.
* `Settings`: as in the contract. New keys: `graphics/adaptive_resolution`.
* `UiState`: small things the interface remembers (`last_mode`, seen items); saved as section `ui`.
* `UiScreenHost.open(id, args)`: pages `store market collection settings map journal trader missions`.
* `UiModal.ask(node, {title, text, confirm, cancel, icon, danger})` returns `bool`, use with `await`.

## Rebuild assets
* Fonts `tools/ui/build_fonts.py`, logo `tools/ui/build_logo.py` (both need `pip install fonttools brotli` and npm), icons `tools/ui/icons/build_icons.py` (needs `resvg-py`),
  ornaments `tools/ui/build_textures.py`, forest `tools/ui/build_forest_art.py`, theme `godot --headless --path . res://tools/ui/build_theme.tscn`.
* After new pictures: import, `tools/ui/set_import_options.py`, import again.

## Tests
`XDG_DATA_HOME=$(mktemp -d) godot --headless --path . res://tests/ui/run_tests.tscn` runs all cases in `tests/ui/cases`, `-- name` filters.
Scenes for screenshots: `tests/ui/gallery.tscn` (style sheet), `tests/ui/screen_probe.tscn` (any page with a prepared profile).

## Notes for the lead
* The default `ui_accept` and `ui_cancel` actions have no gamepad buttons; `UiInput` adds A, B, LB and RB at runtime.
