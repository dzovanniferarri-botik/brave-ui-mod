#!/usr/bin/env python3
"""Add a persistent launcher-icon selector backed by the APK's existing aliases."""
from pathlib import Path
import re
import sys

root = Path(sys.argv[1] if len(sys.argv) > 1 else "decoded")
settings_xml = root / "res/xml/APKTOOL_RENAMED_0x7f180024.xml"
settings_smali = root / "smali/org/chromium/chrome/browser/settings/BraveTabsAndTabGroupsSettings.smali"
if not settings_smali.exists():
    matches = list(root.glob("smali*/org/chromium/chrome/browser/settings/BraveTabsAndTabGroupsSettings.smali"))
    if len(matches) != 1:
        raise SystemExit(f"Expected one BraveTabsAndTabGroupsSettings.smali, found {len(matches)}")
    settings_smali = matches[0]
if not settings_xml.is_file():
    raise SystemExit(f"Settings XML missing: {settings_xml}")

xml = settings_xml.read_text(encoding="utf-8")
if 'key="mod_app_icon"' not in xml:
    anchor = re.search(r'<PreferenceCategory[^>]*key="tabs_section"[^>]*/>', xml)
    if not anchor:
        raise SystemExit("Could not locate tabs settings category")
    additions = '''
    <PreferenceCategory n13:title="Иконка браузера" n13:key="mod_icon_section"
      xmlns:n13="http://schemas.android.com/apk/res/android" />
    <androidx.preference.ListPreference n14:title="Иконка ярлыка" n14:dialogTitle="Выберите иконку браузера" n14:summary="Изменяет значок приложения на рабочем столе" n14:key="mod_app_icon" n14:entries="@array/brave_mod_icon_entries" n14:entryValues="@array/brave_mod_icon_values" n14:defaultValue="alternate" n14:icon="@drawable/ic_launcher"
      xmlns:n14="http://schemas.android.com/apk/res/android" />
'''
    xml = xml[:anchor.end()] + additions + xml[anchor.end():]
    settings_xml.write_text(xml, encoding="utf-8")

values = root / "res/values/brave_mod_icon_picker.xml"
values.parent.mkdir(parents=True, exist_ok=True)
values.write_text('''<?xml version="1.0" encoding="utf-8"?>
<resources>
    <string-array name="brave_mod_icon_entries">
        <item>Brave — альтернативная</item>
        <item>Brave — оригинальная</item>
    </string-array>
    <string-array name="brave_mod_icon_values">
        <item>alternate</item>
        <item>original</item>
    </string-array>
</resources>
''', encoding="utf-8")

# Lgdf is the exact obfuscated Preference.OnPreferenceChangeListener interface
# used by this Brave build; its method is J1(Preference,Object):boolean.
listener_roots = [p.parent for p in root.glob("smali*/gdf.smali")]
if len(listener_roots) != 1:
    raise SystemExit(f"Expected one smali gdf interface, found {len(listener_roots)}")
listener_dir = listener_roots[0] / "org/chromium/chrome/browser/settings"
listener_dir.mkdir(parents=True, exist_ok=True)
listener = listener_dir / "BraveIconPreferenceChangeListener.smali"
listener.write_text('''.class public final Lorg/chromium/chrome/browser/settings/BraveIconPreferenceChangeListener;
.super Ljava/lang/Object;
.implements Lgdf;

.field private final a:Landroid/content/Context;

.method public constructor <init>(Landroid/content/Context;)V
    .locals 0

    invoke-direct {p0}, Ljava/lang/Object;-><init>()V
    iput-object p1, p0, Lorg/chromium/chrome/browser/settings/BraveIconPreferenceChangeListener;->a:Landroid/content/Context;
    return-void
.end method

.method public final J1(Landroidx/preference/Preference;Ljava/lang/Object;)Z
    .locals 7

    iget-object v0, p0, Lorg/chromium/chrome/browser/settings/BraveIconPreferenceChangeListener;->a:Landroid/content/Context;
    invoke-virtual {p2}, Ljava/lang/Object;->toString()Ljava/lang/String;
    move-result-object v1
    const-string v2, "original"
    invoke-virtual {v2, v1}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z
    move-result v2
    if-eqz v2, :use_alternate

    const-string v3, "com.brave.browser.IconOrig"
    const-string v4, "com.brave.browser.IconAlt"
    goto :names_ready

    :use_alternate
    const-string v3, "com.brave.browser.IconAlt"
    const-string v4, "com.brave.browser.IconOrig"

    :names_ready
    invoke-virtual {v0}, Landroid/content/Context;->getPackageManager()Landroid/content/pm/PackageManager;
    move-result-object v5
    invoke-virtual {v0}, Landroid/content/Context;->getPackageName()Ljava/lang/String;
    move-result-object v1

    # Enable the requested launcher alias before disabling the previous one.
    new-instance v2, Landroid/content/ComponentName;
    invoke-direct {v2, v1, v3}, Landroid/content/ComponentName;-><init>(Ljava/lang/String;Ljava/lang/String;)V
    const/4 v3, 0x1
    const/4 v6, 0x1
    invoke-virtual {v5, v2, v3, v6}, Landroid/content/pm/PackageManager;->setComponentEnabledSetting(Landroid/content/ComponentName;II)V

    new-instance v2, Landroid/content/ComponentName;
    invoke-direct {v2, v1, v4}, Landroid/content/ComponentName;-><init>(Ljava/lang/String;Ljava/lang/String;)V
    const/4 v3, 0x2
    invoke-virtual {v5, v2, v3, v6}, Landroid/content/pm/PackageManager;->setComponentEnabledSetting(Landroid/content/ComponentName;II)V

    const/4 v0, 0x1
    return v0
.end method
''', encoding="utf-8")

# Attach the callback to the ListPreference in the settings fragment.
smali = settings_smali.read_text(encoding="utf-8")
method_start = smali.find(".method public final d5(Ljava/lang/String;Landroid/os/Bundle;)V")
if method_start < 0:
    raise SystemExit("Could not locate settings initialization method d5")
method_end = smali.find(".end method", method_start)
method = smali[method_start:method_end]
if 'const-string v6, "mod_app_icon"' not in method:
    method = method.replace("    .locals 6", "    .locals 9", 1)
    hook_anchor = "    invoke-static {p0, p2}, Lwph;->a(Lxdf;I)V"
    if hook_anchor not in method:
        raise SystemExit("Could not locate preference XML inflation anchor")
    hook = '''    invoke-static {p0, p2}, Lwph;->a(Lxdf;I)V

    const-string v6, "mod_app_icon"
    invoke-virtual {p0, v6}, Lxdf;->Z4(Ljava/lang/CharSequence;)Landroidx/preference/Preference;
    move-result-object v6
    if-eqz v6, :icon_listener_done
    new-instance v7, Lorg/chromium/chrome/browser/settings/BraveIconPreferenceChangeListener;
    invoke-virtual {p0}, Landroidx/fragment/app/Fragment;->getContext()Landroid/content/Context;
    move-result-object v8
    invoke-direct {v7, v8}, Lorg/chromium/chrome/browser/settings/BraveIconPreferenceChangeListener;-><init>(Landroid/content/Context;)V
    iput-object v7, v6, Landroidx/preference/Preference;->y:Lgdf;
    :icon_listener_done
'''
    method = method.replace(hook_anchor, hook, 1)
    smali = smali[:method_start] + method + smali[method_end:]
    settings_smali.write_text(smali, encoding="utf-8")

print("Added persistent launcher icon selector and PackageManager alias switching (original/alternate).")
