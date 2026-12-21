#!/usr/bin/env python3
"""Patch the expanded Brave tab-group panel and tab-grid card alignment."""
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


# Theme-aware translucent panel surfaces. Alpha B3 = 70% opacity.
# Light theme uses a charcoal-grey glass surface; dark theme uses a lighter
# graphite surface so the panel remains distinguishable from the page.
drawable_xml = """<?xml version="1.0" encoding="utf-8"?>
<shape xmlns:android="http://schemas.android.com/apk/res/android" android:shape="rectangle">
    <solid android:color="#B3404040" />
    <stroke android:width="1.0dp" android:color="#40FFFFFF" />
    <corners android:radius="24.0dp" />
</shape>
"""
night_drawable_xml = """<?xml version="1.0" encoding="utf-8"?>
<shape xmlns:android="http://schemas.android.com/apk/res/android" android:shape="rectangle">
    <solid android:color="#B34A5058" />
    <stroke android:width="1.0dp" android:color="#30FFFFFF" />
    <corners android:radius="24.0dp" />
</shape>
"""
panel_drawable = Path("work/dec/res/drawable/bmod_group_bar_bg.xml")
panel_drawable.write_text(drawable_xml, encoding="utf-8")
night_dir = Path("work/dec/res/drawable-night")
night_dir.mkdir(parents=True, exist_ok=True)
(night_dir / "bmod_group_bar_bg.xml").write_text(night_drawable_xml, encoding="utf-8")

# Reserve a stable resource ID for runtime re-application by TabGridDialogView.
public_xml = Path("work/dec/res/values/public.xml")
public_data = public_xml.read_text(encoding="utf-8")
public_entry = '<public type="drawable" name="bmod_group_bar_bg" id="0x7f090a26" />'
if 'name="bmod_group_bar_bg"' not in public_data:
    import re
    drawable_ids = [int(x, 16) for x in re.findall(r'<public type="drawable" name="[^"]+" id="(0x[0-9a-fA-F]+)"', public_data)]
    if not drawable_ids or max(drawable_ids) != 0x7f090a25:
        raise SystemExit("Drawable resource table changed; refusing to assign an unverified bmod_group_bar_bg ID")
    public_data = public_data.replace("</resources>", "    " + public_entry + "\n</resources>", 1)
    public_xml.write_text(public_data, encoding="utf-8")


# The actual expanded-group overlay is tab_group_ui_dialog_container in the
# activity root (02da/02db). Keep its original themed background. It was
# mistakenly stripped in the previous patch, which made the whole group
# surface disappear.
for name in ("APKTOOL_RENAMED_0x7f0e02da.xml", "APKTOOL_RENAMED_0x7f0e02db.xml"):
    path = LAYOUT / name
    data = path.read_text(encoding="utf-8")
    expected = 'n1:id="@id/tab_group_ui_dialog_container" n1:background="?APKTOOL_RENAMED_0x7f05018f" n1:clickable="true"'
    if data.count(expected) != 1:
        raise SystemExit(f"{path}: expanded group surface background is missing or duplicated")
    if data.count('n1:id="@id/tab_group_ui_dialog_container"') != 1:
        raise SystemExit(f"{path}: expected exactly one expanded group container")

# One shared visible surface surrounds the group title and tab grid.
dialog = LAYOUT / "APKTOOL_RENAMED_0x7f0e049b.xml"
replace_once(
    dialog,
    'n0:background="@drawable/APKTOOL_RENAMED_0x7f090986" n0:layout_width="match_parent" n0:layout_height="match_parent" n0:contentDescription="@string/APKTOOL_RENAMED_0x7f1402b7"',
    'n0:background="@drawable/bmod_group_bar_bg" n0:layout_width="match_parent" n0:layout_height="match_parent" n0:layout_margin="8.0dp" n0:contentDescription="@string/APKTOOL_RENAMED_0x7f1402b7"',
)

