#!/usr/bin/env python3
"""Patch the expanded Brave tab-group panel and tab-grid card alignment."""
from pathlib import Path
import re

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



def ensure_public_method(path: Path, signature: str) -> None:
    data = path.read_text(encoding="utf-8")
    package_private = ".method static " + signature
    public = ".method public static " + signature
    if data.count(package_private) == 1 and data.count(public) == 0:
        data = data.replace(package_private, public, 1)
        path.write_text(data, encoding="utf-8")
    elif data.count(package_private) == 0 and data.count(public) == 1:
        return
    else:
        raise SystemExit(f"{path}: method access target missing or ambiguous: {signature}")


def ensure_public_field(path: Path, declaration: str) -> None:
    data = path.read_text(encoding="utf-8")
    package_private = ".field static final " + declaration
    public = ".field public static final " + declaration
    if data.count(package_private) == 1 and data.count(public) == 0:
        data = data.replace(package_private, public, 1)
        path.write_text(data, encoding="utf-8")
    elif data.count(package_private) == 0 and data.count(public) == 1:
        return
    else:
        raise SystemExit(f"{path}: field access target missing or ambiguous: {declaration}")

def ensure_public_mutable_field(path: Path, declaration: str) -> None:
    data = path.read_text(encoding="utf-8")
    package_private = ".field static " + declaration
    public = ".field public static " + declaration
    if data.count(package_private) == 1 and data.count(public) == 0:
        data = data.replace(package_private, public, 1)
        path.write_text(data, encoding="utf-8")
    elif data.count(package_private) == 0 and data.count(public) == 1:
        return
    else:
        raise SystemExit(f"{path}: mutable field access target missing or ambiguous: {declaration}")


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
    'n0:background="@drawable/bmod_group_bar_bg" n0:layout_width="match_parent" n0:layout_height="match_parent" n0:contentDescription="@string/APKTOOL_RENAMED_0x7f1402b7"',
)

# Restore native full-screen host geometry; only inset the visible shared panel.
dialog_markup = dialog.read_text(encoding="utf-8")
root_match = re.search(r'<org\.chromium\.chrome\.browser\.tasks\.tab_management\.TabGridDialogView\b[^>]*>', dialog_markup)
if not root_match:
    raise SystemExit("TabGridDialogView root tag was not found")
root_tag = root_match.group(0)
root_clean = re.sub(r'\s+n0:(?:translationY|elevation)="[^"]+"', "", root_tag)
dialog_markup = dialog_markup.replace(root_tag, root_clean, 1)
panel_match = re.search(r'<RelativeLayout(?=[^>]*n0:id="@id/dialog_container_view")[^>]*>', dialog_markup)
if not panel_match:
    raise SystemExit("dialog_container_view panel was not found")
panel_tag = panel_match.group(0)
if 'n0:layout_marginBottom="' not in panel_tag:
    if 'n0:layout_height="match_parent"' not in panel_tag:
        raise SystemExit("dialog_container_view is no longer a match-parent shared panel")
    panel_new = panel_tag.replace(
        'n0:layout_height="match_parent"',
        'n0:layout_height="match_parent" n0:layout_marginBottom="40.0dp"',
        1,
    )
    dialog_markup = dialog_markup.replace(panel_tag, panel_new, 1)
dialog.write_text(dialog_markup, encoding="utf-8")

# The dialog root is also given the glass surface. The child surface alone
# was not visible consistently during Chromium's dialog transition.
replace_once(
    dialog,
    '<org.chromium.chrome.browser.tasks.tab_management.TabGridDialogView n0:id="@id/dialog_parent_view" n0:visibility="gone"',
    '<org.chromium.chrome.browser.tasks.tab_management.TabGridDialogView n0:id="@id/dialog_parent_view" n0:visibility="gone" n0:background="@android:color/transparent" ',
)

# Re-apply the dialog surface at runtime after Chromium initializes its views.
dialog_smali = Path("work/dec/smali_classes5/org/chromium/chrome/browser/tasks/tab_management/TabGridDialogView.smali")
smali_text = dialog_smali.read_text(encoding="utf-8")
smali_anchor = "    const v0, 0x7f010fb1"
if smali_text.count(smali_anchor) != 1:
    raise SystemExit("TabGridDialogView.onFinishInflate insertion point changed")
smali_runtime = ""
smali_text = smali_text.replace(smali_anchor, smali_runtime + smali_anchor, 1)
dialog_smali.write_text(smali_text, encoding="utf-8")

# Keep the responsive margins inset after Chromium recalculates them.
c_method = smali_text.split(".method public final c(I)V", 1)
if len(c_method) != 2:
    raise SystemExit("TabGridDialogView.c(I) was not found")
c_body, c_tail = c_method[1].split(".end method", 1)
c_margin_anchor = "    :goto_4\n    iput v1, p0, Lorg/chromium/chrome/browser/tasks/tab_management/TabGridDialogView;->f0:I"
if c_body.count(c_margin_anchor) != 1:
    raise SystemExit("TabGridDialogView responsive margin insertion point changed")
c_body = c_body.replace(
    c_margin_anchor,
    "    :goto_4\n"
    "    iput v1, p0, Lorg/chromium/chrome/browser/tasks/tab_management/TabGridDialogView;->f0:I",
    1,
)
smali_text = c_method[0] + ".method public final c(I)V" + c_body + ".end method" + c_tail

panel_style_method = """
.method public final bmodApplyPanelStyle()V
    .locals 4

    iget-object v0, p0, Lorg/chromium/chrome/browser/tasks/tab_management/TabGridDialogView;->L:Landroid/widget/RelativeLayout;

    if-eqz v0, :bmod_panel_style_done

    invoke-virtual {p0}, Landroid/view/View;->getResources()Landroid/content/res/Resources;

    move-result-object v1

    invoke-virtual {v1}, Landroid/content/res/Resources;->getConfiguration()Landroid/content/res/Configuration;

    move-result-object v1

    iget v1, v1, Landroid/content/res/Configuration;->uiMode:I

    and-int/lit8 v1, v1, 0x30

    const/16 v2, 0x20

    const/4 v3, 0x0

    if-ne v1, v2, :bmod_panel_light

    const/4 v3, 0x1

    :bmod_panel_light
    invoke-virtual {p0}, Landroid/view/View;->getResources()Landroid/content/res/Resources;

    move-result-object v1

    invoke-virtual {v1}, Landroid/content/res/Resources;->getDisplayMetrics()Landroid/util/DisplayMetrics;

    move-result-object v1

    iget v1, v1, Landroid/util/DisplayMetrics;->density:F

    const/high16 v2, 0x41c00000

    mul-float/2addr v2, v1

    # Keep @drawable/bmod_group_bar_bg from the layout; do not replace it with the omnibox's opaque surface.

    const/4 v1, 0x1

    invoke-virtual {v0, v1}, Landroid/view/View;->setClipToOutline(Z)V

    const/4 v1, 0x0

    invoke-virtual {p0, v1}, Landroid/view/View;->setBackgroundColor(I)V

    iget-object v0, p0, Lorg/chromium/chrome/browser/tasks/tab_management/TabGridDialogView;->z:Landroid/widget/FrameLayout;

    if-eqz v0, :bmod_panel_clear_list

    invoke-virtual {v0, v1}, Landroid/view/View;->setBackgroundColor(I)V

    :bmod_panel_clear_list
    iget-object v0, p0, Lorg/chromium/chrome/browser/tasks/tab_management/TabGridDialogView;->A:Landroid/widget/FrameLayout;

    if-eqz v0, :bmod_panel_style_done

    invoke-virtual {v0, v1}, Landroid/view/View;->setBackgroundColor(I)V

    :bmod_panel_style_done
    return-void
.end method

"""
attach_method_anchor = ".method public final onAttachedToWindow()V"
if smali_text.count(attach_method_anchor) != 1:
    raise SystemExit("TabGridDialogView attach method insertion point changed")
