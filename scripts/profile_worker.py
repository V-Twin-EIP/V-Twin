"""Profile the cost of one spawned kinematics worker (#47), independent of the browser.

Two measurements, on whatever ``vtwin`` source the interpreter imports (set
``PYTHONPATH=<checkout>/src`` to profile another checkout):

1. Import time of the worker entry module, from ``python -X importtime`` in fresh
   interpreters, with the heaviest top-level imports.
2. Wall time of a full worker, as the coordinator runs it: a ``spawn`` child
   process computing one prepared demo run, from ``start()`` to exit.

    uv run --locked --extra api python scripts/profile_worker.py --output artifacts/profile.json
"""

import argparse
import json
import math
import multiprocessing
import re
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
CASE = ROOT / "examples/cases/kinematics-ref-2000rpm.json"
LINE = re.compile(r"import time:\s+(\d+) \|\s+(\d+) \|(\s*)(\S+)")


def summary(values: list[float]) -> dict[str, float]:
    ordered = sorted(values)
    return {
        "count": len(ordered),
        "median": statistics.median(ordered),
        "p95_nearest_rank": ordered[math.ceil(0.95 * len(ordered)) - 1],
        "minimum": ordered[0],
        "maximum": ordered[-1],
        "stdev": statistics.stdev(ordered) if len(ordered) > 1 else 0.0,
    }


def import_profile(repeats: int) -> dict[str, Any]:
    totals: list[float] = []
    last: list[tuple[float, int, str]] = []
    for _ in range(repeats):
        result = subprocess.run(
            [sys.executable, "-X", "importtime", "-c", "import vtwin.bootstrap"],
            capture_output=True,
            text=True,
            check=True,
        )
        rows = []
        for line in result.stderr.splitlines():
            match = LINE.match(line)
            if match:
                rows.append((int(match.group(2)) / 1000, len(match.group(3)), match.group(4)))
        totals.append(next(ms for ms, _, name in rows if name == "vtwin.bootstrap"))
        last = rows
    heaviest = sorted((r for r in last if r[1] <= 5), reverse=True)[:8]
    return {
        "module": "vtwin.bootstrap (worker entry point)",
        "cumulative_ms": summary(totals),
        "heaviest_imports_last_run": [
            {"module": name, "cumulative_ms": ms, "depth": depth} for ms, depth, name in heaviest
        ],
        "scipy_imported": any(name.startswith("scipy") for _, _, name in last),
    }


def worker_profile(runs: int) -> dict[str, Any]:
    from vtwin.bootstrap import compute_in_worker, create_run_service

    document = json.loads(CASE.read_text(encoding="utf-8"))
    context = multiprocessing.get_context("spawn")
    walls: list[float] = []
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as scratch:
        data = Path(scratch)
        service = create_run_service(data)
        for index in range(runs + 1):  # the first one is a warm-up
            run_id = service.prepare(document).run_id
            process = context.Process(
                target=compute_in_worker, args=(str(data), run_id, "WARNING", "text", "profile")
            )
            start = time.perf_counter()
            process.start()
            process.join(60)
            elapsed = (time.perf_counter() - start) * 1000
            if process.exitcode != 0:
                raise RuntimeError(f"Worker exited with {process.exitcode}.")
            service.publish(run_id)
            if index:
                walls.append(elapsed)
    return {"spawned_worker_wall_ms": summary(walls), "warmups": 1}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--variant", required=True, help="Label, e.g. before or after")
    parser.add_argument("--runs", type=int, default=30)
    parser.add_argument("--imports", type=int, default=15)
    args = parser.parse_args()
    import vtwin

    source = Path(vtwin.__file__).resolve().parents[2]
    commit = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=source, capture_output=True, text=True, check=False
    ).stdout.strip()
    dirty = subprocess.run(
        ["git", "status", "--porcelain", "--untracked-files=no", "--", "src"],
        cwd=source,
        capture_output=True,
        text=True,
        check=False,
    ).stdout.strip()
    report = {
        "record_type": "worker_profile",
        "variant": args.variant,
        "source_commit": commit or None,
        "source_src_modified": bool(dirty),
        "python": sys.version.split()[0],
        "platform": sys.platform,
        "imports": import_profile(args.imports),
        **worker_profile(args.runs),
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(
        json.dumps(
            {
                "variant": args.variant,
                "import_ms": report["imports"]["cumulative_ms"]["median"],
                "worker_ms": report["spawned_worker_wall_ms"]["median"],
            }
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
