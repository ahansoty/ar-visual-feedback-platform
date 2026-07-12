"""Publisher template.

Provides a starting point for publishing a signal on LSL from a custom
acquisition source. Copy this file, implement compute_value() with the desired
measurement, set the channel count, and run it. The compute host will resolve
the stream automatically, provided STREAM_NAME matches config.STREAM_NAME on the
compute host.

This is the upstream half of the system. The acquisition source may be anything
that can be expressed as a stream of floating-point values, such as a
motion-capture-derived metric, an EMG feature, metabolic cost, a force-plate
reading, an inertial measurement, or a pose estimate, because the compute host
requires only that a stream of values is present, not that the values have any
particular meaning.

Usage:  python publisher_stub.py   (with the compute host's main.py running)
"""

import time

from pylsl import StreamInfo, StreamOutlet

# Must match config.STREAM_NAME on the compute host.
STREAM_NAME = "AR_Feedback"

# Number of values published per sample.
CHANNEL_COUNT = 1

# Rate at which samples are published, in hertz.
SAMPLE_RATE_HZ = 50


def compute_value():
    """Return the current measurement as a list of CHANNEL_COUNT floats.

    Replace the body with the acquisition logic for the target signal. Typical
    implementations read the most recent value from a sensor or SDK, optionally
    compute a derived feature, and return it as a list (for example, [value] or
    [ch0, ch1, ch2]). This function is called SAMPLE_RATE_HZ times per second
    and should return promptly.
    """
    # Replace with the target measurement.
    return [0.0] * CHANNEL_COUNT


def main():
    info = StreamInfo(
        name=STREAM_NAME,
        type="Feedback",
        channel_count=CHANNEL_COUNT,
        nominal_srate=0,
        channel_format="float32",
        source_id="lab-source-001",
    )
    outlet = StreamOutlet(info)
    period = 1.0 / SAMPLE_RATE_HZ

    print(f"Publishing '{STREAM_NAME}' ({CHANNEL_COUNT} channel(s)) at "
          f"{SAMPLE_RATE_HZ} Hz. Press Ctrl+C to stop.", flush=True)
    try:
        while True:
            outlet.push_sample(compute_value())
            time.sleep(period)
    except KeyboardInterrupt:
        print("\nPublisher stopped.")


if __name__ == "__main__":
    main()
