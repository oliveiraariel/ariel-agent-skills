#!/usr/bin/env python3
"""Locate and invoke the real Adaptive AI Orchestrator CLI.

The bridge never handles Gateway credentials directly. They remain in the
inherited process environment supplied by OpenClaw or the trusted host.
"""

from __future__ import annotations

import hashlib
import json
import os
from collections import deque
import queue
import shutil
import subprocess
import sys
import threading
from pathlib import Path
from uuid import uuid4

# Keep direct script execution and the repository's spec-based tests on the
# same import path without requiring installation as a Python package.
_SCRIPT_DIR = str(Path(__file__).resolve().parent)
if _SCRIPT_DIR not in sys.path:
    sys.path.insert(0, _SCRIPT_DIR)
from terminal_observer import ObserverRegistration, register_terminal_observer


RECURSION_GUARD = (
    "This task is already executing under Adaptive AI Orchestrator control. "
    "Do not invoke adaptive-orchestrator-bridge or recursively start another "
    "Adaptive orchestration run. Execute only the delegated objective."
)
MULTI_AGENT_FLAG = "--multi-agent"
SINGLE_UNIT_FLAG = "--single-unit"
DURABLE_SINGLE_WORKER_FLAG = "--durable-single-worker"
RUNTIME_MODULES = ("adaptive_orchestrator", "jsonschema", "websockets", "cryptography")
DURABLE_ADMISSION_NOT_MATERIALIZED = 125
ORCHESTRATION_ID_ALREADY_ADMITTED = 124
DETERMINISTIC_PRE_ADMISSION_ERROR_TYPES = frozenset({"ExecutionProfileError"})


class _StreamingCompleted:
    def __init__(self, returncode: int, stderr: str) -> None:
        self.returncode = returncode
        self.stderr = stderr


def _run_adaptive_process(
    command: list[str], environment: dict[str, str]
) -> _StreamingCompleted:
    """Run Adaptive with live forwarding and bounded diagnostic retention."""
    child = subprocess.Popen(
        command, env=environment, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        text=True, bufsize=1,
    )
    events: queue.Queue[tuple[str, str]] = queue.Queue()
    stderr_tail: deque[str] = deque(maxlen=64)

    def drain(stream_name: str, stream) -> None:
        try:
            for line in iter(stream.readline, ""):
                events.put((stream_name, line))
        finally:
            stream.close()

    readers = [
        threading.Thread(target=drain, args=("stdout", child.stdout), daemon=True),
        threading.Thread(target=drain, args=("stderr", child.stderr), daemon=True),
    ]
    for reader in readers:
        reader.start()
    while child.poll() is None or any(reader.is_alive() for reader in readers) or not events.empty():
        try:
            stream_name, line = events.get(timeout=0.05)
        except queue.Empty:
            continue
        output = sys.stdout if stream_name == "stdout" else sys.stderr
        print(line, end="", file=output, flush=True)
        if stream_name == "stderr":
            stderr_tail.append(line[-16384:])
    for reader in readers:
        reader.join()
    return _StreamingCompleted(child.returncode, "".join(stderr_tail))


def _is_deterministic_pre_admission_failure(completed: object) -> bool:
    """Classify Adaptive's structured error, never infer from exit status alone."""
    raw = getattr(completed, "stderr", "") or ""
    for line in reversed(str(raw).splitlines()):
        try:
            payload = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(payload, dict):
            return payload.get("error_type") in DETERMINISTIC_PRE_ADMISSION_ERROR_TYPES
    return False


def _register_terminal_observer_safely(
    *,
    command: list[str],
    project_root: str | Path,
    orchestration_id: str,
    environment: dict[str, str],
) -> ObserverRegistration:
    """Register without allowing notification plumbing to abort Adaptive."""
    try:
        return register_terminal_observer(
            command=command,
            project_root=project_root,
            orchestration_id=orchestration_id,
            environment=environment,
        )
    except Exception as exc:  # noqa: BLE001 - observer failure is non-fatal
        error = f"{type(exc).__name__}: {exc}"
        print(
            "BRIDGE_TERMINAL_OBSERVER_FAILURE "
            + json.dumps(
                {"orchestration_id": orchestration_id, "status": "FAILED", "error": error},
                sort_keys=True,
            ),
            file=sys.stderr,
            flush=True,
        )
        return ObserverRegistration(
            schema_version=1,
            orchestration_id=orchestration_id,
            project_root=str(project_root),
            session_key=environment.get("OPENCLAW_SESSION_KEY"),
            conversation_ref=environment.get("OPENCLAW_CONVERSATION_REF"),
            declaration_key=f"adaptive-terminal:{orchestration_id}",
            status="FAILED",
            error=error,
        )