# The dialog root is also given the glass surface. The child surface alone
# was not visible consistently during Chromium's dialog transition.
replace_once(
    dialog,
    '<org.chromium.chrome.browser.tasks.tab_management.TabGridDialogView n0:id="@id/dialog_parent_view" n0:visibility="gone"',
    '<org.chromium.chrome.browser.tasks.tab_management.TabGridDialogView n0:id="@id/dialog_parent_view" n0:visibility="gone" n0:background="@drawable/bmod_group_bar_bg" n0:elevation="24.0dp" n0:translationY="-32.0dp"',
)

# Re-apply the dialog surface at runtime after Chromium initializes its views.
dialog_smali = Path("work/dec/smali_classes5/org/chromium/chrome/browser/tasks/tab_management/TabGridDialogView.smali")
smali_text = dialog_smali.read_text(encoding="utf-8")
smali_anchor = "    const v0, 0x7f010fb1"
if smali_text.count(smali_anchor) != 1:
    raise SystemExit("TabGridDialogView.onFinishInflate insertion point changed")
smali_runtime = """    # Force the rounded glass background onto the live dialog container.
    const v1, 0x7f090a26

    invoke-virtual {v0, v1}, Landroid/view/View;->setBackgroundResource(I)V

    # Chromium replaces the XML margin with match_parent in onFinishInflate.
    # Reapply the intended 8dp inset to the live RelativeLayout params.
    iget-object v1, p0, Lorg/chromium/chrome/browser/tasks/tab_management/TabGridDialogView;->O:Landroid/widget/FrameLayout$LayoutParams;

    invoke-virtual {v0}, Landroid/view/View;->getResources()Landroid/content/res/Resources;

    move-result-object v2

    invoke-virtual {v2}, Landroid/content/res/Resources;->getDisplayMetrics()Landroid/util/DisplayMetrics;

    move-result-object v2

    iget v3, v2, Landroid/util/DisplayMetrics;->density:F

    const/high16 v2, 0x41000000

    mul-float/2addr v2, v3

    float-to-int v2, v2

    invoke-virtual {v1, v2, v2, v2, v2}, Landroid/view/ViewGroup$MarginLayoutParams;->setMargins(IIII)V

    invoke-virtual {v0, v1}, Landroid/view/View;->setLayoutParams(Landroid/view/ViewGroup$LayoutParams;)V

    # Clip child content to the rounded panel and put the panel above the
    # dialog-frame overlay so the stock opaque frame cannot cover the glass.
    const/4 v1, 0x1

    invoke-virtual {v0, v1}, Landroid/view/View;->setClipToOutline(Z)V

    invoke-virtual {p0, v0}, Landroid/view/ViewGroup;->bringChildToFront(Landroid/view/View;)V

    const/high16 v1, 0x41c00000

    invoke-virtual {v0, v1}, Landroid/view/View;->setElevation(F)V

    const/high16 v1, 0x41c00000

    invoke-virtual {p0, v1}, Landroid/view/View;->setElevation(F)V

"""
smali_text = smali_text.replace(smali_anchor, smali_runtime + smali_anchor, 1)
dialog_smali.write_text(smali_text, encoding="utf-8")

# Keep the toolbar itself transparent so the header and grid share the parent.
for name in ("APKTOOL_RENAMED_0x7f0e049c.xml", "APKTOOL_RENAMED_0x7f0e049d.xml"):
    path = LAYOUT / name
    data = path.read_text(encoding="utf-8")
    target = 'n0:background="@drawable/APKTOOL_RENAMED_0x7f090986"'
    transparent = 'n0:background="@android:color/transparent"'
    if target in data:
        replace_once(path, target, transparent)
    elif transparent not in data:
        raise SystemExit(f"{path}: toolbar background is neither original nor transparent")

# Portrait uses the two-row toolbar (049d). Remove its extra top spacer
# and reduce the toolbar height so the group title sits higher on screen.
portrait_toolbar = LAYOUT / "APKTOOL_RENAMED_0x7f0e049d.xml"
replace_once(portrait_toolbar, 'n0:layout_height="120.0dp"', 'n0:layout_height="104.0dp"')
replace_once(portrait_toolbar, 'n0:layout_marginTop="10.0dp"', 'n0:layout_marginTop="0.0dp"')

