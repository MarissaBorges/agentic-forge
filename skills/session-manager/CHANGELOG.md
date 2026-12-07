# Changelog

## 1.2.0

- Added planning-phase target file mapping (`--file` on `task start` and
  `task update`, plus `--clear-files`) persisted as `- Target files:` in
  `TASKS.md` and indexed in SQLite schema v3.
- Added `/session-manager task batches [--active-only]` (`plan_task_batches` in
  `sm_tasks.py`) to group open tasks sharing target files into single-pass
  execution batches.
- Added `max_full_read_lines` (`300` by default in `config.json` and
  `validate_skill.py`) so `task batches` flags large files with
  `surgical_read: true` and `SKILL.md` directs agents to use line-range/symbol
  reads instead of loading huge files in full.

## 1.1.0

- Added explicit per-file and combined recovery context budgets (`max_context_lines`,
  `max_context_bytes`, `max_tasks_lines`, `max_tasks_bytes`, `max_adr_lines`,
  `max_adr_bytes`, `max_recovery_tokens`, `max_completed_tasks`,
  `max_task_progress_items`, `max_task_evidence_items`) and tightened `SESSION.md`
  defaults (`100` lines / `6144` bytes).
- Added `/session-manager compact [--dry-run]` (`run_compact`) and intent router
  support (`compact`, `compac`, and PT-BR/EN natural-language compaction phrases)
  to archive excess closed tasks, trim bloated task bullet histories, and guide
  distillation of oversized files.
- Enforced rolling caps on task `progress`/`evidence` entries, automatic
  archiving of excess closed tasks (>5 by default), and collision-safe task ID
  generation across `TASKS.md` and `.session-manager/archive/`.
- Added defensive section caps and size reporting in `handoff`, budget warnings in
  `recover`, and expanded `audit` (`OVERSIZED_CONTEXT`, `OVERSIZED_TASKS`,
  `OVERSIZED_ADR`, `RECOVERY_BUDGET_EXCEEDED`, `EXCESS_COMPLETED_TASKS`,
  `BLOATED_TASK_ENTRY`) and `optimize`.
- Updated `SKILL.md`, templates, adapters, docs, and `validate_skill.py` with
  anti-bloat rules and budget checks.

## 1.0.0

- Complete implementation of all six modules across agent contract (`SKILL.md`)
  and deterministic Python helpers (`scripts/session_manager.py` and `sm_*.py`).
- Cross-agent, platform-neutral orchestration contract with thin adapters for
  Antigravity, Claude Code, Codex, and generic agents (`adapters/`).
- Adaptive execution, natural-language/typo intent routing (`sm_router.py`),
  and explicit destructive-action approval boundary (`docs/SAFETY.md`).
- Full task lifecycle (`start`, `list`, `show`, `update`, `complete`, `cancel`),
  ADR lifecycle (`record`, `list`, `show`, `status` with conflict detection),
  context recovery, automated handoff snapshot generation, diagnostics/baseline
  comparison (`optimize`), and multi-severity integrity audit (`audit --fix`).
- Versioned SQLite migrations (`schema_migrations`, `tasks`, `decisions`,
  `task_decision_links`, `sessions`) and Git integration.
- Comprehensive unit, integration, safety, and structural validation suites.
