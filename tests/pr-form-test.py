#!/usr/bin/env python3
"""Runs the PR form check in .github/workflows/pr-form.yml against fixture events.

`just pr-form-test` runs it. It takes the script from the workflow's heredoc,
so the test reads the same bytes that GitHub runs. Each case is a pull request
event and the expected result. The last checks read CONTRIBUTING.md and the
pull request template for the rules the check relies on.
"""

import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WORKFLOW = (ROOT / ".github/workflows/pr-form.yml").read_text(encoding="utf-8")
TEMPLATE = (ROOT / ".github/PULL_REQUEST_TEMPLATE.md").read_text(encoding="utf-8")
GUIDE = (ROOT / "CONTRIBUTING.md").read_text(encoding="utf-8")

block = re.search(r"python3 - <<'PY'\n(.*?)\n[ \t]*PY\n", WORKFLOW, re.S)
if not block:
    sys.exit("pr-form-test: no heredoc script in the workflow")
SCRIPT = "\n".join(line[10:] if line.startswith(" " * 10) else line.strip() for line in block.group(1).split("\n"))

NEW = "2026-12-06T00:00:00Z"
OLD = "2026-12-04T12:00:00Z"
GOOD = "Linear: fixes GRE-12\n\n## What changed\n\nFixes the label.\n\n## How tested\n\njust check\n"


def case(name, expect, branch, body, title="fix: label", author="volunteer", created=NEW):
    return (name, expect, {"head": {"ref": branch}, "user": {"login": author}, "title": title, "body": body, "created_at": created})


CASES = [
    case("good form", True, "feat/gre-12-label", GOOD),
    case("template left as it is", False, "feat/gre-12-label", TEMPLATE),
    case("null body", False, "feat/gre-12-label", None),
    case("CRLF body", True, "feat/gre-12-label", GOOD.replace("\n", "\r\n")),
    case("151 words", False, "feat/gre-12-label", "Linear: fixes GRE-12\n\n## What changed\n\n" + "w " * 151 + "\n"),
    case("150 words", True, "feat/gre-12-label", "Linear: fixes GRE-12\n\n## What changed\n\n" + "w " * 150 + "\n"),
    case("two ids on one line", False, "feat/gre-12-label", GOOD.replace("GRE-12", "GRE-12, GRE-13")),
    case("two Linear lines", False, "feat/gre-12-label", GOOD + "\nLinear: part of GRE-13\n"),
    case("branch id does not match", False, "feat/gre-13-label", GOOD),
    case("branch id is a prefix of another", False, "feat/gre-123-label", GOOD),
    # Blocker 2: GRE-NEW counts only on the Linear line, the title and the branch.
    case("body prose names GRE-NEW", True, "feat/gre-12-label", GOOD + "\nThe check refuses GRE-NEW on the Linear line.\n"),
    case("GRE-NEW in an HTML comment", True, "feat/gre-12-label", GOOD + "\n<!-- not GRE-NEW -->\n"),
    case("GRE-NEW on the Linear line", False, "feat/gre-12-label", GOOD.replace("fixes GRE-12", "fixes GRE-NEW")),
    case("GRE-NEW in the title", False, "feat/gre-12-label", GOOD, title="fix: label GRE-NEW"),
    case("GRE-NEW in the branch", False, "feat/gre-new-label", "Linear: none, chore\n\n## What changed\n\nx\n"),
    # Should fix 4: no TIN id in new work.
    case("TIN id on a new pull request", False, "feat/tin-9043-intake", "Linear: fixes TIN-9043\n\n## What changed\n\nx\n"),
    # Should fix 5: pull requests opened before the cutoff are exempt.
    case("bare TIN line opened before the cutoff", True, "test/tin-8015-x", "Linear: TIN-8015\n\nNo section.\n", created=OLD),
    case("no Linear line opened before the cutoff", True, "codex/tin-1-x", "Summary only.\n", created=OLD),
    case("bare GRE line is part of", True, "feat/gre-12-label", GOOD.replace("fixes ", "")),
    # Should fix 6: Linear: none and a reason.
    case("none with a reason", True, "docs/fix-typo", "Linear: none, typo fix\n\n## What changed\n\nTypo.\n"),
    case("none with no reason", False, "docs/fix-typo", "Linear: none\n\n## What changed\n\nTypo.\n"),
    # Should fix 8: small form slips pass.
    case("capital Fixes", True, "feat/gre-12-label", GOOD.replace("fixes", "Fixes")),
    case("closes", True, "feat/gre-12-label", GOOD.replace("fixes", "closes")),
    case("resolves", True, "feat/gre-12-label", GOOD.replace("fixes", "resolves")),
    case("lower-case linear", True, "feat/gre-12-label", GOOD.replace("Linear:", "linear:")),
    case("trailing period", True, "feat/gre-12-label", GOOD.replace("GRE-12\n", "GRE-12.\n", 1)),
    case("Linear URL", True, "feat/gre-12-label", GOOD.replace("GRE-12", "https://linear.app/great-falls-tool-bus/issue/GRE-12/record-a-tool", 1)),
    case("URL from another workspace", False, "feat/gre-12-label", GOOD.replace("GRE-12", "https://linear.app/other/issue/GRE-12", 1)),
    case("### What changed", True, "feat/gre-12-label", GOOD.replace("## What", "### What")),
    case("**What changed**", True, "feat/gre-12-label", GOOD.replace("## What changed", "**What changed**")),
    case("## What changed:", True, "feat/gre-12-label", GOOD.replace("What changed", "What changed:")),
    case("bold heading ends the section", False, "feat/gre-12-label", "Linear: fixes GRE-12\n\n**What changed**\n\n" + "w " * 151 + "\n"),
    case("bold label after the section", True, "feat/gre-12-label", "Linear: fixes GRE-12\n\n## What changed\n\nx\n\n**Test log**\n\n" + "line " * 200),
    # Should fix 9: every commit type and dots in the slug.
    case("test type", True, "test/gre-12-label", GOOD),
    case("perf type", True, "perf/gre-12-label", GOOD),
    case("refactor type", True, "refactor/gre-12-label", GOOD),
    case("dotted slug", True, "chore/gre-12-bump-5.0.1", GOOD),
    case("unknown type", False, "wip/gre-12-label", GOOD),
    case("upper-case branch", False, "feat/GRE-12-label", GOOD),
    # Nit 10: a Linear line in a code fence does not count.
    case("Linear line in a code fence", True, "feat/gre-12-label", GOOD + "\n```\nLinear: fixes GRE-1\n```\n"),
    case("Linear line in a tilde fence", True, "feat/gre-12-label", GOOD + "\n~~~text\nLinear: fixes GRE-1\n~~~\n"),
    # Nit 11: the exemption follows the author, not the branch.
    case("dependabot author", True, "dependabot/npm_and_yarn/x", "Bumps x", author="dependabot[bot]"),
    case("dependabot branch, person author", False, "dependabot/anything", "no form"),
    # Nit 12: a GRE branch needs its id on the Linear line.
    case("none on a GRE branch", False, "docs/gre-12-typo", "Linear: none, typo\n\n## What changed\n\nTypo.\n"),
    case("none on a branch that only starts with gre", True, "docs/green-paint", "Linear: none, typo\n\n## What changed\n\nTypo.\n"),
]


