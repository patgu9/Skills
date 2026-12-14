import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


CLI = Path(__file__).resolve().parents[1] / "agent-dispatch/scripts/check_design_gate.py"
CONTRACT = "doc/live-voice/product-design.md"
DIRECTED = "Directed engineering feature"
COVERED = "Small, non-interactive, or already-covered change"
ADDITIVE = "Purely additive extension"
EARLIER = "Earlier settled arena"
OPT_OUT = "Explicit user opt-out"


def product_exemption(rule):
    return dict(revision=2, status="EXEMPT", rule=rule, reason="Correct a settings typo",
                new_user_behavior=False, contract_change=False, product_trigger=False)


def arena_exemption(rule, hard_trigger=False):
    return dict(revision=2, status="EXEMPT", rule=rule, hard_trigger=hard_trigger,
                evidence="Only the existing settings label changes")


class DesignGateTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        self.env.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")
        self.git("init", "-q")
        self.git("config", "user.name", "Gate Test")
        self.git("config", "user.email", "test@example.com")
        self.contract = self.root / CONTRACT
        self.contract.parent.mkdir(parents=True)
        self.record = {
            "scope_revision": 2,
            "scope": "Add Google Live Voice selection to translation settings",
            "product_design": dict(revision=2, status="RUN", contract=CONTRACT,
                                   commit=self.commit_contract("- Status: Agreed")),
            "arena": dict(revision=2, status="RAN", evidence="Synthesis 2 chose a static allowlist"),
            "architecture": dict(revision=2, status="SETTLED", handoff="Main thread message 15",
                                 candidates="Static vs cloud catalog", signatures="voice(id)",
                                 seam="VoiceStore", files="Settings.swift", defaults="None",
                                 checks="Reject unknown voice IDs"),
            "throughput": dict(revision=2, blocking="VoiceStore", independent="Labels",
                               shared="Settings.swift", split="Store then UI"),
        }

    def git(self, *args):
        return subprocess.run(["git", *args], cwd=self.root, env=self.env, check=True,
                              capture_output=True, text=True, timeout=10).stdout.strip()

    def commit_contract(self, status):
        self.contract.write_text(f"# Live Voice\n\n{status}\n", encoding="utf-8")
        self.git("add", CONTRACT)
        self.git("commit", "-qm", "Record design")
        return self.git("rev-parse", "HEAD")

    def check_gate(self, valid, *args, revision=2, raw=None):
        result = subprocess.run(
            [sys.executable, str(CLI), "--revision", str(revision), *args],
            input=json.dumps(self.record) if raw is None else raw, text=True,
            cwd=self.root, env=self.env, capture_output=True, timeout=10,
        )
        self.assertEqual(result.returncode, 0 if valid else 1, result.stderr + result.stdout)
        if valid:
            self.assertEqual(result.stdout.strip(), "PASS")
        else:
            self.assertRegex(result.stdout, r"^BLOCKED\b[: ]+\S")

    def test_committed_design(self):
        self.check_gate(True, "--mode", "interactive")
        self.git("commit", "--allow-empty", "-qm", "Unrelated work")
        self.record["product_design"].update(status="REUSE", contract_change=False)
        self.check_gate(True)
        self.check_gate(True, "--mode", "unattended")

    def test_scope_revision(self):
        self.check_gate(False, revision=3)
        self.record.update(scope_revision=3, scope="Add credential-backed voice discovery")
        self.check_gate(False, revision=3)
        for key in ("product_design", "arena", "architecture", "throughput"):
            self.record[key]["revision"] = 3
        self.record["product_design"]["commit"] = self.commit_contract(
            "- Status: Agreed\nLoad the catalog only on request with a stored key.")
        self.record["architecture"].update(handoff="Main thread message 45",
                                           seam="Injected catalog client", checks="Retry offline lookup")
        self.record["arena"]["evidence"] = "Synthesis 3 chose a cloud catalog"
        self.check_gate(True, revision=3)
        for key in ("product_design", "arena", "architecture", "throughput"):
            with self.subTest(stale=key):
                self.record[key]["revision"] = 2
                self.check_gate(False, revision=3)
                self.record[key]["revision"] = 3
        for value, revision in [(True, 1), (2.0, 2), ("2", 2), (0, 0), (-1, -1)]:
            with self.subTest(value=value):
                self.record["scope_revision"] = value
                self.check_gate(False, revision=revision)

    def test_documented_example(self):
        instructions = (CLI.parents[1] / "SKILL.md").read_text(encoding="utf-8")
        section = instructions.split("\n## Feature design check\n", 1)[1].split("\n## ", 1)[0]
        example = section.split("<<'JSON'\n", 1)[1].split("\nJSON\n", 1)[0]
        self.check_gate(True, revision=1, raw=example)

    def test_reuse_cannot_override_contract_change(self):
        self.record["product_design"].update(status="REUSE")
        self.check_gate(False)
        self.record["product_design"]["contract_change"] = True
        self.check_gate(False)

    def test_malformed_input(self):
        for raw in ("", "{", "[]", "null", "{}", '{"architecture":42}', "true"):
            with self.subTest(raw=raw):
                self.check_gate(False, raw=raw)
        self.check_gate(False, "--mode", "automatic")
        self.check_gate(False, revision="two")
        for key in ("product_design", "architecture", "throughput", "arena"):
            with self.subTest(key=key):
                self.check_gate(False, raw=json.dumps({**self.record, key: []}))

    def test_missing_fields(self):
        for section in ("architecture", "throughput", "arena", "product_design"):
            fields = self.record[section]
            for key in list(fields):
                with self.subTest(section=section, key=key):
                    saved = fields.pop(key)
                    self.check_gate(False)
                    fields[key] = saved

    def test_invalid_evidence_and_status(self):
        for section, key, value in (
            (None, "scope", "   "), ("architecture", "handoff", " TBD "),
            ("architecture", "seam", "missing"), ("architecture", "status", "READY"),
            ("throughput", "split", 2), ("arena", "evidence", "\n"),
            ("arena", "status", "RUN"), ("product_design", "status", "RAN"),
        ):
            with self.subTest(section=section, key=key):
                fields = self.record[section] if section else self.record
                saved, fields[key] = fields[key], value
                self.check_gate(False)
                fields[key] = saved

    def test_product_exemptions(self):
        for rule in (DIRECTED, COVERED):
            self.record["product_design"] = product_exemption(rule)
            self.check_gate(True)
            for key in ("new_user_behavior", "contract_change", "product_trigger"):
                for value in (True, 0, "false", None):
                    with self.subTest(rule=rule, key=key, value=value):
                        product = self.record["product_design"] = product_exemption(rule)
                        if value is None:
                            del product[key]
                        else:
                            product[key] = value
                        self.check_gate(False)
        for change in (dict(rule="Already covered"), dict(reason="TBD")):
            self.record["product_design"] = {**product_exemption(COVERED), **change}
            self.check_gate(False)

    def test_google_live_voice_cannot_skip_design_on_scope_expansion(self):
        self.record["product_design"] = dict(product_exemption(COVERED),
                                             reason="Extend accepted settings with voice selection",
                                             contract_change=True)
        self.check_gate(False)
        self.record["product_design"] = dict(product_exemption(DIRECTED),
                                             reason="Use a cloud credential for voice lookup",
                                             product_trigger=True)
        self.check_gate(False)
        self.record["product_design"] = product_exemption(DIRECTED)
        for evidence in ("Relax the enforced network guard", "Send credentials to Google Cloud"):
            self.record["arena"] = dict(arena_exemption(ADDITIVE, True), evidence=evidence)
            self.check_gate(False)

    def test_arena_exemptions(self):
        for rule in ("Localized single-module change", ADDITIVE, "Behavior-preserving refactor"):
            with self.subTest(rule=rule):
                self.record["arena"] = arena_exemption(rule)
                self.check_gate(True)
                self.record["arena"]["hard_trigger"] = True
                self.check_gate(False)
        self.record["arena"] = arena_exemption(OPT_OUT, True)
        self.check_gate(True)
        arena = self.record["arena"] = arena_exemption(EARLIER, True)
        self.check_gate(False)
        for revision in (1, 2.0, "2"):
            arena["settled_revision"] = revision
            self.check_gate(False)
        arena["settled_revision"] = 2
        self.check_gate(True)

    def test_invalid_arena_exemption(self):
        for change in (dict(rule="Additive"), dict(evidence="missing"),
                       dict(hard_trigger=0), dict(hard_trigger="false")):
            self.record["arena"] = {**arena_exemption(ADDITIVE), **change}
            self.check_gate(False)
        del self.record["arena"]["hard_trigger"]
        self.check_gate(False)

    def test_mode_and_legacy_approval(self):
        product = self.record["product_design"]
        product["commit"] = self.commit_contract("- Status: Assumed (unattended)")
        self.check_gate(False)
        self.check_gate(True, "--mode", "unattended")
        product.update(status="REUSE", contract_change=False, legacy_approval="Approval in commit message")
        self.check_gate(False)
        for status in ("- Status: Draft", "- Status: Agreed later", " - Status: Agreed",
                       "- Status: Agreed\n- Status: Draft"):
            product["commit"] = self.commit_contract(status)
            self.check_gate(False, "--mode", "unattended")
        product["commit"] = self.commit_contract("Legacy document")
        self.check_gate(True)
        product["status"] = "RUN"
        self.check_gate(False)
        product.update(status="REUSE", legacy_approval="TBD")
        self.check_gate(False)
        del product["legacy_approval"]
        self.check_gate(False)

    def test_invalid_git_references(self):
        product = self.record["product_design"]
        unrelated = self.git("commit-tree", "HEAD^{tree}", "-m", "Unrelated root")
        blob = self.git("rev-parse", f"HEAD:{CONTRACT}")
        for ref in ("HEAD", product["commit"][:12], "a" * 40, unrelated, blob):
            with self.subTest(ref=ref):
                product["commit"] = ref
                self.check_gate(False)
        product.update(commit=self.git("rev-parse", "HEAD"), contract="doc/missing/product-design.md")
        self.check_gate(False)

    def test_unrelated_file_cannot_serve_as_contract(self):
        (self.root / "README.md").write_text("- Status: Agreed\n")
        self.git("add", "README.md")
        self.git("commit", "-qm", "Add unrelated file")
        self.record["product_design"].update(commit=self.git("rev-parse", "HEAD"),
                                             contract="README.md")
        self.check_gate(False)

    def test_contract_requires_a_real_slug(self):
        for name in ("product-design.md", "doc/product-design.md"):
            (self.root / name).write_text("- Status: Agreed\n", encoding="utf-8")
            self.git("add", name)
        self.git("commit", "-qm", "Add unrelated approved documents")
        product = self.record["product_design"]
        product["commit"] = self.git("rev-parse", "HEAD")
        self.check_gate(True)
        for slug in (".", ".."):
            with self.subTest(slug=slug):
                product["contract"] = f"doc/{slug}/product-design.md"
                self.check_gate(False)

    def test_dirty_or_replaced_contract(self):
        original = self.contract.read_text()
        self.contract.write_text(original + "More settings\n")
        self.check_gate(False)
        self.git("add", CONTRACT)
        self.check_gate(False)
        self.git("commit", "-qm", "Extend settings without refreshing evidence")
        self.check_gate(False)
        self.record["product_design"]["commit"] = self.git("rev-parse", "HEAD")
        self.check_gate(True)
