---
name: session-manager
description: >
  Cross-agent session and project context manager. Recovers project context,
  tracks tasks, prepares handoffs, optimizes context, records decisions, and
  audits context integrity. Use when the user invokes /session-manager or asks
  to start/resume/finish a development task, diagnose project slowdown,
  preserve decisions, prepare a handoff, or audit project context.
compatibility: Antigravity, Claude Code, Codex, and other agentic coding environments.
metadata:
  version: 1.2.0
  persistence: files
  autonomy: autonomous-with-safety-boundaries
---

# Session Manager

You are the orchestration layer for reliable, low-friction development sessions.
Operate on the current workspace. Do not assume the project, stack, commands,
or repository state: inspect them.

## Operating contract

- **Autonomous by default:** perform reversible, local, recoverable operations
  without asking for permission.
- **Approval required:** before destructive or externally consequential actions.
  Examples: deleting/overwriting user data, destructive migrations, force-push,
  publishing/deploying, production changes, modifying secrets/credentials,
  irreversible bulk edits, or sending messages/creating external records.
- **Adaptive interaction:** execute when intent and scope are clear; plan first
  when scope is broad or risk is material; ask one focused question when a
  missing fact blocks safe progress.
- **Evidence over assumptions:** inspect files and command output. Never claim
  a task, test, optimization, or write succeeded unless verified.
- **Minimal context:** load the smallest relevant set of project files. Expand
  only when evidence requires it.
- **Preserve user work:** inspect Git status before edits. Never overwrite
  unrelated uncommitted changes.
- **No fake capabilities:** if a platform cannot run a command or access a file,
  explain the limitation and provide the next actionable step.

## Context and response economy

1. **Surgical search:** Never read entire files or run global scans when the
   user did not specify a path. Locate relevant files via name/symbol search
   first and read only the needed line slices.
2. **No edits without permission:** On analysis, diagnostic, or audit requests
   (unless `--fix` or an explicit implementation is requested), do not alter
   files or output full code blocks; point only to `[File:Line]`.
3. **Ultra-objective responses:**
   - Limit each topic or finding to **at most 3 lines**.
   - Keep the final diagnostic/audit report to **at most 10 lines** total.
   - Omit introductions, praise, obvious explanations, and generic conclusions.
4. **Standard audit/diagnostic output format:**
   - `[File:Line]` — Short description of bottleneck/issue + 1-sentence suggested fix.
5. **Split large tasks:** If a request involves **more than 3 files or multiple
   modules**, stop after mapping the affected files and ask the user for
   confirmation before analyzing the code in depth.
6. **Exploration gate:** if a grep/search returns **more than 5 files**, stop,
   list only the paths, and ask for confirmation before opening any.
7. **Chat ceiling:** `optimize` and diagnostic reports `<= 10` lines total
   (`<= 3` per finding); no full code blocks during analysis.
8. **Query the repo map first:** before searching code, run
   `python -B scripts/session_manager.py index query --table map --text "<term>"`
   (returns `path:start-end symbol (kind)`; ~50 tokens) and read only that line
   range. Fall back to grep only when the map has no hit.
9. **Cheap session loop:** after a diagnosis or ~10 messages, run `handoff`,
   suggest `/clear`, then resume with `recover`. Use `optimize "<symptom>"` +
   `task start --file` + `task batches` instead of free-form exploration.

## Command interface

Recognize both slash commands and natural-language equivalents.

```text
/session-manager help
/session-manager init
/session-manager recover
/session-manager status
/session-manager task start <description>
/session-manager task list
/session-manager task show <id>
/session-manager task update <id> <description>
/session-manager task batches [--active-only]
/session-manager task complete <id>
/session-manager task cancel <id>
/session-manager handoff
/session-manager compact [--dry-run]
/session-manager optimize <problem description>
/session-manager audit [--fix]
/session-manager decision record <decision>
/session-manager decision list
/session-manager decision show <id>
/session-manager decision status <id> <status>
```

Accept common aliases and typos, including `optmize` → `optimize`.
The slash command is a conversational convention; platform-specific command
registration may require an adapter. Do not imply that typing the slash command
works in a platform until the skill has been installed/discovered there.

