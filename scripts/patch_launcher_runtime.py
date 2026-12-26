#!/usr/bin/env python3
"""Harden the six-choice Brave launcher icon picker after its source injection."""
from pathlib import Path
import re

IC = Path("work/dec/smali_classes6/bmod/Ic.smali")


def replace_method(data: str, signature: str, replacement: str) -> str:
    pattern = re.compile(
        r"(?ms)^\.method [^\n]*" + re.escape(signature) + r"\n.*?^\.end method\s*"
    )
    updated, count = pattern.subn(replacement.rstrip() + "\n\n", data, count=1)
    if count != 1:
        raise SystemExit(f"Ic.smali: expected one method {signature}, found {count}")
    return updated


FIND_ACTIVITY = """.method static findActivity(Landroid/content/Context;)Landroid/app/Activity;
    .locals 3

    move-object v0, p0
    const/4 v1, 0x0

    :find_activity_loop
    if-eqz v0, :find_activity_none

    instance-of v2, v0, Landroid/app/Activity;
    if-eqz v2, :find_activity_wrapper

    check-cast v0, Landroid/app/Activity;
    return-object v0

    :find_activity_wrapper
    instance-of v2, v0, Landroid/content/ContextWrapper;
    if-eqz v2, :find_activity_none

    check-cast v0, Landroid/content/ContextWrapper;
    invoke-virtual {v0}, Landroid/content/ContextWrapper;->getBaseContext()Landroid/content/Context;
    move-result-object v0

    add-int/lit8 v1, v1, 0x1
    const/16 v2, 0x10
    if-ge v1, v2, :find_activity_none

    goto :find_activity_loop

    :find_activity_none
    const/4 v0, 0x0
    return-object v0
.end method"""

