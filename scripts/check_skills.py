#!/usr/bin/env python3
"""Repository invariant checker for Skills.

Enforces:
  - links: relative Markdown links and GitHub-style #heading anchors resolve.
  - frontmatter: every */SKILL.md has valid YAML frontmatter, quoted description,
    allowed keys, and name == <parent-dir>.
  - auto-trigger: only pangu/SKILL.md may omit 'disable-model-invocation: true'.
  - catalog: every pangu/playbooks/*.md is listed in pangu/SKILL.md.
  - playbook-gates: check branch isolation, verification audit links, ordered
    feature gates, and direct links to design, verification and delivery checks.
  - batch-links: require one batch coordination heading and direct caller links.
  - rebase-safety: every 'git rebase --onto' command passes '--no-update-refs'.

Run locally and in CI with:
    python3 scripts/check_skills.py
"""

from __future__ import annotations

import argparse
import difflib
import json
import pathlib
import re
import sys
from collections import defaultdict
from collections.abc import Iterator

ALLOWED_FRONTMATTER_KEYS = {"name", "description", "disable-model-invocation"}
IGNORED_DIRS = {".git", ".tmp", "node_modules", "__pycache__"}
LINK_RE = re.compile(r"(?<!!)\[[^\]]*\]\(([^)\s]+)\)")
HEADING_RE = re.compile(r"^#{1,6}\s+(.+?)\s*#*\s*$")
FENCE_RE = re.compile(r"^(`{3,}|~{3,})")
REBASE_CMD_RE = re.compile(r"\bgit\s+rebase\b[^`|\n;&]*")


FEATURE_INTEGRATION = "## Gate 5. Integrate and verify"
FEATURE_GATES = {
    "## Gate 1. Product contract": ("../../product-design/SKILL.md#when-to-run-and-status-values",),
    "## Gate 2. Architecture": (
        "../../architect/SKILL.md#present-the-settled-architecture",
        "../../arena/SKILL.md#when-to-run-and-exemptions",
    ),
    "## Gate 3. Throughput checkpoint and prerequisites": (
        "../../agent-dispatch/SKILL.md#throughput-checkpoint",
    ),
    "## Gate 4. Implement with TDD": ("../../agent-dispatch/SKILL.md#feature-design-check",),
    FEATURE_INTEGRATION: (
        "../../agent-dispatch/SKILL.md#feature-design-check",
        "../../verify/SKILL.md#feature-verification-manifest",
        "../../ship/SKILL.md#run-the-preflight",
    ),
}


def github_slug(heading: str) -> str:
    text = re.sub(r"`([^`]*)`", r"\1", heading)
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)
    text = text.strip().lower()
    text = re.sub(r"[^\w\s-]", "", text)
    text = re.sub(r"\s+", "-", text)
    return text


def iter_markdown_files(root: pathlib.Path) -> list[pathlib.Path]:
    files: list[pathlib.Path] = []
    for path in sorted(root.rglob("*.md")):
        if any(part in IGNORED_DIRS for part in path.relative_to(root).parts):
            continue
        files.append(path)
    return files


def unfenced_lines(path: pathlib.Path) -> Iterator[str]:
    in_fence: str | None = None
    for line in path.read_text(encoding="utf-8").splitlines():
        m_fence = FENCE_RE.match(line.strip())
        if m_fence:
            marker = m_fence.group(1)
            if in_fence is None:
                in_fence = marker[0] * len(marker)
            elif line.strip().startswith(in_fence[0] * len(in_fence)):
                in_fence = None
            continue
        if in_fence is None:
            yield line


def extract_anchors(path: pathlib.Path) -> list[str]:
    anchors: list[str] = []
    counts: dict[str, int] = defaultdict(int)
    for line in unfenced_lines(path):
        m_head = HEADING_RE.match(line)
        if m_head:
            base = github_slug(m_head.group(1))
            if not base:
                continue
            idx = counts[base]
            counts[base] += 1
            anchors.append(base if idx == 0 else f"{base}-{idx}")
    return anchors


def strip_inline_code(line: str) -> str:
    return re.sub(r"`[^`]*`", "", line)


