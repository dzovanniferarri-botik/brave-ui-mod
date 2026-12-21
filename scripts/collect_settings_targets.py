#!/usr/bin/env python3
"""Collect settings resources and listener implementations for safe icon-picker work."""
from pathlib import Path
import re
import shutil
import sys

root = Path(sys.argv[1] if len(sys.argv) > 1 else "decoded")
out = Path(sys.argv[2] if len(sys.argv) > 2 else "report/settings-targets")
out.mkdir(parents=True, exist_ok=True)

targets = [
    root / "AndroidManifest.xml",
    root / "res/xml/APKTOOL_RENAMED_0x7f180024.xml",
    root / "res/values/public.xml",
]
for target in targets:
    if target.is_file():
        shutil.copy2(target, out / target.name)

matches = list(root.glob("smali*/org/chromium/chrome/browser/settings/BraveTabsAndTabGroupsSettings.smali"))
if len(matches) != 1:
    raise SystemExit(f"Expected one BraveTabsAndTabGroupsSettings.smali, found {len(matches)}")
shutil.copy2(matches[0], out / matches[0].name)

# The existing tab toggles reveal the app's exact obfuscated Preference listener API.
for smali_root in root.glob("smali*"):
    for name in ("qu2.smali", "pu2.smali", "gdf.smali"):
        for path in smali_root.rglob(name):
            dest = out / "listener-smali" / smali_root.name / path.relative_to(smali_root)
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(path, dest)
    pref = smali_root / "androidx/preference/Preference.smali"
    if pref.is_file():
        dest = out / "listener-smali" / smali_root.name / "Preference.smali"
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(pref, dest)

# Preserve launcher icon preview resources, including the alias's exact icon resource.
resource_ids = set()
public = root / "res/values/public.xml"
if public.is_file():
    text = public.read_text(encoding="utf-8", errors="replace")
    for m in re.finditer(r'<public type="drawable" name="([^"]+)" id="0x7f090a23"\s*/>', text):
        resource_ids.add(m.group(1))
resource_ids.update(("ic_launcher", "ic_launcher_round"))
for folder in (root / "res/drawable", root / "res/drawable-nodpi", root / "res/mipmap", root / "res/mipmap-anydpi-v26"):
    if folder.exists():
        for path in folder.iterdir():
            if path.is_file() and (path.stem in resource_ids or any(token in path.name.lower() for token in ("brave", "launcher", "icon"))):
                shutil.copy2(path, out / path.name)

print("Collected settings fragment, manifest, launcher icon resources, Preference.smali and existing listener implementations.")
