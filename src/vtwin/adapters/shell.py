"""Interactive V-Twin shell: ``vtwin`` without a command.

Each command runs in its own ``python -m vtwin`` process, exactly as if it had been
typed in a terminal, so the workspace lock, exit codes and logs behave the same. The
shell only adds a readable rendering of the JSON results and background jobs:

- ``/new <command>`` starts a command in the background (``/new serve``);
- Ctrl+C during a command asks: stop it, send it to the background, or keep waiting;
- ``/back`` lists background jobs, ``/back <n>`` brings one back, ``/stop <n>`` ends it.

Job output stays in memory only: the ``serve`` launch URL carries the session token
and must not be written to disk.
"""

import contextlib
import json
import os
import re
import shlex
import subprocess
import sys
import threading
import time
from collections import deque
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, TextIO

from vtwin import __version__

# ----------------------------------------------------------------------------- style


class Style:
    """ANSI colours, disabled when NO_COLOR is set or the output is not a terminal."""

    def __init__(self, enabled: bool) -> None:
        self.enabled = enabled

    def _wrap(self, code: str, text: object) -> str:
        return f"\033[{code}m{text}\033[0m" if self.enabled else str(text)

    def bold(self, text: object) -> str:
        return self._wrap("1", text)

    def dim(self, text: object) -> str:
        return self._wrap("2", text)

    def red(self, text: object) -> str:
        return self._wrap("31", text)

    def green(self, text: object) -> str:
        return self._wrap("32", text)

    def yellow(self, text: object) -> str:
        return self._wrap("33", text)

    def cyan(self, text: object) -> str:
        return self._wrap("36", text)

    def prompt(self, text: str) -> str:
        # \001 and \002 tell readline that escape codes take no width.
        return f"\001\033[1;36m\002{text}\001\033[0m\002" if self.enabled else text


def _enable_windows_ansi() -> None:
    if os.name != "nt":
        return
    try:
        import ctypes

        kernel32 = ctypes.windll.kernel32  # type: ignore[attr-defined]
        handle = kernel32.GetStdHandle(-11)
        mode = ctypes.c_uint32()
        if kernel32.GetConsoleMode(handle, ctypes.byref(mode)):
            kernel32.SetConsoleMode(handle, mode.value | 0x0004)
    except (AttributeError, OSError):
        pass


ANSI = re.compile(r"\x1b\[[0-9;]*m")


def visible_len(text: str) -> int:
    return len(ANSI.sub("", text))


def table(rows: Sequence[Sequence[str]], header: Sequence[str], style: Style) -> list[str]:
    widths = [
        max(visible_len(str(row[index])) for row in [header, *rows]) for index in range(len(header))
    ]

    def line(cells: Sequence[str]) -> str:
        return "  ".join(
            str(cell) + " " * (width - visible_len(str(cell)))
            for cell, width in zip(cells, widths, strict=True)
        ).rstrip()

    return [style.dim(line(header)), *(line(row) for row in rows)]


def fr(value: float | None, digits: int = 2) -> str:
    if value is None:
        return "—"
    return f"{value:,.{digits}f}".replace(",", "\u202f").replace(".", ",")


# ----------------------------------------------------------------------------- commands

