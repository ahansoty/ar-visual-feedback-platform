"""Compute host entry point.

Constructs and runs the three components of the compute host:

    LSL stream  ->  LSLInput  ->  Visualization  ->  FrameStreamer  ->  headset
    (publisher)     (input)       (rendering)        (transport)        (display)

System startup sequence:

    1. Start a publisher that provides a stream on LSL. Use demo_publisher.py to
       verify the system, or a publisher for the target signal (see
       examples/publisher_stub.py).
    2. Run this module.
    3. Launch the headset application, configured with this machine's address
       (see server_config.txt.example and the README).

All configuration is defined in config.py.
"""

import config
from lsl_input import LSLInput
from network import FrameStreamer
from visualization import Visualization


def main():
    source = LSLInput()
    if not source.connect():
        print(f"\nNo LSL stream named '{config.STREAM_NAME}' was found.\n"
              f"Ensure a publisher is running (for a quick test, run "
              f"'python demo_publisher.py' in a separate terminal) and that its "
              f"stream name matches config.STREAM_NAME.\n")
        return

    streamer = FrameStreamer()
    streamer.start()

    visualization = Visualization(source)
    visualization.streamer = streamer

    print(f"\nTransmitting visual feedback on port {config.WEBSOCKET_PORT}. "
          f"A headset configured with this machine's address will display it.\n"
          f"Close the window or press Ctrl+C to stop.\n")

    try:
        visualization.run()
    except KeyboardInterrupt:
        pass
    finally:
        streamer.stop()
        source.close()
        print("Stopped.")


if __name__ == "__main__":
    main()
