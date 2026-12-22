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


# Add a balanced close glyph for the tab-card action button. The button's 48dp
# touch target is retained; only the 24dp drawable assigned by TabGridView changes.
close_drawable_xml = """<?xml version="1.0" encoding="utf-8"?>
<vector xmlns:android="http://schemas.android.com/apk/res/android"
    android:width="24.0dp"
    android:height="24.0dp"
    android:viewportWidth="24.0"
    android:viewportHeight="24.0">
    <path
        android:fillColor="#FFFFFFFF"
        android:pathData="M19,6.41L17.59,5L12,10.59L6.41,5L5,6.41L10.59,12L5,17.59L6.41,19L12,13.41L17.59,19L19,17.59L13.41,12L19,6.41Z" />
</vector>
"""
Path("work/dec/res/drawable/bmod_tab_close.xml").write_text(
    close_drawable_xml, encoding="utf-8"
)
close_public_entry = '<public type="drawable" name="bmod_tab_close" id="0x7f090a27" />'
if 'name="bmod_tab_close"' not in public_data:
    drawable_ids = [
        int(x, 16)
        for x in re.findall(
            r'<public type="drawable" name="[^"]+" id="(0x[0-9a-fA-F]+)"',
            public_data,
        )
    ]
    if not drawable_ids or max(drawable_ids) != 0x7f090a26:
        raise SystemExit(
            "Drawable resource table changed; refusing to assign an unverified bmod_tab_close ID"
        )
    public_data = public_data.replace(
        "</resources>", "    " + close_public_entry + "\\n</resources>", 1
    )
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
    '<org.chromium.chrome.browser.tasks.tab_management.TabGridDialogView n0:id="@id/dialog_parent_view" n0:visibility="gone" n0:background="@android:color/transparent" n0:elevation="24.0dp" n0:translationY="-32.0dp"',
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
    "    const/high16 v0, 0x41000000\n\n"
    "    invoke-static {v0}, Lbmod/Pill;->dp(F)I\n\n"
    "    move-result v0\n\n"
    "    add-int/2addr v1, v0\n\n"
    "    add-int/2addr v2, v0\n\n"
    "    add-int/2addr p1, v0\n\n"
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

    invoke-static {v0, v3, v2}, Lbmod/Pill;->glass(Landroid/view/View;ZF)V

    const/4 v1, 0x1

    invoke-virtual {v0, v1}, Landroid/view/View;->setClipToOutline(Z)V

    invoke-virtual {v0}, Landroid/view/View;->bringToFront()V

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

# Portrait uses the two-row toolbar (049d). Remove its extra top spacer
# and reduce the toolbar height so the group title sits higher on screen.
portrait_toolbar = LAYOUT / "APKTOOL_RENAMED_0x7f0e049d.xml"
replace_once(portrait_toolbar, 'n0:layout_height="120.0dp"', 'n0:layout_height="104.0dp"')
replace_once(portrait_toolbar, 'n0:layout_marginTop="10.0dp"', 'n0:layout_marginTop="0.0dp"')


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
if "n0:scaleType=" not in favicon_image:
    favicon_image_new = favicon_image[:-2] + (
        ' n0:scaleType="centerInside" />'
    )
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
    + ".field public bmodBaseTranslationY:F\n"
    + ".field public bmodGroupHidden:Z\n"
    + ".field public bmodPositioned:Z",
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
finish_runtime = """    invoke-virtual {p0}, Landroid/view/View;->getResources()Landroid/content/res/Resources;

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

    invoke-static {p0}, Lbmod/Pill;->groupSurface(Landroid/view/View;)V

    const/4 v1, 0x1

    invoke-virtual {p0, v1}, Landroid/view/View;->setClipToOutline(Z)V

    const/4 v0, 0x0

    invoke-virtual {p0, v0}, Landroid/view/ViewGroup;->setClipChildren(Z)V

    invoke-virtual {p0, v0}, Landroid/view/ViewGroup;->setClipToPadding(Z)V

    iget-object v1, p0, Lorg/chromium/chrome/browser/tasks/tab_management/TabGroupUiToolbarView;->y:Landroid/view/ViewGroup;

    if-eqz v1, :group_toolbar_no_main_clip

    invoke-virtual {v1, v0}, Landroid/view/ViewGroup;->setClipChildren(Z)V

    invoke-virtual {v1, v0}, Landroid/view/ViewGroup;->setClipToPadding(Z)V

    :group_toolbar_no_main_clip
    iget-object v1, p0, Lorg/chromium/chrome/browser/tasks/tab_management/TabGroupUiToolbarView;->z:Landroid/view/ViewGroup;

    if-eqz v1, :group_toolbar_no_strip_clip

    invoke-virtual {v1, v0}, Landroid/view/ViewGroup;->setClipChildren(Z)V

    invoke-virtual {v1, v0}, Landroid/view/ViewGroup;->setClipToPadding(Z)V

    :group_toolbar_no_strip_clip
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
    layout_anchor + "\n\n    invoke-virtual {p0}, Lorg/chromium/chrome/browser/tasks/tab_management/TabGroupUiToolbarView;->bmodApplyPillGlass()V\n\n    invoke-virtual {p0}, Lorg/chromium/chrome/browser/tasks/tab_management/TabGroupUiToolbarView;->bmodPositionAboveBottom()V",
    1,
)
group_text = on_layout[0] + ".method public final onLayout(ZIIII)V" + layout_body + ".end method" + layout_tail

position_method = """