def _runtime_preflight(command: list[str], environment: dict[str, str]) -> dict[str, object]:
    """Validate the exact interpreter/environment before starting Adaptive."""
    if not command or not Path(command[0]).is_file():
        return {"ok": False, "error": "resolved executable is not a file"}
    probe = (
        "import importlib.util, json, site, sys\n"
        f"modules = {RUNTIME_MODULES!r}\n"
        "found = {name: (spec.origin if (spec := importlib.util.find_spec(name)) else None) for name in modules}\n"
        "print(json.dumps({'executable': sys.executable, 'prefix': sys.prefix, "
        "'base_prefix': sys.base_prefix, 'site_packages': site.getsitepackages(), 'found': found}))\n"
    )
    try:
        result = subprocess.run([command[0], "-c", probe], check=False, capture_output=True, text=True, env=environment)
    except OSError as exc:
        return {"ok": False, "error": f"could not start runtime probe: {exc}"}
    if result.returncode != 0:
        return {"ok": False, "error": "runtime probe failed"}
    try:
        details = json.loads(result.stdout)
    except json.JSONDecodeError:
        return {"ok": False, "error": "runtime probe returned invalid diagnostics"}
    missing = [name for name, origin in details.get("found", {}).items() if origin is None]
    details["ok"] = not missing
    details["missing"] = missing
    return details


def _resolved_code_root(
    *,
    command: list[str],
    environment: dict[str, str],
    preflight: dict[str, object],
) -> str | None:
    found = preflight.get("found")
    if isinstance(found, dict):
        module_path = found.get("adaptive_orchestrator")
        if isinstance(module_path, str) and module_path:
            path = Path(module_path).expanduser().resolve()
            # .../<repo>/src/adaptive_orchestrator/__init__.py -> <repo>
            if len(path.parents) >= 3:
                return str(path.parents[2])

    pythonpath = environment.get("PYTHONPATH")
    if pythonpath:
        first = pythonpath.split(os.pathsep)[0].strip()
        if first:
            return str(Path(first).expanduser().resolve().parent)

    if command:
        executable = Path(command[0]).expanduser().resolve()
        # .../<repo>/.venv/bin/python -> <repo>
        if executable.parent.name == "bin" and executable.parent.parent.name == ".venv":
            return str(executable.parent.parent.parent)

    return None


def _print_preflight_failure(details: dict[str, object]) -> int:
    missing = ", ".join(str(item) for item in details.get("missing", []))
    print(
        "BRIDGE_RUNTIME_PREFLIGHT_FAILED: "
        f"missing dependency: {missing or details.get('error', 'unknown runtime error')}; "
        f"python={details.get('executable', '<unavailable>')}; "
        f"prefix={details.get('prefix', '<unavailable>')}",
        file=sys.stderr,
    )
    return 126


def _python_module_command(root: Path) -> list[str] | None:
    python = root / ".venv" / "bin" / "python"
    if python.is_file():
        return [str(python), "-m", "adaptive_orchestrator"]
    return None

def _resolve_explicit_root(root: Path) -> tuple[list[str], dict[str, str]]:
    source = root / "src" / "adaptive_orchestrator"
    if not source.is_dir():
        raise RuntimeError(f"Explicit Adaptive root has no src/adaptive_orchestrator: {root}")
    interpreter = os.environ.get("ADAPTIVE_ORCHESTRATOR_PYTHON")
    if interpreter:
        candidate = Path(os.path.abspath(os.path.expanduser(interpreter)))
    else:
        candidate = root / ".venv" / "bin" / "python"
    if not candidate.is_file() or not os.access(candidate, os.X_OK):
        raise RuntimeError(
            "Explicit Adaptive root is not executable: set "
            "ADAPTIVE_ORCHESTRATOR_PYTHON to an authorized Python interpreter."
        )
    env = os.environ.copy()
    if env.get("ADAPTIVE_LOCAL_GATEWAY") == "1":
        env.pop("ADAPTIVE_EXECUTION_PROFILE_SELECTION_FILE", None)
        env["PATH"] = os.pathsep.join(dict.fromkeys(env.get("PATH", os.defpath).split(os.pathsep)))
    env["PYTHONPATH"] = str(root / "src") + (os.pathsep + env["PYTHONPATH"] if env.get("PYTHONPATH") else "")
    return [str(candidate), "-m", "adaptive_orchestrator"], env


