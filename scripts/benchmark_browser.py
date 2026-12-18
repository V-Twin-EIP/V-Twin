# ruff: noqa: E501 - report strings and table rows are kept on one line for readability
"""Browser campaign of #46: click to readable chart, stored-result open, curve change.

Starts ``vtwin serve`` with the built dashboard on a free port, drives an installed
Google Chrome through ``web/scripts/browser-bench.mjs`` (Playwright, real UI clicks)
and samples resident memory of two process groups every 50 ms: the application
(server and spawned workers) and the dedicated browser profile. Writes raw records,
summaries and a Markdown report.

    uv run --locked --extra api python scripts/benchmark_browser.py \\
        --label raphael-m4-16gb --output benchmarks/reports/browser-baseline-<date>.json

Prerequisites: ``npm --prefix web ci``, ``npm --prefix web run build`` and Google Chrome.
``--quick`` runs 1 warm-up and 3 attempts per series, without timing thresholds.
"""

import argparse
import contextlib
import json
import math
import os
import platform
import secrets
import shutil
import socket
import statistics
import subprocess
import sys
import tempfile
import threading
import time
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import httpx
import psutil

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "web" / "scripts" / "browser-bench.mjs"
SAMPLE_INTERVAL_S = 0.05


def summary(values: list[float]) -> dict[str, Any]:
    if not values:
        return {"count": 0}
    ordered = sorted(values)
    return {
        "count": len(ordered),
        "median": statistics.median(ordered),
        "p95_nearest_rank": ordered[math.ceil(0.95 * len(ordered)) - 1],
        "minimum": ordered[0],
        "maximum": ordered[-1],
        "stdev": statistics.stdev(ordered) if len(ordered) > 1 else 0.0,
    }


def _tree_rss(root: psutil.Process) -> tuple[int, int, int]:
    """Sum RSS over a process and its descendants; return (bytes, processes, errors)."""
    total, count, errors = 0, 0, 0
    try:
        processes = [root, *root.children(recursive=True)]
    except psutil.Error:
        return 0, 0, 1
    for process in processes:
        try:
            total += process.memory_info().rss
            count += 1
        except psutil.Error:
            errors += 1
    return total, count, errors


class GroupSampler:
    """Every tick: app group (server tree) and browser group (dedicated profile)."""

    def __init__(self, server_pid: int, profile: str) -> None:
        self.server = psutil.Process(server_pid)
        self.profile = profile
        self.browser: psutil.Process | None = None
        self.samples: list[dict[str, Any]] = []
        self.errors = 0
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._loop, daemon=True)

    def _find_browser(self) -> psutil.Process | None:
        for process in psutil.process_iter(["cmdline"]):
            cmdline = process.info.get("cmdline") or []
            joined = " ".join(cmdline)
            if self.profile in joined and "--type=" not in joined:
                return process
        return None

    def _loop(self) -> None:
        while not self._stop.is_set():
            if self.browser is None or not self.browser.is_running():
                self.browser = self._find_browser()
            app, app_n, app_err = _tree_rss(self.server)
            browser, browser_n, browser_err = _tree_rss(self.browser) if self.browser else (0, 0, 0)
            self.errors += app_err + browser_err
            self.samples.append(
                {
                    "t_epoch_ms": time.time() * 1000,
                    "app_rss_bytes": app,
                    "app_processes": app_n,
                    "browser_rss_bytes": browser,
                    "browser_processes": browser_n,
                }
            )
            self._stop.wait(SAMPLE_INTERVAL_S)

    def start(self) -> None:
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()
        self._thread.join(5)

    def window(self, start_ms: float, end_ms: float) -> dict[str, Any]:
        ticks = [s for s in self.samples if start_ms <= s["t_epoch_ms"] <= end_ms]
        if not ticks:
            return {"samples": 0}
        return {
            "samples": len(ticks),
            "peak_app_rss_bytes": max(s["app_rss_bytes"] for s in ticks),
            "peak_browser_rss_bytes": max(s["browser_rss_bytes"] for s in ticks),
            "peak_sum_rss_bytes": max(s["app_rss_bytes"] + s["browser_rss_bytes"] for s in ticks),
            "max_app_processes": max(s["app_processes"] for s in ticks),
            "max_browser_processes": max(s["browser_processes"] for s in ticks),
        }


