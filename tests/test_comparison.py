"""Comparison rules and report (#24), through the domain functions and the CLI."""

import json
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import numpy as np
import pytest

from vtwin.application.comparison import (
    RunData,
    check_comparable,
    comparison_report,
    report_markdown,
)
from vtwin.domain.errors import IncompatibleComparison

EXAMPLES = Path(__file__).resolve().parents[1] / "examples" / "cases"


def run_data(rpm: float, run_id: str | None = None, **manifest: Any) -> RunData:
    """A synthetic run: closed-form slider-crank, 2 revolutions of 360 samples."""
    r, length = 0.043, 0.143
    theta = np.arange(721) * 2 * np.pi / 360
    omega = rpm * 2 * np.pi / 60
    ratio = r / length
    root = np.sqrt(1 - (ratio * np.sin(theta)) ** 2)
    displacement = r * (1 - np.cos(theta)) + length * (1 - root)
    velocity = omega * r * (np.sin(theta) + ratio * np.sin(2 * theta) / (2 * root))
    base: dict[str, Any] = {
        "case": {
            "case_id": f"KIN-{rpm:g}",
            "title": "",
            "synthetic": True,
            "sha256": "0" * 64,
            "provenance": {"operating_point.crank_speed": f"hypothèse {rpm:g}"},
        },
        "model": {"id": "slider-crank-kinematics", "version": "1.0.0"},
        "observables": [{"id": "piston_velocity_m_s", "unit": "m/s", "definition": ""}],
        "resolved_inputs_si": {
            "bore_m": 0.086,
            "stroke_m": 0.086,
            "connecting_rod_length_m": length,
            # As stored after the rpm -> rad/s -> rpm round trip.
            "crank_speed_rpm": rpm * (1 - 1e-16),
            "revolutions": 2,
            "samples_per_revolution": 360,
        },
    }
    base.update(manifest)
    return RunData(
        run_id=run_id or f"run-20261204T000000Z-{int(rpm):08x}",
        origin="workspace",
        manifest=base,
        series={
            "time_s": theta / omega,
            "crank_angle_rad": theta,
            "piston_displacement_m": displacement,
            "piston_velocity_m_s": velocity,
        },
        state="completed",
    )


def test_single_input_variant_is_accepted_with_a_synthetic_warning() -> None:
    check = check_comparable(run_data(2000), run_data(4000))
    assert check.ok
    assert check.warnings == ("Cas synthétique : les entrées contiennent des hypothèses de démo.",)


@pytest.mark.parametrize(
    ("variant", "reason"),
    [
        ({"model": {"id": "ring-liner-thermal", "version": "0.1.0"}}, "Modèles différents"),
        ({"model": {"id": "slider-crank-kinematics", "version": "2.0.0"}}, "Versions de modèle"),
        (
            {"observables": [{"id": "piston_velocity_m_s", "unit": "km/h", "definition": ""}]},
            "Unités différentes",
        ),
    ],
)
def test_incompatible_runs_are_refused(variant: dict[str, Any], reason: str) -> None:
    check = check_comparable(run_data(2000), run_data(4000, **variant))
    assert not check.ok
    assert check.reasons[0].startswith(reason)
    with pytest.raises(IncompatibleComparison):
        comparison_report(run_data(2000), run_data(4000, **variant))


def test_incomplete_or_identical_runs_are_refused() -> None:
    a = run_data(2000)
    failed = RunData(a.run_id[:-1] + "f", "workspace", a.manifest, a.series, state="failed")
    empty = RunData(a.run_id[:-1] + "e", "workspace", a.manifest, {}, state="completed")
    nan = dict(a.series, piston_velocity_m_s=np.full(721, np.nan))
    broken = RunData(a.run_id[:-1] + "b", "workspace", a.manifest, nan, state="completed")
    for other in (a, failed, empty, broken):
        assert not check_comparable(a, other).ok


def test_replay_and_several_changes_only_warn() -> None:
    replay = run_data(2000, run_id="run-20261204T000001Z-00000001")
    assert "rejeu" in check_comparable(run_data(2000), replay).warnings[0]
    longer = run_data(4000)
    longer.manifest["resolved_inputs_si"]["connecting_rod_length_m"] = 0.15
    assert "2 entrées changent" in check_comparable(run_data(2000), longer).warnings[0]


def test_report_carries_ids_change_units_provenance_and_replay() -> None:
    report = comparison_report(
        run_data(2000), run_data(4000), generated_at=datetime(2026, 12, 4, 9, tzinfo=UTC)
    )
    assert report["schema"] == "vtwin.comparison-report"
    assert report["generated_at_utc"] == "2026-12-04T09:00:00.000Z"
    assert report["changed_inputs"] == [
        {
            "input": "crank_speed_rpm",
            "label": "Régime",
            "unit": "tr/min",
            "a": 2000,
            "b": 4000,
            "source_a": "hypothèse 2000",
            "source_b": "hypothèse 4000",
        }
    ]
    by_id = {item["id"]: item for item in report["metrics"]}
    assert by_id["stroke"]["a"] == pytest.approx(86, rel=1e-9)
    assert by_id["max_piston_speed"]["delta_percent"] == pytest.approx(100, rel=1e-9)
    assert by_id["revolution_period"]["b"] == pytest.approx(15, rel=1e-9)
    markdown = report_markdown(report)
    assert "| Régime (tr/min) | 2\u202f000 | 4\u202f000 |" in markdown
    assert f"vtwin replay {report['runs']['b']['run_id']}" in markdown


def vtwin(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-m", "vtwin", *args], capture_output=True, text=True, check=False
    )


def test_cli_lists_compares_by_short_id_and_writes_reports(tmp_path: Path) -> None:
    data = str(tmp_path / "data")
    ids = []
    for name in ("kinematics-ref-2000rpm.json", "kinematics-var-4000rpm.json"):
        result = vtwin("run", str(EXAMPLES / name), "--data-dir", data)
        assert result.returncode == 0, result.stderr
        ids.append(json.loads(result.stdout)["run"]["run_id"])

    listed = json.loads(vtwin("list", "--data-dir", data).stdout)
    assert [run["run_id"] for run in listed["runs"]] == sorted(ids, reverse=True)

    markdown = tmp_path / "report.md"
    result = vtwin(
        "compare", ids[0][-8:], ids[1][-8:], "--data-dir", data, "--output", str(markdown)
    )
    assert result.returncode == 0, result.stdout
    assert json.loads(result.stdout)["report"]["changed_inputs"][0]["b"] == 4000
    assert "## Reproduire" in markdown.read_text(encoding="utf-8")

    export = tmp_path / "a.json"
    vtwin("export", ids[0][-8:], "--data-dir", data, "--output", str(export))
    as_json = tmp_path / "report.json"
    result = vtwin("compare", str(export), ids[1], "--data-dir", data, "--output", str(as_json))
    assert result.returncode == 0, result.stdout
    assert json.loads(as_json.read_text(encoding="utf-8"))["runs"]["a"]["origin"] == "import"

    refused = vtwin("compare", ids[0], ids[0], "--data-dir", data)
    assert refused.returncode == 2
    assert json.loads(refused.stdout)["error"]["code"] == "incompatible_comparison"
    assert vtwin("show", "zzzzzzzz", "--data-dir", data).returncode == 3
