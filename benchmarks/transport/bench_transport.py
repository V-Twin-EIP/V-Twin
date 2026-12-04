"""Transport benchmark for V-Twin (#42): MQTT v5 QoS 1 against HTTP/REST on one machine.

Both paths carry the same synthetic samples as the MQTT POC (#35), produced by the
same generator (``make_sample``) and checked by the same consumer logic (``Stats``):
contract validation, losses, duplicates, reordering and end-to-end latency.

- **MQTT**: producer -> local Mosquitto broker -> subscriber, QoS 1, persistent
  sessions (the POC settings).
- **HTTP/REST**: producer -> ``POST /api/v1/telemetry`` on a local HTTP/1.1 server
  with keep-alive. One request per sample; the producer waits for ``204`` and
  retries the same sample until it is acknowledged (at least once, like QoS 1).

Producer and receiver share the wall clock, so latencies are local only: no network.
CPU is the user + system time of every process involved (bench process, plus the
broker for MQTT), measured on the load scenarios only.

Run from the repository root (Mosquitto must be installed):

    uv run --no-project --with paho-mqtt==2.1.0 --with psutil==7.1.3 \
        python benchmarks/transport/bench_transport.py --repeat 3

This benchmark is local and synthetic: it does not cover a real network, a vehicle,
WebSocket or SSE.
"""

import argparse
import contextlib
import http.client
import importlib.metadata
import json
import os
import platform
import signal
import socket
import statistics
import subprocess
import sys
import threading
import time
from datetime import UTC, datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

import psutil

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "poc" / "mqtt-telemetry"))

from poc_mqtt import (  # noqa: E402  (shared generator and consumer from #35)
    TOPIC,
    Broker,
    Stats,
    make_sample,
    new_consumer,
    new_producer,
    percentile,
)

HTTP_HOST = "127.0.0.1"
HTTP_PORT = 18831
HTTP_PATH = "/api/v1/telemetry"

SCENARIOS: dict[str, dict[str, Any]] = {
    "load_500hz": {"rate_hz": 500, "duration_s": 10},
    "load_2000hz": {"rate_hz": 2000, "duration_s": 10},
    "receiver_restart": {"rate_hz": 50, "duration_s": 20, "event": "restart"},
}
TRANSPORTS = ("mqtt", "http")


