import json
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parents[1] / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import session_manager as sm  # noqa: E402
from sm_core import find_workspace_root, resolve_paths  # noqa: E402
from sm_db import LATEST_SCHEMA_VERSION, ensure_schema, get_schema_version  # noqa: E402
from sm_router import route_request  # noqa: E402

CLI = SCRIPTS_DIR / "session_manager.py"


def _run_cli(cwd: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-B", str(CLI), "--workspace", str(cwd), *args],
        cwd=cwd,
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )


class FullModulesIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_workspace_discovery_and_custom_config_prefix_and_archive(self):
        res = _run_cli(self.root, "init")
        self.assertEqual(res.returncode, 0, res.stderr)

        cfg_path = self.root / ".session-manager" / "config.json"
        cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
        cfg["task_id_prefix"] = "AGY"
        cfg["archive_completed"] = True
        cfg_path.write_text(json.dumps(cfg, indent=2), encoding="utf-8")

        nested = self.root / "src" / "pkg"
        nested.mkdir(parents=True)
        self.assertEqual(find_workspace_root(nested), self.root.resolve())

        r_start = _run_cli(
            self.root,
            "task",
            "start",
            "Ship modular CLI",
            "--criterion",
            "Tests pass",
            "--json",
        )
        self.assertEqual(r_start.returncode, 0, r_start.stderr)
        task = json.loads(r_start.stdout)
        self.assertTrue(task["id"].startswith("AGY-"))

        # Must block completion while criterion is unchecked.
        r_fail = _run_cli(self.root, "task", "complete", task["id"])
        self.assertEqual(r_fail.returncode, 1)

        # Check criterion, add progress/evidence, and complete -> should archive.
        self.assertEqual(
            _run_cli(
                self.root,
                "task",
                "update",
                task["id"],
                "--progress",
                "Implemented CLI",
                "--check-criterion",
                "1",
            ).returncode,
            0,
        )
        r_done = _run_cli(
            self.root,
            "task",
            "complete",
            task["id"],
            "--evidence",
            "unittest ok",
            "--json",
        )
        self.assertEqual(r_done.returncode, 0, r_done.stderr)
        done_payload = json.loads(r_done.stdout)
        self.assertTrue(done_payload["completed"])
        self.assertIsNotNone(done_payload["archived"])
        self.assertTrue(Path(done_payload["archived"]).exists())

    def test_task_blockers_cancel_and_sqlite_v1_migration(self):
        _run_cli(self.root, "init")
        db_path = self.root / ".session-manager" / "index.sqlite"
        # Simulate legacy v1 database without schema_migrations.
        with closing(sqlite3.connect(db_path)) as conn, conn:
            conn.executescript(
                """
                CREATE TABLE tasks (
                  id TEXT PRIMARY KEY, title TEXT NOT NULL, status TEXT NOT NULL,
                  created_at TEXT, updated_at TEXT, source_path TEXT NOT NULL
                );
                CREATE TABLE decisions (
                  id TEXT PRIMARY KEY, title TEXT NOT NULL, status TEXT, source_path TEXT NOT NULL
                );
                """
            )
        ver = ensure_schema(db_path)
        self.assertEqual(ver, LATEST_SCHEMA_VERSION)
        self.assertEqual(get_schema_version(db_path), LATEST_SCHEMA_VERSION)

        t1 = json.loads(_run_cli(self.root, "task", "start", "Blocked task", "--json").stdout)
        _run_cli(self.root, "task", "update", t1["id"], "--blocker", "Waiting on API spec")
        blocked = json.loads(_run_cli(self.root, "task", "list", "--blocked", "--json").stdout)
        self.assertEqual(len(blocked["tasks"]), 1)
        self.assertEqual(blocked["tasks"][0]["status"], "blocked")

        self.assertEqual(_run_cli(self.root, "task", "cancel", t1["id"], "--reason", "Superseded").returncode, 0)
        q_rows = json.loads(_run_cli(self.root, "index", "query", "--table", "tasks", "--json").stdout)
        self.assertEqual(q_rows["rows"][0]["status"], "cancelled")

    def test_decisions_conflicts_supersedes_and_context_update(self):
        _run_cli(self.root, "init")
        t1 = json.loads(_run_cli(self.root, "task", "start", "Storage design", "--json").stdout)

        r1 = _run_cli(
            self.root,
            "decision",
            "record",
            "Use SQLite local cache",
            "--context",
            "Need fast local queries",
            "--decision",
            "Use SQLite index rebuilt from Markdown",
            "--task",
            t1["id"],
            "--json",
        )
        self.assertEqual(r1.returncode, 0, r1.stderr)
        p1 = json.loads(r1.stdout)
        self.assertEqual(p1["decision"]["id"], "0001")
        self.assertTrue(p1["context_updated"])
        ctx_text = (self.root / "PROJECT_CONTEXT.md").read_text(encoding="utf-8")
        self.assertIn("ADR-0001", ctx_text)

        # Overlapping active ADR without supersedes triggers conflict warning.
        r2 = _run_cli(
            self.root,
            "decision",
            "record",
            "SQLite local cache encryption",
            "--decision",
            "Use SQLite local cache with custom pragmas",
            "--json",
        )
        p2 = json.loads(r2.stdout)
        self.assertTrue(len(p2["conflicts"]) >= 1)

        # Recording a third decision that supersedes 0001 marks 0001 superseded.
        r3 = _run_cli(
            self.root,
            "decision",
            "record",
            "Adopt SQLite FTS5 local cache",
            "--supersedes",
            "0001",
            "--json",
        )
        self.assertEqual(r3.returncode, 0, r3.stderr)
        d1 = json.loads(_run_cli(self.root, "decision", "show", "0001", "--json").stdout)
        self.assertEqual(d1["status"], "superseded")
        self.assertEqual(d1["superseded_by"], "ADR-0003")

    def test_git_recovery_and_verified_handoff(self):
        # Set up a real git repo in temp workspace if git is installed.
        git_check = subprocess.run(["git", "--version"], capture_output=True, check=False)
        if git_check.returncode != 0:
            self.skipTest("git not available")

        subprocess.run(["git", "init", "-b", "main"], cwd=self.root, capture_output=True, check=True)
        subprocess.run(["git", "config", "user.email", "test@example.com"], cwd=self.root, check=True)
        subprocess.run(["git", "config", "user.name", "Test User"], cwd=self.root, check=True)
        (self.root / "AGENTS.md").write_text("# Agents\n", encoding="utf-8")
        (self.root / "pyproject.toml").write_text("[project]\nname='demo'\n", encoding="utf-8")
        (self.root / "composer.json").write_text('{"name":"demo/app","require":{"php":">=8.2"}}', encoding="utf-8")
        (self.root / ".agent" / "skills").mkdir(parents=True)
        (self.root / ".codex" / "skills").mkdir(parents=True)
        subprocess.run(["git", "add", "."], cwd=self.root, check=True)
        subprocess.run(["git", "commit", "-m", "initial"], cwd=self.root, capture_output=True, check=True)

        # Recovery before init should reconstruct inferences safely.
        rec_pre = json.loads(_run_cli(self.root, "recover", "--json").stdout)
        self.assertFalse(rec_pre["initialized"])
        self.assertTrue(any("pyproject.toml" in inf for inf in rec_pre["inferences"]))
        self.assertTrue(any("composer.json" in inf for inf in rec_pre["inferences"]))
        inst_paths = {i["path"] for i in rec_pre["instructions"]}
        self.assertIn(".agent/skills", inst_paths)
        self.assertIn(".codex/skills", inst_paths)

        _run_cli(self.root, "init")
        t = json.loads(_run_cli(self.root, "task", "start", "Implement feature X", "--json").stdout)
        (self.root / "feature.py").write_text("print('wip')\n", encoding="utf-8")

        rec_post = json.loads(_run_cli(self.root, "recover", "--json").stdout)
        self.assertEqual(rec_post["interrupted_task"]["id"], t["id"])
        self.assertEqual(rec_post["git"]["branch"], "main")
        self.assertTrue(any("feature.py" in d for d in rec_post["git"]["dirty_files"]))

        ho = _run_cli(
            self.root,
            "handoff",
            "--summary",
            "Implemented draft feature X",
            "--command",
            "unittest: ok",
            "--next-action",
            "Add edge-case tests",
            "--json",
        )
        self.assertEqual(ho.returncode, 0, ho.stderr)
        ho_data = json.loads(ho.stdout)
        self.assertTrue(ho_data["verified"])
        session_md = (self.root / ".session-manager" / "SESSION.md").read_text(encoding="utf-8")
        self.assertIn("Implemented draft feature X", session_md)
        self.assertIn("feature.py", session_md)
        self.assertIn(t["id"], session_md)

    def test_optimize_diagnostics_and_baseline_comparison(self):
        _run_cli(self.root, "init")
        _run_cli(self.root, "index", "rebuild")
        sample_py = self.root / "work.py"
        sample_py.write_text("total = sum(range(1000))\n", encoding="utf-8")

        r1 = _run_cli(
            self.root,
            "optimize",
            "Diagnose startup",
            "--cmd",
            f'"{sys.executable}" -c "print(1)"',
            "--runs",
            "2",
            "--query",
            "SELECT * FROM tasks WHERE status = 'in_progress'",
            "--profile-py",
            "work.py",
            "--save-baseline",
            "--json",
        )
        self.assertEqual(r1.returncode, 0, r1.stderr)
        p1 = json.loads(r1.stdout)
        self.assertEqual(p1["benchmark"]["runs"], 2)
        self.assertIn("query_plan", p1["sqlite"])
        self.assertIn("elapsed_ms", p1["python_profile"])
        self.assertTrue((self.root / ".session-manager" / "notes" / "perf-baseline.json").exists())

        r2 = _run_cli(self.root, "optimize", "Re-check", "--compare", "--json")
        self.assertEqual(r2.returncode, 0, r2.stderr)
        p2 = json.loads(r2.stdout)
        self.assertIn("comparison", p2)

    def test_audit_security_links_oversized_and_autofix(self):
        _run_cli(self.root, "init")
        _run_cli(self.root, "task", "start", "Audit test")
        _run_cli(self.root, "index", "rebuild")

        # Introduce manual Markdown drift + broken link + secret exposure.
        tasks_path = self.root / ".session-manager" / "TASKS.md"
        tasks_path.write_text(
            tasks_path.read_text(encoding="utf-8")
            + "\n### SM-20260101-998 — Unindexed manual task\n- Status: in_progress\n- Objective: Drift\n- Acceptance criteria:\n  - [ ] ok\n- Next action: fix\n",
            encoding="utf-8",
        )
        ctx = self.root / "PROJECT_CONTEXT.md"
        ctx.write_text(
            ctx.read_text(encoding="utf-8") + "\nSee [missing](docs/nonexistent.md)\nkey = sk-1234567890abcdefghij1234\n",
            encoding="utf-8",
        )
        r_aud = _run_cli(self.root, "audit", "--fix", "--json")
        self.assertEqual(r_aud.returncode, 1)
        report = json.loads(r_aud.stdout)
        codes = {f["code"] for f in report["findings"]}
        self.assertIn("BROKEN_LINK", codes)
        self.assertIn("SECRET_EXPOSURE", codes)
        # Drift should have been auto-fixed by --fix!
        self.assertNotIn("SQLITE_DRIFT", codes)
        self.assertTrue(any("Rebuilt SQLite index" in fx for fx in report["applied_fixes"]))

    def test_router_typos_natural_language_and_safety_gate(self):
        r1 = route_request("/session-manager optmize o sistema está lento")
        self.assertEqual(r1["module"], "optimize")
        self.assertEqual(r1["risk"], "reversible")

        r2 = route_request("Quero retomar de onde parei ontem")
        self.assertEqual(r2["module"], "recover")

        r3 = route_request("/session-manager git push --force origin main")
        self.assertEqual(r3["risk"], "destructive")
        self.assertEqual(r3["interaction_mode"], "require_approval")

    def test_adapters_status_and_non_destructive_install(self):
        r_status = _run_cli(self.root, "adapter", "status", "--json")
        self.assertEqual(r_status.returncode, 0)
        st = json.loads(r_status.stdout)
        self.assertIn("antigravity", st["adapters"])
        self.assertIn("claude-code", st["adapters"])
        self.assertIn("codex", st["adapters"])

        r_dry = _run_cli(self.root, "adapter", "install", "antigravity", "--dry-run", "--json")
        self.assertEqual(r_dry.returncode, 0)
        self.assertFalse((self.root / ".agents" / "workflows" / "session-manager.md").exists())

        r_inst = _run_cli(self.root, "adapter", "install", "claude-code")
        self.assertEqual(r_inst.returncode, 0)
        self.assertTrue((self.root / ".claude" / "commands" / "session-manager.md").is_file())

        # Preserves existing AGENTS.md instead of overwriting.
        (self.root / "AGENTS.md").write_text("# Existing rules\n", encoding="utf-8")
        r_exists = _run_cli(self.root, "adapter", "install", "codex")
        self.assertEqual(r_exists.returncode, 1)
        self.assertEqual((self.root / "AGENTS.md").read_text(encoding="utf-8"), "# Existing rules\n")

    def test_context_budgets_audit_and_autofix_excess_completed(self):
        _run_cli(self.root, "init")
        _run_cli(self.root, "index", "rebuild")

        # Oversized PROJECT_CONTEXT, SESSION, ADR, plus >5 completed tasks & bloated task bullets.
        ctx = self.root / "PROJECT_CONTEXT.md"
        ctx.write_text(
            "\n".join(f"- Verbose architectural context item {i}: " + ("x" * 90) for i in range(210)),
            encoding="utf-8",
        )

        sess = self.root / ".session-manager" / "SESSION.md"
        sess.write_text("\n".join(f"- Session line {i}" for i in range(130)), encoding="utf-8")

        adr = self.root / ".session-manager" / "decisions" / "0001-bloat.md"
        adr.parent.mkdir(parents=True, exist_ok=True)
        adr.write_text(
            "# ADR-0001: Bloated\n\n- Status: accepted\n\n## Context\nctx\n\n## Decision\ndec\n\n"
            + "\n".join(f"- Detail {i}" for i in range(130)),
            encoding="utf-8",
        )

        # Create 7 closed tasks directly in TASKS.md, one with >5 progress bullets, plus an oversized body.
        extra_tasks = []
        for idx in range(1, 8):
            prog = "\n".join(f"  - step {p}" for p in range(1, 8)) if idx == 1 else "  - done"
            extra_tasks.append(
                f"### SM-20261207-{idx:03d} — Closed task {idx}\n"
                f"- Status: completed\n"
                f"- Created: 2026-12-07T00:0{idx}:00+00:00\n"
                f"- Updated: 2026-12-07T00:0{idx}:00+00:00\n"
                f"- Objective: Ship item {idx}\n"
                f"- Acceptance criteria:\n"
                f"  - [x] Verified\n"
                f"- Progress:\n{prog}\n"
                f"- Evidence:\n  - test ok\n"
                f"- Next action: Completed\n"
            )
        extra_tasks.extend(f"<!-- filler {i} -->" for i in range(120))
        tasks_path = self.root / ".session-manager" / "TASKS.md"
        tasks_path.write_text(
            "# Tasks\n\n## Active\n\n## Backlog\n\n## Completed\n\n" + "\n".join(extra_tasks),
            encoding="utf-8",
        )

        r_aud = _run_cli(self.root, "audit", "--json")
        self.assertEqual(r_aud.returncode, 1)
        report = json.loads(r_aud.stdout)
        codes = {f["code"] for f in report["findings"]}
        self.assertIn("OVERSIZED_CONTEXT", codes)
        self.assertIn("OVERSIZED_SESSION", codes)
        self.assertIn("OVERSIZED_ADR", codes)
        self.assertIn("OVERSIZED_TASKS", codes)
        self.assertIn("EXCESS_COMPLETED_TASKS", codes)
        self.assertIn("BLOATED_TASK_ENTRY", codes)
        self.assertIn("RECOVERY_BUDGET_EXCEEDED", codes)

        # `audit --fix` archives excess completed tasks and syncs SQLite cleanly.
        r_fix = _run_cli(self.root, "audit", "--fix", "--json")
        fix_report = json.loads(r_fix.stdout)
        fix_codes = {f["code"] for f in fix_report["findings"]}
        self.assertNotIn("EXCESS_COMPLETED_TASKS", fix_codes)
        self.assertNotIn("SQLITE_DRIFT", fix_codes)
        self.assertTrue(any("Archived 2 excess" in fx for fx in fix_report["applied_fixes"]))

        # Verify archived tasks landed in archive file.
        archive_files = list((self.root / ".session-manager" / "archive").glob("TASKS-*.md"))
        self.assertTrue(archive_files)
        arch_text = archive_files[0].read_text(encoding="utf-8")
        self.assertIn("SM-20261207-001", arch_text)
        self.assertIn("SM-20261207-002", arch_text)

    def test_task_rolling_caps_auto_archive_and_no_id_collision(self):
        _run_cli(self.root, "init")
        t1 = json.loads(_run_cli(self.root, "task", "start", "Rolling cap task", "--json").stdout)

        for i in range(1, 8):
            _run_cli(
                self.root,
                "task",
                "update",
                t1["id"],
                "--progress",
                f"progress-{i}",
                "--evidence",
                f"evidence-{i}",
            )
        shown = json.loads(_run_cli(self.root, "task", "show", t1["id"], "--json").stdout)
        self.assertEqual(shown["progress"], ["progress-3", "progress-4", "progress-5", "progress-6", "progress-7"])
        self.assertEqual(shown["evidence"], ["evidence-3", "evidence-4", "evidence-5", "evidence-6", "evidence-7"])

        # Complete 6 tasks total; oldest should auto-archive keeping 5 closed tasks in TASKS.md.
        _run_cli(self.root, "task", "complete", t1["id"], "--verify-all")
        created_ids = [t1["id"]]
        for i in range(2, 7):
            ti = json.loads(_run_cli(self.root, "task", "start", f"Task {i}", "--json").stdout)
            created_ids.append(ti["id"])
            self.assertEqual(_run_cli(self.root, "task", "complete", ti["id"], "--verify-all").returncode, 0)

        listed = json.loads(_run_cli(self.root, "task", "list", "--all", "--json").stdout)
        self.assertEqual(len(listed["tasks"]), 5)
        self.assertNotIn(t1["id"], [t["id"] for t in listed["tasks"]])

        # Starting a new task same day after archiving must NOT reuse the archived ID (-001) or collide.
        t7 = json.loads(_run_cli(self.root, "task", "start", "Post-archive task", "--json").stdout)
        self.assertNotIn(t7["id"], created_ids)
        self.assertTrue(t7["id"].endswith("-007"))

    def test_compact_dry_run_and_apply_and_handoff_caps(self):
        _run_cli(self.root, "init")
        _run_cli(self.root, "index", "rebuild")

        # Create bloated task & excess completed tasks + oversized PROJECT_CONTEXT.md.
        t_active = json.loads(_run_cli(self.root, "task", "start", "Active work", "--json").stdout)
        tasks_path = self.root / ".session-manager" / "TASKS.md"
        raw = tasks_path.read_text(encoding="utf-8")
        raw = raw.replace(
            "- Progress:",
            "- Progress:\n" + "\n".join(f"  - manual progress {i}" for i in range(1, 8)),
            1,
        )
        for idx in range(10, 17):
            raw += (
                f"\n### SM-20261201-{idx:03d} — Old closed {idx}\n"
                f"- Status: completed\n"
                f"- Created: 2026-12-01T00:{idx}:00+00:00\n"
                f"- Updated: 2026-12-01T00:{idx}:00+00:00\n"
                f"- Objective: Old {idx}\n"
                f"- Acceptance criteria:\n  - [x] ok\n"
                f"- Progress:\n  - done\n"
                f"- Evidence:\n  - ok\n"
                f"- Next action: Completed\n"
            )
        tasks_path.write_text(raw, encoding="utf-8")
        (self.root / "PROJECT_CONTEXT.md").write_text(
            "\n".join(f"- Fact {i}" for i in range(200)), encoding="utf-8"
        )

        # Dry run makes no changes.
        before_tasks = tasks_path.read_text(encoding="utf-8")
        r_dry = _run_cli(self.root, "compact", "--dry-run", "--json")
        self.assertEqual(r_dry.returncode, 0, r_dry.stderr)
        dry_data = json.loads(r_dry.stdout)
        self.assertTrue(dry_data["dry_run"])
        self.assertEqual(len(dry_data["archived_tasks"]), 2)
        self.assertEqual(len(dry_data["trimmed_tasks"]), 1)
        self.assertEqual(tasks_path.read_text(encoding="utf-8"), before_tasks)

        # Live compact archives excess, trims active task, syncs SQLite, and flags PROJECT_CONTEXT.md.
        r_live = _run_cli(self.root, "compact", "--json")
        self.assertEqual(r_live.returncode, 0, r_live.stderr)
        live_data = json.loads(r_live.stdout)
        self.assertEqual(len(live_data["archived_tasks"]), 2)
        self.assertEqual(len(live_data["trimmed_tasks"]), 1)
        self.assertTrue(
            any(m["path"] == "PROJECT_CONTEXT.md" for m in live_data["manual_distillation_needed"])
        )
        shown = json.loads(_run_cli(self.root, "task", "show", t_active["id"], "--json").stdout)
        self.assertEqual(len(shown["progress"]), 5)

        # Handoff caps carried-over verbose SESSION.md sections and reports metrics.
        sess_path = self.root / ".session-manager" / "SESSION.md"
        sess_path.write_text(
            "# Session Snapshot\n\n## Files changed\n"
            + "\n".join(f"- M file_{i}.py" for i in range(30))
            + "\n\n## Verification\n"
            + "\n".join(f"- check {i}" for i in range(12))
            + "\n",
            encoding="utf-8",
        )
        ho = json.loads(_run_cli(self.root, "handoff", "--json").stdout)
        self.assertFalse(ho["over_budget"])
        self.assertLessEqual(ho["lines"], 100)
        new_sess = sess_path.read_text(encoding="utf-8")
        self.assertIn("(+15 more)", new_sess)

    def test_recover_optimize_and_router_budget_support(self):
        _run_cli(self.root, "init")
        (self.root / "PROJECT_CONTEXT.md").write_text(
            "\n".join(f"- Context line {i}" for i in range(210)), encoding="utf-8"
        )

        rec = json.loads(_run_cli(self.root, "recover", "--json").stdout)
        self.assertIn("context_budget", rec)
        self.assertTrue(rec["warnings"])
        self.assertTrue(any("PROJECT_CONTEXT.md" in w for w in rec["warnings"]))

        opt = json.loads(_run_cli(self.root, "optimize", "Slow context", "--json").stdout)
        self.assertTrue(
            any("PROJECT_CONTEXT.md" in f["evidence"] for f in opt["findings"])
        )

        r_cmd = route_request("/session-manager compact --dry-run")
        self.assertEqual(r_cmd["module"], "compact")
        self.assertEqual(r_cmd["risk"], "reversible")

        r_typo = route_request("/session-manager compac")
        self.assertEqual(r_typo["module"], "compact")

        r_pt = route_request("preciso compactar arquivos grandes do contexto")
        self.assertEqual(r_pt["module"], "compact")

    def test_task_file_mapping_batches_and_surgical_read_flag(self):
        _run_cli(self.root, "init")
        _run_cli(self.root, "index", "rebuild")

        # Create a large (>300 lines) file and a small file in workspace.
        (self.root / "llm.py").write_text("\n".join(f"# line {i}" for i in range(350)), encoding="utf-8")
        (self.root / "docs.md").write_text("# Docs\nShort guide\n", encoding="utf-8")

        t1 = json.loads(
            _run_cli(
                self.root,
                "task",
                "start",
                "Add tool schema",
                "--file",
                "llm.py:10-30",
                "--json",
            ).stdout
        )
        t2 = json.loads(
            _run_cli(
                self.root,
                "task",
                "start",
                "Register tool handler",
                "--file",
                "llm.py#register_tool",
                "--file",
                "docs.md:1-10",
                "--json",
            ).stdout
        )
        t3 = json.loads(
            _run_cli(self.root, "task", "start", "Update README", "--file", "docs.md", "--json").stdout
        )
        # Task with an unrelated small file and an unmapped task.
        (self.root / "helper.py").write_text("def ok():\n    return True\n", encoding="utf-8")
        t4 = json.loads(
            _run_cli(self.root, "task", "start", "Tweak helper", "--file", "helper.py", "--json").stdout
        )
        t5 = json.loads(_run_cli(self.root, "task", "start", "Unmapped task", "--json").stdout)

        # Update target files on t1 (add and clear/re-add check).
        _run_cli(self.root, "task", "update", t4["id"], "--file", "extra.py")
        shown_t4 = json.loads(_run_cli(self.root, "task", "show", t4["id"], "--json").stdout)
        self.assertEqual(shown_t4["target_files"], ["helper.py", "extra.py"])
        _run_cli(self.root, "task", "update", t4["id"], "--clear-files", "--file", "helper.py")
        shown_t4 = json.loads(_run_cli(self.root, "task", "show", t4["id"], "--json").stdout)
        self.assertEqual(shown_t4["target_files"], ["helper.py"])

        # Batches should group t1, t2, t3 together (connected via llm.py and docs.md).
        batches_res = _run_cli(self.root, "task", "batches", "--json")
        self.assertEqual(batches_res.returncode, 0, batches_res.stderr)
        report = json.loads(batches_res.stdout)
        self.assertEqual(report["max_full_read_lines"], 150)
        self.assertEqual(len(report["batches"]), 2)

        b1 = report["batches"][0]
        self.assertTrue(b1["single_pass_recommended"])
        self.assertEqual({t["id"] for t in b1["tasks"]}, {t1["id"], t2["id"], t3["id"]})
        self.assertEqual(set(b1["shared_files"]), {"llm.py", "docs.md"})
        file_flags = {f["path"]: f for f in b1["all_files"]}
        self.assertTrue(file_flags["llm.py"]["surgical_read"])
        self.assertEqual(file_flags["llm.py"]["lines"], 350)
        self.assertFalse(file_flags["docs.md"]["surgical_read"])

        b2 = report["batches"][1]
        self.assertFalse(b2["single_pass_recommended"])
        self.assertEqual([t["id"] for t in b2["tasks"]], [t4["id"]])
        self.assertFalse(b2["all_files"][0]["surgical_read"])

        self.assertEqual([t["id"] for t in report["unmapped_tasks"]], [t5["id"]])

        # SQLite v3 should store and filter target_files.
        self.assertEqual(get_schema_version(self.root / ".session-manager" / "index.sqlite"), 4)
        q = json.loads(
            _run_cli(self.root, "index", "query", "--table", "tasks", "--text", "llm.py", "--json").stdout
        )
        self.assertEqual({r["id"] for r in q["rows"]}, {t1["id"], t2["id"]})

        # Router should accept `task batches`.
        routed = route_request("/session-manager task batches")
        self.assertEqual(routed["module"], "task")
        self.assertEqual(routed["action"], "batches")

    def test_repomap_symbols_and_incremental(self) -> None:
        _run_cli(self.root, "init")
        (self.root / "mod.py").write_text(
            "import json\n\ndef alpha():\n    return 1\n\nclass Beta:\n    def run(self):\n        pass\n",
            encoding="utf-8",
        )
        (self.root / "ui.tsx").write_text(
            "import React from 'react';\nexport const BlurSlider = () => {\n  requestAnimationFrame(() => {});\n  return null;\n};\n",
            encoding="utf-8",
        )
        first = _run_cli(self.root, "index", "rebuild", "--json")
        self.assertEqual(first.returncode, 0, first.stderr)
        self.assertGreaterEqual(json.loads(first.stdout)["repomap"]["updated"], 2)
        q = json.loads(_run_cli(self.root, "index", "query", "--table", "map", "--text", "Blur", "--json").stdout)
        hit = next(r for r in q["rows"] if r["name"] == "BlurSlider")
        self.assertEqual((hit["path"], hit["start"], hit["end"]), ("ui.tsx", 2, 5))
        q2 = json.loads(_run_cli(self.root, "index", "query", "--table", "map", "--text", "Beta.run", "--json").stdout)
        self.assertEqual((q2["rows"][0]["start"], q2["rows"][0]["end"]), (7, 8))
        q3 = json.loads(_run_cli(self.root, "index", "query", "--table", "map", "--text", "requestAnimationFrame", "--json").stdout)
        self.assertEqual(q3["rows"][0]["path"], "ui.tsx")
        again = json.loads(_run_cli(self.root, "index", "rebuild", "--json").stdout)
        self.assertEqual(again["repomap"]["updated"], 0)


if __name__ == "__main__":
    unittest.main()