VTWIN_COMMANDS: dict[str, str] = {
    "run": "run <cas.json>            Calculer un cas (ex. examples/cases/…-2000rpm.json)",
    "list": "list [--limit N]          Lister les derniers runs",
    "show": "show <run>                Afficher l'état et les entrées figées d'un run",
    "compare": "compare <A> <B> [--output rapport.md|.json]   Comparer deux runs",
    "replay": "replay <run>              Recalculer un run et vérifier le même résultat",
    "resume": "resume <run>              Reprendre un run interrompu",
    "export": "export <run> --output f.json   Écrire un run dans un seul fichier",
    "serve": "serve                     Lancer l'API locale et le dashboard (bloquant)",
    "backup": "backup create|restore <archive>   Sauvegarder ou restaurer les runs",
    "check-numerics": "check-numerics            Vérifier le solveur numérique",
}
DATA_DIR_COMMANDS = {"run", "list", "show", "compare", "replay", "resume", "export", "serve"}
SHELL_COMMANDS: dict[str, str] = {
    "/new": "/new <commande>           Lancer une commande en arrière-plan (ex. /new serve)",
    "/back": "/back [n]                 Lister les tâches de fond, ou revenir sur la tâche n",
    "/stop": "/stop <n>                 Arrêter la tâche n",
    "/workspace": "/workspace [dossier]      Afficher ou changer l'espace de travail",
    "/clear": "/clear                    Effacer l'écran",
    "/help": "/help [commande]          Aide générale, ou détaillée pour une commande",
    "/exit": "/exit                     Quitter (aussi exit, quit ou Ctrl+D)",
}
SHORT_ID = re.compile(r"run-\d{8}T\d{6}Z-([0-9a-f]{8})")
READY = re.compile(r"V-Twin is ready: (\S+)")


@dataclass
class Job:
    id: int
    argv: list[str]
    process: "subprocess.Popen[str]"
    started: float = field(default_factory=time.monotonic)
    stdout: list[str] = field(default_factory=list)
    stderr: deque[str] = field(default_factory=lambda: deque(maxlen=400))
    attached: bool = False
    noticed: bool = False
    url: str | None = None
    ended: float | None = None
    threads: list[threading.Thread] = field(default_factory=list)

    @property
    def name(self) -> str:
        return " ".join(self.argv)

    @property
    def running(self) -> bool:
        return self.process.poll() is None

    def elapsed(self) -> str:
        seconds = (self.ended or time.monotonic()) - self.started
        if seconds < 60:
            return f"{seconds:.1f} s"
        minutes, rest = divmod(int(seconds), 60)
        return f"{minutes} min {rest:02d} s"


