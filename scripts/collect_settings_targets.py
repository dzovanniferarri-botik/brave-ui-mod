#!/usr/bin/env python3
"""Collect the exact decoded settings resources needed for a safe icon-picker patch."""
from pathlib import Path
import shutil
import sys

root = Path(sys.argv[1] if len(sys.argv) > 1 else "decoded")
out = Path(sys.argv[2] if len(sys.argv) > 2 else "report/settings-targets")
out.mkdir(parents=True, exist_ok=True)

targets = [
    root / "AndroidManifest.xml",
    root / "res/xml/APKTOOL_RENAMED_0x7f180024.xml",
]
for target in targets:
    if target.is_file():
        shutil.copy2(target, out / target.name)

matches = list(root.glob("smali*/org/chromium/chrome/browser/settings/BraveTabsAndTabGroupsSettings.smali"))
if len(matches) != 1:
    raise SystemExit(f"Expected one BraveTabsAndTabGroupsSettings.smali, found {len(matches)}")
shutil.copy2(matches[0], out / matches[0].name)

# Preserve resource files referenced by the two launcher aliases for icon previews.
for folder in (root / "res/drawable", root / "res/drawable-nodpi", root / "res/mipmap", root / "res/mipmap-anydpi-v26"):
    if folder.exists():
        for path in folder.iterdir():
            if path.is_file() and any(token in path.name.lower() for token in ("brave", "launcher", "icon")):
                shutil.copy2(path, out / path.name)

print("Collected settings fragment smali, tabs settings XML, manifest and candidate launcher icon resources.")
