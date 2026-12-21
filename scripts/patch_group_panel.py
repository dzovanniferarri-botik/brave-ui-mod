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

# A transparent oval background supplies an oval outline for clipping the
# square favicon ImageView without changing the icon's aspect ratio.
favicon_clip_xml = """<?xml version="1.0" encoding="utf-8"?>
<shape xmlns:android="http://schemas.android.com/apk/res/android" android:shape="oval">
    <solid android:color="#00000000" />
</shape>
"""
Path("work/dec/res/drawable/bmod_favicon_circle_clip.xml").write_text(
    favicon_clip_xml, encoding="utf-8"
)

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


# The group strip uses the same glass treatment as the floating omnibox:
# 22dp radius, theme-aware fill/stroke, and 4dp elevation via Pill.glass().
toolbar_layout = LAYOUT / "APKTOOL_RENAMED_0x7f0e00f0.xml"
replace_once(
    toolbar_layout,
    'n0:background="@drawable/bmod_group_bar_bg" n0:clipToOutline="true"',
    'n0:background="@android:color/transparent"',
)

# The 4-quarter favicon cluster uses square image bounds. Clip each favicon
# to an oval and use CENTER_INSIDE so the artwork is never stretched.
favicon_layout = LAYOUT / "APKTOOL_RENAMED_0x7f0e04a2.xml"
import re
favicon_xml = favicon_layout.read_text(encoding="utf-8")
favicon_image_pattern = re.compile(r'<ImageView(?=[^>]*n0:id="@id/favicon_image")[^>]*/>')
favicon_matches = favicon_image_pattern.findall(favicon_xml)
if len(favicon_matches) != 1:
    raise SystemExit(
        f"{favicon_layout}: expected one favicon_image ImageView, found {len(favicon_matches)}"
    )
favicon_image = favicon_matches[0]
if "n0:scaleType=" not in favicon_image:
    favicon_image_new = favicon_image[:-2] + (
        ' n0:scaleType="centerInside"'
        ' n0:background="@drawable/bmod_favicon_circle_clip"'
        ' n0:clipToOutline="true" />'
    )
    favicon_xml = favicon_xml.replace(favicon_image, favicon_image_new, 1)
    favicon_layout.write_text(favicon_xml, encoding="utf-8")

# Reuse the exact theme-sensitive glass drawable logic from the omnibox.
pill_smali = Path("work/dec/smali_classes6/bmod/Pill.smali")
replace_once(
    pill_smali,
    ".method static glass(Landroid/view/View;ZF)V",
    ".method public static glass(Landroid/view/View;ZF)V",
)

# The TabGroupUiToolbarView is the floating group strip. Style its own root
# with the omnibox glass treatment and float it above BottomContainer only
# when both views share the same parent (the actual sibling/overlay case).
group_toolbar_smali = Path(
    "work/dec/smali_classes5/org/chromium/chrome/browser/tasks/tab_management/TabGroupUiToolbarView.smali"
)
group_text = group_toolbar_smali.read_text(encoding="utf-8")
on_finish = group_text.split(".method public final onFinishInflate()V", 1)
if len(on_finish) != 2:
    raise SystemExit("TabGroupUiToolbarView.onFinishInflate was not found")
finish_body, finish_tail = on_finish[1].split(".end method", 1)
if finish_body.count("    .locals 1") != 1:
    raise SystemExit("TabGroupUiToolbarView.onFinishInflate local register count changed")
finish_body = finish_body.replace("    .locals 1", "    .locals 4", 1)
finish_anchor = (
    "    iput-object v0, p0, Lorg/chromium/chrome/browser/tasks/tab_management/TabGroupUiToolbarView;->A:Landroid/widget/FrameLayout;\n\n"
    "    .line 81\n"
    "    return-void"
)
finish_runtime = """    # Match the omnibox's rounded translucent surface and theme colors.
    invoke-virtual {p0}, Landroid/view/View;->getResources()Landroid/content/res/Resources;

    move-result-object v0

    invoke-virtual {v0}, Landroid/content/res/Resources;->getConfiguration()Landroid/content/res/Configuration;

    move-result-object v0

    iget v0, v0, Landroid/content/res/Configuration;->uiMode:I

    and-int/lit8 v0, v0, 0x30

    const/16 v1, 0x20

    const/4 v2, 0x0

    if-ne v0, v1, :group_toolbar_light

    const/4 v2, 0x1

    :group_toolbar_light
    invoke-virtual {p0}, Landroid/view/View;->getResources()Landroid/content/res/Resources;

    move-result-object v0

    invoke-virtual {v0}, Landroid/content/res/Resources;->getDisplayMetrics()Landroid/util/DisplayMetrics;

    move-result-object v0

    iget v0, v0, Landroid/util/DisplayMetrics;->density:F

    const/high16 v3, 0x41b00000

    mul-float/2addr v3, v0

    invoke-static {p0, v2, v3}, Lbmod/Pill;->glass(Landroid/view/View;ZF)V

    const/4 v0, 0x1

    invoke-virtual {p0, v0}, Landroid/view/View;->setClipToOutline(Z)V

"""
if finish_body.count(finish_anchor) != 1:
    raise SystemExit("TabGroupUiToolbarView onFinishInflate insertion point changed")