class Shell:
    def __init__(
        self,
        data_dir: str | None = None,
        *,
        out: Callable[[str], None] = print,
        style: Style | None = None,
        python: Sequence[str] = (sys.executable, "-m", "vtwin"),
    ) -> None:
        self.data_dir = data_dir
        self.out = out
        self.style = style or Style(sys.stdout.isatty() and not os.getenv("NO_COLOR"))
        self.python = list(python)
        self.jobs: dict[int, Job] = {}
        self.next_id = 1
        self.print_lock = threading.Lock()

    # ------------------------------------------------------------------ helpers
    def say(self, text: str = "") -> None:
        with self.print_lock:
            self.out(text)

    def ask(self, question: str) -> str:
        """Ask outside readline: its prompt handling mangles colour codes mid-command."""
        with self.print_lock:
            sys.stdout.write(question)
            sys.stdout.flush()
        line = sys.stdin.readline()
        if not line:
            raise EOFError
        return line

    def workspace(self) -> Path:
        if self.data_dir:
            return Path(self.data_dir).expanduser().resolve()
        from vtwin.bootstrap import default_data_dir

        return default_data_dir()

    def known_runs(self) -> list[str]:
        try:
            return sorted(
                path.name
                for path in (self.workspace() / "runs").iterdir()
                if SHORT_ID.fullmatch(path.name)
            )
        except OSError:
            return []

    def banner(self) -> None:
        s = self.style
        self.say()
        self.say(f"  {s.bold('V-Twin')} {s.dim(__version__)} · shell interactif")
        self.say(f"  {s.dim('Espace de travail :')} {self.workspace()}")
        self.say(
            f"  {s.dim('Tapez')} help {s.dim('pour les commandes,')} /exit "
            f"{s.dim('pour quitter. Ctrl+C pendant une commande : arrêter ou arrière-plan.')}"
        )
        self.say()

    def prompt(self) -> str:
        running = sum(job.running for job in self.jobs.values())
        jobs = f"[{running}] " if running else ""
        return self.style.prompt(f"vtwin {jobs}\u203a ")

    # ------------------------------------------------------------------ dispatch
    def handle(self, line: str) -> bool:
        """Run one input line; False means the shell should exit."""
        try:
            words = shlex.split(line, posix=os.name != "nt")
        except ValueError as error:
            self.say(self.style.red(f"Ligne illisible : {error}."))
            return True
        if words and words[0] == "vtwin":
            words = words[1:]
        if not words:
            return True
        head, rest = words[0], words[1:]
        if head in {"exit", "quit", "/exit", "/quit", "/q"}:
            return not self.confirm_exit()
        if head in {"help", "/help", "?"}:
            self.help(rest)
        elif head == "/new":
            self.new(rest)
        elif head == "/back":
            self.back(rest)
        elif head == "/stop":
            self.stop(rest)
        elif head == "/workspace":
            self.set_workspace(rest)
        elif head == "/clear":
            with self.print_lock:
                sys.stdout.write("\033[2J\033[H")
                sys.stdout.flush()
        elif head.startswith("/"):
            self.say(self.style.red(f"Commande inconnue : {head}. Tapez /help."))
        elif head in VTWIN_COMMANDS:
            self.foreground(self.start(words))
        else:
            hint = self.suggest(head)
            self.say(self.style.red(f"Commande inconnue : {head}.") + hint)
        return True

    def suggest(self, word: str) -> str:
        import difflib

        close = difflib.get_close_matches(word, [*VTWIN_COMMANDS, *SHELL_COMMANDS], n=1)
        return f" Vouliez-vous dire {self.style.bold(close[0])} ?" if close else " Tapez help."

    # ------------------------------------------------------------------ jobs
    def command_line(self, words: Sequence[str]) -> list[str]:
        argv = list(words)
        globals_: list[str] = []
        if "--log-format" not in argv:
            globals_ += ["--log-format", "text"]
        if self.data_dir and argv[0] in DATA_DIR_COMMANDS and "--data-dir" not in argv:
            argv += ["--data-dir", str(self.workspace())]
        return [*self.python, *globals_, *argv]

    def start(self, words: Sequence[str]) -> Job:
        options: dict[str, Any] = {}
        if os.name == "nt":
            options["creationflags"] = subprocess.CREATE_NEW_PROCESS_GROUP  # type: ignore[attr-defined]
        else:
            # Ctrl+C reaches the shell only; the shell decides what happens to the job.
            options["start_new_session"] = True
        process = subprocess.Popen(
            self.command_line(words),
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            errors="replace",
            bufsize=1,
            env={**os.environ, "PYTHONUNBUFFERED": "1", "PYTHONIOENCODING": "utf-8"},
            **options,
        )
        job = Job(0, list(words), process)
        assert process.stdout is not None and process.stderr is not None
        for stream, sink in ((process.stdout, self._on_stdout), (process.stderr, self._on_stderr)):
            thread = threading.Thread(target=self._pump, args=(job, stream, sink), daemon=True)
            thread.start()
            job.threads.append(thread)
        return job

    def register(self, job: Job) -> None:
        """Number a job and list it in /back: only background jobs are tracked."""
        job.id = self.next_id
        self.next_id += 1
        self.jobs[job.id] = job

    def _pump(self, job: Job, stream: TextIO, sink: Callable[[Job, str], None]) -> None:
        with stream:
            for raw in stream:
                sink(job, raw.rstrip("\n"))

    def _on_stdout(self, job: Job, line: str) -> None:
        job.stdout.append(line)

    def _on_stderr(self, job: Job, line: str) -> None:
        job.stderr.append(line)
        ready = READY.search(line)
        if ready:
            job.url = ready.group(1)
        # The CLI echoes its error on stderr; the rendered result already shows it.
        if job.attached and not line.startswith(f"vtwin {job.argv[0]}: "):
            self.say(self.format_log(line))

    def format_log(self, line: str) -> str:
        s = self.style
        ready = READY.search(line)
        if ready:
            return f"{s.green('●')} {s.bold('Dashboard prêt :')} {s.cyan(ready.group(1))}"
        if line.startswith("Run API clients"):
            return s.dim(f"  {line}")
        if "ERROR" in line or "CRITICAL" in line:
            return s.red(f"  {line}")
        if "WARNING" in line:
            return s.yellow(f"  {line}")
        return s.dim(f"  {line}")

    def foreground(self, job: Job) -> None:
        """Wait for a job while showing its logs; Ctrl+C offers stop, background or wait."""
        s = self.style
        if job.argv[0] == "serve":
            self.say(s.dim("  Serveur en cours. Ctrl+C puis b pour le garder en arrière-plan."))
        job.attached = True
        try:
            while job.running:
                try:
                    job.process.wait(timeout=0.2)
                except subprocess.TimeoutExpired:
                    continue
                except KeyboardInterrupt:
                    if self.interrupt(job) == "background":
                        return
        finally:
            job.attached = False
        for thread in job.threads:
            thread.join(timeout=2)
        job.ended = job.ended or time.monotonic()
        job.noticed = True
        self.render(job)

    def interrupt(self, job: Job) -> str:
        s = self.style
        with self.print_lock:
            sys.stdout.write("\n")
        job.attached = False
        try:
            answer = self.ask(
                f"  {s.yellow('⏸')} {s.bold(job.name)} : "
                f"[{s.bold('a')}] arrêter · [{s.bold('b')}] arrière-plan · "
                f"[{s.bold('c')}] continuer ? "
            )
        except (KeyboardInterrupt, EOFError):
            answer = "a"
        choice = answer.strip().lower()[:1]
        if choice == "b":
            self.register(job)
            self.say(
                f"  {s.cyan(f'[{job.id}]')} {job.name} continue en arrière-plan. "
                + s.dim(f"/back {job.id} pour y revenir, /stop {job.id} pour l'arrêter.")
            )
            return "background"
        if choice == "c":
            job.attached = True
            return "continue"
        self.terminate(job)
        return "stopped"

    def terminate(self, job: Job) -> None:
        if not job.running:
            return
        job.process.terminate()
        try:
            job.process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            job.process.kill()
            job.process.wait()
        job.ended = time.monotonic()

    def new(self, words: Sequence[str]) -> None:
        s = self.style
        if not words:
            self.say(f"Usage : {s.bold('/new <commande>')}, par exemple {s.bold('/new serve')}.")
            self.say(s.dim("Une commande déjà lancée passe en arrière-plan avec Ctrl+C puis b."))
            return
        words = list(words[1:] if words[0] == "vtwin" else words)
        if words[0] not in VTWIN_COMMANDS:
            self.say(s.red(f"Commande inconnue : {words[0]}.") + self.suggest(words[0]))
            return
        job = self.start(words)
        self.register(job)
        self.say(
            f"{s.cyan(f'[{job.id}]')} {job.name} lancé en arrière-plan. "
            f"{s.dim(f'/back {job.id} pour le suivre.')}"
        )
        if words[0] == "serve":
            deadline = time.monotonic() + 15
            while job.running and job.url is None and time.monotonic() < deadline:
                time.sleep(0.05)
            if job.url:
                self.say(f"{s.green('●')} {s.bold('Dashboard prêt :')} {s.cyan(job.url)}")
            elif not job.running:
                self.notify()

    def back(self, words: Sequence[str]) -> None:
        s = self.style
        if not words:
            if not self.jobs:
                self.say(s.dim("Aucune tâche. Lancez-en une avec /new <commande>."))
                return
            rows = []
            for job in self.jobs.values():
                code = job.process.poll()
                state = (
                    s.cyan("en cours")
                    if code is None
                    else s.green("terminé")
                    if code == 0
                    else s.yellow("arrêté")
                    if code < 0
                    else s.red(f"échec ({code})")
                )
                rows.append([f"[{job.id}]", state, job.elapsed(), job.name])
            for line in table(rows, ["Tâche", "État", "Durée", "Commande"], s):
                self.say(f"  {line}")
            return
        found = self.find_job(words[0])
        if found is None:
            return
        job = found
        for line in list(job.stderr)[-30:]:
            self.say(self.format_log(line))
        if job.running:
            self.foreground(job)
        else:
            job.noticed = True
            self.render(job)

    def stop(self, words: Sequence[str]) -> None:
        if not words:
            self.say(f"Usage : {self.style.bold('/stop <n>')}. /back liste les tâches.")
            return
        job = self.find_job(words[0])
        if job is None:
            return
        if not job.running:
            self.say(self.style.dim(f"[{job.id}] est déjà terminé."))
            return
        self.terminate(job)
        job.noticed = True
        self.say(f"{self.style.yellow('■')} [{job.id}] {job.name} arrêté.")

    def find_job(self, word: str) -> Job | None:
        try:
            job = self.jobs.get(int(word.strip("[]%")))
        except ValueError:
            job = None
        if job is None:
            self.say(self.style.red(f"Pas de tâche {word}. /back liste les tâches."))
        return job

    def notify(self) -> None:
        """Announce background jobs that finished since the last prompt."""
        s = self.style
        for job in self.jobs.values():
            if job.noticed or job.running:
                continue
            job.noticed = True
            job.ended = job.ended or time.monotonic()
            code = job.process.returncode
            mark = s.green("✓") if code == 0 else s.yellow("■") if code < 0 else s.red("✗")
            self.say(
                f"{mark} {s.cyan(f'[{job.id}]')} {job.name} terminé "
                f"(code {code}, {job.elapsed()}). " + s.dim(f"/back {job.id} pour le résultat.")
            )

    def confirm_exit(self) -> bool:
        running = [job for job in self.jobs.values() if job.running]
        if running:
            names = ", ".join(f"[{job.id}] {job.argv[0]}" for job in running)
            try:
                answer = self.ask(
                    f"{self.style.yellow('!')} Tâches en cours : {names}. "
                    "Les arrêter et quitter ? [o/N] "
                )
            except (KeyboardInterrupt, EOFError):
                answer = "o"
            if answer.strip().lower()[:1] not in {"o", "y"}:
                return False
            for job in running:
                self.terminate(job)
        return True

    def set_workspace(self, words: Sequence[str]) -> None:
        if words:
            self.data_dir = words[0]
        self.say(f"{self.style.dim('Espace de travail :')} {self.workspace()}")
        if words and any(job.running and job.argv[0] == "serve" for job in self.jobs.values()):
            self.say(self.style.dim("  Le serve déjà lancé garde son propre espace de travail."))

    def help(self, words: Sequence[str]) -> None:
        s = self.style
        if words and words[0] in VTWIN_COMMANDS:
            result = subprocess.run(
                [*self.python, words[0], "--help"], capture_output=True, text=True, check=False
            )
            self.say(result.stdout.rstrip())
            return
        self.say(s.bold("Commandes V-Twin"))
        for text in VTWIN_COMMANDS.values():
            self.say(f"  {text}")
        self.say()
        self.say(s.bold("Commandes du shell"))
        for text in SHELL_COMMANDS.values():
            self.say(f"  {text}")
        self.say()
        self.say(
            s.dim(
                "<run> accepte l'identifiant complet ou ses 8 derniers caractères ; compare "
                "accepte aussi un fichier d'export .json. help <commande> pour les options."
            )
        )

    # ------------------------------------------------------------------ rendering
    def render(self, job: Job) -> None:
        text = "\n".join(job.stdout).strip()
        code = job.process.returncode
        try:
            data = json.loads(text) if text else None
        except ValueError:
            data = None
        if not isinstance(data, dict):
            if text:
                self.say(text)
            if code is not None and code > 0 and not text:
                tail = [line for line in job.stderr if line.strip()][-5:]
                for line in tail:
                    self.say(self.style.red(f"  {line}"))
            self.say(self.status_line(job))
            return
        renderer = getattr(self, f"render_{job.argv[0].replace('-', '_')}", None)
        if data.get("ok") is False and "error" in data:
            self.render_error(data["error"], job)
        elif renderer is not None:
            renderer(data)
        else:
            self.say(json.dumps(data, indent=2, ensure_ascii=False))
        if code not in (0, None) and data.get("ok") is not False:
            self.say(self.status_line(job))

    def status_line(self, job: Job) -> str:
        code = job.process.returncode
        if code == 0:
            return self.style.dim(f"  terminé en {job.elapsed()}")
        if code is not None and code < 0:
            return self.style.yellow(f"  arrêté après {job.elapsed()}")
        return self.style.red(f"  code de sortie {code}")

    def render_error(self, error: Mapping[str, Any], job: Job | None = None) -> None:
        s = self.style
        self.say(f"{s.red('✗')} {s.bold(error.get('code', 'error'))} : {error.get('message', '')}")
        for issue in error.get("details", []):
            self.say(
                f"  {s.yellow('·')} {s.bold(issue.get('path', ''))} : {issue.get('message', '')}"
            )
        code = error.get("code")
        if code == "workspace_busy":
            serving = [j for j in self.jobs.values() if j.running and j.argv[0] == "serve"]
            hint = (
                f"serve [{serving[0].id}] occupe cet espace : /stop {serving[0].id}, "
                "ou /workspace <autre dossier>."
                if serving
                else "Un autre processus utilise cet espace de travail."
            )
            self.say(s.dim(f"  {hint}"))
        elif code == "run_not_found":
            self.say(s.dim("  list affiche les runs disponibles."))

    def _run_summary(self, run: Mapping[str, Any]) -> str:
        s = self.style
        kpis = run.get("kpis") or {}
        engine = kpis.get("engine_wall_s")
        parts = [
            run.get("case_id", ""),
            f"{run.get('progress', {}).get('total_samples', 0)} échantillons",
        ]
        if engine is not None:
            parts.append(f"moteur {fr(engine * 1e3)} ms")
        return s.dim(" · ".join(parts))

    def render_run(self, data: Mapping[str, Any]) -> None:
        s = self.style
        run = data["run"]
        state = run.get("state")
        mark = s.green("✓ Run terminé") if state == "completed" else s.yellow(f"● Run {state}")
        self.say(f"{mark}  {s.bold(run['run_id'])}")
        self.say(f"  {self._run_summary(run)}")
        self.say(f"  {s.dim('Dossier :')} {data.get('directory', '')}")
        short = run["run_id"][-8:]
        self.say(s.dim(f"  Suite : show {short} · replay {short} · compare {short} <autre run>"))

    render_resume = render_run

    def render_list(self, data: Mapping[str, Any]) -> None:
        s = self.style
        runs = data.get("runs", [])
        if not runs:
            self.say(
                s.dim(
                    f"Aucun run dans {data.get('workspace')}. "
                    "Essayez : run examples/cases/kinematics-ref-2000rpm.json"
                )
            )
            return
        colours = {"completed": s.green, "failed": s.red, "interrupted": s.yellow}
        rows = []
        for run in runs:
            state = run.get("state", "")
            kpis = run.get("kpis") or {}
            engine = kpis.get("engine_wall_s")
            rows.append(
                [
                    s.bold(run["run_id"][-8:]),
                    run.get("case_id", ""),
                    colours.get(state, s.cyan)(state),
                    str(run.get("progress", {}).get("total_samples", "")),
                    "—" if engine is None else f"{fr(engine * 1e3)} ms",
                    run.get("created_at_utc", "").replace("T", " ").replace("Z", ""),
                ]
            )
        for line in table(rows, ["Run", "Cas", "État", "Échant.", "Moteur", "Créé (UTC)"], s):
            self.say(f"  {line}")
        self.say(s.dim(f"  {len(runs)} run(s) · {data.get('workspace')}"))

    def render_show(self, data: Mapping[str, Any]) -> None:
        s = self.style
        status, manifest = data["status"], data["manifest"]
        case = manifest["case"]
        self.say(f"{s.bold(status['run_id'])}  {s.dim(status.get('state', ''))}")
        self.say(f"  {s.dim('Cas :')} {case['case_id']} — {case.get('title', '')}")
        model = manifest["model"]
        self.say(f"  {s.dim('Modèle :')} {model['id']}@{model['version']}")
        self.say(f"  {s.dim('Créé :')} {status.get('created_at_utc', '')}")
        self.say(f"  {s.dim('Synthétique :')} {'oui' if case.get('synthetic') else 'non'}")
        self.say(s.bold("  Entrées (SI)"))
        provenance = case.get("provenance") or {}
        sources = {
            "bore_m": "geometry.bore",
            "stroke_m": "geometry.stroke",
            "connecting_rod_length_m": "geometry.connecting_rod_length",
            "crank_speed_rpm": "operating_point.crank_speed",
        }
        rows = []
        for key, value in manifest.get("resolved_inputs_si", {}).items():
            source = provenance.get(sources.get(key, ""), "")
            rows.append([key, f"{value:g}", s.dim(source)])
        for line in table(rows, ["Entrée", "Valeur", "Source"], s):
            self.say(f"    {line}")
        if status.get("error"):
            self.render_error(status["error"])

    def render_replay(self, data: Mapping[str, Any]) -> None:
        s = self.style
        if data.get("within_tolerance"):
            detail = "identique bit à bit" if data.get("identical") else "dans la tolérance"
            self.say(
                f"{s.green('✓ Rejeu conforme')} ({detail}) · {data.get('samples')} échantillons"
            )
        else:
            self.say(
                f"{s.red('✗ Rejeu différent')} au-delà de la tolérance "
                f"{data.get('relative_tolerance')}"
            )
        self.say(
            s.dim(f"  {data.get('run_id')} · tolérance relative {data.get('relative_tolerance')}")
        )

    def render_export(self, data: Mapping[str, Any]) -> None:
        s = self.style
        self.say(f"{s.green('✓ Export écrit')} {data.get('output')}")
        self.say(
            s.dim("  Importable dans le dashboard (« Importer un export CLI ») ou dans compare.")
        )

    def render_compare(self, data: Mapping[str, Any]) -> None:
        s = self.style
        report = data["report"]
        a, b = report["runs"]["a"], report["runs"]["b"]
        self.say(f"{s.bold('Comparaison')} {a['case']['case_id']} / {b['case']['case_id']}")
        rows = [
            ["Run", s.bold(a["run_id"]), s.bold(b["run_id"])],
            ["Origine", a["origin"], b["origin"]],
            [
                "Modèle",
                f"{a['model']['id']}@{a['model']['version']}",
                f"{b['model']['id']}@{b['model']['version']}",
            ],
        ]
        for line in table(rows, ["", "A", "B"], s):
            self.say(f"  {line}")
        changes = report["changed_inputs"]
        self.say(s.bold("  Entrées modifiées"))
        if not changes:
            self.say(s.dim("    aucune"))
        for item in changes:
            digits = 0 if float(item["a"]).is_integer() and float(item["b"]).is_integer() else 1
            self.say(
                f"    {item['label']} : {fr(item['a'], digits)} → "
                f"{s.bold(fr(item['b'], digits))} {item['unit']}"
                f"  {s.dim(item['source_b'] or '')}"
            )
        self.say(s.bold("  Résultats"))
        rows = []
        for item in report["metrics"]:
            percent = item["delta_percent"]
            if percent is None:
                delta = "—"
            elif abs(percent) < 0.05:
                delta = s.dim("=")
            else:
                delta = (s.green if percent > 0 else s.yellow)(
                    f"{'+' if percent > 0 else ''}{fr(percent, 1)} %"
                )
            rows.append([f"{item['label']} ({item['unit']})", fr(item["a"]), fr(item["b"]), delta])
        for line in table(rows, ["Grandeur", "A", "B", "Écart"], s):
            self.say(f"    {line}")
        for warning in report["warnings"]:
            self.say(f"  {s.yellow('!')} {warning}")
        self.say(s.dim(f"  {report['validation_status']}"))
        if data.get("output"):
            self.say(f"{s.green('✓ Rapport écrit')} {data['output']}")
        else:
            self.say(s.dim("  Ajoutez --output rapport.md (ou .json) pour écrire le rapport."))

    def render_backup(self, data: Mapping[str, Any]) -> None:
        s = self.style
        self.say(s.green("✓ Sauvegarde") if data.get("ok") else s.red("✗ Sauvegarde"))
        for key, value in data.items():
            if key != "ok":
                self.say(f"  {s.dim(key + ' :')} {value}")

    def render_check_numerics(self, data: Mapping[str, Any]) -> None:
        s = self.style
        mark = (
            s.green("✓ Solveur conforme") if data.get("passed") else s.red("✗ Solveur non conforme")
        )
        self.say(
            f"{mark}  {s.dim('erreur max')} {data.get('max_absolute_error')} "
            f"{s.dim('≤ tolérance')} {data.get('acceptance_tolerance')}"
        )


