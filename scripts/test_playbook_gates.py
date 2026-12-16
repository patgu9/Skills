import pathlib
import subprocess
import sys
import tempfile
import unittest


FEATURE = "pangu/playbooks/feature.md"
DISPATCH = "agent-dispatch/SKILL.md"
OWNERS = ("pangu/worker.md", "architect/SKILL.md", "verify/SKILL.md")
DESIGN = "[Design](../agent-dispatch/SKILL.md#feature-design-check)"
SCRIPT = "[Check](scripts/check_design_gate.py)"
ISOLATION = "[Isolation](../SKILL.md#task-branch-isolation)"
AUDIT = "[Audit](../../verify/SKILL.md#step-6-record-the-verdict-and-hand-off)"
REPORT = f"## Report the outcome\n{AUDIT}\n"
ROUTES = {
    "pangu/SKILL.md": ("## Core invariants", (
        "[Ship](../ship/SKILL.md#run-the-preflight)",
        "[Babysit](playbooks/pr-babysit.md)",
    )),
    "ship/SKILL.md": ("## Run the preflight", ("[Ship check](scripts/check_ship_gate.py)",)),
    "verify/SKILL.md": ("## Step 4. Run independent verification", (
        "[Verify check](scripts/check_verification_gate.py)",
    )),
}
GATES = (
    "## Gate 1. Product contract\n"
    "[Product](../../product-design/SKILL.md#when-to-run-and-status-values)\n",
    "## Gate 2. Architecture\n"
    "[Architecture](../../architect/SKILL.md#present-the-settled-architecture)\n"
    "[Arena](../../arena/SKILL.md#when-to-run-and-exemptions)\n",
    "## Gate 3. Throughput checkpoint and prerequisites\n"
    "[Throughput](../../agent-dispatch/SKILL.md#throughput-checkpoint)\n",
    "## Gate 4. Implement with TDD\n"
    "[Design](../../agent-dispatch/SKILL.md#feature-design-check)\n",
    f"## Gate 5. Integrate and verify\n{ISOLATION}\n"
    "[Integration](../../agent-dispatch/SKILL.md#feature-design-check)\n"
    "[Manifest](../../verify/SKILL.md#feature-verification-manifest)\n"
    "[Preflight](../../ship/SKILL.md#run-the-preflight)\n",
)
PLAYBOOK = "".join(GATES) + REPORT


class PlaybookGateTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = pathlib.Path(temp.name)
        self.write(FEATURE, PLAYBOOK)
        for name in ("bug-fix", "refactoring", "perf-forensics"):
            self.write(f"pangu/playbooks/{name}.md", f"{ISOLATION}\n{REPORT}")
        for owner in OWNERS:
            self.write(owner, DESIGN)
        self.write(DISPATCH, f"## Feature design check\n{SCRIPT}\n")
        for path, (heading, links) in ROUTES.items():
            prefix = DESIGN + "\n" if path in OWNERS else ""
            self.write(path, prefix + heading + "\n" + "\n".join(links) + "\n")

    def write(self, rel, text):
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def check(self, expected):
        checker = pathlib.Path(__file__).with_name("check_skills.py")
        result = subprocess.run(
            [sys.executable, "-B", str(checker), str(self.root), "--rule", "playbook-gates"],
            capture_output=True, text=True, timeout=10,
        )
        self.assertEqual(result.returncode, expected, result.stdout + result.stderr)
        if expected:
            self.assertIn("[PLAYBOOK_GATE]", result.stdout)

    def test_complete_workflow(self):
        self.check(0)

    def test_deleted_product_and_architecture_gates(self):
        self.write(FEATURE, "".join(GATES[2:]) + REPORT)
        self.check(1)

    def test_swapped_gates_with_links_intact(self):
        self.write(FEATURE, PLAYBOOK.replace(GATES[0] + GATES[1], GATES[1] + GATES[0]))
        self.check(1)

    def test_exact_gate_headings(self):
        for gate in GATES:
            heading = gate.splitlines()[0]
            with self.subTest(heading=heading):
                self.write(FEATURE, PLAYBOOK.replace(heading, heading + " changed"))
                self.check(1)

    def test_duplicate_gate(self):
        self.write(FEATURE, GATES[0] + PLAYBOOK)
        self.check(1)

    def test_links_outside_their_gate(self):
        for gate in GATES[:4]:
            for link in gate.splitlines()[1:]:
                with self.subTest(link=link):
                    self.write(FEATURE, PLAYBOOK.replace(link, "") + link)
                    self.check(1)

    def test_deleted_or_misplaced_delivery_links(self):
        routes = {path: links for path, (_, links) in ROUTES.items()}
        routes[FEATURE] = GATES[4].splitlines()[2:]
        for path, links in routes.items():
            original = (self.root / path).read_text(encoding="utf-8")
            for link in links:
                for moved in ("", f"## Elsewhere\n{link}\n"):
                    with self.subTest(path=path, link=link, moved=bool(moved)):
                        self.write(path, original.replace(link, "") + moved)
                        self.check(1)
            self.write(path, original)

    def test_fenced_gate_does_not_count(self):
        self.write(FEATURE, f"```md\n{GATES[0]}```\n" + PLAYBOOK.removeprefix(GATES[0]))
        self.check(1)

    def test_code_examples_do_not_supply_links(self):
        link = GATES[1].splitlines()[1]
        self.write(FEATURE, PLAYBOOK.replace(link, f"`{link}`\n~~~\n{link}\n~~~"))
        self.check(1)

    def test_each_owner_needs_a_direct_link(self):
        for owner in OWNERS:
            original = (self.root / owner).read_text(encoding="utf-8")
            with self.subTest(owner=owner):
                self.write(owner, original.replace(DESIGN, f"`{DESIGN}`\n[Dispatch](../agent-dispatch/SKILL.md)"))
                self.check(1)
            self.write(owner, original)

    def test_dispatch_needs_script_in_design_section(self):
        for body in ("", f"## Next section\n{SCRIPT}"):
            with self.subTest(body=body):
                self.write(DISPATCH, f"## Feature design check\n{body}")
                self.check(1)

    def test_existing_isolation_and_report_requirements(self):
        self.write(FEATURE, PLAYBOOK.replace(ISOLATION, ""))
        self.check(1)
        self.write(FEATURE, AUDIT + "\n" + PLAYBOOK.replace(AUDIT, ""))
        self.check(1)
