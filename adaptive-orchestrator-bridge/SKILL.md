---
name: adaptive-orchestrator-bridge
description: Invoke the external Adaptive AI Orchestrator engine through its CLI so OpenClaw chat can delegate governed single-unit or scalable multiagent project work without duplicating orchestration logic.
license: MIT
user-invocable: true
metadata:
  author: oliveiraariel
  version: "1.3.1"
  openclaw:
    primaryEnv: OPENCLAW_GATEWAY_TOKEN
---

# Adaptive Orchestrator Bridge

This skill is a **thin invocation bridge**. It is not the orchestrator and must not reproduce Adaptive planning, policy, claims, frontier, evaluation, concurrency, fan-in, recovery, or replanning logic inside the prompt.

## Phase-aware interviews

For full-system/v1 detect .engineering/manifest.json at the explicit project root first. Use the [phase interview protocol](../documentation-governance/references/phase-interview.md). When blocked, route decisions to grilling and grill-with-docs before requesting production work. One execution covers the authorized current phase only. Never bypass a gate via --single-unit or dispatch. On phase approval, a new objective starts a new run. Preserve orchestrations within the same phase.

## When to use

Use this bridge when the user explicitly asks to run, use, delegate to, or execute work through the **Adaptive AI Orchestrator**.

Do not use it merely because the Adaptive repository is readable.

Choose the Adaptive entrypoint explicitly according to the work. Work-Unit
count, worker count, execution mode, and persistence are separate dimensions:

- **bounded one-Work-Unit task that does not need durable continuity or recovery** → add `--single-unit`;
- **one Work Unit or one executor that still needs checkpointing, controller supervision, recovery, or resume** → add `--durable-single-worker`; it invokes `adaptive-orchestrator orchestrate --max-concurrency 1`;
- **project work that can benefit from decomposition, dependencies, multiple specialists, parallel execution, fan-in, recovery, or replanning** → add `--multi-agent` so the helper invokes `adaptive-orchestrator orchestrate`.

The bridge intentionally has **no implicit default execution mode**. If neither flag is supplied it refuses the invocation instead of silently degrading a project request into a fresh one-Work-Unit `run`.

Do not manually simulate a multiagent plan in this skill. In multi-agent mode the Adaptive engine owns the Work Graph, ready frontier, worker count, skill selection, model routing, concurrency, continuous slot replenishment, evaluation, fan-in, recovery, and bounded replanning.

For one authorized scope of project work (one current phase under full-system/v1), invoke the bridge **exactly once** with `--multi-agent` or `--durable-single-worker`. For projects outside full-system/v1 the following rule applies. Do not split phases such as discovery, implementation, tests, packaging, or handoff into separate top-level bridge invocations; those phases belong inside one Adaptive Work Graph. Outside full-system/v1, a handoff-only request is a legitimate `--single-unit` task when it truly asks only for one bounded artifact, no project mutation beyond that artifact, and no durable continuity requirement.

## Invocation

Invoke the helper at `{baseDir}/scripts/invoke.py` on the host. Pass only the actual delegated work as `--objective`; do not include outer instructions such as “use Adaptive” in the nested objective. Use the configured worker. The examples assume DevStation Equilíbrio (main plans, executor works, at most three concurrent workers). For other installations follow the persisted agent roles and concurrency limit. For quality profiles, Adaptive resolves the planner and worker from its persistent operator policy; do not synthesize or remember `--planner-agent` in this skill.

**Mandatory for `--multi-agent` and `--durable-single-worker`:** always pass `--project-root` with the explicit, existing **absolute path of the target project directory**. Do not omit this option, infer it from the current shell directory, or attempt to extract it from the natural-language objective. Without a project root the Bridge cannot prove durable admission or query the same project's authoritative checkpoint. The helper now refuses an invocation missing this argument with `BRIDGE_PROJECT_ROOT_REQUIRED` (or `BRIDGE_PROJECT_ROOT_INVALID` for a nonexistent directory). Never work around this guard by bypassing the Bridge.

### Bounded single-unit example

```bash
python3 "{baseDir}/scripts/invoke.py" \
  --single-unit \
  --objective "Analyze this project and return the next safe engineering step." \
  --agent executor \
  --accept "next safe engineering step delivered"
```

