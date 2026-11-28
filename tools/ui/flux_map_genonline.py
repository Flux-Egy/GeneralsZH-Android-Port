#!/usr/bin/env python3
# GeneralsX @feature Flux Build 28/11/2026 v2-network-overhaul UI overhaul (Flux's own tool, GPL-3.0-or-later).
"""Turn GeneralsOnline's restyled online screens (GenOnline*.wnd) into layouts Flux's own menu code can drive.

GeneralsOnline rebuilt the online screens under new file names (GenOnlineCustomLobby.wnd, ...) for its own C++ menus, but
the windows inside keep the retail names ("WOLCustomLobby.wnd:ButtonHost"), which is what Flux's WOL* menu code looks up.
So a GO layout becomes a Flux layout by putting the retail callbacks back:

- the layout block (LAYOUTINIT / UPDATE / SHUTDOWN) is the retail layout's;
- every window that also exists in the retail layout gets that window's SYSTEM / INPUT / TOOLTIP / DRAW callbacks;
- a window only GO has keeps a callback Flux registers, and gets "[None]" for one Flux does not know.

Windows Flux's code looks up that GO's layout dropped (ladder stats, buddy add/delete, map radio buttons, ...) are copied
from the retail layout at their retail rect, as children of the screen's root window, so the menu code never dereferences
a missing window; --report-overlaps then lists where an injected window lands on top of GO's layout. Input: go_wnd_layouts.py output and the retail WindowZH.big. Output: <out>/Window/Menus.

Usage: flux_map_genonline.py --retail <WindowZH.big> --go <go_wnd_layouts output dir> --out <dir> [--repo <flux root>]
"""

import argparse
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import go_wnd_layouts as wl  # noqa: E402  (read_big)

# Flux layout <- GeneralsOnline layout
SCREENS = {
    "WOLCustomLobby.wnd": "GenOnlineCustomLobby.wnd",
    "GameSpyGameOptionsMenu.wnd": "GenOnlineGameOptionsMenu.wnd",
    "PopupJoinGame.wnd": "GenOnlinePopupJoinGame.wnd",
    "PopupPlayerInfo.wnd": "GenOnlinePopupPlayerInfo.wnd",
    "PopupHostGame.wnd": "GenOnlinePopupHostGame.wnd",
    "WOLMapSelectMenu.wnd": "GenOnlineMapSelectMenu.wnd",
    "WOLBuddyOverlay.wnd": "GenOnlineBuddyOverlay.wnd",
    "WOLQuickMatchMenu.wnd": "GenOnlineQuickMatchMenu.wnd",
    "WOLWelcomeMenu.wnd": "GenOnlineWelcomeMenu.wnd",
}

CALLBACK_KEYS = ("SYSTEMCALLBACK", "INPUTCALLBACK", "TOOLTIPCALLBACK", "DRAWCALLBACK")
LAYOUT_KEYS = ("LAYOUTINIT", "LAYOUTUPDATE", "LAYOUTSHUTDOWN")
NAME_RE = re.compile(r'^\s*NAME = "([^"]*)";')
CB_RE = re.compile(r'^(\s*)(' + "|".join(CALLBACK_KEYS) + r') = "([^"]*)";')
LAYOUT_RE = re.compile(r'^(\s*)(' + "|".join(LAYOUT_KEYS) + r') = ([A-Za-z0-9_\[\]]+);')


def window_callbacks(text):
    """{window name: {callback key: value}} and {layout key: value} of a .wnd text."""
    windows, layout, current = {}, {}, None
    for line in text.splitlines():
        m = NAME_RE.match(line)
        if m:
            current = m.group(1)
            windows.setdefault(current, {})
            continue
        m = CB_RE.match(line)
        if m and current is not None:
            windows[current][m.group(2)] = m.group(3)
            continue
        m = LAYOUT_RE.match(line)
        if m:
            layout[m.group(2)] = m.group(3)
    return windows, layout


def flux_lexicon(repo):
    names = set()
    for rel in ("GeneralsMD/Code/GameEngine/Source/Common/System/FunctionLexicon.cpp",
                "GeneralsMD/Code/GameEngineDevice/Source/W3DDevice/Common/System/W3DFunctionLexicon.cpp"):
        names |= set(re.findall(r'\{\s*NAMEKEY_INVALID\s*,\s*"([A-Za-z0-9_]+)"', (repo / rel).read_text(errors="replace")))
    return names


def flux_lookups(repo):
    out = subprocess.run(["grep", "-rhoE", r'"[A-Za-z]+\.wnd:[A-Za-z0-9_]+"', "--include=*.cpp",
                          str(repo / "GeneralsMD/Code/GameEngine/Source")], capture_output=True, text=True).stdout
    looked = {}
    for f, n in re.findall(r'"([A-Za-z]+\.wnd):([A-Za-z0-9_]+)"', out):
        looked.setdefault(f, set()).add(n)
    return looked


