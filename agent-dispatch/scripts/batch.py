"""Coordinate Pangu task claims and Git receipts across local sessions."""

import argparse
from contextlib import closing
from graphlib import TopologicalSorter
from itertools import combinations
import json
import os
from pathlib import Path
import re
import sqlite3
import subprocess
import sys
import time
import unicodedata


STAGES = ("scaffold", "red", "green", "module", "verify", "benchmark")
ERRORS = (OSError, sqlite3.Error, subprocess.TimeoutExpired)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def git(*args):
    result = subprocess.run(["git", "--literal-pathspecs", *args], capture_output=True, timeout=10)
    require(not result.returncode, result.stderr.decode(errors="replace") or
            f"git {args[0]} failed, check commit ancestry")
    return result.stdout.decode()


def repository():
    return str(Path(git("rev-parse", "--git-common-dir").rstrip("\n")).resolve())


def connect(readonly=False):
    root = Path(os.getenv("PANGU_STATE_DIR", "~/.local/state/pangu")).expanduser().absolute()
    if not readonly:
        root.mkdir(parents=True, exist_ok=True, mode=0o700)
    file = root / "batch.sqlite3"
    require(not root.is_symlink() and not root.stat().st_mode & 0o077 and not file.is_symlink(),
            "use a private PANGU_STATE_DIR (mode 0700)")
    return sqlite3.connect(file.as_uri() + ("?mode=ro" if readonly else ""), uri=True, timeout=10)


def load(db, repo, name):
    row = db.execute("SELECT data FROM batches WHERE repo=? AND name=?", (repo, name)).fetchone()
    require(row, "unknown batch in this repository")
    return json.loads(row[0])


def current(state, task, rev, task_rev, active=True):
    require(type(rev) is int and state["batch_revision"] == rev, "stale batch revision")
    require(isinstance(task, str) and task in state["tasks"], "unknown task")
    spec = state["tasks"][task]
    require(type(task_rev) is int and spec["task_revision"] == task_rev, "stale task revision")
    if active:
        require(task in state["claims"], "task is not active")
    return spec


def authorize(name, task, rev, task_rev, stage):
    """Reject inactive or stale executor requests without creating or updating state."""
    require(isinstance(name, str) and stage in STAGES, "invalid batch or stage")
    try:
        with closing(connect(readonly=True)) as db:
            state = load(db, repository(), name)
            current(state, task, rev, task_rev)
            git("merge-base", "--is-ancestor", state["claims"][task]["base"], "HEAD")
    except ERRORS as error:
        raise ValueError(f"batch unavailable: {error}") from error


def literal(path, root):
    path = path.removesuffix("/")
    require(not re.search(r"[\\:*?\[\]{}\x00-\x1f]", path), f"nonliteral path: {path}")
    for part in path.split("/"):
        root = root / part
        require(part.casefold() not in ("", ".", "..", ".git") and part == part.strip()
                and not root.is_symlink(), f"ambiguous path: {path}")
    return path


def covers(scope, path):
    return path == scope or path.startswith(scope + "/")


def overlap(left, right):
    def key(path):
        return unicodedata.normalize("NFC", path.casefold())

    return any(covers(key(a), key(b)) or covers(key(b), key(a)) for a in left for b in right)


def validate(record, revision, fields, root):
    require(isinstance(record, dict) and set(record) <= {*fields, revision, "open_decisions",
            "excluded_scope"}, f"invalid {revision} record or unknown field")
    require(type(record.get(revision)) is int and record[revision] > 0, f"invalid {revision}")
    for field in fields + ("open_decisions", "excluded_scope"):
        items = record.setdefault(field, [])
        require(isinstance(items, list) and all(isinstance(x, str) and x.strip() for x in items),
                f"expected strings in {field}")
        if field in ("writes", "excluded_scope"):
            items = [literal(x, root) for x in items]
        record[field] = sorted(set(items))


def decisions(state):
    return set(state["open_decisions"]).union(*(t["open_decisions"] for t in state["tasks"].values()))