### Local verification without dispatch

Run `python3 "{baseDir}/scripts/invoke.py" --check-gateway` alone with a compatible Adaptive. Require exit zero and `gateway_authenticated: true` before reporting success. Never print credentials. Pass the actual session key via `--openclaw-session-key` at project admission when not provided by the host. Never invent one.

### Multiagent project example

```bash
python3 "{baseDir}/scripts/invoke.py" \
  --multi-agent \
  --objective "Implement the authorized project objective using the project governance and current repository state." \
  --agent executor \
  --project-root "/absolute/path/to/target-project" \
  --max-concurrency 3
```

The helper removes its private `--multi-agent` selector before invoking Adaptive and automatically appends a recursion-guard constraint. Each worker delegated by Adaptive is already under orchestrator control and must not invoke this bridge again.

### Durable single-worker example

```bash
python3 "{baseDir}/scripts/invoke.py" \
  --durable-single-worker \
  --objective "Implement the authorized continuity-sensitive project change." \
  --agent executor \
  --project-root "/absolute/path/to/target-project"
```

This is still project orchestration: Adaptive materializes a checkpoint, starts its guardian, and can resume the same orchestration identity. It only constrains useful worker parallelism to one; it does not downgrade the request to `run`.

## Execution profiles and agent roles (operator-controlled selection)

For each NEW project, **omit `--execution-profile` unless the human explicitly
requests a different profile for that project**. Adaptive then resolves the
operator's persistent default itself. Inspect it with
`execution-profile default` when the default is relevant; an absent policy
preserves the legacy `original` default. Never infer a profile change merely
from the OpenClaw chat model selection.

If a human explicitly requests a profile different from the configured locked
default, pass `--execution-profile <id>` and ALSO the authorized override
attestation `--authorize-profile-override --profile-override-actor user
--profile-override-reason "Human explicitly requested <id>"`. Do not provide
these authorization flags on agent initiative or to bypass a quota/quality
failure. Without a human request, retain the installed default.

Never simulate a profile in prose or silently change the permanent Adaptive
settings. Modifying the persistent default itself is a separate explicitly
authorized operator action (`execution-profile set-default ... --authorize
--actor ... --reason ...`); do not do it as a side effect of starting a project.

For quality-driven profiles, configure the persistent agent roles once in
Adaptive and inspect them when needed:

```bash
adaptive-orchestrator agent-roles set-default \
  --planner main --worker executor --authorize --actor user \
  --reason "Main coordinates, executor works"
adaptive-orchestrator agent-roles default
```

Adaptive validates these IDs through OpenClaw's authoritative
`agents list --json` interface before admission. Explicit valid `--agent` and
`--planner-agent` arguments remain authoritative. The receiving conversation
agent is not used for both roles automatically.

Supported explicit presets include:

- `gpt-terra-medium-low`: coordinator GPT Terra medium, worker Terra low,
  fallback to Kimi K2.7 **only** on quota, and coordinator fallback direto
  on exhausted quality strategies.
- `gpt-luna-medium-low`: coordinator GPT Luna medium, **one** Luna low worker
  at a time, no other LLM fallback; quota exhaustion pauses for later resume.
- `gpt-fallback-direto`: coordinator GPT Terra medium executes assigned
  Work Units itself, without Bridge recursion or subordinate delegation;
  no change of LLM.
- `kimi-k3-k27`: coordinator Kimi K3 provider-native, worker Kimi K2.7,
  fallback to Terra low **only** on quota.
- `original`: preserve installed Adaptive routing/parallelism unchanged.

These presets require their exact provider IDs to be configured in the local
OpenClaw. The Bridge must not silently substitute a different model; a profile
preflight failure is an honest BLOCKER. For quality-driven coordinator takeover
profiles, Adaptive resolves a distinct planner and worker from the persistent
role policy; pass explicit role flags only for an intentional operator override.

The user's selection is a one-orchestration setting. Profile snapshots are
durable and remain unchanged on resume unless the user **explicitly** changes
a paused, quiescent project via the supported command. Never change an active
model behind the controller's back. Projects with `PAUSED` after quota
exhaustion must not be blindly restarted before model availability is checked.

