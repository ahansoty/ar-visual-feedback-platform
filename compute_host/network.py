"""WebSocket frame transport.

Broadcasts rendered JPEG frames to all connected headsets over a WebSocket
connection. The asyncio event loop runs on a dedicated background thread so that
network activity does not block rendering; frames are submitted from the render
thread via broadcast_frame(), which is thread-safe.

Behavior of note:

  * The server binds to config.WEBSOCKET_HOST (0.0.0.0 by default), so any
    headset on the local network may connect. The port is normally the only
    network value that requires configuration.
  * When no client is connected, broadcast_frame() returns immediately, so the
    compute host incurs no network cost when running standalone. This permits
    development of a visualization with no headset present.
  * Each client is served from a single-frame mailbox: when a frame is submitted
    while that client's previous frame is still in flight, the older frame is
    discarded and replaced. A slow client therefore always receives the most
    recent frame rather than accumulating a backlog, and cannot delay delivery
    to others. A client that fails to respond (for example, a headset powered
    off or moved out of range) is removed.
  * Nagle's algorithm is disabled (TCP_NODELAY) and per-message compression is
    turned off. Rendered frames are already JPEG-compressed, so both settings
    would only add latency; disabling them transmits each frame with minimal
    delay.

This module transports image frames only and has no knowledge of their content,
and therefore does not require modification when the signal or visualization is
changed.
"""

import asyncio
import socket
import threading

import websockets

import config


class FrameStreamer:
    def __init__(self, host=config.WEBSOCKET_HOST, port=config.WEBSOCKET_PORT):
        self.host = host
        self.port = port
        # Each connected client maps to a single-slot queue holding only its
        # most recent undelivered frame (see broadcast_frame).
        self.clients = {}
        self.loop = None
        self._thread = None
        self._server = None

    # -- Lifecycle ----------------------------------------------------------

    def start(self):
        """Start the server event loop on a background daemon thread."""
        self._thread = threading.Thread(target=self._run_loop, daemon=True)
        self._thread.start()

    def _run_loop(self):
        self.loop = asyncio.new_event_loop()
        asyncio.set_event_loop(self.loop)
        # Retaining the server object keeps it alive for the lifetime of the
        # loop and prevents premature garbage collection.
        self._server = self.loop.run_until_complete(self._serve())
        print(f"[net] frame server listening on ws://{self.host}:{self.port}",
              flush=True)
        self.loop.run_forever()

    async def _serve(self):
        # max_size bounds the size of an inbound message. The ping keepalive
        # allows the server to detect a client that has disconnected without a
        # clean close (for example, a headset that lost power or left range).
        # compression is disabled: JPEG frames do not compress further, so
        # per-message deflate would only add CPU cost and latency.
        return await websockets.serve(
            self._handler, self.host, self.port,
            max_size=10 * 1024 * 1024,
            ping_interval=20,
            ping_timeout=10,
            compression=None,
        )

    async def _handler(self, websocket, *_):
        """Per-client coroutine; remains active until the client disconnects.

        The variadic parameter accommodates the optional path argument passed by
        older versions of the websockets library, allowing this handler to work
        across versions.
        """
        # Disable Nagle's algorithm so a multi-segment JPEG frame is not held
        # waiting on delayed-ACK before its final segment is sent.
        try:
            sock = websocket.transport.get_extra_info("socket")
            if sock is not None:
                sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        except (AttributeError, OSError):
            pass  # some websockets versions enable TCP_NODELAY by default

        # One-slot mailbox holding this client's most recent undelivered frame;
        # a dedicated sender task drains it (see _sender).
        queue = asyncio.Queue(maxsize=1)
        self.clients[websocket] = queue
        print(
            f"[net] client connected ({len(self.clients)} total)", flush=True)

        sender = asyncio.create_task(self._sender(websocket, queue))
        try:
            # No inbound messages are expected; iterating keeps the connection
            # open and returns when the client disconnects.
            async for _message in websocket:
                pass
        except Exception:
            pass
        finally:
            sender.cancel()
            self.clients.pop(websocket, None)
            print(f"[net] client disconnected ({len(self.clients)} total)",
                  flush=True)

    async def _sender(self, websocket, queue):
        """Transmit frames to one client, one at a time.

        Because the mailbox holds at most one frame, frames submitted while a
        send is in progress collapse to the newest, so the client never receives
        a stale backlog. A send that cannot complete within the timeout removes
        the client by closing the connection.
        """
        try:
            while True:
                frame = await queue.get()
                await asyncio.wait_for(websocket.send(frame), timeout=2.0)
        except asyncio.CancelledError:
            pass
        except Exception:
            try:
                await websocket.close()
            except Exception:
                pass

    # -- Broadcast (invoked from the render thread) -------------------------

    def broadcast_frame(self, jpeg_bytes):
        """Transmit a JPEG frame to all connected clients.

        Thread-safe; may be called from the render thread. Returns immediately
        if no client is connected.
        """
        if not self.clients or self.loop is None:
            return
        self.loop.call_soon_threadsafe(self._enqueue_latest, jpeg_bytes)

    def _enqueue_latest(self, jpeg_bytes):
        # Runs on the event-loop thread. For each client, replace any unsent
        # frame with this one so that only the most recent frame is delivered.
        for queue in self.clients.values():
            if queue.full():
                try:
                    queue.get_nowait()
                except asyncio.QueueEmpty:
                    pass
            try:
                queue.put_nowait(jpeg_bytes)
            except asyncio.QueueFull:
                pass

    def stop(self):
        """Stop the server event loop."""
        if self.loop is not None:
            self.loop.call_soon_threadsafe(self.loop.stop)