APPLY_VARIANT = """.method public static applyVariant(Landroid/content/Context;I)Z
    .locals 12

    const/4 v6, 0x6
    if-ltz p1, :variant_invalid
    if-ge p1, v6, :variant_invalid

    new-array v1, v6, [Landroid/content/ComponentName;
    new-array v2, v6, [I

    const/4 v9, 0x0
    const/4 v10, 0x0
    const/4 v7, 0x1

    :try_start_variant_apply
    invoke-virtual {p0}, Landroid/content/Context;->getPackageManager()Landroid/content/pm/PackageManager;
    move-result-object v9

    :variant_save_state
    if-ge v10, v6, :variant_states_saved

    invoke-static {p0, v10}, Lbmod/Ic;->variantComponent(Landroid/content/Context;I)Landroid/content/ComponentName;
    move-result-object v4

    aput-object v4, v1, v10

    invoke-virtual {v9, v4}, Landroid/content/pm/PackageManager;->getComponentEnabledSetting(Landroid/content/ComponentName;)I
    move-result v5

    aput v5, v2, v10

    add-int/lit8 v10, v10, 0x1
    goto :variant_save_state

    :variant_states_saved
    aget-object v4, v1, p1
    const/4 v5, 0x1
    invoke-virtual {v9, v4, v5, v7}, Landroid/content/pm/PackageManager;->setComponentEnabledSetting(Landroid/content/ComponentName;II)V

    const/4 v3, 0x0

    :variant_disable_others
    if-ge v3, v6, :variant_verify

    if-eq v3, p1, :variant_disable_next

    aget-object v4, v1, v3
    const/4 v5, 0x2
    invoke-virtual {v9, v4, v5, v7}, Landroid/content/pm/PackageManager;->setComponentEnabledSetting(Landroid/content/ComponentName;II)V

    :variant_disable_next
    add-int/lit8 v3, v3, 0x1
    goto :variant_disable_others

    :variant_verify
    const/4 v3, 0x0

    :variant_verify_loop
    if-ge v3, v6, :variant_success

    aget-object v4, v1, v3
    invoke-virtual {v9, v4}, Landroid/content/pm/PackageManager;->getComponentEnabledSetting(Landroid/content/ComponentName;)I
    move-result v5

    if-ne v3, p1, :variant_expect_disabled

    const/4 v8, 0x1
    if-ne v5, v8, :variant_state_mismatch
    goto :variant_verify_next

    :variant_expect_disabled
    const/4 v8, 0x2
    if-ne v5, v8, :variant_state_mismatch

    :variant_verify_next
    add-int/lit8 v3, v3, 0x1
    goto :variant_verify_loop

    :variant_state_mismatch
    new-instance v0, Ljava/lang/IllegalStateException;
    const-string v8, "Launcher alias state verification failed"
    invoke-direct {v0, v8}, Ljava/lang/IllegalStateException;-><init>(Ljava/lang/String;)V
    throw v0

    :variant_success
    :try_end_variant_apply
    .catch Ljava/lang/Throwable; {:try_start_variant_apply .. :try_end_variant_apply} :variant_apply_failed

    const-string v8, "Иконка обновлена. Рабочему столу может понадобиться несколько секунд."
    const/4 v11, 0x1
    invoke-static {p0, v8, v11}, Landroid/widget/Toast;->makeText(Landroid/content/Context;Ljava/lang/CharSequence;I)Landroid/widget/Toast;
    move-result-object v8
    invoke-virtual {v8}, Landroid/widget/Toast;->show()V

    const/4 v0, 0x1
    return v0

    :variant_apply_failed
    move-exception v0

    const-string v11, "BMOD_ICON"
    const-string v8, "Alias switch failed; restoring previous component states"
    invoke-static {v11, v8, v0}, Landroid/util/Log;->e(Ljava/lang/String;Ljava/lang/String;Ljava/lang/Throwable;)I

    if-eqz v9, :variant_failure_toast

    const/4 v3, 0x0

    :variant_rollback_loop
    if-ge v3, v10, :variant_failure_toast

    aget-object v4, v1, v3
    aget v5, v2, v3

    :try_start_variant_rollback
    invoke-virtual {v9, v4, v5, v7}, Landroid/content/pm/PackageManager;->setComponentEnabledSetting(Landroid/content/ComponentName;II)V
    :try_end_variant_rollback
    .catch Ljava/lang/Throwable; {:try_start_variant_rollback .. :try_end_variant_rollback} :variant_rollback_ignore

    goto :variant_rollback_next

    :variant_rollback_ignore
    move-exception v8
    const-string v11, "BMOD_ICON"
    const-string v8, "Failed to restore one launcher alias"
    invoke-static {v11, v8}, Landroid/util/Log;->e(Ljava/lang/String;Ljava/lang/String;)I

    :variant_rollback_next
    add-int/lit8 v3, v3, 0x1
    goto :variant_rollback_loop

    :variant_failure_toast
    const-string v8, "Не удалось сменить иконку. Предыдущее состояние восстановлено."
    const/4 v11, 0x1
    invoke-static {p0, v8, v11}, Landroid/widget/Toast;->makeText(Landroid/content/Context;Ljava/lang/CharSequence;I)Landroid/widget/Toast;
    move-result-object v8
    invoke-virtual {v8}, Landroid/widget/Toast;->show()V

    const/4 v0, 0x0
    return v0

    :variant_invalid
    const-string v8, "Неизвестный вариант иконки"
    const/4 v11, 0x1
    invoke-static {p0, v8, v11}, Landroid/widget/Toast;->makeText(Landroid/content/Context;Ljava/lang/CharSequence;I)Landroid/widget/Toast;
    move-result-object v8
    invoke-virtual {v8}, Landroid/widget/Toast;->show()V
    const/4 v0, 0x0
    return v0
.end method"""

APPLY_WRAPPER = """.method public static apply(Landroid/content/Context;Z)V
    .locals 1

    if-eqz p1, :apply_original
    const/4 v0, 0x1
    goto :apply_dispatch

    :apply_original
    const/4 v0, 0x0

    :apply_dispatch
    invoke-static {p0, v0}, Lbmod/Ic;->applyVariant(Landroid/content/Context;I)Z
    move-result v0
    return-void
.end method"""

