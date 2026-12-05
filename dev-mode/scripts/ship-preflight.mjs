#!/usr/bin/env node
/**
 * Read-only preflight scanner for dev-mode Ship and PR.
 * Flags added lint/type suppressions, debug leftovers, TODO/FIXME markers,
 * trailing whitespace, PR briefing length/section order, and stable git patch-ids.
 *
 * Usage:
 *   node dev-mode/scripts/ship-preflight.mjs [--base <ref>] [--staged] [--pr-body <file>] [--patch-id]
 */

import { execFileSync } from "node:child_process";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";

const args = process.argv.slice(2);
let baseRef = null;
let forceStaged = false;
let prBodyPath = null;
let printPatchId = false;

for (let i = 0; i < args.length; i += 1) {
  const arg = args[i];
  if (arg === "--base" && args[i + 1]) {
    baseRef = args[++i];
  } else if (arg === "--staged") {
    forceStaged = true;
  } else if (arg === "--pr-body" && args[i + 1]) {
    prBodyPath = args[++i];
  } else if (arg === "--patch-id") {
    printPatchId = true;
  } else if (arg === "--help" || arg === "-h") {
    console.log(
      "Usage: node ship-preflight.mjs [--base <ref>] [--staged] [--pr-body <file>] [--patch-id]"
    );
    process.exit(0);
  }
}

