"""LSL stream input.

Resolves a Lab Streaming Layer stream by name and provides the most recent
sample on demand. The input is channel-agnostic: it returns each sample as a
list of floats and makes no assumption about the number or meaning of the
channels. This is the component that allows the platform to be used with any
measurement (for example EMG, motion-capture-derived metrics, metabolic cost,
or force) without modification.

Interface used by the visualization:

    source = LSLInput()
    if not source.connect():
        ...                       # returns False if the stream is not found
    sample = source.poll()        # most recent [float, ...], or None
    source.latest                 # most recent sample, as a property
    source.channel_count          # channel count reported by the stream
"""

from pylsl import StreamInlet, resolve_byprop

import config


class LSLInput:
    def __init__(self,
                 name=config.STREAM_NAME,
                 expected_channels=config.CHANNEL_COUNT,
                 timeout=config.LSL_RESOLVE_TIMEOUT):
        self.name = name
        self.expected_channels = expected_channels
        self.timeout = timeout

        self.inlet = None
        self.channel_count = 0
        self._latest = None

    def connect(self):
        """Resolve the stream by name and open an inlet.

        Returns True on success. Returns False if no matching stream is found
        within the configured timeout, which typically indicates that no
        publisher is running or that the stream name does not match.
        """
        print(f"[lsl] resolving stream by name '{self.name}' "
              f"(up to {self.timeout:.0f}s)...", flush=True)

        streams = resolve_byprop('name', self.name, minimum=1,
                                 timeout=self.timeout)
        if not streams:
            print(f"[lsl] no stream named '{self.name}' found.", flush=True)
            return False

        info = streams[0]
        self.inlet = StreamInlet(info)
        self.channel_count = info.channel_count()

        print(f"[lsl] connected to '{self.name}' "
              f"({self.channel_count} channel(s)).", flush=True)

        # Channel-count check. A mismatch is reported but does not halt
        # execution, as the input and visualization may legitimately use a
        # different channel count. Set config.CHANNEL_COUNT to 0 to disable.
        if self.expected_channels and self.channel_count != self.expected_channels:
            print(f"[lsl] warning: stream reports {self.channel_count} "
                  f"channel(s) but config.CHANNEL_COUNT is "
                  f"{self.expected_channels}; continuing.", flush=True)

        return True

    def poll(self):
        """Return the most recent sample, discarding any older buffered samples.

        Intended to be called once per render interval. All buffered samples are
        pulled and the newest is retained, ensuring the display reflects the
        most current value even when rendering is slower than the input rate.
        Returns the latest sample as a list of floats, or None if no sample has
        yet been received.
        """
        if self.inlet is None:
            return self._latest

        latest = None
        # Non-blocking pulls (timeout=0.0) until the buffer is drained.
        sample, _ = self.inlet.pull_sample(timeout=0.0)
        while sample is not None:
            latest = sample
            sample, _ = self.inlet.pull_sample(timeout=0.0)

        if latest is not None:
            self._latest = latest
        return self._latest

    @property
    def latest(self):
        """The most recent sample received, or None."""
        return self._latest

    def close(self):
        """Close the inlet and release the stream."""
        if self.inlet is not None:
            try:
                self.inlet.close_stream()
            except Exception:
                pass
            self.inlet = None