def run(pr, work):
    event = Path(work, "event.json")
    event.write_text(json.dumps({"pull_request": pr}), encoding="utf-8")
    env = {"PATH": os.environ.get("PATH", ""), "GITHUB_EVENT_PATH": str(event)}
    return subprocess.run([sys.executable, "-I", "-c", SCRIPT], env=env, capture_output=True, text=True)


failed = 0
with tempfile.TemporaryDirectory() as work:
    for name, expect, pr in CASES:
        result = run(pr, work)
        if result.returncode not in (0, 1) or (result.returncode == 0) != expect:
            failed += 1
            print(f"FAIL {name}: expected {'pass' if expect else 'refuse'}")
            print("  " + (result.stdout + result.stderr).strip().replace("\n", "\n  "))

docs = [
    # Blocker 1: the guide names the squash message as a maintainer's act.
    ("guide names the squash message", "with the PR title and description as the commit message" in GUIDE),
    ("guide makes no repository setting claim", "Every repository lands PRs by squash" not in GUIDE),
    # Should fix 6: a form that works before any GRE issue exists.
    ("guide says Linear: none until GRE issues exist", "Until `GRE` issues exist, write `Linear: none` and a reason." in GUIDE),
    # Should fix 7: the guide lists where the check runs.
    ("guide lists the repositories that run the check", "`.github`, `cad`, `LA-Mesh` and `meta-public`" in GUIDE),
    ("template opens with the Linear line", TEMPLATE.startswith("Linear: ")),
]
for name, ok in docs:
    if not ok:
        failed += 1
        print(f"FAIL {name}")

total = len(CASES) + len(docs)
print(f"pr-form-test: {total - failed} of {total} passed")
sys.exit(1 if failed else 0)
