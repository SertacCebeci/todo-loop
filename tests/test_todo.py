"""Tests for the todo-loop engine. Run: python3 -m unittest discover -s tests -v"""

import contextlib
import importlib.util
import io
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SCAFFOLD = REPO / ".claude" / "skills" / "todo-loop" / "scaffold"
SCRIPT = SCAFFOLD / "todo.py"

spec = importlib.util.spec_from_file_location("todo", SCRIPT)
todo = importlib.util.module_from_spec(spec)
spec.loader.exec_module(todo)


def item(description, **extra):
    data = {"category": "functional", "area": "core", "description": description,
            "steps": ["Step 1: do it", "Step 2: check it"], "origin": "spec"}
    data.update(extra)
    return data


def all_yes(project, target):
    """A verdict that answers yes to every applicable gate and question."""
    return {
        "target": target,
        "criteria": [
            {"id": c["id"], "answers": [{"q": q["id"], "answer": "yes", "evidence": "checked"}
                                        for q in c["gates"] + c["questions"]]}
            for c in project.criteria_for(target)
        ],
    }


def set_answer(verdict, criterion_id, question_id, answer):
    for entry in verdict["criteria"]:
        if entry["id"] == criterion_id:
            for a in entry["answers"]:
                if a["q"] == question_id:
                    a["answer"] = answer
                    return verdict
    raise KeyError((criterion_id, question_id))


class EngineTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.run_cli("init", "--spec", "spec.md")

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def run_cli(self, *argv, expect=0):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = todo.main(["--root", str(self.tmp)] + list(argv))
        self.assertEqual(code, expect, "exit %s\nstdout: %s\nstderr: %s" % (code, out.getvalue(), err.getvalue()))
        return out.getvalue() + err.getvalue()

    @property
    def project(self):
        return todo.Project(self.tmp)

    def add(self, *items):
        self.run_cli("add", "--json", json.dumps(list(items)))

    def judge(self, target, verdict):
        return todo.record_judgement(self.project, target, verdict)

    def pass_plan(self):
        self.judge("PLAN", all_yes(self.project, "PLAN"))
        self.run_cli("confirm-plan")

    def next(self):
        return self.project.next_action()

    def write_criterion(self, name, text):
        path = self.tmp / ".todo-loop" / "criteria" / name
        path.write_text(text)
        return path