smali_text = smali_text.replace(attach_method_anchor, panel_style_method + attach_method_anchor, 1)

finish_parts = smali_text.split(".method public final onFinishInflate()V", 1)
if len(finish_parts) != 2:
    raise SystemExit("TabGridDialogView.onFinishInflate was not found")
finish_body, finish_tail = finish_parts[1].split(".end method", 1)
if finish_body.count("    return-void") != 1:
    raise SystemExit("TabGridDialogView.onFinishInflate return point changed")
finish_body = finish_body.replace(
    "    return-void",
    "    invoke-virtual {p0}, Lorg/chromium/chrome/browser/tasks/tab_management/TabGridDialogView;->bmodApplyPanelStyle()V\n\n    return-void",
    1,
)
smali_text = finish_parts[0] + ".method public final onFinishInflate()V" + finish_body + ".end method" + finish_tail

for signature, call in (
    (".method public final onAttachedToWindow()V",
     "    invoke-virtual {p0, v0}, Lorg/chromium/chrome/browser/tasks/tab_management/TabGridDialogView;->c(I)V"),
    (".method public final onConfigurationChanged(Landroid/content/res/Configuration;)V",
     "    invoke-virtual {p0, p1}, Lorg/chromium/chrome/browser/tasks/tab_management/TabGridDialogView;->c(I)V"),
):
    parts = smali_text.split(signature, 1)
    if len(parts) != 2:
        raise SystemExit(f"TabGridDialogView method missing: {signature}")
    body, tail = parts[1].split(".end method", 1)
    if body.count(call) != 1:
        raise SystemExit(f"TabGridDialogView layout call changed: {signature}")
    body = body.replace(
        call,
        call + "\n\n    invoke-virtual {p0}, Lorg/chromium/chrome/browser/tasks/tab_management/TabGridDialogView;->bmodApplyPanelStyle()V",
        1,
    )
    smali_text = parts[0] + signature + body + ".end method" + tail

dialog_smali.write_text(smali_text, encoding="utf-8")

tab_list_smali = Path("work/dec/smali_classes5/org/chromium/chrome/browser/tasks/tab_management/TabListRecyclerView.smali")
tab_list_parts = tab_list_smali.read_text(encoding="utf-8").split(".method public constructor <init>(Landroid/content/Context;Landroid/util/AttributeSet;)V", 1)
if len(tab_list_parts) != 2:
    raise SystemExit("TabListRecyclerView constructor was not found")
tab_list_body, tab_list_tail = tab_list_parts[1].split(".end method", 1)
if tab_list_body.count("    .locals 0") != 1:
    raise SystemExit("TabListRecyclerView constructor locals changed")
tab_list_body = tab_list_body.replace("    .locals 0", "    .locals 1", 1)
tab_list_anchor = "    invoke-direct {p0, p1, p2}, Landroidx/recyclerview/widget/RecyclerView;-><init>(Landroid/content/Context;Landroid/util/AttributeSet;)V"
if tab_list_body.count(tab_list_anchor) != 1:
    raise SystemExit("TabListRecyclerView super constructor call changed")
tab_list_body = tab_list_body.replace(
    tab_list_anchor,
    tab_list_anchor + "\n\n    const/4 v0, 0x0\n\n    invoke-virtual {p0, v0}, Landroid/view/View;->setBackgroundColor(I)V",
    1,
)
tab_list_smali.write_text(
    tab_list_parts[0] + ".method public constructor <init>(Landroid/content/Context;Landroid/util/AttributeSet;)V" + tab_list_body + ".end method" + tab_list_tail,
    encoding="utf-8",
)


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

# Preserve stock portrait header height and spacing. Only its background is transparent.


# The group strip uses the same glass treatment as the floating omnibox:
# 22dp radius, theme-aware fill/stroke, and 4dp elevation via Pill.glass().
toolbar_layout = LAYOUT / "APKTOOL_RENAMED_0x7f0e00f0.xml"
toolbar_data = toolbar_layout.read_text(encoding="utf-8")
toolbar_target = 'n0:background="@drawable/bmod_group_bar_bg" n0:clipToOutline="true"'
toolbar_transparent = 'n0:background="@android:color/transparent"'
if toolbar_target in toolbar_data:
    replace_once(toolbar_layout, toolbar_target, toolbar_transparent)
elif toolbar_transparent not in toolbar_data:
    raise SystemExit(f"{toolbar_layout}: group strip background is neither original nor transparent")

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
favicon_image_new = re.sub(
    r'\s+n0:(?:scaleType|background|clipToOutline)="[^"]+"',
    "",
    favicon_image,
)
favicon_image_new = favicon_image_new[:-2] + (
    ' n0:scaleType="centerInside"'
    ' n0:background="@drawable/bmod_favicon_circle_clip"'
    ' n0:clipToOutline="true" />'
)
if favicon_image_new != favicon_image:
    favicon_xml = favicon_xml.replace(favicon_image, favicon_image_new, 1)
    favicon_layout.write_text(favicon_xml, encoding="utf-8")

# Reuse the exact theme-sensitive glass drawable logic from the omnibox.
pill_smali = Path("work/dec/smali_classes6/bmod/Pill.smali")
ensure_public_method(pill_smali, "glass(Landroid/view/View;ZF)V")

# The group strip uses the same rounded, theme-aware surface as the omnibox.
toolbar_layout = LAYOUT / "APKTOOL_RENAMED_0x7f0e00f0.xml"
toolbar_data = toolbar_layout.read_text(encoding="utf-8")
toolbar_target = 'n0:background="@drawable/bmod_group_bar_bg" n0:clipToOutline="true"'
toolbar_transparent = 'n0:background="@android:color/transparent"'
if toolbar_target in toolbar_data:
    replace_once(toolbar_layout, toolbar_target, toolbar_transparent)
elif toolbar_transparent not in toolbar_data:
    raise SystemExit(f"{toolbar_layout}: group strip background is neither original nor transparent")
alternate_toolbar = LAYOUT / "APKTOOL_RENAMED_0x7f0e01d9.xml"
alternate_data = alternate_toolbar.read_text(encoding="utf-8")
alternate_data = alternate_data.replace(
    'n0:background="?APKTOOL_RENAMED_0x7f05018f"',
    'n0:background="@android:color/transparent"',
)
alternate_toolbar.write_text(alternate_data, encoding="utf-8")

# Round the site favicons without distorting their source artwork.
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
        ' n0:scaleType="centerInside" />'
    )
    favicon_xml = favicon_xml.replace(favicon_image, favicon_image_new, 1)
    favicon_layout.write_text(favicon_xml, encoding="utf-8")

pill_smali = Path("work/dec/smali_classes6/bmod/Pill.smali")
# Keep sScrollHidden private; cross-package consumers use a public bridge below.
ensure_public_method(pill_smali, "glass(Landroid/view/View;ZF)V")
ensure_public_method(pill_smali, "hideDist()F")
ensure_public_method(pill_smali, "dp(F)I")
ensure_public_field(pill_smali, "EASE:Landroid/animation/TimeInterpolator;")