def resolve_command() -> list[str]:
    explicit_root = os.environ.get("ADAPTIVE_ORCHESTRATOR_ROOT")
    if explicit_root:
        command, _ = _resolve_explicit_root(Path(explicit_root).expanduser().resolve())
        return command

    # Common development layout: both repositories are siblings under one Git
    # working directory. This avoids hard-coding a username or localized home path.
    skill_file = Path(__file__).resolve()
    sibling_root = skill_file.parents[3] / "adaptive-ai-orchestrator"
    command = _python_module_command(sibling_root)
    if command is not None:
        return command

    installed = shutil.which("adaptive-orchestrator")
    if installed:
        return [installed]

    raise RuntimeError(
        "Adaptive AI Orchestrator executable not found. Set "
        "ADAPTIVE_ORCHESTRATOR_ROOT to the repository containing .venv, "
        "or install the adaptive-orchestrator console script in PATH."
    )


def _project_root_from_arguments(arguments: list[str]) -> Path | None:
    """Return an explicit project root without guessing from cwd."""
    for index, argument in enumerate(arguments):
        if argument == "--project-root":
            if index + 1 >= len(arguments):
                return None
            value = arguments[index + 1].strip()
            return Path(value).expanduser().resolve() if value else None
        if argument.startswith("--project-root="):
            value = argument.split("=", 1)[1].strip()
            return Path(value).expanduser().resolve() if value else None
    return None


def _argument_value(arguments: list[str], name: str) -> str | None:
    for index, argument in enumerate(arguments):
        if argument == name:
            if index + 1 >= len(arguments):
                return None
            value = arguments[index + 1].strip()
            return value or None
        if argument.startswith(name + "="):
            value = argument.split("=", 1)[1].strip()
            return value or None
    return None


def _has_nonempty_option(arguments: list[str], name: str) -> bool:
    """Recognize a repeatable CLI option without changing its ordering."""
    for index, argument in enumerate(arguments):
        if argument == name:
            if index + 1 < len(arguments) and arguments[index + 1].strip():
                return True
        elif argument.startswith(name + "=") and argument.split("=", 1)[1].strip():
            return True
    return False


def _extract_option(arguments: list[str], name: str) -> tuple[list[str], str | None]:
    """Remove one Bridge-owned option before forwarding to Adaptive."""
    remaining: list[str] = []
    value: str | None = None
    index = 0
    while index < len(arguments):
        argument = arguments[index]
        if argument == name:
            if index + 1 >= len(arguments) or not arguments[index + 1].strip():
                raise ValueError(f"{name} requires a non-empty value")
            value = arguments[index + 1].strip()
            index += 2
            continue
        if argument.startswith(name + "="):
            candidate = argument.split("=", 1)[1].strip()
            if not candidate:
                raise ValueError(f"{name} requires a non-empty value")
            value = candidate
            index += 1
            continue
        remaining.append(argument)
        index += 1
    return remaining, value


def _checkpoint_path(project_root: Path, orchestration_id: str) -> Path:
    digest = hashlib.sha256(orchestration_id.encode("utf-8")).hexdigest()
    return project_root / ".adaptive" / "orchestrations" / f"{digest}.json"


def _successor_orchestration_id(arguments: list[str]) -> str | None:
    """Derive the id used by Adaptive's idempotent continue-project command."""
    predecessor = _argument_value(arguments, "--predecessor-orchestration-id")
    clarification = _argument_value(arguments, "--clarification")
    if not predecessor or not clarification:
        return None
    normalized = " ".join(clarification.split())
    return hashlib.sha256(
        f"successor-v1\x1f{predecessor}\x1f{normalized}".encode()
    ).hexdigest()[:32]


def _project_status(
    *,
    command: list[str],
    environment: dict[str, str],
    project_root: Path,
    orchestration_id: str,
) -> tuple[dict[str, object] | None, str | None]:
    try:
        completed = subprocess.run(
            [
                *command,
                "project-status",
                "--orchestration-id",
                orchestration_id,
                "--project-root",
                str(project_root),
            ],
            check=False,
            capture_output=True,
            text=True,
            env=environment,
        )
    except OSError as exc:
        return None, f"project-status launch failed: {type(exc).__name__}"
    if completed.returncode != 0:
        return None, f"project-status exited {completed.returncode}"
    try:
        payload = json.loads(completed.stdout)
    except json.JSONDecodeError:
        return None, "project-status returned invalid JSON"
    if not isinstance(payload, dict) or payload.get("orchestration_id") != orchestration_id:
        return None, "project-status identity mismatch"
    return payload, None