def check_links(root: pathlib.Path, md_files: list[pathlib.Path]) -> list[str]:
    errors: list[str] = []
    anchor_map: dict[pathlib.Path, list[str]] = {
        f.resolve(): extract_anchors(f) for f in md_files
    }
    all_rel_paths = [str(f.relative_to(root)) for f in md_files]

    for md in md_files:
        rel_md = str(md.relative_to(root))
        is_template = "assets" in md.relative_to(root).parts and md.name.endswith("-template.md")
        in_fence: str | None = None
        for lineno, raw_line in enumerate(md.read_text(encoding="utf-8").splitlines(), start=1):
            m_fence = FENCE_RE.match(raw_line.strip())
            if m_fence:
                marker = m_fence.group(1)
                if in_fence is None:
                    in_fence = marker[0] * len(marker)
                elif raw_line.strip().startswith(in_fence[0] * len(in_fence)):
                    in_fence = None
                continue
            if in_fence is not None:
                continue

            line = strip_inline_code(raw_line)
            for match in LINK_RE.finditer(line):
                target_raw = match.group(1)
                if (
                    target_raw.startswith(("http://", "https://", "mailto:", "t3-thread://"))
                    or "<" in target_raw
                    or ">" in target_raw
                ):
                    continue

                if "#" in target_raw:
                    path_part, frag = target_raw.split("#", 1)
                else:
                    path_part, frag = target_raw, None

                if is_template and path_part and "/" not in path_part and frag is None:
                    continue

                target_path = md.resolve() if not path_part else (md.parent / path_part).resolve()
                if not target_path.exists():
                    suggestion_pool = all_rel_paths
                    try:
                        rel_guess = str(target_path.relative_to(root.resolve()))
                    except ValueError:
                        rel_guess = path_part
                    closest = difflib.get_close_matches(rel_guess, suggestion_pool, n=3, cutoff=0.4)
                    hint = (
                        f"Closest existing file(s): {closest}."
                        if closest
                        else "Create the target file or remove the stale link."
                    )
                    errors.append(
                        f"[BROKEN_LINK] {rel_md}:{lineno}: target '{target_raw}' does not exist. "
                        f"Fix: update link in {rel_md}:{lineno}. {hint}"
                    )
                    continue

                if frag is not None:
                    valid_anchors = anchor_map.get(target_path, [])
                    if frag not in valid_anchors:
                        closest = difflib.get_close_matches(frag, valid_anchors, n=3, cutoff=0.4)
                        target_rel = str(target_path.relative_to(root.resolve()))
                        hint = (
                            f"Use one of: {['#' + c for c in closest]}"
                            if closest
                            else f"Available anchors in {target_rel}: {['#' + a for a in valid_anchors[:8]]}"
                        )
                        errors.append(
                            f"[BROKEN_ANCHOR] {rel_md}:{lineno}: anchor '#{frag}' not found in '{path_part or rel_md}'. "
                            f"Fix: update anchor in {rel_md}:{lineno}. {hint}"
                        )
    return errors


def parse_frontmatter(skill_md: pathlib.Path, root: pathlib.Path) -> tuple[dict[str, tuple[int, str]], list[str]]:
    rel = str(skill_md.relative_to(root))
    lines = skill_md.read_text(encoding="utf-8").splitlines()
    errors: list[str] = []
    fields: dict[str, tuple[int, str]] = {}

    if not lines or lines[0].strip() != "---":
        errors.append(
            f"[FRONTMATTER_MISSING] {rel}:1: missing opening '---' YAML frontmatter delimiter. "
            f"Fix: add YAML frontmatter (name, description, disable-model-invocation) at {rel}:1."
        )
        return fields, errors

    closing_idx: int | None = None
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            closing_idx = i
            break

    if closing_idx is None:
        errors.append(
            f"[FRONTMATTER_UNCLOSED] {rel}:1: missing closing '---' frontmatter delimiter. "
            f"Fix: add closing '---' line after frontmatter keys in {rel}."
        )
        return fields, errors

    for i in range(1, closing_idx):
        lineno = i + 1
        raw = lines[i]
        if not raw.strip():
            continue
        m = re.match(r"^([a-zA-Z0-9_-]+)\s*:\s*(.*)$", raw)
        if not m:
            errors.append(
                f"[FRONTMATTER_SYNTAX] {rel}:{lineno}: invalid frontmatter line '{raw}'. "
                f"Fix: use single-line 'key: value' syntax in {rel}:{lineno} (see pangu/SKILL.md:1-4)."
            )
            continue
        key, val = m.group(1), m.group(2).strip()
        if key not in ALLOWED_FRONTMATTER_KEYS:
            errors.append(
                f"[FRONTMATTER_KEY] {rel}:{lineno}: unsupported key '{key}'. "
                f"Fix: use only {sorted(ALLOWED_FRONTMATTER_KEYS)} in {rel}:{lineno}."
            )
        if key in fields:
            errors.append(
                f"[FRONTMATTER_DUPLICATE] {rel}:{lineno}: duplicate key '{key}'. "
                f"Fix: remove duplicate '{key}' line in {rel}:{lineno}."
            )
        fields[key] = (lineno, val)

    return fields, errors


