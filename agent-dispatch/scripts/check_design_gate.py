"""Check a design record from stdin against the current project and scope revision."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys


PRODUCT_STATUSES = ("RUN", "REUSE", "EXEMPT")
PRODUCT_RULES = (
    "Directed engineering feature",
    "Small, non-interactive, or already-covered change",
)
ARENA_OVERRIDES = ("Earlier settled arena", "Explicit user opt-out")
ARENA_RULES = (
    "Localized single-module change",
    "Purely additive extension",
    "Behavior-preserving refactor",
    *ARENA_OVERRIDES,
)
TDD_STAGES = {
    "red-green": ("red", "green"),
    "red-only": ("red",),
    "scaffold-only": ("green",),
    "code-hygiene": ("green",),
    "static-check": ("red", "green"),
    "verify-infra-test": ("red", "green"),
    "verify-infra-live": ("doctor", "green"),
}


def unique_fields(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"remove duplicate JSON field {key}")
        result[key] = value
    return result


def section(record, key, revision):
    value = record.get(key)
    if not isinstance(value, dict):
        raise ValueError(f"provide a JSON object for {key}")
    check_revision(value, "revision", revision, f"{key}.")
    return value


def required(record, key, choices=()):
    value = record.get(key)
    if not isinstance(value, str) or value.strip().casefold() in ("", "tbd", "missing"):
        raise ValueError(f"provide a nonblank, non-placeholder string for {key}")
    if choices and value not in choices:
        raise ValueError(f"set {key} to one of {', '.join(choices)}")
    return value


def check_revision(record, key, revision, prefix=""):
    value = record.get(key)
    if type(value) is not int or value != revision:
        raise ValueError(f"refresh the design evidence and set {prefix}{key} to revision {revision}")


def git(problem, *args):
    result = subprocess.run(["git", "--no-replace-objects", "--literal-pathspecs", *args],
                            env=dict(os.environ, GIT_GRAFT_FILE=os.devnull), capture_output=True, timeout=10)
    if result.returncode:
        raise ValueError(problem)
    return result.stdout.decode("utf-8")


def contract_blob(ref, path):
    problem = f"commit a regular file at {path} in {ref}"
    entry = git(problem, "ls-tree", "-z", ref, "--", path)
    if not entry.startswith(("100644 blob ", "100755 blob ")):
        raise ValueError(problem)
    return entry.split("\t", 1)[0].split()[-1]


def check_phases(lines, product, mode, path):
    phases = {}
    for line in lines:
        if re.match(r"\s*-\s*Phase\s*:", line, re.I) and re.search(
                r"\b(Draft|Assumed)\b", line, re.I):
            raise ValueError(f"replace inline phase decisions in {path} with separate "
                             "'- Phase status: P1 = Agreed' and '- Phase status: P2 = Draft' "
                             "rows and select product_design.phase")
        if not re.match(r"\s*-\s*Phase\s+status\b", line, re.I):
            continue
        match = re.fullmatch(r"- Phase status: (P[1-9][0-9]*) = (Agreed|Draft|Assumed \(unattended\))", line)
        if not match or match[1] in phases:
            raise ValueError(f"record one '- Phase status: P1 = Agreed' row per unique phase "
                             f"in {path} using Agreed, Draft or Assumed (unattended)")
        phases[match[1]] = match[2]
    if phases:
        selected = product.get("phase")
        if not isinstance(selected, str) or selected not in phases:
            raise ValueError(f"set product_design.phase to one phase ID from {path}")
        if phases[selected] != "Agreed" and not (
                mode == "unattended" and phases[selected] == "Assumed (unattended)"):
            raise ValueError(f"obtain approval for {selected} in {path} before {mode} work")


def check_contract(product, mode):
    path = required(product, "contract")
    match = re.fullmatch(r"doc/([^/\\\x00\r\n]+)/product-design\.md", path)
    if not match or match[1] in (".", ".."):
        raise ValueError("use doc/<slug>/product-design.md for contract")
    sha = required(product, "commit")
    problem = "provide the full SHA of a product design commit in HEAD's history"
    if not re.fullmatch(r"[0-9a-fA-F]{40}|[0-9a-fA-F]{64}", sha):
        raise ValueError(problem)
    if git(problem, "cat-file", "-t", sha).strip() != "commit":
        raise ValueError(problem)
    git(problem, "merge-base", "--is-ancestor", sha, "HEAD")
    blob = contract_blob(sha, path)
    if blob != contract_blob("HEAD", path):
        raise ValueError(f"{path} changed since approval, refresh the design and commit SHA")
    if git(f"check the working tree for {path}", "status", "--porcelain", "--", path):
        raise ValueError(f"resolve staged or unstaged changes to {path}")

    document = git(f"cannot read {path}", "cat-file", "blob", blob)
    lines = document.splitlines()
    check_phases(lines, product, mode, path)
    statuses = [line for line in lines if re.match(r"\s*-\s*Status\s*:", line, re.I)]
    if not statuses and product["status"] == "REUSE":
        required(product, "legacy_approval")
        return
    if statuses == ["- Status: Agreed"]:
        return
    if mode == "unattended" and statuses == ["- Status: Assumed (unattended)"]:
        return
    raise ValueError(f"record exactly one '- Status: Agreed' in {path} or use "
                     "'- Status: Assumed (unattended)' in unattended mode")


def check_product(product, mode):
    status = required(product, "status", PRODUCT_STATUSES)
    if status == "REUSE" and product.get("contract_change") is not False:
        raise ValueError("REUSE requires contract_change: false, otherwise update the contract with RUN")
    if status != "EXEMPT":
        check_contract(product, mode)
        return
    required(product, "rule", PRODUCT_RULES)
    required(product, "reason")
    for key in ("new_user_behavior", "contract_change", "product_trigger"):
        if product.get(key) is not False:
            raise ValueError(f"product_design EXEMPT requires {key}: false, otherwise RUN or REUSE")


def check_arena(arena, revision):
    required(arena, "evidence")
    if required(arena, "status", ("RAN", "EXEMPT")) == "RAN":
        return
    rule = required(arena, "rule", ARENA_RULES)
    trigger = arena.get("hard_trigger")
    if not isinstance(trigger, bool):
        raise ValueError("set arena.hard_trigger to true or false")
    if trigger and rule not in ARENA_OVERRIDES:
        raise ValueError("run arena or document an earlier settled arena or explicit user opt-out")
    if rule == "Earlier settled arena":
        if "covers_revision" in arena or "settled_revision" not in arena:
            check_revision(arena, "covers_revision", revision, "arena.")
        if "settled_revision" in arena:
            check_revision(arena, "settled_revision", revision, "arena.")


def check(record, revision, mode):
    if not isinstance(record, dict):
        raise ValueError("provide a JSON object on stdin")
    check_revision(record, "scope_revision", revision)
    required(record, "scope")
    if "tdd_kind" in record:
        required(record, "tdd_kind", TDD_STAGES)
    check_product(section(record, "product_design", revision), mode)
    check_arena(section(record, "arena", revision), revision)
    architecture = section(record, "architecture", revision)
    required(architecture, "status", ("SETTLED",))
    for key in ("handoff", "candidates", "signatures", "seam", "files", "defaults", "checks"):
        required(architecture, key)
    throughput = section(record, "throughput", revision)
    for key in ("blocking", "independent", "shared", "split"):
        required(throughput, key)


def example(status):
    product = dict(revision=1, status=status)
    if status == "EXEMPT":
        product.update(rule=PRODUCT_RULES[0], reason="Only lookup cost changes",
                       new_user_behavior=False, contract_change=False, product_trigger=False)
    else:
        product.update(contract="doc/importer/product-design.md", commit="<full commit SHA>")
        if status == "REUSE":
            product["contract_change"] = False
    return {
        "scope_revision": 1,
        "scope": "Index imported rows by ID",
        "product_design": product,
        "arena": dict(revision=1, status="EXEMPT", rule="Localized single-module change",
                      hard_trigger=False, evidence="Only importer lookup changes"),
        "architecture": dict(revision=1, status="SETTLED", published=False,
                             handoff="Main thread, importer revision 1",
                             candidates="Dict over sorted index for exact lookup",
                             signatures="index(rows) -> dict", seam="Pure row index",
                             files="importer.py, test_importer.py", defaults="None",
                             checks="First duplicate ID wins"),
        "throughput": dict(revision=1, blocking="Pin duplicate handling",
                           independent="None, single module", shared="Importer tests",
                           split="One owner for tests and code"),
    }


def compact(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"))


def match_receipt(path, role, expected):
    if not path:
        raise ValueError(f"supply --{role}-receipt for this attempt")
    with open(path, encoding="utf-8") as source:
        receipt = json.load(source, object_pairs_hook=unique_fields)
    if compact(receipt) != compact(dict(expected, role=role)):
        raise ValueError(f"{path} does not match the required {role} receipt for this attempt")


def check_commit(sha, base, head, stage):
    problem = (f"provide a full {stage} SHA for a nonempty single-parent commit "
               f"after {base} in worker HEAD history")
    if len(sha) != len(head) or not re.fullmatch("[0-9a-f]+", sha) or sha == base:
        raise ValueError(problem)
    commit, *parents = git(problem, "rev-list", "--parents", "-1", sha).split()
    if commit != sha or len(parents) != 1:
        raise ValueError(problem)
    git(problem, "merge-base", "--is-ancestor", base, sha)
    git(problem, "merge-base", "--is-ancestor", sha, head)
    trees = git(problem, "rev-parse", f"{sha}^{{tree}}", f"{parents[0]}^{{tree}}").split()
    if trees[0] == trees[1]:
        raise ValueError(problem)


def check_tdd(path, kind, expected):
    if not path:
        raise ValueError("supply --tdd-receipt FILE with the worker's TDD evidence")
    path = Path(path)
    with path.open(encoding="utf-8") as source:
        receipt = json.load(source, object_pairs_hook=unique_fields)
    identity = ("task", "attempt", "start_sha", "worker_head")
    if not isinstance(receipt, dict) or any(receipt.get(k) != expected[k] for k in identity):
        raise ValueError(f"match task, attempt, start_sha and worker_head in {path}")
    fields = {*identity, "kind", *TDD_STAGES[kind]}
    if kind != "red-green":
        fields.add("kickoff")
    if receipt.get("kind") != kind or set(receipt) != fields:
        raise ValueError(f"provide {kind} proof in {path} with fields {', '.join(sorted(fields))}")

    files = [path]

    def evidence(item, key):
        ref = path.parent / required(item, key)
        if not ref.is_file() or any(ref.samefile(other) for other in files):
            raise ValueError(f"reference a separate {key} file in {path}")
        with ref.open("rb") as source:
            if not any(chunk.strip() for chunk in iter(lambda: source.read(8192), b"")):
                raise ValueError(f"record the actual {key} in {ref}")
        files.append(ref)

    if kind != "red-green":
        evidence(receipt, "kickoff")
    base = expected["start_sha"]
    head = expected["worker_head"]
    for stage in TDD_STAGES[kind]:
        item = receipt[stage]
        if not isinstance(item, dict) or set(item) != {"sha", "command", "exit_code", "evidence"}:
            raise ValueError(f"provide sha, command, exit_code and evidence for {stage} in {path}")
        required(item, "command")
        code = item["exit_code"]
        if type(code) is not int or not (1 <= code <= 255 if stage == "red" else code == 0):
            raise ValueError(f"record a failing Red and passing Green or Doctor exit_code for {stage}")
        evidence(item, "evidence")
        sha = required(item, "sha")
        if kind == "red-green":
            check_commit(sha, base, head, stage)
            base = sha
        elif stage == "red" and kind != "red-only":
            if sha != base:
                raise ValueError(f"record the failing {kind} baseline at start_sha")
        else:
            if sha != head:
                raise ValueError(f"record {stage} at worker_head for {kind}")
            check_commit(sha, base, head, stage)


def stage_receipt(record, args):
    if record["architecture"].get("published") is not True:
        raise ValueError("publish the architecture handoff before dispatch and set architecture.published to true")
    task = required(vars(args), "task")
    attempt = required(vars(args), "attempt")
    head = git("cannot determine worker HEAD", "rev-parse", "--verify", "HEAD").strip()
    start = args.start_sha
    if not start or not re.fullmatch("[0-9a-f]+", start) or len(start) != len(head):
        raise ValueError("supply --start-sha with the full starting commit SHA")
    if args.stage == "integration":
        problem = "--start-sha must be a commit in the worker HEAD history"
        if git(problem, "cat-file", "-t", start).strip() != "commit":
            raise ValueError(problem)
        git(problem, "merge-base", "--is-ancestor", start, head)
    elif start != head:
        raise ValueError("HEAD must match --start-sha at dispatch and before the first edit")

    expected = dict(status="PASS", task=task, attempt=attempt, revision=args.revision,
                    mode=args.mode, start_sha=start,
                    design_sha256=hashlib.sha256(compact(record).encode()).hexdigest())
    if args.stage in ("pre-edit", "integration"):
        match_receipt(args.dispatch_receipt, "dispatch", expected)
    if args.stage == "integration":
        match_receipt(args.pre_edit_receipt, "pre-edit", expected)
        expected["worker_head"] = head
        check_tdd(args.tdd_receipt, record.get("tdd_kind", "red-green"), expected)
    return dict(expected, role=args.stage)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        raise ValueError(message)


def main():
    parser = Parser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--revision", type=int)
    action.add_argument("--example", choices=PRODUCT_STATUSES, help="print a template and exit")
    parser.add_argument("--mode", choices=("interactive", "unattended"), default="interactive")
    parser.add_argument("--stage", choices=("dispatch", "pre-edit", "integration"))
    parser.add_argument("--task")
    parser.add_argument("--attempt")
    parser.add_argument("--start-sha")
    parser.add_argument("--dispatch-receipt", metavar="FILE")
    parser.add_argument("--pre-edit-receipt", metavar="FILE")
    parser.add_argument("--tdd-receipt", metavar="FILE")
    try:
        args = parser.parse_args()
        if args.tdd_receipt is not None and args.stage != "integration":
            raise ValueError("--tdd-receipt requires --stage integration")
        if not args.stage and any(v is not None for v in (
                args.task, args.attempt, args.start_sha, args.dispatch_receipt, args.pre_edit_receipt)):
            raise ValueError("receipt options require --stage")
        if args.example:
            if args.stage:
                raise ValueError("examples cannot issue receipts")
            print(json.dumps(example(args.example), indent=2))
            return 0
        if args.revision < 1:
            raise ValueError("--revision must be a positive integer")
        record = json.load(sys.stdin, object_pairs_hook=unique_fields)
        check(record, args.revision, args.mode)
        if args.stage:
            print(compact(stage_receipt(record, args)))
            return 0
    except (ValueError, OSError, subprocess.TimeoutExpired, RecursionError) as error:
        print(f"BLOCKED: {error}")
        return 1
    print("PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