# The close X is an image inside a 48dp hit target. Center the artwork inside
# the padded area so its glyph stays centered in the circular background.
card = LAYOUT / "APKTOOL_RENAMED_0x7f0e049a.xml"
replace_once(
    card,
    'n1:id="@id/action_button" n1:padding="@dimen/APKTOOL_RENAMED_0x7f080cf8" n1:layout_width="@dimen/APKTOOL_RENAMED_0x7f080cf9"',
    'n1:id="@id/action_button" n1:scaleType="centerInside" n1:padding="@dimen/APKTOOL_RENAMED_0x7f080cf8" n1:layout_width="@dimen/APKTOOL_RENAMED_0x7f080cf9"',
)

# Tabs.stack() was forcing reverseLayout=true. Disable only the mutable
# reverse-layout field; LinearLayoutManager.w is final and must never be written.
stack = TABS.read_text(encoding="utf-8")
old_flags = (
    '    iget-boolean v1, v0, Landroidx/recyclerview/widget/LinearLayoutManager;->v:Z\n\n'
    '    if-nez v1, :cond_0\n\n'
    '    const/4 v1, 0x1\n\n'
    '    iput-boolean v1, v0, Landroidx/recyclerview/widget/LinearLayoutManager;->v:Z\n\n'
    '    :cond_0'
)
new_flags = (
    '    const/4 v1, 0x0\n\n'
    '    iput-boolean v1, v0, Landroidx/recyclerview/widget/LinearLayoutManager;->v:Z\n\n'
    '    :cond_0'
)
if old_flags in stack:
    TABS.write_text(stack.replace(old_flags, new_flags, 1), encoding="utf-8")
elif 'iput-boolean v1, v0, Landroidx/recyclerview/widget/LinearLayoutManager;->v:Z' in stack:
    pass
else:
    raise SystemExit("Could not locate LinearLayoutManager reverse/stack-from-end flags in Tabs.stack")

# Structural guards: header precedes the grid; RecyclerView is below it;
# phone layout has two columns; reverse-layout is disabled without touching final fields.
check = dialog.read_text(encoding="utf-8")
if 'n0:background="@drawable/bmod_group_bar_bg"' not in check or 'n0:translationY="-32.0dp"' not in check:
    raise SystemExit("Expanded tab-grid dialog panel background/top offset is missing")

dialog_smali_check = dialog_smali.read_text(encoding="utf-8")
if 'const v1, 0x7f090a26' not in dialog_smali_check or 'setBackgroundResource(I)V' not in dialog_smali_check:
    raise SystemExit("Runtime dialog background re-application is missing")
toolbar = 'n0:id="@id/tab_grid_dialog_toolbar_container"'
grid = 'n0:id="@id/tab_grid_dialog_recycler_view_container"'
if check.index(toolbar) >= check.index(grid) or 'n0:layout_below="@id/tab_grid_dialog_toolbar_container"' not in check:
    raise SystemExit("Expanded group grid is not positioned below its toolbar")

card_check = card.read_text(encoding="utf-8")
if 'n1:id="@id/action_button" n1:scaleType="centerInside"' not in card_check:
    raise SystemExit("Close button artwork is not centered in its hit target")

logic = Path("work/dec/smali_classes6/avj.smali").read_text(encoding="utf-8")
method = logic.split(".method public final M(Landroidx/recyclerview/widget/GridLayoutManager;I)Z", 1)
if len(method) != 2 or "const/4 v3, 0x2" not in method[1].split(".end method", 1)[0]:
    raise SystemExit("Could not verify the two-column phone grid configuration")

stack_method = TABS.read_text(encoding="utf-8").split(".method public static stack(", 1)[1].split(".end method", 1)[0]
if "iput-boolean v1, v0, Landroidx/recyclerview/widget/LinearLayoutManager;->v:Z" not in stack_method:
    raise SystemExit("RecyclerView reverse-layout flag was not disabled")
if "iput-boolean v1, v0, Landroidx/recyclerview/widget/LinearLayoutManager;->w:Z" in stack_method:
    raise SystemExit("Refusing to write final stack-from-end field LinearLayoutManager.w")

print("Expanded group: restored container; 70%-opacity theme-aware rounded panel; centered original close glyph; two-column grid below header; normal top order.")
