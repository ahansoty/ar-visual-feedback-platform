# Prebuilt HoloLens 2 app

The compiled headset app and its signing certificate live in this folder:

    headset/app/
    ├── AR Visual Feedback_1.0.0.0_ARM64_Master.msix   ← the app package (~34 MB)
    └── AR Visual Feedback_1.0.0.0_ARM64_Master.cer    ← the signing certificate

**Package details** (from `AppxManifest.xml`):

| Field | Value |
|-------|-------|
| Display name | AR Visual Feedback |
| Identity name | ARVisualFeedback |
| Version | 1.0.0.0 |
| Architecture | ARM64 (HoloLens 2) |
| Configuration | Master |
| Publisher | `CN=DefaultCompany` |
| Target family | Windows.Universal 10.0.22621.0 |

**Certificate:** self-signed, subject `CN=DefaultCompany` (matches the package
Publisher — required for a successful install), valid **2026-07-12 → 2027-07-12**.
It contains the public certificate only (no private key).

Both files are required. **The `.cer` is not optional** — a HoloLens will refuse
to install a sideloaded package whose signing certificate it does not trust, so
the certificate must be installed on the device before (or with) the package.
See [`../README.md`](../README.md) for the step-by-step Device Portal procedure.

> **Re-signing / rebuilding:** if you rebuild the app you will get a new `.msix`
> (and, if the signing certificate changed, a new `.cer`). Replace both files
> here together — the certificate must always match the package's Publisher.
> The `.appxsym` symbols file and the `Add-AppDevPackage.ps1` / `Install.ps1`
> helper scripts produced by Visual Studio are intentionally **not** shipped.
