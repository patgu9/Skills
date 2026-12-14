import pathlib
import subprocess
import sys
import tempfile
import unittest


OWNER = "agent-dispatch/SKILL.md"
HEADING = "## Batch coordination"
CALLERS = (
    "pangu/SKILL.md",
    "pangu/worker.md",
    "pangu/playbooks/autopilot.md",
    "pangu/playbooks/handoff.md",
    "architect/SKILL.md",
    "verify/SKILL.md",
    "decision-log/SKILL.md",
    "ship/SKILL.md",
    "tdd/SKILL.md",
)


class BatchLinkTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = pathlib.Path(temp.name)
        self.write(OWNER, HEADING)
        self.links = {}
        for rel in CALLERS:
            prefix = "../../" if rel.startswith("pangu/playbooks/") else "../"
            self.links[rel] = f"[Batch]({prefix}{OWNER}#batch-coordination)"
            self.write(rel, self.links[rel])

    def write(self, rel, body):
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(body + "\n", encoding="utf-8")

    def check(self, expected, *args):
        checker = pathlib.Path(__file__).with_name("check_skills.py")
        result = subprocess.run(
            [sys.executable, "-B", str(checker), str(self.root), *args],
            capture_output=True, text=True, timeout=10,
        )
        self.assertEqual(result.returncode, expected, result.stdout + result.stderr)
        return result.stdout

    def test_default_check_detects_a_removed_link(self):
        self.write("ship/SKILL.md", "# Ship")
        output = self.check(1)
        self.assertEqual(output.count("[BATCH_LINK]"), 1)

    def test_each_caller_needs_a_direct_link(self):
        self.check(0, "--rule", "batch-links")
        for rel, link in self.links.items():
            with self.subTest(rel=rel):
                indirect = link.replace("#batch-coordination", "")
                self.write(rel, f"{indirect}\n`{link}`\n~~~\n{link}\n~~~")
                self.check(1, "--rule", "batch-links")
                self.write(rel, link)
        self.check(0, "--rule", "batch-links")

    def test_require_one_unfenced_owner_heading(self):
        for body in ("", "#" + HEADING, f"```md\n{HEADING}\n```", f"{HEADING}\n{HEADING}"):
            with self.subTest(body=body):
                self.write(OWNER, body)
                self.check(1, "--rule", "batch-links")
        self.write(OWNER, f"```\n{HEADING}\n```\n{HEADING}")
        self.check(0, "--rule", "batch-links")