group_toolbar_smali = Path(
    "work/dec/smali_classes5/org/chromium/chrome/browser/tasks/tab_management/TabGroupUiToolbarView.smali"
)
group_text = group_toolbar_smali.read_text(encoding="utf-8")
field_anchor = ".field public z:Landroid/view/ViewGroup;"
if group_text.count(field_anchor) != 1:
    raise SystemExit("TabGroupUiToolbarView field insertion point changed")
group_text = group_text.replace(
    field_anchor,
    field_anchor
    + "\n\n"
    + ".field public bmodGroupSurface:Landroid/view/ViewGroup;"
    + "\n\n"
    + ".field public bmodGroupHidden:Z",
    1,
)

on_finish = group_text.split(".method public final onFinishInflate()V", 1)
if len(on_finish) != 2:
    raise SystemExit("TabGroupUiToolbarView.onFinishInflate was not found")
finish_body, finish_tail = on_finish[1].split(".end method", 1)
if finish_body.count("    .locals 1") != 1:
    raise SystemExit("TabGroupUiToolbarView.onFinishInflate local register count changed")
finish_body = finish_body.replace("    .locals 1", "    .locals 4", 1)
finish_anchor = "    return-void"
finish_runtime = """    iget-object v0, p0, Lorg/chromium/chrome/browser/tasks/tab_management/TabGroupUiToolbarView;->z:Landroid/view/ViewGroup;

    if-eqz v0, :bmod_group_finish_surface_done

    # Keep Chromium's z field pointing at main_content. Store its parent frame
    # separately so background, controls and both fade masks move as one unit.
    invoke-virtual {v0}, Landroid/view/View;->getParent()Landroid/view/ViewParent;

    move-result-object v1

    if-eqz v1, :bmod_group_finish_surface_done

    check-cast v1, Landroid/view/ViewGroup;

    iput-object v1, p0, Lorg/chromium/chrome/browser/tasks/tab_management/TabGroupUiToolbarView;->bmodGroupSurface:Landroid/view/ViewGroup;

    invoke-static {v1}, Lbmod/Pill;->groupSurface(Landroid/view/View;)V

    const/4 v2, 0x1

    invoke-virtual {v1, v2}, Landroid/view/View;->setClipToOutline(Z)V

    :bmod_group_finish_surface_done
    new-instance v0, Ljava/lang/ref/WeakReference;

    invoke-direct {v0, p0}, Ljava/lang/ref/WeakReference;-><init>(Ljava/lang/Object;)V

    sput-object v0, Lbmod/Pill;->sGroupToolbar:Ljava/lang/ref/WeakReference;

"""
if finish_body.count(finish_anchor) != 1:
    raise SystemExit("TabGroupUiToolbarView onFinishInflate return point changed")
finish_body = finish_body.replace(finish_anchor, finish_runtime + finish_anchor, 1)
group_text = on_finish[0] + ".method public final onFinishInflate()V" + finish_body + ".end method" + finish_tail

on_layout = group_text.split(".method public final onLayout(ZIIII)V", 1)
if len(on_layout) != 2:
    raise SystemExit("TabGroupUiToolbarView.onLayout was not found")
layout_body, layout_tail = on_layout[1].split(".end method", 1)
if layout_body.count("    .locals 0") != 1:
    raise SystemExit("TabGroupUiToolbarView.onLayout local register count changed")
layout_body = layout_body.replace("    .locals 0", "    .locals 1", 1)
layout_anchor = "    invoke-super/range {p0 .. p5}, Landroid/widget/FrameLayout;->onLayout(ZIIII)V"
if layout_body.count(layout_anchor) != 1:
    raise SystemExit("TabGroupUiToolbarView superclass layout call changed")
layout_body = layout_body.replace(
    layout_anchor,
    layout_anchor + "\n\n    invoke-static {}, Lbmod/Pill;->groupIsScrollHidden()Z\n\n    move-result v0\n\n    if-eqz v0, :bmod_group_layout_state_done\n\n    const/4 v0, 0x1\n\n    invoke-virtual {p0, v0}, Lorg/chromium/chrome/browser/tasks/tab_management/TabGroupUiToolbarView;->animateWithPill(Z)V\n\n    :bmod_group_layout_state_done",
    1,
)
group_text = on_layout[0] + ".method public final onLayout(ZIIII)V" + layout_body + ".end method" + layout_tail

position_method = """
.method public final bmodApplyPillGlass()V
    .locals 2

    iget-object v0, p0, Lorg/chromium/chrome/browser/tasks/tab_management/TabGroupUiToolbarView;->bmodGroupSurface:Landroid/view/ViewGroup;

    if-eqz v0, :bmod_group_style_done

    invoke-static {v0}, Lbmod/Pill;->groupSurface(Landroid/view/View;)V

    const/4 v1, 0x1

    invoke-virtual {v0, v1}, Landroid/view/View;->setClipToOutline(Z)V

    :bmod_group_style_done
    return-void
.end method


.method public final animateWithPill(Z)V
    .locals 4

    iget-boolean v0, p0, Lorg/chromium/chrome/browser/tasks/tab_management/TabGroupUiToolbarView;->bmodGroupHidden:Z

    if-eqz p1, :bmod_group_check_show

    if-nez v0, :bmod_group_animate_done

    goto :bmod_group_animate_change

    :bmod_group_check_show
    if-eqz v0, :bmod_group_animate_done

    :bmod_group_animate_change
    iget-object v1, p0, Lorg/chromium/chrome/browser/tasks/tab_management/TabGroupUiToolbarView;->bmodGroupSurface:Landroid/view/ViewGroup;

    if-eqz v1, :bmod_group_animate_done

    if-eqz p1, :bmod_group_animate_show

    const/4 v0, 0x1

    iput-boolean v0, p0, Lorg/chromium/chrome/browser/tasks/tab_management/TabGroupUiToolbarView;->bmodGroupHidden:Z

    const/4 v0, 0x0

    invoke-virtual {p0, v0}, Landroid/view/View;->setClickable(Z)V

    invoke-virtual {v1, v0}, Landroid/view/View;->setClickable(Z)V

    invoke-virtual {v1}, Landroid/view/View;->animate()Landroid/view/ViewPropertyAnimator;

    move-result-object v2

    invoke-virtual {v2}, Landroid/view/ViewPropertyAnimator;->cancel()V

    invoke-virtual {v1}, Landroid/view/View;->animate()Landroid/view/ViewPropertyAnimator;

    move-result-object v2

    invoke-static {}, Lbmod/Pill;->groupHideDistance()F

    move-result v3

    invoke-virtual {v2, v3}, Landroid/view/ViewPropertyAnimator;->translationY(F)Landroid/view/ViewPropertyAnimator;

    move-result-object v2

    const-wide/16 v0, 0x8c

    invoke-virtual {v2, v0, v1}, Landroid/view/ViewPropertyAnimator;->setDuration(J)Landroid/view/ViewPropertyAnimator;

    move-result-object v2

    sget-object v0, Lbmod/Pill;->EASE:Landroid/animation/TimeInterpolator;

    invoke-virtual {v2, v0}, Landroid/view/ViewPropertyAnimator;->setInterpolator(Landroid/animation/TimeInterpolator;)Landroid/view/ViewPropertyAnimator;

    move-result-object v2

    invoke-virtual {v2}, Landroid/view/ViewPropertyAnimator;->start()V

    return-void

    :bmod_group_animate_show
    const/4 v0, 0x0

    iput-boolean v0, p0, Lorg/chromium/chrome/browser/tasks/tab_management/TabGroupUiToolbarView;->bmodGroupHidden:Z

    invoke-virtual {v1, v0}, Landroid/view/View;->setVisibility(I)V

    const/4 v0, 0x1

    invoke-virtual {p0, v0}, Landroid/view/View;->setClickable(Z)V

    invoke-virtual {v1, v0}, Landroid/view/View;->setClickable(Z)V

    invoke-virtual {v1}, Landroid/view/View;->animate()Landroid/view/ViewPropertyAnimator;

    move-result-object v2

    invoke-virtual {v2}, Landroid/view/ViewPropertyAnimator;->cancel()V

    invoke-virtual {v1}, Landroid/view/View;->animate()Landroid/view/ViewPropertyAnimator;

    move-result-object v2

    const/4 v3, 0x0

    invoke-virtual {v2, v3}, Landroid/view/ViewPropertyAnimator;->translationY(F)Landroid/view/ViewPropertyAnimator;

    move-result-object v2

    const-wide/16 v0, 0x8c

    invoke-virtual {v2, v0, v1}, Landroid/view/ViewPropertyAnimator;->setDuration(J)Landroid/view/ViewPropertyAnimator;

    move-result-object v2

    sget-object v0, Lbmod/Pill;->EASE:Landroid/animation/TimeInterpolator;

    invoke-virtual {v2, v0}, Landroid/view/ViewPropertyAnimator;->setInterpolator(Landroid/animation/TimeInterpolator;)Landroid/view/ViewPropertyAnimator;

    move-result-object v2

    invoke-virtual {v2}, Landroid/view/ViewPropertyAnimator;->start()V

    return-void

    :bmod_group_animate_done
    return-void
.end method
"""
group_text = group_text + position_method
group_toolbar_smali.write_text(group_text, encoding="utf-8")

