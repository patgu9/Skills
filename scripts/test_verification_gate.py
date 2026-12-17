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
INSTALL = """# Personal voice

| ID | Check window | Desired outcome |
| --- | --- | --- |
| SC7 | Pre-ship | Install from official source, mirror or local directory |

- **F6-AC2.** Online installation downloads the pinned pre-converted 2-stage Core ML archive
- **F6-AC5.** Allow local import

| Example | Related rule | Given | When | Then |
| --- | --- | --- | --- | --- |
| F6-E3: Staged online install activates cleanly | F6-AC2, F6-AC4 | valid archive | install | ready |
| F6-E6: Local directory import valid vs tampered | F6-AC5 | folder | import | verify |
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

    def commit_contract(self, document):
        self.contract.write_text(document)
        self.git("commit", "-qam", "Update contract")
        head = self.git("rev-parse", "HEAD")
        diff = self.git("diff", self.pin["base"], head) + "\n"
        self.pin.update(head=head, patch_id=self.git("patch-id", "--verbatim", data=diff).split()[0])
        for record in (self.requirements, self.receipts):
            record.update(self.pin)

    def prove(self, criteria):
        self.requirements["criteria"] = criteria
        self.receipts["evidence"] = {
            key: {channel: passed(f"{key}/{channel}#1") for channel in channels}
            for key, channels in criteria.items()
        }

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
        (self.root / ".git/info/grafts").write_text(self.pin["head"] + "\n")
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

    def test_local_import_cannot_replace_online_install(self):
        self.commit_contract(INSTALL)
        self.contract.write_text("# Local rewrite")
        local = {"SC7": ["local"], "F6-AC5": ["local"], "F6-E6": ["local"]}
        self.prove(local)
        self.check("BLOCKED", "F6-AC2", "F6-E3")
        self.prove(dict(local, **{"F6-AC2": ["official"]}))
        self.check("BLOCKED", "F6-E3")
        self.prove(dict(local, **{"F6-AC2": ["official"], "F6-E3": ["official"]}))
        self.check("PASS")

    def test_phase_maps_all_declarations_but_requires_only_current_proof(self):
        self.commit_contract(INSTALL + """
ID | Required channels
--- | ---
F6-E3 | official, mirror
""")
        phases = {"SC7": "P1", "F6-AC5": "P1", "F6-E6": "P1"}
        self.requirements.update(scope="phase", phase="P1", phases=phases, source="plan.md")
        self.receipts.update(scope="phase", phase="P1")
        self.prove({key: ["local"] for key in phases})
        self.check("BLOCKED", "F6-AC2", "F6-E3")
        phases.update({"F6-AC2": "P2", "F6-E3": "P2"})
        self.check("PASS")
        self.requirements["phase"] = self.receipts["phase"] = "P2"
        self.prove({"F6-AC2": ["official"]})
        self.check("BLOCKED", "F6-E3")
        self.prove({"F6-AC2": ["official"], "F6-E3": ["official"]})
        self.check("BLOCKED", "mirror")
        self.prove({"F6-AC2": ["official"], "F6-E3": ["official", "mirror"]})
        self.check("PASS")

    def test_inline_example_and_rule_without_success_table(self):
        self.commit_contract("""- **F3-AC1.** Retry within 60 seconds.
- **F3-E2 (F3-AC1, F3-AC2): Expired retry key.**
  - **Given** an expired key
  - **When** the caller retries
  - **Then** reject the request
""")
        self.prove({"F3-AC1": ["CLI"]})
        self.check("BLOCKED", "F3-E2")
        self.prove({"F3-AC1": ["CLI"], "F3-E2": ["CLI"]})
        self.check("PASS")

    def test_space_delimited_rules_and_examples(self):
        self.commit_contract(DESIGN + """
- F2-AC1 仅在按键后开始计时。
- F2-E1 按键前的事件不计入。

| Rule | Example | Expected result |
| --- | --- | --- |
| F1-AC1 Check version | F1-E1 Matching helper | Start |
""")
        keys = ("F1-AC1", "F1-E1", "F2-AC1", "F2-E1")
        self.check("BLOCKED", *keys)
        self.prove({**self.requirements["criteria"], **dict.fromkeys(keys, ["CLI"])})
        self.check("PASS")

    def test_prose_references_and_fenced_declarations_are_not_checks(self):
        self.commit_contract(DESIGN + """
F8-AC1 and F8-E1 remain out of scope. See SC8.
- See **F8-AC2.** and F8-E2 for historical behavior.

````md
```
| ID | Required channels |
| --- | --- |
| SC8 | |
- **F8-AC3.** Example only
````
~~~markdown
| Example | Related rule |
| --- | --- |
| F8-E3: Ignore | F8-AC3 |
~~~
""")
        self.check("PASS")

    def test_list_fences_cannot_hide_later_requirements(self):
        self.commit_contract(DESIGN + """
1. ```text
   Example only
   ```

| ID | Required channels |
| --- | --- |
| SC4 | CLI |
| F1-E1 | CLI |
| SC1 | Mirror |
""")
        self.check("BLOCKED", "SC4", "F1-E1", "Mirror")
        self.prove({**self.requirements["criteria"], "SC1": ["Replay", "Live", "Mirror"],
                    "SC4": ["CLI"], "F1-E1": ["CLI"]})
        self.check("PASS")

    def test_required_channels_inline_and_separate_are_additive(self):
        self.commit_contract("""| Check window | ID | Required channels |
| --- | --- | --- |
| Pre-ship | **SC7** | official, local |
| Post-launch | SC8 | analytics |
| Post-launch | F6-E3 | resume |

| Example | Related rule | Required channels |
| --- | --- | --- |
| F6-E3: Online | F6-AC2 | official, mirror |

Required channels | ID
--- | ---
mirror | SC7
official, mirror | `F6-AC2`
""")
        complete = {"SC7": ["local", "official", "mirror", "extra"],
                    "F6-AC2": ["official", "mirror"], "F6-E3": ["official", "mirror", "resume"]}
        self.prove({**complete, "F6-E3": ["official", "mirror"]})
        self.check("BLOCKED", "resume")
        for key in complete:
            with self.subTest(key=key):
                self.prove({**complete, key: ["official"]})
                self.check("BLOCKED", key, "mirror")
        self.prove(complete)
        self.check("PASS")

    def test_malformed_contract_channels_block_even_with_complete_evidence(self):
        self.prove({"SC7": ["local", "mirror"]})
        for cell in ("", " |", " local, |", " ,local |", " local,,mirror |",
                     " local, local |", " TBD |"):
            with self.subTest(cell=cell):
                self.commit_contract(f"| ID | Required channels |\n| --- | --- |\n| SC7 |{cell}\n")
                self.check("BLOCKED", "SC7")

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

    def test_legacy_success_column_is_independent_of_feature_columns(self):
        self.commit_contract(DESIGN + """
Success criterion | Example
--- | ---
SC7 | Installation from a mirror
""")
        self.check("BLOCKED", "SC7")
        self.prove({**self.requirements["criteria"], "SC7": ["mirror"]})
        self.check("PASS")

    def test_separate_channel_table_preserves_post_launch_exclusion(self):
        self.commit_contract(DESIGN + """
ID | Required channels
--- | ---
SC2 | analytics
SC7 | official, mirror, local
""")
        self.prove({**self.requirements["criteria"], "SC7": ["local"]})
        self.check("BLOCKED", "official", "mirror")
        self.prove({**self.requirements["criteria"], "SC7": ["official", "mirror", "local"]})
        self.check("PASS")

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
