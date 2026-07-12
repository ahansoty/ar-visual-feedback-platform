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
  * Frames are sent to all clients concurrently, so a slow client cannot delay
    delivery to others. Each send is bounded by a timeout, and a client that
    fails to respond (for example, a headset that has been powered off or moved
    out of range) is removed so that its connection cannot stall the broadcast.

This module transports image frames only and has no knowledge of their content,
and therefore does not require modification when the signal or visualization is
changed.
"""

import asyncio
import threading

import websockets

import config


class FrameStreamer:
    def __init__(self, host=config.WEBSOCKET_HOST, port=config.WEBSOCKET_PORT):
        self.host = host
        self.port = port
        self.clients = set()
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
        return await websockets.serve(
            self._handler, self.host, self.port,
            max_size=10 * 1024 * 1024,
            ping_interval=20,
            ping_timeout=10,
        )

    async def _handler(self, websocket, *_):
        """Per-client coroutine; remains active until the client disconnects.

        The variadic parameter accommodates the optional path argument passed by
        older versions of the websockets library, allowing this handler to work
        across versions.
        """
        self.clients.add(websocket)
        print(f"[net] client connected ({len(self.clients)} total)", flush=True)
        try:
            # No inbound messages are expected; iterating keeps the connection
            # open and returns when the client disconnects.
            async for _message in websocket:
                pass
        except Exception:
            pass
        finally:
            self.clients.discard(websocket)
            print(f"[net] client disconnected ({len(self.clients)} total)",
                  flush=True)

    # -- Broadcast (invoked from the render thread) -------------------------

    def broadcast_frame(self, jpeg_bytes):
        """Transmit a JPEG frame to all connected clients.

        Thread-safe; may be called from the render thread. Returns immediately
        if no client is connected.
        """
        if not self.clients or self.loop is None:
            return
        asyncio.run_coroutine_threadsafe(self._broadcast(jpeg_bytes), self.loop)

    async def _broadcast(self, data):
        # Snapshot the client set, as it may be modified during the awaits.
        clients = list(self.clients)
        if not clients:
            return
        results = await asyncio.gather(*(self._safe_send(c, data)
                                         for c in clients))
        for client, ok in zip(clients, results):
            if not ok:
                self.clients.discard(client)

    async def _safe_send(self, client, data):
        try:
            await asyncio.wait_for(client.send(data), timeout=2.0)
            return True
        except Exception:
            return False

    def stop(self):
        """Stop the server event loop."""
        if self.loop is not None:
            self.loop.call_soon_threadsafe(self.loop.stop)
