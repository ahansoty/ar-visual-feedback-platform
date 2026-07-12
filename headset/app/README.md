# Prebuilt HoloLens 2 app — place the package here

**This folder is intentionally empty for now.** The compiled headset app has not
been built yet. When it is ready, drop the two sideload artifacts into this
folder:

    headset/app/
    ├── <AppName>_<version>_ARM64.appx   (or .msix)   ← the app package
    └── <AppName>_<version>_ARM64.cer                 ← the signing certificate

Both files are required. **The `.cer` is not optional** — a HoloLens will refuse
to install a sideloaded package whose signing certificate it does not trust, so
the certificate must be installed on the device before (or during) sideloading.
See `../README.md` for the step-by-step Device Portal procedure.

> If a `.appxbundle` is produced instead of a single `.appx`, place the bundle
> and its `.cer` here as well; the sideload steps are identical.