def free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def git(*args: str) -> str | None:
    try:
        return subprocess.run(
            ["git", *args], cwd=ROOT, capture_output=True, text=True, check=True, timeout=10
        ).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return None


def python_source() -> dict[str, Any]:
    """Commit of the checkout whose ``vtwin`` package the server imports."""
    code = "import pathlib, vtwin; print(pathlib.Path(vtwin.__file__).resolve().parents[2])"
    root = subprocess.run(
        [sys.executable, "-c", code], capture_output=True, text=True, check=True
    ).stdout.strip()
    commit = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=root, capture_output=True, text=True, check=False
    ).stdout.strip()
    modified = subprocess.run(
        ["git", "status", "--porcelain", "--untracked-files=no", "--", "src"],
        cwd=root,
        capture_output=True,
        text=True,
        check=False,
    ).stdout.strip()
    return {
        "commit": commit or None,
        "src_modified": bool(modified),
        "same_checkout": Path(root) == ROOT,
    }


def inventory(label: str, browser: dict[str, Any]) -> dict[str, Any]:
    with tempfile.TemporaryDirectory() as scratch:
        output = Path(scratch) / "inventory.json"
        subprocess.run(
            [
                sys.executable,
                str(ROOT / "scripts/performance_inventory.py"),
                "--label",
                label,
                "--browser-name",
                str(browser.get("name")),
                "--browser-version",
                str(browser.get("version")),
                "--output",
                str(output),
            ],
            cwd=ROOT,
            check=True,
            capture_output=True,
        )
        data: dict[str, Any] = json.loads(output.read_text(encoding="utf-8"))
    return data


def ms(entry: dict[str, Any]) -> str:
    if not entry.get("count"):
        return "n/a"
    return f"{entry['median']:.0f} / {entry['p95_nearest_rank']:.0f} / {entry['maximum']:.0f} (sd {entry['stdev']:.0f})"