### User-facing term: fallback direto

Use **"fallback direto"** in user-facing prose. Adaptive core calls the
underlying transfer a governed `takeover` in `direct` mode; they refer to
the same owner execution path. A user can request it for one Work Unit or all
already-planned, unfinished executable Work Units, even while a project
runs. The Bridge forwards `fallback-direto` and reports `REQUESTED`,
not success: Adaptive must first verify executor termination/fencing.

For one Work Unit:

```bash
python3 "{baseDir}/scripts/invoke.py" fallback-direto \
  --project-root "/absolute/project/root" \
  --orchestration-id "existing-orchestration-id" \
  --work-unit-id "known-work-unit-id" \
  --owner-agent main --actor operator \
  --reason "User requested direct coordinator execution" --authorize
```

For all pending Work Units replace `--work-unit-id ...` by `--all-pending`.
The supplied `--owner-agent` must match the coordinator recorded in the
checkpoint. Terminal and `HUMAN_ACTION` Work Units are excluded. A new
Work Unit created in a later replan is not retroactively included.

### Change profile on an existing project

1. Reconcile `project-status` and request `pause-project` on that
   same project. Wait for zero active executors, `PAUSED`, and controller
   `QUIESCENT`; never infer quiescence from an old heartbeat.
2. Forward `switch-execution-profile --orchestration-id ... --project-root ...
   --execution-profile <id> --actor operator --reason ... --authorize`.
3. Confirm the persisted profile in the checkpoint, and only then call
   `resume-project` on the **same orchestration ID** when authorized.

Listing and creating custom profiles are management commands, e.g.
`execution-profile list`, `execution-profile show NAME`,
`execution-profile save --file path.json`, `execution-profile delete NAME`.
Creating profiles does not mutate global routing or already-running work.

Never use an unauthorized default LLM fallback to bypass a profile's quota
rules. Exhausting the explicitly allowed primary and secondary is a pause/
capacity BLOCKER, not an instruction for spontaneous coordinator execution.
Provider charges, OAuth profiles and model availability still require
runtime preflight.

## Observability boundary

Once OpenClaw delegates an authorized project scope to Adaptive, it must not continue executing that same delegated scope through direct shell commands, file writes, package/build steps, tests, or other project mutations outside the admitted Adaptive execution. While the delegation is active, the caller may observe, reconcile, surface status, and report the authoritative Adaptive result, but execution of the delegated scope remains inside Adaptive.

If additional project work becomes necessary after the Adaptive result, delegate that work through the appropriate Adaptive path instead of silently continuing it out of band. A deliberately separate action may stay outside Adaptive only when it is genuinely outside the delegated scope and its observability boundary is made explicit. This prevents the Control Room from showing an Adaptive orchestration as terminal while the caller is still performing the same project task invisibly elsewhere.

## Multiagent execution semantics

`--multi-agent` means **dynamic logical worker sessions**, not a permanent pool of newly configured OpenClaw agent profiles.

Adaptive may create multiple independent runtime sessions for ready Work Units and may run them concurrently up to the configured policy limit (three for DevStation Equilíbrio) when real dependencies and workspace safety permit. The same configured OpenClaw agent id may own multiple independent worker sessions; role and selected skills specialize each Work Unit.

The bridge must preserve the skill set selected by Adaptive for each Work Unit. Selected skills are capability instructions for the delegated worker; do not replace them with a generic bridge prompt or strip them from the task configuration.

The project scheduler is continuous rather than barrier-based: when one worker completes and its accepted result unlocks new work, Adaptive may use the newly free slot immediately while unrelated workers from earlier dispatches remain active. The bridge must not wait for or reproduce this scheduling logic itself.

The orchestrator may parallelize any safe combination, including:

- backend + backend;
- frontend + frontend;
- backend + frontend;
- testing/review/research alongside other independent work.

It must not parallelize merely to maximize worker count. It should prefer the smallest useful ready frontier and minimum skill context required for the objective.

