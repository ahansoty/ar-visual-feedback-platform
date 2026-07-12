"""Benchmark / diagnostic WebSocket client for the compute host.

Connects to the compute host's frame server, receives JPEG frames for a fixed
duration, and reports achieved throughput. Requires no HoloLens: it stands in
for the headset so the full render -> encode -> WebSocket path can be measured
on the compute host alone.

Usage:
    python benchmark_client.py [--seconds 10] [--host 127.0.0.1] [--port 8765]
"""

import argparse
import asyncio
import statistics
import time

import websockets


async def run(host, port, seconds):
    uri = f"ws://{host}:{port}"
    print(f"[bench] connecting to {uri} ...", flush=True)
    sizes = []
    arrivals = []
    async with websockets.connect(uri, max_size=None) as ws:
        print(f"[bench] connected; receiving for {seconds:.0f}s ...", flush=True)
        t_end = time.perf_counter() + seconds
        while True:
            remaining = t_end - time.perf_counter()
            if remaining <= 0:
                break
            try:
                frame = await asyncio.wait_for(ws.recv(), timeout=remaining)
            except asyncio.TimeoutError:
                break
            arrivals.append(time.perf_counter())
            sizes.append(len(frame))

    n = len(sizes)
    if n == 0:
        print("[bench] NO FRAMES RECEIVED.")
        return

    span = arrivals[-1] - arrivals[0] if n > 1 else 0.0
    fps = (n - 1) / span if span > 0 else float(n)
    intervals = [b - a for a, b in zip(arrivals, arrivals[1:])]
    mean_iv = statistics.mean(intervals) if intervals else 0.0
    jitter = statistics.pstdev(intervals) if len(intervals) > 1 else 0.0
    # A "gap" is an interval more than 3x the mean (a dropped/late frame).
    gaps = [iv for iv in intervals if mean_iv and iv > 3 * mean_iv]

    kb = [s / 1024.0 for s in sizes]
    print("\n================= BENCHMARK RESULTS =================")
    print(f"  target FPS            : {1000/33:.1f} Hz (33 ms interval)")
    print(f"  frames received       : {n}")
    print(f"  measurement span      : {span:.2f} s")
    print(f"  achieved FPS          : {fps:.1f} Hz")
    print(f"  mean frame size       : {statistics.mean(kb):.1f} KB")
    print(f"  max  frame size       : {max(kb):.1f} KB")
    print(f"  mean inter-frame gap  : {mean_iv*1000:.1f} ms")
    print(f"  jitter (stddev)       : {jitter*1000:.1f} ms")
    print(f"  gaps (>3x mean)       : {len(gaps)}")
    print("=====================================================\n")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--seconds", type=float, default=10.0)
    p.add_argument("--host", default="127.0.0.1")
    p.add_argument("--port", type=int, default=8765)
    args = p.parse_args()
    asyncio.run(run(args.host, args.port, args.seconds))


if __name__ == "__main__":
    main()