pill_text = pill_smali.read_text(encoding="utf-8")

theme_start = pill_text.index(".method static theme()V")
theme_end = pill_text.index(".end method", theme_start)
theme_body = pill_text[theme_start:theme_end]
theme_anchor = "    invoke-static {}, Lbmod/Pill;->pillStyle()V"
if theme_body.count(theme_anchor) != 1:
    raise SystemExit("Pill.theme pillStyle insertion point changed")
theme_body = theme_body.replace(
    theme_anchor,
    theme_anchor + "\n\n    invoke-static {}, Lbmod/Pill;->groupToolbarStyle()V",
    1,
)
pill_text = pill_text[:theme_start] + theme_body + pill_text[theme_end:]
if ".field public static sGroupToolbar:Ljava/lang/ref/WeakReference;" not in pill_text:
    pill_text = pill_text.replace(
        ".field static sRow:Landroid/widget/LinearLayout;",
        ".field static sRow:Landroid/widget/LinearLayout;\n\n.field public static sGroupToolbar:Ljava/lang/ref/WeakReference;",
        1,
    )
group_helper = """
.method public static groupIsScrollHidden()Z
    .locals 1

    sget-boolean v0, Lbmod/Pill;->sScrollHidden:Z

    return v0
.end method


.method public static groupHideDistance()F
    .locals 1

    sget-object v0, Lbmod/Pill;->sRow:Landroid/widget/LinearLayout;

    if-eqz v0, :bmod_group_distance_fallback

    invoke-static {}, Lbmod/Pill;->hideDist()F

    move-result v0

    return v0

    :bmod_group_distance_fallback
    const/high16 v0, 0x428c0000

    invoke-static {v0}, Lbmod/Pill;->dp(F)I

    move-result v0

    int-to-float v0, v0

    return v0
.end method


.method static groupToolbar(Z)V
    .locals 1

    sget-object v0, Lbmod/Pill;->sGroupToolbar:Ljava/lang/ref/WeakReference;

    if-eqz v0, :bmod_group_dispatch_done

    invoke-virtual {v0}, Ljava/lang/ref/WeakReference;->get()Ljava/lang/Object;

    move-result-object v0

    if-eqz v0, :bmod_group_dispatch_done

    check-cast v0, Lorg/chromium/chrome/browser/tasks/tab_management/TabGroupUiToolbarView;

    invoke-virtual {v0, p0}, Lorg/chromium/chrome/browser/tasks/tab_management/TabGroupUiToolbarView;->animateWithPill(Z)V

    :bmod_group_dispatch_done
    return-void
.end method


.method static groupToolbarStyle()V
    .locals 1

    sget-object v0, Lbmod/Pill;->sGroupToolbar:Ljava/lang/ref/WeakReference;

    if-eqz v0, :bmod_group_style_done

    invoke-virtual {v0}, Ljava/lang/ref/WeakReference;->get()Ljava/lang/Object;

    move-result-object v0

    if-eqz v0, :bmod_group_style_done

    check-cast v0, Lorg/chromium/chrome/browser/tasks/tab_management/TabGroupUiToolbarView;

    invoke-virtual {v0}, Lorg/chromium/chrome/browser/tasks/tab_management/TabGroupUiToolbarView;->bmodApplyPillGlass()V

    :bmod_group_style_done
    return-void
.end method
"""
hide_dist_start = pill_text.index(".method public static hideDist()F")
hide_dist_end = pill_text.index(".end method", hide_dist_start) + len(".end method")
pill_text = pill_text[:hide_dist_end] + "\n\n" + group_helper + pill_text[hide_dist_end:]

hide_start = pill_text.index(".method static hideByScroll()V")
hide_end = pill_text.index(".end method", hide_start)
hide_body = pill_text[hide_start:hide_end]
hide_state = "    sput-boolean v3, Lbmod/Pill;->sScrollHidden:Z"
if hide_body.count(hide_state) != 1:
    raise SystemExit("Pill.hideByScroll state transition changed")
hide_body = hide_body.replace(
    hide_state,
    hide_state + "\n\n    invoke-static {v3}, Lbmod/Pill;->groupToolbar(Z)V",
    1,
)
pill_text = pill_text[:hide_start] + hide_body + pill_text[hide_end:]

show_start = pill_text.index(".method static showByScroll()V")
show_end = pill_text.index(".end method", show_start)
show_body = pill_text[show_start:show_end]
show_anchor = "    const/4 v3, 0x0\n\n    const/4 v2, 0x0"
if show_body.count(show_anchor) != 1:
    raise SystemExit("Pill.showByScroll entry point changed")
show_body = show_body.replace(
    show_anchor,
    show_anchor + "\n\n    invoke-static {v3}, Lbmod/Pill;->groupToolbar(Z)V",
    1,
)
pill_text = pill_text[:show_start] + show_body + pill_text[show_end:]

# Drive the canonical bottom-row hide/show from the real web-page scroll callback.
# Only call a transition when hidden state changes, so the 140ms animator is not restarted per frame.
scroll_start = pill_text.index(".method public static onScroll(FF)V")
scroll_end = pill_text.index(".end method", scroll_start)
scroll_body = pill_text[scroll_start:scroll_end]
if scroll_body.count("    .locals 4") != 1:
    raise SystemExit("Pill.onScroll register count changed")
scroll_body = scroll_body.replace("    .locals 4", "    .locals 5", 1)
scroll_anchor = "    :try_start_0"
if scroll_body.count(scroll_anchor) != 1:
    raise SystemExit("Pill.onScroll last-scroll anchor changed")
