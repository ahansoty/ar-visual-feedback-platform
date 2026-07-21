"""Reference visualization.

This module defines the visual representation of the incoming signal and is
intended to be adapted for each application. The supplied implementation renders
channel 0 of the stream as a single horizontal bar, providing a minimal but
complete example that exercises the full pipeline: stream acquisition,
rendering, encoding, and transmission.

Interface expected by the compute host (main.py):

    Visualization(source)
        `source` exposes poll(), which returns the most recent sample as a list
        of floats, or None if no sample has yet been received.

    visualization.streamer
        Assigned by the compute host after construction. Rendered frames are
        transmitted by calling streamer.broadcast_frame(jpeg_bytes).

    visualization.run()
        Displays the render surface and starts the render timer.

On each timer interval the visualization reads the latest sample, updates the
scene, and transmits the rendered frame. When adapting this module, modify only
the scene construction and the per-sample update; the frame capture, encoding,
and transmission logic should remain unchanged.

The sample is provided as a complete list of channel values, so multi-channel
signals are accommodated by indexing additional elements (sample[0], sample[1],
and so on). No part of this module is specific to any particular measurement.
"""

import pyqtgraph as pg
from pyqtgraph.Qt import QtCore, QtGui, QtWidgets

import config


class Visualization:
    def __init__(self, source):
        self.source = source
        self.streamer = None          # assigned by the compute host

        # Render surface: fixed size, black background.
        self.app = pg.mkQApp("AR Visual Feedback")
        self.win = pg.GraphicsLayoutWidget(show=False,
                                           size=(config.WINDOW_WIDTH,
                                                 config.WINDOW_HEIGHT))
        self.win.resize(config.WINDOW_WIDTH, config.WINDOW_HEIGHT)
        self.win.setBackground(config.BACKGROUND)

        # Repaint the full viewport each frame. The default MinimalViewportUpdate
        # can leave the pixels a shrinking item vacated uncleared, producing
        # on-screen ghosting; this affects the displayed window only, not the
        # transmitted frames.
        self.win.setViewportUpdateMode(
            QtWidgets.QGraphicsView.FullViewportUpdate)

        # Scene construction. Replace the items below to define a different
        # visual representation.
        self.plot = self.win.addPlot()
        self.plot.hideAxis('bottom')
        self.plot.hideAxis('left')
        self.plot.setXRange(-1, 1, padding=0)
        self.plot.setYRange(-1, 1, padding=0)
        self.plot.setMouseEnabled(False, False)
        self.bar = pg.BarGraphItem(x=[0], height=[0.0], width=1.2, brush='w')
        self.plot.addItem(self.bar)
        # End scene construction.

        self.timer = QtCore.QTimer()
        # Request a precise (high-resolution) timer. Qt's default CoarseTimer is
        # subject to the host timer granularity (~15 ms on Windows), which rounds
        # a 33 ms interval up to ~47 ms and caps the frame rate near 21 Hz. A
        # precise timer holds the interval and reaches the ~30 Hz target.
        self.timer.setTimerType(QtCore.Qt.PreciseTimer)
        self.timer.timeout.connect(self._tick)

    def run(self):
        self.win.show()
        self.timer.start(config.UPDATE_INTERVAL_MS)
        self.app.exec_()              # PyQt5 event loop; use .exec() under PyQt6

    def _tick(self):
        # Errors are caught and logged so that a single failed frame does not
        # stop the timer and freeze the display.
        try:
            sample = self.source.poll()   # most recent [float, ...], or None

            # Map the sample to the scene. Replace this block to change how the
            # data is represented; here, channel 0 sets the bar height.
            value = float(sample[0]) if sample else 0.0
            self.bar.setOpts(height=[value])
            # End mapping.

            self._capture_and_stream()    # must remain the final step
        except Exception as exc:
            print(f"[viz] update error: {exc}", flush=True)

    def _capture_and_stream(self):
        # Captures the render surface, encodes it as JPEG, and transmits it.
        # This logic is common to all visualizations and should not require
        # modification.
        if self.streamer is None:
            return

        image = self.win.grab().toImage()

        # Scale to the transmitted size before encoding (a no-op when STREAM_*
        # equals WINDOW_*). Fewer pixels reduce encode time, payload size, and
        # headset decode time; FastTransformation keeps the scale itself cheap.
        if (image.width() != config.STREAM_WIDTH
                or image.height() != config.STREAM_HEIGHT):
            image = image.scaled(config.STREAM_WIDTH, config.STREAM_HEIGHT,
                                 QtCore.Qt.IgnoreAspectRatio,
                                 QtCore.Qt.FastTransformation)

        image = image.convertToFormat(QtGui.QImage.Format_RGB888)

        byte_array = QtCore.QByteArray()
        buffer = QtCore.QBuffer(byte_array)
        buffer.open(QtCore.QIODevice.WriteOnly)
        success = image.save(buffer, "JPEG", config.JPEG_QUALITY)
        buffer.close()

        if not success:
            print("[viz] JPEG encoding failed", flush=True)
            return

        # Conversion of a QByteArray to bytes differs across PyQt5 builds; the
        # fallback handles builds that raise TypeError on the direct form.
        try:
            frame = bytes(byte_array)
        except TypeError:
            frame = bytes(byte_array.data())

        self.streamer.broadcast_frame(frame)
