# tools/ui: PC-style menu layouts

Ported on 28/11/2026 from GeneralsOnline (`community-outpost/genonline-client`, branch `release/2026.11`,
`GenOnline/tools`), GPL-3.0-or-later like this project. Flux changes in the scripts are marked `Flux:`.

| Script | What it does |
|---|---|
| `go_wnd_layouts.py` | Reads the retail `WindowZH.big` and writes cleaned-up copies of its `.wnd` layouts: snapped edges, even rows and insets, centred labels, kit colours. Per-layout overrides come from `wnd_fixes.py`. |
| `wnd_fixes.py` | Hand-set rects, headings and list headers per layout, in 800x600 units. |
| `wnd_yaml.py` | Compiles YAML layout sources into `.wnd`. |
| `wnd_lint.py` | Checks the generated layouts: clickable windows outside their parent, overlaps, names the code looks up that a layout lost. |
| `go_ui_kit.py` | Draws the UI kit texture atlas and its MappedImage INI. Not usable yet: it still draws GeneralsOnline's art and palette. |
| `go_themes.py` | GeneralsOnline's palette and logo INIs. To be replaced by Flux's palette; the logo parts are not used. |
| `pack_go_data.py` | Packs a data folder into a BIG archive. |

## Rules

1. **Generated layouts never go into git.** They are derived from the player's own retail `WindowZH.big`, which
   belongs to EA. The output goes to `build/ui-data/` (ignored) or `$FLUX_UI_OUT`. The goal is the same model as the
   rest of Flux: the player supplies the game files, and the app or a local step makes the layouts from them.
2. **No GeneralsOnline art or branding.** Not copied: `wnd_sources/` (GO's hand-edited copies of retail layouts),
   `art/` (van art), `go_shields.py` (anti-cheat shields), `go_cursor.py` (GO hand cursor), and the GO logos. Flux uses
   placeholder textures of its own until its UI kit is drawn.
3. **The retail archive is read-only input.** Pass it with `--retail <path to WindowZH.big>` or set
   `FLUX_RETAIL_WINDOWZH`. Do not copy it into the repository.

## Open before the first run

- `go_wnd_layouts.py` reads YAML sources from `tools/ui/wnd_yaml/` (GeneralsOnline wrote these: the Options menu and
  shared components; GPL, not EA data). Copy them, or write Flux's own, before generating.
- `go_ui_kit.py` / `go_themes.py`: swap in Flux's palette (`android/app/src/main/res/values/colors.xml`) and draw
  placeholder pieces instead of the GO art.