# ----------------------------------------------------------------------------- loop


def _install_readline(shell: Shell) -> None:
    try:
        import readline
    except ImportError:  # Windows without pyreadline: plain input() still works.
        return
    from vtwin.bootstrap import default_data_dir

    history = default_data_dir().parent / ".vtwin_history"
    with contextlib.suppress(OSError):
        readline.read_history_file(history)
    readline.set_history_length(1000)
    import atexit

    def save() -> None:
        with contextlib.suppress(OSError):
            readline.write_history_file(history)

    atexit.register(save)

    def complete(text: str, state: int) -> str | None:
        buffer = readline.get_line_buffer()
        words = buffer.split()
        first = not words or (len(words) == 1 and not buffer.endswith(" "))
        if first:
            options = [*VTWIN_COMMANDS, *SHELL_COMMANDS, "help", "exit"]
        else:
            command = words[0]
            options = []
            if command in {"show", "replay", "resume", "export", "compare"}:
                options += [run_id[-8:] for run_id in shell.known_runs()]
            if command in {"run", "compare", "/workspace", "backup"} or "--output" in words:
                options += _paths(text)
            if command in VTWIN_COMMANDS and text.startswith("-"):
                options += ["--output", "--data-dir", "--limit", "--port", "--no-web"]
        matches = [option for option in options if option.startswith(text)]
        return matches[state] if state < len(matches) else None

    readline.set_completer_delims(" \t\n")
    readline.set_completer(complete)
    binding = "bind ^I rl_complete" if "libedit" in (readline.__doc__ or "") else "tab: complete"
    readline.parse_and_bind(binding)


def _paths(text: str) -> list[str]:
    base = Path(text).expanduser()
    folder = base if text.endswith(("/", os.sep)) else base.parent
    prefix = "" if text.endswith(("/", os.sep)) else base.name
    try:
        entries = sorted(folder.iterdir()) if str(folder) else sorted(Path().iterdir())
    except OSError:
        return []
    head = text[: len(text) - len(prefix)]
    return [
        head + entry.name + ("/" if entry.is_dir() else "")
        for entry in entries
        if entry.name.startswith(prefix) and not entry.name.startswith(".")
    ]


def run_shell(data_dir: str | None = None) -> int:
    _enable_windows_ansi()
    shell = Shell(data_dir)
    interactive = sys.stdin.isatty()
    if interactive:
        _install_readline(shell)
        shell.banner()
    while True:
        shell.notify()
        try:
            line = input(shell.prompt() if interactive else "")
        except KeyboardInterrupt:
            shell.say()
            continue
        except EOFError:
            if interactive:
                shell.say()
            if shell.confirm_exit():
                return 0
            continue
        if not shell.handle(line):
            return 0
