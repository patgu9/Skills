import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


GATE = Path(__file__).resolve().parents[1] / "ship/scripts/check_ship_gate.py"


class ShipGate(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.repo = Path(directory.name)
        self.git("init", "-q", "-b", "main")
        self.git("config", "user.name", "Ship Test")
        self.git("config", "user.email", "ship@example.org")
        self.base = self.commit("README.md", "base\n")
        self.git("switch", "-qc", "feature")
        self.head = self.commit("code", "a b\n")
        self.receipt = self.verify(self.base, self.head)
        self.data = dict(verification=self.receipt, target="main", open_decisions=[])

    def git(self, *args, data=None):
        return subprocess.run(["git", *args], cwd=self.repo, input=data, capture_output=True,
                              check=True, timeout=10).stdout

    def commit(self, name, text):
        (self.repo / name).write_text(text)
        self.git("add", name)
        self.git("commit", "-qm", name)
        return self.git("rev-parse", "HEAD").decode().strip()

    def verify(self, base, head):
        diff = self.git("diff", base, head)
        patch = self.git("patch-id", "--verbatim", data=diff).split()[0].decode()
        return dict(verdict="PASS", scope="delivery", base=base, head=head, patch_id=patch)

    def check(self, action, expected, **inputs):
        payload = dict({"authority": action}, **inputs)
        raw = payload.pop("raw", json.dumps(payload))
        result = subprocess.run([sys.executable, "-B", str(GATE), action], cwd=self.repo,
                                input=raw, text=True, capture_output=True, timeout=15)
        self.assertEqual(result.returncode, expected, result.stderr)
        if expected:
            self.assertTrue(result.stderr.strip())
            self.assertNotIn("Traceback", result.stderr)
        else:
            self.assertEqual(json.loads(result.stdout)["action"], action)

    def test_wrong_baseline_omits_earlier_work_even_with_matching_tip(self):
        tip = self.commit("extra.md", "notes\n")
        self.data["verification"] = self.verify(self.head, tip)
        self.check("publish", 1, **self.data)
        self.data["verification"] = dict(self.receipt, head=tip)
        self.check("publish", 1, **self.data)
        self.git("switch", "-q", "main")
        target = self.commit("other", "unrelated\n")
        self.git("switch", "-q", "feature")
        self.data.update(target=target, verification=self.verify(self.base, tip))
        self.check("publish", 0, **self.data)

    def test_nested_checkout_cannot_hide_docs_with_relative_diff(self):
        self.git("config", "diff.relative", "true")
        source = self.repo / "src"
        source.mkdir()
        self.commit("src/change", "new\n")
        tip = self.commit("extra.md", "also delivered\n")
        full = self.verify(self.base, tip)
        self.repo = source
        self.data["verification"] = self.verify(self.base, tip)
        self.assertNotEqual(self.data["verification"]["patch_id"], full["patch_id"])
        self.check("publish", 1, **self.data)
        self.data["verification"] = full
        self.check("publish", 0, **self.data)

    def test_whitespace_and_stale_head_require_refreshed_receipt(self):
        tip = self.commit("code", "a  b\n")
        self.check("draft", 1, **self.data)
        self.receipt["head"] = tip
        self.check("draft", 1, **self.data)
        self.data["verification"] = self.verify(self.base, tip)
        self.check("draft", 0, **self.data)
        self.git("commit", "-qm", "same patch", "--allow-empty")
        self.check("draft", 1, **self.data)

    def test_delivery_verdict_and_git_evidence(self):
        self.receipt["verdict"] = "PASS+NOTES"
        self.check("publish", 0, **self.data)
        for invalid in ({"scope": "slice"}, {"verdict": "ISSUES"}, {"base": self.base[:9]},
                        {"patch_id": None}, {"head": "HEAD"}):
            self.check("publish", 1, **dict(self.data, verification=dict(self.receipt, **invalid)))
        self.check("publish", 1, **dict(self.data, target="missing"))
        self.check("publish", 1, **dict(self.data, verification=None))

    def test_open_decisions_only_allow_authorized_draft(self):
        self.data.update(pr_head=self.head, human_review_required=False)
        for action in ("publish", "ready", "merge"):
            self.check(action, 0, **self.data)
            self.check(action, 1, **dict(self.data, authority="draft"))
            self.check(action, 1, **dict(self.data, open_decisions=["TBD"]))
        self.check("draft", 1, **self.data, authority=None)
        self.check("draft", 0, **dict(self.data, open_decisions=["TBD"]))

    def test_pr_head_and_required_human_approval(self):
        self.data.update(human_review_required=True, human_approved=True)
        for action in ("ready", "merge"):
            self.check(action, 1, **self.data)
            self.check(action, 1, **self.data, pr_head=self.base)
            self.check(action, 0, **self.data, pr_head=self.head)
        self.data.update(pr_head=self.head)
        self.check("merge", 1, **self.data, authority="publish")
        del self.data["human_approved"]
        self.check("merge", 1, **self.data)
        for approval in (False, 1, "true"):
            self.check("merge", 1, **self.data, human_approved=approval)
        del self.data["human_review_required"]
        self.check("merge", 1, **self.data)

    def test_pr15_above_ceiling_blocks_deletion_until_retarget_confirmed(self):
        prs = [dict(number=14, baseBranch="main"), dict(number=15, baseBranch="lower")]
        data = dict(branch="lower", inventory_complete=True, open_prs=prs)
        self.check("delete", 1, **data)
        prs[1]["baseBranch"] = "main"
        self.check("delete", 0, **data)
        self.check("delete", 1, **data, authority="merge")
        for invalid in ({"inventory_complete": False}, {"inventory_complete": 1},
                        {"open_prs": None}, {"open_prs": [{"number": 15}]},
                        {"open_prs": [dict(number=15, baseBranch="lower ")]}):
            self.check("delete", 1, **dict(data, **invalid))
        self.check("delete", 0, **dict(data, open_prs=[]))
        del data["inventory_complete"]
        self.check("delete", 1, **data)

    def test_malformed_or_missing_evidence(self):
        for raw in ("{", "null", "[]", '{"authority":"merge","authority":"publish",'
                    + json.dumps(self.data)[1:]):
            self.check("publish", 1, raw=raw)
        for decisions in (None, False, {}, "", [None]):
            self.check("draft", 1, **dict(self.data, open_decisions=decisions))
        del self.data["open_decisions"]
        self.check("publish", 1, **self.data)