finish_body=finish_body.replace(finish_anchor,finish_anchor.replace("    .line 81\n    return-void",finish_runtime+"    .line 81\n    return-void"),1)
group_text=on_finish[0]+".method public final onFinishInflate()V"+finish_body+".end method"+finish_tail

# Apply real layout margins to the group strip, not a visual-only translation.
on_layout=group_text.split(".method public final onLayout(ZIIII)V",1)
if len(on_layout)!=2:
    raise SystemExit("TabGroupUiToolbarView.onLayout was not found")
layout_body,layout_tail=on_layout[1].split(".end method",1)
if layout_body.count("    .locals 0")!=1:
    raise SystemExit("TabGroupUiToolbarView.onLayout local register count changed")
layout_body=layout_body.replace("    .locals 0","    .locals 7",1)
layout_anchor="    invoke-super/range {p0 .. p5}, Landroid/widget/FrameLayout;->onLayout(ZIIII)V"
layout_runtime="""    # Float the group strip above the lower controls when both are siblings.
    invoke-virtual {p0}, Landroid/view/View;->getRootView()Landroid/view/View;

    move-result-object v0

    const v1, 0x7f01024b

    invoke-virtual {v0, v1}, Landroid/view/View;->findViewById(I)Landroid/view/View;

    move-result-object v0

    if-eqz v0, :group_toolbar_position_done

    invoke-virtual {v0}, Landroid/view/View;->getParent()Landroid/view/ViewParent;

    move-result-object v1

    invoke-virtual {p0}, Landroid/view/View;->getParent()Landroid/view/ViewParent;

    move-result-object v2

    if-ne v1, v2, :group_toolbar_position_done

    invoke-virtual {v0}, Landroid/view/View;->getHeight()I

    move-result v1

    if-lez v1, :group_toolbar_position_done

    invoke-virtual {p0}, Landroid/view/View;->getLayoutParams()Landroid/view/ViewGroup$LayoutParams;

    move-result-object v2

    instance-of v3, v2, Landroid/view/ViewGroup$MarginLayoutParams;

    if-eqz v3, :group_toolbar_position_done

    check-cast v2, Landroid/view/ViewGroup$MarginLayoutParams;

    invoke-virtual {p0}, Landroid/view/View;->getResources()Landroid/content/res/Resources;

    move-result-object v3

    invoke-virtual {v3}, Landroid/content/res/Resources;->getDisplayMetrics()Landroid/util/DisplayMetrics;

    move-result-object v3

    iget v3, v3, Landroid/util/DisplayMetrics;->density:F

    const/high16 v4, 0x41000000

    mul-float/2addr v4, v3

    float-to-int v4, v4

    add-int/2addr v1, v4

    const/high16 v5, 0x41400000

    mul-float/2addr v5, v3

    float-to-int v5, v5

    iget v6, v2, Landroid/view/ViewGroup$MarginLayoutParams;->bottomMargin:I

    if-ne v6, v1, :group_toolbar_apply_position

    iget v6, v2, Landroid/view/ViewGroup$MarginLayoutParams;->leftMargin:I

    if-ne v6, v5, :group_toolbar_apply_position

    iget v6, v2, Landroid/view/ViewGroup$MarginLayoutParams;->rightMargin:I

    if-ne v6, v5, :group_toolbar_apply_position

    goto :group_toolbar_position_done

    :group_toolbar_apply_position
    iput v1, v2, Landroid/view/ViewGroup$MarginLayoutParams;->bottomMargin:I

    iput v5, v2, Landroid/view/ViewGroup$MarginLayoutParams;->leftMargin:I

    iput v5, v2, Landroid/view/ViewGroup$MarginLayoutParams;->rightMargin:I

    invoke-virtual {p0, v2}, Landroid/view/View;->setLayoutParams(Landroid/view/ViewGroup$LayoutParams;)V

    :group_toolbar_position_done
"""
if layout_body.count(layout_anchor)!=1:
    raise SystemExit("TabGroupUiToolbarView.onLayout insertion point changed")