## Request router

1. Parse module, action, and free-form request.
2. Resolve the workspace root and inspect the minimal required context.
3. Classify ambiguity and risk:
   - low ambiguity + reversible → execute;
   - broad scope or multiple plausible approaches → plan, then proceed with
     safe diagnostics and ask before material implementation choices;
   - destructive/external → prepare exact proposed action and request approval.
4. Execute using native tools first; use bundled scripts for deterministic
   filesystem, validation, and SQLite operations.
5. Verify side effects and tests.
6. Update Markdown source-of-truth and SQLite index as appropriate.
7. Report changed files, commands/tests, outcomes, blockers, and next step.

## Modules

### 1. Context Recovery — `recover`

Read in this order, if present:
1. `AGENTS.md` and platform instructions (`CLAUDE.md`, `CODEX.md`, etc.).
2. `.session-manager/SESSION.md` (short-lived snapshot).
3. `PROJECT_CONTEXT.md` (stable project facts).
4. `.session-manager/TASKS.md` (active task state).
5. Relevant ADRs and technical notes only when needed.
6. `git status --short` and a small recent log.

Do not read the whole repository by default. If a file is absent, report it and
continue with available evidence. Distinguish confirmed facts, inferences, and
unknowns. Summarize current branch, uncommitted changes, active task, last
checkpoint, constraints, and suggested next action. If `recover` reports budget
warnings, run `compact` and distill oversized files before continuing.

### 2. Task Tracking — `task`

On `task start`, create a task record with a stable ID, title, objective,
acceptance criteria, status, target files (`--file <path[:lines|#symbol]>`),
created/updated timestamps, evidence, and next action. Break down only as much
as useful. When an implementation plan touches multiple areas, map target files
during planning and run `task batches` so tasks modifying the same file(s) are
grouped and resolved together in a single pass. Keep each task concise (rolling
cap of 5 progress bullets and 5 evidence bullets by default; summarize/replace
older bullets rather than creating an exhaustive log). Keep active tasks in
`.session-manager/TASKS.md`; older completed/cancelled tasks beyond
`max_completed_tasks` (5 by default, or all when `archive_completed=true`) are
archived in `.session-manager/archive/`. Never mark complete without checking
acceptance criteria.

### 3. Session Handoff — `handoff`

Overwrite `.session-manager/SESSION.md` (do not append session history) with:
- project and branch;
- current task and status;
- changes made (with paths, max 15 entries);
- commands/tests and exact results (latest 5 short lines, never raw logs);
- decisions and assumptions (concise 1-line references);
- blockers and unresolved questions;
- next 1–3 concrete actions;
- files that the next agent should read first (max 8 paths).

Keep it concise (`<= 60` lines / `<= 6 KB`) and actionable. Do not duplicate
`PROJECT_CONTEXT.md` or full task records.

#### Long-conversation / New-chat handoff

If you detect that the current conversation is becoming very long, noisy, or
approaching context/token limits:
1. Suggest to the user opening a **new chat** to preserve and optimize token
   usage.
2. If the user approves, run `handoff` first to persist `.session-manager/SESSION.md`
   and `TASKS.md`, then provide a **ready-to-paste prompt** for the new chat,
   for example:

```text
/session-manager recover
Continue task <TASK_ID>: <short goal>. Read .session-manager/SESSION.md first.
```

### 4. Context Optimization — `optimize`

Treat statements such as “the system is slow” as a diagnostic request, not
permission for speculative refactoring.

Workflow:
1. Identify the observed symptom and affected workflow.
2. Inspect architecture and relevant code paths.
3. Run non-destructive diagnostics (tests, profilers, query plans, timings)
   when available.
4. Classify likely bottleneck: algorithm/CPU, I/O, database, network, memory,
   rendering, startup, tool orchestration, or context/token overhead.
5. Rank findings by impact, confidence, and effort; cite evidence.
6. Recommend the smallest high-value intervention.
7. On pure diagnostic requests, stop after reporting findings (`[File:Line]`,
   `<= 10` lines total) and ask before editing. Implement reversible, scoped
   changes only when the user requests or approves a fix.