def check_frontmatter_and_autotrigger(
    root: pathlib.Path,
    skill_files: list[pathlib.Path],
    run_frontmatter: bool,
    run_autotrigger: bool,
) -> list[str]:
    errors: list[str] = []
    auto_triggered: list[str] = []

    for skill_md in skill_files:
        rel = str(skill_md.relative_to(root))
        expected_name = skill_md.parent.name
        fields, parse_errs = parse_frontmatter(skill_md, root)
        if run_frontmatter:
            errors.extend(parse_errs)

            if "name" not in fields:
                errors.append(
                    f"[FRONTMATTER_NAME] {rel}:1: missing 'name:' key. "
                    f"Fix: add 'name: {expected_name}' in {rel} frontmatter."
                )
            else:
                lineno, raw_name = fields["name"]
                clean_name = raw_name.strip().strip('"').strip("'")
                if clean_name != expected_name:
                    errors.append(
                        f"[FRONTMATTER_NAME] {rel}:{lineno}: frontmatter name '{clean_name}' does not match "
                        f"directory '{expected_name}/'. Fix: set 'name: {expected_name}' in {rel}:{lineno} "
                        f"(or rename directory '{expected_name}/' to '{clean_name}/')."
                    )

            if "description" not in fields:
                errors.append(
                    f"[FRONTMATTER_DESC] {rel}:1: missing 'description:' key. "
                    f"Fix: add double-quoted 'description: \"...\"' in {rel} frontmatter."
                )
            else:
                lineno, raw_desc = fields["description"]
                if not (raw_desc.startswith('"') and raw_desc.endswith('"') and len(raw_desc) >= 2):
                    errors.append(
                        f"[FRONTMATTER_UNQUOTED] {rel}:{lineno}: 'description' must be double-quoted to prevent "
                        f"': ' YAML parse errors. Fix: wrap the value in double quotes at {rel}:{lineno} "
                        f"(description: \"...\")."
                    )
                else:
                    try:
                        parsed = json.loads(raw_desc)
                        if not isinstance(parsed, str) or not parsed.strip():
                            raise ValueError("empty description")
                    except (json.JSONDecodeError, ValueError) as exc:
                        errors.append(
                            f"[FRONTMATTER_YAML] {rel}:{lineno}: malformed quoted description ({exc}). "
                            f"Fix: escape inner double quotes as '\\\"' in {rel}:{lineno}."
                        )

            if "disable-model-invocation" in fields:
                lineno, raw_dmi = fields["disable-model-invocation"]
                if raw_dmi != "true":
                    errors.append(
                        f"[FRONTMATTER_DMI] {rel}:{lineno}: expected 'disable-model-invocation: true', "
                        f"got '{raw_dmi}'. Fix: set 'disable-model-invocation: true' or remove the line in {rel}:{lineno}."
                    )

        if run_autotrigger:
            dmi = fields.get("disable-model-invocation")
            if not (dmi and dmi[1] == "true"):
                auto_triggered.append(rel)

    if run_autotrigger:
        extra = [p for p in auto_triggered if p != "pangu/SKILL.md"]
        if extra:
            errors.append(
                f"[AUTO_TRIGGER] Only 'pangu/SKILL.md' may auto-trigger; found extra auto-triggered skill(s): "
                f"{extra}. Fix: add 'disable-model-invocation: true' to frontmatter in {', '.join(extra)}."
            )

    return errors


