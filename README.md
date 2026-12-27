# Agent OS + OpenSpec Framework

A modular workflow enforcement system for Claude Code that ensures quality through spec-first development, TDD with real artifacts, and hook-enforced phase gating.

**Version**: 4.127.13 · [Changelog](CHANGELOG.md) · [GitHub Issues](https://github.com/henemm/agent-os-openspec/issues)

---

## What is this plugin?

A Claude Code plugin that makes Claude work through a change the way a disciplined engineering team would — gather context, write a specification, get it approved, write a failing test, then implement — and makes every one of those steps **mandatory**, not just recommended. The enforcement runs in hooks outside Claude's own judgment, so a step can't be skipped just because Claude decides it's unnecessary this time.

Once installed in a project, it:

- **Blocks code before there's an approved spec.** Claude cannot start implementing a feature or fixing a bug until a specification exists and a human has explicitly approved it.
- **Blocks implementation before there's a failing test (TDD).** Claude must write and run a real, failing test first — a placeholder or a described-but-not-run test doesn't count.
- **Verifies its own work adversarially.** Before a commit is allowed, a second, independent Claude instance actively tries to break the implementation and must sign off.
- **Protects the project from itself.** Secrets, credentials, and the framework's own configuration are guarded against accidental exposure — including by Claude.
- **Measures its own false alarms.** Every block any guard issues is logged, so a project can tell which checks are catching real problems and which are just friction, instead of guessing (see [Gate-Event-Log](#gate-event-log)).

Why this matters, per the framework's own measurement across three projects: *"CLAUDE.md rules are followed with ~60–70% probability. Hooks with 100%."* A rule written in a doc is a suggestion Claude can talk itself out of; a rule enforced by a hook is not — this plugin moves as much of the workflow as possible from the former to the latter.

### The two ideas underneath

- **Agent OS**: Hook-based workflow enforcement for Claude Code — rules that Claude cannot bypass
- **OpenSpec**: Spec-first development — no code without an approved, testable specification

---

## Quick Start

**Requirement:** Python 3.10 or newer as `python3` in the PATH (minimum version Python 3.10; older versions such as the macOS system Python 3.9: hooks look for Homebrew Python themselves, otherwise stop with a clear message and block writing tools, #785, #1673).

### Option A — As a Claude Code Plugin (recommended)

Since v3.2, the framework ships as an installable [Claude Code plugin](https://docs.claude.com/en/docs/claude-code/plugins). Hooks, agents, and skills (slash commands) are provided globally by the plugin — no files are copied into your project.

```bash
# 1. Register this repo as a marketplace (one-time, any project)
claude plugin marketplace add henemm/agent-os-openspec

# 2. Install the plugin
claude plugin install agent-os-openspec

# 3. Update to the latest version later
claude plugin marketplace update henemm/agent-os-openspec
claude plugin update agent-os-openspec
```

Slash commands are then available with the `agent-os-openspec:` namespace prefix (e.g. `/agent-os-openspec:50-implement`). To get short aliases (`/50-implement`) in a specific project, generate redirect files once:

```bash
cd /path/to/your/project
python3 /path/to/agent-os-openspec/setup.py . --command-aliases
```

Redirect aliases carry an inline bash block. Without the plugin loaded (cloud sessions) it prints the local `skills/<name>/SKILL.md`, or stops with `BEFEHLSTEXT FEHLT` if that file is missing; the alias frontmatter pre-approves the call via `allowed-tools: Bash(python3 -c *)`.

Aliases are copies and do not disappear when a command is removed from the plugin (e.g. the former bug command, removed in #333). The session banner refreshes outdated global aliases in `~/.claude/commands` and deletes orphaned ones itself (never downgrades, never creates new ones). Project-level aliases are versioned and left untouched; refresh them with:

```bash
python3 /path/to/agent-os-openspec/setup.py /path/to/your/project --refresh-aliases   # refresh outdated aliases, delete orphaned ones
python3 /path/to/agent-os-openspec/setup.py /path/to/your/project --remove-aliases    # delete all marked aliases (add --global for ~)
```

Only files carrying the alias marker are touched; your own commands are kept.

Optional domain modules (iOS/SwiftUI, Home Assistant) are enabled per project via `openspec.yaml` — see [Available Modules](#available-modules). A root `config.yaml` also works, but only if it contains a framework block; one with nothing but `modules:` (or `project`/`agents`/`deploy`/`hooks`) is treated as an app config and skipped (#372).

### Option B — As Framework Files Copied into Your Project

Without the plugin system, `setup.py` copies hooks/agents/commands directly into your project's `.claude/` directory.

```bash
# Clone the framework
git clone https://github.com/henemm/agent-os-openspec.git

# Install for your project (core only)
python3 setup.py /path/to/your/project

# With iOS/SwiftUI module
python3 setup.py /path/to/your/project --module ios-swiftui

# Add short slash-command aliases (e.g. /50-implement instead of /agent-os-openspec:50-implement)
python3 setup.py /path/to/your/project --command-aliases   # recommended: per project (a global alias in ~ can shadow a project's own command, #87)

# Update an existing installation (keeps files you changed locally, see below)
python3 setup.py /path/to/your/project --update
```

Already on Option B and want to switch to the plugin? Run `python3 migrate_to_plugin.py /path/to/project --apply` — it removes the now-redundant local hook copies and points your project at the plugin instead. Hook commands your project owns are kept and re-anchored at `${CLAUDE_PROJECT_DIR}`: hooks run in the session's *current* directory, so a cwd-relative path (`python3 .claude/hooks/x.py`) fails the moment the session sits in a subfolder. Run it without `--apply` first — the dry run reports exactly what it would change.

---

## First Steps

**German user guide:** [docs/bedienung.md](docs/bedienung.md) – what to type, what to expect, what to do when something is stuck.

Start every task, features and bugs alike, with the intake:

```
/00-intake #42
/00-intake The export should also support CSV
```

Claude picks a track and then calls the following steps itself:

| Track | When | Steps |
|---|---|---|
| **Direct** | tiny and without risk (about 30 lines, one code file or docs only) | change → test → ship |
| **Fast Track** (default) | no risk for data, security or customers, regardless of size | short spec → approval → implement |
| **Full process** | any of these risks | all phases below |

What you type:

| Word | Effect |
|---|---|
| `approved` | approves the spec |
| `go` | approves the implementation result |
| `stop` / `weiter` (`continue`) | emergency stop for this worktree / release it (only when the message itself is a halt or a resume, #754) |
| `override` | exception from a gate, valid for one hour, must be the whole message |

Type these words in the session that asks for them. With `autonomy: {mode: auto}` in `openspec.yaml`, Claude passes `approved` and `go` itself after an inconspicuous check; ambiguous results, overrides and deploys still need you. A waiting spec can also be approved by the project's Leitstand (control) session, which sends `approved` via `hc send`; `go` and `override` from it have no effect.

Every session works in its own git worktree under `.claude/worktrees/`; writing tools are blocked in the main checkout. There is no setting to turn this off yet ([#1048](https://github.com/henemm/agent-os-openspec/issues/1048)).

The machine list and the load display that remain from the former conductor are described in [docs/bedienung.md](docs/bedienung.md).

---

## The 8-Phase Workflow

This is the full process; Direct and Fast Track skip phases (see [First Steps](#first-steps)).

```
phase0_idle
    │
phase1_context ──── /10-context ────► Collect relevant context
    │
phase2_analyse ──── /20-analyse ────► Analyse requirements
    │
phase3_spec ─────── /30-write-spec ─► Write specification (must include AC-N criteria)
    │
phase4_approved ─── "approved" ──► USER GATE — hooks detect keyword
    │
phase5_tdd_red ──── /40-tdd-red ────► Write failing tests (real artifacts required)
    │
phase6_implement ── /50-implement ──► Implement (TDD GREEN)
    │
phase6b_adversary ─ auto ────────► Adversary verification (VERIFIED required to commit)
    │
phase7_validate ─── /60-validate ───► Final validation
    │
phase8_complete ─── write-log ───► Execution log + archive
```

After the approval gate, Claude chains the transitions to `/40-tdd-red`, `/50-implement` and
`/60-validate` automatically — you only type a command again if you cleared the context in
between.

**Gate summary:**

| Gate | What's checked | Consequence if failed |
|------|---------------|----------------------|
| Approval (phase3→4) | `## Architektur-Entscheidung (ADR)` section filled (ADR number or justified "none") | Approval blocked |
| Edit in phase6+ | RED artifacts + `## Acceptance Criteria` in spec | Edit blocked |
| LoC limit | `git diff HEAD` ≤ 250 lines | Edit blocked |
| git commit / phase 8 | Adversary verdict = VERIFIED + registered, stamped dialog artifact that cites and hashes every changed code file, not just some (#259) | Commit / completion blocked |
| AMBIGUOUS verdict | `override-ambiguous` not set | Commit blocked |
| `complete` | Execution log exists | Archive blocked |

**The phase3→4 approval gate has one more requirement:** before `approved` is accepted, an independently-written PO-briefing must exist — written by reading only the spec and the original request, never Claude's own conversation about it, so the person approving isn't just rubber-stamping Claude's own summary of its own work (`core/agents/po-briefer.md`). Disable with `po_briefing_gate.enabled: false` in `config.yaml`; Fast Track specs are exempt by default.

---

## Slash Commands

| Command | Phase | Description |
|---------|-------|-------------|
| `/00-intake` | — | Classify a task (Direct / Fast Track / full process) — always run first |
| `/01-feature` | — | Plan a new feature (creates GitHub Issue) |
| `/10-context` | 1 | Collect relevant context |
| `/20-analyse` | 2 | Analyse requirements |
| `/30-write-spec` | 3 | Create specification |
| `/40-tdd-red` | 5 | Write failing tests |
| `/50-implement` | 6 | Implement (make tests green) |
| `/60-validate` | 7 | Final validation |
| `/70-deploy` | — | Deploy to production (project-specific template, customize it) |
| `/80-workflow` | — | Manage workflows |
| `/81-add-artifact` | — | Register test artifacts |
| `/82-test` | — | Run tests via test-runner agent |
| `/83-user-story` | — | JTBD-based user story discovery |
| `/90-retro` | — | Analyse a completed/archived workflow (phase timings, quality signals) |
| `/99-reset` | — | Complete/archive the current workflow and start fresh |

---

## Workflow CLI Reference

```bash
# Lifecycle
python3 .claude/hooks/workflow.py start "feature-login"
python3 .claude/hooks/workflow.py switch "bugfix-crash"
python3 .claude/hooks/workflow.py status          # phase, LoC delta, log status
python3 .claude/hooks/workflow.py list

# Diagnostics — active sessions of this project (from .claude/session-locks/)
python3 .claude/hooks/workflow.py sessions
python3 .claude/hooks/workflow.py sessions --json

# End state of the footer (#550) — one of three forms: ✅ Erledigt / ⏳ Läuft noch / ❗ Du
python3 .claude/hooks/workflow.py endstate [#N|name]   # prints the final footer line for the workflow
python3 .claude/hooks/workflow.py waiting "<text>"     # mark "⏳ Läuft noch" (what is still running)
python3 .claude/hooks/workflow.py waiting --clear      # remove the marker (also cleared on phase change and ship-status done/skipped)
python3 .claude/hooks/workflow.py waiting "<text>" --bis <ISO-time>   # planned wait with deadline (#902)
python3 .claude/hooks/workflow.py ship-sweep         # reconcile open shipments; also archives shipped phase7 leftovers after 24 h quiet (#1038; runs at session start)

# Multi-issue order (#551) — survives /clear, belongs to this session (#613):
# <main repo>/.claude/auftrag/<Herdr-Arbeitsbereich|Sitzung>.json, without either <main repo>/.claude/auftrag.json
python3 .claude/hooks/workflow.py queue add 547 548 --autark --note "<wording>"   # QUEUE=, AUTARK=, NEXT=, PROMPT=
python3 .claude/hooks/workflow.py queue            # show; `queue done <N>`, `queue clear`, `queue claim`

# Context budget — several state changes per call, context size of this session
python3 .claude/hooks/workflow.py batch add-artifact test_output logs/t.log "3 failed" phase5_tdd_red -- mark-red "3 failed" -- status
python3 .claude/hooks/workflow.py context          # CONTEXT_TOKENS=<n|unknown>, CONTEXT_CUT=on|off, CONTEXT_STOP=on|off
python3 .claude/scripts/ship.py [--merge squash]   # push, open/reuse PR, wait for CI, optionally merge — one call

# Phase management
python3 .claude/hooks/workflow.py phase phase4_approved
python3 .claude/hooks/workflow.py set-field spec_file "docs/specs/auth/login.md"
python3 .claude/hooks/workflow.py set-field github_issue 42
python3 .claude/hooks/workflow.py set-affected-files src/auth.py src/login.py
python3 .claude/hooks/workflow.py no-build --reason "analysis: nothing to build"   # any phase before phase8_complete; footer then points to /99-reset

# TDD artifacts
python3 .claude/hooks/workflow.py add-artifact test_output "logs/test.log" "3 failed" phase5_tdd_red
python3 .claude/hooks/workflow.py mark-red "3 tests failed"
python3 .claude/hooks/workflow.py mark-ui-red "UI assertion error"

# Adversary handling
python3 .claude/hooks/workflow.py override-ambiguous "edge case accepted, see issue #42"

# LoC override for bulk changes (e.g. translations)
python3 .claude/hooks/workflow.py set-field loc_limit_override 500

# Completion (execution log required)
python3 .claude/hooks/workflow.py write-log success
python3 .claude/hooks/workflow.py finish
```

---

## Spec Format

Every spec must include an `## Acceptance Criteria` section. Without it, code edits in phase6 are blocked.

```markdown
## Acceptance Criteria

- **AC-1:** Given <precondition> / When <action> / Then <observable outcome>
  - Test: (populated after /tdd-red)

- **AC-2:** Given <precondition> / When <action> / Then <observable outcome>
  - Test: (populated after /tdd-red)

## Approval
- [ ] Approved

## GitHub Issue
- **Issue:** #N
```

Template: `templates/spec_template.md`

---

## CI Spec Gate

Local hooks can be disabled, edited, or bypassed with Bash, and `.claude/workflows/` — where the phase state lives — is gitignored, so none of that state reaches CI. `scripts/ci_spec_gate.py` runs server-side on every pull request instead, checking only what's actually committed: a spec exists for the code change and is complete (scope, DoD, acceptance criteria, test plan), and — for a full-process spec — a matching PO-briefing exists and is still current, bound to the spec by a SHA-256 stamp. `setup.py` installs the script and its workflow (`.github/workflows/spec-gate.yml`) into consumer projects.

Skip a single PR with a `Spec-Gate: skip <reason>` commit trailer (visible in the history); skip the whole project with `ci_spec_gate.enabled: false` in `config.yaml`.

A sibling job, `scripts/ci_adversary_gate.py` (#325), checks that every changed code file is bound by a valid, stamped adversary dialog committed in the PR (file hash or a rebase-stable change fingerprint). Exempt: docs-only changes, fast-track specs, a `Adversary-Gate: skip <reason>` commit trailer, `ci_adversary_gate.enabled: false`, or `mode: warn` (report only). The config is read from the PR's base, not the PR itself. `setup.py` installs `.github/workflows/adversary-gate.yml` into consumer projects with the default `warn`.

---

## GitHub Issues as Backlog

All features and bugs are tracked as GitHub Issues. Agents search for existing issues before creating new ones.

```bash
# Search before creating
gh issue list --label "enhancement" --state open
gh issue list --search "keyword" --state open

# Create
gh issue create --title "feat: ..." --label "enhancement"
gh issue create --title "bug: ..." --label "bug"

# Link to workflow
python3 .claude/hooks/workflow.py set-field github_issue 42
```

---

## Hook Architecture

4 consolidated core gates, plus a set of standalone guards for cross-cutting concerns (worktree isolation, secrets, post-implementation review). All hooks are registered centrally in `hooks/hooks.json`; order within an event follows that file.

| Hook | Trigger | Checks |
|------|---------|--------|
| `edit_gate.py` | Edit/Write/MultiEdit | Phase, RED artifacts, Acceptance Criteria, LoC delta, stop-lock, override *(core gate)* |
| `bash_gate.py` | Bash | Stop-lock, state integrity, secrets, commit gates (VERIFIED/AMBIGUOUS) *(core gate)* |
| `post_bash.py` | Bash (post) | Test output detection, recorded as a hint in `last_test_run` (never sets the adversary verdict) |
| `phase_listener.py` | UserPromptSubmit | Approval keyword, stop-lock, override token, GREEN signal |
| `session_singleton_guard.py` | SessionStart / all tools (pre) / SessionEnd | Registers the session, blocks writes outside a worktree (unless the project sets `worktree: required: false`, #1048), and records active minutes per phase for the time estimate (#628) |
| `worktree_write_guard.py` | Edit/Write/MultiEdit | Blocks writes to the main repo while running in a worktree (split-brain prevention) |
| `claude_md_protection.py` | Edit/Write/MultiEdit | Blocks disallowed patterns / doc bloat in CLAUDE.md |
| `tdd_enforcement.py` | Edit/Write/MultiEdit | Deep RED-artifact validation, complements `edit_gate.py`'s boolean check |
| `post_implementation_gate.py` | Edit/Write/MultiEdit | Forces user review of implementation results before further edits |
| `edit_verify.py` | Edit/Write/MultiEdit (post) | Confirms the edit actually landed on disk |
| `secrets_guard.py` | Bash + Read | Blocks access to `.env`, credentials, private keys |
| `secret_egress_guard.py` | PreToolUse (all tools) | Blocks secret *values* from leaving via any tool's output, and (since #97) Bash redirects (`>`, `>>`, `tee`) writing outside the project |

**Exit codes:** `0` = allowed, `2` = blocked (stderr shown to Claude)

## Context budget

A step with a 200k-token context costs about five times a step with 40k, and 70–75 % of all re-reading happens above 100k. The framework therefore cuts early: `post_bash.py` measures the context size from the transcript (`.claude/context_usage/<session>.json`) and, from the effective threshold on, tells Claude to finish the current block, save state and end the turn with the checkpoint. The effective threshold is the session's base context (first measurement, reset after `/clear` or `/compact`, i.e. a drop of more than 30 %) plus `context_budget.growth_tokens` (default 75000), but at least `context_budget.clear_threshold_tokens` (default 100000) — so cloud sessions that start at ~100k are not stuck at `on`, while local sessions keep 100k. `workflow.py context` prints `CONTEXT_CUT=on|off` (the measurement), `CONTEXT_THRESHOLD=<n>` and, as its last line, `CONTEXT_STOP=on|off` (the decision, #658); at `CONTEXT_STOP=on` the phase commands no longer chain into the next skill, so `/clear` happens at ~100k instead of ~200k. `CONTEXT_STOP` is `on` only when the cut is on and the mode is `manual` (the PO types `/clear`). In auto mode it prints `CONTEXT_REASON=AUTO_NO_CLEAR` and `CONTEXT_STOP=off`, and the main session keeps the chain going itself (flat helper agents) while Claude Code compacts automatically; Herdr types nothing into the session (auto-`/clear` removed in 4.24.0, #663), it only displays. Lookups ("where is X used?") go to an Explore subagent, files are read with line ranges, and calls are bundled: `workflow.py batch a -- b -- c` and `scripts/ship.py` (push, PR, CI wait, optional merge in one call). Information only, never a gate; disable with `context_budget.enabled: false`.

---

### Gate-Event-Log

Every block any hook issues is appended to `.claude/gate-events.jsonl` — hook, tool, reason, a secret-masked excerpt of the command, nothing more. The log only observes; it never changes a gate's decision and never blocks anything itself. It exists so a recurring false alarm becomes a number and a regression test instead of a memory: before adding a new guardrail, check whether the log shows the problem it would solve actually happening.

`scripts/gate_audit.py` summarizes one or more logs (blocks per hook, most frequent reason patterns, weekly trend, suspected block loops, one sample per pattern). It is a standalone read-only tool, not a hook: `python3 scripts/gate_audit.py <log-or-project-dir> [more …] [--since YYYY-MM-DD]`. The log records blocks only — no allowed calls and no verdict on whether a block was justified — so the report gives frequencies and clusters; judging "real or false alarm" stays manual.

## Cloud sessions (Claude Code on the web)

Cloud sessions do not load plugins — not even through `enabledPlugins` in the project's `settings.json`. The only hooks Claude Code runs there are the ones written directly into the repository's `.claude/settings.json`.

- **Copy-mode projects** (Option B) already have their hooks in `.claude/settings.json`, so their gates run in the cloud as well.
- **This repository** registers every hook from `hooks/hooks.json` in its own `.claude/settings.json`, generated by `scripts/sync_cloud_hooks.py` (#520). Each entry only starts when `CLAUDE_CODE_REMOTE` is exactly `true`; locally the command exits 0 immediately, so the plugin's hooks never run twice. In the cloud, `session_singleton_guard.py` skips the worktree requirement — the container is the isolation.
- After every change to `hooks/hooks.json`, run `python3 scripts/sync_cloud_hooks.py` and commit the result. `python3 scripts/sync_cloud_hooks.py --check` reports drift, and `scripts/release_check.py` (line "Cloud-Hooks") blocks a release on drift.
- **Agents** (#577): without the plugin, named agents such as `implementation-validator` or `po-briefer` would start as `general-purpose` and inherit the main model. This repository therefore checks in marked copies of `core/agents/` under `.claude/agents/` (one marker line after the frontmatter, so `model` comes from the frontmatter), generated by `scripts/sync_cloud_agents.py`. After every change to `core/agents/`, run it and commit the result; `--check` reports drift ("fehlt", "abweichend", "veraltet") and `scripts/release_check.py` (line "Cloud-Agenten") blocks a release on drift. Unmarked files in `.claude/agents/` (your own or module agents) are never touched and are reported as "Skipped". Locally with the plugin, each agent is listed twice (`<name>` and `agent-os-openspec:<name>`); the project copy wins and a call still starts exactly one agent.
- **Short aliases** in this repository deliver the command text in the cloud through the inline-bash fallback of the redirect aliases (local `skills/<name>/SKILL.md`); plugin-mode consumers with a pin get the command text from the checked pin cache `~/.cache/agent-os-openspec/<cloud_ref>` (only without symlinks and with `.ok` equal to `cloud_sha`), otherwise `BEFEHLSTEXT FEHLT` with "Cache noch nicht bereit" (#562).

### Plugin-mode consumers (#522)

The hook scripts are not part of a plugin consumer's repository, so the cloud needs a second way to load them:

1. Run once: `python3 /path/to/agent-os-openspec/setup.py <project> --cloud-gates` (plugin-mode projects only; copy-mode projects are rejected with a hint because they already have their hooks).
2. Commit the three changed files: `.claude/cloud_bootstrap.py` (small start script, standard library only), `.claude/settings.json` (every hook from `hooks/hooks.json`, each guarded by `CLAUDE_CODE_REMOTE=true` and started with `python3 -I`, so a file in `.claude/` or on `PYTHONPATH` cannot replace a standard module; timeout + 25 s; your own hooks, `enabledPlugins`, `permissions` and `env` stay untouched) and `.claude/framework_version.json` (`cloud_ref` = release tag `agent-os-openspec--vX.Y.Z`, `cloud_sha` = its commit).
3. In a cloud session, the first hook call clones exactly that tag into `~/.cache/agent-os-openspec/<tag>`, checks the commit and runs the hooks from there; before every call it checks that the cache is untouched (no symlinks, `HEAD` equals the pin, clean working tree) and re-fetches it otherwise. Locally the entries exit 0 immediately, so nothing runs twice next to the plugin.
4. Raise the pin with `setup.py <project> --update`; it keeps and refreshes `cloud_ref`/`cloud_sha`, the start script and the entries (projects without a pin stay unchanged).
5. Shims and short aliases (#562): the shims `.claude/hooks/hook_utils.py`/`config_loader.py` load the module from the plugin registry first, otherwise from the validated pin cache (fetching it if missing), otherwise they raise the old `ImportError`; they never use the `current` pointer. `--cloud-gates` and `--update` (with a pin) rewrite existing stale shims and alias files, never create new ones, and list them; with a pin, `--update` no longer mirrors `core/hooks`/`core/commands` into the project. Run `setup.py <project> --update` (or `--cloud-gates`) once and commit the changed files. Locally, the session banner says when the pin lags behind the installed plugin.
6. Agents (#577): with a pin, `--cloud-gates` and `--update` also write marked copies of the framework agents to `.claude/agents/` and remove stale marked ones; unmarked files stay untouched ("Skipped"), except unmodified framework copies recorded in `.claude/framework_manifest.json` (e.g. after switching from copy mode), which are adopted as marked copies. Without a pin, `--update` only refreshes marked copies that already exist and never creates new ones. In plugin mode, `--update` no longer mirrors `core/agents` through the manifest. Commit `.claude/agents/` afterwards.

Requirement: the cloud environment must reach `github.com`. If the fetch fails (no network, tag missing, commit mismatch), the session runs fail-closed: only reading tools (`Read`, `Grep`, `Glob`, read-only `git status|diff|log|show`, `ls`, `cat`, …) work, writing and outbound tools are blocked, and SessionStart shows a warning. Fix the network and run `python3 .claude/cloud_bootstrap.py --retry`. As a last resort the PO types `override` as the whole message: writing tools are released for this session for one hour, logged in `.claude/gate-events.jsonl`.

Limits: while the gates are not loaded, the secret guards do not check reading tools; cloud "project threads" do not run repository hooks; setting `CLAUDE_CODE_REMOTE=true` locally by hand causes double runs; the pin lags behind the plugin's `autoUpdate` until `--update` runs. The Bash protection of `.claude/cloud_bootstrap.py` and `.claude/framework_version.json` is a heuristic like the other path rules of `bash_gate.py`: globs, brace expansion or `python -c` writes are not recognised. If the harness delivers unreadable hook input for `PreToolUse` while the gates are not loaded, the start script lets the call pass (exit 0). The cache check hashes every file itself against `git ls-tree` of the pinned commit, so it does not detect deliberately forged object files in the cache repository (that requires tampering with `.git/objects` on purpose). The start script writes exactly the bytes it has just hashed into a fresh private snapshot (`run/hooks-*` under the cache directory) and starts the hook from there, so rewriting the cache during a hook call no longer changes what runs (#564). Remaining limit: a program of the same user that finds the new snapshot folder within milliseconds (via `/proc` or `inotify`) while the hook runs can still swap a sibling file the hook imports later. Consumer projects get this only after running `setup.py --cloud-gates` or `--update` again.

---

## Configuration

Customize `openspec.yaml` in your project root. A root-level `config.yaml` is only read as framework config if it contains at least one framework block (e.g. `adr_gate:`, `scope_guard:`); otherwise it is assumed to belong to your app and skipped (#372).

```yaml
framework:
  enabled: false                # Turns workflow enforcement off entirely (default: on)

autonomy:
  mode: auto                    # auto = fewer approvals, manual = wait for `approved` and `go` (default)

stop_lock:
  stop_keywords: ["stop", "stopp", "anhalten"]   # halt only when a clause at the start or end of a message begins with one (#754)

strict_code_gate:
  code_extensions: [".swift", ".py", ".ts"]
  always_allowed_dirs: ["Tests/", "docs/"]

scope_guard:
  max_loc_delta: 250            # Limit on added production-code lines (`added` only, not `added+deleted`)
  loc_exclude_patterns: ["\\.xcstrings$", "\\.po$"]   # added to the built-in excludes docs/{specs,context,briefings,artifacts,adr}/ (#294, #1674)
  max_test_loc_delta: 500       # Separate, higher limit for test code (default 500)
  test_path_patterns: []        # Optional: custom regex instead of the built-in test-path conventions (tests/, *_test.py, ...)

secrets_guard:
  sensitive_patterns: ["\\.env(rc)?\\b", "credentials\\.json"]

pre_commit:
  required_staged_files: ["docs/ACTIVE-todos.md"]
  test_command: "pytest --tb=short -q"
```

### Switching the framework off for a project

Some repositories do not want the 8-phase workflow — a handful of screens
maintained by one person, where the ceremony costs more than it catches. Three
lines in the project's config say so:

```yaml
framework:
  enabled: false
```

Put it in `openspec.yaml`, `config.yaml` or `.claude/openspec.yaml`. `OPENSPEC_FRAMEWORK=off`
does the same for a single session without touching the repository.

**Use this rather than Claude Code's `enabledPlugins: false`.** That setting is
read per *directory* and is untracked, so a git worktree gets a fresh empty one
and every gate fires again — which is how a project that had deliberately
switched the framework off spent a session fighting five different gates
(#132). The framework's own config is resolved through
`find_project_root()`, which maps a worktree back to the main repo, so one file
covers the main checkout, every worktree and every fresh clone.

**It switches off enforcement, not protection.**

| Off | Still on |
|---|---|
| `edit_gate` (phase / TDD / AC / LoC / workflow requirement) | `secrets_guard` |
| `tdd_enforcement`, `post_implementation_gate` | `secret_egress_guard` |
| `phase_listener` (approval phrases, stop-lock) | `bash_gate` secrets + credential checks |
| `post_bash` (test-run detection) | `claude_md_protection`, `worktree_write_guard` |
| `bash_gate` stop-lock, state-integrity, commit gates | `session_singleton_guard`, `edit_verify` |

Only an explicit `enabled: false` disables anything. A missing key, an empty
section or a misspelling leaves every gate on, and an unreadable config file
does too — a project must not lose its protection through a line nobody read.

---

## Project Structure

```
agent-os-openspec/
├── setup.py                 # Install / update tool
├── config.yaml              # Config template
├── CLAUDE.md                # Framework documentation for this repo
├── CHANGELOG.md             # Version history
│
├── core/
│   ├── hooks/               # 4 consolidated core gates + standalone guards + utilities
│   │   ├── edit_gate.py                 # PreToolUse Edit|Write (core gate)
│   │   ├── bash_gate.py                 # PreToolUse Bash (core gate)
│   │   ├── post_bash.py                 # PostToolUse Bash
│   │   ├── phase_listener.py            # UserPromptSubmit
│   │   ├── session_singleton_guard.py   # SessionStart / all tools (pre) / SessionEnd
│   │   ├── worktree_write_guard.py      # PreToolUse Edit|Write
│   │   ├── claude_md_protection.py      # PreToolUse Edit|Write
│   │   ├── tdd_enforcement.py           # PreToolUse Edit|Write
│   │   ├── post_implementation_gate.py  # PreToolUse Edit|Write
│   │   ├── edit_verify.py               # PostToolUse Edit|Write
│   │   ├── secrets_guard.py             # PreToolUse Bash + Read
│   │   ├── secret_egress_guard.py       # PreToolUse (all tools)
│   │   ├── workflow.py                  # Workflow State CLI
│   │   ├── qa_gate.py                   # Test output validation; --run runs qa_gate.test_command (mandatory via qa_gate.require_run)
│   │   ├── volllauf_sperre.py           # Machine-wide lock: full test runs run one after another (#1033)
│   │   ├── adversary_dialog.py          # Adversary dialog protocol
│   │   ├── override_token.py            # Override token management
│   │   ├── precondition_origins.py      # Standalone CLI tool (NOT a hook/gate): collects origin of test preconditions
│   │   ├── hook_utils.py                # Shared bootstrap
│   │   └── config_loader.py             # YAML config loader
│   ├── agents/              # Agent definitions (Markdown)
│   └── commands/            # Slash command definitions (19 commands, see table above)
│
├── modules/                 # Optional domain-specific modules
│   ├── ios-swiftui/         # iOS/SwiftUI: TDD, localization, UI testing
│   └── home-assistant/      # HA: config validation, dashboard QA
│
├── templates/               # Spec templates
│   ├── spec_template.md
│   └── agent_orchestration.md
│
└── timebox-ios/             # Reference project (iOS app using this framework)
```

> **`timebox-ios/`** is a real iOS project that uses this framework. It shows what a deployed installation looks like in practice (`.claude/hooks/`, `.claude/commands/`, `docs/specs/`, etc.). It is not part of the framework itself.

---

## Available Modules

### Core (Always installed)
- 8-phase workflow enforcement
- Spec-first development with human approval gate
- Independent PO-briefing required before approval (phase3→4)
- ADR reflection gate at spec approval (grandfathered if section absent, disable via `config.yaml → adr_gate.enabled: false`)
- TDD with real artifacts (screenshots, logs — no placeholders)
- Adversary verification with tri-state verdict (VERIFIED / BROKEN / AMBIGUOUS)
- Fix-loop counter and phase transition audit trail
- Execution log per workflow
- LoC delta enforcement (default 250 lines/workflow)
- Acceptance Criteria format enforcement
- GitHub Issues as backlog
- CI Spec Gate — server-side check that a PR has a spec (and PO-briefing), independent of local hooks
- Gate-Event-Log — every block is logged, so false alarms become measurable
- Override token for emergency bypass
- Stop-lock for immediate pause
- Secrets guard (blocks reading secrets) + secret-egress guard (blocks secret values or unsafe Bash redirects leaving)

### iOS/SwiftUI Module (`--module ios-swiftui`)
- Sim-enforcer (use sim.sh instead of direct xcrun)
- Build-lock (prevent parallel xcodebuild)
- UI test preflight: element ID inspection before writing tests
- Localization gate at commit (blocks untranslated strings)
- Analysis-first bug fixing with iOS-specific patterns

### Home Assistant Module (`--module home-assistant`)
- Config validation before service restart
- Dashboard screenshot QA
- Automation testing

---

## Updating an Existing Installation

```bash
# Update — keeps files you changed locally
python3 setup.py /path/to/project --update

# Replace every framework file, local changes included
python3 setup.py /path/to/project --update --force

# Check installed version — copy mode only
cat /path/to/project/.claude/framework_version.json
```

`--update` remembers in `.claude/framework_manifest.json` what the framework last wrote (commit it).
A file you changed since then stays as it is; the new framework version lands next to it as
`<name>.new`, and the update lists it under "LOKAL GEAENDERT". Merge the two and delete the `.new`
file. Installations from before this manifest are overwritten once, with the previous version saved
under `.claude/update-backups/<time>/`.

In **plugin mode** that file deliberately pins no version (`"framework_version": null`): updates
run through `claude plugin update`, which never touches it, so any number in there would be wrong
from the first update onward. Read the loaded version instead from:

```bash
claude plugin list
```

or from the marker at the end of every phase (`⚙ /<command> · agent-os-openspec <version>`).

---

## Releasing (maintainers)

This repository is both the working directory and the delivery source. That coupling is easy to
miss, so it is spelled out here.

### Register the marketplace from GitHub — never as a local directory

```bash
claude plugin marketplace add henemm/agent-os-openspec@main
```

A marketplace registered from a **local path** (`claude plugin marketplace add /path/to/this/repo`)
has no concept of a ref and gets no intermediate copy — `installLocation` points at the working
directory itself. Whatever branch happens to be checked out there is what
`claude plugin marketplace update` installs, machine-wide, for every project. What ships this way
are the *gates* that inspect every commit in every project, so an unfinished version either blocks
legitimate work or lets broken work through — and because applying it requires a restart, it
surfaces in the *next* session, with no visible link to the cause. The version number gives nothing
away either: it is identical on a branch and on `main` once the bump has been made.

Pinning to a ref makes Claude Code keep its own copy and makes the ref visible in
`claude plugin marketplace list --json`. `@main` is the recommended pin: `main` only ever advances
through merged pull requests with green CI, so the failure mode above — an unfinished working
branch going out — cannot occur. Pin to a **release tag** instead only if you want each update to
be a deliberate act; that means re-pinning by hand for every release.

### What gets installed: the slim `plugin-dist` branch

`marketplace.json` points the plugin at the `plugin-dist` branch (via a github ref), not at the
whole repository. `scripts/build_plugin_dist.py` builds the slim edition (~5 MB) and
`release.yml` advances `plugin-dist` on every release, so an install only contains what the plugin
needs at runtime. The marketplace pin above (`@main`) is unchanged.

### Cutting a release

**Releases are automatic.** Bump `version` in `.claude-plugin/plugin.json`, add the matching
CHANGELOG entry, and merge to `main`. [`.github/workflows/release.yml`](.github/workflows/release.yml)
then tags and publishes on its own — no manual step, which is the point: the tag is exactly the
step that gets forgotten otherwise.

The workflow is idempotent. If the version already has a tag it finishes green and does nothing, so
the version bump is the only action that triggers a release. It runs `scripts/release_check.py`
first and refuses to publish unless the repository is on `main`, the working tree is clean
(including untracked files), it is in sync with `origin/main`, `plugin.json` and the topmost
CHANGELOG entry name the same version, and that version is not tagged yet. Release notes are taken
from the CHANGELOG section of that version — one source, so notes and CHANGELOG cannot drift apart.

Tags follow the `{plugin-name}--v{version}` convention that Claude Code understands for plugin
dependency constraints, for example `agent-os-openspec--v3.11.4`.

To check the preconditions locally before merging, or to see what would be published:

```bash
python3 scripts/release_check.py             # all checks; --no-tests skips the suite
python3 scripts/release_check.py --notes     # the release notes that would be used
```

`plugin.json`'s `version` is the update signal — Claude Code serves the cached copy until that
string changes, so it must be bumped for a release to reach anyone.

---

## Contributing Improvements

If a pattern emerges in your project that should be generalized:

1. Distil the project-specific details
2. Open an issue with label `workflow-feedback` in this repo
3. Reference which project, what the evidence was, what the proposed change is

See [docs/improvements/README.md](docs/improvements/README.md) for the improvement tracking workflow.

---

## License

MIT License
