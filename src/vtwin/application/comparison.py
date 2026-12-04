"""Compare two kinematic runs and describe the comparison as a reproducible report (#24).

The rules mirror ``web/src/lib/results.ts`` so the dashboard and the CLI refuse and
report the same things: incomplete runs and anything that would put different
quantities on the same axes are refused; a replay, several changed inputs or
synthetic data only produce warnings.
"""

import math
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any

import numpy as np

from vtwin.domain.errors import FieldIssue, IncompatibleComparison

REPORT_SCHEMA = "vtwin.comparison-report"
REPORT_SCHEMA_VERSION = "1.0.0"
VALIDATION_STATUS = (
    "Résultat simulé par un modèle cinématique fermé (sans efforts, frottement ni usure). "
    "Reproductibilité numérique vérifiée par rejeu ; aucune validation expérimentale."
)
REQUIRED_SERIES = ("time_s", "crank_angle_rad", "piston_displacement_m", "piston_velocity_m_s")


@dataclass(frozen=True)
class InputSpec:
    label: str
    unit: str
    scale: float
    digits: int
    provenance: str | None = None


INPUTS: dict[str, InputSpec] = {
    "bore_m": InputSpec("Alésage", "mm", 1e3, 1, "geometry.bore"),
    "stroke_m": InputSpec("Course", "mm", 1e3, 1, "geometry.stroke"),
    "connecting_rod_length_m": InputSpec(
        "Longueur de bielle", "mm", 1e3, 1, "geometry.connecting_rod_length"
    ),
    "crank_speed_rpm": InputSpec("Régime", "tr/min", 1, 0, "operating_point.crank_speed"),
    "revolutions": InputSpec("Tours simulés", "tr", 1, 0),
    "samples_per_revolution": InputSpec("Échantillons par tour", "éch./tr", 1, 0),
}


@dataclass(frozen=True)
class RunData:
    """What a comparison needs from one run, whatever its source (workspace or export)."""

    run_id: str
    origin: str
    manifest: Mapping[str, Any]
    series: Mapping[str, Any]
    state: str | None = None
    created_at_utc: str | None = None


@dataclass(frozen=True)
class Comparability:
    reasons: tuple[str, ...] = ()
    warnings: tuple[str, ...] = ()

    @property
    def ok(self) -> bool:
        return not self.reasons


@dataclass(frozen=True)
class InputChange:
    key: str
    label: str
    unit: str
    digits: int
    a: float
    b: float
    source_a: str | None
    source_b: str | None


@dataclass(frozen=True)
class Metric:
    id: str
    label: str
    unit: str
    a: float
    b: float
    delta_percent: float | None = field(init=False)

    def __post_init__(self) -> None:
        percent = None if self.a == 0 else (self.b - self.a) / self.a * 100
        object.__setattr__(self, "delta_percent", percent)


def changed_inputs(a: RunData, b: RunData) -> list[InputChange]:
    """Inputs that differ in the frozen manifests (not in what the user meant to change)."""
    left = a.manifest["resolved_inputs_si"]
    right = b.manifest["resolved_inputs_si"]
    changes = []
    for key, spec in INPUTS.items():
        if key not in left or key not in right:
            continue
        va, vb = float(left[key]), float(right[key])
        if abs(va - vb) <= 1e-12 * abs(va):
            continue
        provenance_a = a.manifest["case"].get("provenance") or {}
        provenance_b = b.manifest["case"].get("provenance") or {}
        changes.append(
            InputChange(
                key=key,
                label=spec.label,
                unit=spec.unit,
                digits=spec.digits,
                # Rounded so a value resolved through SI (3999.9999999999995 rpm) reads 4000.
                a=round(va * spec.scale, 6),
                b=round(vb * spec.scale, 6),
                source_a=provenance_a.get(spec.provenance) if spec.provenance else None,
                source_b=provenance_b.get(spec.provenance) if spec.provenance else None,
            )
        )
    return changes