def git_commit() -> str:
    out = subprocess.run(
        ["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, capture_output=True, text=True
    )
    return out.stdout.strip() or "unknown"


def cpu_s(process: psutil.Process | None) -> float:
    if process is None:
        return 0.0
    with_children = process.cpu_times()
    return with_children.user + with_children.system


def summarize(
    stats: Stats, published: int, publish_s: float, drain_s: float, cpu: float | None
) -> dict[str, Any]:
    lat = stats.latencies_ms
    received = len(stats.seen)
    return {
        "published": published,
        "received_unique": received,
        "lost": published - received,
        "duplicates_discarded": stats.duplicates,
        "out_of_order": stats.out_of_order,
        "invalid_rejected": stats.invalid,
        "achieved_send_rate_hz": round(published / publish_s, 1) if publish_s else None,
        "delivered_rate_hz": round(received / (publish_s + drain_s), 1),
        "latency_ms": {
            "p50": percentile(lat, 0.50),
            "p95": percentile(lat, 0.95),
            "p99": percentile(lat, 0.99),
            "max": max(lat) if lat else None,
            "mean": statistics.fmean(lat) if lat else None,
        },
        "payload_bytes_mean": statistics.fmean(stats.payload_bytes)
        if stats.payload_bytes
        else None,
        "cpu_s_total": None if cpu is None else round(cpu, 3),
        "publish_wall_s": round(publish_s, 3),
        "drain_after_publish_s": round(drain_s, 3),
    }


def pace(start: float, seq: int, period: float) -> None:
    delay = start + seq * period - time.monotonic()
    if delay > 0:
        time.sleep(delay)


def wait_for(stats: Stats, expected: int, timeout_s: float = 15) -> None:
    deadline = time.monotonic() + timeout_s
    while len(stats.seen) < expected and time.monotonic() < deadline:
        time.sleep(0.05)


# ---------------------------------------------------------------------- MQTT
def run_mqtt(
    broker: Broker, name: str, rate_hz: float, duration_s: float, event: str | None = None
) -> dict[str, Any]:
    broker.reset()
    broker.start()
    stats = Stats()
    tag = f"bench-{name}-{time.time_ns()}"
    consumer = new_consumer(stats, f"consumer-{tag}")
    time.sleep(0.5)  # persistent subscription exists before the first sample
    producer = new_producer(f"producer-{tag}")
    time.sleep(0.2)
    me = psutil.Process()
    broker_proc = psutil.Process(broker.process.pid) if broker.process else None
    cpu0 = cpu_s(me) + cpu_s(broker_proc)

    def restart() -> None:
        time.sleep(duration_s * 0.3)
        broker.stop(signal.SIGTERM)
        time.sleep(3)
        broker.start()

    injector = threading.Thread(target=restart) if event == "restart" else None
    if injector:
        injector.start()
    total, period = int(rate_hz * duration_s), 1.0 / rate_hz
    t0 = time.monotonic()
    for seq in range(total):
        pace(t0, seq, period)
        producer.publish(TOPIC, json.dumps(make_sample(seq, seq * period)), qos=1)
    publish_s = time.monotonic() - t0
    if injector:
        injector.join()
    wait_for(stats, total)
    drain_s = time.monotonic() - t0 - publish_s
    cpu = None if event else cpu_s(me) + cpu_s(broker_proc) - cpu0
    producer.disconnect()
    producer.loop_stop()
    consumer.disconnect()
    consumer.loop_stop()
    broker.stop()
    return summarize(stats, total, publish_s, drain_s, cpu)


# ---------------------------------------------------------------------- HTTP
class Receiver:
    """A minimal REST endpoint: one POST per sample, 204 once it is recorded."""

    def __init__(self, stats: Stats) -> None:
        self.stats = stats
        self.server: ThreadingHTTPServer | None = None
        self.thread: threading.Thread | None = None
        self.connections: set[socket.socket] = set()

    def start(self) -> None:
        stats, connections = self.stats, self.connections

        class Handler(BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.1"  # keep-alive: one TCP connection per producer

            def setup(self) -> None:
                super().setup()
                connections.add(self.connection)

            def do_POST(self) -> None:
                body = self.rfile.read(int(self.headers.get("Content-Length", 0)))
                if self.path != HTTP_PATH:
                    self.send_response(404)
                else:
                    stats.on_payload(body)
                    self.send_response(204)
                self.send_header("Content-Length", "0")
                self.end_headers()

            def log_message(self, *_args: Any) -> None:
                return

        ThreadingHTTPServer.allow_reuse_address = True
        self.server = ThreadingHTTPServer((HTTP_HOST, HTTP_PORT), Handler)
        self.server.daemon_threads = True
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()

    def stop(self) -> None:
        """Stop like a crashed service: listener and open keep-alive connections close."""
        if self.server:
            self.server.shutdown()
            self.server.server_close()
            for connection in list(self.connections):
                with contextlib.suppress(OSError):
                    connection.shutdown(socket.SHUT_RDWR)
                connection.close()
            self.connections.clear()
            self.server = None


class HttpProducer:
    """Synchronous producer: keeps a backlog while the receiver is unreachable."""

    def __init__(self) -> None:
        self.conn: http.client.HTTPConnection | None = None
        self.backlog: list[bytes] = []
        self.retries = 0

    def _send(self, body: bytes) -> bool:
        try:
            if self.conn is None:
                self.conn = http.client.HTTPConnection(HTTP_HOST, HTTP_PORT, timeout=2)
            self.conn.request("POST", HTTP_PATH, body, {"Content-Type": "application/json"})
            response = self.conn.getresponse()
            response.read()
            return response.status == 204
        except (OSError, http.client.HTTPException):
            if self.conn is not None:
                self.conn.close()
            self.conn = None
            self.retries += 1
            return False

    def flush(self) -> None:
        while self.backlog and self._send(self.backlog[0]):
            self.backlog.pop(0)

    def publish(self, body: bytes) -> None:
        self.backlog.append(body)
        self.flush()

    def drain(self, timeout_s: float = 15) -> None:
        deadline = time.monotonic() + timeout_s
        while self.backlog and time.monotonic() < deadline:
            self.flush()
            if self.backlog:
                time.sleep(0.1)

    def close(self) -> None:
        if self.conn is not None:
            self.conn.close()


def run_http(name: str, rate_hz: float, duration_s: float, event: str | None = None) -> dict:
    stats = Stats()
    receiver = Receiver(stats)
    receiver.start()
    producer = HttpProducer()
    me = psutil.Process()
    cpu0 = cpu_s(me)
    t0 = time.monotonic()

    def restart() -> None:
        time.sleep(duration_s * 0.3)
        receiver.stop()
        time.sleep(3)
        receiver.start()

    injector = threading.Thread(target=restart) if event == "restart" else None
    if injector:
        injector.start()
    total, period = int(rate_hz * duration_s), 1.0 / rate_hz
    for seq in range(total):
        pace(t0, seq, period)
        producer.publish(json.dumps(make_sample(seq, seq * period)).encode())
    publish_s = time.monotonic() - t0
    if injector:
        injector.join()
    producer.drain()
    wait_for(stats, total)
    drain_s = time.monotonic() - t0 - publish_s
    cpu = None if event else cpu_s(me) - cpu0
    producer.close()
    receiver.stop()
    result = summarize(stats, total, publish_s, drain_s, cpu)
    result["http_retries"] = producer.retries
    return result


# ---------------------------------------------------------------------- main
def free(port: int) -> bool:
    with socket.socket() as probe:
        return probe.connect_ex(("127.0.0.1", port)) != 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--repeat", type=int, default=3)
    parser.add_argument("--only", nargs="*", choices=sorted(SCENARIOS))
    parser.add_argument("--transports", nargs="*", choices=TRANSPORTS, default=list(TRANSPORTS))
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if not (free(18830) and free(HTTP_PORT)):
        raise SystemExit("Ports 18830 and 18831 must be free.")
    broker = Broker()
    results = []
    try:
        for name in args.only or list(SCENARIOS):
            for rep in range(args.repeat):
                for transport in args.transports:  # alternate to spread machine noise
                    settings = SCENARIOS[name]
                    if transport == "mqtt":
                        result = run_mqtt(broker, name, **settings)
                    else:
                        result = run_http(name, **settings)
                    result = {
                        "scenario": name,
                        "transport": transport,
                        "repetition": rep + 1,
                        **settings,
                        **result,
                    }
                    results.append(result)
                    keys = ("scenario", "transport", "repetition", "published", "lost")
                    line = {k: result[k] for k in keys}
                    line["p95_ms"] = result["latency_ms"]["p95"]
                    print(json.dumps(line), flush=True)
    finally:
        broker.cleanup()
    report = {
        "record_type": "transport_benchmark",
        "issue": 42,
        "created_at_utc": datetime.now(UTC).isoformat().replace("+00:00", "Z"),
        "commit": git_commit(),
        "data": "synthetic, declared (no vehicle); generator and contract from #35",
        "environment": {
            "platform": platform.platform(),
            "machine": platform.machine(),
            "cpu_count": os.cpu_count(),
            "python": sys.version.split()[0],
            "paho_mqtt": importlib.metadata.version("paho-mqtt"),
            "psutil": importlib.metadata.version("psutil"),
            "broker": broker.version(),
        },
        "settings": {
            "mqtt": "MQTT v5, QoS 1, clean_start=False, session expiry 3600 s, Mosquitto local",
            "http": "HTTP/1.1 keep-alive, one POST per sample, 204 ack, retry until acked",
            "payload": "JSON, contract vtwin.telemetry-sample 0.1.0",
            "latency": "receiver wall clock minus source_ts_ns, same host",
            "cpu": "user+system s of the bench process (+ broker for MQTT), load scenarios",
            "scenarios": SCENARIOS,
        },
        "results": results,
    }
    if args.output:
        args.output.write_text(json.dumps(report, indent=2) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
