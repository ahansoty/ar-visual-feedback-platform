"""Demonstration publisher.

Publishes a synthetic signal on LSL so that the complete system can be verified
without acquisition hardware. The stream name matches the compute host's
configuration (config.STREAM_NAME), allowing the full path to be exercised:

    Terminal 1:  python demo_publisher.py
    Terminal 2:  python main.py

The headset application, once launched, will then display the feedback.

The synthetic signal is a sinusoid in the range [-1, 1]. Replace this component
with a publisher for the target signal when ready (see
examples/publisher_stub.py).
"""

import math
import time

from pylsl import StreamInfo, StreamOutlet

import config


def main():
    channels = max(config.CHANNEL_COUNT, 1)

    info = StreamInfo(
        name=config.STREAM_NAME,
        type="Feedback",
        channel_count=channels,
        nominal_srate=0,          # irregular rate
        channel_format="float32",
        source_id="demo-publisher-001",
    )
    outlet = StreamOutlet(info)

    print(f"Publishing synthetic stream '{config.STREAM_NAME}' "
          f"({channels} channel(s)) at approximately 50 Hz. "
          f"Press Ctrl+C to stop.", flush=True)

    t0 = time.time()
    try:
        while True:
            t = time.time() - t0
            # Channel 0 carries the sinusoid; any additional channels are
            # phase-shifted so that a multi-channel demonstration remains legible.
            sample = [math.sin(t + i * 0.7) for i in range(channels)]
            outlet.push_sample(sample)
            time.sleep(0.02)
    except KeyboardInterrupt:
        print("\nDemonstration publisher stopped.")


if __name__ == "__main__":
    main()