class InitAndAddTests(EngineTest):
    def test_init_creates_files(self):
        for rel in [".todo-loop/config.json", ".todo-loop/state.json", ".todo-loop/criteria/README.md",
                    ".todo-loop/judgements/inbox", "todo.json", "todo-progress.md"]:
            self.assertTrue((self.tmp / rel).exists(), rel)
        self.assertEqual(json.loads((self.tmp / ".todo-loop/config.json").read_text())["spec"], "spec.md")
        self.assertEqual(self.next()["action"], "plan")

    def test_init_with_external_criteria_and_no_defaults(self):
        shared = self.tmp / "shared"
        (shared / "cli").mkdir(parents=True)
        (shared / "house.md").write_text("---\nid: house-style\ntitle: House\norigin: user\nstatus: active\n"
                                         "version: 1\n---\n## Questions\n- [Q1] Uses house style?\n")
        (shared / "cli" / "flags.md").write_text("- Long flags have short forms\n")
        other = Path(tempfile.mkdtemp())
        try:
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                todo.main(["--root", str(other), "init", "--criteria", str(shared), "--no-defaults"])
            criteria = todo.Project(other).all_criteria()
            self.assertEqual(set(criteria), {"house-style", "flags"})
            self.assertEqual(criteria["flags"]["scope"]["areas"], ["cli"])
            self.assertTrue((other / ".todo-loop/criteria/cli/flags.md").exists())
            # The project owns its copy: the source folder can change or vanish.
            shutil.rmtree(shared)
            self.assertEqual(set(todo.Project(other).all_criteria()), {"house-style", "flags"})
            self.assertNotIn("criteria_dirs", json.loads((other / ".todo-loop/config.json").read_text()))
        finally:
            shutil.rmtree(other)

    def test_init_copies_a_self_contained_scaffold(self):
        state = self.tmp / ".todo-loop"
        for rel in ["todo.py", "LOOP.md", "prompts/work.md", "prompts/brief/judge.md", "docs/config.md",
                    "templates/todo/schema.json", "templates/spec.md", "criteria/core/intent.md"]:
            self.assertTrue((state / rel).exists(), rel)
        self.assertIn("todo-loop:start", (self.tmp / "CLAUDE.md").read_text())
        self.assertIn("## Overview", (self.tmp / "spec.md").read_text())
        skill = str(SCAFFOLD.parent)
        for path in state.rglob("*"):
            if path.is_file():
                self.assertNotIn(skill, path.read_text(encoding="utf-8"), path)
                self.assertNotIn("$SKILL", path.read_text(encoding="utf-8"), path)
        # The project's own engine runs from anywhere and finds its project.
        result = subprocess.run([sys.executable, str(state / "todo.py"), "next"], cwd=tempfile.gettempdir(),
                                capture_output=True, text=True)
        self.assertEqual(json.loads(result.stdout)["action"], "plan", result.stderr)
        self.assertIn("already initialized", self.run_cli("init", expect=1))

    def test_init_keeps_existing_claude_md_and_spec(self):
        other = Path(tempfile.mkdtemp())
        try:
            (other / "CLAUDE.md").write_text("# Mine\n")
            (other / "prd.md").write_text("# My PRD\n")
            with contextlib.redirect_stdout(io.StringIO()):
                todo.main(["init", "--root", str(other), "--spec", "prd.md"])
            text = (other / "CLAUDE.md").read_text()
            self.assertTrue(text.startswith("# Mine\n"))
            self.assertEqual(text.count("todo-loop:start"), 1)
            self.assertEqual((other / "prd.md").read_text(), "# My PRD\n")
            self.assertFalse((other / "spec.md").exists())
        finally:
            shutil.rmtree(other)

    def test_upgrade_replaces_engine_files_but_not_criteria_or_config(self):
        state = self.tmp / ".todo-loop"
        (state / "prompts/work.md").write_text("old prompt")
        criterion = state / "criteria/core/intent.md"
        criterion.write_text(criterion.read_text() + "\n<!-- project note -->\n")
        config = json.loads((state / "config.json").read_text())
        config["loop"]["items_per_session"] = 9
        (state / "config.json").write_text(json.dumps(config))
        self.assertIn("would update .todo-loop/prompts/work.md",
                      self.run_cli("upgrade", "--from", str(SCAFFOLD), "--dry-run"))
        self.assertEqual((state / "prompts/work.md").read_text(), "old prompt")
        self.run_cli("upgrade", "--from", str(SCAFFOLD))
        self.assertEqual((state / "prompts/work.md").read_text(), (SCAFFOLD / "prompts/work.md").read_text())
        self.assertIn("project note", criterion.read_text())
        self.assertEqual(json.loads((state / "config.json").read_text())["loop"]["items_per_session"], 9)

    def test_add_assigns_ids_defaults_and_priority(self):
        self.add(item("first"), item("second", priority=50))
        items = self.project.load_items()
        self.assertEqual([i["id"] for i in items], ["T-001", "T-002"])
        self.assertEqual(items[0]["priority"], 1)
        self.assertEqual(items[1]["priority"], 50)
        self.assertIs(items[0]["passes"], False)
        self.assertIsNone(items[0]["judged"])
        self.assertEqual(items[0]["verified_by"], [])
        self.add(item("third"))
        self.assertEqual(self.project.load_items()[2]["priority"], 51)

    def test_add_rejects_engine_fields_and_bad_shape(self):
        self.run_cli("add", "--json", json.dumps(item("x", passes=True)), expect=1)
        self.run_cli("add", "--json", json.dumps({"category": "functional", "description": "no steps",
                                                   "origin": "spec"}), expect=1)
        self.run_cli("add", "--json", json.dumps(item("x", colour="red")), expect=1)
        self.assertEqual(self.project.load_items(), [])

    def test_add_respects_max_total_items(self):
        config = self.tmp / ".todo-loop/config.json"
        data = json.loads(config.read_text())
        data["loop"]["max_total_items"] = 1
        config.write_text(json.dumps(data))
        self.add(item("one"))
        self.run_cli("add", "--json", json.dumps(item("two")), expect=3)

    def test_validate_catches_bad_references_and_cycles(self):
        self.add(item("a"), item("b"))
        items = self.project.load_items()
        items[0]["depends_on"] = ["T-002"]
        items[1]["depends_on"] = ["T-001"]
        items[1]["superseded_by"] = "T-009"
        errors = self.project.validate_items(items)
        self.assertTrue(any("cycle" in e for e in errors))
        self.assertTrue(any("T-009" in e for e in errors))


