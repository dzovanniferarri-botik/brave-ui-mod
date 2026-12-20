#!/usr/bin/env python3
"""Patch the Brave 1.97.56 mod's launcher-icon preview.

The APK already contains a Settings entry, two launcher aliases, and the code
that toggles those aliases. Both preview rows accidentally used ic_launcher.
Point the "original" row at the original adaptive icon resource instead.
"""
from pathlib import Path
import re
import sys
import xml.etree.ElementTree as ET

root = Path(sys.argv[1] if len(sys.argv) > 1 else "decoded")

# Resolve the app's original launcher icon from its decoded manifest and
# public resource table rather than hard-coding a resource ID.
manifest = ET.parse(root / "AndroidManifest.xml").getroot()
app = manifest.find("application")
if app is None:
    raise SystemExit("Manifest has no application element")
android_ns = "{http://schemas.android.com/apk/res/android}"
icon_ref = app.attrib.get(android_ns + "icon")
icon_match = re.fullmatch(r"@(?:(mipmap|drawable)/)?([A-Za-z0-9_]+)", icon_ref or "")
if not icon_match:
    raise SystemExit(f"Cannot resolve original app icon reference: {icon_ref!r}")
icon_type, icon_name = icon_match.groups()
if icon_type is None:
    icon_type = "mipmap"
public_xml = ET.parse(root / "res/values/public.xml").getroot()
resource_id = None
for item in public_xml.findall("public"):
    if item.attrib.get("type") == icon_type and item.attrib.get("name") == icon_name:
        resource_id = item.attrib.get("id")
        break
if not resource_id:
    raise SystemExit(f"Original launcher icon {icon_type}/{icon_name} missing from public.xml")

candidates = list(root.glob("smali*/bmod/Ic.smali"))
if len(candidates) != 1:
    raise SystemExit(f"Expected exactly one bmod/Ic.smali, found {len(candidates)}")
path = candidates[0]
lines = path.read_text(encoding="utf-8").splitlines()

marker = next((i for i, line in enumerate(lines) if '"Оригинальная иконка"' in line), None)
if marker is None:
    raise SystemExit("Could not locate the original-icon preview row")

invoke = next((i for i in range(marker + 1, min(marker + 24, len(lines)))
               if "Lbmod/Ic;->row(" in lines[i]), None)
if invoke is None:
    raise SystemExit("Could not locate row() invocation for the original icon")

match = re.search(r'invoke-static(?:/range)?\s+\{([^}]*)\},\s*Lbmod/Ic;->row\(', lines[invoke])
if not match:
    raise SystemExit("Could not parse original-icon row() arguments")

raw_args = match.group(1).strip()
range_match = re.fullmatch(r"([vp])([0-9]+)\s*\.\.\s*([vp])([0-9]+)", raw_args)
if range_match:
    prefix_a, first, prefix_b, last = range_match.groups()
    if prefix_a != prefix_b:
        raise SystemExit("Unexpected mixed-register invoke range")
    start, end = int(first), int(last)
    args = [f"{prefix_a}{i}" for i in range(start, end + 1)]
else:
    args = [item.strip() for item in raw_args.split(",")]
if len(args) != 9:
    raise SystemExit(f"Unexpected row() argument count: {len(args)} ({raw_args})")
icon_register = args[5]
reg = re.escape(icon_register)

assignment = None
for i in range(invoke - 1, marker, -1):
    if re.search(rf'\bconst(?:/4|/16)?\s+{reg},\s+0x[0-9a-fA-F]+\b', lines[i]):
        assignment = i
        break
if assignment is None:
    raise SystemExit(f"Could not find resource-id constant for register {icon_register}")

old = lines[assignment]
lines[assignment] = re.sub(
    rf'(\bconst(?:/4|/16)?\s+{reg},\s*)0x[0-9a-fA-F]+',
    rf'\g<1>0x7f090a23',
    old,
)
if lines[assignment] == old:
    raise SystemExit("Resource-id replacement did not change the smali instruction")

path.write_text("\n".join(lines) + "\n", encoding="utf-8")
print(f"Patched {path}: original icon preview now uses {icon_type}/{icon_name} ({resource_id})")
