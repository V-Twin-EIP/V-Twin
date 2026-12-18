# ruff: noqa: E501 - report strings and table rows are kept on one line for readability
"""Pool alternating before/after browser blocks and worker profiles into one report (#47).

    uv run --locked --extra api python scripts/compare_variants.py \\
        --browser ab/before-1.json ab/after-1.json ... \\
        --profile profile-before.json profile-after.json \\
        --output benchmarks/reports/worker-startup-<date>.json

Each browser file comes from ``scripts/benchmark_browser.py --variant``; each
profile from ``scripts/profile_worker.py``. Writes a JSON report with every raw
attempt and a Markdown summary next to it.
"""

import argparse
import json
import math
import statistics
from pathlib import Path
from typing import Any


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


def attempts(report: dict[str, Any]) -> dict[str, list[float]]:
    raw = report["raw"]
    runs = [r for r in raw["runs"] if not r["warmup"] and r["record"] and r["correct"]]

    def ok(items: list[dict[str, Any]]) -> list[float]:
        return [
            i["record"]["completeMs"]
            for i in items
            if i["record"] and i["record"]["status"] == "ok"
        ]

    return {
        "run_first_ms": [r["record"]["firstChartMs"] for r in runs],
        "run_complete_ms": [r["record"]["completeMs"] for r in runs],
        "open_fetched_ms": ok([o for o in raw["opens"] if o["expected"] == "fetched"]),
        "axis_ms": ok(raw["axes"]),
    }


def main() -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--browser", nargs="+", type=Path, required=True)
    parser.add_argument("--profile", nargs="+", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()

    blocks = []
    for path in args.browser:
        report = json.loads(path.read_text(encoding="utf-8"))
        blocks.append(
            {
                "file": path.name,
                "variant": report["variant"],
                "python_commit": report["source"]["python_source"]["commit"],
                "python_src_modified": report["source"]["python_source"]["src_modified"],
                "captured_at_utc": report["captured_at_utc"],
                "runs_correct": report["counts"]["runs_correct"],
                "runs_measured": report["counts"]["runs_measured"],
                "failures": report["failures"],
                "peak_app_rss_bytes": report["memory"]["campaign"].get("peak_app_rss_bytes"),
                "attempts": attempts(report),
            }
        )
    first = json.loads(args.browser[0].read_text(encoding="utf-8"))
    variants: dict[str, Any] = {}
    for block in blocks:
        pooled = variants.setdefault(
            block["variant"], {"blocks": 0, "commit": block["python_commit"], "series": {}}
        )
        pooled["blocks"] += 1
        for name, values in block["attempts"].items():
            pooled["series"].setdefault(name, []).extend(values)
    for pooled in variants.values():
        pooled["summary"] = {name: summary(values) for name, values in pooled["series"].items()}
    profiles = [json.loads(p.read_text(encoding="utf-8")) for p in args.profile]
    report = {
        "record_type": "optimization_comparison",
        "issue": 47,
        "protocol": "docs/performance.md, repetitions rule 7: alternating blocks of 10 measured attempts per version after warm-ups, same machine, workload and settings",
        "workload": first["workload"],
        "browser": first["browser"],
        "environment": first["environment"],
        "bench_checkout_commit": first["source"]["commit"],
        "blocks": blocks,
        "variants": variants,
        "worker_profiles": profiles,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")

    before, after = variants["before"]["summary"], variants["after"]["summary"]
    prof = {p["variant"]: p for p in profiles}

    def row(label: str, key: str) -> str:
        b, a = before[key], after[key]
        change = (a["median"] - b["median"]) / b["median"] * 100
        return f"| {label} | {b['median']:.0f} (p95 {b['p95_nearest_rank']:.0f}, sd {b['stdev']:.0f}) | {a['median']:.0f} (p95 {a['p95_nearest_rank']:.0f}, sd {a['stdev']:.0f}) | {change:+.0f} % |"

    def prow(label: str, key: str, sub: str) -> str:
        b = prof["before"][key][sub] if sub else prof["before"][key]
        a = prof["after"][key][sub] if sub else prof["after"][key]
        return f"| {label} | {b['median']:.0f} (p95 {b['p95_nearest_rank']:.0f}) | {a['median']:.0f} (p95 {a['p95_nearest_rank']:.0f}) | {(a['median'] - b['median']) / b['median'] * 100:+.0f} % |"

    lines = [
        f"# Worker start-up optimization — before/after ({report['blocks'][0]['captured_at_utc'][:10]})",
        "",
        f"**Issue:** #47. **Before:** `{variants['before']['commit'][:7]}`. **After:** `{variants['after']['commit'][:7]}`. **Machine:** `{first['environment']['machine_label']}`, {first['browser']['name']} {first['browser']['version']} headless. **Protocol:** {variants['before']['blocks']} + {variants['after']['blocks']} alternating blocks of 10 measured attempts (1 warm-up each), same workload and settings. Generated by `scripts/compare_variants.py`; raw attempts in the JSON file of the same name.",
        "",
        "## Worker alone (`scripts/profile_worker.py`)",
        "",
        "| Measure, ms | Before | After | Change |",
        "| :--- | ---: | ---: | ---: |",
        prow(
            "Import of the worker entry module (15 fresh interpreters)", "imports", "cumulative_ms"
        ),
        prow("Spawned worker, start to exit (30 runs)", "spawned_worker_wall_ms", ""),
        "",
        f"SciPy imported by the worker: before {prof['before']['imports']['scipy_imported']}, after {prof['after']['imports']['scipy_imported']}.",
        "",
        "## User-visible path (`scripts/benchmark_browser.py`)",
        "",
        "| Measure, ms | Before: median (p95, sd) | After: median (p95, sd) | Change |",
        "| :--- | ---: | ---: | ---: |",
        row("Click → first readable chart", "run_first_ms"),
        row("Click → both cases drawn", "run_complete_ms"),
        row("Open a stored result, fetched (control)", "open_fetched_ms"),
        row("Change curve axis (control)", "axis_ms"),
        "",
        "Correct results: "
        + ", ".join(f"{b['file']} {b['runs_correct']}/{b['runs_measured']}" for b in blocks)
        + ". Failures: "
        + str(sum(len(b["failures"]) for b in blocks))
        + ".",
        "",
        "Per-block medians of click → first readable chart: "
        + ", ".join(
            f"{b['variant']} {statistics.median(b['attempts']['run_first_ms']):.0f}" for b in blocks
        )
        + ".",
        "",
    ]
    args.output.with_suffix(".md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(
        json.dumps(
            {
                v: {k: round(s["median"]) for k, s in p["summary"].items()}
                for v, p in variants.items()
            }
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
