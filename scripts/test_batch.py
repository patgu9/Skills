from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


CLI = Path(__file__).resolve().parents[1] / "agent-dispatch/scripts/batch.py"
VERDICTS = ("BLOCKED", "PASS", " issues ", "FAIL", "Pass+Notes", "BLOCKED: missing Live",
            "ISSUES - stale head", "fail: tests", '{"verdict":"PASS"}', '{"status":"BLOCKED"}',
            '["FAIL"]', '"PASS"')


def task(*writes, deps=(), **fields):
    return dict(writes=list(writes), depends_on=list(deps), task_revision=1, **fields)


class BatchTests(unittest.TestCase):
    def setUp(self):
        self.assertTrue(CLI.is_file(), "Batch control CLI is unavailable")
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.repo = self.root / "repo"
        self.state = self.root / "state"
        self.env = {k: v for k, v in os.environ.items() if not k.startswith(("GIT_", "PANGU_"))}
        self.env.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1",
                        PANGU_STATE_DIR=str(self.state), PYTHONPATH=str(CLI.parent))
        self.git("init", "-q", str(self.repo), cwd=self.root)
        self.git("config", "user.name", "Batch Test")
        self.git("config", "user.email", "batch@example.com")
        (self.repo / "keep").write_text("old")
        self.base = self.commit()

    def git(self, *args, cwd=None):
        return subprocess.run(["git", *args], cwd=cwd or self.repo, env=self.env,
                              capture_output=True, text=True, check=True, timeout=10).stdout.strip()

    def commit(self):
        self.git("add", "-A")
        self.git("commit", "-qm", "test")
        return self.git("rev-parse", "HEAD")

    def call(self, *args, name="wave", cwd=None, data=None, code=0):
        result = subprocess.run([sys.executable, "-B", str(CLI), name, *map(str, args)],
                                cwd=cwd or self.repo, env=self.env, input=json.dumps(data),
                                capture_output=True, text=True, timeout=15)
        if code is None:
            return result.returncode
        self.assertEqual(result.returncode, code, result.stderr + result.stdout)
        if not code:
            return json.loads(result.stdout)

    def init(self, tasks, **kwargs):
        self.call("init", "-", data=dict(batch_revision=1, tasks=tasks), **kwargs)

    def test_documented_batch_plan(self):
        instructions = (CLI.parents[1] / "SKILL.md").read_text(encoding="utf-8")
        section = instructions.split("\n### Run a batch\n", 1)[1].split("\n## ", 1)[0]
        example = section.split("<<'JSON'\n", 1)[1].split("\nJSON\n", 1)[0]
        state = self.call("init", "-", data=json.loads(example))
        for key in ("wire", "client", "audit"):
            self.assertEqual(state["ready"], [key])
            self.call("claim", key, 1, 1, "pool-id")
            self.call("check", key, 1, 1, self.base)
            state = self.call("complete", key, 1, 1, self.base, "review-" + key)
        self.call("integrate", 1, self.base, "review-integration")
        self.assertFalse(self.call("ship", 1)["draft"])

    def test_graph_and_literal_scopes(self):
        (self.repo / "link").symlink_to(self.root)
        for path in ("", ".", "/src", "../x", "src/../x", "src//x", "src/./x", "a\\b",
                     "*.py", "a?", "[x]", ":!keep", ".git/config", "link/file"):
            self.init({"a": task(path)}, code=1)
        for tasks in ({"a": task(deps=["b"])},
                      {"a": task(deps=["b"]), "b": task(deps=["a"])},
                      {"a": task("src/"), "b": task("SRC/x")},
                      {"a": task("src/x", excluded_scope=["src"])},
                      {"a": task("src", excluded_scope=["src/x"])}):
            self.init(tasks, code=1)
        self.call("init", "-", data=dict(batch_revision=1, tasks={"a": task("src/x")},
                                         excluded_scope=["src"]), code=1)
        self.init({"a": task("src/"), "b": task(deps=["a"]),
                   "c": task("src/x", deps=["b"]), "d": task("src2")})
        self.call("claim", "c", 1, 1, "p", code=1)
        self.call("claim", "a", 1, 1, "p")
        self.call("claim", "d", 1, 1, "p")
        self.assertEqual(self.state.stat().st_mode & 0o777, 0o700)

    def test_atomic_machine_caps_and_cooldown(self):
        other = self.root / "clone"
        self.git("clone", "-q", str(self.repo), str(other))
        self.init({str(i): task("f" + str(i)) for i in range(24)})
        self.init({str(i): task() for i in range(6)}, cwd=other)
        with ThreadPoolExecutor(24) as workers:
            codes = list(workers.map(lambda i: self.call("claim", i, 1, 1, "p", code=None), range(24)))
        self.assertEqual(sorted(codes), [0] * 3 + [1] * 21)
        for i in range(4):
            self.call("claim", i, 1, 1, "p", cwd=other)
        self.call("claim", 4, 1, 1, "p", cwd=other, code=1)
        self.call("release", 0, 1, 1, cwd=other)
        self.call("cooldown", "p", 3600)
        self.call("claim", 4, 1, 1, "p", cwd=other, code=1)
        self.call("claim", 4, 1, 1, "q", cwd=other)
        self.init({"x": task("x")}, name="next", cwd=other)
        self.call("claim", "x", 1, 1, "q", name="next", cwd=other, code=1)
        self.call("release", codes.index(0), 1, 1)
        self.call("claim", "x", 1, 1, "q", name="next", cwd=other)

    def test_authorize_is_read_only_and_repo_scoped(self):
        linked = self.root / "linked"
        other = self.root / "clone"
        self.git("worktree", "add", "-q", "--detach", str(linked))
        self.git("clone", "-q", str(self.repo), str(other))
        probe = """
from batch import authorize
import sys
try:
    for stage in sys.argv[1:]:
        authorize('wave', 'a', 1, 1, stage)
except ValueError:
    sys.exit(3)
"""
        def check(cwd, expected, *stages):
            result = subprocess.run([sys.executable, "-B", "-c", probe, *stages], cwd=cwd,
                                    env=self.env, capture_output=True, text=True, timeout=10)
            self.assertEqual(result.returncode, expected, result.stderr)

        check(linked, 3, "red")
        self.assertFalse(self.state.exists())
        self.init({"a": task("a")})
        check(linked, 3, "red")
        self.call("claim", "a", 1, 1, "p")
        before = self.call("status")
        check(linked, 0, "scaffold", "red", "green", "module", "verify", "benchmark")
        check(linked, 3, "ship")
        check(other, 3, "verify")
        self.assertEqual(self.call("resume", cwd=linked), before)
        self.call("replan", "-", data=dict(batch_revision=2, tasks={"a": task("b")}))
        check(linked, 3, "red")
        self.call("claim", "a", 2, 2, "p")
        check(linked, 3, "red")

    def test_executor_rejects_checkout_missing_claimed_foundation(self):
        linked = self.root / "earlier"
        self.git("worktree", "add", "-q", "--detach", str(linked))
        (self.repo / "schema").write_text("v1")
        self.commit()
        self.init({"a": task("a")})
        self.call("claim", "a", 1, 1, "pool")
        probe = "from batch import authorize; authorize('wave','a',1,1,'red')"
        result = subprocess.run([sys.executable, "-B", "-c", probe], cwd=linked,
                                env=self.env, capture_output=True, text=True, timeout=10)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("ancestry", result.stderr)

    def test_live_executor_and_pre_edit_check_honor_release(self):
        self.init({"wire": task("wire")})
        self.call("claim", "wire", 1, 1, "pool")
        args = ["wave", "wire", "1", "1"]
        cmd = [sys.executable, "-B", CLI.with_name("batch_run.py"), *args, "green",
               "--", sys.executable, "-c", "print('done')"]
        def run():
            return subprocess.run(cmd, cwd=self.repo, env=self.env, capture_output=True,
                                  text=True, timeout=10)

        result = run()
        self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
        receipt = json.loads(result.stdout)
        self.assertEqual(receipt["head"], self.base)
        self.assertGreaterEqual(receipt["wait_seconds"], 0)
        self.assertGreater(receipt["run_seconds"], 0)
        self.assertEqual(self.call("check", "wire", 1, 1, self.base)["head"], self.base)
        self.call("check", "wire", 1, 1, "0" * 40, code=1)
        self.call("release", "wire", 1, 1)
        self.call("check", "wire", 1, 1, self.base, code=1)
        denied = run()
        self.assertNotEqual(denied.returncode, 0)
        self.assertEqual(json.loads(denied.stdout)["status"], "unauthorized")
        self.assertNotIn("done", denied.stderr)

    def test_ship_keeps_unconfirmed_contract_status_even_without_inline_marker(self):
        self.init({"a": task("doc")})
        self.call("claim", "a", 1, 1, "pool")
        contract = self.repo / "doc/offline-voice/product-design.md"
        contract.parent.mkdir(parents=True)
        contract.write_text("- Status: Assumed (unattended)\n")
        head = self.commit()
        self.call("complete", "a", 1, 1, head, "review")
        self.call("integrate", 1, head, "review")
        self.assertTrue(self.call("ship", 1)["draft"])

    def test_replan_invalidates_descendants_and_preserves_other_results(self):
        tasks = {"a": task("a"), "b": task(deps=["a"]), "c": task(deps=["b"]), "d": task()}
        self.init(tasks)
        for key in "abdc":
            self.call("claim", key, 1, 1, "p")
            if key == "a":
                (self.repo / "a").write_text("new")
                head = self.commit()
            if key != "c":
                self.call("complete", key, 1, 1, head, "review-1")
        before = self.call("status")
        tasks["a"] = task("d", deps=["c"])
        plan = dict(batch_revision=2, tasks=tasks)
        self.call("replan", "-", data=plan, code=1)
        self.assertEqual(self.call("status"), before)
        tasks["a"] = task("d")
        self.call("replan", "-", data=plan)
        self.call("replan", "-", data=plan, code=1)
        status = self.call("resume")
        self.assertEqual(status["ready"], ["a"])
        self.assertEqual(set(status["results"]), {"d"})
        self.assertFalse(status["claims"])
        for key in "abc":
            self.assertEqual(status["tasks"][key]["task_revision"], 2)
        self.call("complete", "c", 1, 1, head, "stale", code=1)
        self.call("claim", "a", 2, 1, "p", code=1)
        self.call("claim", "a", 2, 2, "p")

    def test_verdict_cannot_complete_claim_or_unlock_dependent(self):
        self.init({"M1": task("src"), "M2": task(deps=["M1"])})
        claimed = self.call("claim", "M1", 1, 1, "pool")
        for verdict in VERDICTS:
            self.call("complete", "M1", 1, 1, self.base, verdict, code=1)
            state = self.call("resume")
            self.assertEqual(state["claims"], claimed["claims"])
            self.assertEqual(state["results"], {})
            self.assertEqual(state["ready"], [])
        self.call("claim", "M2", 1, 1, "pool", code=1)
        ref = "reviews/M1-PASS.json"
        state = self.call("complete", "M1", 1, 1, self.base, ref)
        self.assertEqual(state["results"]["M1"]["verifier"], ref)
        self.assertEqual(state["ready"], ["M2"])

    def test_verdict_cannot_replace_integration_reference(self):
        self.init({"a": task()})
        self.call("claim", "a", 1, 1, "pool")
        self.call("complete", "a", 1, 1, self.base, "review-a")
        for verdict in VERDICTS:
            self.call("integrate", 1, self.base, verdict, code=1)
        self.assertIsNone(self.call("resume")["integration"])
        self.call("ship", 1, code=1)
        ref = "https://example.org/issues/42#review"
        state = self.call("integrate", 1, self.base, ref)
        self.assertEqual(state["integration"]["verifier"], ref)
        self.assertFalse(self.call("ship", 1)["draft"])

    def test_completion_uses_pinned_diff_including_deleted_paths(self):
        self.init({"a": task("new")})
        self.call("claim", "a", 1, 1, "p")
        (self.repo / "keep").rename(self.repo / "new")
        head = self.commit()
        self.call("complete", "a", 1, 1, head, "review", code=1)
        (self.repo / "keep").write_text("old")
        head = self.commit()
        for args in ((1, 1, self.base, "review"), (1, 1, head, " "), (2, 1, head, "review"),
                     (1, 2, head, "review")):
            self.call("complete", "a", *args, code=1)
        self.call("complete", "a", 1, 1, head, "review")
        receipt = self.call("status")["results"]["a"]
        self.assertEqual((receipt["base"], receipt["head"], receipt["verifier"]),
                         (self.base, head, "review"))
        self.assertEqual(receipt["paths"], ["new"])

    def test_ship_requires_current_integration_and_carries_decisions(self):
        tasks = {"a": task("doc/")}
        self.call("init", "-", data=dict(batch_revision=1, tasks=tasks, open_decisions=["units"]))
        self.call("integrate", 1, self.base, "review", code=1)
        self.call("claim", "a", 1, 1, "p")
        contract = self.repo / "doc/demo/product-design.md"
        contract.parent.mkdir(parents=True)
        contract.write_text("- Assumed default (TBD): seconds, matches UI\n")
        head = self.commit()
        self.call("complete", "a", 1, 1, head, "review")
        self.call("ship", 1, code=1)
        self.call("integrate", 1, self.base, "review", code=1)
        self.call("integrate", 1, head, " ", code=1)
        self.call("integrate", 1, head, "review-2")
        result = self.call("ship", 1)
        self.assertTrue(result["draft"])
        self.assertIn("units", result["open_decisions"])
        self.assertIn("Assumed default (TBD): seconds", str(result["open_decisions"]))
        plan = dict(batch_revision=2, tasks=tasks)
        self.call("replan", "-", data=plan, code=1)
        self.call("ship", 1)
        plan["resolved_decisions"] = ["units"]
        self.call("replan", "-", data=plan)
        self.call("ship", 2, code=1)
        self.call("integrate", 2, head, "review-3")
        self.assertTrue(self.call("ship", 2)["draft"])
        contract.write_text("- Status: Agreed\n")
        new_head = self.commit()
        self.call("ship", 2, code=1)
        self.call("integrate", 2, new_head, "review-4")
        self.assertFalse(self.call("ship", 2)["draft"])

    def test_release_revokes_old_receipts_and_unlocks_competing_batch(self):
        self.init({"a": task("src")})
        self.init({"b": task("src/x")}, name="next")
        self.call("claim", "a", 1, 1, "p")
        self.call("claim", "b", 1, 1, "p", name="next", code=1)
        self.call("release", "a", 1, 1)
        self.call("claim", "b", 1, 1, "p", name="next")
        self.call("release", "b", 1, 1, name="next")
        self.call("claim", "a", 1, 2, "p")
        self.call("release", "a", 1, 1, code=1)
        self.call("complete", "a", 1, 1, self.base, "old", code=1)
        self.assertIn("a", self.call("resume")["claims"])

    def test_subdirectory_cannot_hide_deletions_or_contract_defaults(self):
        self.git("config", "diff.relative", "true")
        self.init({"a": task("doc")})
        self.call("claim", "a", 1, 1, "p")
        contract = self.repo / "doc/demo/product-design.md"
        contract.parent.mkdir(parents=True)
        contract.write_text("- Assumed default (TBD): seconds\n")
        (self.repo / "keep").unlink()
        head = self.commit()
        subdir = self.repo / "empty"
        subdir.mkdir()
        self.call("complete", "a", 1, 1, head, "review", cwd=subdir, code=1)
        (self.repo / "keep").write_text("old")
        head = self.commit()
        self.call("complete", "a", 1, 1, head, "review")
        self.call("integrate", 1, head, "review")
        self.assertTrue(self.call("ship", 1, cwd=contract.parent)["draft"])

    def test_dependency_and_integration_need_the_completed_head(self):
        linked = self.root / "linked"
        self.git("worktree", "add", "-q", "--detach", str(linked))
        self.init({"a": task("a"), "b": task(deps=["a"])})
        self.call("claim", "a", 1, 1, "p", cwd=linked)
        (linked / "a").write_text("worker output")
        self.git("add", "a", cwd=linked)
        self.git("commit", "-qm", "worker", cwd=linked)
        head = self.git("rev-parse", "HEAD", cwd=linked)
        self.call("complete", "a", 1, 1, head, "review", cwd=linked)
        self.call("claim", "b", 1, 1, "p", code=1)
        self.call("claim", "b", 1, 1, "p", cwd=linked)
        self.call("complete", "b", 1, 1, head, "review", cwd=linked)
        self.call("integrate", 1, self.base, "review", code=1)
        self.git("merge", "--ff-only", head)
        self.call("integrate", 1, head, "review")
        self.assertFalse(self.call("ship", 1)["draft"])