.method public final bmodApplyPillGlass()V
    .locals 3

    invoke-virtual {p0}, Landroid/view/View;->getResources()Landroid/content/res/Resources;

    move-result-object v0

    invoke-virtual {v0}, Landroid/content/res/Resources;->getConfiguration()Landroid/content/res/Configuration;

    move-result-object v0

    iget v0, v0, Landroid/content/res/Configuration;->uiMode:I

    and-int/lit8 v0, v0, 0x30

    const/16 v1, 0x20

    const/4 v2, 0x0

    if-ne v0, v1, :bmod_group_glass_light

    const/4 v2, 0x1

    :bmod_group_glass_light
    invoke-virtual {p0}, Landroid/view/View;->getResources()Landroid/content/res/Resources;

    move-result-object v0

    invoke-virtual {v0}, Landroid/content/res/Resources;->getDisplayMetrics()Landroid/util/DisplayMetrics;

    move-result-object v0

    iget v0, v0, Landroid/util/DisplayMetrics;->density:F

    const/high16 v1, 0x41b00000

    mul-float/2addr v1, v0

    invoke-static {p0}, Lbmod/Pill;->groupSurface(Landroid/view/View;)V

    const/4 v1, 0x1

    invoke-virtual {p0, v1}, Landroid/view/View;->setClipToOutline(Z)V

    const/4 v0, 0x0

    invoke-virtual {p0, v0}, Landroid/view/ViewGroup;->setClipChildren(Z)V

    invoke-virtual {p0, v0}, Landroid/view/ViewGroup;->setClipToPadding(Z)V

    iget-object v1, p0, Lorg/chromium/chrome/browser/tasks/tab_management/TabGroupUiToolbarView;->y:Landroid/view/ViewGroup;

    if-eqz v1, :bmod_group_no_main_clip

    invoke-virtual {v1, v0}, Landroid/view/ViewGroup;->setClipChildren(Z)V

    invoke-virtual {v1, v0}, Landroid/view/ViewGroup;->setClipToPadding(Z)V

    :bmod_group_no_main_clip
    iget-object v1, p0, Lorg/chromium/chrome/browser/tasks/tab_management/TabGroupUiToolbarView;->z:Landroid/view/ViewGroup;

    if-eqz v1, :bmod_group_no_strip_clip

    invoke-virtual {v1, v0}, Landroid/view/ViewGroup;->setClipChildren(Z)V

    invoke-virtual {v1, v0}, Landroid/view/ViewGroup;->setClipToPadding(Z)V

    :bmod_group_no_strip_clip
    return-void
.end method