def check_catalog(root: pathlib.Path) -> list[str]:
    errors: list[str] = []
    pangu_skill = root / "pangu" / "SKILL.md"
    playbooks_dir = root / "pangu" / "playbooks"
    if not pangu_skill.exists() or not playbooks_dir.exists():
        return errors

    pangu_text = pangu_skill.read_text(encoding="utf-8")
    for pb in sorted(playbooks_dir.glob("*.md")):
        expected_ref = f"(playbooks/{pb.name})"
        if expected_ref not in pangu_text:
            errors.append(
                f"[CATALOG_MISSING] pangu/playbooks/{pb.name}: playbook is not listed in pangu/SKILL.md. "
                f"Fix: add a row linking '{expected_ref}' under '### Playbooks (pick one)' in pangu/SKILL.md."
            )
    return errors


def section_links(path: pathlib.Path) -> Iterator[tuple[str, set[str]]]:
    if not path.is_file():
        return
    heading = ""
    links: set[str] = set()
    for line in unfenced_lines(path):
        if line.startswith(("# ", "## ")):
            yield heading, links
            heading = line.rstrip()
            links = set()
        links.update(LINK_RE.findall(strip_inline_code(line)))
    yield heading, links


def check_feature_gates(rel: str, sections: list[tuple[str, set[str]]]) -> list[str]:
    errors: list[str] = []
    gates = [heading for heading, _ in sections if heading.startswith("## Gate ")]
    if gates != list(FEATURE_GATES):
        errors.append(
            f"[PLAYBOOK_GATE] {rel}: found gate headings {gates}. "
            f"Fix: use these exact headings once each in order: {list(FEATURE_GATES)}."
        )
    for heading, links in sections:
        for target in FEATURE_GATES.get(heading, ()):
            if target not in links:
                errors.append(
                    f"[PLAYBOOK_GATE] {rel}: missing direct link under '{heading}'. "
                    f"Fix: add a Markdown link to '{target}' in that section."
                )
    return errors


def check_playbook_gates(root: pathlib.Path) -> list[str]:
    errors: list[str] = []
    isolation = "../SKILL.md#task-branch-isolation"
    audit = "../../verify/SKILL.md#step-6-record-the-verdict-and-hand-off"
    integration_sections = {
        "feature": FEATURE_INTEGRATION,
        "bug-fix": "## Integrate and verify",
        "refactoring": "## Integrate and verify",
        "perf-forensics": "## Verify and deliver",
    }
    for name, section in integration_sections.items():
        rel = f"pangu/playbooks/{name}.md"
        sections = list(section_links(root / rel))
        if name == "feature":
            errors.extend(check_feature_gates(rel, sections))
        if not any(isolation in links for _, links in sections):
            errors.append(
                f"[PLAYBOOK_GATE] {rel}: missing task branch isolation link. "
                f"Fix: add [Task branch isolation]({isolation}) under '{section}'."
            )
        if not any(heading == "## Report the outcome" and audit in links for heading, links in sections):
            errors.append(
                f"[PLAYBOOK_GATE] {rel}: missing verification audit link. "
                f"Fix: add [compact verification audit block]({audit}) under '## Report the outcome'."
            )

    design = "../agent-dispatch/SKILL.md#feature-design-check"
    for rel in ("pangu/worker.md", "architect/SKILL.md", "verify/SKILL.md"):
        if not any(design in links for _, links in section_links(root / rel)):
            errors.append(
                f"[PLAYBOOK_GATE] {rel}: missing direct feature design check link. "
                f"Fix: add [Feature design check]({design})."
            )

    routes = {
        ("agent-dispatch/SKILL.md", "## Feature design check"): ("scripts/check_design_gate.py",),
        ("pangu/SKILL.md", "## Core invariants"): (
            "../ship/SKILL.md#run-the-preflight", "playbooks/pr-babysit.md",
        ),
        ("ship/SKILL.md", "## Run the preflight"): ("scripts/check_ship_gate.py",),
        ("verify/SKILL.md", "## Step 4. Run independent verification"): (
            "scripts/check_verification_gate.py",
        ),
    }
    for (rel, heading), targets in routes.items():
        sections = list(section_links(root / rel))
        for target in targets:
            if not any(title == heading and target in links for title, links in sections):
                errors.append(
                    f"[PLAYBOOK_GATE] {rel}: missing direct link under '{heading}'. "
                    f"Fix: add a Markdown link to '{target}' in that section."
                )
    return errors


