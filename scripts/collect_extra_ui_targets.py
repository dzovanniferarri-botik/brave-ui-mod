#!/usr/bin/env python3
"""Collect requested Brave tab-group, bottom-controls and related smali sources."""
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
for p in (layouts_out, drawables_out, smali_out):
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
        data = f.read_text(encoding="utf-8", errors="replace")
        found = [name for name in ids if re.search(r"(?:@\+?id/|\b)"+re.escape(name)+r"\b", data)]
        if found:
            layout_hits[f] = found
if not layout_hits:
    raise SystemExit("No layouts containing requested view IDs were found.")

# Copy target layouts and all included child layouts recursively.
queue = list(layout_hits)
copied_layouts = set()
drawable_refs = set()
string_refs = set()
attr_refs = set()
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
    attr_refs.update(re.findall(r'="?\\?([A-Za-z0-9_]+)"?', data))

# Copy XML and bitmap/vector files referenced as drawables, including nested drawable refs.
drawable_map = {}
for d in drawable_dirs:
    if d.is_dir():
        for f in d.iterdir():
            if f.is_file():
                drawable_map.setdefault(f.stem, f)
copied_drawables = set()
dq = list(drawable_refs)
while dq:
    name = dq.pop()
    src = drawable_map.get(name)
    if not src or src in copied_drawables:
        continue
    copied_drawables.add(src)
    if src.suffix.lower() == ".xml":
        data = src.read_text(encoding="utf-8", errors="replace")
        for ref in re.findall(r'@drawable/([A-Za-z0-9_]+)', data):
            if ref not in drawable_refs:
                drawable_refs.add(ref)
                dq.append(ref)
    shutil.copy2(src, drawables_out / src.name)

# The address-bar background is constructed in ToolbarPhone.m17412o2 as b3b,
# so include its smali implementation and the referenced dimension/color values.
resource_names = {
    "APKTOOL_RENAMED_0x7f05018f",  # TabGroupUiToolbarView theme attribute
    "APKTOOL_RENAMED_0x7f080893",
    "APKTOOL_RENAMED_0x7f08041e",
    "APKTOOL_RENAMED_0x7f08041d",
    "APKTOOL_RENAMED_0x7f070ae7",
}
resource_names.update(string_refs)

# Keep only exact resource definitions needed to resolve theme attr, shape dimensions,
# shape color, referenced strings, and the Russian "1 вкладка" plural.
value_fragments = []
for d in sorted(root.glob("res/values*")):
    if not d.is_dir():
        continue
    for f in d.glob("*.xml"):
        try:
            tree = ET.parse(f)
        except (ET.ParseError, OSError):
            continue
        for node in list(tree.getroot()):
            name = node.attrib.get("name", "")
            text_content = " ".join(node.itertext()).strip()
            is_title = "1 вкладка" in text_content or "1 tab" in text_content
            if name in resource_names or is_title:
                value_fragments.append((d.name, ET.tostring(node, encoding="unicode")))
if value_fragments:
    with (out / "resource-definitions.xml").open("w", encoding="utf-8") as f:
        f.write("<?xml version='1.0' encoding='utf-8'?>\n<resource-definitions>\n")
        for qualifier, fragment in value_fragments:
            f.write(f"  <!-- {qualifier} -->\n  {fragment}\n")
        f.write("</resource-definitions>\n")

# Include resource ID tables for mapping APKTOOL_RENAMED filenames to IDs/names.
for rel in ("res/values/public.xml", "res/values/ids.xml"):
    src = root / rel
    if src.is_file():
        shutil.copy2(src, out / src.name)

# Requested smali plus implementation classes needed to trace dialog/address-bar visuals.
wanted_smali = {
    "Tabs.smali",
    "TabListRecyclerView.smali",
    "ToolbarPhone.smali",
    "TabGridDialogView.smali",
    "TabGroupUiToolbarView.smali",
    "b3b.smali",
}
smali_roots = sorted(root.glob("smali*"))
smali_hits = []
for d in smali_roots:
    if not d.is_dir():
        continue
    for src in d.rglob("*.smali"):
        rel = src.relative_to(d).as_posix()
        if src.name in wanted_smali and (
            src.name != "Tabs.smali" or rel.endswith("bmod/Tabs.smali")
        ):
            smali_hits.append((d.name, src, rel))
for dex, src, rel in smali_hits:
    dest = smali_out / dex / rel
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dest)

with (out / "README.txt").open("w", encoding="utf-8") as f:
    f.write("Brave APK — expanded UI diagnostics\n\n")
    f.write("Requested view IDs and containing layouts:\n")
    for src, found in sorted(layout_hits.items(), key=lambda x: str(x[0])):
        f.write(f"- {src.relative_to(root)}: {', '.join(found)}\n")
    f.write("\nCopied layouts (including included children):\n")
    for src in sorted(copied_layouts, key=str):
        f.write(f"- {src.relative_to(root)}\n")
    f.write("\nDrawable resources referenced by target layouts:\n")
    for src in sorted(copied_drawables, key=str):
        f.write(f"- {src.relative_to(root)}\n")
    f.write("\nAddress-bar background note:\n")
    f.write("- ToolbarPhone.m17412o2 constructs the address-bar background programmatically (class b3b).\n")
    f.write("- resource-definitions.xml contains its referenced dimensions/color and the group-toolbar theme attribute.\n")
    f.write("\nSmali targets:\n")
    for dex, src, rel in smali_hits:
        f.write(f"- {dex}/{rel}\n")
    found_names = {src.name for _, src, _ in smali_hits}
    for missing in sorted(wanted_smali - found_names):
        f.write(f"- NOT FOUND: {missing}\n")

print(f"Layouts: {len(copied_layouts)}; drawable files: {len(copied_drawables)}; smali files: {len(smali_hits)}; value definitions: {len(value_fragments)}")