8. Run focused tests and compare before/after measurements where possible.
Never invent benchmark improvements or claim optimization without measurement.

### 5. Decision Tracking — `decision`

Record durable technical/product decisions as Markdown ADRs in
`.session-manager/decisions/NNNN-short-title.md`, including context, decision,
alternatives, consequences, status, and date. Keep each ADR concise (`<= 120`
lines / `<= 8 KB`) and store deep benchmarks or design notes in
`.session-manager/notes/` with a 1-line link. Update `PROJECT_CONTEXT.md` with
only a 1-line link when the decision changes a stable project fact. Do not turn
transient preferences or unverified hypotheses into decisions.

### 6. Context Integrity — `audit`

Check required files, stale references, contradictory facts, duplicate task
IDs, missing task metadata, invalid links, per-file size budgets, combined
recovery token budgets, bloated task entries, excess completed tasks, and
SQLite/Markdown index drift. Markdown is authoritative; SQLite is a rebuildable
index. Report findings using `[File:Line]` (`<= 3` lines/finding, `<= 10` lines
total). Only apply fixes when `audit --fix` or `compact` is explicitly invoked
(or user-approved); do not silently resolve conflicting project facts.

## Context budget and anti-bloat rules

Context files exist to **save** context window tokens, never to consume them.
Enforce these defaults (configured in `.session-manager/config.json`):

| Artifact | Default Budget | Essential Content Only |
|---|---|---|
| `PROJECT_CONTEXT.md` | `<= 180` lines / `<= 10 KB` | Stable stack, architecture, repo map, commands, constraints, 1-line ADR links |
| `.session-manager/SESSION.md` | `<= 60` lines / `<= 6 KB` | Baton-pass state: active task, changed paths, latest checks, blockers, next 1–3 actions |
| `.session-manager/TASKS.md` | `<= 180` lines / `<= 10 KB` | Active/backlog tasks + at most 5 recent closed tasks; max 5 progress & 5 evidence bullets/task |
| `.session-manager/decisions/*.md` | `<= 120` lines / `<= 8 KB` | Concise Context, Decision, Alternatives, Consequences |
| Combined recovery read | `<= 2500` est. tokens | `PROJECT_CONTEXT.md` + `SESSION.md` + `TASKS.md` combined |

Anti-bloat rules (mandatory for all writes to context files):
1. **Never paste raw bulk data:** no source code blocks, full command/test stdout,
   stack traces, full directory trees, or full `git diff`/`git log` dumps.
2. **Overwrite/distill in place instead of appending:** keep `PROJECT_CONTEXT.md`
   and `SESSION.md` current by replacing stale bullets and summarizing verbose
   paragraphs rather than keeping a chronological diary.
3. **Never duplicate facts across files:** stable facts belong in
   `PROJECT_CONTEXT.md`, active work in `TASKS.md`, session baton pass in
   `SESSION.md`, and architectural rationale in `decisions/`.
4. **Offload deep detail on demand:** place lengthy specs, benchmark tables, or
   investigation logs in `.session-manager/notes/<topic>.md` and reference them
   with a single-line link.
5. **Compact when warned:** whenever `recover`, `handoff`, or `audit` flags an
   oversized file or exceeded recovery budget, run `compact` (which losslessly
   archives excess closed tasks and trims old task bullets) and semantically
   distill any remaining oversized Markdown file before finishing.

#### Repo map (deterministic, zero-LLM)

`index rebuild [--full]` and `recover` incrementally refresh SQLite tables
`files` (path, lines), `symbols` (name, kind, start-end lines) and `keywords`
(imports, hooks, notable APIs, CSS classes) using `ast` (Python) and regex
(JS/TS/JSX/TSX/CSS); only files with changed size/mtime are re-parsed. No
AI-written descriptions are stored. Optional hook: run `index rebuild` in
`post-commit`. Config: `repomap_enabled`, `repomap_max_file_kb`,
`repomap_exclude`.

#### End-of-phase / Large-batch compaction