def markdown(report: dict[str, Any]) -> str:
    env = report["environment"]
    hw = env["hardware"]
    s = report["summary"]
    mib = 2**20
    mem = report["memory"]["campaign"]
    lines = [
        f"# Browser baseline — {report['captured_at_utc'][:10]}",
        "",
        f"**Path measured:** {report['path_measured']}. **Machine:** `{env['machine_label']}` ({hw['cpu_model']}, {hw['physical_memory_bytes'] / 2**30:.0f} GiB, {hw['os']} {hw['os_release']}). **Browser:** {report['browser']['name']} {report['browser']['version']}, {'headless' if report['browser']['headless'] else 'visible window'}, viewport 1440 x 900. **Commit:** `{report['source']['commit']}`{' (tracked files modified)' if report['source']['tracked_changes'] else ''}. **Mode:** {'quick (reduced)' if report['quick'] else 'full'}.",
        "",
        "Generated by `scripts/benchmark_browser.py`; raw records are in the JSON file of the same name.",
        "",
        "## Stop points",
        "",
        "Each duration starts at the user action (`performance.now()` at the click or selection) and stops on the first animation frame where the required lines are drawn in the DOM for the expected runs and axis (`web/src/lib/timing.ts`). An HTTP response or a state update does not count.",
        "",
        "| Series | Attempts ok / total | median / p95 / max (sd), ms |",
        "| :--- | :--- | :--- |",
        f"| Click → first readable chart (reference displacement) | {s['run_first']['count']} / {report['counts']['runs_measured']} | {ms(s['run_first'])} |",
        f"| Click → both runs drawn in both charts | {s['run_complete']['count']} / {report['counts']['runs_measured']} | {ms(s['run_complete'])} |",
        f"| Open a stored result, fetched (empty client cache) | {s['open_fetched']['count']} / {report['counts']['opens_fetched']} | {ms(s['open_fetched'])} |",
        f"| Open a stored result, client cache | {s['open_cached']['count']} / {report['counts']['opens_cached']} | {ms(s['open_cached'])} |",
        f"| Change curve axis (angle ↔ time), cached | {s['axis']['count']} / {report['counts']['axes']} | {ms(s['axis'])} |",
        "",
        f"Correct results in measured runs: {report['counts']['runs_correct']} / {report['counts']['runs_measured']}. Failures recorded: {len(report['failures'])}.",
        "",
        "## Memory (sampled every 50 ms)",
        "",
        "| Group | Peak over the campaign |",
        "| :--- | :--- |",
        f"| Application: `vtwin serve` and spawned workers | {mem.get('peak_app_rss_bytes', 0) / mib:.0f} MiB |",
        f"| Browser: dedicated Chrome profile, all its processes | {mem.get('peak_browser_rss_bytes', 0) / mib:.0f} MiB |",
        f"| Sum of both groups at the same tick | {mem.get('peak_sum_rss_bytes', 0) / mib:.0f} MiB |",
        "",
        f"{report['memory']['samples']} samples, {report['memory']['collection_errors']} collection errors (processes that exited between listing and reading). RSS sums count shared pages more than once and can miss spikes shorter than the interval.",
        "",
        "## Limitations",
        "",
        *[f"- {item}" for item in report["limitations"]],
        "",
    ]
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--label", required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--quick", action="store_true")
    parser.add_argument(
        "--headed", action="store_true", help="Visible Chrome window instead of headless"
    )
    parser.add_argument("--warmups", type=int, help="Override the warm-up count")
    parser.add_argument("--attempts", type=int, help="Override the measured attempts per series")
    parser.add_argument("--variant", help="Label of the compared version, e.g. before or after")
    args = parser.parse_args()
    warmups, attempts = (1, 3) if args.quick else (3, 30)
    warmups = args.warmups if args.warmups is not None else warmups
    attempts = args.attempts if args.attempts is not None else attempts
    if not (ROOT / "web/dist/index.html").is_file():
        parser.error("Build the dashboard first: npm --prefix web run build")
    node = shutil.which("node")
    if node is None:
        parser.error("Node.js is required to drive the browser.")

    token = secrets.token_urlsafe(32)
    port = free_port()
    started = datetime.now(UTC).isoformat().replace("+00:00", "Z")
    with tempfile.TemporaryDirectory(prefix="vtwin-browser-") as scratch:
        data_dir = Path(scratch) / "data"
        profile = str(Path(scratch) / f"chrome-profile-{secrets.token_hex(4)}")
        server = subprocess.Popen(
            [
                sys.executable,
                "-m",
                "vtwin",
                "--log-level",
                "WARNING",
                "serve",
                "--port",
                str(port),
                "--web-dir",
                "web/dist",
                "--data-dir",
                str(data_dir),
            ],
            cwd=ROOT,
            env={**os.environ, "VTWIN_SESSION_TOKEN": token},
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        try:
            deadline = time.monotonic() + 30
            while True:
                with contextlib.suppress(httpx.HTTPError):
                    if httpx.get(f"http://127.0.0.1:{port}/health", timeout=1).status_code == 200:
                        break
                if server.poll() is not None or time.monotonic() > deadline:
                    raise RuntimeError("The local server did not start.")
                time.sleep(0.1)
            sampler = GroupSampler(server.pid, profile)
            sampler.start()
            time.sleep(1.0)
            idle = sampler.window(0, time.time() * 1000)
            command = [
                node,
                str(SCRIPT),
                "--url",
                f"http://127.0.0.1:{port}/#session={token}",
                "--profile",
                profile,
                "--warmups",
                str(warmups),
                "--attempts",
                str(attempts),
            ]
            if args.headed:
                command.append("--headed")
            result = subprocess.run(
                command, cwd=ROOT, capture_output=True, text=True, timeout=3600, check=False
            )
            sampler.stop()
        finally:
            server.terminate()
            try:
                server.wait(10)
            except subprocess.TimeoutExpired:
                server.kill()
        if result.returncode != 0:
            print(result.stderr[-4000:], file=sys.stderr)
            return 1
        browser_run: dict[str, Any] = json.loads(result.stdout.strip().splitlines()[-1])

    for item in browser_run["runs"]:
        item["memory"] = sampler.window(item["wallStart"], item["wallEnd"])
    measured = [r for r in browser_run["runs"] if not r["warmup"]]
    ok_runs = [
        r for r in measured if r["record"] and r["record"]["status"] == "ok" and r["correct"]
    ]

    def times(items: list[dict[str, Any]], key: str = "completeMs") -> list[float]:
        return [i["record"][key] for i in items if i["record"] and i["record"]["status"] == "ok"]

    fetched = [o for o in browser_run["opens"] if o["expected"] == "fetched"]
    cached = [o for o in browser_run["opens"] if o["expected"] == "cached"]
    mismatched = [o for o in fetched if o["record"] and o["record"]["detail"] != "fetched"]
    browser = {
        **browser_run["browser"],
        "headless": browser_run["headless"],
        "user_agent": browser_run["userAgent"],
    }
    report: dict[str, Any] = {
        "record_type": "browser_benchmark",
        "schema_version": "1.0.0",
        "protocol_version": "1.0.0",
        "captured_at_utc": started,
        "quick": args.quick,
        "product_baseline": False,
        "path_measured": "Browser dashboard (real clicks) → local API → spawned worker → paginated JSON series → Recharts lines drawn in the DOM",
        "command": " ".join(["python", "scripts/benchmark_browser.py", *sys.argv[1:]]),
        "workload": "benchmarks/workloads/kinematic-demo-v1.json (reference 2000 rpm and variant 4000 rpm, 721 samples each)",
        "browser": browser,
        "environment": inventory(args.label, browser),
        "source": {
            "commit": git("rev-parse", "HEAD"),
            "tracked_changes": bool(git("status", "--porcelain", "--untracked-files=no")),
            # The server and workers import vtwin from PYTHONPATH when it is set:
            # record which checkout's Python code was actually measured.
            "python_source": python_source(),
        },
        "variant": args.variant,
        "python": platform.python_version(),
        "counts": {
            "warmups": warmups,
            "runs_measured": len(measured),
            "runs_correct": sum(1 for r in measured if r["correct"]),
            "opens_fetched": len(fetched),
            "opens_cached": len(cached),
            "axes": len(browser_run["axes"]),
            "fetched_opens_served_from_cache": len(mismatched),
        },
        "summary": {
            "run_first": summary([r["record"]["firstChartMs"] for r in ok_runs]),
            "run_complete": summary([r["record"]["completeMs"] for r in ok_runs]),
            "open_fetched": summary(times(fetched)),
            "open_cached": summary(times(cached)),
            "axis": summary(times(browser_run["axes"])),
        },
        "memory": {
            "interval_s": SAMPLE_INTERVAL_S,
            "samples": len(sampler.samples),
            "collection_errors": sampler.errors,
            "groups": {
                "app": "vtwin serve process and descendants (spawned workers)",
                "browser": "Chrome processes of the dedicated benchmark profile",
            },
            "idle_before_browser": idle,
            "campaign": sampler.window(0, float("inf")),
        },
        "raw": browser_run,
        "failures": browser_run["failures"],
        "limitations": [
            "Kinematic demo workload only; the SCN-001 ring-liner case (#11) is not implemented",
            "One machine; the 16 GB integrated-graphics profile (Pacien) and the GTX 1050 Ti profile (Divin) are not measured yet",
            "Headless Chrome unless --headed: rendering runs without a visible window, which can differ from an interactive session"
            if browser_run["headless"]
            else "Visible Chrome window driven by Playwright",
            "Each run spawns a fresh worker process, which dominates the click-to-chart time",
            "Durations come from the page clock; they are not comparable with the API baseline's client clock span by span",
        ],
    }
    report["passed"] = not report["failures"] and len(ok_runs) == len(measured) and not mismatched
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    args.output.with_suffix(".md").write_text(markdown(report), encoding="utf-8")
    print(
        json.dumps(
            {
                "passed": report["passed"],
                "run_first_ms": report["summary"]["run_first"].get("median"),
            }
        )
    )
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
