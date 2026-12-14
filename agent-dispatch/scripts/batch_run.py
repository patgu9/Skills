import argparse
from contextlib import closing, contextmanager, suppress
import fcntl
import hashlib
import json
import math
import os
from pathlib import Path
import re
import signal
import sqlite3
import subprocess
import sys
import time

import batch


PRIORITY = {"scaffold": 0, "red": 0, "green": 1, "module": 2, "verify": 3, "benchmark": 4}
AGE_SECONDS = 60
LIMITS = {"CARGO_BUILD_JOBS": "2", "CMAKE_BUILD_PARALLEL_LEVEL": "2", "MAKEFLAGS": "-j2",
          "RUST_TEST_THREADS": "2", "PANGU_HEAVY_ACTIVE": "1"}
STOP = False


class Refused(Exception):
    pass


def cancel(signum, frame):
    global STOP
    STOP = True


def digest(value):
    return hashlib.sha256(json.dumps(value, separators=(",", ":")).encode()).hexdigest()


def head():
    result = subprocess.run(["git", "rev-parse", "--verify", "HEAD"], capture_output=True,
                            text=True, timeout=10)
    if result.returncode:
        raise Refused("missing_head")
    return result.stdout.strip()


def authorize(args, expected):
    try:
        batch.authorize(args.batch, args.task, args.rev, args.task_rev, args.stage)
    except ValueError:
        raise Refused("unauthorized") from None
    if head() != expected:
        raise Refused("stale_head")


def limited(command):
    tool = Path(command[0]).name
    for index, arg in enumerate(command[1:], 1):
        if tool == "cargo" and arg.partition("=")[0] == "--test-threads":
            values = command[index + 1:index + 2] if "=" not in arg else [arg.split("=", 1)[1]]
            if values not in (["1"], ["2"]):
                raise Refused("jobs_override")
        if (re.match(r"(-j|--jobs|-jobs|--parallel|--num-workers)(=|[+-]?\d|default|$)", arg)
                or tool in ("cargo", "make", "gmake") and re.match(r"-[a-zA-Z]+j", arg)
                or tool == "cargo" and re.match(r"(--config=)?\s*build\.jobs\s*=", arg)
                or arg.partition("=")[0] in LIMITS):
            raise Refused("jobs_override")
    if tool == "swift" and command[1:2] in (["test"], ["build"], ["run"]):
        return [*command[:2], "--jobs", "2", *command[2:]]
    if tool in ("swift-build", "swift-test", "swift-run", "swiftc", "ninja"):
        return [*command, "-j2"]
    if tool == "xcodebuild":
        return [*command, "-jobs", "2"]
    return command


def check_deadline(deadline):
    if STOP:
        raise Refused("cancelled")
    if time.monotonic() >= deadline:
        raise Refused("timeout")


def first_live(db, leases, pid):
    rows = db.execute("SELECT pid FROM waiting ORDER BY queued + priority * ?, queued, pid",
                      (AGE_SECONDS,)).fetchall()
    for (other,) in rows:
        if other == pid:
            return True
        try:
            fcntl.lockf(leases, fcntl.LOCK_EX | fcntl.LOCK_NB, 1, other)
        except BlockingIOError:
            return False
        db.execute("DELETE FROM waiting WHERE pid = ?", (other,))
        fcntl.lockf(leases, fcntl.LOCK_UN, 1, other)
    return False


@contextmanager
def slot(priority, deadline):
    state = Path(os.environ.get("PANGU_STATE_DIR", "~/.local/state/pangu")).expanduser()
    state.mkdir(mode=0o700, parents=True, exist_ok=True)
    pid = os.getpid()
    with (state / "heavy.lock").open("a") as lock, (state / "leases").open("a") as leases:
        with closing(sqlite3.connect(state / "queue.sqlite", isolation_level=None)) as db:
            db.execute("CREATE TABLE IF NOT EXISTS waiting "
                       "(pid INTEGER PRIMARY KEY, queued REAL, priority INTEGER)")
            fcntl.lockf(leases, fcntl.LOCK_EX, 1, pid)
            db.execute("INSERT OR REPLACE INTO waiting VALUES (?, ?, ?)",
                       (pid, time.monotonic(), priority))
            try:
                while True:
                    check_deadline(deadline)
                    try:
                        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
                    except BlockingIOError:
                        pass
                    else:
                        if first_live(db, leases, pid):
                            break
                        fcntl.flock(lock, fcntl.LOCK_UN)
                    time.sleep(.05)
            finally:
                db.execute("DELETE FROM waiting WHERE pid = ?", (pid,))
        yield


