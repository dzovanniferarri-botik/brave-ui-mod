#!/usr/bin/env python3
"""Apply a conservative visual refresh to Brave's tab-group surfaces.

Targets are pinned to the verified 1.97.56 resource IDs so a changed APK
layout fails loudly instead of silently patching an unrelated view.
"""
from pathlib import Path
import sys
import re

root = Path(sys.argv[1] if len(sys.argv) > 1 else "decoded")
layout = root / "res/layout"
row = layout / "APKTOOL_RENAMED_0x7f0e04a7.xml"
group_list = layout / "APKTOOL_RENAMED_0x7f0e04a4.xml"
toolbar_layouts = [
    layout / "APKTOOL_RENAMED_0x7f0e00f0.xml",
    layout / "APKTOOL_RENAMED_0x7f0e01d9.xml",
]
for path in [row, group_list, *toolbar_layouts]:
    if not path.is_file():
        raise SystemExit(f"Expected Brave 1.97.56 layout not found: {path}")

def add_attrs(path: Path, tag_prefix: str, attrs: dict[str, str], marker: str):
    data = path.read_text(encoding="utf-8")
    if marker in data:
        raise SystemExit(f"Already patched: {path}")
    root_match = re.search(r'<([A-Za-z0-9_.:]+)(?=\s|>)', data)
    if not root_match:
        raise SystemExit(f"Malformed XML layout: {path}")
    pos = data.find(">", root_match.start())
    if pos < 0:
        raise SystemExit(f"Malformed XML layout: {path}")
    tag = data[root_match.start():pos + 1]
    for key, value in attrs.items():
        attr = f"{tag_prefix}:{key}"
        pattern = re.compile(r"(" + re.escape(attr) + r"=\")[^\"]*(\")")
        if pattern.search(tag):
            tag = pattern.sub(lambda m: m.group(1) + value + m.group(2), tag, count=1)
        else:
            tag = tag[:-1] + f' {attr}="{value}">'
    data = data[:root_match.start()] + tag + data[pos + 1:]
    path.write_text(data, encoding="utf-8")

# A group row becomes a separated, rounded card with comfortable touch spacing.
add_attrs(row, "n0", {
    "background": "@drawable/brave_mod_tab_group_card",
    "paddingStart": "14.0dp",
    "paddingEnd": "14.0dp",
    "paddingTop": "12.0dp",
    "paddingBottom": "12.0dp",
    "layout_marginStart": "10.0dp",
    "layout_marginEnd": "10.0dp",
    "layout_marginTop": "4.0dp",
    "layout_marginBottom": "8.0dp",
    "minHeight": "76.0dp",
}, 'brave_mod_tab_group_card')

# The group list has its own surface; RecyclerView children can breathe at edges.
add_attrs(group_list, "n0", {
    "background": "@drawable/brave_mod_tab_group_list",
}, 'brave_mod_tab_group_list')
data = group_list.read_text(encoding="utf-8")
needle = '<androidx.recyclerview.widget.RecyclerView '
if needle not in data:
    raise SystemExit("RecyclerView node not found in TabGroupListView layout")
data = data.replace(needle, needle + 'n0:background="@drawable/brave_mod_tab_group_list" n0:clipToOutline="true" n0:clipToPadding="true" n0:paddingStart="12.0dp" n0:paddingEnd="12.0dp" n0:paddingTop="14.0dp" n0:paddingBottom="112.0dp" n0:layout_marginStart="12.0dp" n0:layout_marginEnd="12.0dp" n0:layout_marginTop="10.0dp" n0:layout_marginBottom="10.0dp" ', 1)
group_list.write_text(data, encoding="utf-8")

# Float the tab-group strip away from the address-bar edge and clip it to rounded corners.
for path in toolbar_layouts:
    add_attrs(path, "n0", {
        "background": "@drawable/brave_mod_tab_group_toolbar",
        "clipToOutline": "true",
        "layout_marginStart": "8.0dp",
        "layout_marginEnd": "8.0dp",
        "layout_marginTop": "4.0dp",
        "layout_marginBottom": "76.0dp",
        "elevation": "0.0dp",
    }, 'brave_mod_tab_group_toolbar')

# Day and night variants are selected automatically by Android.
drawable = root / "res/drawable"
night = root / "res/drawable-night"
drawable.mkdir(parents=True, exist_ok=True)
night.mkdir(parents=True, exist_ok=True)

(drawable / "brave_mod_tab_group_card.xml").write_text('''<?xml version="1.0" encoding="utf-8"?>
<ripple xmlns:android="http://schemas.android.com/apk/res/android" android:color="#223D5268">
    <item>
        <shape android:shape="rectangle">
            <solid android:color="#FFFFFFFF" />
            <corners android:radius="18dp" />
            <stroke android:width="1dp" android:color="#1A52677A" />
        </shape>
    </item>
</ripple>
''', encoding="utf-8")
(night / "brave_mod_tab_group_card.xml").write_text('''<?xml version="1.0" encoding="utf-8"?>
<ripple xmlns:android="http://schemas.android.com/apk/res/android" android:color="#334F657A">
    <item>
        <shape android:shape="rectangle">
            <solid android:color="#FF202830" />
            <corners android:radius="18dp" />
            <stroke android:width="1dp" android:color="#334E6170" />
        </shape>
    </item>
</ripple>
''', encoding="utf-8")
(drawable / "brave_mod_tab_group_list.xml").write_text('''<?xml version="1.0" encoding="utf-8"?>
<shape xmlns:android="http://schemas.android.com/apk/res/android" android:shape="rectangle">
    <solid android:color="#FFE7ECF1" />
    <corners android:radius="28dp" />
    <stroke android:width="1dp" android:color="#2452677A" />
</shape>
''', encoding="utf-8")
(night / "brave_mod_tab_group_list.xml").write_text('''<?xml version="1.0" encoding="utf-8"?>
<shape xmlns:android="http://schemas.android.com/apk/res/android" android:shape="rectangle">
    <solid android:color="#FF1B242D" />
    <corners android:radius="28dp" />
    <stroke android:width="1dp" android:color="#334E6170" />
</shape>
''', encoding="utf-8")
(drawable / "brave_mod_tab_group_toolbar.xml").write_text('''<?xml version="1.0" encoding="utf-8"?>
<shape xmlns:android="http://schemas.android.com/apk/res/android" android:shape="rectangle">
    <solid android:color="#CCFFFFFF" />
    <corners android:radius="18dp" />
</shape>
''', encoding="utf-8")
(night / "brave_mod_tab_group_toolbar.xml").write_text('''<?xml version="1.0" encoding="utf-8"?>
<shape xmlns:android="http://schemas.android.com/apk/res/android" android:shape="rectangle">
    <solid android:color="#CC1B242D" />
    <corners android:radius="18dp" />
</shape>
''', encoding="utf-8")

print("Patched TabGroupRowView, TabGroupListView, and both TabGroupUiToolbarView layouts.")
