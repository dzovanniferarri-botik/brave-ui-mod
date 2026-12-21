#!/usr/bin/env python3
"""Apply the shared group-dialog panel layout to the decoded Brave APK."""
from pathlib import Path

ROOT = Path("work/dec/res/layout")

def replace_once(path: Path, old: str, new: str) -> None:
    if not path.is_file():
        raise SystemExit(f"Required layout is missing: {path}")
    data = path.read_text(encoding="utf-8")
    count = data.count(old)
    if count != 1:
        raise SystemExit(f"{path}: expected one target occurrence, found {count}: {old[:120]}")
    path.write_text(data.replace(old, new, 1), encoding="utf-8")

# One parent owns the only background for the complete group dialog:
# toolbar at the top + RecyclerView immediately below it.
dialog = ROOT / "APKTOOL_RENAMED_0x7f0e049b.xml"
dialog_data = dialog.read_text(encoding="utf-8")
if 'n0:background="@drawable/bmod_group_bar_bg"' in dialog_data:
    replace_once(
        dialog,
        'n0:background="@drawable/bmod_group_bar_bg" n0:layout_width="match_parent" n0:layout_height="match_parent" n0:contentDescription="@string/APKTOOL_RENAMED_0x7f1402b7"',
        'n0:background="@drawable/APKTOOL_RENAMED_0x7f090986" n0:layout_width="match_parent" n0:layout_height="match_parent" n0:contentDescription="@string/APKTOOL_RENAMED_0x7f1402b7"',
    )
elif 'n0:background="@drawable/APKTOOL_RENAMED_0x7f090986"' not in dialog_data:
    raise SystemExit("Expanded group dialog has no known visible parent background")


# Toolbar must not draw a second, separate background over the shared panel.
for name in ("APKTOOL_RENAMED_0x7f0e049c.xml", "APKTOOL_RENAMED_0x7f0e049d.xml"):
    replace_once(
        ROOT / name,
        'n0:background="@drawable/APKTOOL_RENAMED_0x7f090986"',
        'n0:background="@android:color/transparent"',
    )

# The activity-level group overlay is full-screen. Keep it transparent so
# only the bounded group dialog panel covers the underlying tab switcher.
for name in ("APKTOOL_RENAMED_0x7f0e02da.xml", "APKTOOL_RENAMED_0x7f0e02db.xml"):
    path = ROOT / name
    data = path.read_text(encoding="utf-8")
    old = ' n1:background="?APKTOOL_RENAMED_0x7f05018f" n1:clickable="true"'
    if data.count(old) != 1:
        raise SystemExit(f"{path}: expected one full-screen overlay background, found {data.count(old)}")
    path.write_text(data.replace(old, ' n1:clickable="true"', 1), encoding="utf-8")

# Structural guards: toolbar precedes the grid; grid is laid out below it.
check = dialog.read_text(encoding="utf-8")
toolbar = 'n0:id="@id/tab_grid_dialog_toolbar_container"'
grid = 'n0:id="@id/tab_grid_dialog_recycler_view_container"'
if check.index(toolbar) >= check.index(grid) or 'n0:layout_below="@id/tab_grid_dialog_toolbar_container"' not in check:
    raise SystemExit("Group grid is not positioned below its toolbar")

# The tab-grid coordinator already selects two columns on phone-sized screens.
grid_logic = Path("work/dec/smali_classes6/avj.smali")
if not grid_logic.is_file():
    raise SystemExit(f"Grid span-count implementation is missing: {grid_logic}")
logic = grid_logic.read_text(encoding="utf-8")
method = logic.split(".method public final M(Landroidx/recyclerview/widget/GridLayoutManager;I)Z", 1)
if len(method) != 2 or "const/4 v3, 0x2" not in method[1].split(".end method", 1)[0]:
    raise SystemExit("Could not verify the two-column phone grid configuration")
print("Group dialog patched: preserved visible parent surface behind both group title and tab grid; toolbar transparent; grid below header; two-column phone grid verified.")
