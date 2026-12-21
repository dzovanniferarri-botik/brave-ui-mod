#!/usr/bin/env python3
"""Collect the exact all-tabs screen layouts and their included child layouts."""
from pathlib import Path
import re
import shutil
import sys

root = Path(sys.argv[1] if len(sys.argv) > 1 else "decoded")
out = Path(sys.argv[2] if len(sys.argv) > 2 else "report/tab-switcher-targets")
layout_root = root / "res/layout"
dest_root = out / "layout"
dest_root.mkdir(parents=True, exist_ok=True)

# Verified from Brave 1.97.56 resource IDs and tab-switcher view hierarchy.
seeds = {
    "APKTOOL_RENAMED_0x7f0e0499.xml",  # TabGridView item wrapper
    "APKTOOL_RENAMED_0x7f0e04af.xml",  # all-tabs grid RecyclerView
    "APKTOOL_RENAMED_0x7f0e04b8.xml",  # tab switcher view holder
    "APKTOOL_RENAMED_0x7f0e00f4.xml",  # bottom tab-switcher toolbar
}
queue = list(seeds)
copied = {}
while queue:
    name = queue.pop()
    if name in copied:
        continue
    src = layout_root / name
    if not src.is_file():
        continue
    data = src.read_text(encoding="utf-8", errors="replace")
    copied[name] = data
    shutil.copy2(src, dest_root / name)
    # Resolve layout includes and ViewStub targets recursively.
    for ref in re.findall(r'layout="@layout/([^"]+)"', data):
        child = ref + ".xml"
        if child not in copied:
            queue.append(child)

if not copied:
    raise SystemExit("No verified all-tabs layouts found; refusing speculative patch")

for rel in ("res/values/public.xml", "res/values/ids.xml"):
    src = root / rel
    if src.is_file():
        shutil.copy2(src, out / src.name)

with (out / "layout-index.txt").open("w", encoding="utf-8") as f:
    for name, data in sorted(copied.items()):
        f.write(f"===== {name} =====\n")
        for i, line in enumerate(data.splitlines(), 1):
            f.write(f"{i}: {line.strip()}\n")

print(f"Collected {len(copied)} all-tabs layouts including recursively included card/toolbar layouts.")