def plan(data, old):
    root = Path(git("rev-parse", "--show-toplevel").rstrip("\n"))
    require(isinstance(data, dict), "provide a plan object")
    tasks = data.pop("tasks", None)
    require(isinstance(tasks, dict) and tasks, "provide tasks keyed by id")
    validate(data, "batch_revision", ("resolved_decisions",), root)
    data.update(tasks=tasks, claims={}, results={}, integration=None)
    for key, spec in tasks.items():
        require(key.strip() and isinstance(spec, dict) and "writes" in spec, "provide task id and writes")
        validate(spec, "task_revision", ("writes", "depends_on"), root)
        require(set(spec["depends_on"]) <= tasks.keys(), f"unknown dependency of {key}")
        require(not overlap(spec["writes"], data["excluded_scope"] + spec["excluded_scope"]),
                f"{key} writes into excluded scope")

    previous = old["tasks"] if old else {}
    if old:
        require(data["batch_revision"] == old["batch_revision"] + 1, "increment batch_revision by one")
        require(decisions(old) - decisions(data) == set(data["resolved_decisions"]),
                "list removed decisions in resolved_decisions")
    data["base"] = old["base"] if old else git("rev-parse", "HEAD").strip()
    ancestors = {}
    invalid = set()
    graph = {k: v["depends_on"] for k, v in tasks.items()}
    for key in TopologicalSorter(graph).static_order():
        ancestors[key] = set(graph[key]).union(*(ancestors[d] for d in graph[key]))
        if key not in previous:
            continue
        spec, prior = tasks[key], previous[key]
        revision = prior["task_revision"]
        require(spec["task_revision"] >= revision, f"regressed revision of {key}")
        if spec != prior or invalid.intersection(graph[key]) or data["excluded_scope"] != old["excluded_scope"]:
            invalid.add(key)
            spec["task_revision"] = max(revision + 1, spec["task_revision"])
        elif key in old["results"]:
            data["results"][key] = old["results"][key]
    for a, b in combinations(tasks, 2):
        if a not in ancestors[b] and b not in ancestors[a]:
            require(not overlap(tasks[a]["writes"], tasks[b]["writes"]), f"overlap: {a}, {b}")
    return data


def ready(state):
    return sorted(k for k, spec in state["tasks"].items()
                  if k not in state["claims"] and k not in state["results"]
                  and set(spec["depends_on"]) <= state["results"].keys())


def claim(db, repo, state, key, spec, pool):
    require(key in ready(state), "task is not ready")
    require(pool.strip() and not db.execute("SELECT 1 FROM cooldowns WHERE pool=? AND until>?",
                                            (pool, time.time())).fetchone(), "pool unavailable")
    writes = spec["writes"]
    count = 0
    for other_repo, raw in db.execute("SELECT repo, data FROM batches"):
        other = json.loads(raw)
        for active in other["claims"]:
            paths = other["tasks"][active]["writes"]
            require(other_repo != repo or not overlap(writes, paths), "scope already claimed")
            count += bool(paths) == bool(writes)
    require(count < (3 if writes else 4), "machine claim limit reached")
    base = git("rev-parse", "HEAD").strip()
    git("merge-base", "--is-ancestor", state["base"], base)
    for dep in spec["depends_on"]:
        git("merge-base", "--is-ancestor", state["results"][dep]["head"], base)
    state["claims"][key] = dict(base=base, pool=pool)


def checked_head(head):
    require(head == git("rev-parse", "HEAD").strip(), "provide the full current HEAD")
    require(not git("status", "--porcelain", "--untracked-files=no"), "commit tracked edits first")


def receipt(base, head, verifier, writes):
    ref = verifier.strip()
    error = "provide a verifier receipt reference, not a verdict"
    require(ref.lower() not in ("", "tbd", "missing", "pass", "pass+notes"), error)
    require(not re.match(r"(?:blocked|issues|fail)(?:$|[\s:])", ref, re.I), error)
    if ref.startswith(("{", "[", '"')):
        try:
            json.loads(ref)
        except json.JSONDecodeError:
            pass
        else:
            raise ValueError(error)
    checked_head(head)
    git("merge-base", "--is-ancestor", base, head)
    paths = git("diff", "--no-relative", "--no-ext-diff", "--no-renames", "--name-only", "-z",
                base, head, "--").split("\0")[:-1]
    for path in paths:
        require(any(covers(scope, path) for scope in writes), f"outside write scope: {path}")
    return dict(base=base, head=head, paths=paths, verifier=verifier)


