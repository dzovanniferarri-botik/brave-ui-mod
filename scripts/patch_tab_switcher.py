#!/usr/bin/env python3
"""Polish Brave 1.97.56 all-tabs grid and bottom switcher without changing native sizing."""
from pathlib import Path
import re
import sys

root = Path(sys.argv[1] if len(sys.argv) > 1 else "decoded")
layout = root / "res/layout"
bar = layout / "APKTOOL_RENAMED_0x7f0e00f4.xml"
grid = layout / "APKTOOL_RENAMED_0x7f0e04af.xml"
item = layout / "APKTOOL_RENAMED_0x7f0e0499.xml"
card = layout / "APKTOOL_RENAMED_0x7f0e049a.xml"
for p in (bar, grid, item, card):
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
        pattern = re.compile(r'(' + re.escape(key) + r'=\")[^\"]*(\")')
        if pattern.search(tag):
            tag = pattern.sub(lambda m: m.group(1) + value + m.group(2), tag, count=1)
        else:
            if tag.endswith("/>"):
                tag = tag[:-2] + f' {key}="{value}" />'
            else:
                tag = tag[:-1] + f' {key}="{value}">'
    path.write_text(data[:start] + tag + data[end + 1:], encoding="utf-8")

# Important: do not set the toolbar/button heights or widths. Brave calculates
# the bottom toolbar's native height at runtime; forcing 48dp squashes it.
update_tag(bar, '<FrameLayout n0:id="@id/bottom_toolbar_buttons"', {
    "n0:background": "@drawable/brave_mod_switcher_bar",
    "n0:clipToOutline": "true",
    "n0:layout_marginStart": "12.0dp",
    "n0:layout_marginEnd": "12.0dp",
    "n0:layout_marginBottom": "0.0dp",
    "n0:elevation": "8.0dp",
})
# Keep native child sizing and alignment; only add comfortable horizontal inset.
update_tag(bar, '<LinearLayout n0:orientation="horizontal"', {
    "n0:paddingStart": "12.0dp",
    "n0:paddingEnd": "12.0dp",
})

# Give the all-tabs RecyclerView enough outer breathing room for card gutters.
update_tag(grid, '<org.chromium.chrome.browser.tasks.tab_management.TabListRecyclerView', {
    "n0:paddingStart": "12.0dp",
    "n0:paddingEnd": "12.0dp",
    "n0:paddingTop": "14.0dp",
    "n0:paddingBottom": "24.0dp",
    "n0:clipToPadding": "false",
})
# Real gutters belong on each RecyclerView item, not just on the grid itself.
update_tag(item, '<org.chromium.chrome.browser.tasks.tab_management.TabGridView', {
    "n0:layout_marginStart": "7.0dp",
    "n0:layout_marginEnd": "7.0dp",
    "n0:layout_marginTop": "8.0dp",
    "n0:layout_marginBottom": "8.0dp",
})
# Style the actual card surfaces (card_view/card_wrapper) inside the merged card.
update_tag(card, '<View n1:id="@id/card_wrapper"', {
    "n1:background": "@drawable/brave_mod_tab_card",
    "n1:clipToOutline": "true",
})
update_tag(card, '<View n1:layout_gravity="center_vertical" n1:id="@id/card_view"', {
    "n1:background": "@drawable/brave_mod_tab_card",
    "n1:clipToOutline": "true",
})

day = root / "res/drawable"
night = root / "res/drawable-night"
day.mkdir(parents=True, exist_ok=True)
night.mkdir(parents=True, exist_ok=True)
(day / "brave_mod_switcher_bar.xml").write_text('''<?xml version="1.0" encoding="utf-8"?>
<shape xmlns:android="http://schemas.android.com/apk/res/android" android:shape="rectangle">
    <solid android:color="#D9FFFFFF" />
    <corners android:radius="30dp" />
    <stroke android:width="1dp" android:color="#66FFFFFF" />
</shape>
''', encoding="utf-8")
(night / "brave_mod_switcher_bar.xml").write_text('''<?xml version="1.0" encoding="utf-8"?>
<shape xmlns:android="http://schemas.android.com/apk/res/android" android:shape="rectangle">
    <solid android:color="#D9222B35" />
    <corners android:radius="30dp" />
    <stroke android:width="1dp" android:color="#667F929F" />
</shape>
''', encoding="utf-8")
(day / "brave_mod_tab_card.xml").write_text('''<?xml version="1.0" encoding="utf-8"?>
<ripple xmlns:android="http://schemas.android.com/apk/res/android" android:color="#223D5268">
    <item>
        <shape android:shape="rectangle">
            <solid android:color="#FFF9FBFD" />
            <corners android:radius="18dp" />
            <stroke android:width="1dp" android:color="#3352677A" />
        </shape>
    </item>
</ripple>
''', encoding="utf-8")
(night / "brave_mod_tab_card.xml").write_text('''<?xml version="1.0" encoding="utf-8"?>
<ripple xmlns:android="http://schemas.android.com/apk/res/android" android:color="#334F657A">
    <item>
        <shape android:shape="rectangle">
            <solid android:color="#FF27323D" />
            <corners android:radius="18dp" />
            <stroke android:width="1dp" android:color="#557F929F" />
        </shape>
    </item>
</ripple>
''', encoding="utf-8")
print("Patched actual all-tabs card surfaces and grid gutters; preserved native bottom toolbar sizing.")