class CriteriaTests(EngineTest):
    def test_frontmatter_subset(self):
        meta, body = todo.split_frontmatter(
            "---\nid: x\nscope:\n  areas: [api, 'cli/x']\n  phases:\n    - work\n    - round\nversion: 2\n"
            "flag: true\n---\nbody")
        self.assertEqual(meta["scope"], {"areas": ["api", "cli/x"], "phases": ["work", "round"]})
        self.assertEqual(meta["version"], 2)
        self.assertIs(meta["flag"], True)
        self.assertEqual(body, "body")

    def test_defaults_load_and_validate(self):
        self.run_cli("validate")
        ids = set(self.project.all_criteria())
        self.assertIn("core-correctness", ids)
        self.assertIn("plan-coverage", ids)

    def test_scope_matching_by_category_area_and_phase(self):
        self.write_criterion("auth.md", "---\nid: auth\ntitle: Auth\nscope:\n  areas: [api/auth]\n"
                                        "origin: user\nstatus: active\nversion: 1\n---\n## Gates\n- [G1] safe\n")
        self.add(item("login", category="api", area="api/auth/login"), item("list", category="cli", area="cli"))
        login = {c["id"] for c in self.project.criteria_for("T-001")}
        listing = {c["id"] for c in self.project.criteria_for("T-002")}
        self.assertIn("auth", login)
        self.assertIn("api-contract", login)
        self.assertNotIn("auth", listing)
        self.assertIn("cli-contract", listing)
        self.assertNotIn("plan-coverage", login)
        self.assertEqual({c["id"] for c in self.project.criteria_for("PLAN")}, {"plan-atomicity", "plan-coverage"})
        self.assertIn("product-satisfaction", {c["id"] for c in self.project.criteria_for("ROUND")})

    def test_area_matrix(self):
        self.write_criterion("auth.md", "---\nscope:\n  areas: [api/auth]\n---\n## Gates\n- Tokens expire\n")
        self.add(item("login", area="api/auth"), item("list", area="cli/list"),
                 item("readme", category="docs", area="docs"))
        data = todo.area_matrix(self.project)
        self.assertIn("core-correctness", data["general"])
        rows = {r["area"]: r for r in data["areas"]}
        self.assertEqual(rows["api/auth"]["specific"], ["api-contract", "auth", "edge-cases", "performance"])
        self.assertEqual(rows["cli/list"]["specific"], ["cli-contract", "edge-cases"])
        self.assertEqual(rows["docs"]["specific"], [])
        out = self.run_cli("areas")
        self.assertRegex(out, r"docs\s+1 items\s+-- only general criteria")

    def test_area_prefix_matches_by_segment(self):
        self.assertTrue(todo.area_matches("api", "api/auth"))
        self.assertTrue(todo.area_matches("api", "api"))
        self.assertFalse(todo.area_matches("api", "apis"))

    def test_import_replaces_a_default_by_id_and_retire_turns_it_off(self):
        mine = self.tmp / "mine"
        mine.mkdir()
        (mine / "security.md").write_text("---\nid: security\ntitle: Our security\norigin: user\n---\n"
                                          "## Gates\n- No secrets in logs\n")
        out = self.run_cli("criteria-import", str(mine))
        self.assertIn("replaced .todo-loop/criteria/quality/security.md", out)
        self.assertEqual(self.project.all_criteria()["security"]["origin"], "user")
        self.assertFalse((self.tmp / ".todo-loop/criteria/quality/security.md").exists())
        self.run_cli("criterion-bump", "maintainability", "--status", "retired", "--note", "not needed")
        self.assertNotIn("maintainability", {c["id"] for c in self.project.active_criteria()})

    def test_old_layer_keys_are_reported(self):
        config = self.tmp / ".todo-loop/config.json"
        data = json.loads(config.read_text())
        data["criteria_dirs"] = ["/somewhere"]
        config.write_text(json.dumps(data))
        self.assertIn("config.criteria_dirs is no longer used", self.run_cli("validate", expect=1))

    def test_minimal_criterion_without_frontmatter(self):
        self.write_criterion("Done Means.md", "# Done means tested\n\n## Gates\n\n- Every command has a test\n"
                                              "- [G3] README updated\n- Lint is clean\n\n## Questions\n\n"
                                              "- (could) Is it fast?\n")
        criterion = self.project.all_criteria()["done-means"]
        self.assertEqual(criterion["title"], "Done means tested")
        self.assertEqual((criterion["origin"], criterion["status"], criterion["version"]), ("user", "active", 1))
        self.assertEqual([g["id"] for g in criterion["gates"]], ["G1", "G3", "G2"])
        self.assertEqual(criterion["questions"][0]["severity"], "could")
        self.assertEqual(self.project.all_criteria()["core-intent"]["origin"], "default")

    def test_plain_note_and_folder_scope(self):
        folder = self.tmp / ".todo-loop/criteria/cli"
        folder.mkdir()
        (folder / "my notes.md").write_text("my cli rules!!\n\n- every command has --help (must)\n"
                                            "- output is short\n  - nested detail is not a check\n"
                                            "- (could) colors are nice\n")
        criterion = self.project.all_criteria()["my-notes"]
        self.assertTrue(criterion["plain"])
        self.assertEqual([g["text"] for g in criterion["gates"]], ["every command has --help"])
        self.assertEqual([(q["id"], q["severity"]) for q in criterion["questions"]],
                         [("Q1", "should"), ("Q2", "could")])
        self.assertEqual(criterion["scope"]["areas"], ["cli"])
        self.add(item("a", area="cli/add"), item("b", area="api"))
        self.assertIn("my-notes", {c["id"] for c in self.project.criteria_for("T-001")})
        self.assertNotIn("my-notes", {c["id"] for c in self.project.criteria_for("T-002")})

    def test_broken_file_is_skipped_with_warning(self):
        self.write_criterion("broken.md", "---\norigin: robot\n---\n- x\n")
        self.write_criterion("empty.md", "nothing to check here\n")
        self.write_criterion("good.md", "- fine?\n")
        self.assertIn("good", self.project.all_criteria())
        out = self.run_cli("criteria")
        self.assertIn("warning: skipped", out)
        self.assertEqual(out.count("warning: skipped"), 2)
        self.assertIn("2 problem(s)", self.run_cli("validate", expect=1))

    def test_edit_without_version_bump_still_makes_items_stale(self):
        path = self.write_criterion("tone.md", "## Questions\n- Friendly?\n")
        self.add(item("a"))
        self.run_cli("mark", "T-001", "--passes", "true", "--evidence", "x")
        self.judge("T-001", all_yes(self.project, "T-001"))
        self.assertFalse(self.project.classify(self.project.load_items())["stale"])
        path.write_text("## Questions\n- Friendly and short?\n")
        self.assertTrue(self.project.classify(self.project.load_items())["stale"])

    def test_bad_criterion_is_reported(self):
        self.write_criterion("bad.md", "---\nid: bad\ntitle: Bad\norigin: robot\nstatus: active\nversion: 1\n---\n"
                                       "## Questions\n- [Q1] (must) wrong place\n")
        out = self.run_cli("validate", expect=1)
        self.assertIn("origin must be", out)
        self.assertNotIn("bad", self.project.all_criteria())
        self.assertIn("belongs under Gates", out)

    def test_criterion_new_and_bump(self):
        self.run_cli("criterion-new", "--id", "Fast Search", "--title", "Search is instant", "--origin", "user",
                     "--areas", "search", "--gate", "Results show in under 200 ms",
                     "--question", "Does typing feel instant?", "--could", "Are matches highlighted?",
                     "--evidence", "Seed 10 000 notes, time a search", "--source", "user message 2026-12-18")
        criterion = self.project.all_criteria()["fast-search"]
        self.assertEqual(criterion["scope"]["areas"], ["search"])
        self.assertEqual(criterion["gates"][0]["id"], "G1")
        self.assertEqual([q["severity"] for q in criterion["questions"]], ["should", "could"])
        self.assertIn("Seed 10 000 notes", criterion["body"])
        self.run_cli("criterion-bump", "fast-search", "--note", "tighten to 100 ms")
        self.assertEqual(self.project.all_criteria()["fast-search"]["version"], 2)
        self.assertEqual(self.project.load_state()["criteria_log"][-1]["note"], "tighten to 100 ms")
        self.run_cli("criterion-bump", "security", "--note", "a default is the project's own file")
        self.assertEqual(self.project.all_criteria()["security"]["version"], 2)


