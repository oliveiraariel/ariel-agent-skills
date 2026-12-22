import importlib.util
import json
import sys
from types import SimpleNamespace
from pathlib import Path

SCRIPT = Path(__file__).parents[1] / "scripts" / "invoke.py"
SPEC = importlib.util.spec_from_file_location("bridge_invoke", SCRIPT)
bridge = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(bridge)


def _write_project_checkpoint(project: Path, orchestration_id: str, *, terminal: bool = True) -> None:
    path = bridge._checkpoint_path(project, orchestration_id)
    path.parent.mkdir(parents=True, exist_ok=True)
    state = {
        "orchestration_id": orchestration_id,
        "desired_state": "RUNNING",
        "phase": "EXECUTION",
        "work_unit_states": {"wu": "COMPLETED" if terminal else "RUNNING"},
        "active_executions": [] if terminal else [{"work_unit_id": "wu"}],
        "pending_replan": False,
        "replan_count": 0,
        "terminal": terminal,
    }
    path.write_text(
        json.dumps(
            {
                "schema_version": 1,
                "orchestration_id": orchestration_id,
                "state": state,
            }
        ),
        encoding="utf-8",
    )


def _status_payload(orchestration_id: str, *, terminal: bool = True) -> dict:
    return {
        "ok": True,
        "mode": "project-status",
        "orchestration_id": orchestration_id,
        "status": "COMPLETED" if terminal else "RUNNING",
        "terminal": terminal,
        "desired_state": "RUNNING",
        "lifecycle_phase": "TERMINAL" if terminal else "EXECUTION",
        "work_unit_count": 1,
        "completed_work_unit_ids": ["wu"] if terminal else [],
        "blocked_work_unit_ids": [],
        "recovery_required_work_unit_ids": [],
        "unfinished_work_unit_ids": [] if terminal else ["wu"],
        "active_execution_count": 0 if terminal else 1,
        "pending_replan": False,
        "replan_count": 0,
    }


def test_runtime_preflight_passes_with_required_modules(monkeypatch):
    class Completed:
        returncode = 0
        stdout = json.dumps(
            {
                "executable": sys.executable,
                "prefix": sys.prefix,
                "base_prefix": sys.base_prefix,
                "site_packages": [],
                "found": {
                    name: f"/modules/{name}.py"
                    for name in bridge.RUNTIME_MODULES
                },
            }
        )

    monkeypatch.setattr(
        bridge.subprocess,
        "run",
        lambda *args, **kwargs: Completed(),
    )

    result = bridge._runtime_preflight(
        [sys.executable],
        {"PYTHONPATH": "/adaptive/src"},
    )

    assert result["ok"] is True
    assert set(result["found"]) == set(bridge.RUNTIME_MODULES)


def test_runtime_preflight_reports_missing_jsonschema(monkeypatch):
    class Completed:
        returncode = 0
        stdout = json.dumps({"executable": "/venv/bin/python", "prefix": "/venv", "found": {name: None if name == "jsonschema" else "/module.py" for name in bridge.RUNTIME_MODULES}})

    monkeypatch.setattr(bridge.subprocess, "run", lambda *args, **kwargs: Completed())
    result = bridge._runtime_preflight([sys.executable], {})
    assert result["ok"] is False
    assert result["missing"] == ["jsonschema"]


def test_main_does_not_start_adaptive_when_preflight_fails(monkeypatch, capsys):
    command = [sys.executable, "-m", "adaptive_orchestrator"]
    monkeypatch.setattr(bridge, "_resolve_explicit_root", lambda root: (command, {}))
    monkeypatch.setattr(bridge, "_runtime_preflight", lambda command, environment: {"ok": False, "missing": ["jsonschema"]})
    monkeypatch.setenv("ADAPTIVE_ORCHESTRATOR_ROOT", "/root")
    adaptive_run = False

    def forbidden_run(*args, **kwargs):
        nonlocal adaptive_run
        adaptive_run = True

    monkeypatch.setattr(bridge.subprocess, "run", forbidden_run)
    assert bridge.main(["--objective", "read-only"]) != 0
    assert adaptive_run is False
    assert "BRIDGE_RUNTIME_PREFLIGHT_FAILED" in capsys.readouterr().err


def test_diagnose_does_not_print_secrets(monkeypatch, capsys):
    command = [sys.executable, "-m", "adaptive_orchestrator"]
    monkeypatch.setattr(
        bridge,
        "_resolve_explicit_root",
        lambda root: (command, {"PYTHONPATH": "/tmp/src"}),
    )
    monkeypatch.setattr(
        bridge,
        "_runtime_preflight",
        lambda command, environment: {
            "ok": True,
            "found": {name: "/module.py" for name in bridge.RUNTIME_MODULES},
        },
    )

    class Completed:
        returncode = 0
        stdout = json.dumps(
            {
                "adaptive_version": "test",
                "adaptive_module_path": "/tmp/src/adaptive_orchestrator/__init__.py",
                "python_prefix": "/tmp/venv",
                "python_base_prefix": "/usr",
                "venv_active": True,
                "gateway_dependencies_available": True,
                "worker_protocol_name": "adaptive-worker-protocol",
                "worker_protocol_version": 1,
            }
        )
        stderr = ""

    monkeypatch.setattr(
        bridge.subprocess,
        "run",
        lambda *args, **kwargs: Completed(),
    )
    monkeypatch.setenv("ADAPTIVE_ORCHESTRATOR_ROOT", "/root")
    monkeypatch.setenv("OPENCLAW_GATEWAY_TOKEN", "secret-token")

    assert bridge.main(["--diagnose"]) == 0
    captured = capsys.readouterr()
    assert "secret-token" not in captured.out
    assert "secret-token" not in captured.err