When workers write to the same checkout, multiagent mode relies on declared literal non-overlapping repository-relative write scopes. Missing, unsafe, unknown or overlapping write scopes are rejected or serialized. This bridge must not claim Git worktree/container isolation unless the active runtime actually provides it.

## Side effects and authority

For a bounded single-unit task, declare required effects with `--side-effect` and add matching `--allow-side-effect` only when the user's request clearly authorizes them.

For multiagent project work, the planner declares side effects per Work Unit. If the user clearly authorized project file edits, pass only the relevant project-level allowance, normally:

```text
--allow-side-effect filesystem.write
```

Do not pass the single-unit `--side-effect` flag to project mode. Do not grant unrelated effects. Never infer authorization for destructive operations, credential changes, publication, deployment, external communication, or scope expansion.

Pass `--accept` only for explicit literal acceptance text in bounded single-unit mode. Project mode derives acceptance criteria per Work Unit and normally represents semantic verification through dedicated testing/review/integration Work Units.

## Worker protocol boundary

The bridge transports work into Adaptive; it does **not** define worker execution semantics.

Adaptive owns the mandatory **Adaptive Worker Protocol**. That protocol is injected before task-specific content and has precedence over roles, skills, task context, and ordinary worker instructions. Skills may add domain know-how, but they must never redefine result transport, completion, recovery, or integrity semantics.

The bridge must preserve this boundary:

- do not prepend a competing worker protocol;
- do not rewrite or strip Adaptive's worker protocol envelope;
- do not teach individual skills to own Result Store transport;
- do not treat chat/history as authoritative output;
- do not translate runtime completion into semantic completion when Adaptive has not reached `RESULT_VERIFIED`;
- do not generate or repair Result Store integrity metadata in the bridge.

Result integrity metadata and the completion manifest are owned by deterministic Adaptive code. Workers own result content; Adaptive owns final publication verification.

Bridge diagnostics should surface the active worker protocol name/version when Adaptive exposes them so runtime identity can be proven before dispatch.

## OpenClaw async process discipline

Adaptive project execution can outlive the foreground wait window of OpenClaw's shell tool. Treat the OpenClaw background-exec session and the Adaptive project checkpoint as two different layers.

Required behavior:

- start the Adaptive bridge invocation only once;
- if OpenClaw backgrounds the command, retain the returned OpenClaw process/session handle and use the supported `process` lifecycle or completion notification;
- when collecting an already-finished background command whose output may be large, prefer `process log`/paginated aggregated output or the compact trailing `BRIDGE_FINAL`; do not assume one late `process poll` contains the complete child transcript;
- **never** emulate waiting with `tail --pid`, `sleep` loops, repeated shell PID probes, or a second equivalent bridge invocation;
- an operating-system PID is process evidence only and is never Adaptive project state;
- the Bridge-allocated `orchestration_id` is the canonical project identity; the SHA-256 checkpoint filename is only a storage key and must never be presented as the orchestration id;
- `BRIDGE_ADMISSION event=durable-admission-materialized` is the Bridge proof that the exact project checkpoint exists;
- `BRIDGE_FINAL` is a compact final transport marker. When it carries `authoritative_project_state=true`, its project fields were re-read through Adaptive `project-status` after the child command ended;
- if any observer/precheck/tool result conflicts with `BRIDGE_FINAL` or a fresh `project-status` query, the authoritative project checkpoint wins;
- `BRIDGE_FINAL` is a process transport marker, not by itself a delivered chat message. At durable admission, the OpenClaw caller must provide the trusted `OPENCLAW_SESSION_KEY`; the Bridge persists an association under `.adaptive/openclaw-terminal-observers/` and registers an idempotent Gateway observer with the exact source session and `delivery.mode=announce`. The observer uses bounded `project-status` triggers, waits only for `terminal=true`, and never resumes or dispatches Work Units. The Gateway owns history commit, retry, and deduplication;
- if source-session context is unavailable, the Bridge records `UNBOUND` and must not claim automatic delivery. If a registered announcement is absent, reconcile the association, retained marker/process log, and targeted `project-status`; do not redispatch or start a second equivalent watcher;
- OpenClaw integration must populate that context automatically: before invoking the Bridge from a conversation, obtain the current session key through the native `session_status` mechanism and pass it as the Bridge-owned `--openclaw-session-key` option (the Bridge removes this option before forwarding to Adaptive). The user must never be asked to copy or provide the key. Do not derive it from `CODEX_SESSION_ID`, process labels, transcript text, or an unrelated session listing;
- after durable project admission, a previous bounded `run` precheck is historical diagnostic evidence only. It cannot classify the later project orchestration as blocked, running, or completed.