def check_batch_links(root: pathlib.Path) -> list[str]:
    errors: list[str] = []
    owner = "agent-dispatch/SKILL.md"
    headings = [heading for heading, _ in section_links(root / owner)]
    if headings.count("## Batch coordination") != 1:
        errors.append(f"[BATCH_LINK] {owner}: use exactly one '## Batch coordination' heading.")

    for rel in (
        "pangu/SKILL.md",
        "pangu/worker.md",
        "pangu/playbooks/autopilot.md",
        "pangu/playbooks/handoff.md",
        "architect/SKILL.md",
        "verify/SKILL.md",
        "decision-log/SKILL.md",
        "ship/SKILL.md",
        "tdd/SKILL.md",
    ):
        prefix = "../" * len(pathlib.Path(rel).parent.parts)
        target = f"{prefix}{owner}#batch-coordination"
        if not any(target in links for _, links in section_links(root / rel)):
            errors.append(f"[BATCH_LINK] {rel}: add [Batch coordination]({target}).")
    return errors


def check_rebase_safety(root: pathlib.Path, md_files: list[pathlib.Path]) -> list[str]:
    errors: list[str] = []
    for md in md_files:
        rel_md = str(md.relative_to(root))
        for lineno, raw_line in enumerate(md.read_text(encoding="utf-8").splitlines(), start=1):
            for match in REBASE_CMD_RE.finditer(raw_line):
                cmd = match.group(0)
                if re.search(r"--onto\b", cmd) and not re.search(r"--no-update-refs\b", cmd):
                    errors.append(
                        f"[UNSAFE_REBASE] {rel_md}:{lineno}: '{cmd.strip()}' omits '--no-update-refs' "
                        f"(global rebase.updateRefs=true can silently rewrite trunk or sibling branches). "
                        f"Fix: use 'git rebase --no-update-refs --onto ...' in {rel_md}:{lineno}."
                    )
    return errors


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validate Skills repository invariants.")
    parser.add_argument(
        "root",
        nargs="?",
        default=str(pathlib.Path(__file__).resolve().parent.parent),
        help="Repository root directory (defaults to parent of scripts/).",
    )
    parser.add_argument(
        "--rule",
        choices=["all", "links", "frontmatter", "auto-trigger", "catalog", "playbook-gates", "batch-links", "rebase-safety"],
        action="append",
        help="Run only selected rule(s). Defaults to 'all'.",
    )
    args = parser.parse_args(argv)

    root = pathlib.Path(args.root).resolve()
    rules = set(args.rule or ["all"])
    run_all = "all" in rules

    md_files = iter_markdown_files(root)
    skill_files = sorted(root.glob("*/SKILL.md"))

    errors: list[str] = []
    if run_all or "frontmatter" in rules or "auto-trigger" in rules:
        errors.extend(
            check_frontmatter_and_autotrigger(
                root,
                skill_files,
                run_frontmatter=(run_all or "frontmatter" in rules),
                run_autotrigger=(run_all or "auto-trigger" in rules),
            )
        )
    if run_all or "links" in rules:
        errors.extend(check_links(root, md_files))
    if run_all or "catalog" in rules:
        errors.extend(check_catalog(root))
    if run_all or "playbook-gates" in rules:
        errors.extend(check_playbook_gates(root))
    if run_all or "batch-links" in rules:
        errors.extend(check_batch_links(root))
    if run_all or "rebase-safety" in rules:
        errors.extend(check_rebase_safety(root, md_files))

    if errors:
        print(f"FAIL: {len(errors)} issue(s) found in {root}")
        for err in errors:
            print(f"  - {err}")
        return 1

    print(f"PASS: {len(skill_files)} skills and {len(md_files)} markdown files validated cleanly in {root}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