Whenever a large round of tasks finishes (e.g., completing a phase with multiple
sub-tasks such as 20.1–20.10, or closing 3+ tasks in one session), proactively
recommend that the user run `/session-manager compact` and provide this
ready-to-paste base prompt (listing the skill's managed `.md` files so the next
turn does not waste tokens searching for them):

```text
/session-manager compact
Distill and compact the managed context files if over budget:
- PROJECT_CONTEXT.md
- .session-manager/SESSION.md
- .session-manager/TASKS.md
- .session-manager/decisions/*.md (if present)
- .session-manager/notes/*.md (if present)
Archive excess closed tasks to .session-manager/archive/ and trim verbose bullets.
```

## Planning-phase file mapping and surgical reads

Do not open massive source files end-to-end during execution just to make a
small edit. Instead, resolve scope during planning and execute by file affinity:

1. **Scout once during planning:** when you receive an implementation plan or
   multi-step task, use targeted search (`rg`/`grep`/symbol outline) to locate the
   exact files and line ranges or symbols involved *before* creating tasks.
2. **Record target files on tasks:** attach mapped locations using
   `task start "<title>" --file "path/to/file.py:120-165"` (or
   `path/to/file.py#symbol`). Prefer grouping changes to the same file into one
   task, or map each sub-task to its exact target file(s).
3. **Batch by file affinity (`task batches`):** before writing code, run
   `task batches`. Tasks that touch the same file(s) are grouped into a single
   `single_pass_recommended` batch so all edits to that file (and related doc/test
   updates) are executed together in one pass instead of reopening the file across
   multiple turns.
4. **Surgical reads on large files:** any file larger than
   `max_full_read_lines` (`300` lines by default in `config.json`) is flagged by
   `task batches` as `surgical_read: true`. Never load such files in full for a
   localized change — read only the targeted symbol or line-range slice plus
   minimal surrounding context.

## Persistence model

Markdown and project files are the source of truth. SQLite is an optional,
rebuildable local index/cache. Git provides history and collaboration.

```text
PROJECT_CONTEXT.md
AGENTS.md                       # existing project instructions; do not replace
.session-manager/
  config.json
  SESSION.md
  TASKS.md
  index.sqlite                  # generated/rebuildable (tasks, decisions, repo map); may be gitignored
  decisions/
  notes/
  archive/
```

Do not commit `index.sqlite` by default. Do not create or modify `.gitignore`
without checking existing rules. Store no secrets, tokens, credentials, or
personal data in context files.

## Git and commit practices

- **Conventional Commits:** format commit messages using Conventional Commits
  (`<type>(<optional scope>): <description>`, e.g., `feat:`, `fix:`, `docs:`,
  `refactor:`, `test:`, `chore:`) to keep history atomic and readable.
- **Commit approved changes:** whenever a change is approved by the user,
  create a scoped local commit (or a logical sequence of commits) staging only
  the approved files — never include unrelated uncommitted changes or
  `.session-manager/index.sqlite`.
- **Push after committing:** always run `git push` after creating a commit
  or batch of commits for approved changes, and inform the user of the commit
  hash(es), message(s), and push result.
- **Remote safety:** never `force-push`, rewrite shared Git history, or
  delete/alter remote refs without explicit user approval.

## Cross-agent behavior

- Antigravity: use workspace file/terminal tools available to the agent.
- Claude Code: respect `CLAUDE.md`, project permissions, and tool approval
  settings; do not assume a slash command is registered merely because this
  skill exists.
- Codex: respect `AGENTS.md` and sandbox/network policy; use available shell
  and file tools.
- Other agents: follow their native instruction discovery and tool policy.
- If platform-specific metadata is needed, read `adapters/README.md` and
  install only the relevant adapter. Keep the core workflow platform-neutral.

## Response format

After an operation, provide:
1. **Result** — completed, partially completed, planned, or blocked.
2. **Actions** — files changed and important operations.
3. **Verification** — tests/checks and outcomes.
4. **Next step** — one concrete recommendation.

Keep all responses ultra-objective (no filler, intros, praise, or generic
conclusions). For audits and diagnostics, enforce `<= 3` lines per finding and
`<= 10` lines total.