class LoopTests(EngineTest):
    def test_plan_judge_confirm_flow(self):
        self.add(item("a"))
        self.assertEqual(self.next(), dict(self.next(), action="judge", target="PLAN"))
        verdict = set_answer(all_yes(self.project, "PLAN"), "plan-coverage", "G1", "no")
        verdict["criteria"][0]["answers"][0]["evidence"] = "section 3 has no item"
        verdict["proposed_items"] = [item("covers section 3", origin="lens:plan-coverage#G1")]
        result = self.judge("PLAN", verdict)
        self.assertEqual(result["verdict"], "fail")
        self.assertEqual(result["added"], ["T-002"])
        # The judge's item covers the only failed gate, so the plan is judged again directly.
        self.assertEqual(self.next()["action"], "judge")
        self.assertIn("PLAN.1.md`: fail; no: plan-coverage#G1", self.run_cli("prompt", "PLAN"))
        verdict = set_answer(all_yes(self.project, "PLAN"), "plan-atomicity", "G1", "no")
        self.judge("PLAN", verdict)
        nxt = self.next()
        self.assertEqual((nxt["action"], nxt["failed_gates"]), ("revise-plan", ["plan-atomicity#G1"]))
        self.add(item("split of a"))
        self.assertEqual(self.next()["action"], "judge")
        self.judge("PLAN", all_yes(self.project, "PLAN"))
        self.assertEqual(self.next()["action"], "confirm-plan")
        self.run_cli("confirm-plan")
        self.assertEqual(self.next()["action"], "work")

    def test_plan_verdict_with_proposals_and_a_should_gap_records_cleanly(self):
        self.add(item("a"), item("b"))
        verdict = set_answer(all_yes(self.project, "PLAN"), "plan-atomicity", "Q3", "no")
        verdict = set_answer(verdict, "plan-coverage", "Q1", "no")
        verdict["proposed_items"] = [item("missing work", origin="lens:plan-coverage#Q1")]
        inbox = self.tmp / ".todo-loop/judgements/inbox/PLAN.json"
        inbox.write_text(json.dumps(verdict))
        self.run_cli("record-judgement", "PLAN", "--dry-run")
        self.assertEqual(len(self.project.load_items()), 2)
        out = self.run_cli("record-judgement", "PLAN")
        self.assertIn('"verdict": "gap"', out)
        self.assertEqual(len(self.project.load_items()), 3)
        self.assertTrue((self.tmp / ".todo-loop/judgements/PLAN.1.md").exists())
        plan = self.project.load_state()["plan"]
        self.assertEqual(plan["open_gaps"], ["plan-atomicity#Q3"])
        # A gap that no proposed item closes goes back to the planner once.
        action = self.next()
        self.assertEqual((action["action"], action["open_gaps"]), ("revise-plan", ["plan-atomicity#Q3"]))
        self.run_cli("mark", "T-002", "--depends-on", "T-001")
        self.assertEqual(self.next()["action"], "confirm-plan")

    def test_new_user_criterion_asks_for_plan_items(self):
        self.write_criterion("old.md", "## Questions\n- Old rule?\n")
        self.add(item("a"))
        self.pass_plan()
        self.assertEqual(self.next()["action"], "work")  # the plan judge saw "old"
        self.run_cli("criterion-new", "--id", "help-text", "--title", "Every command has --help",
                     "--origin", "user", "--gate", "--help exists")
        nxt = self.next()
        self.assertEqual((nxt["action"], nxt["criteria"]), ("plan-criterion", ["help-text"]))
        self.run_cli("criterion-planned", "--all")
        self.assertEqual(self.next()["action"], "work")
        self.run_cli("criterion-bump", "help-text", "--note", "also for subcommands")
        self.assertEqual(self.next()["action"], "plan-criterion")

    def test_plan_escalates_after_max_failures(self):
        self.add(item("a"))
        for n in range(3):
            self.add(item("revision %d" % n))
            self.judge("PLAN", set_answer(all_yes(self.project, "PLAN"), "plan-coverage", "G1", "no"))
        self.assertEqual(self.next()["action"], "escalate")

    def test_full_loop_to_done(self):
        self.add(item("a", priority=2), item("b", priority=1))
        self.pass_plan()
        nxt = self.next()
        self.assertEqual((nxt["action"], nxt["target"]), ("work", "T-002"))
        self.run_cli("mark", "T-002", "--passes", "true", expect=1)  # evidence required
        self.run_cli("mark", "T-002", "--passes", "true", "--evidence", "pytest -k b")
        self.assertEqual(self.next(), dict(self.next(), action="judge", targets=["T-002"]))
        self.assertEqual(self.judge("T-002", all_yes(self.project, "T-002"))["verdict"], "satisfied")
        self.assertEqual(self.next()["target"], "T-001")
        self.run_cli("mark", "T-001", "--passes", "true", "--evidence", "manual run")
        self.judge("T-001", all_yes(self.project, "T-001"))
        self.assertEqual(self.next(), dict(self.next(), action="judge", target="ROUND", round=1))
        round_verdict = all_yes(self.project, "ROUND")
        round_verdict["proposed_items"] = [item("polish onboarding")]
        result = self.judge("ROUND", round_verdict)
        self.assertEqual(result["added"], ["T-003"])
        self.assertEqual(self.project.find(self.project.load_items(), "T-003")["origin"], "round:1")
        self.assertEqual(self.next()["target"], "T-003")
        self.run_cli("mark", "T-003", "--passes", "true", "--evidence", "screenshot.png")
        self.judge("T-003", all_yes(self.project, "T-003"))
        self.assertEqual(self.next()["action"], "judge")  # round 2, because round 1 added items
        self.judge("ROUND", all_yes(self.project, "ROUND"))
        self.assertEqual(self.next()["action"], "done")

    def test_gate_fail_reopens_and_gap_adds_capped_items(self):
        self.add(item("a", priority=5))
        self.pass_plan()
        self.run_cli("mark", "T-001", "--passes", "true", "--evidence", "x")
        verdict = set_answer(all_yes(self.project, "T-001"), "core-correctness", "G1", "no")
        verdict["criteria"] = [dict(e, answers=[dict(a, evidence="") for a in e["answers"]])
                               for e in verdict["criteria"]]
        self.assertRaises(todo.TodoError, self.judge, "T-001", verdict)  # failed gate without evidence
        verdict = set_answer(all_yes(self.project, "T-001"), "core-correctness", "G1", "no")
        verdict["criteria"] = [dict(e, answers=[dict(a, evidence="step 2 fails") for a in e["answers"]])
                               for e in verdict["criteria"]]
        self.assertEqual(self.judge("T-001", verdict)["verdict"], "fail")
        a = self.project.find(self.project.load_items(), "T-001")
        self.assertFalse(a["passes"])
        self.assertEqual(self.next()["target"], "T-001")

        self.run_cli("mark", "T-001", "--passes", "true", "--evidence", "fixed")
        verdict = set_answer(all_yes(self.project, "T-001"), "edge-cases", "Q1", "no")
        verdict["proposed_items"] = [item("edge %d" % n) for n in range(5)]
        result = self.judge("T-001", verdict)
        self.assertEqual(result["verdict"], "gap")
        self.assertEqual(len(result["added"]), 3)
        self.assertEqual(result["overflow"], 2)
        items = self.project.load_items()
        self.assertTrue(items[0]["passes"])
        self.assertEqual(items[1]["origin"], "lens:T-001")
        self.assertEqual(items[1]["priority"], 5)
        self.assertTrue(items[1]["source"].startswith(".todo-loop/judgements/T-001."))
        report = (self.tmp / result["report"]).read_text()
        self.assertIn("not added (cap reached)", report)

    def test_judge_needs_self_verified_item_and_warns_on_silent_gap(self):
        self.add(item("a"))
        self.assertRaises(todo.TodoError, self.judge, "T-001", all_yes(self.project, "T-001"))
        self.run_cli("mark", "T-001", "--passes", "true", "--evidence", "x")
        result = self.judge("T-001", set_answer(all_yes(self.project, "T-001"), "edge-cases", "Q1", "no"))
        self.assertEqual(result["verdict"], "gap")
        self.assertTrue(any("no items were proposed" in w for w in result["warnings"]))

    def test_show_keeps_template_field_order(self):
        self.add({"origin": "spec", "steps": ["s"], "description": "d", "category": "functional"})
        keys = list(self.project.load_items()[0])
        self.assertEqual(keys[:5], ["id", "category", "area", "description", "steps"])

    def test_verdict_must_answer_every_gate_and_only_known_ones(self):
        self.add(item("a"))
        self.run_cli("mark", "T-001", "--passes", "true", "--evidence", "x")
        verdict = all_yes(self.project, "T-001")
        verdict["criteria"][0]["answers"].pop(0)
        self.assertRaises(todo.TodoError, self.judge, "T-001", verdict)
        verdict = all_yes(self.project, "T-001")
        verdict["criteria"].append({"id": "made-up", "answers": []})
        self.assertRaises(todo.TodoError, self.judge, "T-001", verdict)

    def test_blocked_verdict_and_blocked_action(self):
        self.add(item("a"), item("b", depends_on=["T-001"]))
        self.pass_plan()
        self.run_cli("mark", "T-001", "--passes", "true", "--evidence", "x")
        verdict = all_yes(self.project, "T-001")
        verdict["blocked"] = "server does not start"
        self.assertEqual(self.judge("T-001", verdict)["verdict"], "blocked")
        nxt = self.next()
        self.assertEqual(nxt["action"], "blocked")
        self.assertEqual(nxt["waiting"], ["T-002"])
        self.run_cli("mark", "T-001", "--unblock")
        self.assertEqual(self.next()["target"], "T-001")

    def test_criterion_change_makes_items_stale(self):
        self.add(item("a"))
        self.pass_plan()
        self.run_cli("mark", "T-001", "--passes", "true", "--evidence", "x")
        self.judge("T-001", all_yes(self.project, "T-001"))
        self.assertEqual(self.next()["action"], "judge")  # ROUND
        self.run_cli("criterion-new", "--id", "tone", "--title", "Friendly tone", "--origin", "user",
                     "--question", "Are messages friendly?")
        self.assertEqual(self.next()["action"], "plan-criterion")
        self.run_cli("criterion-planned", "tone")
        nxt = self.next()
        self.assertEqual((nxt["action"], nxt.get("targets")), ("judge", ["T-001"]))
        self.judge("T-001", all_yes(self.project, "T-001"))
        self.assertEqual(self.next().get("target"), "ROUND")

    def test_supersede_and_dependency_resolution(self):
        self.add(item("old"), item("needs old", depends_on=["T-001"]), item("new"))
        self.pass_plan()
        self.run_cli("supersede", "T-001", "T-003")
        groups = self.project.classify(self.project.load_items())
        self.assertEqual([i["id"] for i in groups["superseded"]], ["T-001"])
        self.assertEqual([i["id"] for i in groups["waiting"]], ["T-002"])
        self.run_cli("mark", "T-003", "--passes", "true", "--evidence", "x")
        groups = self.project.classify(self.project.load_items())
        self.assertEqual([i["id"] for i in groups["ready"]], ["T-002"])
        self.run_cli("supersede", "T-003", "T-001", expect=1)

    def test_split_supersede_waits_for_every_part(self):
        self.add(item("big"), item("needs big", depends_on=["T-001"]), item("part 1"), item("part 2"))
        self.run_cli("supersede", "T-001", "T-003", "T-004")
        self.assertEqual(self.project.load_items()[0]["superseded_by"], ["T-003", "T-004"])
        self.run_cli("mark", "T-003", "--passes", "true", "--evidence", "x")
        groups = self.project.classify(self.project.load_items())
        self.assertIn("T-002", [i["id"] for i in groups["waiting"]])
        self.run_cli("mark", "T-004", "--passes", "true", "--evidence", "x")
        groups = self.project.classify(self.project.load_items())
        self.assertIn("T-002", [i["id"] for i in groups["ready"]])
        self.run_cli("supersede", "T-001", "T-002", expect=1)  # already superseded

    def test_round_fail_without_items_escalates_and_max_rounds_limits(self):
        self.add(item("a"))
        self.pass_plan()
        self.run_cli("mark", "T-001", "--passes", "true", "--evidence", "x")
        self.judge("T-001", all_yes(self.project, "T-001"))
        verdict = set_answer(all_yes(self.project, "ROUND"), "product-satisfaction", "G1", "no")
        self.judge("ROUND", verdict)
        self.assertEqual(self.next()["action"], "escalate")
        config = self.tmp / ".todo-loop/config.json"
        data = json.loads(config.read_text())
        data["loop"]["max_rounds"] = 1
        config.write_text(json.dumps(data))
        self.add(item("more"))
        self.run_cli("mark", "T-002", "--passes", "true", "--evidence", "x")
        self.judge("T-002", all_yes(self.project, "T-002"))
        self.assertEqual(self.next()["action"], "limit")

    def test_prompt_lists_every_applicable_question(self):
        self.add(item("a", category="cli", area="cli"))
        text = self.run_cli("prompt", "T-001")
        for criterion in self.project.criteria_for("T-001"):
            self.assertIn("%s@%s" % (criterion["id"], criterion["version"]), text)
        self.assertIn(".todo-loop/judgements/inbox/T-001.json", text)

    def test_prompt_engine_command_and_headings(self):
        self.add(item("a"))
        text = self.run_cli("prompt", "T-001")
        self.assertIn("run from the project root: `python3 .todo-loop/todo.py <command>`", text)
        self.assertNotIn("\n## Gates", text)
        self.assertIn("Gates (a `no` fails the target):\n- [G1]", text)
        self.assertIn('{"q": "G1", "answer": "yes|no|n/a", "evidence": "..."}', text)

    def test_brief_comes_from_the_project_templates(self):
        self.add(item("a"))
        brief = self.tmp / ".todo-loop/prompts/brief/item.md"
        brief.write_text(brief.read_text() + "\nAlso open the app on a phone.\n")
        self.assertIn("Also open the app on a phone.", self.run_cli("prompt", "T-001"))
        self.assertNotIn("<!--", self.run_cli("prompt", "T-001"))
        brief.write_text("{{nope}}")
        self.assertIn("unknown slot(s) {{nope}}", self.run_cli("prompt", "T-001", expect=1))

    def test_edited_default_criterion_asks_for_plan_items(self):
        self.add(item("a"))
        self.pass_plan()
        self.assertEqual(self.next()["action"], "work")
        path = self.tmp / ".todo-loop/criteria/core/intent.md"
        path.write_text(path.read_text().replace("## Questions\n", "## Questions\n\n- [Q9] (should) Is it fun?\n"))
        self.assertEqual(self.next(), dict(self.next(), action="plan-criterion", criteria=["core-intent"]))

    def test_gaps_reports_questions_failed_on_several_items(self):
        self.add(item("a", area="ui/editor"), item("b", area="ui/list"), item("c"))
        self.pass_plan()
        for target in ("T-001", "T-002", "T-003"):
            self.run_cli("mark", target, "--passes", "true", "--evidence", "x")
            verdict = all_yes(self.project, target)
            if target != "T-003":
                set_answer(verdict, "edge-cases", "Q2", "no")
            self.judge(target, verdict)
        gaps = todo.recurring_gaps(self.project)
        self.assertEqual([g["question"] for g in gaps], ["edge-cases#Q2"])
        self.assertEqual(gaps[0]["targets"], ["T-001", "T-002"])
        self.assertEqual(gaps[0]["areas"], ["ui/editor", "ui/list"])
        self.assertIn("NOT COVERED", self.run_cli("gaps"))
        self.add(item("boundary values everywhere", origin="lens:edge-cases#Q2"))
        gaps = todo.recurring_gaps(self.project)
        self.assertEqual(gaps[0]["covered_by"], [{"id": "T-004", "done": False}])
        self.assertIn("no question", self.run_cli("gaps", "--uncovered"))

    def test_report_starts_with_findings(self):
        self.add(item("a"))
        self.run_cli("mark", "T-001", "--passes", "true", "--evidence", "x")
        report = self.tmp / self.judge("T-001", set_answer(all_yes(self.project, "T-001"),
                                                           "edge-cases", "Q1", "no"))["report"]
        text = report.read_text()
        self.assertLess(text.index("## Findings"), text.index("## core-"))
        self.assertIn("gap edge-cases#Q1", text)

    def test_brief_numbers_plain_criteria_and_lists_earlier_judgements(self):
        self.write_criterion("notes.md", "# Notes\n\nBe nice.\n\n- short output\n- has help (must)\n")
        self.add(item("a"))
        self.run_cli("mark", "T-001", "--passes", "true", "--evidence", "x")
        text = self.run_cli("prompt", "T-001")
        self.assertIn("- [G1] has help", text)
        self.assertIn("- [Q1] (should) short output", text)
        self.assertIn("Be nice.", text)
        self.assertNotIn("Changelog", text)
        verdict = set_answer(all_yes(self.project, "T-001"), "notes", "G1", "no")
        self.judge("T-001", verdict)
        text = self.run_cli("prompt", "T-001")
        self.assertIn("Earlier judgements of this target", text)
        self.assertIn("fail; no: notes#G1", text)

    def test_proposed_items_are_slotted_after_their_dependencies(self):
        self.add(item("setup", priority=10), item("feature", priority=50))
        verdict = set_answer(all_yes(self.project, "PLAN"), "plan-coverage", "G1", "no")
        verdict["proposed_items"] = [item("entry point", depends_on=["T-001"]), item("tail")]
        for proposal in verdict["proposed_items"]:
            proposal.pop("origin")
        self.judge("PLAN", verdict)
        items = self.project.load_items()
        self.assertEqual(items[2]["priority"], 11)
        self.assertEqual(items[3]["priority"], 51)

    def covered_verdict(self, target, evidence):
        verdict = set_answer(all_yes(self.project, target), "edge-cases", "Q1", "no")
        for entry in verdict["criteria"]:
            for a in entry["answers"]:
                if a["answer"] == "no":
                    a["evidence"] = evidence
        return verdict

    def test_gap_covered_by_open_item_is_satisfied(self):
        self.add(item("a"), item("edge work"))
        self.run_cli("mark", "T-001", "--passes", "true", "--evidence", "x")
        result = self.judge("T-001", self.covered_verdict("T-001", "empty input crashes; T-002 covers it"))
        self.assertEqual(result["verdict"], "satisfied")
        self.assertEqual(result["warnings"], [])
        self.assertEqual(result["covered"], {"edge-cases#Q1": ["T-002"]})
        report = (self.project.root / result["report"]).read_text(encoding="utf-8")
        self.assertIn("gap (covered by T-002) edge-cases#Q1", report)
        self.assertEqual(todo.recurring_gaps(self.project, 1)[0]["covered_by"],
                         [{"id": "T-002", "done": False}])

    def test_gap_naming_a_done_item_or_the_target_is_still_a_gap(self):
        self.add(item("a"), item("b"))
        self.run_cli("mark", "T-002", "--passes", "true", "--evidence", "x")
        self.run_cli("mark", "T-001", "--passes", "true", "--evidence", "x")
        for evidence in ("T-002 should have fixed this", "T-001 misses empty input"):
            with self.subTest(evidence=evidence):
                result = self.judge("T-001", self.covered_verdict("T-001", evidence))
                self.assertEqual(result["verdict"], "gap")
                self.assertNotIn("covered", result)
                self.run_cli("mark", "T-001", "--passes", "true", "--evidence", "x")

    def test_record_from_inbox_and_cleanup(self):
        self.add(item("a"))
        self.pass_plan()
        self.run_cli("mark", "T-001", "--passes", "true", "--evidence", "x")
        inbox = self.tmp / ".todo-loop/judgements/inbox/T-001.json"
        inbox.write_text(json.dumps(all_yes(self.project, "T-001")))
        self.run_cli("record-judgement", "T-001", "--dry-run")
        self.assertTrue(inbox.exists())
        self.assertIsNone(self.project.load_items()[0]["judged"])
        self.run_cli("record-judgement", "T-001")
        self.assertFalse(inbox.exists())
        self.assertEqual(self.project.load_items()[0]["judged"]["verdict"], "satisfied")