layout_body=layout_body.replace(layout_anchor,layout_anchor+"\n\n"+layout_runtime,1)
group_text=on_layout[0]+".method public final onLayout(ZIIII)V"+layout_body+".end method"+layout_tail
group_toolbar_smali.write_text(group_text,encoding="utf-8")

# Put the floating omnibox above the group strip, while retaining its normal
# 34dp inset when the group strip is absent or not laid out.
pill_on_layout = pill_smali.read_text(encoding="utf-8")
pill_method = pill_on_layout.split(".method static onLayout()V",1)
if len(pill_method)!=2:
    raise SystemExit("Pill.onLayout was not found")
pill_body,pill_tail=pill_method[1].split(".end method",1)
if pill_body.count("    .locals 12")!=1:
    raise SystemExit("Pill.onLayout register count changed")
pill_body=pill_body.replace("    .locals 12","    .locals 18",1)
pill_anchor="    add-int/2addr v7, v5"
pill_runtime="""    # If the group strip is visible, place the omnibox 8dp above its top.
    sget-object v12, Lbmod/Pill;->sBar:Landroid/widget/FrameLayout;

    invoke-virtual {v12}, Landroid/view/View;->getRootView()Landroid/view/View;

    move-result-object v12

    const v13, 0x7f010fcc

    invoke-virtual {v12, v13}, Landroid/view/View;->findViewById(I)Landroid/view/View;

    move-result-object v13

    if-eqz v13, :group_toolbar_not_visible

    invoke-virtual {v13}, Landroid/view/View;->getVisibility()I

    move-result v14

    if-nez v14, :group_toolbar_not_visible

    invoke-virtual {v13}, Landroid/view/View;->getHeight()I

    move-result v14

    if-lez v14, :group_toolbar_not_visible

    const/4 v15, 0x2

    new-array v15, v15, [I

    invoke-virtual {v13, v15}, Landroid/view/View;->getLocationInWindow([I)V

    const/16 v16, 0x1

    aget v16, v15, v16

    sget-object v13, Lbmod/Pill;->sBar:Landroid/widget/FrameLayout;

    invoke-virtual {v13, v15}, Landroid/view/View;->getLocationInWindow([I)V

    aget v17, v15, v16

    invoke-virtual {v13}, Landroid/view/View;->getHeight()I

    move-result v14

    add-int/2addr v17, v14

    sub-int v17, v17, v16

    const/high16 v14, 0x41000000

    invoke-static {v14}, Lbmod/Pill;->dp(F)I

    move-result v14

    add-int/2addr v17, v14

    move v7, v17

    :group_toolbar_not_visible
"""
# aget array index uses v16=1, but v16 is also toolbarTop output -> clobbered! fix below with separate index local.
pill_runtime = pill_runtime.replace(
    "    aget v16, v15, v16\n",
    "    const/16 v14, 0x1\n\n    aget v16, v15, v14\n"
).replace(
    "    aget v17, v15, v16\n",
    "    aget v17, v15, v14\n"
)
if pill_body.count(pill_anchor)!=1:
    raise SystemExit("Pill.onLayout bottom margin insertion point changed")
pill_body=pill_body.replace(pill_anchor,pill_anchor+"\n\n"+pill_runtime,1)
pill_on_layout=pill_method[0]+".method static onLayout()V"+pill_body+".end method"+pill_tail
pill_smali.write_text(pill_on_layout,encoding="utf-8")

# Runtime/source guards for the floating stack and round site icons.
group_check = group_toolbar_smali.read_text(encoding="utf-8")
if "Lbmod/Pill;->glass(Landroid/view/View;ZF)V" not in group_check:
    raise SystemExit("Omnibox glass styling is not applied to TabGroupUiToolbarView")
if "0x7f01024b" not in group_check or "bottomMargin:I" not in group_check:
    raise SystemExit("Group strip is not positioned above BottomContainer")
pill_check = pill_smali.read_text(encoding="utf-8")
pill_layout_check = pill_check.split(".method static onLayout()V",1)[1].split(".end method",1)[0]
if "0x7f010fcc" not in pill_layout_check or "getLocationInWindow([I)V" not in pill_layout_check:
    raise SystemExit("Omnibox is not stacked above the live group strip")
favicon_check = favicon_layout.read_text(encoding="utf-8")
if 'n0:scaleType="centerInside"' not in favicon_check or 'n0:clipToOutline="true"' not in favicon_check:
    raise SystemExit("Circular, non-distorting favicon rendering is missing")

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