def test_diagnose_resolves_code_root_without_pythonpath(monkeypatch, capsys, tmp_path):
    repo = tmp_path / "adaptive-ai-orchestrator"
    module = repo / "src" / "adaptive_orchestrator" / "__init__.py"
    module.parent.mkdir(parents=True)
    module.write_text("", encoding="utf-8")
    python = repo / ".venv" / "bin" / "python"
    python.parent.mkdir(parents=True)
    python.write_text("", encoding="utf-8")

    command = [str(python), "-m", "adaptive_orchestrator"]
    monkeypatch.setenv("ADAPTIVE_ORCHESTRATOR_ROOT", str(repo))
    monkeypatch.delenv("PYTHONPATH", raising=False)
    monkeypatch.setattr(
        bridge,
        "_resolve_explicit_root",
        lambda root: (command, {}),
    )
    monkeypatch.setattr(
        bridge,
        "_runtime_preflight",
        lambda command, environment: {
            "ok": True,
            "found": {
                name: (
                    str(module)
                    if name == "adaptive_orchestrator"
                    else f"/modules/{name}.py"
                )
                for name in bridge.RUNTIME_MODULES
            },
        },
    )

    class Completed:
        returncode = 0
        stdout = json.dumps(
            {
                "adaptive_version": "test",
                "adaptive_module_path": str(module),
                "python_prefix": str(repo / ".venv"),
                "python_base_prefix": "/usr",
                "venv_active": True,
                "gateway_dependencies_available": True,
                "worker_protocol_name": "adaptive-worker-protocol",
                "worker_protocol_version": 1,
            }
        )
        stderr = ""

    monkeypatch.setattr(bridge.subprocess, "run", lambda *args, **kwargs: Completed())

    assert bridge.main(["--diagnose"]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["resolved_code_root"] == str(repo.resolve())


def test_preflight_uses_resolved_executable_and_environment(monkeypatch):
    calls = []
    class Completed:
        returncode = 0
        stdout = json.dumps({"found": {name: "/module.py" for name in bridge.RUNTIME_MODULES}})

    def capture(args, **kwargs):
        calls.append((args, kwargs))
        return Completed()

    monkeypatch.setattr(bridge.subprocess, "run", capture)
    environment = {"PYTHONPATH": "/adaptive/src"}
    bridge._runtime_preflight([sys.executable, "-m", "adaptive_orchestrator"], environment)
    assert calls[0][0][0] == sys.executable
    assert calls[0][1]["env"] is environment


def test_adaptive_process_forwards_output_progressively_and_keeps_bounded_error_tail(
    capsys,
):
    completed = bridge._run_adaptive_process(
        [
            sys.executable,
            "-c",
            (
                "import sys; print('progress-1', flush=True); "
                "print('progress-2', flush=True); "
                "print('{\"ok\": false, \"error_type\": \"ExecutionProfileError\"}', "
                "file=sys.stderr, flush=True)"
            ),
        ],
        {},
    )
    captured = capsys.readouterr()
    assert completed.returncode == 0
    assert "progress-1\nprogress-2\n" in captured.out
    assert '"error_type": "ExecutionProfileError"' in completed.stderr
    assert bridge._is_deterministic_pre_admission_failure(completed)

def test_orchestrate_retries_once_after_proven_pre_admission_failure(
    monkeypatch, tmp_path, capsys
):
    project = tmp_path / "project"
    project.mkdir()
    monkeypatch.setattr(
        bridge,
        "_project_status",
        lambda **kwargs: (_status_payload(kwargs["orchestration_id"]), None),
    )
    calls = []

    class Completed:
        def __init__(self, returncode):
            self.returncode = returncode

    def fake_run(args, **kwargs):
        calls.append(args)
        if len(calls) == 1:
            return Completed(7)
        orchestration_id = bridge._argument_value(args, "--orchestration-id")
        assert orchestration_id is not None
        _write_project_checkpoint(project, orchestration_id)
        return Completed(0)

    monkeypatch.setattr(bridge, "_run_adaptive_process", lambda args, environment: fake_run(args))

    result = bridge._run_adaptive_with_admission_retry(
        command=[sys.executable, "-m", "adaptive_orchestrator"],
        adaptive_command="orchestrate",
        guarded_arguments=["--project-root", str(project), "--objective", "test"],
        environment={},
    )

    assert result == 0
    assert len([call for call in calls if "project-status" not in call]) == 2
    events = capsys.readouterr().err
    assert "retrying-pre-admission-failure" in events
    assert '"checkpoint_created": false' in events
    assert '"checkpoint_created": true' in events
    assert "durable-admission-materialized" in events
    assert "BRIDGE_FINAL" in events
    assert '"authoritative_project_state": true' in events


def test_orchestrate_does_not_retry_after_checkpoint_exists(
    monkeypatch, tmp_path, capsys
):
    project = tmp_path / "project"
    project.mkdir()
    monkeypatch.setattr(
        bridge,
        "_project_status",
        lambda **kwargs: (_status_payload(kwargs["orchestration_id"]), None),
    )
    calls = []

    class Completed:
        returncode = 9

    def fake_run(args, **kwargs):
        calls.append(args)
        orchestration_id = bridge._argument_value(args, "--orchestration-id")
        assert orchestration_id is not None
        _write_project_checkpoint(project, orchestration_id)
        return Completed()

    monkeypatch.setattr(bridge, "_run_adaptive_process", lambda args, environment: fake_run(args))

    result = bridge._run_adaptive_with_admission_retry(
        command=[sys.executable, "-m", "adaptive_orchestrator"],
        adaptive_command="orchestrate",
        guarded_arguments=["--project-root", str(project), "--objective", "test"],
        environment={},
    )

    assert result == 9
    assert len(calls) == 1
    events = capsys.readouterr().err
    assert '"checkpoint_created": true' in events
    assert "retrying-pre-admission-failure" not in events


def test_orchestrate_does_not_retry_deterministic_pre_admission_configuration_error(
    monkeypatch, tmp_path, capsys
):
    project = tmp_path / "project"
    project.mkdir()
    calls = []

    class Completed:
        returncode = 1
        stderr = '{"ok": false, "error_type": "ExecutionProfileError"}'

    def fake_run(args, **kwargs):
        calls.append(args)
        return Completed()

    monkeypatch.setattr(bridge, "_run_adaptive_process", lambda args, environment: fake_run(args))
    result = bridge._run_adaptive_with_admission_retry(
        command=[sys.executable, "-m", "adaptive_orchestrator"],
        adaptive_command="orchestrate",
        guarded_arguments=["--project-root", str(project), "--objective", "test"],
        environment={},
    )

    assert result == 1
    assert len(calls) == 1
    assert "retrying-pre-admission-failure" not in capsys.readouterr().err


def test_orchestrate_retries_exit_one_when_structured_error_is_transient(
    monkeypatch, tmp_path, capsys
):
    project = tmp_path / "project"
    project.mkdir()
    calls = []
    monkeypatch.setattr(
        bridge,
        "_project_status",
        lambda **kwargs: (_status_payload(kwargs["orchestration_id"]), None),
    )

    class Completed:
        def __init__(self, returncode, stderr):
            self.returncode = returncode
            self.stderr = stderr
            self.stdout = json.dumps(_status_payload("unused"))

    def fake_run(args, **kwargs):
        calls.append(args)
        if len(calls) == 1:
            return Completed(1, '{"ok": false, "error_type": "OpenClawGatewayError"}')
        orchestration_id = bridge._argument_value(args, "--orchestration-id")
        assert orchestration_id is not None
        _write_project_checkpoint(project, orchestration_id)
        result = Completed(0, "")
        result.stdout = json.dumps(_status_payload(orchestration_id))
        return result

    monkeypatch.setattr(bridge, "_run_adaptive_process", lambda args, environment: fake_run(args))
    result = bridge._run_adaptive_with_admission_retry(
        command=[sys.executable, "-m", "adaptive_orchestrator"],
        adaptive_command="orchestrate",
        guarded_arguments=["--project-root", str(project), "--objective", "test"],
        environment={},
    )

    assert result == 0
    assert len([call for call in calls if "project-status" not in call]) == 2
    assert "retrying-pre-admission-failure" in capsys.readouterr().err


def test_orchestrate_retries_once_after_child_launch_oserror(
    monkeypatch, tmp_path, capsys
):
    project = tmp_path / "project"
    project.mkdir()
    monkeypatch.setattr(
        bridge,
        "_project_status",
        lambda **kwargs: (_status_payload(kwargs["orchestration_id"]), None),
    )
    calls = 0

    class Completed:
        returncode = 0

    def fake_run(args, **kwargs):
        nonlocal calls
        calls += 1
        if calls == 1:
            raise OSError("temporary exec failure")
        orchestration_id = bridge._argument_value(args, "--orchestration-id")
        assert orchestration_id is not None
        _write_project_checkpoint(project, orchestration_id)
        return Completed()

    monkeypatch.setattr(bridge, "_run_adaptive_process", lambda args, environment: fake_run(args))

    result = bridge._run_adaptive_with_admission_retry(
        command=[sys.executable, "-m", "adaptive_orchestrator"],
        adaptive_command="orchestrate",
        guarded_arguments=["--project-root", str(project), "--objective", "test"],
        environment={},
    )

    assert result == 0
    assert calls == 2
    events = capsys.readouterr().err
    assert "launch-error" in events
    assert "temporary exec failure" in events


def test_orchestrate_zero_exit_without_checkpoint_retries_once_then_succeeds(
    monkeypatch, tmp_path, capsys
):
    project = tmp_path / "project"
    project.mkdir()
    monkeypatch.setattr(
        bridge,
        "_project_status",
        lambda **kwargs: (_status_payload(kwargs["orchestration_id"]), None),
    )
    calls = 0

    class Completed:
        returncode = 0

    def fake_run(args, **kwargs):
        nonlocal calls
        calls += 1
        if calls == 2:
            orchestration_id = bridge._argument_value(args, "--orchestration-id")
            assert orchestration_id is not None
            _write_project_checkpoint(project, orchestration_id)
        return Completed()

    monkeypatch.setattr(bridge, "_run_adaptive_process", lambda args, environment: fake_run(args))

    result = bridge._run_adaptive_with_admission_retry(
        command=[sys.executable, "-m", "adaptive_orchestrator"],
        adaptive_command="orchestrate",
        guarded_arguments=["--project-root", str(project), "--objective", "test"],
        environment={},
    )

    assert result == 0
    assert calls == 2
    events = capsys.readouterr().err
    assert "retrying-pre-admission-failure" in events
    assert "exit-with-durable-admission" in events
    assert '"durable_admission_verified": true' in events


def test_orchestrate_zero_exit_without_checkpoint_twice_returns_deterministic_error(
    monkeypatch, tmp_path, capsys
):
    project = tmp_path / "project"
    project.mkdir()
    monkeypatch.setattr(
        bridge,
        "_project_status",
        lambda **kwargs: (_status_payload(kwargs["orchestration_id"]), None),
    )
    calls = 0

    class Completed:
        returncode = 0

    def fake_run(args, **kwargs):
        nonlocal calls
        calls += 1
        return Completed()

    monkeypatch.setattr(bridge, "_run_adaptive_process", lambda args, environment: fake_run(args))

    result = bridge._run_adaptive_with_admission_retry(
        command=[sys.executable, "-m", "adaptive_orchestrator"],
        adaptive_command="orchestrate",
        guarded_arguments=["--project-root", str(project), "--objective", "test"],
        environment={},
    )

    assert result == bridge.DURABLE_ADMISSION_NOT_MATERIALIZED
    assert calls == 2
    events = capsys.readouterr().err
    assert "durable-admission-not-materialized" in events
    assert '"durable_admission_verified": false' in events


def test_plan_only_zero_exit_without_checkpoint_is_valid(monkeypatch, tmp_path):
    project = tmp_path / "project"
    project.mkdir()
    monkeypatch.setattr(
        bridge,
        "_project_status",
        lambda **kwargs: (_status_payload(kwargs["orchestration_id"]), None),
    )
    calls = 0

    class Completed:
        returncode = 0

    def fake_run(args, **kwargs):
        nonlocal calls
        calls += 1
        return Completed()

    monkeypatch.setattr(bridge, "_run_adaptive_process", lambda args, environment: fake_run(args))

    result = bridge._run_adaptive_with_admission_retry(
        command=[sys.executable, "-m", "adaptive_orchestrator"],
        adaptive_command="orchestrate",
        guarded_arguments=[
            "--project-root",
            str(project),
            "--plan-only",
            "--objective",
            "test",
        ],
        environment={},
    )

    assert result == 0
    assert calls == 1


def test_non_orchestrate_command_never_retries(monkeypatch, tmp_path):
    calls = 0

    class Completed:
        returncode = 4

    def fake_run(args, **kwargs):
        nonlocal calls
        calls += 1
        return Completed()

    monkeypatch.setattr(bridge, "_run_adaptive_process", lambda args, environment: fake_run(args))

    result = bridge._run_adaptive_with_admission_retry(
        command=[sys.executable, "-m", "adaptive_orchestrator"],
        adaptive_command="wait",
        guarded_arguments=["--project-root", str(tmp_path)],
        environment={},
    )

    assert result == 4
    assert calls == 1



def test_bridge_routes_supported_supervisor_command_without_worker_constraint(
    monkeypatch, tmp_path
):
    command = [sys.executable, "-m", "adaptive_orchestrator"]
    captured = {}

    monkeypatch.setenv("ADAPTIVE_ORCHESTRATOR_ROOT", "/root")
    monkeypatch.setattr(
        bridge,
        "_resolve_explicit_root",
        lambda root: (command, {"PYTHONPATH": "/adaptive/src"}),
    )
    monkeypatch.setattr(
        bridge,
        "_runtime_preflight",
        lambda command, environment: {
            "ok": True,
            "found": {name: "/module.py" for name in bridge.RUNTIME_MODULES},
        },
    )

    def fake_run(**kwargs):
        captured.update(kwargs)
        return 0

    monkeypatch.setattr(
        bridge,
        "_run_adaptive_with_admission_retry",
        fake_run,
    )

    assert bridge.main(
        [
            "supervise-projects",
            "--watch",
            "--orchestration-id",
            "orch-1",
            "--project-root",
            str(tmp_path),
        ]
    ) == 0

    assert captured["adaptive_command"] == "supervise-projects"
    assert captured["guarded_arguments"][:2] == ["--watch", "--orchestration-id"]
    assert "--constraint" not in captured["guarded_arguments"]
    assert bridge.RECURSION_GUARD not in captured["guarded_arguments"]


def test_bridge_routes_resume_project_as_recovery_management_command(
    monkeypatch, tmp_path
):
    command = [sys.executable, "-m", "adaptive_orchestrator"]
    captured = {}

    monkeypatch.setenv("ADAPTIVE_ORCHESTRATOR_ROOT", "/root")
    monkeypatch.setattr(
        bridge,
        "_resolve_explicit_root",
        lambda root: (command, {"PYTHONPATH": "/adaptive/src"}),
    )
    monkeypatch.setattr(
        bridge,
        "_runtime_preflight",
        lambda command, environment: {
            "ok": True,
            "found": {name: "/module.py" for name in bridge.RUNTIME_MODULES},
        },
    )

    def fake_run(**kwargs):
        captured.update(kwargs)
        return 0

    monkeypatch.setattr(
        bridge,
        "_run_adaptive_with_admission_retry",
        fake_run,
    )

    assert bridge.main(
        [
            "resume-project",
            "--orchestration-id",
            "orch-1",
            "--project-root",
            str(tmp_path),
        ]
    ) == 0

    assert captured["adaptive_command"] == "resume-project"
    assert "--constraint" not in captured["guarded_arguments"]


def test_bridge_routes_continue_project_as_management_command(monkeypatch, tmp_path):
    captured = {}
    monkeypatch.setenv("ADAPTIVE_ORCHESTRATOR_ROOT", "/root")
    monkeypatch.setattr(bridge, "_resolve_explicit_root", lambda root: ([sys.executable], {}))
    monkeypatch.setattr(bridge, "_runtime_preflight", lambda command, environment: {"ok": True, "found": {name: "/module.py" for name in bridge.RUNTIME_MODULES}})
    monkeypatch.setattr(bridge, "_run_adaptive_with_admission_retry", lambda **kwargs: captured.update(kwargs) or 0)

    assert bridge.main([
        "continue-project", "--predecessor-orchestration-id", "orch-1",
        "--clarification", "approved rule", "--project-root", str(tmp_path),
    ]) == 0
    assert captured["adaptive_command"] == "continue-project"
    assert "--constraint" not in captured["guarded_arguments"]



def test_bridge_routes_project_status_without_worker_constraint(
    monkeypatch, tmp_path
):
    command = [sys.executable, "-m", "adaptive_orchestrator"]
    captured = {}

    monkeypatch.setenv("ADAPTIVE_ORCHESTRATOR_ROOT", "/root")
    monkeypatch.setattr(
        bridge,
        "_resolve_explicit_root",
        lambda root: (command, {"PYTHONPATH": "/adaptive/src"}),
    )
    monkeypatch.setattr(
        bridge,
        "_runtime_preflight",
        lambda command, environment: {
            "ok": True,
            "found": {name: "/module.py" for name in bridge.RUNTIME_MODULES},
        },
    )

    def fake_run(**kwargs):
        captured.update(kwargs)
        return 0

    monkeypatch.setattr(
        bridge,
        "_run_adaptive_with_admission_retry",
        fake_run,
    )

    assert bridge.main(
        [
            "project-status",
            "--orchestration-id",
            "orch-1",
            "--project-root",
            str(tmp_path),
        ]
    ) == 0

    assert captured["adaptive_command"] == "project-status"
    assert "--constraint" not in captured["guarded_arguments"]


def test_bridge_final_line_carries_authoritative_terminal_state(
    monkeypatch, tmp_path, capsys
):
    project = tmp_path / "project"
    project.mkdir()

    class Completed:
        returncode = 0

    def fake_run(args, **kwargs):
        orchestration_id = bridge._argument_value(args, "--orchestration-id")
        assert orchestration_id is not None
        _write_project_checkpoint(project, orchestration_id)
        return Completed()

    monkeypatch.setattr(bridge, "_run_adaptive_process", lambda args, environment: fake_run(args))
    monkeypatch.setattr(
        bridge,
        "_project_status",
        lambda **kwargs: (_status_payload(kwargs["orchestration_id"]), None),
    )

    result = bridge._run_adaptive_with_admission_retry(
        command=[sys.executable, "-m", "adaptive_orchestrator"],
        adaptive_command="orchestrate",
        guarded_arguments=[
            "--project-root",
            str(project),
            "--objective",
            "test",
        ],
        environment={},
    )

    assert result == 0
    lines = [line for line in capsys.readouterr().err.splitlines() if line]
    assert lines[-1].startswith("BRIDGE_FINAL ")
    payload = json.loads(lines[-1].split(" ", 1)[1])
    assert payload["authoritative_project_state"] is True
    assert payload["terminal"] is True
    assert payload["status"] == "COMPLETED"
    assert payload["lifecycle_phase"] == "TERMINAL"
    assert payload["returncode"] == 0
    assert payload["orchestration_id"]


def test_durable_admission_registers_observer_for_source_session(
    monkeypatch, tmp_path, capsys
):
    project = tmp_path / "project"
    project.mkdir()
    registrations = []

    def fake_register(**kwargs):
        registrations.append(kwargs)
        return SimpleNamespace(
            status="REGISTERED",
            job_id="job-admission",
            declaration_key="adaptive-terminal:" + kwargs["orchestration_id"],
            project_root=str(kwargs["project_root"]),
            orchestration_id=kwargs["orchestration_id"],
            error=None,
        )

    class Completed:
        returncode = 0

    def fake_run(args, **kwargs):
        orchestration_id = bridge._argument_value(args, "--orchestration-id")
        assert orchestration_id is not None
        _write_project_checkpoint(project, orchestration_id)
        return Completed()

    monkeypatch.setattr(bridge, "register_terminal_observer", fake_register)
    monkeypatch.setattr(bridge, "_run_adaptive_process", lambda args, environment: fake_run(args))
    monkeypatch.setattr(
        bridge,
        "_project_status",
        lambda **kwargs: (_status_payload(kwargs["orchestration_id"]), None),
    )

    result = bridge._run_adaptive_with_admission_retry(
        command=[sys.executable, "-m", "adaptive_orchestrator"],
        adaptive_command="orchestrate",
        guarded_arguments=["--project-root", str(project), "--objective", "test"],
        environment={
            "OPENCLAW_SESSION_KEY": "agent:main:source-conversation",
            "OPENCLAW_CONVERSATION_REF": "webchat:source-conversation",
        },
    )

    assert result == 0
    assert len(registrations) == 1
    assert registrations[0]["orchestration_id"]
    assert registrations[0]["project_root"] == project
    assert registrations[0]["environment"]["OPENCLAW_SESSION_KEY"] == (
        "agent:main:source-conversation"
    )
    final_lines = [
        line for line in capsys.readouterr().err.splitlines()
        if line.startswith("BRIDGE_FINAL ")
    ]
    assert len(final_lines) == 1
    assert json.loads(final_lines[0].split(" ", 1)[1])["terminal_observer"]["status"] == (
        "REGISTERED"
    )


def test_resume_project_registers_observer_for_existing_orchestration(
    monkeypatch, tmp_path
):
    project = tmp_path / "project"
    project.mkdir()
    orchestration_id = "resume-orch"
    _write_project_checkpoint(project, orchestration_id)
    registrations = []

    monkeypatch.setattr(
        bridge,
        "register_terminal_observer",
        lambda **kwargs: registrations.append(kwargs) or SimpleNamespace(
            status="REGISTERED", job_id="resume-job",
            declaration_key="adaptive-terminal:" + kwargs["orchestration_id"],
            project_root=str(kwargs["project_root"]),
            orchestration_id=kwargs["orchestration_id"], error=None,
        ),
    )
    monkeypatch.setattr(
        bridge, "_run_adaptive_process", lambda args, environment: SimpleNamespace(returncode=0, stderr="")
    )
    monkeypatch.setattr(
        bridge, "_project_status",
        lambda **kwargs: (_status_payload(kwargs["orchestration_id"]), None),
    )

    result = bridge._run_adaptive_with_admission_retry(
        command=[sys.executable, "-m", "adaptive_orchestrator"],
        adaptive_command="resume-project",
        guarded_arguments=[
            "--orchestration-id", orchestration_id,
            "--project-root", str(project),
        ],
        environment={"OPENCLAW_SESSION_KEY": "agent:main:resume-conversation"},
    )

    assert result == 0
    assert [item["orchestration_id"] for item in registrations] == [orchestration_id]


def test_continue_project_observer_uses_adaptive_successor_identity():
    assert bridge._successor_orchestration_id([
        "--predecessor-orchestration-id", "predecessor",
        "--clarification", "  deliver   package ",
    ]) == bridge.hashlib.sha256(
        "successor-v1\x1fpredecessor\x1fdeliver package".encode()
    ).hexdigest()[:32]


def test_observer_exception_does_not_interrupt_adaptive(
    monkeypatch, tmp_path, capsys
):
    project = tmp_path / "project"
    project.mkdir()

    class Completed:
        returncode = 0

    def fake_run(args, **kwargs):
        orchestration_id = bridge._argument_value(args, "--orchestration-id")
        assert orchestration_id is not None
        _write_project_checkpoint(project, orchestration_id)
        return Completed()

    def failing_register(**kwargs):
        raise RuntimeError("gateway unavailable")

    monkeypatch.setattr(bridge, "register_terminal_observer", failing_register)
    monkeypatch.setattr(bridge, "_run_adaptive_process", lambda args, environment: fake_run(args))
    monkeypatch.setattr(
        bridge,
        "_project_status",
        lambda **kwargs: (_status_payload(kwargs["orchestration_id"]), None),
    )

    result = bridge._run_adaptive_with_admission_retry(
        command=[sys.executable, "-m", "adaptive_orchestrator"],
        adaptive_command="orchestrate",
        guarded_arguments=["--project-root", str(project), "--objective", "test"],
        environment={"OPENCLAW_SESSION_KEY": "agent:main:source-conversation"},
    )

    assert result == 0
    stderr = capsys.readouterr().err
    assert "BRIDGE_TERMINAL_OBSERVER_FAILURE" in stderr
    final_lines = [line for line in stderr.splitlines() if line.startswith("BRIDGE_FINAL ")]
    payload = json.loads(final_lines[-1].split(" ", 1)[1])
    assert payload["terminal_observer"]["status"] == "FAILED"
    assert payload["terminal_observer"]["job_id"] is None
    assert payload["terminal_observer"]["error"] == "RuntimeError: gateway unavailable"



def test_bridge_requires_explicit_execution_mode(monkeypatch, capsys):
    command = [sys.executable, "-m", "adaptive_orchestrator"]
    monkeypatch.setenv("ADAPTIVE_ORCHESTRATOR_ROOT", "/root")
    monkeypatch.setattr(
        bridge,
        "_resolve_explicit_root",
        lambda root: (command, {"PYTHONPATH": "/adaptive/src"}),
    )
    monkeypatch.setattr(
        bridge,
        "_runtime_preflight",
        lambda command, environment: {
            "ok": True,
            "found": {name: "/module.py" for name in bridge.RUNTIME_MODULES},
        },
    )
    monkeypatch.setattr(
        bridge,
        "_run_adaptive_with_admission_retry",
        lambda **kwargs: (_ for _ in ()).throw(
            AssertionError("bridge must refuse before launching Adaptive")
        ),
    )

    assert bridge.main(["--objective", "test"]) == 2
    assert "BRIDGE_EXECUTION_MODE_REQUIRED" in capsys.readouterr().err


def test_bridge_routes_explicit_single_unit(monkeypatch):
    command = [sys.executable, "-m", "adaptive_orchestrator"]
    captured = {}

    monkeypatch.setenv("ADAPTIVE_ORCHESTRATOR_ROOT", "/root")
    monkeypatch.setattr(
        bridge,
        "_resolve_explicit_root",
        lambda root: (command, {"PYTHONPATH": "/adaptive/src"}),
    )
    monkeypatch.setattr(
        bridge,
        "_runtime_preflight",
        lambda command, environment: {
            "ok": True,
            "found": {name: "/module.py" for name in bridge.RUNTIME_MODULES},
        },
    )

    def fake_run(**kwargs):
        captured.update(kwargs)
        return 0

    monkeypatch.setattr(
        bridge,
        "_run_adaptive_with_admission_retry",
        fake_run,
    )

    assert bridge.main(
        [
            "--single-unit", "--objective", "write one handoff",
            "--accept", "handoff delivered",
        ]
    ) == 0
    assert captured["adaptive_command"] == "run"
    assert bridge.SINGLE_UNIT_FLAG not in captured["guarded_arguments"]
    assert "--constraint" in captured["guarded_arguments"]


def test_single_unit_requires_explicit_semantic_acceptance(monkeypatch, capsys):
    monkeypatch.setenv("ADAPTIVE_ORCHESTRATOR_ROOT", "/root")
    monkeypatch.setattr(
        bridge,
        "_resolve_explicit_root",
        lambda root: ([sys.executable, "-m", "adaptive_orchestrator"], {}),
    )
    monkeypatch.setattr(bridge, "_runtime_preflight", lambda *args: {"ok": True})
    monkeypatch.setattr(
        bridge,
        "_run_adaptive_with_admission_retry",
        lambda **kwargs: (_ for _ in ()).throw(AssertionError("must not launch")),
    )

    assert bridge.main(["--single-unit", "--objective", "write one handoff"]) == 2
    assert "BRIDGE_SINGLE_WORK_UNIT_ACCEPTANCE_REQUIRED" in capsys.readouterr().err


def test_durable_single_worker_routes_to_orchestrate_with_one_worker(monkeypatch, tmp_path):
    command = [sys.executable, "-m", "adaptive_orchestrator"]
    captured = {}

    monkeypatch.setenv("ADAPTIVE_ORCHESTRATOR_ROOT", "/root")
    monkeypatch.setattr(
        bridge,
        "_resolve_explicit_root",
        lambda root: (command, {"PYTHONPATH": "/adaptive/src"}),
    )
    monkeypatch.setattr(
        bridge,
        "_runtime_preflight",
        lambda command, environment: {
            "ok": True,
            "found": {name: "/module.py" for name in bridge.RUNTIME_MODULES},
        },
    )
    monkeypatch.setattr(
        bridge,
        "_run_adaptive_with_admission_retry",
        lambda **kwargs: captured.update(kwargs) or 0,
    )

    assert bridge.main([
        "--durable-single-worker",
        "--objective", "Implement one continuity-sensitive change.",
        "--project-root", str(tmp_path),
    ]) == 0
    assert captured["adaptive_command"] == "orchestrate"
    guarded = captured["guarded_arguments"]
    assert bridge.DURABLE_SINGLE_WORKER_FLAG not in guarded
    assert guarded[guarded.index("--max-concurrency") + 1] == "1"
    assert "--constraint" in guarded


def test_durable_single_worker_rejects_conflicting_concurrency(monkeypatch, tmp_path, capsys):
    monkeypatch.setenv("ADAPTIVE_ORCHESTRATOR_ROOT", "/root")
    monkeypatch.setattr(
        bridge,
        "_resolve_explicit_root",
        lambda root: ([sys.executable, "-m", "adaptive_orchestrator"], {}),
    )
    monkeypatch.setattr(bridge, "_runtime_preflight", lambda *args: {"ok": True})
    monkeypatch.setattr(
        bridge,
        "_run_adaptive_with_admission_retry",
        lambda **kwargs: (_ for _ in ()).throw(AssertionError("must not launch")),
    )

    assert bridge.main([
        "--durable-single-worker",
        "--objective", "Implement one continuity-sensitive change.",
        "--project-root", str(tmp_path),
        "--max-concurrency", "2",
    ]) == 2
    assert "BRIDGE_DURABLE_SINGLE_WORKER_CONCURRENCY_CONFLICT" in capsys.readouterr().err


def test_multi_agent_refuses_missing_project_root_without_dispatch(monkeypatch, capsys):
    monkeypatch.delenv("ADAPTIVE_ORCHESTRATOR_ROOT", raising=False)
    monkeypatch.setattr(
        bridge, "resolve_command",
        lambda: [sys.executable, "-m", "adaptive_orchestrator"],
    )
    monkeypatch.setattr(
        bridge, "_runtime_preflight", lambda *args: {"ok": True},
    )
    monkeypatch.setattr(
        bridge, "_run_adaptive_with_admission_retry",
        lambda **kwargs: (_ for _ in ()).throw(
            AssertionError("orchestrate must not launch without --project-root")
        ),
    )

    assert bridge.main(["--multi-agent", "--objective", "read only"]) == 2
    assert "BRIDGE_PROJECT_ROOT_REQUIRED" in capsys.readouterr().err


def test_multi_agent_refuses_nonexistent_project_root(monkeypatch, tmp_path, capsys):
    monkeypatch.delenv("ADAPTIVE_ORCHESTRATOR_ROOT", raising=False)
    monkeypatch.setattr(
        bridge, "resolve_command",
        lambda: [sys.executable, "-m", "adaptive_orchestrator"],
    )
    monkeypatch.setattr(
        bridge, "_runtime_preflight", lambda *args: {"ok": True},
    )
    monkeypatch.setattr(
        bridge, "_run_adaptive_with_admission_retry",
        lambda **kwargs: (_ for _ in ()).throw(
            AssertionError("orchestrate must not launch with invalid root")
        ),
    )

    assert bridge.main([
        "--multi-agent", "--objective", "read only",
        "--project-root", str(tmp_path / "missing"),
    ]) == 2
    assert "BRIDGE_PROJECT_ROOT_INVALID" in capsys.readouterr().err


def test_multi_agent_preserves_explicit_project_root(monkeypatch, tmp_path):
    monkeypatch.delenv("ADAPTIVE_ORCHESTRATOR_ROOT", raising=False)
    monkeypatch.setattr(
        bridge, "resolve_command",
        lambda: [sys.executable, "-m", "adaptive_orchestrator"],
    )
    monkeypatch.setattr(
        bridge, "_runtime_preflight", lambda *args: {"ok": True},
    )
    captured = {}
    monkeypatch.setattr(
        bridge, "_run_adaptive_with_admission_retry",
        lambda **kwargs: captured.update(kwargs) or 0,
    )

    assert bridge.main([
        "--multi-agent", "--objective", "read only",
        f"--project-root={tmp_path}", "--agent", "lp2-ecommerce",
    ]) == 0
    assert captured["adaptive_command"] == "orchestrate"
    assert bridge._project_root_from_arguments(
        captured["guarded_arguments"]
    ) == tmp_path.resolve()
    assert "--constraint" in captured["guarded_arguments"]


def test_gateway_probe_never_dispatches(monkeypatch):
    monkeypatch.delenv("ADAPTIVE_ORCHESTRATOR_ROOT", raising=False)
    monkeypatch.setattr(bridge, "resolve_command", lambda: ["adaptive-orchestrator"])
    monkeypatch.setattr(bridge, "_runtime_preflight", lambda *a: {"ok": True})
    calls = []
    def probe(cmd, **kwargs):
        calls.append(cmd)
        return SimpleNamespace(returncode=1)
    monkeypatch.setattr(bridge.subprocess, "run", probe)
    assert bridge.main(["--check-gateway"]) == 1
    assert bridge.main(["--check-gateway", "--multi-agent"]) == 2
    assert calls == [["adaptive-orchestrator", "doctor", "--check-gateway"]]