ON_CLICK = """.method public onClick(Landroid/view/View;)V
    .locals 2

    :try_start_click
    iget v0, p0, Lbmod/Ic;->mode:I

    const/4 v1, 0x6
    if-ne v0, v1, :click_apply_variant

    goto :click_dismiss

    :click_apply_variant
    iget-object v1, p0, Lbmod/Ic;->ctx:Landroid/content/Context;
    invoke-static {v1, v0}, Lbmod/Ic;->applyVariant(Landroid/content/Context;I)Z
    move-result v0

    if-eqz v0, :click_keep_open

    :click_dismiss
    iget-object v0, p0, Lbmod/Ic;->dlg:Landroid/app/Dialog;
    invoke-virtual {v0}, Landroid/app/Dialog;->dismiss()V

    :try_end_click
    .catch Ljava/lang/Throwable; {:try_start_click .. :try_end_click} :click_catch

    return-void

    :click_keep_open
    return-void

    :click_catch
    move-exception v0
    const-string v1, "BMOD_ICON"
    const-string v0, "Picker row click failed"
    invoke-static {v1, v0}, Landroid/util/Log;->e(Ljava/lang/String;Ljava/lang/String;)I
    return-void
.end method"""


def patch_show_context(data: str) -> str:
    signature = ".method public static show(Landroid/content/Context;)V"
    parts = data.split(signature, 1)
    if len(parts) != 2:
        raise SystemExit("Ic.smali: show(Context) is missing")
    method, rest = parts[1].split(".end method", 1)
    if "findActivity(Landroid/content/Context;)Landroid/app/Activity;" not in data:
        anchor = ".method public static show(Landroid/content/Context;)V"
        data = data.replace(anchor, FIND_ACTIVITY + "\n\n" + anchor, 1)
        parts = data.split(signature, 1)
        method, rest = parts[1].split(".end method", 1)
    method = method.replace(".locals 14", ".locals 15", 1)
    if ".locals 15" not in method:
        raise SystemExit("Ic.show: expected original 14 local registers")
    if "move-object v14, p0" not in method:
        anchor = "    :try_start_0"
        if anchor not in method:
            raise SystemExit("Ic.show: initial try block not found")
        bridge = """    move-object v14, p0

    invoke-static {p0}, Lbmod/Ic;->findActivity(Landroid/content/Context;)Landroid/app/Activity;
    move-result-object v0

    if-eqz v0, :icon_picker_no_activity

    move-object p0, v0

    :try_start_0"""
        method = method.replace(anchor, bridge, 1)
        no_activity = """
    :icon_picker_no_activity
    const-string v1, "BMOD_ICON"
    const-string v2, "No Activity context found for icon picker"
    invoke-static {v1, v2}, Landroid/util/Log;->e(Ljava/lang/String;Ljava/lang/String;)I

    :try_start_no_activity_toast
    const-string v1, "Не удалось открыть окно иконки: нет Activity"
    const/4 v2, 0x1
    invoke-static {v14, v1, v2}, Landroid/widget/Toast;->makeText(Landroid/content/Context;Ljava/lang/CharSequence;I)Landroid/widget/Toast;
    move-result-object v1
    invoke-virtual {v1}, Landroid/widget/Toast;->show()V
    :try_end_no_activity_toast
    .catch Ljava/lang/Throwable; {:try_start_no_activity_toast .. :try_end_no_activity_toast} :icon_no_activity_toast_failed

    return-void

    :icon_no_activity_toast_failed
    move-exception v0
    return-void
"""
        # Place the early-return branch after the existing method body.
        method = method.rstrip() + "\n" + no_activity
    if '"Picker dialog shown"' not in method:
        show_call = "    invoke-virtual {v9}, Landroid/app/Dialog;->show()V"
        if show_call not in method:
            raise SystemExit("Ic.show: Dialog.show() call not found")
        method = method.replace(
            show_call,
            show_call + """

    const-string v0, "BMOD_ICON"
    const-string v1, "Picker dialog shown"
    invoke-static {v0, v1}, Landroid/util/Log;->i(Ljava/lang/String;Ljava/lang/String;)I""",
            1,
        )
    return parts[0] + signature + method + ".end method" + rest


