import hashlib
import json
import os
from pathlib import Path
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import time
import unittest


CLI = Path(__file__).resolve().parents[1] / "agent-dispatch/scripts/batch_run.py"
PYTHON = [sys.executable, "-B", "-c"]
MARK = PYTHON + ["open('ran', 'a').write('x')"]
HOLD = PYTHON + ["""
from pathlib import Path
import time
Path("started").touch()
deadline = time.monotonic() + 10
while not Path("release").exists() and time.monotonic() < deadline:
    time.sleep(.02)
"""]


class BatchRunTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.state = self.root / "state"
        self.cli = self.root / CLI.name
        self.assertTrue(CLI.is_file(), f"Missing executor {CLI.name}")
        shutil.copyfile(CLI, self.cli)
        (self.root / "batch.py").write_text("""
from pathlib import Path
def authorize(name, task, rev, task_rev, stage):
    if (name, task, rev, task_rev) != ("wave", "task", 5, 3) or Path(stage + ".deny").exists():
        raise ValueError("private-denial")
""")
        self.env = {k: v for k, v in os.environ.items() if not k.startswith(("GIT_", "PANGU_"))}
        self.env.update(PANGU_STATE_DIR=str(self.state), GIT_CONFIG_GLOBAL=os.devnull,
                        GIT_CONFIG_NOSYSTEM="1", GIT_AUTHOR_NAME="Test", GIT_COMMITTER_NAME="Test",
                        GIT_AUTHOR_EMAIL="test@example.com", GIT_COMMITTER_EMAIL="test@example.com")
        self.repo = self.new_repo("main")
        self.head = self.git(self.repo, "rev-parse", "HEAD")

    def git(self, repo, *args):
        return subprocess.run(["git", *args], cwd=repo, env=self.env, text=True, timeout=5,
                              check=True, capture_output=True).stdout.strip()

    def new_repo(self, name):
        repo = self.root / name
        repo.mkdir()
        self.git(repo, "init", "-q")
        self.git(repo, "commit", "--allow-empty", "-qm", name)
        return repo

    def start(self, command=MARK, stage="green", repo=None, options=()):
        proc = subprocess.Popen([sys.executable, "-B", self.cli, *options, "wave", "task", "5",
                                 "3", stage, "--", *command], cwd=repo or self.repo, env=self.env,
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        self.addCleanup(self.stop, proc)
        return proc

    def stop(self, proc):
        if proc.poll() is None:
            proc.kill()
        proc.communicate(timeout=5)

    def finish(self, proc, code=0, status="passed", timeout=10):
        out, err = proc.communicate(timeout=timeout)
        self.assertEqual(proc.returncode, code, (out, err))
        self.assertNotIn("private-", out + err)
        receipt = json.loads(out)
        self.assertEqual(receipt["status"], status, receipt)
        self.assertEqual(receipt["exit_code"], code)
        return receipt, err

    def wait_for(self, condition):
        deadline = time.monotonic() + 5
        while not condition():
            if time.monotonic() >= deadline:
                self.fail(f"Timed out waiting for {condition}")
            time.sleep(.02)

    def hold(self, repo):
        proc = self.start(HOLD, repo=repo)
        self.wait_for((repo / "started").exists)
        return proc

    def queue(self, sql):
        with sqlite3.connect(self.state / "queue.sqlite", timeout=2) as db:
            return db.execute(sql).fetchall()

    def queued(self, proc):
        self.wait_for(lambda: (proc.pid,) in self.queue("SELECT pid FROM waiting"))

    def test_receipts_redacted_and_never_cached(self):
        command = MARK + ["private-command"]
        first, _ = self.finish(self.start(command, options=["--env-fingerprint", "private-sdk"]))
        second, _ = self.finish(self.start(command, options=["--env-fingerprint", "other-sdk"]))
        self.assertEqual((self.repo / "ran").read_text(), "xx")
        self.assertEqual((first["batch"], first["task"], first["rev"], first["task_rev"],
                          first["stage"], first["head"]), ("wave", "task", 5, 3, "green", self.head))
        digest = hashlib.sha256(json.dumps(command, separators=(",", ":")).encode()).hexdigest()
        self.assertEqual(first["command_sha256"], digest)
        self.assertEqual(second["command_sha256"], digest)
        self.assertNotEqual(first["environment_sha256"], second["environment_sha256"])
        failed, _ = self.finish(self.start(PYTHON + ["exit(7)", "private-key"]), 7, "failed")
        self.assertEqual(failed["head"], self.head)
        self.assertNotEqual(first["command_sha256"], failed["command_sha256"])
        self.finish(self.start(["private-missing-command"]), 127, "launch_error")

    def test_across_repos_priority_aging_and_dead_waiter(self):
        holder = self.hold(self.new_repo("other"))
        log = self.repo / "order"
        abandoned = self.start(stage="red")
        self.queued(abandoned)
        abandoned.kill()
        abandoned.communicate(timeout=3)
        jobs = []
        for label in ("aged", "benchmark", "verify", "module", "green", "scaffold", "red"):
            command = PYTHON + [f"open('order','a').write('{label} ')"]
            proc = self.start(command, "benchmark" if label == "aged" else label)
            self.queued(proc)
            if label == "aged":
                self.queue("UPDATE waiting SET queued = queued - 3600")
            jobs.append(proc)
        self.assertFalse(log.exists())
        (self.root / "other/release").touch()
        self.finish(holder)
        for proc in jobs:
            self.finish(proc)
        self.assertEqual(log.read_text().split(),
                         ["aged", "scaffold", "red", "green", "module", "verify", "benchmark"])
        self.assertEqual(self.queue("SELECT pid FROM waiting"), [])

    def test_recheck_while_waiting(self):
        holder = self.hold(self.new_repo("other"))
        stale = self.start()
        self.queued(stale)
        other = self.new_repo("revoked")
        denied = self.start(stage="module", repo=other)
        self.queued(denied)
        self.git(self.repo, "commit", "--allow-empty", "-qm", "change")
        (other / "module.deny").touch()
        (self.root / "other/release").touch()
        self.finish(holder)
        receipt, _ = self.finish(stale, 1, "stale_head")
        self.assertEqual(receipt["head"], self.head)
        self.finish(denied, 1, "unauthorized")
        self.assertFalse((self.repo / "ran").exists() or (other / "ran").exists())

    def test_recheck_after_execution(self):
        self.finish(self.start(["git", "commit", "-q", "--allow-empty", "-m", "new"]),
                    1, "stale_head")
        self.finish(self.start(["touch", "green.deny"]), 1, "unauthorized")
        self.finish(self.start(), 1, "unauthorized")
        self.assertFalse((self.repo / "ran").exists())

    def test_queue_timeout_and_cancellation(self):
        holder = self.hold(self.repo)
        self.finish(self.start(options=["--timeout", ".4"]), 124, "timeout", timeout=3)
        self.assertEqual(self.queue("SELECT pid FROM waiting"), [])
        self.assertFalse((self.repo / "ran").exists())
        holder.terminate()
        self.finish(holder, 1, "cancelled", timeout=3)
        self.finish(self.start())

    def test_cargo_test_threads_respect_budget_and_allow_serial_tests(self):
        cargo = self.root / "cargo"
        cargo.symlink_to("/bin/echo")
        for flags in (["--test-threads", "8"], ["--test-threads=12"]):
            with self.subTest(flags=flags):
                self.finish(self.start([cargo, "test", "--", *flags]), 1, "jobs_override")
        self.finish(self.start([cargo, "test", "--", "--test-threads=1"]))
        self.finish(self.start([cargo, "test", "--", "--test-threads", "2"]))

    def test_cargo_jobs_overrides(self):
        cargo = self.root / "cargo"
        cargo.symlink_to("/bin/echo")
        for flags in (["-j-1"], ["-jdefault"], ["--config", "build.jobs=9"],
                      ["--config=build.jobs = 4"], ["-vj8"]):
            with self.subTest(flags=flags):
                self.finish(self.start([cargo, "build", *flags]), 1, "jobs_override")

    def test_nested_fails_without_waiting(self):
        nested = [sys.executable, "-B", self.cli, "wave", "task", "5", "3", "green", "--", *MARK]
        _, err = self.finish(self.start(nested), 1, "failed", timeout=4)
        self.assertEqual(json.loads(err)["status"], "nested")
        self.assertFalse((self.repo / "ran").exists())

    def test_timeout_and_executor_crash_stop_the_group(self):
        child = """
import signal, time
signal.signal(signal.SIGTERM, signal.SIG_IGN)
open('ready', 'w').close()
time.sleep(15)
"""
        command = PYTHON + [f"import subprocess,time; subprocess.Popen({PYTHON + [child]!r}); time.sleep(15)"]
        for crash in (False, True):
            with self.subTest(crash=crash):
                proc = self.start(command, options=["--timeout", "10" if crash else "1"])
                ready = self.repo / "ready"
                self.wait_for(ready.exists)
                if crash:
                    proc.kill()
                    proc.communicate(timeout=4)
                else:
                    self.finish(proc, 124, "timeout", timeout=4)
                ready.unlink()
                self.finish(self.start(), timeout=4)

    def test_build_limits(self):
        self.env.update(CARGO_BUILD_JOBS="99", MAKEFLAGS="-j99", CMAKE_BUILD_PARALLEL_LEVEL="99")
        _, err = self.finish(self.start(PYTHON + [
            "import os; print(os.getenv('CARGO_BUILD_JOBS'), os.getenv('MAKEFLAGS'), "
            "os.getenv('CMAKE_BUILD_PARALLEL_LEVEL'))"]))
        self.assertEqual(err.strip(), "2 -j2 2")
        for tool, args, flags in (("swift", ["test"], ["--jobs", "2"]),
                                  ("swift", ["build"], ["--jobs", "2"]),
                                  ("xcodebuild", [], ["-jobs", "2"]),
                                  ("ninja", [], ["-j2"])):
            binary = self.root / tool
            if not binary.exists():
                binary.symlink_to("/bin/echo")
            _, err = self.finish(self.start([binary, *args]))
            self.assertEqual(err.split(), args + flags)
        for tool, flags in (("swift", ["test", "-j8"]), ("cargo", ["build", "--jobs=3"]),
                            ("make", ["-j", "4"]), ("cmake", ["--build", ".", "--parallel"]),
                            ("xcodebuild", ["-jobs", "9"])):
            self.finish(self.start([tool, *flags]), 1, "jobs_override")
