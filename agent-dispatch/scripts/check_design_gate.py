"""Check a design record from stdin against the current project and scope revision."""

import argparse
import json
import re
import subprocess
import sys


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
    status = required(product, "status", ("RUN", "REUSE", "EXEMPT"))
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


class Parser(argparse.ArgumentParser):
    def error(self, message):
        raise ValueError(message)


def main():
    parser = Parser(description=__doc__)
    parser.add_argument("--revision", required=True, type=int)
    parser.add_argument("--mode", choices=("interactive", "unattended"), default="interactive")
    try:
        args = parser.parse_args()
        if args.revision < 1:
            raise ValueError("--revision must be a positive integer")
        check(json.load(sys.stdin), args.revision, args.mode)
    except (ValueError, OSError, subprocess.TimeoutExpired, RecursionError) as error:
        print(f"BLOCKED: {error}")
        return 1
    print("PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
