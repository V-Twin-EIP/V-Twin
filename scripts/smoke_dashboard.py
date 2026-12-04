"""Browser smoke test of the built dashboard (#51), cross-platform.

Produces a CLI export in a separate workspace, starts ``vtwin serve`` with the
built UI on a free port, then drives Google Chrome through
``web/scripts/dashboard-smoke.mjs``: two cases compared, an invalid input refused
with its field path, and the CLI-export import fallback.

    uv run --locked --extra api python scripts/smoke_dashboard.py [--screenshot shot.png]

Prerequisites: ``npm --prefix web ci``, ``npm --prefix web run build``, Google Chrome.
"""

import argparse
import contextlib
import json
import os
import secrets
import shutil
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parents[1]


def vtwin(*args: str, **kwargs: object) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-m", "vtwin", *args],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=True,
        **kwargs,  # type: ignore[arg-type]
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--screenshot", type=Path)
    parser.add_argument("--headed", action="store_true")
    args = parser.parse_args()
    node = shutil.which("node")
    if node is None or not (ROOT / "web/dist/index.html").is_file():
        parser.error("Requires Node.js and a built UI (npm --prefix web run build).")
    with tempfile.TemporaryDirectory(prefix="vtwin-smoke-ui-") as scratch:
        cli_dir, serve_dir = Path(scratch) / "cli", Path(scratch) / "serve"
        case = ROOT / "examples/cases/kinematics-ref-2000rpm.json"
        run_id = json.loads(vtwin("run", str(case), "--data-dir", str(cli_dir)).stdout)["run"][
            "run_id"
        ]
        export = Path(scratch) / "export.json"
        vtwin("export", run_id, "--data-dir", str(cli_dir), "--output", str(export))
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
        token = secrets.token_urlsafe(32)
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
                str(serve_dir),
            ],
            cwd=ROOT,
            env={**os.environ, "VTWIN_SESSION_TOKEN": token},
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
            command = [
                node,
                str(ROOT / "web/scripts/dashboard-smoke.mjs"),
                "--url",
                f"http://127.0.0.1:{port}/#session={token}",
                "--export",
                str(export),
            ]
            if args.screenshot:
                command += ["--screenshot", str(args.screenshot.resolve())]
            if args.headed:
                command.append("--headed")
            result = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, timeout=300)
        finally:
            server.terminate()
            try:
                server.wait(10)
            except subprocess.TimeoutExpired:
                server.kill()
    print(result.stdout.strip() or result.stderr[-2000:])
    if result.returncode == 0:
        print("PASS: dashboard compares two cases, refuses an invalid input, imports a CLI export.")
    return result.returncode


if __name__ == "__main__":
    raise SystemExit(main())
