#!/usr/bin/env python3
"""Move Brave's address bar only while the tab-group screen is showing."""
from pathlib import Path
import re
import sys

root = Path(sys.argv[1] if len(sys.argv) > 1 else "decoded")
candidates = []
for path in root.glob("smali*/**/yt2.smali"):
    data = path.read_text(encoding="utf-8")
    if re.search(r"^\.class .* Lp000/yt2;", data, re.M):
        candidates.append((path, data))

if len(candidates) != 1:
    raise SystemExit(f"Expected exactly one smali class Lp000/yt2;, found {len(candidates)}")

path, data = candidates[0]
signature = ".method public final m26414c(Ljava/util/List;)V"
start = data.find(signature)
if start < 0:
    raise SystemExit("TabGroupUiCoordinator.m26414c(List) lifecycle method not found")
end = data.find(".end method", start)
if end < 0:
    raise SystemExit("Unterminated m26414c method")
method = data[start:end]
marker = "Lcom/brave/browser/mod/GroupAddressBarOffset;->apply"
if marker in method:
    raise SystemExit("Address-bar lifecycle hook already installed")

registers = re.search(r"^\s*\.(?:locals|registers)\s+\d+\s*$", method, re.M)
if not registers:
    raise SystemExit("Could not locate m26414c register declaration")
insert_at = registers.end()
hook = "\n    invoke-static {p0, p1}, Lcom/brave/browser/mod/GroupAddressBarOffset;->apply(Lp000/yt2;Ljava/util/List;)V"
method = method[:insert_at] + hook + method[insert_at:]
data = data[:start] + method + data[end:]
path.write_text(data, encoding="utf-8")

smali_root = path.parents[len(path.parts) - len(root.parts) - 1] if False else None
# Put the helper alongside the app's primary smali tree; cross-dex references are supported.
tree = path.parts[len(root.parts)]
helper = root / tree / "com/brave/browser/mod/GroupAddressBarOffset.smali"
helper.parent.mkdir(parents=True, exist_ok=True)
helper.write_text(r""".class public final Lcom/brave/browser/mod/GroupAddressBarOffset;
.super Ljava/lang/Object;

.method public static apply(Lp000/yt2;Ljava/util/List;)V
    .locals 5

    if-eqz p0, :done
    iget-object v0, p0, Lp000/yt2;->f75588y:Lorg/chromium/chrome/browser/tasks/tab_management/TabGroupUiToolbarView;
    if-eqz v0, :done

    invoke-virtual {v0}, Landroid/view/View;->getRootView()Landroid/view/View;
    move-result-object v1
    const v2, 0x7f01091e
    invoke-virtual {v1, v2}, Landroid/view/View;->findViewById(I)Landroid/view/View;
    move-result-object v1
    if-eqz v1, :done

    const/4 v2, 0x0
    if-eqz p1, :apply
    invoke-interface {p1}, Ljava/util/List;->isEmpty()Z
    move-result v3
    if-nez v3, :apply

    invoke-virtual {v1}, Landroid/view/View;->getResources()Landroid/content/res/Resources;
    move-result-object v3
    invoke-virtual {v3}, Landroid/content/res/Resources;->getDisplayMetrics()Landroid/util/DisplayMetrics;
    move-result-object v3
    iget v3, v3, Landroid/util/DisplayMetrics;->density:F
    const/high16 v4, 0xc2600000
    mul-float/2addr v4, v3
    move v2, v4

    :apply
    invoke-virtual {v1, v2}, Landroid/view/View;->setTranslationY(F)V

    :done
    return-void
.end method
""", encoding="utf-8")
print(f"Patched {path}; added group-only address-bar offset helper at {helper}")
