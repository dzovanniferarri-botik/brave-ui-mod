#!/usr/bin/env python3
"""Collect the requested Brave tab-group, bottom-controls and smali sources."""
from pathlib import Path
import re
import shutil
import sys
import xml.etree.ElementTree as ET

root = Path(sys.argv[1] if len(sys.argv) > 1 else "decoded")
out = Path(sys.argv[2] if len(sys.argv) > 2 else "report/extra-ui-targets")
layouts_out = out / "layouts"
drawables_out = out / "drawables"
smali_out = out / "smali"
values_out = out / "values"
for p in (layouts_out, drawables_out, smali_out, values_out):
    p.mkdir(parents=True, exist_ok=True)

layout_dirs = sorted(root.glob("res/layout*"))
drawable_dirs = sorted(root.glob("res/drawable*"))
ids = (
    "tab_group_ui_toolbar_view",
    "tab_group_ui_dialog_container",
    "bottom_controls_wrapper",
    "location_bar_background_view",
)
layout_hits = {}
for d in layout_dirs:
    if not d.is_dir():
        continue
    for f in d.glob("*.xml"):
        try:
            data = f.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        found = [name for name in ids if re.search(r"(?:@\\+?id/|\\b)"+re.escape(name)+r"\\b", data)]
        if found:
            layout_hits[f] = found

if not layout_hits:
    raise SystemExit("No layouts containing requested view IDs were found.")

# Copy the target layouts and all their direct/recursive included layouts.
queue = list(layout_hits)
copied_layouts = set()
drawable_refs = set()
string_refs = set()
while queue:
    src = queue.pop()
    if src in copied_layouts or not src.is_file():
        continue
    copied_layouts.add(src)
    data = src.read_text(encoding="utf-8", errors="replace")
    shutil.copy2(src, layouts_out / src.name)
    for ref in re.findall(r'layout="@layout/([^"]+)"', data):
        for d in layout_dirs:
            candidate = d / (ref + ".xml")
            if candidate.is_file():
                queue.append(candidate)
    drawable_refs.update(re.findall(r'(?:(?:android:)?background|src|foreground)="@drawable/([^"]+)"', data))
    string_refs.update(re.findall(r'(?:(?:android:)?text|hint|contentDescription)="@string/([^"]+)"', data))

# The location bar background can be assigned by code; retain drawable XMLs
# referenced by any layout containing the target location-bar view, and recurse.
drawable_map = {}
for d in drawable_dirs:
    if d.is_dir():
        for f in d.glob("*.xml"):
            drawable_map.setdefault(f.stem, f)
copied_drawables = set()
dq = list(drawable_refs)
while dq:
    name = dq.pop()
    src = drawable_map.get(name)
    if not src or src in copied_drawables:
        continue
    copied_drawables.add(src)
    data = src.read_text(encoding="utf-8", errors="replace")
    shutil.copy2(src, drawables_out / src.name)
    for ref in re.findall(r'@drawable/([A-Za-z0-9_]+)', data):
        if ref not in drawable_refs:
            drawable_refs.add(ref)
            dq.append(ref)

# Preserve relevant string resources, including the group-dialog title
# (often rendered as a plural such as "1 tab" rather than a literal layout string).
for d in sorted(root.glob("res/values*")):
    if not d.is_dir():
        continue
    for f in d.glob("*.xml"):
        if f.name not in ("strings.xml", "plurals.xml", "arrays.xml"):
            continue
        data = f.read_text(encoding="utf-8", errors="replace")
        if any(s in data.lower() for s in ("1 вкладка", "1 tab", "tab_group", "tab group")) or any(
            re.search(r'<(?:string|plurals)\\s+name="'+re.escape(ref)+r'"', data) for ref in string_refs
        ):
            shutil.copy2(f, values_out / (d.name + "__" + f.name))

# Collect exact smali targets requested: bmod/Tabs and TabListRecyclerView.
smali_roots = sorted(root.glob("smali*"))
smali_hits = []
for d in smali_roots:
    if not d.is_dir():
        continue
    for f in d.rglob("*.smali"):
        rel = f.relative_to(d).as_posix()
        if rel.endswith("/bmod/Tabs.smali") or rel == "bmod/Tabs.smali" or f.name == "TabListRecyclerView.smali":
            smali_hits.append((d.name, f, rel))
for dex, src, rel in smali_hits:
    dest = smali_out / dex / rel
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dest)

# Also include a compact source index with IDs, drawable dependencies and smali paths.
with (out / "README.txt").open("w", encoding="utf-8") as f:
    f.write("Brave APK — expanded UI diagnostics\\n")
    f.write("Requested view IDs and containing layouts:\\n")
    for src, found in sorted(layout_hits.items(), key=lambda x: str(x[0])):
        f.write(f"- {src.relative_to(root)}: {', '.join(found)}\\n")
    f.write("\\nCopied layouts (including included children):\\n")
    for src in sorted(copied_layouts, key=str):
        f.write(f"- {src.relative_to(root)}\\n")
    f.write("\\nDrawable XML dependencies discovered from target layouts:\\n")
    for src in sorted(copied_drawables, key=str):
        f.write(f"- {src.relative_to(root)}\\n")
    f.write("\\nSmali targets:\\n")
    for dex, src, rel in smali_hits:
        f.write(f"- {dex}/{rel}\\n")
    if not smali_hits:
        f.write("- NOT FOUND in decoded smali trees\\n")

print(f"Layouts: {len(copied_layouts)}; drawable XMLs: {len(copied_drawables)}; smali targets: {len(smali_hits)}")
if not smali_hits:
    print("WARNING: requested smali targets were not both present; see README.txt")