const CODE_RULES = [
  {
    id: "suppression",
    regex:
      /(@ts-ignore|@ts-expect-error|eslint-disable|#\s*noqa\b|#\[allow\(|\/\/\s*nolint\b|#\s*type:\s*ignore\b)/i,
    label: "added lint/type suppression",
  },
  {
    id: "debug",
    regex:
      /(\bconsole\.log\s*\(|\bdebugger\b|\bpdb\.set_trace\s*\(|\bbreakpoint\s*\(|\bdbg!\s*\()/,
    label: "added debug statement",
  },
  {
    id: "marker",
    regex: /(\bFIXME\b|\bHACK\b|\bXXX\b|\bTODO\s*\()/,
    label: "added unresolved marker",
  },
];

const PR_SECTION_ORDER = [
  "Why",
  "What changed",
  "Scope",
  "Tradeoffs",
  "Blast Radius",
  "Verification",
];

function runGit(gitArgs) {
  return execFileSync("git", gitArgs, { encoding: "utf8", maxBuffer: 20 * 1024 * 1024 });
}

function getDiffText() {
  const baseArgs = ["diff", "-U0", "--no-color", "--no-ext-diff", "--no-prefix"];
  if (baseRef) {
    return runGit([...baseArgs, `${baseRef}...HEAD`]);
  }
  if (forceStaged) {
    return runGit([...baseArgs, "--cached"]);
  }
  const staged = runGit([...baseArgs, "--cached"]);
  if (staged.trim().length > 0) {
    return staged;
  }
  return runGit(baseArgs);
}

function scanDiff(diffText) {
  const findings = [];
  let currentFile = null;
  let currentLine = 0;

  for (const rawLine of diffText.split(/\r?\n/)) {
    if (rawLine === "+++ /dev/null") {
      currentFile = null;
      continue;
    }
    if (rawLine.startsWith("+++ ")) {
      currentFile = rawLine.slice(4);
      continue;
    }
    const hunkMatch = /^@@ -\d+(?:,\d+)? \+(\d+)(?:,\d+)? @@/.exec(rawLine);
    if (hunkMatch) {
      currentLine = Number(hunkMatch[1]);
      continue;
    }
    if (!currentFile || rawLine.startsWith("+++") || !rawLine.startsWith("+")) {
      continue;
    }

    const lineText = rawLine.slice(1);
    const isDocFile = /\.(md|mdx|txt|rst)$/i.test(currentFile);
    const isSelf = currentFile.endsWith("scripts/ship-preflight.mjs");

    if (!isDocFile && !isSelf) {
      for (const rule of CODE_RULES) {
        if (rule.regex.test(lineText)) {
          findings.push(
            `${currentFile}:${currentLine} [${rule.id}] ${rule.label}: ${lineText.trim().slice(0, 90)}`
          );
        }
      }
      if (/[ \t]+$/.test(lineText) && lineText.trim().length > 0) {
        findings.push(
          `${currentFile}:${currentLine} [whitespace] trailing whitespace`
        );
      }
    }
    currentLine += 1;
  }
  return findings;
}

function scanPrBody(filePath) {
  const findings = [];
  const resolved = resolve(filePath);
  const content = readFileSync(resolved, "utf8");
  const lines = content.split(/\r?\n/);
  const nonEmptyLines = lines.filter((l) => l.trim().length > 0);

  if (nonEmptyLines.length > 40) {
    findings.push(
      `${filePath}:1 [pr-length] ${nonEmptyLines.length} non-empty lines (max 40)`
    );
  }

  let lastOrderIdx = -1;
  lines.forEach((line, idx) => {
    const match = /^##\s+(.+?)\s*$/.exec(line);
    if (!match) return;
    const heading = match[1];
    const orderIdx = PR_SECTION_ORDER.indexOf(heading);
    if (orderIdx === -1) {
      findings.push(
        `${filePath}:${idx + 1} [pr-section] unexpected section "## ${heading}"`
      );
    } else if (orderIdx <= lastOrderIdx) {
      findings.push(
        `${filePath}:${idx + 1} [pr-order] "## ${heading}" is out of order (expected: ${PR_SECTION_ORDER.join(" -> ")})`
      );
    } else {
      lastOrderIdx = orderIdx;
    }
  });
  return findings;
}

function computePatchId(diffText) {
  if (!diffText.trim()) return "empty";
  const out = execFileSync("git", ["patch-id", "--stable"], {
    input: diffText,
    encoding: "utf8",
    maxBuffer: 20 * 1024 * 1024,
  }).trim();
  return out ? out.split(/\s+/)[0] : "empty";
}

function getFullDiffText(excludeDocsAndTests = false) {
  const baseArgs = ["diff", "--no-color", "--no-ext-diff"];
  let rangeArgs = [];
  if (baseRef) {
    rangeArgs = [`${baseRef}...HEAD`];
  } else if (forceStaged) {
    rangeArgs = ["--cached"];
  } else if (runGit([...baseArgs, "--cached"]).trim().length > 0) {
    rangeArgs = ["--cached"];
  }
  const pathSpecs = excludeDocsAndTests
    ? [
        "--",
        ".",
        ":(exclude)*.md",
        ":(exclude)*.mdx",
        ":(exclude)*.txt",
        ":(exclude)*.rst",
        ":(exclude)*.test.*",
        ":(exclude)*.spec.*",
        ":(exclude)*_test.*",
        ":(exclude)test/**",
        ":(exclude)tests/**",
        ":(exclude)__tests__/**",
      ]
    : [];
  return runGit([...baseArgs, ...rangeArgs, ...pathSpecs]);
}

const findings = [];
try {
  findings.push(...scanDiff(getDiffText()));
  if (printPatchId) {
    const fullId = computePatchId(getFullDiffText(false));
    const logicId = computePatchId(getFullDiffText(true));
    console.log(`PATCH_ID full=${fullId} logic=${logicId}`);
  }
} catch (error) {
  console.error(`FAIL: unable to read git diff (${error.message})`);
  process.exit(2);
}

if (prBodyPath) {
  try {
    findings.push(...scanPrBody(prBodyPath));
  } catch (error) {
    console.error(`FAIL: unable to read PR body (${error.message})`);
    process.exit(2);
  }
}

if (findings.length === 0) {
  console.log("PASS: ship-preflight found 0 issues.");
  process.exit(0);
}

console.log(`FAIL: ship-preflight found ${findings.length} issue(s):`);
for (const item of findings) {
  console.log(`- ${item}`);
}
process.exit(1);
