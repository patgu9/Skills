import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


CLI = Path(__file__).resolve().parents[1] / "verify/scripts/check_verification_gate.py"
SHIP = Path(__file__).resolve().parents[1] / "ship/scripts/check_ship_gate.py"
CONTRACT = "doc/voice/product-design.md"
DESIGN = """# Voice

| ID | Check window | Desired outcome |
| --- | --- | --- |
| SC1 | Pre-ship | Replay and Live both translate |
| SC2 | Post-launch | Retention after 30 days |

ID | Outcome
--- | ---
`SC3` | Meeting receives translated audio
"""


def passed(ref):
    return {"status": "PASS", "ref": ref}


class VerificationGateTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        self.env.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")
        self.git("init", "-q")
        self.git("config", "user.email", "test@example.com")
        self.git("config", "user.name", "Gate Test")
        self.git("commit", "--allow-empty", "-qm", "Base")
        base = self.git("rev-parse", "HEAD")
        self.git("checkout", "-qb", "target")
        self.git("commit", "--allow-empty", "-qm", "Trunk advanced")
        self.git("checkout", "-qb", "feature", base)
        self.contract = self.root / CONTRACT
        self.contract.parent.mkdir(parents=True)
        self.contract.write_text(DESIGN)
        self.git("add", CONTRACT)
        self.git("commit", "-qm", "Feature")
        head = self.git("rev-parse", "HEAD")
        diff = self.git("diff", f"{base}..{head}") + "\n"
        patch_id = self.git("patch-id", "--verbatim", data=diff).split()[0]
        self.pin = dict(base=base, head=head, patch_id=patch_id, scope="delivery")
        exemptions = {"interrogate": "Uncontested low-risk single layer",
                      "verify-formal": "No covered or newly risky invariant",
                      "benchmark-checklist": "No performance objective"}
        self.requirements = dict(self.pin, contract=CONTRACT, authors=["writer"],
                                 verifiers=["tester"], exemptions=exemptions,
                                 criteria={"SC1": ["Replay", "Live"], "SC3": ["meeting"]})
        gates = {k: dict(action="EXEMPT", reason=v) for k, v in exemptions.items()}
        gates.update({"code-hygiene": dict(action="RAN", **passed("cleanup#1")),
                      "blast-radius": dict(action="RAN", **passed("downstream#2"))})
        self.receipts = dict(self.pin, gates=gates, verifiers={"tester": passed("review#7")},
                             evidence={"SC1": {"Replay": passed("fixture#2"), "Live": passed("live#4")},
                                       "SC3": {"meeting": passed("meeting#9")}})

    def git(self, *args, data=None):
        return subprocess.run(["git", *args], cwd=self.root, env=self.env, input=data,
                              capture_output=True, text=True, timeout=10, check=True).stdout.rstrip("\n")

    def check(self, verdict, *gaps, raw=None, cwd=None):
        data = dict(requirements=self.requirements, receipts=self.receipts)
        run = subprocess.run([sys.executable, str(CLI), "--target", "target"], cwd=cwd or self.root,
                             env=self.env, text=True, input=json.dumps(data) if raw is None else raw,
                             capture_output=True, timeout=15)
        self.assertEqual(run.returncode, 0 if verdict.startswith("PASS") else 1, run.stderr + run.stdout)
        self.assertEqual(run.stderr, "")
        result = json.loads(run.stdout)
        self.assertEqual(result["verdict"], verdict, result)
        for gap in gaps:
            self.assertIn(gap, run.stdout)
        if not run.returncode:
            for key in self.pin:
                self.assertEqual(result[key], self.requirements[key])
            self.assertEqual(result["patch_id"], self.pin["patch_id"])
        return result

    def test_relative_diff_cannot_hide_docs_from_nested_checkout(self):
        src = self.root / "src"
        src.mkdir()
        (src / "voice.py").write_text("enabled = True\n")
        self.git("add", "src")
        self.git("commit", "-qm", "Enable voice")
        self.git("config", "diff.relative", "true")
        partial = self.git("diff", "--relative=src", self.pin["base"], "HEAD", "--", "src") + "\n"
        for record in (self.requirements, self.receipts):
            record.update(head=self.git("rev-parse", "HEAD"),
                          patch_id=self.git("patch-id", "--verbatim", data=partial).split()[0])
        self.check("BLOCKED", "patch_id", cwd=src)

    def test_ship_accepts_real_verification_receipt_with_local_diff_overrides(self):
        self.git("config", "diff.relative", "true")
        self.git("config", "diff.local.textconv", "false")
        (self.root / ".git/info/attributes").write_text("*.md diff=local\n")
        self.env["GIT_EXTERNAL_DIFF"] = "false"
        receipt = self.check("PASS", cwd=self.contract.parent)
        evidence = dict(authority="publish", target="target", verification=receipt, open_decisions=[])
        run = subprocess.run([sys.executable, str(SHIP), "publish"], cwd=self.root,
                             env=self.env, text=True, input=json.dumps(evidence),
                             capture_output=True, timeout=15)
        self.assertEqual(run.returncode, 0, run.stderr)
        result = json.loads(run.stdout)
        for key in ("base", "head", "patch_id"):
            self.assertEqual(result[key], self.pin[key])

    def test_git_replacement_cannot_change_verified_tree(self):
        self.git("replace", "HEAD", "target")
        self.check("PASS")

    def test_criss_cross_history_requires_unique_merge_base(self):
        left, right = self.pin["head"], self.git("rev-parse", "target")
        for branch, a, b in (("target", left, right), ("feature", right, left)):
            tip = self.git("commit-tree", a + "^{tree}", "-p", a, "-p", b, "-m", branch)
            self.git("update-ref", "refs/heads/" + branch, tip)
        self.check("BLOCKED", "merge base")

    def test_pass_with_legacy_but_without_post_launch_metric(self):
        self.check("PASS")
        self.receipts["notes"] = ["Room perception remains subjective"]
        self.check("PASS+NOTES")

    def test_omissions_from_both_inputs_use_committed_contract(self):
        self.contract.write_text("# Local rewrite")
        for key in ("SC1", "SC3"):
            del self.requirements["criteria"][key]
            del self.receipts["evidence"][key]
            self.check("BLOCKED", key)

    def test_sc_cells_are_not_headers_or_removed_by_empty_columns(self):
        self.contract.write_text(DESIGN + """
| Check window | ID | Field |
| --- | --- | --- |
|| **SC4** | Active |
| Pre-ship | SC5 | ID |
""")
        self.git("commit", "-qam", "Additional outcomes")
        head = self.git("rev-parse", "HEAD")
        diff = self.git("diff", f"{self.pin['base']}..{head}") + "\n"
        for record in (self.requirements, self.receipts):
            record.update(head=head, patch_id=self.git("patch-id", "--verbatim", data=diff).split()[0])
        self.check("BLOCKED", "SC4", "SC5")

    def test_replay_cannot_replace_live_even_with_notes(self):
        self.receipts["notes"] = ["Human can try Live later"]
        del self.receipts["evidence"]["SC1"]["Live"]
        self.check("BLOCKED", "SC1", "Live")

    def test_build_cannot_replace_meeting(self):
        self.receipts["evidence"]["SC3"] = {"build": passed("compile#3")}
        self.check("BLOCKED", "SC3", "meeting")

    def test_missing_or_extra_conditional_gate(self):
        gates = self.receipts["gates"]
        gates["lint"] = gates.pop("interrogate")
        self.check("BLOCKED", "interrogate")
        gates["interrogate"] = gates["lint"]
        self.check("BLOCKED", "lint")

    def test_conditional_gates_need_exact_exemption_or_run_proof(self):
        gates = self.receipts["gates"]
        gates["interrogate"]["reason"] = "Skipped"
        del gates["code-hygiene"]["ref"]
        gates["blast-radius"] = dict(action="EXEMPT", reason="No downstream impact")
        self.check("BLOCKED", "interrogate", "code-hygiene", "blast-radius")

    def test_phase_needs_sourced_mapping_and_is_not_delivery(self):
        self.requirements.update(scope="phase", phase="P1", phases={"SC1": "P1", "SC3": "P2"})
        self.receipts.update(scope="phase", phase="P1")
        del self.requirements["criteria"]["SC3"]
        del self.receipts["evidence"]["SC3"]
        self.check("BLOCKED", "source")
        self.requirements["source"] = "plan.md#phases"
        self.check("PASS")
        del self.requirements["phases"]["SC3"]
        self.check("BLOCKED", "SC3")
        self.requirements["phases"]["SC3"] = "P2"
        self.receipts["scope"] = self.requirements["scope"] = "delivery"
        self.check("BLOCKED", "SC3")

    def test_non_author_and_all_assigned_verdicts_required(self):
        self.requirements["authors"].append("tester")
        self.check("BLOCKED", "tester")
        self.requirements["authors"].pop()
        self.requirements["verifiers"].append("auditor")
        self.check("BLOCKED", "auditor")
        self.receipts["verifiers"]["auditor"] = dict(status="BLOCKED", ref="missing device#4")
        self.check("BLOCKED", "auditor")

    def test_failure_beats_blockers_and_notes(self):
        self.receipts["notes"] = ["One follow-up"]
        del self.receipts["gates"]["verify-formal"]
        for item in (self.receipts["evidence"]["SC1"]["Live"], self.receipts["verifiers"]["tester"],
                     self.receipts["gates"]["code-hygiene"]):
            item["status"] = "ISSUES" if item is self.receipts["verifiers"]["tester"] else "FAIL"
            self.check("FAIL", "verify-formal")
            item["status"] = "PASS"

    def test_both_pins_must_match_git(self):
        for key in ("head", "base", "patch_id"):
            with self.subTest(key=key):
                self.receipts[key] = "0" * 40
                self.check("BLOCKED", key)
                self.requirements[key] = "0" * 40
                self.check("BLOCKED", key)
                self.requirements[key] = self.receipts[key] = self.pin[key]
        self.git("commit", "--allow-empty", "-qm", "New head, same patch")
        self.check("BLOCKED", "head")

    def test_malformed_and_placeholder_proof(self):
        for raw in ("{", "[]", '{"requirements": 1}', '{"receipts": {}, "receipts": {}}'):
            with self.subTest(raw=raw):
                self.check("BLOCKED", raw=raw)
        self.receipts["evidence"]["SC1"]["Live"]["ref"] = "  TBD "
        self.receipts["verifiers"]["tester"] = []
        self.requirements["criteria"]["SC3"] = []
        self.check("BLOCKED", "Live", "tester", "SC3")

    def test_missing_contract_requires_explicit_architect_fallback(self):
        del self.requirements["contract"]
        self.check("BLOCKED", "contract")
        self.requirements.update(product_exemption="Directed engineering feature, decision#3",
                                 architecture="Architecture handoff#6")
        self.requirements["criteria"] = {"outcome1": ["CLI"]}
        self.receipts["evidence"] = {"outcome1": {"CLI": passed("cli#9")}}
        self.check("PASS")