When a completion notification is missing, stale, truncated, or ambiguous, invoke:

```text
project-status --orchestration-id <exact-id> --project-root <project-root>
```

before producing any user-visible terminal conclusion. If that status is non-terminal, use the same orchestration's targeted supervisor/resume path. Do not use the global supervisor merely to discover the state of one known orchestration.

For terminal release work, reconcile the structured `release_deliveries` field
from authoritative `project-status`/checkpoint and report the canonical
manifest, artifact, required report, version, size, and SHA-256. Artifact
validation is independent from observer delivery: `UNBOUND`, `PENDING`, and
`FAILED` observer states must remain explicit and must never be upgraded to
`DELIVERED`; they also do not invalidate a separately verified artifact.

Treat `release_deliveries` as authoritative only when `validated=true` and all
structured fields are present: manifest path, artifact path, report path,
version, `size_bytes`, and `sha256`. Never reconstruct these values from worker
prose or an old ZIP filename.

For a terminal `PARTIAL` checkpoint that has received a new governed human
clarification, do not edit the predecessor checkpoint or start an unrelated
fresh project. Forward the clarification through the Adaptive management
command `continue-project --predecessor-orchestration-id <id> --clarification
<text> --project-root <root>`. It creates an idempotent linked successor with
only unfinished Work Units; then use its returned targeted `resume-project`
command. This command is available only when the installed Adaptive runtime
supports it.

## Permanent verification and communication economy

Adaptive injects `ADAPTIVE_VERIFICATION_EFFICIENCY_V1` on each delegated `TaskPackage`. Treat it as an always-on rule: a new user prompt only needs the **task-specific** objective, evidence and acceptance criteria, not repeated global preflight, security, testing, `RETURNED`, ZIP and result-observer recipes.

- Show at most one concise acknowledgement per meaningful state change; the completion footer and manifest belong in authoritative worker results, not multiple near-identical user-facing paragraphs. Repeat a message only when requested or when new facts materially change the conclusion.
- A source-identical `RETURNED` should lead to a targeted status/manifest read; it is not a reason to restart the whole project, repeat the full suite, regenerate a valid ZIP, or start duplicate Bridge observers.
- Keep AMEP file-backed identity/hash verification, safe checkpoint operations, mandatory release schema checks and terminal observer deduplication intact; these are security/integrity gates, **not** removable test noise.
- Shell policy rejecting cleanup during a `read-only` audit is resolved with non-mutating inspection, not `rm -rf` or an unauthorized alternative.

## Result and recovery semantics

### Single-unit mode

Report the structured Adaptive result, especially:

- `runtime_status`;
- `work_unit_state`;
- `verdict`;
- `output`;
- execution identifier when useful.

### Multiagent project mode

Report the project-level result, especially:

- `status`;
- `plan_summary`;
- `work_unit_count`;
- completed, blocked, and unfinished Work Units;
- `max_parallelism_observed`;
- `replan_count`;
- dispatch-generation/frontier summary;
- blockers or human decisions still required.

Do not equate runtime completion with semantic correctness. A project result is strongest when testing/review/integration Work Units also passed.

In authoritative `project-status`, `status` and `terminal` determine lifecycle completion. `desired_state=RUNNING` describes pause/resume **control intent**, not active work; it may remain `RUNNING` after completion. Likewise `phase=EXECUTION` can be the final persisted controller phase. When supported by Adaptive, use `lifecycle_phase=TERMINAL` as the effective terminal phase; forward it in `BRIDGE_FINAL`. Never rewrite checkpoint control fields merely for presentation.

Learned bridge rules:

- **Bridge invocation is not durable Adaptive admission.** The Bridge correlation/admission id and child-process startup are control-plane evidence only. For normal multiagent project execution, durable admission is proven by a new Adaptive project checkpoint; `--plan-only` is the intentional exception.
- **Admission is not project completion.** A successful Bridge admission event, `admission_id`, child-process start, or orchestration identifier proves only that the request crossed the Bridge admission boundary. It does **not** prove that planned workers started, finished, passed review, reached fan-in, or produced a terminal project result.
- **Delegation is an execution boundary.** Once project work is admitted to Adaptive, do not perform the same delegated project work out of band in the parent OpenClaw session; observe/reconcile it or delegate a subsequent Work Unit instead.
- After a multiagent admission succeeds, do not send a user-visible completion/finalization message merely because Bridge invocation returned successfully. Continue observing/reconciling the admitted orchestration until Adaptive returns a project-level terminal result, or explicitly report that the orchestration is still running/incomplete.
- Before saying a multiagent round is complete, verify authoritative project state from Adaptive checkpoint/result data rather than inferring completion from Bridge success, dashboard cosmetics, elapsed time, or the absence of an active foreground command.
- Before saying a durably admitted multiagent round is blocked or failed, perform the same authoritative project-state verification. A stale precheck, dead observer PID, missing OpenClaw background handle, or earlier infrastructure warning cannot override a terminal `COMPLETED` project checkpoint.
- If the caller asks whether workers finished, distinguish at least: admission accepted, workers dispatched/active, Work Units completed/accepted, reviews pending/returned, fan-in pending, and project terminal state.
- Do not translate `RUNNING`, `PARTIAL`, `BLOCKED`, pending review, or recoverable asynchronous state into a friendly but false “completed” response.
- A persisted/dashboard `RUNNING` label is not proof of an active worker. When Adaptive exposes current execution/session/run evidence, prefer that evidence over stale historical UI state and surface any mismatch explicitly.
- If Adaptive returns a recoverable/incomplete state, preserve its orchestration/execution identifiers and state exactly what remains. Do not launch a replacement orchestration from the bridge simply because the caller session is about to end.
- Recovery/reconciliation belongs to Adaptive core/runtime policy. The bridge may surface the state and invoke an explicitly supported recovery path, but must not invent its own competing scheduler or duplicate workers/reviewers.
- When Adaptive reports a circuit-breaker/attempt-budget stop, do not silently redispatch the same work. Surface the stop reason and any human-decision requirement.
- Do not paraphrase worker-reported partial work as completion. If unmet criteria remain, preserve them in the user-visible result.
- Missing implementation/wiring that is already authorized by the delegated Work Unit is not a bridge-level blocker; let Adaptive/worker continue or return the structured incomplete state.
- Distinguish model-quality failures from transport/runtime/tool/environment failures in user-visible summaries when Adaptive provides that classification.
- Do not treat an intermediate gate such as “plan produced”, “tests green”, or “PR merged” as project completion when Adaptive still reports required unfinished work.

## Recovery Loop terminology

For OpenClaw-facing conversation, **Recovery Loop** means the complete **Adaptive Persistent Recovery & Learning Lifecycle** documented by Adaptive core. It is a subsystem/capability coordinated by the Orchestrator, not a separate scheduler and not a Skill that owns dispatch.

A normal task does not require the user to say “use the Recovery Loop”. In ordinary project execution the Orchestrator may activate Recovery Loop behavior proactively when retrabalho, strategy exhaustion, recovery, retest, or learning conditions are detected.

Project-mode Adaptive execution starts a detached per-orchestration supervisor guardian by default. If the launching OpenClaw/tool session disappears after durable admission, that is not a reason to ask the user for a direct fallback or to abandon the objective: the guardian reconciles controller liveness and resumes the same Adaptive orchestration when needed. Completion of one recovery attempt is not closure of the Recovery Loop; closure follows the original objective or a governed terminal stop.

Questions such as “o Recovery Loop foi acionado?”, “em que etapa está o Recovery Loop?”, “o que ele aprendeu?” or “pause/retome o Recovery Loop” refer to the state of that Adaptive lifecycle. The bridge must surface the authoritative Adaptive state and must not emulate a conversational retry loop locally.