scroll_dispatch = """    sget-boolean v4, Lbmod/Pill;->sManual:Z

    if-nez v4, :bmod_page_scroll_state_done

    invoke-static {}, Lbmod/Pill;->pageScrollY()I

    move-result v4

    const/high16 v1, 0x41000000

    invoke-static {v1}, Lbmod/Pill;->dp(F)I

    move-result v1

    if-le v4, v1, :bmod_page_scroll_show

    sget-boolean v4, Lbmod/Pill;->sScrollHidden:Z

    if-nez v4, :bmod_page_scroll_state_done

    invoke-static {}, Lbmod/Pill;->hideByScroll()V

    goto :bmod_page_scroll_state_done

    :bmod_page_scroll_show
    sget-boolean v4, Lbmod/Pill;->sScrollHidden:Z

    if-eqz v4, :bmod_page_scroll_state_done

    invoke-static {}, Lbmod/Pill;->showByScroll()V

    :bmod_page_scroll_state_done
"""
scroll_body = scroll_body.replace(
    scroll_anchor,
    scroll_anchor + "\n\n" + scroll_dispatch,
    1,
)
pill_text = pill_text[:scroll_start] + scroll_body + pill_text[scroll_end:]

# Copy the address pill's actual drawable recipe, not the generic glass helper.
# This keeps the same theme/incognito fill, 22dp radius, stroke width/color,
# elevation and outline as sPillBox.
group_surface_method = """
.method public static groupSurface(Landroid/view/View;)V
    .locals 5

    new-instance v1, Landroid/graphics/drawable/GradientDrawable;

    invoke-direct {v1}, Landroid/graphics/drawable/GradientDrawable;-><init>()V

    sget-boolean v2, Lbmod/Pill;->sIncog:Z

    if-eqz v2, :bmod_group_surface_regular

    const v0, -0xaf3f3f0

    goto :bmod_group_surface_fill

    :bmod_group_surface_regular
    sget v2, Lbmod/Pill;->sNight:I

    const/4 v3, 0x1

    if-ne v2, v3, :bmod_group_surface_day

    const v0, -0xdd9d9d8

    goto :bmod_group_surface_fill

    :bmod_group_surface_day
    const v0, -0xa000001

    :bmod_group_surface_fill
    invoke-virtual {v1, v0}, Landroid/graphics/drawable/GradientDrawable;->setColor(I)V

    const/high16 v0, 0x41b00000

    invoke-static {v0}, Lbmod/Pill;->dp(F)I

    move-result v0

    int-to-float v0, v0

    invoke-virtual {v1, v0}, Landroid/graphics/drawable/GradientDrawable;->setCornerRadius(F)V

    sget-boolean v0, Lbmod/Pill;->sIncog:Z

    if-eqz v0, :bmod_group_surface_regular_stroke

    const v0, 0x3f99999a

    invoke-static {v0}, Lbmod/Pill;->dp(F)I

    move-result v0

    const/4 v2, 0x2

    invoke-static {v2, v0}, Ljava/lang/Math;->max(II)I

    move-result v0

    const v2, -0x73000001

    invoke-virtual {v1, v0, v2}, Landroid/graphics/drawable/GradientDrawable;->setStroke(II)V

    goto :bmod_group_surface_apply

    :bmod_group_surface_regular_stroke
    const/high16 v0, 0x3f800000

    invoke-static {v0}, Lbmod/Pill;->dp(F)I

    move-result v0

    mul-int/lit8 v0, v0, 0x3

    div-int/lit8 v0, v0, 0x4

    const/4 v2, 0x1

    invoke-static {v2, v0}, Ljava/lang/Math;->max(II)I

    move-result v0

    sget v2, Lbmod/Pill;->sNight:I

    const/4 v3, 0x1

    if-ne v2, v3, :bmod_group_surface_day_stroke

    const v2, 0x33ffffff

    goto :bmod_group_surface_set_stroke

    :bmod_group_surface_day_stroke
    const/high16 v2, 0x38000000

    :bmod_group_surface_set_stroke
    invoke-virtual {v1, v0, v2}, Landroid/graphics/drawable/GradientDrawable;->setStroke(II)V

    :bmod_group_surface_apply
    invoke-virtual {p0, v1}, Landroid/view/View;->setBackground(Landroid/graphics/drawable/Drawable;)V

    const/high16 v0, 0x40c00000

    invoke-static {v0}, Lbmod/Pill;->dp(F)I

    move-result v0

    int-to-float v0, v0

    invoke-virtual {p0, v0}, Landroid/view/View;->setElevation(F)V

    sget-object v0, Landroid/view/ViewOutlineProvider;->BACKGROUND:Landroid/view/ViewOutlineProvider;

    invoke-virtual {p0, v0}, Landroid/view/View;->setOutlineProvider(Landroid/view/ViewOutlineProvider;)V

    return-void
.end method

"""
if "Lbmod/Pill;->groupSurface(Landroid/view/View;)V" not in pill_text:
    pill_insert = pill_text.index(".method public static glass(")
    pill_text = pill_text[:pill_insert] + group_surface_method + pill_text[pill_insert:]
pill_smali.write_text(pill_text, encoding="utf-8")

group_check = group_toolbar_smali.read_text(encoding="utf-8")
if ".method public final bmodPositionAboveBottom()V" in group_check or "getLocationInWindow([I)V" in group_check:
    raise SystemExit("The full-screen group toolbar must not be manually translated")
if "bringToFront()V" in group_check or "setElevation(F)V" in group_check:
    raise SystemExit("The group toolbar root must not be raised above the address bar")
if "Lbmod/Pill;->sScrollHidden:Z" in group_check:
    raise SystemExit("TabGroupUiToolbarView must not access Pill's private scroll field")
if "Lbmod/Pill;->groupIsScrollHidden()Z" not in group_check:
    raise SystemExit("Group toolbar does not use the safe public scroll-state bridge")
style_method_check = group_check.split(".method public final bmodApplyPillGlass()V", 1)
if len(style_method_check) != 2:
    raise SystemExit("Visible group toolbar style method is missing")
style_body_check = style_method_check[1].split(".end method", 1)[0]
if "->bmodGroupSurface:Landroid/view/ViewGroup;" not in style_body_check or "invoke-static {v0}, Lbmod/Pill;->groupSurface(Landroid/view/View;)V" not in style_body_check:
    raise SystemExit("Address-pill surface is not applied to the dedicated shared toolbar frame")
if "->z:Landroid/view/ViewGroup;" in style_body_check:
    raise SystemExit("Do not reuse Chromium's native main_content field for the toolbar surface")
finish_method_check = group_check.split(".method public final onFinishInflate()V", 1)
if len(finish_method_check) != 2:
    raise SystemExit("TabGroupUiToolbarView.onFinishInflate is missing")
finish_method_body = finish_method_check[1].split(".end method", 1)[0]
if "View;->getParent()Landroid/view/ViewParent;" not in finish_method_body or "iput-object v1, p0, Lorg/chromium/chrome/browser/tasks/tab_management/TabGroupUiToolbarView;->bmodGroupSurface:Landroid/view/ViewGroup;" not in finish_method_body:
    raise SystemExit("Toolbar animation target is not stored separately from Chromium's main_content")
if "iput-object v1, p0, Lorg/chromium/chrome/browser/tasks/tab_management/TabGroupUiToolbarView;->z:Landroid/view/ViewGroup;" in finish_method_body:
    raise SystemExit("TabGroupUiToolbarView.z must keep its stock main_content reference")
