"""Check a design record from stdin against the current project and scope revision."""

import argparse
import hashlib
import json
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
    result = subprocess.run(["git", "--literal-pathspecs", *args], capture_output=True, timeout=10)
    if result.returncode:
        raise ValueError(problem)
    return result.stdout.decode("utf-8")


def contract_blob(ref, path):
    problem = f"commit a regular file at {path} in {ref}"
    entry = git(problem, "ls-tree", "-z", ref, "--", path)
    if not entry.startswith(("100644 blob ", "100755 blob ")):
        raise ValueError(problem)
    return entry.split("\t", 1)[0].split()[-1]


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
    statuses = [line for line in document.splitlines() if re.match(r"\s*-\s*Status\s*:", line, re.I)]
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
        receipt = json.load(source)
    if compact(receipt) != compact(dict(expected, role=role)):
        raise ValueError(f"{path} does not match the required {role} receipt for this attempt")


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
    try:
        args = parser.parse_args()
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
        record = json.load(sys.stdin)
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