def patch_preference_dispatch() -> None:
    """Intercept the exact icon row before any listener or fragment can consume its click."""
    matches = list(Path("work/dec").glob("smali_classes*/androidx/preference/Preference.smali"))
    if len(matches) != 1:
        raise SystemExit(f"Expected one androidx.preference.Preference.smali, found {len(matches)}")
    path = matches[0]
    data = path.read_text(encoding="utf-8")
    signature = ".method public final l0()V"
    parts = data.split(signature, 1)
    if len(parts) != 2:
        raise SystemExit("Preference.l0() click dispatch method is missing")
    method, rest = parts[1].split(".end method", 1)

    call = "Lbmod/Pill;->handleIconPreference(Ljava/lang/Object;)Z"
    old_block = """    invoke-static {p0}, Lbmod/Pill;->handleIconPreference(Ljava/lang/Object;)Z

    move-result v0

    if-eqz v0, :bmod_icon_preference_continue

    goto :goto_0

    :bmod_icon_preference_continue
"""
    # Remove the previous placement (after the custom listener) before moving it.
    if old_block in method:
        method = method.replace(old_block, "", 1)

    injection = """    invoke-static {p0}, Lbmod/Pill;->handleIconPreference(Ljava/lang/Object;)Z

    move-result v0

    if-eqz v0, :bmod_icon_preference_continue

    goto :goto_0

    :bmod_icon_preference_continue
"""
    anchor = "    invoke-virtual {p0}, Landroidx/preference/Preference;->Y()V"
    if method.count(anchor) != 1:
        raise SystemExit("Preference.l0(): cannot locate unique post-bind click dispatch point")
    if call not in method:
        method = method.replace(anchor, anchor + "\n\n" + injection.rstrip(), 1)
    else:
        # A previous copy must not remain after the listener.
        z_at = method.find("Landroidx/preference/Preference;->z:Lhdf;")
        handler_at = method.find(call)
        if z_at >= 0 and handler_at > z_at:
            raise SystemExit("Preference.l0(): stale icon interception remains after custom listener")

    z_listener_at = method.find("Landroidx/preference/Preference;->z:Lhdf;")
    handler_at = method.find(call)
    fragment_dispatch_at = method.find("Landroidx/preference/Preference;->v:Llef;")
    if not (handler_at >= 0 and z_listener_at > handler_at and fragment_dispatch_at > z_listener_at):
        raise SystemExit("Preference.l0(): icon interception must precede both custom listeners and fragment callback")
    if method.count(call) != 1:
        raise SystemExit("Preference.l0(): expected exactly one global icon click interception")

    path.write_text(parts[0] + signature + method + ".end method" + rest, encoding="utf-8")
    print("Launcher picker: intercepted in AndroidX Preference.l0() immediately after binding, before click listeners and fragment callbacks.")


def main() -> None:
    if not IC.is_file():
        raise SystemExit(f"Launcher icon controller not found: {IC}")
    data = IC.read_text(encoding="utf-8")

    if "applyVariant(Landroid/content/Context;I)Z" not in data:
        data = replace_method(data, "applyVariant(Landroid/content/Context;I)V", APPLY_VARIANT)
    else:
        data = replace_method(data, "applyVariant(Landroid/content/Context;I)Z", APPLY_VARIANT)
    data = replace_method(data, "apply(Landroid/content/Context;Z)V", APPLY_WRAPPER)
    data = replace_method(data, "onClick(Landroid/view/View;)V", ON_CLICK)
    data = patch_show_context(data)
    patch_preference_dispatch()

    required = (
        "findActivity(Landroid/content/Context;)Landroid/app/Activity;",
        "Picker dialog shown",
        "applyVariant(Landroid/content/Context;I)Z",
        "Alias switch failed; restoring previous component states",
        "Failed to restore one launcher alias",
        "if-eqz v0, :click_keep_open",
        "const/4 v6, 0x6",
        "const/4 v1, 0x6",
    )
    for item in required:
        if item not in data:
            raise SystemExit(f"Launcher runtime hardening incomplete: missing {item}")

    IC.write_text(data, encoding="utf-8")
    print("Launcher runtime: all six launcher aliases are switchable; Done mode 6 is kept separate from Graphite mode 4; failures roll back prior state.")


if __name__ == "__main__":
    main()
