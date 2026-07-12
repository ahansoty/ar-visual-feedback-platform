# Prebuilt HoloLens 2 app — place the package here

**This folder is currently empty** (the previous package was removed and will be
replaced with a different build). When the new app package is ready, drop the two
sideload artifacts into this folder:

    headset/app/
    ├── <AppName>_<version>_ARM64.msix   (or .appx)   ← the app package
    └── <AppName>_<version>_ARM64.cer                 ← the signing certificate

Both files are required. **The `.cer` is not optional** — a HoloLens will refuse
to install a sideloaded package whose signing certificate it does not trust, so
the certificate must be installed on the device **before** the package. See
[`../README.md`](../README.md) for the step-by-step Device Portal procedure.

> Ship only the `.msix`/`.appx` and its `.cer`. Do **not** commit the `.appxsym`
> symbols file, the `Add-AppDevPackage.ps1` / `Install.ps1` helper scripts, or any
> `.pfx` signing key (`*.pfx` is gitignored).
