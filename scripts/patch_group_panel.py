#!/usr/bin/env python3
"""Patch the expanded Brave tab-group dialog and its grid layout."""
from pathlib import Path

LAYOUT = Path("work/dec/res/layout")
TABS = Path("work/dec/smali_classes6/bmod/Tabs.smali")


def replace_once(path: Path, old: str, new: str) -> None:
    if not path.is_file():
        raise SystemExit(f"Required file is missing: {path}")
    data = path.read_text(encoding="utf-8")
    count = data.count(old)
    if count != 1:
        raise SystemExit(f"{path}: expected one target occurrence, found {count}: {old[:140]}")
    path.write_text(data.replace(old, new, 1), encoding="utf-8")


# The expanded group dialog is one surface: its header and RecyclerView
# both live inside dialog_container_view in TabGridDialogView.
dialog = LAYOUT / "APKTOOL_RENAMED_0x7f0e049b.xml"
replace_once(
    dialog,
    'n0:background="@drawable/APKTOOL_RENAMED_0x7f090986" n0:layout_width="match_parent" n0:layout_height="match_parent" n0:contentDescription="@string/APKTOOL_RENAMED_0x7f1402b7"',
    'n0:background="@drawable/bmod_group_bar_bg" n0:layout_width="match_parent" n0:layout_height="match_parent" n0:layout_margin="8.0dp" n0:contentDescription="@string/APKTOOL_RENAMED_0x7f1402b7"',
)

# The header must not paint an independent rectangle over the shared parent.
for name in ("APKTOOL_RENAMED_0x7f0e049c.xml", "APKTOOL_RENAMED_0x7f0e049d.xml"):
    path = LAYOUT / name
    data = path.read_text(encoding="utf-8")
    target = 'n0:background="@drawable/APKTOOL_RENAMED_0x7f090986"'
    transparent = 'n0:background="@android:color/transparent"'
    if target in data:
        replace_once(path, target, transparent)
    elif transparent not in data:
        raise SystemExit(f"{path}: toolbar background is neither original nor transparent")

# Tabs.stack() was forcing LinearLayoutManager.reverseLayout=true.
# GridLayoutManager inherits LinearLayoutManager, so that packed cards from
# the bottom edge. Force normal top-to-bottom order for the expanded group.
replace_once(
    TABS,
    '    iget-boolean v1, v0, Landroidx/recyclerview/widget/LinearLayoutManager;->v:Z\n\n'
    '    if-nez v1, :cond_0\n\n'
    '    const/4 v1, 0x1\n\n'
    '    iput-boolean v1, v0, Landroidx/recyclerview/widget/LinearLayoutManager;->v:Z\n\n'
    '    :cond_0',
    '    const/4 v1, 0x0\n\n'
    '    iput-boolean v1, v0, Landroidx/recyclerview/widget/LinearLayoutManager;->v:Z\n\n'
    '    :cond_0',
)

# Structural assertions: the same shared parent contains header and grid,
# the list starts below the header, and the grid helper still supports two columns.
check = dialog.read_text(encoding="utf-8")
if 'n0:background="@drawable/bmod_group_bar_bg"' not in check:
    raise SystemExit("Expanded dialog does not have the shared group panel background")
toolbar = 'n0:id="@id/tab_grid_dialog_toolbar_container"'
grid = 'n0:id="@id/tab_grid_dialog_recycler_view_container"'
if check.index(toolbar) >= check.index(grid) or 'n0:layout_below="@id/tab_grid_dialog_toolbar_container"' not in check:
    raise SystemExit("Expanded group grid is not positioned below its toolbar")

method_path = Path("work/dec/smali_classes6/avj.smali")
logic = method_path.read_text(encoding="utf-8")
method = logic.split(".method public final M(Landroidx/recyclerview/widget/GridLayoutManager;I)Z", 1)
if len(method) != 2 or "const/4 v3, 0x2" not in method[1].split(".end method", 1)[0]:
    raise SystemExit("Could not verify the two-column phone grid configuration")

stack_method = TABS.read_text(encoding="utf-8").split(".method public static stack(", 1)[1].split(".end method", 1)[0]
if "const/4 v1, 0x0" not in stack_method or "iput-boolean v1, v0, Landroidx/recyclerview/widget/LinearLayoutManager;->v:Z" not in stack_method:
    raise SystemExit("RecyclerView reverse layout was not disabled")

print("Expanded group: shared visible background, transparent header, grid below header, normal top-to-bottom item order, two-column phone grid.")
