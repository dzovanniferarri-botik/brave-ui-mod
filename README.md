# Brave UI modification — diagnostic stage

This repository is private. Keep the original APK private; do not commit it to Git. Never upload signing keys or passwords.

## Add the original APK

Create a private GitHub Release:
1. Open Releases → Draft a new release.
2. Tag: `brave-1.97.56`.
3. Attach the exact original APK as a release asset (for example `Brave Browser 1.97.56.apk`).
4. Publish the release.

## Run analysis

Open Actions → **Analyze Brave APK** → Run workflow.
- `release_tag`: `brave-1.97.56`
- `asset_name`: exact uploaded APK filename.

The workflow checks the APK, decodes resources and manifest, decompiles DEX, and uploads a diagnostic ZIP. The original APK is not included in the report.

## Important

This is diagnostics only. No UI patch or rebuilt APK is produced yet. We will inspect the report and identify the real tab-group implementation before making changes.
