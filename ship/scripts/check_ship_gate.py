"""Check one Ship action against JSON on stdin without changing Git or the forge."""

import argparse
import json
import os
import subprocess
import sys


def require(ok, message):
    if not ok:
        raise ValueError(message)


def unique_object(pairs):
    obj = dict(pairs)
    require(len(obj) == len(pairs), "remove duplicate JSON keys")
    return obj


def git(*args, data=None):
    return subprocess.run(
        ["git", "--no-replace-objects", *args], input=data, capture_output=True,
        env=dict(os.environ, GIT_NO_LAZY_FETCH="1", GIT_GRAFT_FILE=os.devnull), check=True, timeout=30,
    ).stdout


def commit(ref):
    require(isinstance(ref, str) and ref, "supply the fetched target ref or SHA")
    return git("rev-parse", "--verify", "--end-of-options", ref + "^{commit}").decode().strip()


def delivery(action, evidence):
    receipt = evidence.get("verification")
    require(isinstance(receipt, dict) and receipt.get("scope") == "delivery"
            and receipt.get("verdict") in ("PASS", "PASS+NOTES"),
            "obtain a passing delivery receipt from Verify")
    decisions = evidence.get("open_decisions")
    require(isinstance(decisions, list) and all(isinstance(d, str) and d.strip() for d in decisions),
            "supply the current open_decisions list")
    require(not decisions or action == "draft", "resolve open decisions or publish an authorized draft")

    head = commit("HEAD")
    target = commit(evidence.get("target"))
    bases = git("merge-base", "--all", target, head).decode().split()
    require(len(bases) == 1, "resolve the ambiguous merge base")
    base = bases[0]
    require(receipt.get("base") == base and receipt.get("head") == head,
            f"refresh Verify for the full delivery range {base}..{head}")
    diff = git("diff", "--no-relative", "--no-ext-diff", "--no-textconv", base, head, "--")
    patch = git("patch-id", "--verbatim", data=diff).decode().split()
    require(len(patch) == 2 and receipt.get("patch_id") == patch[0],
            "refresh Verify for the complete nonempty patch including documentation")

    if action in ("ready", "merge"):
        require(evidence.get("pr_head") == head, "read the PR again and verify its current head")
    if action == "merge":
        required = evidence.get("human_review_required")
        require(isinstance(required, bool), "check whether human review is required")
        require(not required or evidence.get("human_approved") is True,
                "obtain required human approval separately from merge permission")
    require(commit("HEAD") == head, "HEAD moved during the check")
    return dict(target=target, base=base, head=head, patch_id=patch[0])


def deletion(evidence):
    prs = evidence.get("open_prs")
    require(evidence.get("inventory_complete") is True and isinstance(prs, list),
            "read every page of open PRs including drafts")
    branch = evidence.get("branch")
    bases = set()
    for pr in prs:
        require(isinstance(pr, dict) and type(pr.get("number")) is int and pr["number"] > 0
                and isinstance(pr.get("baseBranch"), str), "refresh the incomplete open PR inventory")
        require(pr["baseBranch"] != branch, f"confirm retargeting of PR #{pr['number']} before deletion")
        bases.add(pr["baseBranch"])
    require(isinstance(branch, str), "supply the branch to delete")
    for name in bases | {branch}:
        require(not name.startswith("refs/"), "use short branch names throughout the inventory")
        git("check-ref-format", "refs/heads/" + name)
    return dict(branch=branch, open_pr_count=len(prs))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("publish", "draft", "ready", "merge", "delete"))
    action = parser.parse_args().action
    try:
        evidence = json.load(sys.stdin, object_pairs_hook=unique_object)
        require(isinstance(evidence, dict) and evidence.get("authority") == action,
                f"confirm explicit authority for {action}")
        result = deletion(evidence) if action == "delete" else delivery(action, evidence)
    except (OSError, ValueError, RecursionError, subprocess.SubprocessError) as error:
        print(f"Ship blocked ({action}): {error}", file=sys.stderr)
        return 1
    print(json.dumps(dict(action=action, **result)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