def _incomplete(run: RunData, role: str) -> list[str]:
    reasons = []
    if run.state is not None and run.state != "completed":
        reasons.append(f"Le run {role} n'est pas terminé ({run.state}).")
    lengths = set()
    for name in REQUIRED_SERIES:
        values = run.series.get(name)
        if values is None or len(values) == 0:
            reasons.append(f"Le run {role} n'a pas de série {name}.")
            continue
        if not np.all(np.isfinite(np.asarray(values, dtype=np.float64))):
            reasons.append(f"La série {name} du run {role} contient des valeurs non finies.")
        lengths.add(len(values))
    if len(lengths) > 1:
        reasons.append(f"Les séries du run {role} n'ont pas toutes la même longueur.")
    return reasons


def check_comparable(a: RunData, b: RunData) -> Comparability:
    reasons = [*_incomplete(a, "A"), *_incomplete(b, "B")]
    if a.run_id == b.run_id:
        reasons.append("Le même run est sélectionné en A et en B.")
    model_a, model_b = a.manifest["model"], b.manifest["model"]
    if model_a["id"] != model_b["id"]:
        reasons.append(f"Modèles différents : {model_a['id']} et {model_b['id']}.")
    elif model_a["version"] != model_b["version"]:
        reasons.append(
            f"Versions de modèle différentes : {model_a['version']} et {model_b['version']}."
        )
    units_a = {item["id"]: item["unit"] for item in a.manifest.get("observables", [])}
    for item in b.manifest.get("observables", []):
        unit = units_a.get(item["id"])
        if unit is not None and unit != item["unit"]:
            reasons.append(f"Unités différentes pour {item['id']} : {unit} et {item['unit']}.")
    warnings = []
    if not reasons:
        changes = changed_inputs(a, b)
        if not changes:
            warnings.append("Aucune entrée ne change : c'est un rejeu, pas une variante.")
        elif len(changes) > 1:
            warnings.append(
                f"{len(changes)} entrées changent : l'effet observé ne peut pas être attribué "
                "à une seule."
            )
        if a.manifest["case"].get("synthetic") or b.manifest["case"].get("synthetic"):
            warnings.append("Cas synthétique : les entrées contiennent des hypothèses de démo.")
    return Comparability(tuple(reasons), tuple(warnings))


def metrics(a: RunData, b: RunData) -> list[Metric]:
    def values(run: RunData) -> tuple[float, float, float]:
        displacement = np.asarray(run.series["piston_displacement_m"], dtype=np.float64)
        velocity = np.asarray(run.series["piston_velocity_m_s"], dtype=np.float64)
        rpm = float(run.manifest["resolved_inputs_si"]["crank_speed_rpm"])
        return float(displacement.max() * 1e3), float(np.abs(velocity).max()), 60 / rpm * 1e3

    sa, sb = values(a), values(b)
    return [
        Metric("stroke", "Course", "mm", sa[0], sb[0]),
        Metric("max_piston_speed", "Vitesse maximale du piston", "m/s", sa[1], sb[1]),
        Metric("revolution_period", "Durée d'un tour", "ms", sa[2], sb[2]),
    ]


def _run_entry(run: RunData) -> dict[str, Any]:
    case = run.manifest["case"]
    return {
        "run_id": run.run_id,
        "origin": run.origin,
        "case": {
            "case_id": case["case_id"],
            "title": case.get("title", ""),
            "synthetic": case.get("synthetic", False),
            "sha256": case.get("sha256", ""),
            "provenance": dict(case.get("provenance") or {}),
        },
        "created_at_utc": run.manifest.get("created_at_utc") or run.created_at_utc,
        "model": dict(run.manifest["model"]),
        "resolved_inputs_si": dict(run.manifest["resolved_inputs_si"]),
        "numerical_policy": run.manifest.get("numerical_policy"),
        "software": run.manifest.get("software"),
        "replay_command": f"vtwin replay {run.run_id}",
    }