animate_check = group_check.split(".method public final animateWithPill(Z)V", 1)
if len(animate_check) != 2:
    raise SystemExit("Group toolbar scroll animation is missing")
animate_body = animate_check[1].split(".end method", 1)[0]
if "groupHideDistance()F" not in animate_body:
    raise SystemExit("Group toolbar does not use the address-pill hide distance")
if "ViewPropertyAnimator;->alpha(F)" in animate_body:
    raise SystemExit("Group toolbar must match the address pill's translation-only scroll motion")
pill_check = pill_smali.read_text(encoding="utf-8")
if ".method public static groupIsScrollHidden()Z" not in pill_check or ".method public static groupHideDistance()F" not in pill_check:
    raise SystemExit("Public group-toolbar state/distance bridges are missing")
if "Lbmod/Pill;->groupToolbarStyle()V" not in pill_check:
    raise SystemExit("Group-toolbar style is not refreshed after theme changes")
theme_check = pill_check.split(".method static theme()V", 1)
if len(theme_check) != 2 or "Lbmod/Pill;->groupToolbarStyle()V" not in theme_check[1].split(".end method", 1)[0]:
    raise SystemExit("Pill.theme does not reapply the address-pill surface to the group toolbar")
for transition in ("hideByScroll()V", "showByScroll()V"):
    method_parts = pill_check.split(".method static " + transition, 1)
    if len(method_parts) != 2 or "Lbmod/Pill;->groupToolbar(Z)V" not in method_parts[1].split(".end method", 1)[0]:
        raise SystemExit("Group toolbar is not driven by bottom-controls " + transition)
scroll_method_check = pill_check.split(".method public static onScroll(FF)V", 1)
if len(scroll_method_check) != 2:
    raise SystemExit("Pill.onScroll was not found")
scroll_method_body = scroll_method_check[1].split(".end method", 1)[0]
if "Lbmod/Pill;->pageScrollY()I" not in scroll_method_body or "Lbmod/Pill;->hideByScroll()V" not in scroll_method_body or "Lbmod/Pill;->showByScroll()V" not in scroll_method_body:
    raise SystemExit("Real page-scroll state is not connected to shared hide/show transitions")
if ".method public static groupSurface(Landroid/view/View;)V" not in pill_check:
    raise SystemExit("Exact address-pill surface method is missing")

favicon_check = favicon_layout.read_text(encoding="utf-8")
if ('n0:scaleType="centerInside"' not in favicon_check
        or 'n0:background="@drawable/bmod_favicon_circle_clip"' not in favicon_check
        or 'n0:clipToOutline="true"' not in favicon_check):
    raise SystemExit("Favicon must use CENTER_INSIDE and a circular outline clip")

# Keep Brave's original close-button ImageView geometry and its native tint.
# Only inspect it here; do not rewrite scaleType, padding, crop mode, margin or hit box.
tab_grid = Path("work/dec/smali_classes5/org/chromium/chrome/browser/tasks/tab_management/TabGridView.smali")
card = LAYOUT / "APKTOOL_RENAMED_0x7f0e049a.xml"
card_data = card.read_text(encoding="utf-8")
action_pattern = re.compile(r'<ImageView(?=[^>]*n1:id="@id/action_button")[^>]*/>')
action_matches = action_pattern.findall(card_data)
if len(action_matches) != 1:
    raise SystemExit(f"{card}: expected one action_button ImageView, found {len(action_matches)}")
action_view = action_matches[0]
if ('n1:padding="@dimen/APKTOOL_RENAMED_0x7f080cf8"' not in action_view
        or 'n1:cropToPadding="true"' not in action_view
        or 'n1:scaleType=' in action_view
        or 'n1:padding="0.0dp"' in action_view):
    raise SystemExit(f"{card}: stock close-button geometry was modified")

# Expose the already implemented original/alternate launcher-icon picker in
# the browser settings under a dedicated "Настройки мода" category.
settings_xml = Path("work/dec/res/xml/APKTOOL_RENAMED_0x7f180011.xml")
settings_data = settings_xml.read_text(encoding="utf-8")
settings_row = """    <PreferenceCategory xmlns:android="http://schemas.android.com/apk/res/android"
        android:key="bmod_mod_settings"
        android:title="Настройки мода"
        android:order="90">
        <org.chromium.components.browser_ui.settings.ChromeBasePreference
            android:key="bmod_icon"
            android:title="Иконка приложения"
            android:summary="Выбрать оригинальный или альтернативный значок браузера"
            android:order="1" />
    </PreferenceCategory>
"""
if 'android:key="bmod_icon"' not in settings_data:
    if settings_data.count("</PreferenceScreen>") != 1:
        raise SystemExit("Main settings PreferenceScreen closing tag is missing or ambiguous")
    settings_data = settings_data.replace(
        "</PreferenceScreen>", settings_row + "</PreferenceScreen>", 1
    )
    settings_xml.write_text(settings_data, encoding="utf-8")
elif 'android:title="Иконка приложения"' not in settings_data:
    raise SystemExit("bmod_icon key exists in settings XML but its expected title is missing")


# Brave sets LinearLayoutManager.reverseLayout=true for tab-grid RecyclerViews.
# Disable only the mutable reverse-layout flag so cards start directly below
# the toolbar, rather than collecting at the bottom of the full-height grid.
# LinearLayoutManager.w is final here: never write stackFromEnd.
stack = TABS.read_text(encoding="utf-8")
stack_method_parts = stack.split(".method public static stack(Landroidx/recyclerview/widget/RecyclerView;)V", 1)
if len(stack_method_parts) != 2:
    raise SystemExit("Tabs.stack(RecyclerView) was not found")
stack_body, stack_tail = stack_method_parts[1].split(".end method", 1)
old_reverse_flags = (
    "    iget-boolean v1, v0, Landroidx/recyclerview/widget/LinearLayoutManager;->v:Z\n\n"
    "    if-nez v1, :cond_0\n\n"
    "    const/4 v1, 0x1\n\n"
    "    iput-boolean v1, v0, Landroidx/recyclerview/widget/LinearLayoutManager;->v:Z\n\n"
    "    :cond_0"
)
new_reverse_flags = (
    "    const/4 v1, 0x0\n\n"
    "    iput-boolean v1, v0, Landroidx/recyclerview/widget/LinearLayoutManager;->v:Z\n\n"
    "    :cond_0"
)
if old_reverse_flags in stack_body:
    stack_body = stack_body.replace(old_reverse_flags, new_reverse_flags, 1)
elif new_reverse_flags not in stack_body:
    raise SystemExit("Could not locate Brave reverseLayout=true assignment in Tabs.stack")
if "LinearLayoutManager;->w:Z" in stack_body and "iput-boolean" in stack_body:
    raise SystemExit("Refusing to write final LinearLayoutManager.stackFromEnd")
TABS.write_text(
    stack_method_parts[0]
    + ".method public static stack(Landroidx/recyclerview/widget/RecyclerView;)V"
    + stack_body
    + ".end method"
    + stack_tail,
    encoding="utf-8",
)



# Structural guards: header precedes the grid; RecyclerView is below it;
# phone layout has two columns; reverse-layout is disabled without touching final fields.
check = dialog.read_text(encoding="utf-8")
dialog_root_tag = re.search(r'<org\.chromium\.chrome\.browser\.tasks\.tab_management\.TabGridDialogView\b[^>]*>', check)
panel_tag_check = re.search(r'<RelativeLayout(?=[^>]*n0:id="@id/dialog_container_view")[^>]*>', check)
if (not dialog_root_tag or 'n0:translationY=' in dialog_root_tag.group(0)
        or 'n0:elevation=' in dialog_root_tag.group(0)):
    raise SystemExit("Expanded tab-grid host must keep stock position and elevation")
