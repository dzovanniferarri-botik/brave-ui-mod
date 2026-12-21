#!/usr/bin/env python3
"""Polish Brave 1.97.56 all-tabs grid and floating bottom switcher bar."""
from pathlib import Path
import re
import sys

root = Path(sys.argv[1] if len(sys.argv) > 1 else "decoded")
layout = root / "res/layout"
bar = layout / "APKTOOL_RENAMED_0x7f0e00f4.xml"
menu = layout / "APKTOOL_RENAMED_0x7f0e00f3.xml"
grid = layout / "APKTOOL_RENAMED_0x7f0e04af.xml"
card = layout / "APKTOOL_RENAMED_0x7f0e049a.xml"
item = layout / "APKTOOL_RENAMED_0x7f0e0499.xml"
for p in (bar, menu, grid, card, item):
    if not p.is_file():
        raise SystemExit(f"Required all-tabs layout missing: {p}")

def update_tag(path, tag_start, attrs):
    data = path.read_text(encoding="utf-8")
    start = data.find(tag_start)
    if start < 0:
        raise SystemExit(f"Tag not found in {path}: {tag_start}")
    end = data.find(">", start)
    if end < 0:
        raise SystemExit(f"Malformed XML in {path}")
    tag = data[start:end + 1]
    for key, value in attrs.items():
        pattern = re.compile(r'(' + re.escape(key) + r'=")[^"]*(")')
        if pattern.search(tag):
            tag = pattern.sub(lambda m: m.group(1) + value + m.group(2), tag, count=1)
        else:
            if tag.endswith("/>"):
                tag = tag[:-2] + f' {key}="{value}" />'
            else:
                tag = tag[:-1] + f' {key}="{value}">'
    path.write_text(data[:start] + tag + data[end + 1:], encoding="utf-8")

# A translucent floating capsule, inset from the screen edges and lifted above
# the navigation gesture area. The runtime keeps the original toolbar height.
update_tag(bar, '<FrameLayout n0:id="@id/bottom_toolbar_buttons"', {
    "n0:background": "@drawable/brave_mod_switcher_bar",
    "n0:clipToOutline": "true",
    "n0:layout_marginStart": "12.0dp",
    "n0:layout_marginEnd": "12.0dp",
    "n0:layout_marginTop": "5.0dp",
    "n0:layout_marginBottom": "0.0dp",
    "n0:elevation": "8.0dp",
})
# Space the actual child controls evenly without changing their click targets.
update_tag(bar, '<LinearLayout n0:orientation="horizontal"', {
    "n0:gravity": "center_vertical",
    "n0:paddingStart": "10.0dp",
    "n0:paddingEnd": "10.0dp",
    "n0:divider": "@drawable/brave_mod_switcher_spacing",
    "n0:showDividers": "middle",
})
# Give the new-tab action a distinct touch capsule.
update_tag(bar, '<Button n0:layout_gravity="start|center"', {
    "n0:background": "@drawable/brave_mod_switcher_action",
    "n0:minWidth": "48.0dp",
    "n0:minHeight": "48.0dp",
    "n0:layout_width": "48.0dp",
    "n0:layout_height": "48.0dp",
    "n0:layout_margin": "3.0dp",
})
# The menu action gets the same visual language as the new-tab action.
update_tag(menu, '<org.chromium.chrome.browser.toolbar.menu_button.MenuButton', {
    "n0:background": "@drawable/brave_mod_switcher_action",
    "n0:padding": "4.0dp",
    "n0:layout_margin": "3.0dp",
})
# Give the grid content real breathing room; clipToPadding remains false so
# card shadows are not cut off at the RecyclerView boundary.
update_tag(grid, '<org.chromium.chrome.browser.tasks.tab_management.TabListRecyclerView', {
    "n0:paddingStart": "12.0dp",
    "n0:paddingEnd": "12.0dp",
    "n0:paddingTop": "12.0dp",
    "n0:paddingBottom": "20.0dp",
    "n0:clipToPadding": "false",
})
# Each TabGridView is one RecyclerView grid item. Margins here create real
# gutters between cards; padding only on the RecyclerView does not separate cells.
update_tag(item, '<org.chromium.chrome.browser.tasks.tab_management.TabGridView', {
    "n0:layout_marginStart": "6.0dp",
    "n0:layout_marginEnd": "6.0dp",
    "n0:layout_marginTop": "8.0dp",
    "n0:layout_marginBottom": "8.0dp",
})
# Keep each card's rounded content/shadow within its own padded grid cell.
update_tag(card, '<androidx.constraintlayout.widget.ConstraintLayout', {
    "n1:clipToPadding": "false",
    "n1:clipChildren": "false",
})

day = root / "res/drawable"
night = root / "res/drawable-night"
day.mkdir(parents=True, exist_ok=True)
night.mkdir(parents=True, exist_ok=True)
(day / "brave_mod_switcher_bar.xml").write_text('''<?xml version="1.0" encoding="utf-8"?>
<layer-list xmlns:android="http://schemas.android.com/apk/res/android">
    <item>
        <shape android:shape="rectangle">
            <solid android:color="#D9FFFFFF" />
            <corners android:radius="34dp" />
            <stroke android:width="1dp" android:color="#66FFFFFF" />
        </shape>
    </item>
</layer-list>
''', encoding="utf-8")
(night / "brave_mod_switcher_bar.xml").write_text('''<?xml version="1.0" encoding="utf-8"?>
<shape xmlns:android="http://schemas.android.com/apk/res/android" android:shape="rectangle">
    <solid android:color="#D9222B35" />
    <corners android:radius="34dp" />
    <stroke android:width="1dp" android:color="#557F929F" />
</shape>
''', encoding="utf-8")
(day / "brave_mod_switcher_action.xml").write_text('''<?xml version="1.0" encoding="utf-8"?>
<ripple xmlns:android="http://schemas.android.com/apk/res/android" android:color="#22445B70">
    <item>
        <shape android:shape="rectangle">
            <solid android:color="#66FFFFFF" />
            <corners android:radius="24dp" />
            <stroke android:width="1dp" android:color="#33FFFFFF" />
        </shape>
    </item>
</ripple>
''', encoding="utf-8")
(night / "brave_mod_switcher_action.xml").write_text('''<?xml version="1.0" encoding="utf-8"?>
<ripple xmlns:android="http://schemas.android.com/apk/res/android" android:color="#335B7182">
    <item>
        <shape android:shape="rectangle">
            <solid android:color="#553B4650" />
            <corners android:radius="24dp" />
            <stroke android:width="1dp" android:color="#447F929F" />
        </shape>
    </item>
</ripple>
''', encoding="utf-8")
(day / "brave_mod_switcher_spacing.xml").write_text('''<?xml version="1.0" encoding="utf-8"?>
<shape xmlns:android="http://schemas.android.com/apk/res/android" android:shape="rectangle">
    <size android:width="7dp" android:height="1dp" />
    <solid android:color="#00000000" />
</shape>
''', encoding="utf-8")
(night / "brave_mod_switcher_spacing.xml").write_text('''<?xml version="1.0" encoding="utf-8"?>
<shape xmlns:android="http://schemas.android.com/apk/res/android" android:shape="rectangle">
    <size android:width="7dp" android:height="1dp" />
    <solid android:color="#00000000" />
</shape>
''', encoding="utf-8")
print("Patched all-tabs grid spacing and floating translucent bottom switcher capsule.")
