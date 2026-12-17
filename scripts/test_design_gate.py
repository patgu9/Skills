import hashlib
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

    def invoke(self, valid, *args, raw=None):
        result = subprocess.run(
            [sys.executable, str(CLI), *args],
            input=json.dumps(self.record) if raw is None else raw, text=True,
            cwd=self.root, env=self.env, capture_output=True, timeout=10,
        )
        self.assertEqual(result.returncode, 0 if valid else 1, result.stderr + result.stdout)
        if not valid:
            self.assertRegex(result.stdout, r"^BLOCKED\b[: ]+\S")
        return result.stdout.strip()

    def check_gate(self, valid, *args, revision=2, raw=None):
        output = self.invoke(valid, "--revision", str(revision), *args, raw=raw)
        if valid:
            self.assertEqual(output, "PASS")

    def test_examples(self):
        for status in ("RUN", "REUSE", "EXEMPT"):
            with self.subTest(status=status):
                record = json.loads(self.invoke(True, "--example", status, raw=""))
                product = record["product_design"]
                self.assertEqual(product["status"], status)
                if status != "EXEMPT":
                    product.update(contract=CONTRACT, commit=self.git("rev-parse", "HEAD"))
                self.check_gate(True, revision=1, raw=json.dumps(record))
        self.invoke(False, "--example", "INVALID")
        self.invoke(False, "--example", "RUN", "--stage", "dispatch")

    def test_earlier_arena_must_cover_current_revision(self):
        arena = self.record["arena"] = dict(arena_exemption(EARLIER, True), covers_revision=2)
        self.check_gate(True)
        arena["settled_revision"] = 2
        self.check_gate(True)
        for key in ("covers_revision", "settled_revision"):
            for stale in (1, 2.0, "2", None):
                with self.subTest(key=key, stale=stale):
                    arena[key] = stale
                    self.check_gate(False)
                    arena[key] = 2

    def receipt_args(self, stage, start=None):
        args = ["--stage", stage, "--revision", "2", "--task", "voice", "--attempt", "a1",
                "--start-sha", start or self.record["product_design"]["commit"]]
        if stage != "dispatch":
            args.extend(["--dispatch-receipt", "dispatch.json"])
        if stage == "integration":
            args.extend(["--pre-edit-receipt", "pre-edit.json", "--tdd-receipt", "tdd.json"])
        return args

    def issue(self, role):
        output = self.invoke(True, *self.receipt_args(role))
        self.assertEqual(len(output.splitlines()), 1)
        (self.root / f"{role}.json").write_text(output)
        return json.loads(output)

    def commit_file(self, name, content):
        (self.root / name).write_text(content)
        self.git("add", name)
        self.git("commit", "-qm", name)
        return self.git("rev-parse", "HEAD")

    def start_worker(self, kind=None):
        self.record["architecture"]["published"] = True
        if kind:
            self.record["tdd_kind"] = kind
        self.issue("dispatch")
        self.issue("pre-edit")

    def save_tdd(self, receipt):
        (self.root / "tdd.json").write_text(json.dumps(receipt))

    def cycle(self, combined=False):
        start = self.git("rev-parse", "HEAD")
        test = "import voice\nassert voice.allowed('en')\n"
        if combined:
            (self.root / "test_voice.py").write_text(test)
            self.git("add", "test_voice.py")
        else:
            red = self.commit_file("test_voice.py", test)
        green = self.commit_file("voice.py", "def allowed(lang): return lang == 'en'\n")
        (self.root / "red.log").write_text("AssertionError: False is not true")
        (self.root / "green.log").write_text("1 passed")
        receipt = dict(task="voice", attempt="a1", start_sha=start, worker_head=green,
                       kind="red-green",
                       red=dict(sha=green if combined else red, command="pytest", exit_code=1,
                                evidence="red.log"),
                       green=dict(sha=green, command="pytest", exit_code=0, evidence="green.log"))
        self.save_tdd(receipt)
        return receipt

    def test_combined_test_and_implementation_cannot_integrate(self):
        # Sonlo c454ecf and 381dd1e each shipped both in one commit.
        self.start_worker()
        self.cycle(combined=True)
        args = self.receipt_args("integration")
        with self.subTest(proof="omitted"):
            self.invoke(False, *args[:-2])
        with self.subTest(proof="same commit"):
            self.invoke(False, *args)

    def test_tdd_binds_attempt_and_command_evidence(self):
        self.start_worker()
        receipt = self.cycle()
        args = self.receipt_args("integration")
        self.invoke(True, *args)
        (self.root / "tdd.json").write_text("{")
        self.invoke(False, *args)
        self.invoke(False, *self.receipt_args("dispatch", receipt["worker_head"]),
                    "--tdd-receipt", "tdd.json")
        (self.root / "blank.log").write_text("  ")
        for bad in (None, [], {}, dict(receipt, kind="skip"), dict(receipt, kind="scaffold-only",
                    kickoff="green.log"), dict(receipt, task="other"), dict(receipt, attempt="a2"),
                    dict(receipt, start_sha=receipt["red"]["sha"]),
                    dict(receipt, worker_head=receipt["red"]["sha"])):
            with self.subTest(bad=bad):
                self.save_tdd(bad)
                self.invoke(False, *args)
        for stage in ("red", "green"):
            for change in (dict(exit_code=0 if stage == "red" else 1), dict(exit_code=False),
                           dict(command="TBD"), dict(evidence="PASS"), dict(evidence="blank.log"),
                           dict(evidence="."), dict(evidence="green.log" if stage == "red" else "red.log")):
                with self.subTest(stage=stage, change=change):
                    self.save_tdd({**receipt, stage: {**receipt[stage], **change}})
                    self.invoke(False, *args)
            for key in receipt[stage]:
                with self.subTest(stage=stage, missing=key):
                    self.save_tdd({**receipt, stage: {k: v for k, v in receipt[stage].items() if k != key}})
                    self.invoke(False, *args)
        self.save_tdd(receipt)
        (self.root / "red.log").unlink()
        self.invoke(False, *args)

    def test_tdd_needs_ordered_nonempty_commits_inside_attempt(self):
        self.start_worker()
        receipt = self.cycle()
        args = self.receipt_args("integration")
        self.git("commit", "--allow-empty", "-qm", "No patch")
        empty = self.git("rev-parse", "HEAD")
        receipt["worker_head"] = self.commit_file("notes", "After Green")
        self.save_tdd(receipt)
        self.invoke(True, *args)
        side = self.git("commit-tree", "HEAD^{tree}", "-p", receipt["start_sha"], "-m", "Side")
        self.git("replace", receipt["green"]["sha"], side)
        self.invoke(True, *args)
        self.git("replace", "-d", receipt["green"]["sha"])
        self.save_tdd(dict(receipt, red=dict(receipt["red"], sha=receipt["green"]["sha"]),
                           green=dict(receipt["green"], sha=receipt["red"]["sha"])))
        self.invoke(False, *args)
        for stage in ("red", "green"):
            for sha in (receipt["start_sha"], receipt[stage]["sha"][:12], "HEAD", empty, side,
                        self.git("rev-parse", "HEAD^{tree}")):
                with self.subTest(stage=stage, sha=sha):
                    self.save_tdd({**receipt, stage: dict(receipt[stage], sha=sha)})
                    self.invoke(False, *args)

    def test_local_graft_cannot_insert_unrelated_red(self):
        self.start_worker()
        receipt = self.cycle()
        side = self.git("commit-tree", receipt["red"]["sha"] + "^{tree}",
                        "-p", receipt["start_sha"], "-m", "Unrelated")
        receipt["red"]["sha"] = side
        self.save_tdd(receipt)
        args = self.receipt_args("integration")
        self.invoke(False, *args)
        (self.root / ".git/info/grafts").write_text(f"{receipt['worker_head']} {side}\n")
        self.invoke(False, *args)

    def test_tdd_overrides_are_pinned_before_dispatch(self):
        self.record["tdd_kind"] = "skip"
        self.check_gate(False)
        for kind in ("scaffold-only", "red-only", "code-hygiene", "verify-infra-live",
                     "verify-infra-test", "static-check"):
            with self.subTest(kind=kind):
                start = self.git("rev-parse", "HEAD")
                self.record["product_design"]["commit"] = start
                self.start_worker(kind)
                head = self.commit_file("change", kind)
                (self.root / "kickoff.txt").write_text("Assigned " + kind)
                (self.root / "check.log").write_text("Command output")
                (self.root / "before.log").write_text("Diagnostic or Doctor output")
                proof = dict(sha=head, command="check", exit_code=0, evidence="check.log")
                receipt = dict(task="voice", attempt="a1", start_sha=start, worker_head=head,
                               kind=kind, kickoff="kickoff.txt")
                if kind == "red-only":
                    receipt["red"] = dict(proof, exit_code=1)
                else:
                    receipt["green"] = proof
                if kind in ("verify-infra-test", "static-check"):
                    receipt["red"] = dict(proof, sha=start, exit_code=1, evidence="before.log")
                if kind == "verify-infra-live":
                    receipt["doctor"] = dict(proof, evidence="before.log", command="Doctor")
                args = self.receipt_args("integration")
                self.save_tdd(receipt)
                self.invoke(True, *args)
                for key in ("kickoff", "red", "green", "doctor"):
                    if key in receipt:
                        self.save_tdd({k: v for k, v in receipt.items() if k != key})
                        self.invoke(False, *args)
                self.save_tdd(dict(receipt, kickoff="missing.log"))
                self.invoke(False, *args)

    def test_receipts_bind_design_and_actual_worker_history(self):
        self.record["architecture"]["published"] = True
        start = self.git("rev-parse", "HEAD")
        canonical = json.dumps(self.record, sort_keys=True, separators=(",", ":")).encode()
        expected = dict(status="PASS", task="voice", attempt="a1", revision=2,
                        mode="interactive", start_sha=start,
                        design_sha256=hashlib.sha256(canonical).hexdigest())
        self.assertEqual(self.issue("dispatch"), dict(expected, role="dispatch"))
        self.record = dict(reversed(list(self.record.items())))
        self.assertEqual(self.issue("pre-edit"), dict(expected, role="pre-edit"))
        self.cycle()
        head = self.git("rev-parse", "HEAD")
        result = self.invoke(True, *self.receipt_args("integration"))
        self.assertEqual(json.loads(result), dict(expected, role="integration", worker_head=head))
        self.invoke(False, *self.receipt_args("dispatch"))
        self.invoke(False, *self.receipt_args("pre-edit"))
        self.invoke(False, *self.receipt_args("integration", head))
        self.contract.write_text("- Status: Draft\n")
        self.invoke(False, *self.receipt_args("integration"))

    def test_publication_and_identity_required_for_receipts(self):
        args = self.receipt_args("dispatch")
        self.invoke(False, *args)
        for value in (False, "true", 1):
            self.record["architecture"]["published"] = value
            self.invoke(False, *args)
        self.record["architecture"]["published"] = True
        self.invoke(True, *args)
        for index in range(0, len(args), 2):
            with self.subTest(omitted=args[index]):
                self.invoke(False, *args[:index], *args[index+2:])
        self.invoke(False, *args[:-1], "HEAD")
        self.invoke(False, *args[:-1], args[-1][:12])

    def test_missing_malformed_or_mismatched_receipts(self):
        self.record["architecture"]["published"] = True
        pre = self.receipt_args("pre-edit")
        integrate = self.receipt_args("integration")
        self.invoke(False, *pre)
        dispatch = self.issue("dispatch")
        self.invoke(False, *integrate)
        worker = self.issue("pre-edit")
        mismatches = dict(status="BLOCKED", task="labels", attempt="a2", revision=1,
                          mode="unattended", start_sha="a"*40, design_sha256="b"*64)
        for key, value in mismatches.items():
            (self.root / "dispatch.json").write_text(json.dumps({**dispatch, key: value}))
            self.invoke(False, *pre)
        (self.root / "dispatch.json").write_text(json.dumps(dispatch))
        self.invoke(True, *pre)
        self.cycle()
        self.invoke(True, *integrate)
        for index in (-6, -4, -2):
            args = integrate.copy()
            del args[index:len(args)+index+2]
            self.invoke(False, *args)
        for receipt in (dispatch, worker):
            path = self.root / (receipt["role"] + ".json")
            for bad in ("{", "null", "{}", json.dumps(worker if receipt is dispatch else dispatch)):
                path.write_text(bad)
                self.invoke(False, *integrate)
            for key, value in mismatches.items():
                with self.subTest(role=receipt["role"], key=key):
                    path.write_text(json.dumps({**receipt, key: value}))
                    self.invoke(False, *integrate)
            path.write_text(json.dumps(receipt))
        self.invoke(False, *integrate, "--mode", "unattended")
        self.record["architecture"]["defaults"] = "New uncalibrated threshold"
        self.invoke(False, *integrate)
        self.invoke(False, *pre)

    def test_matching_receipts_cannot_substitute_a_non_ancestor_or_short_sha(self):
        start = self.git("rev-parse", "HEAD")
        self.record["product_design"] = product_exemption(DIRECTED)
        self.record["architecture"]["published"] = True
        args = self.receipt_args("dispatch", start)
        dispatch = json.loads(self.invoke(True, *args))
        receipt = self.cycle()
        unrelated = self.git("commit-tree", "HEAD^{tree}", "-m", "Other root")
        for ref in (unrelated, "HEAD", start[:12], self.git("rev-parse", "HEAD^{tree}"), start):
            with self.subTest(ref=ref):
                for role in ("dispatch", "pre-edit"):
                    path = self.root / (role + ".json")
                    path.write_text(json.dumps(dict(dispatch, role=role, start_sha=ref)))
                self.save_tdd(dict(receipt, start_sha=ref))
                self.invoke(ref == start, *self.receipt_args("integration", ref))

    def test_sonlo_legacy_phase_declaration_cannot_approve_draft(self):
        # doc/personal-voice/product-design.md at Sonlo 9fea66a.
        legacy = ("- Phase: Voice IA & X-VC Installer (Phase 1 of 2: Voice IA [Agreed]; "
                  "Phase 2 of 2: Built-in X-VC Installer [Draft, pending Core ML / MLX prototype])")
        product = self.record["product_design"]
        product["commit"] = self.commit_contract("- Status: Agreed\n" + legacy)
        self.check_gate(False)
        product.update(phase="P2", status="REUSE", contract_change=False, legacy_approval="Prior approval")
        self.check_gate(False, "--mode", "unattended")
        product["commit"] = self.commit_contract(legacy)
        self.check_gate(False)

    def test_only_selected_approved_phase_passes(self):
        product = self.record["product_design"]
        rows = ("- Status: Agreed\n- Phase status: P1 = Agreed\n- Phase status: P2 = Draft"
                "\n- Phase status: P3 = Assumed (unattended)")
        product["commit"] = self.commit_contract(rows)
        self.check_gate(False)
        for phase in ("P2", "P3", "P4", "p1", " P1", ["P1"], None):
            with self.subTest(phase=phase):
                product["phase"] = phase
                self.check_gate(False)
        product["phase"] = "P1"
        self.check_gate(True)
        self.check_gate(False, raw=json.dumps(self.record).replace('"phase": "P1"', '"phase":"P2","phase":"P1"'))
        product.update(status="REUSE", contract_change=False, phase="P2")
        self.check_gate(False, "--mode", "unattended")
        product["phase"] = "P3"
        self.check_gate(True, "--mode", "unattended")
        product["commit"] = self.commit_contract(rows.replace("Status: Agreed", "Status: Draft"))
        self.check_gate(False, "--mode", "unattended")

    def test_malformed_or_duplicate_phase_rows_block_even_an_approved_selection(self):
        product = self.record["product_design"]
        product["phase"] = "P1"
        for row in ("- Phase status: P1 = Draft", "- Phase status: P1 = Agreed",
                    "- Phase status: P2 = Maybe", "- Phase status: = Agreed",
                    " - Phase status: P2 = Draft", "- Phase status: P2 Draft"):
            with self.subTest(row=row):
                product["commit"] = self.commit_contract("- Status: Agreed\n- Phase status: P1 = Agreed\n" + row)
                self.check_gate(False)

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
