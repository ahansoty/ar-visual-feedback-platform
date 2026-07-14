# Headset (Device C) — HoloLens 2

The headset runs a **prebuilt UWP app** that connects to the compute host over a
WebSocket, decodes the incoming JPEG frames, and displays them on a
head-stabilized panel. It performs **no computation on your signal** — it only
paints the pixels the compute host sends. Because of that, one unmodified app
can display any visualization; you never rebuild the headset app to change what
is shown.

You only need this folder to **install** the app (`app/`). Day-to-day use only
requires the compute host.

```
headset/
├── app/                     prebuilt .msix + .cer   (sideload this)
│   ├── AR Visual Feedback_1.0.0.0_ARM64_Master.msix
│   └── AR Visual Feedback_1.0.0.0_ARM64_Master.cer
├── server_config.txt.example  points the headset at your compute host
└── README.md
```

> The Unity source project is **not** included in this repo — the headset app is
> distributed as a prebuilt package only. The package (`.msix`) and its certificate
> (`.cer`) are in [`app/`](app/), ready to sideload.

---

## 1. Sideload the app onto the HoloLens 2

> The app package and its `.cer` are already in [`app/`](app/); the steps below
> install them onto the headset. See [`app/README.md`](app/README.md) for the
> package details (name, version, certificate).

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

Sideloaded packages are signed with a certificate the HoloLens must trust. It
will reject the package unless that certificate is already installed, so the
`.cer` must be added **before** the `.msix`/`.appx`.

1. In Device Portal, go to **Views → Apps**.
2. Under **Deploy apps → Local Storage**:
   - **Step 1 — Certificate (do this first):** choose
     `AR Visual Feedback_1.0.0.0_ARM64_Master.cer` from `app/` (select "I want to
     install an optional certificate/dependency"). This adds it to the device's
     trusted store. If you skip this, the app install fails with a trust error.
   - **Step 2 — App package:** choose
     `AR Visual Feedback_1.0.0.0_ARM64_Master.msix` from `app/`. No dependencies
     need to be added.
3. Click **Install** and wait for it to complete. The app then appears in the
   headset's **All apps** list.

> If the certificate is self-signed and later expires, rebuild/re-sign the app to
> produce a fresh `.cer` + package; already-installed copies keep running.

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
`LocalAppData\ARVisualFeedback\LocalState`** (the folder may appear under the
full package family name), then upload `server_config.txt` there. Relaunch the
app after changing it.

> Find the compute host's IPv4 with `ipconfig` on the Windows PC (look for the
> adapter on the same network as the HoloLens). Both devices must be on the same
> network, and the port must not be blocked by the Windows firewall.

---

## 3. Modifying the app

The Unity source for the headset app is **not part of this repo** — the app is
distributed here as a prebuilt package only. Rebuilding it (in Unity, for
Universal Windows Platform / ARM64 / HoloLens, then creating a sideload app
package in Visual Studio) produces a new `.msix`/`.appx` + `.cer`; drop those into
[`app/`](app/) to update the shipped app.

> Note: changing *what is visualized* does **not** require rebuilding the headset
> app at all — the headset only paints the frames the compute host sends, so edit
> `compute_host/visualization.py` instead.