.method public final bmodPositionAboveBottom()V
    .locals 8

    iget-boolean v0, p0, Lorg/chromium/chrome/browser/tasks/tab_management/TabGroupUiToolbarView;->bmodGroupHidden:Z

    if-nez v0, :bmod_position_done

    invoke-virtual {p0}, Landroid/view/View;->getRootView()Landroid/view/View;

    move-result-object v0

    const v1, 0x7f01024b

    invoke-virtual {v0, v1}, Landroid/view/View;->findViewById(I)Landroid/view/View;

    move-result-object v1

    if-eqz v1, :bmod_position_done

    invoke-virtual {v1}, Landroid/view/View;->getHeight()I

    move-result v2

    if-lez v2, :bmod_position_done

    invoke-virtual {p0}, Landroid/view/View;->getHeight()I

    move-result v3

    if-lez v3, :bmod_position_done

    const/4 v4, 0x2

    new-array v4, v4, [I

    invoke-virtual {p0, v4}, Landroid/view/View;->getLocationInWindow([I)V

    const/4 v5, 0x1

    aget v6, v4, v5

    add-int/2addr v6, v3

    invoke-virtual {v1, v4}, Landroid/view/View;->getLocationInWindow([I)V

    aget v7, v4, v5

    sub-int/2addr v7, v6

    invoke-virtual {p0}, Landroid/view/View;->getResources()Landroid/content/res/Resources;

    move-result-object v0

    invoke-virtual {v0}, Landroid/content/res/Resources;->getDisplayMetrics()Landroid/util/DisplayMetrics;

    move-result-object v0

    iget v0, v0, Landroid/util/DisplayMetrics;->density:F

    const/high16 v2, 0x41000000

    mul-float/2addr v2, v0

    float-to-int v2, v2

    sub-int/2addr v7, v2

    int-to-float v7, v7

    invoke-virtual {p0}, Landroid/view/View;->getTranslationY()F

    move-result v0

    add-float/2addr v7, v0

    invoke-virtual {p0, v7}, Landroid/view/View;->setTranslationY(F)V

    invoke-virtual {p0}, Landroid/view/View;->getParent()Landroid/view/ViewParent;

    move-result-object v0

    :bmod_clip_parent_loop
    instance-of v1, v0, Landroid/view/ViewGroup;

    if-eqz v1, :bmod_clip_parent_done

    check-cast v0, Landroid/view/ViewGroup;

    const/4 v1, 0x0

    invoke-virtual {v0, v1}, Landroid/view/ViewGroup;->setClipChildren(Z)V

    invoke-virtual {v0, v1}, Landroid/view/ViewGroup;->setClipToPadding(Z)V

    invoke-virtual {v0}, Landroid/view/View;->getParent()Landroid/view/ViewParent;

    move-result-object v0

    if-eqz v0, :bmod_clip_parent_done

    goto :bmod_clip_parent_loop

    :bmod_clip_parent_done
    # Elevate the actual bottom-strip overlay sibling, not only its nested toolbar.
    invoke-virtual {p0}, Landroid/view/View;->getRootView()Landroid/view/View;

    move-result-object v0

    const v1, 0x7f010fc9

    invoke-virtual {v0, v1}, Landroid/view/View;->findViewById(I)Landroid/view/View;

    move-result-object v0

    if-eqz v0, :bmod_container_overlay_done

    invoke-virtual {v0}, Landroid/view/View;->bringToFront()V

    const/high16 v1, 0x41c00000

    invoke-static {v1}, Lbmod/Pill;->dp(F)I

    move-result v1

    int-to-float v1, v1

    invoke-virtual {v0, v1}, Landroid/view/View;->setElevation(F)V

    :bmod_container_overlay_done
    invoke-virtual {p0}, Landroid/view/View;->bringToFront()V

    # The toolbar itself uses the same 4dp elevation as the address pill.
    const/high16 v0, 0x40800000

    invoke-static {v0}, Lbmod/Pill;->dp(F)I

    move-result v0

    int-to-float v0, v0

    invoke-virtual {p0, v0}, Landroid/view/View;->setElevation(F)V

    invoke-virtual {p0}, Landroid/view/View;->getTranslationY()F

    move-result v0

    iput v0, p0, Lorg/chromium/chrome/browser/tasks/tab_management/TabGroupUiToolbarView;->bmodBaseTranslationY:F

    const/4 v0, 0x1

    iput-boolean v0, p0, Lorg/chromium/chrome/browser/tasks/tab_management/TabGroupUiToolbarView;->bmodPositioned:Z

    :bmod_position_done
    return-void
.end method

.method public final animateWithPill(Z)V
    .locals 3

    iget-boolean v0, p0, Lorg/chromium/chrome/browser/tasks/tab_management/TabGroupUiToolbarView;->bmodGroupHidden:Z

    if-eqz p1, :bmod_check_toolbar_show

    if-nez v0, :bmod_animate_already_state

    goto :bmod_animate_check_position

    :bmod_check_toolbar_show
    if-eqz v0, :bmod_animate_already_state

    :bmod_animate_check_position
    iget-boolean v0, p0, Lorg/chromium/chrome/browser/tasks/tab_management/TabGroupUiToolbarView;->bmodPositioned:Z

    if-nez v0, :bmod_animate_ready

    invoke-virtual {p0}, Lorg/chromium/chrome/browser/tasks/tab_management/TabGroupUiToolbarView;->bmodPositionAboveBottom()V

    :bmod_animate_ready
    if-eqz p1, :bmod_animate_show

    const/4 v0, 0x1

    iput-boolean v0, p0, Lorg/chromium/chrome/browser/tasks/tab_management/TabGroupUiToolbarView;->bmodGroupHidden:Z

    const/4 v0, 0x0

    invoke-virtual {p0, v0}, Landroid/view/View;->setClickable(Z)V

    invoke-virtual {p0}, Landroid/view/View;->animate()Landroid/view/ViewPropertyAnimator;

    move-result-object v0

    invoke-virtual {v0}, Landroid/view/ViewPropertyAnimator;->cancel()V

    invoke-virtual {p0}, Landroid/view/View;->animate()Landroid/view/ViewPropertyAnimator;

    move-result-object v0

    iget v1, p0, Lorg/chromium/chrome/browser/tasks/tab_management/TabGroupUiToolbarView;->bmodBaseTranslationY:F

    invoke-static {}, Lbmod/Pill;->hideDist()F

    move-result v2

    add-float/2addr v1, v2

    invoke-virtual {v0, v1}, Landroid/view/ViewPropertyAnimator;->translationY(F)Landroid/view/ViewPropertyAnimator;

    move-result-object v0

    const/4 v1, 0x0

    invoke-virtual {v0, v1}, Landroid/view/ViewPropertyAnimator;->alpha(F)Landroid/view/ViewPropertyAnimator;

    move-result-object v0

    const-wide/16 v1, 0x8c

    invoke-virtual {v0, v1, v2}, Landroid/view/ViewPropertyAnimator;->setDuration(J)Landroid/view/ViewPropertyAnimator;

    move-result-object v0

    sget-object v1, Lbmod/Pill;->EASE:Landroid/animation/TimeInterpolator;

    invoke-virtual {v0, v1}, Landroid/view/ViewPropertyAnimator;->setInterpolator(Landroid/animation/TimeInterpolator;)Landroid/view/ViewPropertyAnimator;

    move-result-object v0

    invoke-virtual {v0}, Landroid/view/ViewPropertyAnimator;->start()V

    return-void

    :bmod_animate_show
    const/4 v0, 0x0

    iput-boolean v0, p0, Lorg/chromium/chrome/browser/tasks/tab_management/TabGroupUiToolbarView;->bmodGroupHidden:Z

    invoke-virtual {p0, v0}, Landroid/view/View;->setVisibility(I)V

    const/4 v1, 0x0

    invoke-virtual {p0, v1}, Landroid/view/View;->setAlpha(F)V

    const/4 v0, 0x1

    invoke-virtual {p0, v0}, Landroid/view/View;->setClickable(Z)V

    invoke-virtual {p0}, Landroid/view/View;->animate()Landroid/view/ViewPropertyAnimator;

    move-result-object v0

    invoke-virtual {v0}, Landroid/view/ViewPropertyAnimator;->cancel()V

    invoke-virtual {p0}, Landroid/view/View;->animate()Landroid/view/ViewPropertyAnimator;

    move-result-object v0

    iget v1, p0, Lorg/chromium/chrome/browser/tasks/tab_management/TabGroupUiToolbarView;->bmodBaseTranslationY:F

    invoke-virtual {v0, v1}, Landroid/view/ViewPropertyAnimator;->translationY(F)Landroid/view/ViewPropertyAnimator;

    move-result-object v0

    const/high16 v1, 0x3f800000

    invoke-virtual {v0, v1}, Landroid/view/ViewPropertyAnimator;->alpha(F)Landroid/view/ViewPropertyAnimator;

    move-result-object v0

    const-wide/16 v1, 0x8c

    invoke-virtual {v0, v1, v2}, Landroid/view/ViewPropertyAnimator;->setDuration(J)Landroid/view/ViewPropertyAnimator;

    move-result-object v0

    sget-object v1, Lbmod/Pill;->EASE:Landroid/animation/TimeInterpolator;

    invoke-virtual {v0, v1}, Landroid/view/ViewPropertyAnimator;->setInterpolator(Landroid/animation/TimeInterpolator;)Landroid/view/ViewPropertyAnimator;

    move-result-object v0

    invoke-virtual {v0}, Landroid/view/ViewPropertyAnimator;->start()V

    return-void

    :bmod_animate_already_state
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
scroll_anchor = "    sput v0, Lbmod/Pill;->sLastY:F"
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

    const/high16 v0, 0x40800000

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
if "bmodPositionAboveBottom()V" not in group_check or "getLocationInWindow([I)V" not in group_check:
    raise SystemExit("Group strip is not aligned above the live BottomContainer")
if "const v1, 0x7f010fc9" not in group_check or "setElevation(F)V" not in group_check:
    raise SystemExit("Outer tab_group_ui_container is not elevated above BottomContainer")
if "animateWithPill(Z)V" not in group_check or "->hideDist()F" not in group_check:
    raise SystemExit("Group strip does not share the omnibox hide distance")
pill_check = pill_smali.read_text(encoding="utf-8")
if pill_check.count("invoke-static {v3}, Lbmod/Pill;->groupToolbar(Z)V") != 2:
    raise SystemExit("Pill hide and show transitions are not both linked to the group strip")
for transition in ("hideByScroll()V", "showByScroll()V"):
    method_parts = pill_check.split(".method static " + transition, 1)
    if len(method_parts) != 2 or "Lbmod/Pill;->groupToolbar(Z)V" not in method_parts[1].split(".end method", 1)[0]:
        raise SystemExit("Group toolbar is not driven by the bottom-controls " + transition + " transition")
scroll_method_check = pill_check.split(".method public static onScroll(FF)V", 1)
if len(scroll_method_check) != 2:
    raise SystemExit("Pill.onScroll was not found")
scroll_method_body = scroll_method_check[1].split(".end method", 1)[0]
if "Lbmod/Pill;->pageScrollY()I" not in scroll_method_body or "Lbmod/Pill;->hideByScroll()V" not in scroll_method_body or "Lbmod/Pill;->showByScroll()V" not in scroll_method_body:
    raise SystemExit("Real page-scroll state is not connected to the shared hide/show transitions")
if ".method public static groupSurface(Landroid/view/View;)V" not in pill_check or "Lbmod/Pill;->groupSurface(Landroid/view/View;)V" not in group_check:
    raise SystemExit("Exact address-pill surface recipe is not applied to the group toolbar")
if "Lbmod/Pill;->groupToolbarStyle()V" not in pill_check:
    raise SystemExit("Group-toolbar style is not refreshed after theme changes")
theme_check = pill_check.split(".method static theme()V", 1)
if len(theme_check) != 2 or "Lbmod/Pill;->groupToolbarStyle()V" not in theme_check[1].split(".end method", 1)[0]:
    raise SystemExit("Pill.theme does not reapply the exact address-pill style to the group toolbar")
favicon_check = favicon_layout.read_text(encoding="utf-8")
if 'n0:scaleType="centerInside"' not in favicon_check or 'n0:clipToOutline="true"' in favicon_check:
    raise SystemExit("Favicon is stretched or clipped to an oval")

# Keep the stock 24dp close glyph at its intrinsic size, centered in the
# original 48dp circular hit target. The previous centerInside + 15dp padding
# squeezed the drawable into an 18dp content box and did not fix alignment.
card = LAYOUT / "APKTOOL_RENAMED_0x7f0e049a.xml"
card_data = card.read_text(encoding="utf-8")
action_pattern = re.compile(r'<ImageView(?=[^>]*n1:id="@id/action_button")[^>]*/>')
action_matches = action_pattern.findall(card_data)
if len(action_matches) != 1:
    raise SystemExit(f"{card}: expected one action_button ImageView, found {len(action_matches)}")
action_view = action_matches[0]
action_fixed = action_view
action_fixed = re.sub(r' n1:scaleType="[^"]+"', '', action_fixed)
action_fixed = re.sub(r' n1:padding="[^"]+"', '', action_fixed)
action_fixed = re.sub(r' n1:cropToPadding="[^"]+"', '', action_fixed)
action_fixed = action_fixed.replace(
    'n1:id="@id/action_button"',
    'n1:id="@id/action_button" n1:scaleType="center" n1:padding="0.0dp" n1:cropToPadding="false"',
    1,
)
if action_fixed == action_view:
    raise SystemExit(f"{card}: close-button geometry was not changed")
card.write_text(card_data.replace(action_view, action_fixed, 1), encoding="utf-8")

# The card close button image is assigned programmatically in TabGridView.s().
# E==2 is the close action; replace only its drawable, not the 48dp hit target.
tab_grid = Path(
    "work/dec/smali_classes5/org/chromium/chrome/browser/tasks/tab_management/TabGridView.smali"
)
tab_grid_data = tab_grid.read_text(encoding="utf-8")
close_action_method = tab_grid_data.split(".method public final s()V", 1)
if len(close_action_method) != 2:
    raise SystemExit("TabGridView.s() action-icon method was not found")
close_action_body, close_action_tail = close_action_method[1].split(".end method", 1)
old_close_drawable = "const v5, 0x7f090563"
if close_action_body.count(old_close_drawable) != 1:
    raise SystemExit("TabGridView close-action drawable reference changed or is ambiguous")
close_action_body = close_action_body.replace(
    old_close_drawable, "const v5, 0x7f090a27", 1
)
tab_grid_data = (
    close_action_method[0]
    + ".method public final s()V"
    + close_action_body
    + ".end method"
    + close_action_tail
)
tab_grid.write_text(tab_grid_data, encoding="utf-8")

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
if 'bmodApplyPanelStyle()V' not in dialog_smali_check or 'Lbmod/Pill;->glass(Landroid/view/View;ZF)V' not in dialog_smali_check:
    raise SystemExit("Runtime dialog glass panel re-application is missing")
toolbar = 'n0:id="@id/tab_grid_dialog_toolbar_container"'
grid = 'n0:id="@id/tab_grid_dialog_recycler_view_container"'
if check.index(toolbar) >= check.index(grid) or 'n0:layout_below="@id/tab_grid_dialog_toolbar_container"' not in check:
    raise SystemExit("Expanded group grid is not positioned below its toolbar")

card_check = card.read_text(encoding="utf-8")
if 'n1:id="@id/action_button" n1:scaleType="center" n1:padding="0.0dp" n1:cropToPadding="false"' not in card_check:
    raise SystemExit("Close button hit target was unexpectedly changed")
tab_grid_check = tab_grid.read_text(encoding="utf-8")
close_action_check = tab_grid_check.split(".method public final s()V", 1)
if len(close_action_check) != 2 or "const v5, 0x7f090a27" not in close_action_check[1].split(".end method", 1)[0]:
    raise SystemExit("TabGridView close action does not use the symmetric bmod_tab_close drawable")
if not Path("work/dec/res/drawable/bmod_tab_close.xml").is_file():
    raise SystemExit("Symmetric tab close vector drawable is missing")
settings_check = settings_xml.read_text(encoding="utf-8")
if 'android:key="bmod_icon"' not in settings_check or 'android:title="Настройки мода"' not in settings_check:
    raise SystemExit("Launcher icon picker is not present in the mod settings category")

logic = Path("work/dec/smali_classes6/avj.smali").read_text(encoding="utf-8")
method = logic.split(".method public final M(Landroidx/recyclerview/widget/GridLayoutManager;I)Z", 1)
if len(method) != 2 or "const/4 v3, 0x2" not in method[1].split(".end method", 1)[0]:
    raise SystemExit("Could not verify the two-column phone grid configuration")

stack_method = TABS.read_text(encoding="utf-8").split(".method public static stack(", 1)[1].split(".end method", 1)[0]
if "iput-boolean v1, v0, Landroidx/recyclerview/widget/LinearLayoutManager;->v:Z" not in stack_method:
    raise SystemExit("RecyclerView reverse-layout flag was not disabled")
if "iput-boolean v1, v0, Landroidx/recyclerview/widget/LinearLayoutManager;->w:Z" in stack_method:
    raise SystemExit("Refusing to write final stack-from-end field LinearLayoutManager.w")

print("Expanded group: restored shared panel; tab toolbar overlay raised above BottomContainer with address-pill surface; custom symmetric close glyph; launcher icon picker added under Mod Settings; two-column grid below header.")
