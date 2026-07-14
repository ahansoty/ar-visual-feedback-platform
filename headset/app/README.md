# Prebuilt HoloLens 2 app

This folder holds the two sideload artifacts for the headset app:

    headset/app/
    ├── AR Visual Feedback_1.0.0.0_ARM64_Master.msix   ← the app package (ARM64)
    └── AR Visual Feedback_1.0.0.0_ARM64_Master.cer     ← the signing certificate

| Property | Value |
|----------|-------|
| Package name | `ARVisualFeedback` |
| Display name | AR Visual Feedback |
| Version | 1.0.0.0 |
| Architecture | ARM64 (HoloLens 2) |
| Publisher | `CN=DefaultCompany` (matches the `.cer` subject) |
| Certificate | self-signed, public key only, valid through 2027-07-12 |

Both files are required. **The `.cer` is not optional** — a HoloLens will refuse
to install a sideloaded package whose signing certificate it does not trust, so
the certificate must be installed on the device **before** the package. See
[`../README.md`](../README.md) for the step-by-step Device Portal procedure.

> Ship only the `.msix`/`.appx` and its `.cer`. The `.appxsym` symbols file, the
> `Add-AppDevPackage.ps1` / `Install.ps1` helper scripts, the `Dependencies/`
> folder, and any `.pfx` signing key are intentionally **not** included
> (`*.appxsym` and `*.pfx` are gitignored). HoloLens 2 needs no framework
> dependencies for this package.

> **Certificate expiry.** The signing certificate is self-signed and valid for one
> year (through 2027-07-12). When it expires you must rebuild/re-sign to produce a
> fresh `.cer` + package; already-installed copies keep running until then.
