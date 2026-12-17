"""Reduce feature verification receipts against pinned requirements and the Git checkout."""

import argparse
import json
import os
import re
import subprocess
import sys


GATES = {"code-hygiene", "blast-radius", "interrogate", "verify-formal", "benchmark-checklist"}


def unique_object(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("duplicate JSON keys")
    return result


def text(value):
    return isinstance(value, str) and value.strip().casefold() not in {
        "", "tbd", "missing", "none", "n/a", "todo", "unknown", "-"
    }


def names(items):
    return isinstance(items, list) and items and all(map(text, items)) and len(set(items)) == len(items)


def mapping(value):
    return value if isinstance(value, dict) else {}


def git(*args, data=None):
    run = subprocess.run(["git", "--no-replace-objects", *args], input=data, capture_output=True,
                         env=dict(os.environ, GIT_NO_LAZY_FETCH="1"), timeout=30)
    if run.returncode:
        raise ValueError(f"git {args[0]} failed")
    return run.stdout


def commit(ref):
    if not ref:
        raise ValueError("expected a target ref or SHA")
    return git("rev-parse", "--verify", "--end-of-options", ref + "^{commit}").decode().strip()


def identity(target):
    head = commit("HEAD")
    bases = git("merge-base", "--all", commit(target), head).decode().split()
    if len(bases) != 1:
        raise ValueError("resolve the ambiguous merge base")
    base = bases[0]
    diff = git("diff", "--no-relative", "--no-ext-diff", "--no-textconv", base, head, "--")
    patch = git("patch-id", "--verbatim", data=diff).split()
    if len(patch) != 2:
        raise ValueError("expected one non-empty patch_id")
    return dict(base=base, head=head, patch_id=patch[0].decode())


def contract_lines(document):
    fence = None
    for line in document.splitlines():
        if fence:
            if re.fullmatch(rf"\s*{fence[0]}{{{len(fence)},}}\s*", line):
                fence = None
            continue
        opening = re.match(r"\s*(`{3,}|~{3,})", line)
        if opening:
            fence = opening[1]
            yield ""
        else:
            yield line


FEATURE_ID = r"F[0-9]+-(?:AC|E)[0-9]+"
BULLET = re.compile(
    rf"\s*[-+*]\s+[`*_]*({FEATURE_ID})[`*_]*"
    r"(?:\s+\(F[0-9]+-AC[0-9]+(?:,\s*F[0-9]+-AC[0-9]+)*\))?[.:](?=[`*_\s]|$)"
)


def table_ids(header, cells):
    success = header.index("id") if "id" in header else 0
    if success < len(cells) and re.fullmatch(r"SC[0-9]+", cells[success]):
        yield cells[success]
    columns = [header.index(name) for name in ("id", "rule", "example") if name in header]
    for index in columns or [0]:
        if index >= len(cells):
            continue
        feature = re.match(rf"({FEATURE_ID})[`*_]*(?:[.:](?=\s|$)|$)", cells[index])
        if feature:
            yield feature[1]


def contract_requirements(head, path):
    if not text(path) or not re.fullmatch(r"doc/[^/\\\x00\r\n]+/product-design\.md", path):
        raise ValueError("expected contract path doc/<slug>/product-design.md")
    document = git("show", f"{head}:{path}").decode()
    required = {}
    post_launch = set()
    channel_rows = []
    header = previous = []
    for line in contract_lines(document):
        bullet = BULLET.match(line)
        if bullet:
            required.setdefault(bullet[1], set())
            header = previous = []
            continue
        if "|" not in line:
            header = previous = []
            continue
        row = line.strip().removeprefix("|").removesuffix("|")
        cells = [cell.strip().strip("`*_").strip() for cell in re.split(r"(?<!\\)\|", row)]
        if all(re.fullmatch(r":?-+:?", cell) for cell in cells):
            header = [cell.casefold() for cell in previous]
            continue
        previous = cells
        keys = list(table_ids(header, cells))
        if "check window" in header:
            column = header.index("check window")
            if column < len(cells) and cells[column].casefold() == "post-launch":
                post_launch.update(key for key in keys if key.startswith("SC"))
                keys = [key for key in keys if not key.startswith("SC")]
        for key in keys:
            if set(header) != {"id", "required channels"}:
                required.setdefault(key, set())
            if "required channels" in header:
                column = header.index("required channels")
                channel_rows.append((key, cells[column] if column < len(cells) else ""))

    # A separate channel table can precede the metric's Check window declaration.
    for key, value in channel_rows:
        if key in post_launch and key not in required:
            continue
        items = [item.strip().strip("`*_").strip() for item in value.split(",")]
        if not names(items):
            raise ValueError(f"{path}: give {key} distinct, nonempty comma-separated Required channels")
        required.setdefault(key, set()).update(items)
    return required


def coverage(req, pin, criteria, gaps):
    if "contract" in req:
        required = contract_requirements(pin["head"], req["contract"])
    elif text(req.get("product_exemption")):
        required = {}
    else:
        raise ValueError("missing contract or product_exemption")
    ids = set(required)
    if not ids and not text(req.get("architecture")):
        gaps.append("missing architecture outcome source")
    if pin["scope"] == "phase":
        phases = mapping(req.get("phases"))
        if not text(req.get("source")):
            gaps.append("missing phase mapping source")
        for key in ids | set(criteria):
            if not text(phases.get(key)):
                gaps.append(f"missing phase for {key}")
            elif key in criteria and phases[key] != pin["phase"]:
                gaps.append(f"{key} belongs to another phase")
        ids = {key for key in phases if phases[key] == pin["phase"]}
    elif any(key in req for key in ("phase", "phases")):
        gaps.append("delivery cannot defer phase checks")
    for key in ids:
        if key not in criteria:
            gaps.append(f"missing criterion {key}")
        elif names(criteria[key]):
            for channel in required.get(key, set()) - set(criteria[key]):
                gaps.append(f"missing required channel {key}/{channel}")


def check(record, target):
    req = mapping(mapping(record).get("requirements"))
    receipts = mapping(mapping(record).get("receipts"))
    gaps, failures = [], []

    def proof(label, item):
        item = mapping(item)
        status = item.get("status")
        if status in ("FAIL", "ISSUES"):
            failures.append(label)
        elif status != "PASS":
            gaps.append(f"{label} needs PASS")
        if not text(item.get("ref")):
            gaps.append(f"{label} missing receipt ref")

    criteria = mapping(req.get("criteria"))
    evidence = mapping(receipts.get("evidence"))
    if not criteria:
        gaps.append("missing criteria")
    for key in criteria.keys() | evidence.keys():
        channels = criteria.get(key)
        actual = mapping(evidence.get(key))
        if not text(key) or not names(channels):
            gaps.append(f"invalid criterion or channels for {key}")
            channels = []
        for channel in set(channels) | actual.keys():
            if channel not in channels:
                gaps.append(f"unassigned {key}/{channel}")
            proof(f"{key}/{channel}", actual.get(channel))

    authors, assigned = req.get("authors"), req.get("verifiers")
    verdicts = mapping(receipts.get("verifiers"))
    if not names(authors) or not names(assigned):
        gaps.append("missing or invalid authors or verifiers")
        authors = assigned = []
    for name in set(assigned) | verdicts.keys():
        if name in authors or name not in assigned:
            gaps.append(f"{name} is not an assigned non-author")
        proof(f"verifier {name}", verdicts.get(name))

    exemptions = mapping(req.get("exemptions"))
    gates = mapping(receipts.get("gates"))
    if not isinstance(req.get("exemptions"), dict):
        gaps.append("missing exemptions map")
    for name in GATES | gates.keys() | exemptions.keys():
        gate = mapping(gates.get(name))
        if name not in GATES:
            gaps.append(f"unknown gate {name}")
        if name in exemptions:
            if (not text(exemptions[name]) or
                    gate != {"action": "EXEMPT", "reason": exemptions[name]}):
                gaps.append(f"{name} needs exact exemption")
        elif gate.get("action") != "RAN":
            gaps.append(f"{name} missing RAN")
        if name not in exemptions or "status" in gate:
            proof(name, gate)

    notes = receipts.get("notes", [])
    if not isinstance(notes, list) or not all(map(text, notes)):
        gaps.append("invalid notes")
    try:
        pin = identity(target)
        pin["scope"] = req.get("scope")
        if pin["scope"] not in ("phase", "delivery"):
            gaps.append("invalid scope")
        if pin["scope"] == "phase":
            pin["phase"] = req.get("phase")
            if not text(pin["phase"]):
                gaps.append("missing phase")
        elif "phase" in receipts:
            gaps.append("phase receipts cannot prove delivery")
        for key, value in pin.items():
            if req.get(key) != value or receipts.get(key) != value:
                gaps.append(f"stale or missing {key}")
        coverage(req, pin, criteria, gaps)
        if commit("HEAD") != pin["head"]:
            gaps.append("HEAD moved during the check")
    except (ValueError, OSError, subprocess.TimeoutExpired) as error:
        gaps.append(str(error))

    if failures or gaps:
        return dict(verdict="FAIL" if failures else "BLOCKED", failures=sorted(failures), gaps=sorted(gaps))
    return dict(pin, verdict="PASS+NOTES" if notes else "PASS")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--target", required=True, help="integration branch or commit")
    args = parser.parse_args()
    try:
        result = check(json.load(sys.stdin, object_pairs_hook=unique_object), args.target)
    except (ValueError, OSError, RecursionError) as error:
        result = dict(verdict="BLOCKED", gaps=[str(error)])
    print(json.dumps(result, sort_keys=True))
    return 0 if result["verdict"] in ("PASS", "PASS+NOTES") else 1


if __name__ == "__main__":
    sys.exit(main())