## Governed intervention and owner-direct takeover

The user may explicitly override the automatic recovery strategy and order
**direct execution by the coordinator** at any time. This is not a prohibited
fallback, and it does not require exhausting the normal retry budget.
The bridge MUST forward this request to the **existing** Adaptive orchestration
through `takeover-work-unit`, never create a new top-level orchestration.

1. Resolve the exact project root, orchestration id and Work Unit id from
   authoritative `project-status` data; ask for an identifier only if it cannot
   be established. Do not guess.
2. For user-authorized direct execution invoke:

```bash
python3 "{baseDir}/scripts/invoke.py" takeover-work-unit \\
  --project-root "/absolute/project/root" \\
  --orchestration-id "existing-orchestration-id" \\
  --work-unit-id "existing-work-unit-id" \\
  --mode direct \\
  --owner-agent main \\
  --actor operator \\
  --reason "User requested immediate owner completion" \\
  --authorize
```

Use the actual coordinator agent id instead of `main` if configured differently.
The bridge forwards the command; only the orchestrator may cancel/fence the
old executor, reclaim Work Unit ownership and dispatch the owner attempt. The
`REQUESTED` response is **not a claim that work was finished**. Report
`QUIESCING` if termination is unconfirmed. Direct attempts still require
normal worker protocol publication and independent acceptance when configured.

For a replacement agent rather than direct execution use `--mode replacement`
and omit `--owner-agent`. No worker should invoke this command on its own to
escalate privileges; commands reflect the user's authorization or an explicit
orchestration policy. The requested target Work Unit and authorized scope are
unchanged. Terminal projects still require the supported `continue-project`
path; do not rewrite terminal history.

## Persistent recovery boundary

When Adaptive enables persistent investigation/recovery, the bridge remains a transport boundary.

- Do not treat an earlier OpenClaw/chat statement that a worker is active as authoritative. Reconcile the current Adaptive checkpoint/Result Store and correlated runtime liveness evidence.
- A launcher PID or controller process is not sufficient proof of an active worker.
- Do not start a replacement recovery from the bridge merely because a Work Unit is `RETURNED`, `RECOVERY_REQUIRED`, or `BLOCKED` by strategy exhaustion. Adaptive core decides whether to invoke the Recovery Strategist, replan, and dispatch.
- After durable project admission, do not ask the user to authorize an out-of-band fallback merely because the caller/controller ended or an intermediate observation is stale. Reconcile the same orchestration first; Adaptive's per-orchestration guardian is the normal persistence path.
- The bridge may invoke Adaptive's supported `project-status`, `resume-project` and `supervise-projects` commands when explicit reconciliation is needed. These commands operate on existing durable state and must never be translated into a fresh replacement orchestration.
- Prefer targeted `project-status` and targeted supervision for a known orchestration id. Do not stop or manipulate unrelated project checkpoints to recover one project.
- When the developer requests pause, preserve the orchestration id and use Adaptive's supported pause/resume path rather than abandoning the execution narrative.
- Learning promotion after a successful retest belongs to Adaptive incident/learning lifecycle; the bridge may report it but must not rewrite Skills or knowledge independently.

## Security rules

- Never print, echo, persist, or place Gateway credentials in a prompt or command argument.
- For environment-based authentication, token mode uses `OPENCLAW_GATEWAY_TOKEN`; password authentication uses `OPENCLAW_GATEWAY_PASSWORD`. An unauthenticated local Gateway needs neither.
- On managed Devstation use the local private credential file resolved by Adaptive. Run `scripts/invoke.py --check-gateway` and require `gateway_authenticated: true` before admission. A missing shell token alone is inconclusive. Other installations may use trusted per-skill injection or the host environment.
- Do not request provider/model overrides unless the user explicitly requires them and Gateway policy authorizes them.
- Do not edit the Adaptive core to work around a denied execution policy.
- If the helper reports missing prerequisites, report the missing prerequisite rather than silently bypassing the bridge.

## Project continuity

For full-system/v1 consult [project progress](../documentation-governance/references/project-progress.md) and the registered phase before acting. Preserve IDs in handoffs. Only the operator can accept evidence, approve phases or enable remote publication.
