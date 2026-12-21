#!/usr/bin/env python3
"""Collect concrete Brave 1.97.56 layouts for the all-tabs (tab switcher) screen."""
from pathlib import Path
import shutil
import sys

root = Path(sys.argv[1] if len(sys.argv) > 1 else "decoded")
out = Path(sys.argv[2] if len(sys.argv) > 2 else "report/tab-switcher-targets")
out.mkdir(parents=True, exist_ok=True)

needles = (
    "TabGridView",
    "TabListRecyclerView",
    "tab_list_recycler_view",
    "tab_list_container",
    "tab_switcher_view_holder",
    "tab_switcher_module_container",
    "bottom_toolbar_tab_switcher",
    "tab_switcher_button",
)
found = []
for folder in (root / "res/layout", root / "res/layout-land", root / "res/layout-sw600dp"):
    if not folder.exists():
        continue
    for src in folder.glob("*.xml"):
        data = src.read_text(encoding="utf-8", errors="replace")
        if any(token in data for token in needles):
            dst = out / folder.name / src.name
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)
            found.append((src, data))

if not found:
    raise SystemExit("No all-tabs layout candidates found; refusing to build a speculative patch")

# Also preserve the resource name map and IDs needed to resolve layout references.
for rel in ("res/values/public.xml", "res/values/ids.xml"):
    src = root / rel
    if src.is_file():
        shutil.copy2(src, out / src.name)

with (out / "layout-index.txt").open("w", encoding="utf-8") as f:
    for src, data in found:
        f.write(f"===== {src} =====\n")
        for i, line in enumerate(data.splitlines(), 1):
            if any(token in line for token in needles):
                f.write(f"{i}: {line.strip()}\n")

print(f"Collected {len(found)} candidate layouts for the all-tabs screen.")