def _watch_durable_admission(
    *,
    checkpoint_path: Path,
    stop_event: threading.Event,
    emit,
) -> None:
    while not stop_event.wait(0.1):
        if checkpoint_path.is_file():
            emit()
            return


def _emit_admission_event(
    *,
    event: str,
    admission_id: str,
    attempt: int,
    adaptive_command: str,
    returncode: int | None = None,
    checkpoint_created: bool | None = None,
    durable_admission_verified: bool | None = None,
    error: str | None = None,
    orchestration_id: str | None = None,
    checkpoint_ref: str | None = None,
) -> None:
    payload: dict[str, object] = {
        "event": event,
        # Kept for compatibility with existing log consumers. It is a Bridge
        # invocation correlation id, not proof of durable project admission.
        "admission_id": admission_id,
        "bridge_invocation_id": admission_id,
        "attempt": attempt,
        "adaptive_command": adaptive_command,
    }
    if orchestration_id:
        payload["orchestration_id"] = orchestration_id
    if checkpoint_ref:
        payload["checkpoint_ref"] = checkpoint_ref
    if returncode is not None:
        payload["returncode"] = returncode
    if checkpoint_created is not None:
        payload["checkpoint_created"] = checkpoint_created
    if durable_admission_verified is not None:
        payload["durable_admission_verified"] = durable_admission_verified
    if error:
        # Error text can include an OS path but must never include the inherited
        # environment or command-line payload, where credentials could exist.
        payload["error"] = error
    print(
        "BRIDGE_ADMISSION " + json.dumps(payload, sort_keys=True),
        file=sys.stderr,
        flush=True,
    )


def _emit_final_event(
    *,
    bridge_invocation_id: str,
    adaptive_command: str,
    returncode: int,
    orchestration_id: str | None,
    project_status: dict[str, object] | None,
    status_error: str | None = None,
    terminal_observer: ObserverRegistration | None = None,
) -> None:
    payload: dict[str, object] = {
        "bridge_invocation_id": bridge_invocation_id,
        "adaptive_command": adaptive_command,
        "returncode": returncode,
    }
    if orchestration_id:
        payload["orchestration_id"] = orchestration_id
    if project_status is not None:
        payload["authoritative_project_state"] = True
        for key in (
            "status",
            "terminal",
            "desired_state",
            "lifecycle_phase",
            "work_unit_count",
            "completed_work_unit_ids",
            "blocked_work_unit_ids",
            "recovery_required_work_unit_ids",
            "unfinished_work_unit_ids",
            "active_execution_count",
            "pending_replan",
            "replan_count",
        ):
            if key in project_status:
                payload[key] = project_status[key]
    else:
        payload["authoritative_project_state"] = False
    if status_error:
        payload["status_error"] = status_error
    if terminal_observer is not None:
        payload["terminal_observer"] = {
            "status": terminal_observer.status,
            "job_id": terminal_observer.job_id,
            "declaration_key": terminal_observer.declaration_key,
            "association_path": str(
                Path(terminal_observer.project_root)
                / ".adaptive"
                / "openclaw-terminal-observers"
                / f"{terminal_observer.orchestration_id}.json"
            ),
            "error": terminal_observer.error,
        }
    print(
        "BRIDGE_FINAL " + json.dumps(payload, ensure_ascii=False, sort_keys=True),
        file=sys.stderr,
        flush=True,
    )