def kill_group(pid):
    with suppress(ProcessLookupError):
        os.killpg(pid, signal.SIGKILL)


@contextmanager
def guard_group(proc):
    reader, writer = os.pipe()
    try:
        guard = os.fork()
    except OSError:
        os.close(reader)
        os.close(writer)
        kill_group(proc.pid)
        proc.wait(timeout=5)
        raise
    if not guard:
        try:
            os.close(writer)
            os.read(reader, 1)
            kill_group(proc.pid)
        except OSError:
            os._exit(1)
        os._exit(0)
    os.close(reader)
    try:
        yield
    finally:
        os.close(writer)
        if os.waitpid(guard, 0)[1]:
            kill_group(proc.pid)
        proc.wait(timeout=5)


def execute(command, deadline):
    check_deadline(deadline)
    try:
        proc = subprocess.Popen(command, env={**os.environ, **LIMITS},
                                start_new_session=True, stdout=sys.stderr)
    except OSError:
        return "launch_error", 127
    with guard_group(proc):
        while proc.poll() is None:
            check_deadline(deadline)
            time.sleep(.05)
    return ("passed" if proc.returncode == 0 else "failed",
            proc.returncode if proc.returncode >= 0 else 128 - proc.returncode)


def run(args, command, receipt):
    if os.getenv("PANGU_HEAVY_ACTIVE"):
        raise Refused("nested")
    deadline = time.monotonic() + args.timeout
    receipt["head"] = head()
    command = limited(command)
    authorize(args, receipt["head"])
    queued = time.monotonic()
    with slot(PRIORITY[args.stage], deadline):
        receipt["wait_seconds"] = time.monotonic() - queued
        authorize(args, receipt["head"])
        started = time.monotonic()
        try:
            return execute(command, deadline)
        finally:
            receipt["run_seconds"] = time.monotonic() - started
            authorize(args, receipt["head"])


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--timeout", type=float, default=3600)
    parser.add_argument("--env-fingerprint", default="")
    parser.add_argument("batch")
    parser.add_argument("task")
    parser.add_argument("rev", type=int)
    parser.add_argument("task_rev", type=int)
    parser.add_argument("stage", choices=PRIORITY)
    argv = sys.argv[1:]
    if "--" not in argv or argv.index("--") == len(argv) - 1:
        parser.error("expected -- command [args ...]")
    split = argv.index("--")
    args = parser.parse_args(argv[:split])
    command = argv[split + 1:]
    if not math.isfinite(args.timeout) or args.timeout <= 0:
        parser.error("timeout must be finite and positive")
    signal.signal(signal.SIGINT, cancel)
    signal.signal(signal.SIGTERM, cancel)
    machine = os.uname()
    receipt = dict(batch=args.batch, task=args.task, rev=args.rev, task_rev=args.task_rev,
                   stage=args.stage, head=None, command_sha256=digest(command),
                   environment_sha256=digest([machine.sysname, machine.release, machine.machine,
                                              LIMITS, args.env_fingerprint]))
    try:
        status, code = run(args, command, receipt)
    except Refused as exc:
        status = str(exc)
        code = 124 if status == "timeout" else 1
    except (OSError, sqlite3.Error, subprocess.SubprocessError):
        status, code = "executor_error", 1
    print(json.dumps(dict(receipt, status=status, exit_code=code)))
    return code


if __name__ == "__main__":
    sys.exit(main())
