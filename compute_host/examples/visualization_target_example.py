"""Example visualization: value relative to a target.

A more complete reference than the default bar, illustrating a common feedback
pattern in which a live value is guided toward a target. The bar reflects the
current value, its color indicates proximity to the target (green when close,
red when distant), and a fixed line marks the target itself.

The example applies to any single-channel signal: set TARGET and VALUE_RANGE to
values appropriate for the measurement. It contains no assumptions about the
nature of the signal.

To adopt it as the active visualization, copy this file over
../visualization.py; it implements the same class name and interface.
"""

import pyqtgraph as pg
from pyqtgraph.Qt import QtCore, QtGui, QtWidgets

import config

# Parameters to set for the target measurement.
TARGET = 0.0                 # value the participant is guided toward
VALUE_RANGE = (-1.0, 1.0)    # (minimum, maximum) plottable range
GREEN_WITHIN = 0.15          # absolute error below this is shown as green
RED_BEYOND = 0.6             # absolute error above this is shown as full red


def _error_color(error):
    """Map an absolute error to a color: green when small, red when large."""
    if error <= GREEN_WITHIN:
        return (60, 220, 90)          # on target
    if error >= RED_BEYOND:
        return (230, 70, 70)          # far from target
    # Linear interpolation between green and red across the intermediate band.
    fraction = (error - GREEN_WITHIN) / (RED_BEYOND - GREEN_WITHIN)
    red = int(60 + fraction * (230 - 60))
    green = int(220 + fraction * (70 - 220))
    blue = int(90 + fraction * (70 - 90))
    return (red, green, blue)


class Visualization:
    def __init__(self, source):
        self.source = source
        self.streamer = None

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

        self.plot = self.win.addPlot()
        self.plot.hideAxis('bottom')
        self.plot.hideAxis('left')
        self.plot.setMouseEnabled(False, False)
        low, high = VALUE_RANGE
        self.plot.setXRange(-1, 1, padding=0)
        self.plot.setYRange(low, high, padding=0)

        # Vertical bar extending from the bottom of the range to the value.
        self.bar = pg.BarGraphItem(x=[0], width=1.0, y0=low, height=[0.0],
                                   brush=(120, 120, 120))
        self.plot.addItem(self.bar)

        # Fixed target line.
        target_line = pg.InfiniteLine(
            pos=TARGET, angle=0,
            pen=pg.mkPen((255, 255, 255), width=2, style=QtCore.Qt.DashLine))
        self.plot.addItem(target_line)

        self.timer = QtCore.QTimer()
        # Precise timer: the default CoarseTimer is limited by the host timer
        # granularity (~15 ms on Windows) and caps the frame rate near 21 Hz; a
        # precise timer holds the 33 ms interval and reaches the ~30 Hz target.
        self.timer.setTimerType(QtCore.Qt.PreciseTimer)
        self.timer.timeout.connect(self._tick)

    def run(self):
        self.win.show()
        self.timer.start(config.UPDATE_INTERVAL_MS)
        self.app.exec_()

    def _tick(self):
        try:
            sample = self.source.poll()
            low, high = VALUE_RANGE
            value = float(sample[0]) if sample else low
            # clamp to the plottable range
            value = max(low, min(high, value))

            error = abs(value - TARGET)
            self.bar.setOpts(y0=low, height=[value - low],
                             brush=_error_color(error))

            self._capture_and_stream()
        except Exception as exc:
            print(f"[viz] update error: {exc}", flush=True)

    def _capture_and_stream(self):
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

        try:
            frame = bytes(byte_array)
        except TypeError:
            frame = bytes(byte_array.data())

        self.streamer.broadcast_frame(frame)