def _run_adaptive_with_admission_retry(
    *,
    command: list[str],
    adaptive_command: str,
    guarded_arguments: list[str],
    environment: dict[str, str],
) -> int:
    """Run Adaptive with exact project identity and pre-admission-only retry.

    For normal project orchestration the Bridge allocates the orchestration id
    before launching Adaptive. That id names the exact durable checkpoint and
    remains the only project identity used for admission, reconciliation and
    final reporting.
    """
    bridge_invocation_id = uuid4().hex
    project_root = _project_root_from_arguments(guarded_arguments)
    plan_only = "--plan-only" in guarded_arguments
    requires_durable_checkpoint = (
        adaptive_command == "orchestrate"
        and project_root is not None
        and not plan_only
    )

    orchestration_id = _argument_value(guarded_arguments, "--orchestration-id")
    if adaptive_command == "continue-project" and orchestration_id is None:
        orchestration_id = _successor_orchestration_id(guarded_arguments)
    if requires_durable_checkpoint and orchestration_id is None:
        orchestration_id = uuid4().hex
        guarded_arguments = [
            *guarded_arguments,
            "--orchestration-id",
            orchestration_id,
        ]

    checkpoint_path = (
        _checkpoint_path(project_root, orchestration_id)
        if requires_durable_checkpoint
        and project_root is not None
        and orchestration_id is not None
        else None
    )
    terminal_observer: ObserverRegistration | None = None
    if (
        adaptive_command in {"resume-project", "continue-project"}
        and project_root is not None
        and orchestration_id is not None
    ):
        terminal_observer = _register_terminal_observer_safely(
            command=command,
            project_root=project_root,
            orchestration_id=orchestration_id,
            environment=environment,
        )
    if checkpoint_path is not None and checkpoint_path.exists():
        _emit_admission_event(
            event="existing-durable-orchestration",
            admission_id=bridge_invocation_id,
            attempt=0,
            adaptive_command=adaptive_command,
            checkpoint_created=False,
            durable_admission_verified=True,
            orchestration_id=orchestration_id,
            checkpoint_ref=checkpoint_path.name,
            error=(
                "Fresh orchestrate will not reuse an admitted orchestration id; "
                "use project-status/resume-project."
            ),
        )
        status, status_error = _project_status(
            command=command,
            environment=environment,
            project_root=project_root,
            orchestration_id=orchestration_id,
        )
        if orchestration_id is not None and project_root is not None:
            terminal_observer = _register_terminal_observer_safely(
                command=command,
                project_root=project_root,
                orchestration_id=orchestration_id,
                environment=environment,
            )
        _emit_final_event(
            bridge_invocation_id=bridge_invocation_id,
            adaptive_command=adaptive_command,
            returncode=ORCHESTRATION_ID_ALREADY_ADMITTED,
            orchestration_id=orchestration_id,
            project_status=status,
            status_error=status_error,
            terminal_observer=terminal_observer,
        )
        return ORCHESTRATION_ID_ALREADY_ADMITTED

    max_attempts = 2 if adaptive_command == "orchestrate" else 1

    for attempt in range(1, max_attempts + 1):
        checkpoint_existed_before = bool(
            checkpoint_path is not None and checkpoint_path.exists()
        )
        _emit_admission_event(
            event="invocation-start",
            admission_id=bridge_invocation_id,
            attempt=attempt,
            adaptive_command=adaptive_command,
            durable_admission_verified=False if requires_durable_checkpoint else None,
            orchestration_id=orchestration_id,
            checkpoint_ref=(checkpoint_path.name if checkpoint_path is not None else None),
        )

        stop_event = threading.Event()
        admission_emitted = threading.Event()

        def emit_materialized() -> None:
            nonlocal terminal_observer
            if admission_emitted.is_set():
                return
            admission_emitted.set()
            _emit_admission_event(
                event="durable-admission-materialized",
                admission_id=bridge_invocation_id,
                attempt=attempt,
                adaptive_command=adaptive_command,
                checkpoint_created=True,
                durable_admission_verified=True,
                orchestration_id=orchestration_id,
                checkpoint_ref=(
                    checkpoint_path.name if checkpoint_path is not None else None
                ),
            )
            if project_root is not None and orchestration_id is not None:
                terminal_observer = _register_terminal_observer_safely(
                    command=command,
                    project_root=project_root,
                    orchestration_id=orchestration_id,
                    environment=environment,
                )

        watcher = None
        if checkpoint_path is not None:
            watcher = threading.Thread(
                target=_watch_durable_admission,
                kwargs={
                    "checkpoint_path": checkpoint_path,
                    "stop_event": stop_event,
                    "emit": emit_materialized,
                },
                name=f"adaptive-admission-{orchestration_id}",
                daemon=True,
            )
            watcher.start()

        try:
            completed = _run_adaptive_process(
                [*command, adaptive_command, *guarded_arguments], environment
            )
        except OSError as exc:
            stop_event.set()
            if watcher is not None:
                watcher.join(timeout=1.0)
            _emit_admission_event(
                event="launch-error",
                admission_id=bridge_invocation_id,
                attempt=attempt,
                adaptive_command=adaptive_command,
                checkpoint_created=False,
                durable_admission_verified=False if requires_durable_checkpoint else None,
                orchestration_id=orchestration_id,
                checkpoint_ref=(
                    checkpoint_path.name if checkpoint_path is not None else None
                ),
                error=str(exc),
            )
            if attempt < max_attempts:
                continue
            _emit_final_event(
                bridge_invocation_id=bridge_invocation_id,
                adaptive_command=adaptive_command,
                returncode=127,
                orchestration_id=orchestration_id,
                project_status=None,
                status_error="Adaptive child process could not be launched.",
                terminal_observer=terminal_observer,
            )
            return 127
        finally:
            stop_event.set()

        if watcher is not None:
            watcher.join(timeout=1.0)

        checkpoint_created = bool(
            checkpoint_path is not None
            and checkpoint_path.exists()
            and not checkpoint_existed_before
        )
        if checkpoint_created and not admission_emitted.is_set():
            emit_materialized()

        durable_admission_verified = (
            checkpoint_created if requires_durable_checkpoint else None
        )
        _emit_admission_event(
            event=(
                "exit-with-durable-admission"
                if durable_admission_verified is True
                else "exit-without-durable-admission"
                if requires_durable_checkpoint
                else "exit"
            ),
            admission_id=bridge_invocation_id,
            attempt=attempt,
            adaptive_command=adaptive_command,
            returncode=completed.returncode,
            checkpoint_created=checkpoint_created,
            durable_admission_verified=durable_admission_verified,
            orchestration_id=orchestration_id,
            checkpoint_ref=(checkpoint_path.name if checkpoint_path is not None else None),
        )

        project_status = None
        status_error = None
        if (
            checkpoint_path is not None
            and checkpoint_path.exists()
            and project_root is not None
            and orchestration_id is not None
        ):
            project_status, status_error = _project_status(
                command=command,
                environment=environment,
                project_root=project_root,
                orchestration_id=orchestration_id,
            )

        if requires_durable_checkpoint and not checkpoint_created:
            if attempt < max_attempts and not _is_deterministic_pre_admission_failure(completed):
                _emit_admission_event(
                    event="retrying-pre-admission-failure",
                    admission_id=bridge_invocation_id,
                    attempt=attempt,
                    adaptive_command=adaptive_command,
                    returncode=completed.returncode,
                    checkpoint_created=False,
                    durable_admission_verified=False,
                    orchestration_id=orchestration_id,
                    checkpoint_ref=(
                        checkpoint_path.name if checkpoint_path is not None else None
                    ),
                )
                continue
            if completed.returncode == 0:
                _emit_admission_event(
                    event="durable-admission-not-materialized",
                    admission_id=bridge_invocation_id,
                    attempt=attempt,
                    adaptive_command=adaptive_command,
                    returncode=DURABLE_ADMISSION_NOT_MATERIALIZED,
                    checkpoint_created=False,
                    durable_admission_verified=False,
                    orchestration_id=orchestration_id,
                    checkpoint_ref=(
                        checkpoint_path.name if checkpoint_path is not None else None
                    ),
                    error=(
                        "Adaptive exited successfully but created no durable "
                        "project checkpoint."
                    ),
                )
                _emit_final_event(
                    bridge_invocation_id=bridge_invocation_id,
                    adaptive_command=adaptive_command,
                    returncode=DURABLE_ADMISSION_NOT_MATERIALIZED,
                    orchestration_id=orchestration_id,
                    project_status=None,
                    status_error="Durable project admission did not materialize.",
                    terminal_observer=terminal_observer,
                )
                return DURABLE_ADMISSION_NOT_MATERIALIZED
            _emit_final_event(
                bridge_invocation_id=bridge_invocation_id,
                adaptive_command=adaptive_command,
                returncode=completed.returncode,
                orchestration_id=orchestration_id,
                project_status=None,
                status_error="Adaptive exited before durable project admission.",
                terminal_observer=terminal_observer,
            )
            return completed.returncode

        _emit_final_event(
            bridge_invocation_id=bridge_invocation_id,
            adaptive_command=adaptive_command,
            returncode=completed.returncode,
            orchestration_id=orchestration_id,
            project_status=project_status,
            status_error=status_error,
            terminal_observer=terminal_observer,
        )

        if completed.returncode == 0:
            return 0

        # Once the exact project checkpoint exists, never retry automatically:
        # the same orchestration may already have durable work that must be
        # reconciled/resumed.
        if checkpoint_created:
            return completed.returncode

        # Adaptive emits a structured error type for authoritative
        # pre-admission configuration errors. Retrying the same immutable
        # inputs cannot change that result and could create duplicate effects.
        deterministic_pre_admission_failure = _is_deterministic_pre_admission_failure(completed)
        safe_pre_admission_failure = (
            adaptive_command == "orchestrate"
            and project_root is not None
            and not checkpoint_created
            and not deterministic_pre_admission_failure
        )
        if safe_pre_admission_failure and attempt < max_attempts:
            _emit_admission_event(
                event="retrying-pre-admission-failure",
                admission_id=bridge_invocation_id,
                attempt=attempt,
                adaptive_command=adaptive_command,
                returncode=completed.returncode,
                checkpoint_created=False,
                durable_admission_verified=False,
                orchestration_id=orchestration_id,
                checkpoint_ref=(
                    checkpoint_path.name if checkpoint_path is not None else None
                ),
            )
            continue
        return completed.returncode

    return 127