if (not panel_tag_check or 'n0:background="@drawable/bmod_group_bar_bg"' not in panel_tag_check.group(0)
        or 'n0:layout_marginBottom="40.0dp"' not in panel_tag_check.group(0)):
    raise SystemExit("Expanded tab-grid shared glass panel or its bottom inset is missing")

dialog_smali_check = dialog_smali.read_text(encoding="utf-8")
if 'bmodApplyPanelStyle()V' not in dialog_smali_check or 'Lbmod/Pill;->glass(Landroid/view/View;ZF)V' in dialog_smali_check:
    raise SystemExit("Runtime dialog style must preserve the translucent drawable rather than overwrite it with the opaque glass helper")
toolbar = 'n0:id="@id/tab_grid_dialog_toolbar_container"'
grid = 'n0:id="@id/tab_grid_dialog_recycler_view_container"'
if check.index(toolbar) >= check.index(grid) or 'n0:layout_below="@id/tab_grid_dialog_toolbar_container"' not in check:
    raise SystemExit("Expanded group grid is not positioned below its toolbar")

card_check = card.read_text(encoding="utf-8")
action_view_check = action_pattern.findall(card_check)
if (len(action_view_check) != 1
        or 'n1:padding="@dimen/APKTOOL_RENAMED_0x7f080cf8"' not in action_view_check[0]
        or 'n1:cropToPadding="true"' not in action_view_check[0]
        or 'n1:scaleType=' in action_view_check[0]):
    raise SystemExit("Tab card close button no longer uses Brave's stock ImageView geometry")
tab_grid_check = tab_grid.read_text(encoding="utf-8")
close_action_check = tab_grid_check.split(".method public final s()V", 1)
if len(close_action_check) != 2 or "const v5, 0x7f090563" not in close_action_check[1].split(".end method", 1)[0]:
    raise SystemExit("TabGridView must retain Brave's original theme-aware close drawable")
settings_check = settings_xml.read_text(encoding="utf-8")
if 'android:key="bmod_icon"' not in settings_check or 'android:title="Настройки мода"' not in settings_check:
    raise SystemExit("Launcher icon picker is not present in the mod settings category")

logic = Path("work/dec/smali_classes6/avj.smali").read_text(encoding="utf-8")
method = logic.split(".method public final M(Landroidx/recyclerview/widget/GridLayoutManager;I)Z", 1)
if len(method) != 2 or "const/4 v3, 0x2" not in method[1].split(".end method", 1)[0]:
    raise SystemExit("Could not verify the two-column phone grid configuration")

stack_method = TABS.read_text(encoding="utf-8").split(".method public static stack(", 1)[1].split(".end method", 1)[0]
if r"\n" in stack_method:
    raise SystemExit("Tabs.stack contains literal escaped newlines")
if "iput-boolean v1, v0, Landroidx/recyclerview/widget/LinearLayoutManager;->v:Z" not in stack_method:
    raise SystemExit("Tab grid reverseLayout is not disabled")
if "LinearLayoutManager;->w:Z" in stack_method and "iput-boolean" in stack_method:
    raise SystemExit("Tabs.stack must never write the final stackFromEnd field")

# ---- Expanded group card: visible background that follows the tab rows ----
# TabGridDialogViewBinder (pej) repaints the header and the grid with an opaque
# colour, which hides the card underneath. Make both calls transparent.
binder = Path("work/dec/smali_classes5/pej.smali")
binder_text = binder.read_text(encoding="utf-8")
if "TabGridDialogViewBinder" not in binder_text:
    raise SystemExit("pej.smali is no longer TabGridDialogViewBinder")
binder_text, binder_count = re.subn(
    r"invoke-virtual(/range)? (\{[^}]*\}), Landroid/view/View;->setBackgroundColor\(I\)V",
    r"invoke-static\1 \2, Lbmod/Card;->clear(Landroid/view/View;I)V",
    binder_text,
)
if binder_count != 2:
    raise SystemExit(f"Expected 2 dialog background calls in the binder, found {binder_count}")
binder.write_text(binder_text, encoding="utf-8")

card_bg_smali = """.class public Lbmod/CardBg;
.super Landroid/graphics/drawable/GradientDrawable;


.field private cut:I


.method public constructor <init>()V
    .locals 0

    invoke-direct {p0}, Landroid/graphics/drawable/GradientDrawable;-><init>()V

    return-void
.end method


.method public setBounds(IIII)V
    .locals 1

    iget v0, p0, Lbmod/CardBg;->cut:I

    sub-int/2addr p4, v0

    if-ge p4, p2, :ok

    move p4, p2

    :ok
    invoke-super {p0, p1, p2, p3, p4}, Landroid/graphics/drawable/GradientDrawable;->setBounds(IIII)V

    return-void
.end method


.method public setCut(Landroid/view/View;I)V
    .locals 3

    iget v0, p0, Lbmod/CardBg;->cut:I

    if-eq v0, p2, :done

    iput p2, p0, Lbmod/CardBg;->cut:I

    invoke-virtual {p1}, Landroid/view/View;->getWidth()I

    move-result v0

    invoke-virtual {p1}, Landroid/view/View;->getHeight()I

    move-result v1

    const/4 v2, 0x0

    invoke-virtual {p0, v2, v2, v0, v1}, Lbmod/CardBg;->setBounds(IIII)V

    invoke-virtual {p1}, Landroid/view/View;->invalidateOutline()V

    invoke-virtual {p1}, Landroid/view/View;->invalidate()V

    :done
    return-void
.end method
"""