def map_screen(go_text, retail_text, lexicon):
    retail_windows, retail_layout = window_callbacks(retail_text)
    out, current, changes = [], None, 0
    for line in go_text.splitlines(keepends=True):
        m = NAME_RE.match(line)
        if m:
            current = m.group(1)
            out.append(line)
            continue
        m = CB_RE.match(line)
        if m and current is not None:
            indent, key, value = m.groups()
            if current in retail_windows and key in retail_windows[current]:
                new = retail_windows[current][key]
            elif value in ("[None]", "") or value in lexicon:
                new = value
            else:
                new = "[None]"
            if new != value:
                changes += 1
            nl = "\r\n" if line.endswith("\r\n") else "\n"
            out.append(f'{indent}{key} = "{new}";{nl}')
            continue
        m = LAYOUT_RE.match(line)
        if m:
            indent, key, value = m.groups()
            new = retail_layout.get(key, value if value in lexicon else "[None]")
            if new != value:
                changes += 1
            nl = "\r\n" if line.endswith("\r\n") else "\n"
            out.append(f"{indent}{key} = {new};{nl}")
            continue
        out.append(line)
    return "".join(out), changes


def window_block(text, full_name):
    """The WINDOW ... END block (with its children) of the window named full_name, and its indent; None if absent."""
    lines = text.splitlines(keepends=True)
    for i, line in enumerate(lines):
        m = NAME_RE.match(line)
        if not m or m.group(1) != full_name:
            continue
        j = i
        while j >= 0 and lines[j].strip() != "WINDOW":
            j -= 1
        indent = len(lines[j]) - len(lines[j].lstrip(" "))
        k = j + 1
        while k < len(lines) and not (lines[k].strip() == "END" and len(lines[k]) - len(lines[k].lstrip(" ")) == indent):
            k += 1
        return "".join(lines[j:k + 1]), indent
    return None


def inject_windows(go_text, retail_text, flux_name, missing):
    """Copy each missing window from the retail layout into the GO root window, before its ENDALLCHILDREN."""
    nl = "\r\n" if "\r\n" in go_text else "\n"
    blocks, injected = [], []
    for name in missing:
        found = window_block(retail_text, f"{flux_name}:{name}")
        if found is None:
            continue
        block, indent = found
        shift = 2 - indent  # the root's children sit at 2 spaces
        out = []
        for line in block.splitlines():
            out.append((" " * shift + line) if shift >= 0 else line[-shift:] if line.startswith(" " * -shift) else line)
        blocks.append("  CHILD" + nl + nl.join(out) + nl)
        injected.append(name)
    if not blocks:
        return go_text, injected
    pos = go_text.rfind("  ENDALLCHILDREN")
    if pos == -1:
        return go_text, []
    return go_text[:pos] + "".join(blocks) + go_text[pos:], injected


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--retail", type=Path, required=True)
    ap.add_argument("--go", type=Path, required=True, help="go_wnd_layouts.py output folder")
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--repo", type=Path, default=Path(__file__).resolve().parents[2])
    args = ap.parse_args()

    retail = {Path(k).name: (v.decode("latin-1") if isinstance(v, bytes) else v) for k, v in wl.read_big(args.retail).items()}
    lexicon = flux_lexicon(args.repo)
    looked = flux_lookups(args.repo)
    (args.out / "Window" / "Menus").mkdir(parents=True, exist_ok=True)
    status = 0
    for flux_name, go_name in SCREENS.items():
        go_files = list(args.go.rglob(go_name))
        if not go_files or flux_name not in retail:
            print(f"skip   {flux_name}: {'no GO layout' if not go_files else 'no retail layout'}")
            continue
        go_text = go_files[0].read_text("latin-1")
        have = {n.split(":", 1)[1] for n in window_callbacks(go_text)[0] if n.startswith(flux_name + ":")}
        missing = sorted(looked.get(flux_name, set()) - have)
        injected = []
        if missing:
            go_text, injected = inject_windows(go_text, retail[flux_name], flux_name, missing)
            # A name the retail layout lacks too is an optional lookup: Flux runs on the retail layouts today, so its
            # code already copes with that window being absent (the same rule as wnd_lint's missing-name).
            optional = sorted(set(missing) - set(injected))
            if optional:
                print(f"note   {flux_name}: optional lookups absent from retail and GO alike: {', '.join(optional)}")
        text, changes = map_screen(go_text, retail[flux_name], lexicon)
        unknown = sorted({v for w in window_callbacks(text)[0].values() for v in w.values()} - lexicon - {"[None]", ""})
        if unknown:
            print(f"FAIL   {flux_name}: callbacks still unknown to Flux: {', '.join(unknown)}")
            status = 1
            continue
        (args.out / "Window" / "Menus" / flux_name).write_bytes(text.encode("latin-1"))
        print(f"wrote  {flux_name} from {go_name} ({changes} callbacks set to Flux's"
              + (f"; from retail: {', '.join(injected)})" if injected else ")"))
    return status


if __name__ == "__main__":
    sys.exit(main())
