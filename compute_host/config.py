"""Runtime configuration for the compute host.

All operator-adjustable settings are collected here so that adapting the
platform to a new experiment does not require editing application logic. The
default values are chosen to run against the bundled demo publisher without
modification.

The compute host is signal-agnostic: it resolves a named Lab Streaming Layer
(LSL) stream, retains the most recent sample, renders it, and transmits the
rendered frames to the headset. The meaning of the data is determined by the
upstream publisher and the visualization module, not by this file.
"""

# ---------------------------------------------------------------------------
# LSL input
# ---------------------------------------------------------------------------

# Name of the LSL stream to subscribe to. Must match the name assigned by the
# publisher's StreamOutlet. The bundled publishers use "AR_Feedback".
STREAM_NAME = "AR_Feedback"

# Expected number of channels on the stream. Used only for a startup
# consistency check; a mismatch is reported as a warning and does not halt
# execution. Set to 0 to disable the check.
CHANNEL_COUNT = 1

# Maximum time, in seconds, to wait for the stream to be resolved at startup.
LSL_RESOLVE_TIMEOUT = 5.0

# ---------------------------------------------------------------------------
# WebSocket output
# ---------------------------------------------------------------------------

# Bind address for the frame server. "0.0.0.0" listens on all interfaces and is
# appropriate for most deployments. The address the headset connects to is
# configured on the headset itself (see server_config.txt.example), not here.
WEBSOCKET_HOST = "0.0.0.0"

# TCP port for the frame server.
WEBSOCKET_PORT = 8765

# ---------------------------------------------------------------------------
# Rendering
# ---------------------------------------------------------------------------

# Interval between rendered frames, in milliseconds (33 ms is approximately
# 30 Hz).
UPDATE_INTERVAL_MS = 33

# Render surface dimensions, in pixels. This is the size of the on-screen
# window and of the captured frame before any optional downscaling.
WINDOW_WIDTH = 960
WINDOW_HEIGHT = 540

# Transmitted frame dimensions, in pixels. Each captured frame is scaled to this
# size before JPEG encoding. Leaving these equal to the window dimensions (the
# default) transmits at full resolution; setting them smaller reduces bandwidth
# and latency at the cost of detail. These transmitted dimensions -- not the
# window dimensions -- must match the source dimensions expected by the headset
# application.
STREAM_WIDTH = WINDOW_WIDTH
STREAM_HEIGHT = WINDOW_HEIGHT

# JPEG encoding quality, from 1 to 100. Lower values reduce bandwidth and
# latency at the cost of image fidelity.
JPEG_QUALITY = 50

# Render background color. This must remain black: an additive optical
# see-through display renders black as transparent, so a black background
# ensures that only the rendered content is visible to the wearer.
BACKGROUND = (0, 0, 0)