class AppendOnlyTests(EngineTest):
    def git(self, *args):
        subprocess.run(["git", "-C", str(self.tmp)] + list(args), check=True, capture_output=True)

    def setUp(self):
        super().setUp()
        self.git("init", "-q")
        self.git("config", "user.email", "test@example.com")
        self.git("config", "user.name", "test")
        self.add(item("a"), item("b"))
        self.run_cli("criterion-new", "--id", "tone", "--title", "Tone", "--origin", "user", "--question", "Friendly?")
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "base")

    def edit_items(self, change):
        path = self.tmp / "todo.json"
        items = json.loads(path.read_text())
        change(items)
        path.write_text(json.dumps(items))

    def test_mutable_changes_and_appends_pass(self):
        self.run_cli("mark", "T-001", "--passes", "true", "--evidence", "x", "--priority", "9")
        self.run_cli("mark", "T-002", "--depends-on", "T-001")
        self.assertEqual(self.project.load_items()[1]["depends_on"], ["T-001"])
        self.run_cli("mark", "T-002", "--depends-on", "T-404", expect=1)
        self.run_cli("mark", "T-001", "--depends-on", "T-002", expect=1)  # cycle
        self.add(item("c"))
        self.run_cli("check-append-only")

    def test_removal_reorder_and_edit_fail(self):
        self.edit_items(lambda items: items.pop(0))
        self.assertIn("T-001 was removed", self.run_cli("check-append-only", expect=1))
        self.git("checkout", "--", "todo.json")
        self.edit_items(lambda items: items.reverse())
        self.assertIn("moved", self.run_cli("check-append-only", expect=1))
        self.git("checkout", "--", "todo.json")
        self.edit_items(lambda items: items[1].update(description="changed"))
        self.assertIn("immutable field 'description'", self.run_cli("check-append-only", expect=1))

    def test_criteria_edit_needs_version_bump_and_no_delete(self):
        path = self.tmp / ".todo-loop/criteria/tone.md"
        path.write_text(path.read_text().replace("Friendly?", "Friendly and short?"))
        self.assertIn("version stayed", self.run_cli("check-append-only", expect=1))
        self.run_cli("criterion-bump", "tone", "--note", "shorter")
        self.run_cli("check-append-only")
        path.unlink()
        self.assertIn("was deleted", self.run_cli("check-append-only", expect=1))

    def test_staged_mode_and_hook(self):
        self.edit_items(lambda items: items.pop())
        self.git("add", "todo.json")
        self.run_cli("check-append-only", "--staged", expect=1)
        self.run_cli("install-hook")
        result = subprocess.run(["git", "-C", str(self.tmp), "commit", "-q", "-m", "bad"], capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("was removed", result.stdout + result.stderr)


class TemplateTests(unittest.TestCase):
    def test_example_matches_schema(self):
        root = SCAFFOLD / "templates" / "todo"
        schema = json.loads((root / "schema.json").read_text())
        example = json.loads((root / "example.json").read_text())
        self.assertEqual(todo.schema_errors(example, schema), [])
        self.assertEqual(set(schema["items"]["x-mutable"]), set(todo.ENGINE_MUTABLE))

    def test_custom_template_can_add_fields(self):
        tmp = Path(tempfile.mkdtemp())
        try:
            template = tmp / "tpl"
            template.mkdir()
            schema = json.loads((SCAFFOLD / "templates/todo/schema.json").read_text())
            schema["items"]["properties"]["estimate"] = {"type": "integer", "default": 1}
            (template / "schema.json").write_text(json.dumps(schema))
            (tmp / ".todo-loop").mkdir()
            (tmp / ".todo-loop/config.json").write_text(json.dumps({"template": str(template)}))
            project = todo.Project(tmp)
            new = project.new_item(item("x", estimate=3), [])
            project.save_items([new])
            self.assertEqual(project.load_items()[0]["estimate"], 3)
            del schema["items"]["properties"]["judged"]
            (template / "schema.json").write_text(json.dumps(schema))
            self.assertRaises(todo.TodoError, lambda: todo.Project(tmp).schema)
        finally:
            shutil.rmtree(tmp)


if __name__ == "__main__":
    unittest.main()