def ship(state):
    evidence = state["integration"]
    require(evidence, "record integration first")
    checked_head(evidence["head"])
    pending = decisions(state)
    for path in evidence["paths"]:
        if re.fullmatch(r"doc/[^/]+/product-design\.md", path):
            head = evidence["head"]
            if git("ls-tree", "--full-tree", "-z", head, "--", path):
                for line in git("cat-file", "blob", f"{head}:{path}").splitlines():
                    if ("Assumed default (TBD)" in line or "Proposed default (TBD)" in line
                            or re.match(r"\s*-\s*Status\s*:\s*(Draft|Assumed)\b", line, re.I)):
                        pending.add(f"{path}: {line.strip()}")
    return dict(head=evidence["head"], draft=bool(pending), open_decisions=sorted(pending))


def execute(db, args, data):
    repo, name, action = repository(), args.batch, args.action
    require(name.strip(), "supply a batch name")
    db.execute("BEGIN IMMEDIATE")
    db.execute("CREATE TABLE IF NOT EXISTS batches(repo TEXT, name TEXT, data TEXT, PRIMARY KEY(repo,name))")
    db.execute("CREATE TABLE IF NOT EXISTS cooldowns(pool TEXT PRIMARY KEY, until REAL)")
    if action == "init":
        state = plan(data, None)
        db.execute("INSERT INTO batches VALUES (?,?,?)", (repo, name, json.dumps(state)))
    else:
        state = load(db, repo, name)
    if action == "replan":
        state = plan(data, state)
    elif action == "check":
        current(state, args.task, args.rev, args.task_rev)
        checked_head(args.head)
        base = state["claims"][args.task]["base"]
        git("merge-base", "--is-ancestor", base, args.head)
        return dict(task=args.task, batch_revision=args.rev, task_revision=args.task_rev,
                    base=base, head=args.head, writes=state["tasks"][args.task]["writes"])
    elif action == "cooldown":
        require(args.pool.strip() and args.seconds > 0, "provide pool and positive seconds")
        db.execute("INSERT INTO cooldowns VALUES (?,?) ON CONFLICT(pool) DO UPDATE "
                   "SET until=max(until,excluded.until)", (args.pool, time.time() + args.seconds))
    elif action in ("claim", "release", "complete"):
        key = args.task
        spec = current(state, key, args.rev, args.task_rev, active=action != "claim")
        if action == "claim":
            claim(db, repo, state, key, spec, args.pool)
        else:
            active = state["claims"].pop(key)
            if action == "release":
                spec["task_revision"] += 1
            else:
                state["results"][key] = receipt(active["base"], args.head, args.verifier, spec["writes"])
    elif action in ("integrate", "ship"):
        require(args.rev == state["batch_revision"], "stale batch revision")
        if action == "ship":
            return ship(state)
        require(state["tasks"].keys() == state["results"].keys(), "incomplete tasks")
        writes = [p for spec in state["tasks"].values() for p in spec["writes"]]
        state["integration"] = receipt(state["base"], args.head, args.verifier, writes)
        for result in state["results"].values():
            git("merge-base", "--is-ancestor", result["head"], args.head)
    if action in ("replan", "claim", "release", "complete", "integrate"):
        db.execute("UPDATE batches SET data=? WHERE repo=? AND name=?", (json.dumps(state), repo, name))
    cooldowns = dict(db.execute("SELECT pool, until FROM cooldowns WHERE until>?", (time.time(),)))
    return dict(state, ready=ready(state), cooldowns=cooldowns)


def unique(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, f"duplicate key: {key}")
        result[key] = value
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("batch")
    actions = parser.add_subparsers(dest="action", required=True)
    for action, fields in {
        "init": "plan", "replan": "plan", "status": "", "resume": "",
        "claim": "task rev task_rev pool", "release": "task rev task_rev",
        "check": "task rev task_rev head",
        "cooldown": "pool seconds", "complete": "task rev task_rev head verifier",
        "integrate": "rev head verifier", "ship": "rev",
    }.items():
        sub = actions.add_parser(action)
        for field in fields.split():
            sub.add_argument(field, type=int if field in ("rev", "task_rev", "seconds") else str)
    args = parser.parse_args()
    try:
        data = None
        if args.action in ("init", "replan"):
            raw = sys.stdin.read() if args.plan == "-" else Path(args.plan).read_text(encoding="utf-8")
            data = json.loads(raw, object_pairs_hook=unique)
        with closing(connect()) as db, db:
            output = execute(db, args, data)
        print(json.dumps(output, sort_keys=True))
    except (*ERRORS, ValueError, OverflowError, RecursionError) as error:
        sys.exit(f"BLOCKED: {error}")


if __name__ == "__main__":
    main()
