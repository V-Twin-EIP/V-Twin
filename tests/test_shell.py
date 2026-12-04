"""Interactive shell: command dispatch, rendering, background jobs and their stop."""

import subprocess
import sys
import time
from pathlib import Path

from vtwin.adapters.shell import Shell, Style

CASE = Path(__file__).resolve().parents[1] / "examples" / "cases" / "kinematics-ref-2000rpm.json"


def make_shell(tmp_path: Path) -> tuple[Shell, list[str]]:
    lines: list[str] = []
    return Shell(str(tmp_path / "data"), out=lines.append, style=Style(False)), lines


def test_run_then_list_are_rendered_as_text(tmp_path: Path) -> None:
    shell, lines = make_shell(tmp_path)
    assert shell.handle(f"run {CASE}")
    assert any(line.startswith("✓ Run terminé") for line in lines)
    lines.clear()
    shell.handle("vtwin list")
    assert any("KIN-DEMO-REF" in line and "completed" in line for line in lines)
    assert shell.jobs == {}, "foreground commands are not background jobs"


def test_unknown_commands_suggest_the_closest_one(tmp_path: Path) -> None:
    shell, lines = make_shell(tmp_path)
    shell.handle("lsit")
    assert lines == ["Commande inconnue : lsit. Vouliez-vous dire list ?"]
    lines.clear()
    shell.handle("/nope")
    assert "Commande inconnue : /nope" in lines[0]


def test_background_job_is_listed_then_stopped(tmp_path: Path) -> None:
    shell, lines = make_shell(tmp_path)
    shell.handle("/new serve --no-web --port 8797")
    assert lines[0].startswith("[1] serve --no-web --port 8797 lancé en arrière-plan")
    job = shell.jobs[1]
    assert job.url is not None and job.url.startswith("http://127.0.0.1:8797/#session=")

    lines.clear()
    shell.handle(f"run {CASE}")
    assert any("workspace_busy" in line for line in lines)
    assert any("/stop 1" in line for line in lines)

    shell.handle("/stop 1")
    assert not job.running
    lines.clear()
    shell.handle("/back")
    assert any("[1]" in line and "arrêté" in line for line in lines)


def test_exit_without_jobs_and_piped_session(tmp_path: Path) -> None:
    shell, _ = make_shell(tmp_path)
    assert shell.handle("exit") is False
    started = time.monotonic()
    result = subprocess.run(
        [sys.executable, "-m", "vtwin", "shell", "--data-dir", str(tmp_path / "data")],
        input="help\nlist\n/back\nexit\n",
        capture_output=True,
        text=True,
        check=False,
        timeout=60,
    )
    assert result.returncode == 0, result.stderr
    assert "Commandes du shell" in result.stdout
    assert "Aucun run" in result.stdout
    assert time.monotonic() - started < 30
