# Headset (Device C) — HoloLens 2

The headset runs a **prebuilt UWP app** that connects to the compute host over a
WebSocket, decodes the incoming JPEG frames, and displays them on a
head-stabilized panel. It performs **no computation on your signal** — it only
paints the pixels the compute host sends. Because of that, one unmodified app
can display any visualization; you never rebuild the headset app to change what
is shown.

You only need this folder if you are **installing** the app (`app/`) or
**modifying** it (`unity/`). Day-to-day use only requires the compute host.

```
headset/
├── app/                     prebuilt .appx/.msix + .cer   (sideload this)
├── unity/                   Unity source project           (only to modify the app)
├── server_config.txt.example  points the headset at your compute host
└── README.md
```

---

## 1. Sideload the app onto the HoloLens 2

> The package and certificate are in [`app/`](app/):
> `AR Visual Feedback_1.0.0.0_ARM64_Master.msix` (~34 MB) and its matching
> `.cer`. See [`app/README.md`](app/README.md) for package details.

### a. Enable Developer Mode + Device Portal on the HoloLens

On the headset: **Settings → Update & Security → For developers** →
turn on **Developer Mode** and **Device Portal**.

### b. Connect to the Windows Device Portal

- Note the headset's IP address (Settings → Network → Wi-Fi → Advanced, or say
  "What's my IP?").
- On the compute host's browser, open `https://<HOLOLENS_IP>` (accept the
  security warning). On first connection you will be asked to set up a
  device-portal username/password and pair the device with a PIN shown on the
  headset.

### c. Install the certificate FIRST, then the app

The package is signed with a **self-signed certificate** (`CN=DefaultCompany`,
valid until **2027-07-12**). A HoloLens will reject the `.msix` unless that
certificate is already trusted, so the `.cer` must be installed **before** the
package.

1. In Device Portal, go to **Views → Apps**.
2. Under **Deploy apps → Local Storage**:
   - **Step 1 — Certificate (do this first):** choose
     `AR Visual Feedback_1.0.0.0_ARM64_Master.cer` from `app/` (select "I want to
     install an optional certificate/dependency"). This adds it to the device's
     trusted store. If you skip this, the app install fails with a trust error.
   - **Step 2 — App package:** choose
     `AR Visual Feedback_1.0.0.0_ARM64_Master.msix` from `app/`.
3. Click **Install** and wait for it to complete. The app then appears in the
   headset's **All apps** list.

> When the certificate expires (2027-07-12), rebuild/re-sign the app to produce a
> fresh `.cer` + `.msix`; already-installed copies keep running.

> Alternative: you can also install by copying the files to the headset and using
> the on-device installer, but Device Portal is the most reliable path.

---

## 2. Point the headset at your compute host

The headset needs to know the compute host's address. Copy
`server_config.txt.example` to `server_config.txt` and fill in the compute
host's IPv4 address and port:

```
192.168.1.50      <- your compute host's IPv4 address (not the HoloLens's)
8765              <- must match WEBSOCKET_PORT in compute_host/config.py
```

Place `server_config.txt` in the app's **LocalState** folder on the HoloLens.
Using Device Portal: **Views → File explorer →
`LocalAppData\<AppName>\LocalState`**, then upload `server_config.txt` there.
Relaunch the app after changing it.

> Find the compute host's IPv4 with `ipconfig` on the Windows PC (look for the
> adapter on the same network as the HoloLens). Both devices must be on the same
> network, and the port must not be blocked by the Windows firewall.

---

## 3. (Optional) Modify the app in Unity

You only need `unity/` if you want to change the headset app itself (for example,
the panel size/placement or the decode logic). For simply changing *what is
visualized*, you do **not** touch this — edit `compute_host/visualization.py`
instead.

1. Open `unity/` in the Unity Editor (matching the version in
   `unity/ProjectSettings/ProjectVersion.txt`).
2. Build for **Universal Windows Platform**, target **ARM64**, **HoloLens**.
3. Open the generated Visual Studio solution, build in **Release/ARM64**, and
   create an app package (Project → Publish → Create App Packages → Sideloading).
   That produces the `.appx`/`.msix` + `.cer` you place in `app/`.

> The Unity project's own `Library/`, `Temp/`, `obj/`, and `Build*/` folders are
> intentionally excluded from this repo — Unity regenerates them when the project
> is opened.