card_smali = """.class public Lbmod/Card;
.super Ljava/lang/Object;


.method public static clear(Landroid/view/View;I)V
    .locals 1

    const/4 v0, 0x0

    invoke-virtual {p0, v0}, Landroid/view/View;->setBackgroundColor(I)V

    return-void
.end method


.method public static style(Landroid/view/View;)V
    .locals 5

    new-instance v0, Lbmod/CardBg;

    invoke-direct {v0}, Lbmod/CardBg;-><init>()V

    sget-boolean v1, Lbmod/Pill;->sIncog:Z

    if-eqz v1, :regular

    const v1, -0xaf3f3f0

    const v2, 0x33ffffff

    goto :apply

    :regular
    invoke-virtual {p0}, Landroid/view/View;->getResources()Landroid/content/res/Resources;

    move-result-object v1

    invoke-virtual {v1}, Landroid/content/res/Resources;->getConfiguration()Landroid/content/res/Configuration;

    move-result-object v1

    iget v1, v1, Landroid/content/res/Configuration;->uiMode:I

    and-int/lit8 v1, v1, 0x30

    const/16 v2, 0x20

    if-ne v1, v2, :day

    const v1, -0xdd9d9d8

    const v2, 0x33ffffff

    goto :apply

    :day
    const v1, -0xa000001

    const v2, 0x38000000

    :apply
    invoke-virtual {v0, v1}, Landroid/graphics/drawable/GradientDrawable;->setColor(I)V

    const/high16 v3, 0x41b00000

    invoke-static {v3}, Lbmod/Pill;->dp(F)I

    move-result v3

    int-to-float v3, v3

    invoke-virtual {v0, v3}, Landroid/graphics/drawable/GradientDrawable;->setCornerRadius(F)V

    const/high16 v4, 0x3f800000

    invoke-static {v4}, Lbmod/Pill;->dp(F)I

    move-result v4

    invoke-virtual {v0, v4, v2}, Landroid/graphics/drawable/GradientDrawable;->setStroke(II)V

    invoke-virtual {p0, v0}, Landroid/view/View;->setBackground(Landroid/graphics/drawable/Drawable;)V

    # No outline clipping: the ungroup bar and snackbar sit below the card.
    const/4 v1, 0x0

    invoke-virtual {p0, v1}, Landroid/view/View;->setClipToOutline(Z)V

    return-void
.end method


.method public static fit(Landroidx/recyclerview/widget/RecyclerView;)V
    .locals 8

    move-object v0, p0

    const/4 v1, 0x0

    :up
    invoke-virtual {v0}, Landroid/view/View;->getTop()I

    move-result v2

    add-int/2addr v1, v2

    invoke-virtual {v0}, Landroid/view/View;->getParent()Landroid/view/ViewParent;

    move-result-object v2

    instance-of v3, v2, Landroid/view/View;

    if-eqz v3, :done

    check-cast v2, Landroid/view/View;

    move-object v0, v2

    invoke-virtual {v0}, Landroid/view/View;->getBackground()Landroid/graphics/drawable/Drawable;

    move-result-object v3

    instance-of v4, v3, Lbmod/CardBg;

    if-eqz v4, :up

    check-cast v3, Lbmod/CardBg;

    const/4 v2, 0x0

    invoke-virtual {p0}, Landroid/view/ViewGroup;->getChildCount()I

    move-result v4

    const/4 v5, 0x0

    :kids
    if-ge v5, v4, :measured

    invoke-virtual {p0, v5}, Landroid/view/ViewGroup;->getChildAt(I)Landroid/view/View;

    move-result-object v6

    invoke-virtual {v6}, Landroid/view/View;->getVisibility()I

    move-result v7

    if-nez v7, :next

    invoke-virtual {v6}, Landroid/view/View;->getBottom()I

    move-result v7

    invoke-static {v2, v7}, Ljava/lang/Math;->max(II)I

    move-result v2

    :next
    add-int/lit8 v5, v5, 0x1

    goto :kids

    :measured
    if-eqz v2, :done

    add-int/2addr v1, v2

    const/high16 v2, 0x41000000

    invoke-static {v2}, Lbmod/Pill;->dp(F)I

    move-result v2

    add-int/2addr v1, v2

    invoke-virtual {v0}, Landroid/view/View;->getHeight()I

    move-result v2

    sub-int/2addr v2, v1

    const/4 v4, 0x0

    invoke-static {v2, v4}, Ljava/lang/Math;->max(II)I

    move-result v2

    invoke-virtual {v3, v0, v2}, Lbmod/CardBg;->setCut(Landroid/view/View;I)V

    :done
    return-void
.end method
"""
bmod_dir = Path("work/dec/smali_classes6/bmod")
(bmod_dir / "CardBg.smali").write_text(card_bg_smali, encoding="utf-8")
(bmod_dir / "Card.smali").write_text(card_smali, encoding="utf-8")

# Apply the card after the panel style, and resize it after each grid layout.
replace_once(
    dialog_smali,
    "    invoke-virtual {v0, v1}, Landroid/view/View;->setClipToOutline(Z)V\n",
    "    invoke-virtual {v0, v1}, Landroid/view/View;->setClipToOutline(Z)V\n\n"
    "    invoke-static {v0}, Lbmod/Card;->style(Landroid/view/View;)V\n",
)
layout_super = "    invoke-super/range {p0 .. p5}, Landroidx/recyclerview/widget/RecyclerView;->onLayout(ZIIII)V\n"
replace_once(
    tab_list_smali,
    layout_super,
    layout_super + "\n    invoke-static {p0}, Lbmod/Card;->fit(Landroidx/recyclerview/widget/RecyclerView;)V\n",
)

# ---- Page: address bar sits above the group panel, never under it ----
card_path = bmod_dir / "Card.smali"
card_path.write_text(card_path.read_text(encoding="utf-8") + """

# Bottom margin of the address row: the stock value, or enough to clear the
# visible group panel plus an 8dp gap. Scroll translation is ignored.
.method public static lift(I)I
    .locals 6

    sget-object v0, Lbmod/Pill;->sGroupToolbar:Ljava/lang/ref/WeakReference;

    if-eqz v0, :stock

    invoke-virtual {v0}, Ljava/lang/ref/WeakReference;->get()Ljava/lang/Object;

    move-result-object v0

    check-cast v0, Lorg/chromium/chrome/browser/tasks/tab_management/TabGroupUiToolbarView;

    if-eqz v0, :stock

    iget-object v0, v0, Lorg/chromium/chrome/browser/tasks/tab_management/TabGroupUiToolbarView;->bmodGroupSurface:Landroid/view/ViewGroup;

    if-eqz v0, :stock

    invoke-virtual {v0}, Landroid/view/View;->isShown()Z

    move-result v1

    if-eqz v1, :stock

    invoke-virtual {v0}, Landroid/view/View;->getHeight()I

    move-result v1

    if-eqz v1, :stock

    sget-object v1, Lbmod/Pill;->sBar:Landroid/widget/FrameLayout;

    if-eqz v1, :stock

    const/4 v2, 0x2

    new-array v2, v2, [I

    const/4 v3, 0x1

    invoke-virtual {v1, v2}, Landroid/view/View;->getLocationInWindow([I)V

    aget v4, v2, v3

    invoke-virtual {v1}, Landroid/view/View;->getHeight()I

    move-result v5

    add-int/2addr v4, v5

    invoke-virtual {v0, v2}, Landroid/view/View;->getLocationInWindow([I)V

    aget v5, v2, v3

    invoke-virtual {v0}, Landroid/view/View;->getTranslationY()F

    move-result v1

    float-to-int v1, v1

    sub-int/2addr v5, v1

    sub-int/2addr v4, v5

    if-lez v4, :stock

    const/high16 v1, 0x41000000

    invoke-static {v1}, Lbmod/Pill;->dp(F)I

    move-result v1

    add-int/2addr v4, v1

    invoke-static {p0, v4}, Ljava/lang/Math;->max(II)I

    move-result p0

    :stock
    return p0
.end method
""", encoding="utf-8")

pill_now = pill_smali.read_text(encoding="utf-8")
start = pill_now.index(".method static onLayout()V")
end = pill_now.index(".end method", start)
body = pill_now[start:end]
margin_anchor = "    add-int/2addr v7, v5\n"
if body.count(margin_anchor) != 1:
    raise SystemExit("Pill.onLayout address row margin calculation changed")
body = body.replace(
    margin_anchor,
    margin_anchor + "\n    invoke-static {v7}, Lbmod/Card;->lift(I)I\n\n    move-result v7\n",
    1,
)
pill_smali.write_text(pill_now[:start] + body + pill_now[end:], encoding="utf-8")

# The stock top shadow draws a full-width strip behind the rounded group panel.
replace_once(
    LAYOUT / "APKTOOL_RENAMED_0x7f0e00e8.xml",
    'n0:id="@id/bottom_container_top_shadow"',
    'n0:id="@id/bottom_container_top_shadow" n0:alpha="0.0"',
)

print("Expanded group: grid reverseLayout disabled so cards start beneath header; stock close-button geometry restored; main_content reference preserved; dedicated shared toolbar frame uses address-pill surface and matching scroll motion; circular favicons and launcher icon setting retained.")