def comparison_report(
    a: RunData, b: RunData, generated_at: datetime | None = None
) -> dict[str, Any]:
    """The same document as the dashboard's « Données .json » export."""
    check = check_comparable(a, b)
    if not check.ok:
        raise IncompatibleComparison(
            "Comparaison refusée.",
            details=[FieldIssue("comparison", reason) for reason in check.reasons],
        )
    when = (generated_at or datetime.now(UTC)).astimezone(UTC)
    return {
        "schema": REPORT_SCHEMA,
        "schema_version": REPORT_SCHEMA_VERSION,
        "generated_at_utc": when.isoformat(timespec="milliseconds").replace("+00:00", "Z"),
        "runs": {"a": _run_entry(a), "b": _run_entry(b)},
        "changed_inputs": [
            {
                "input": change.key,
                "label": change.label,
                "unit": change.unit,
                "a": change.a,
                "b": change.b,
                "source_a": change.source_a,
                "source_b": change.source_b,
            }
            for change in changed_inputs(a, b)
        ],
        "metrics": [
            {
                "id": item.id,
                "label": item.label,
                "unit": item.unit,
                "a": item.a,
                "b": item.b,
                "delta": item.b - item.a,
                "delta_percent": item.delta_percent,
            }
            for item in metrics(a, b)
        ],
        "observables": list(a.manifest.get("observables", [])),
        "warnings": list(check.warnings),
        "validation_status": VALIDATION_STATUS,
        "reproduction": [
            f"vtwin replay {a.run_id}",
            f"vtwin replay {b.run_id}",
            "Rejeu attendu dans la tolérance relative du manifeste (replay.relative_tolerance).",
        ],
    }


def format_fr(value: float, digits: int = 2) -> str:
    """French number format: narrow no-break space for thousands, comma for decimals."""
    if not math.isfinite(value):
        return "—"
    text = f"{value:,.{digits}f}"
    return text.replace(",", "\u202f").replace(".", ",")


def report_markdown(report: Mapping[str, Any]) -> str:
    """Readable version of the report, identical in structure to the dashboard's « Rapport .md »."""
    a, b = report["runs"]["a"], report["runs"]["b"]

    def integer_or_one(value: float) -> str:
        return format_fr(value, 0 if float(value).is_integer() else 1)

    lines: list[str] = [
        f"# Comparaison {a['case']['case_id']} / {b['case']['case_id']}",
        "",
        f"Généré le {report['generated_at_utc']} · schéma "
        f"{report['schema']}@{report['schema_version']}",
        "",
        "| | Run A | Run B |",
        "| :--- | :--- | :--- |",
        f"| Run | `{a['run_id']}` ({a['origin']}) | `{b['run_id']}` ({b['origin']}) |",
        f"| Cas | {a['case']['case_id']} | {b['case']['case_id']} |",
        f"| Modèle | {a['model']['id']}@{a['model']['version']} | "
        f"{b['model']['id']}@{b['model']['version']} |",
        f"| SHA-256 du cas | `{a['case']['sha256'][:12]}` | `{b['case']['sha256'][:12]}` |",
        "",
        "## Entrées modifiées",
        "",
    ]
    changes: Sequence[Mapping[str, Any]] = report["changed_inputs"]
    if changes:
        lines += [
            "| Entrée | A | B | Source A | Source B |",
            "| :--- | ---: | ---: | :--- | :--- |",
        ]
        lines += [
            f"| {item['label']} ({item['unit']}) | {integer_or_one(item['a'])} | "
            f"{integer_or_one(item['b'])} | {item['source_a'] or '—'} | {item['source_b'] or '—'} |"
            for item in changes
        ]
    else:
        lines.append("Aucune.")
    lines += [
        "",
        "## Résultats",
        "",
        "| Grandeur | A | B | Écart |",
        "| :--- | ---: | ---: | ---: |",
    ]
    for item in report["metrics"]:
        percent = item["delta_percent"]
        delta = (
            "—" if percent is None else f"{'+' if percent >= 0 else ''}{format_fr(percent, 1)} %"
        )
        lines.append(
            f"| {item['label']} ({item['unit']}) | {format_fr(item['a'])} | "
            f"{format_fr(item['b'])} | {delta} |"
        )
    lines += ["", "## Statut", "", report["validation_status"]]
    lines += [f"- {warning}" for warning in report["warnings"]]
    lines += ["", "## Reproduire", "", "```sh", *report["reproduction"][:2], "```", ""]
    return "\n".join(lines)