def main(argv: list[str] | None = None) -> int:
    arguments = list(sys.argv[1:] if argv is None else argv)
    diagnose = "--diagnose" in arguments
    arguments = [item for item in arguments if item != "--diagnose"]
    try:
        arguments, source_session_key = _extract_option(
            arguments, "--openclaw-session-key"
        )
        arguments, source_conversation_ref = _extract_option(
            arguments, "--openclaw-conversation-ref"
        )
    except ValueError as exc:
        print(f"BRIDGE_SOURCE_CONTEXT_INVALID: {exc}", file=sys.stderr)
        return 2
    try:
        explicit_root = os.environ.get("ADAPTIVE_ORCHESTRATOR_ROOT")
        if explicit_root:
            command, environment = _resolve_explicit_root(Path(explicit_root).expanduser().resolve())
        else:
            command = resolve_command()
            environment = os.environ.copy()
        if source_session_key:
            environment["OPENCLAW_SESSION_KEY"] = source_session_key
        if source_conversation_ref:
            environment["OPENCLAW_CONVERSATION_REF"] = source_conversation_ref
    except RuntimeError as exc:
        print(str(exc), file=sys.stderr)
        return 127

    preflight = _runtime_preflight(command, environment)
    if not preflight.get("ok"):
        return _print_preflight_failure(preflight)

    if "--check-gateway" in arguments:
        if arguments != ["--check-gateway"] or diagnose:
            print("Use --check-gateway alone.", file=sys.stderr)
            return 2
        return subprocess.run(
            [*command, "doctor", "--check-gateway"], env=environment, check=False
        ).returncode

    if diagnose:
        probe = subprocess.run(
            [
                command[0],
                "-c",
                (
                    "import adaptive_orchestrator,sys; import websockets,cryptography; "
                    "from application.worker_protocol import PROTOCOL_NAME,PROTOCOL_VERSION; "
                    "print(__import__('json').dumps({"
                    "'adaptive_version':getattr(adaptive_orchestrator,'__version__',None),"
                    "'adaptive_module_path':adaptive_orchestrator.__file__,"
                    "'python_prefix':sys.prefix,"
                    "'python_base_prefix':sys.base_prefix,"
                    "'venv_active':sys.prefix != sys.base_prefix,"
                    "'gateway_dependencies_available':True,"
                    "'worker_protocol_name':PROTOCOL_NAME,"
                    "'worker_protocol_version':PROTOCOL_VERSION"
                    "}))"
                ),
            ],
            check=False,
            capture_output=True,
            text=True,
            env=environment,
        )
        if probe.returncode != 0:
            print(probe.stderr, file=sys.stderr)
            return probe.returncode
        payload = json.loads(probe.stdout.strip())
        payload.update(
            {
                "resolved_code_root": _resolved_code_root(
                    command=command,
                    environment=environment,
                    preflight=preflight,
                ),
                "configured_python": os.environ.get("ADAPTIVE_ORCHESTRATOR_PYTHON"),
                "invoked_python": command[0],
                "runtime_preflight": preflight,
            }
        )
        print(json.dumps(payload, sort_keys=True))
        return 0

    multi_agent = MULTI_AGENT_FLAG in arguments
    single_unit = SINGLE_UNIT_FLAG in arguments
    durable_single_worker = DURABLE_SINGLE_WORKER_FLAG in arguments
    arguments = [
        argument
        for argument in arguments
        if argument
        not in {MULTI_AGENT_FLAG, SINGLE_UNIT_FLAG, DURABLE_SINGLE_WORKER_FLAG}
    ]
    if sum((multi_agent, single_unit, durable_single_worker)) > 1:
        print(
            "BRIDGE_EXECUTION_MODE_CONFLICT: choose exactly one of "
            "--multi-agent, --durable-single-worker, or --single-unit.",
            file=sys.stderr,
        )
        return 2

    explicit_commands = {
        "dispatch",
        "wait",
        "resume-project",
        "continue-project",
        "takeover-work-unit",
        "fallback-direto",
        "execution-profile",
        "agent-roles",
        "switch-execution-profile",
        "pause-project",
        "project-status",
        "supervise-projects",
    }
    explicit_command = (
        arguments[0]
        if arguments and arguments[0] in explicit_commands
        else None
    )
    if explicit_command:
        if multi_agent or single_unit or durable_single_worker:
            print(
                "BRIDGE_EXECUTION_MODE_CONFLICT: management commands must not "
                "include an execution-mode selector.",
                file=sys.stderr,
            )
            return 2
        adaptive_command = explicit_command
        arguments = arguments[1:]
    else:
        if not multi_agent and not single_unit and not durable_single_worker:
            print(
                "BRIDGE_EXECUTION_MODE_REQUIRED: choose --multi-agent for a "
                "durable project, --durable-single-worker for durable "
                "single-worker execution, or --single-unit for one bounded Work "
                "Unit. The bridge will not silently default to run.",
                file=sys.stderr,
            )
            return 2
        adaptive_command = (
            "orchestrate" if multi_agent or durable_single_worker else "run"
        )

    if durable_single_worker:
        requested_concurrency = _argument_value(arguments, "--max-concurrency")
        if requested_concurrency not in {None, "1"}:
            print(
                "BRIDGE_DURABLE_SINGLE_WORKER_CONCURRENCY_CONFLICT: "
                "--durable-single-worker requires --max-concurrency 1.",
                file=sys.stderr,
            )
            return 2
        if requested_concurrency is None:
            arguments.extend(("--max-concurrency", "1"))

    if adaptive_command in {"run", "dispatch"}:
        root = _project_root_from_arguments(arguments) or Path.cwd()
        if any((folder / ".engineering" / "manifest.json").exists()
               for folder in (root, *root.parents)):
            print("BRIDGE_ENGINEERING_SCOPE_REQUIRED: use --durable-single-worker "
                  "or --multi-agent at the governed project root.", file=sys.stderr)
            return 2

    if single_unit and not _has_nonempty_option(arguments, "--accept"):
        print(
            "BRIDGE_SINGLE_WORK_UNIT_ACCEPTANCE_REQUIRED: --single-unit "
            "requires a literal --accept criterion; use "
            "--durable-single-worker or --multi-agent when continuity is "
            "required.",
            file=sys.stderr,
        )
        return 2

    # A durable project orchestration must have an explicit, verified project
    # root. Otherwise the Adaptive CLI can use an implicit cwd while the Bridge
    # cannot derive the same checkpoint path or report authoritative status.
    # Refuse before starting Adaptive instead of silently losing observability.
    if adaptive_command in {"orchestrate", "resume-project", "continue-project"}:
        project_root = _project_root_from_arguments(arguments)
        if project_root is None:
            print(
                "BRIDGE_PROJECT_ROOT_REQUIRED: durable project execution requires an "
                "explicit --project-root <absolute-project-path> to verify "
                "durable admission and authoritative project status.",
                file=sys.stderr,
            )
            return 2
        if not project_root.is_dir():
            print(
                "BRIDGE_PROJECT_ROOT_INVALID: --project-root must identify "
                "an existing directory.",
                file=sys.stderr,
            )
            return 2

    # Every delegated OpenClaw worker can see this bridge skill too. Always add a
    # runtime constraint so a nested task cannot recursively re-enter Adaptive.
    guarded_arguments = list(arguments)
    if adaptive_command in {"run", "dispatch", "orchestrate"}:
        guarded_arguments.extend(("--constraint", RECURSION_GUARD))

    return _run_adaptive_with_admission_retry(
        command=command,
        adaptive_command=adaptive_command,
        guarded_arguments=guarded_arguments,
        environment=environment,
    )


if __name__ == "__main__":
    raise SystemExit(main())
