# AR Visual Feedback Platform

A reusable platform for showing **real-time visual feedback inside an augmented
reality headset**, driven by any signal you publish over
[Lab Streaming Layer (LSL)](https://labstreaminglayer.readthedocs.io/).

The headset receives **rendered images, not numbers**. A compute host renders a
visualization, encodes each frame as JPEG, and streams it to a Microsoft
HoloLens 2, which decodes and displays it on a head-stabilized panel floating in
the wearer's view. Because the headset only paints pixels, one unmodified
headset app can display *anything*, and adapting the platform to your experiment
means changing just two things: the signal you publish, and the visualization
that draws it.

This platform is **signal-agnostic**. Whatever you measure over LSL, whether
that is EMG, motion-capture-derived metrics, metabolic cost, force, joint
angles, or a symmetry index, the platform treats it identically: newest sample
in, rendered image out.

---

## How it works

Three roles, one direction of flow:

```
  YOUR SIGNAL                COMPUTE HOST (Device B)              HEADSET (Device C)
  publisher (LSL)   ─LSL─►   lsl_input → visualization → network  ─WebSocket►  HoloLens 2
  (you provide)              (this repo)      (you write)  (JPEG frames)   (decode + display)
```

- **Publisher (you provide).** Any program that puts a stream of floats on LSL.
  A `demo_publisher.py` (synthetic sine) and an `examples/publisher_stub.py`
  (fill-in-the-blank template) are included to get you started.
- **Compute host (this repo).** Subscribes to the LSL stream, renders a
  visualization at ~30 Hz, and broadcasts each frame over a WebSocket. Runs on a
  Windows PC.
- **Headset (this repo, prebuilt app).** Connects to the compute host, decodes
  frames, and displays them. Does no computation on your signal.

---

## What's in this repo

| File | Role | Do you edit it? |
|------|------|-----------------|
| `config.py` | All settings (stream name, channels, port, render size) | **Yes** — set your stream name/channels here |
| `visualization.py` | Minimal bar visualization | **Yes** — replace with your own drawing |
| `main.py` | Compute-host entry point | No |
| `lsl_input.py` | Channel-agnostic LSL input | No |
| `network.py` | WebSocket frame server | No |
| `demo_publisher.py` | Synthetic stream for testing | No (run as-is to try the system) |
| `examples/publisher_stub.py` | Template for publishing your own signal | Copy + fill in |
| `examples/visualization_target_example.py` | Fuller worked visualization (value vs target, color feedback) | Copy if useful |
| `server_config.txt.example` | Headset's IP/port file | Copy, edit, upload to the headset |
| *(headset app)* | Prebuilt `.appx` + certificate, or the Unity project | Sideload it (see below) |

You **provide**: a Windows PC for the compute host, a HoloLens 2, and a program
that publishes your signal over LSL.

---

## Quick start (see it work with no hardware)

This runs the entire system end to end using the synthetic demo signal, so you
can confirm everything works before wiring in real acquisition.

1. **Install the compute-host dependencies** (Python 3.8+ on Windows):
   ```
   pip install -r requirements.txt
   ```

2. **Start the demo publisher** in one terminal:
   ```
   python demo_publisher.py
   ```

3. **Run the compute host** in a second terminal:
   ```
   python main.py
   ```
   A window opens showing a bar oscillating with the synthetic signal. If you
   see that, the compute host and LSL are working.

4. **Point the headset at your PC and launch the app** (see *The HoloLens app*
   below). You should see the same bar floating in the headset.

Once that works, swap the demo for your own signal and visualization.

---

## Wiring in your own signal

Your acquisition program is the "publisher." It just needs to put a stream of
floats on LSL under the name the compute host expects.

1. Copy `examples/publisher_stub.py` and fill in `compute_value()` with your
   measurement, and set `CHANNEL_COUNT`.
2. Make sure the stream **name** matches: `STREAM_NAME` in your publisher ==
   `STREAM_NAME` in `config.py`.
3. Set `CHANNEL_COUNT` in `config.py` to match your stream (or `0` to skip the
   check).

That's it. The compute host resolves your stream by name and hands each newest
sample to the visualization. If you already have a Vicon/EMG/metabolic pipeline
that speaks LSL, just set the name to match and skip the stub entirely.

---

## Writing your own visualization

`visualization.py` is the file you replace. It defines a `Visualization` class
with a small contract:

- `__init__(self, source)` — `source` is the LSL input; call `source.poll()`
  each tick for the newest sample (a list of floats, or `None` before data
  arrives).
- `self.streamer` — set by `main.py`; call
  `self.streamer.broadcast_frame(jpeg_bytes)` to push a frame to the headset.
- `run(self)` — show the window and start the render timer.

Each render tick reads the newest value, updates the scene, then captures the
window and broadcasts it. **Change only how the data is drawn; keep the
capture/encode/stream block at the bottom of `_tick` as-is.** `sample` is the
full channel list, so multi-channel signals are just `sample[0]`, `sample[1]`,
and so on.

See `examples/visualization_target_example.py` for a complete, more realistic
reference (a value-vs-target bar with color feedback) that you can copy over
`visualization.py` and adapt.

**One hard constraint:** an additive optical see-through display cannot render
black; it only adds light. Keep the background black (the default). Any encoding
that relies on dark content on a light field (inverted text, a pale background
with dark geometry, a drop shadow) will not survive the optics and will show as
a bright field with the content missing.

---

## The HoloLens app

The headset app is a custom app, not on the Microsoft Store, so it is
**sideloaded**. Two options:

**A. Install the prebuilt app (recommended).** Put the headset in Developer Mode
and use its **Device Portal** (a web page the headset serves over the network)
to install the provided `.appx`/`.msix` bundle and its certificate. No Unity or
build tools needed.

**B. Build from the Unity project.** If you want to modify the display client
itself, open the included Unity project, build for ARM64, and deploy over USB-C
or Wi-Fi. You only need this to change the app itself, not to change what it
shows (that's the compute-host visualization).

### Point the headset at your compute host

The app reads the compute host's address at startup from a file named
`server_config.txt` in its own app-data (`LocalState`) folder. This is a runtime
setting, **not** a rebuild.

1. On the compute host, run `ipconfig` and note its IPv4 address. Both devices
   must be on the same subnet.
2. Copy `server_config.txt.example` to `server_config.txt` and edit it:
   - line 1: the compute host's IPv4 address
   - line 2: the port (default `8765`, matches `config.py`)
3. In the headset's **Device Portal**, go to *System → File explorer →* the
   app package *→ LocalState*, delete any existing `server_config.txt`, and
   upload your edited file.
4. Fully close and relaunch the app. It reads the file once at startup.

If no file is present, the app falls back to the address that was compiled into
the build, which is unlikely to be correct for your network. So set the file.

---

## Network requirements & troubleshooting

- **Same network, same subnet.** The compute host and headset must be on the
  same LAN, and LSL discovery must work on it. A 5 GHz Wi-Fi network with the
  access point nearby keeps latency low (typically well under 100 ms).
- **Windows compute host.** The frame-capture path uses PyQt on Windows.
- **"Could not find an LSL stream named ..."** — no publisher is running, or the
  name doesn't match `config.STREAM_NAME`. Start `demo_publisher.py` to confirm
  the compute host works, then check your publisher's stream name.
- **Headset shows a disconnection state** — the app can't reach the compute
  host. Check `server_config.txt` (correct IP and port), that `main.py` is
  running, and that both devices are on the same subnet. The compute host prints
  a "client connected" line when the headset attaches.
- **Firewall.** Allow the compute host's Python through the Windows firewall on
  the WebSocket port.

---

## License / attribution

Add your preferred license here before distributing.
