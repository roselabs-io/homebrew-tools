"""The script of `formula-update.yml`, run on a local `origin` with `gh` and `curl` stubbed on `PATH`.

Each formula is one case, named after what the `gh` stub does for its branch.
The `gh` stub applies the `--jq` program of `gh pr list` with `jq`, which must be on `PATH`.
"""

import os
import subprocess
import tempfile
import textwrap
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PLATFORMS = ("darwin-arm64", "darwin-amd64", "linux-arm64", "linux-amd64")

GH = """#!/bin/sh
echo "$*" >> "$GH_LOG"
json=
case "$*" in
  api*) echo v1.1.0 ;;
  "pr create"*formula/create-*|"workflow run"*formula/start-*|"pr merge"*formula/merge-*) exit 1 ;;
  "pr list"*formula/unreadable-*) exit 1 ;;
  "pr list"*formula/absent-*) json='[]' ;;
  "pr list"*formula/manual-*) json='[{"state":"OPEN","autoMergeRequest":null}]' ;;
  "pr list"*formula/open-*) json='[{"state":"OPEN","autoMergeRequest":{}}]' ;;
  "pr list"*formula/merged-*) json='[{"state":"MERGED","autoMergeRequest":null}]' ;;
  "pr list"*formula/closed-*) json='[{"state":"CLOSED","autoMergeRequest":null}]' ;;
esac
if [ -n "$json" ]; then
  while [ "$1" != --jq ]; do shift; done
  echo "$json" | jq -r "$2"
fi
"""
CURL = """#!/bin/sh
for url; do :; done
tool=$(echo "$url" | cut -d/ -f5)
for platform in darwin-arm64 darwin-amd64 linux-arm64 linux-amd64; do
  printf '%064d  %s-v1.1.0-%s.tar.gz\\n' 1 "$tool" "$platform"
done
"""


def step_script() -> str:
    workflow = (ROOT / ".github/workflows/formula-update.yml").read_text()
    return textwrap.dedent(workflow.split("        run: |\n", 1)[1])


class FormulaWorkflowTest(unittest.TestCase):
    def run_step(self, tools: tuple[str, ...], existing_branches: bool) -> tuple[int, str, str]:
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory)
            checkout = base / "checkout"
            for folder in (base / "bin", checkout / "Formula", checkout / "tools"):
                folder.mkdir(parents=True)
            for name, text in (("gh", GH), ("curl", CURL)):
                (base / "bin" / name).write_text(text)
                (base / "bin" / name).chmod(0o755)
            (checkout / "tools/formula_update.py").write_text((ROOT / "tools/formula_update.py").read_text())
            for tool in tools:
                (checkout / f"Formula/{tool}.rb").write_text(
                    "".join(
                        f'url "https://example.com/{tool}-v1.0.0-{platform}.tar.gz"\nsha256 "{"0" * 64}"\n'
                        for platform in PLATFORMS
                    )
                )
            env = {
                "PATH": f"{base / 'bin'}{os.pathsep}{os.environ['PATH']}",
                "HOME": directory,
                "GIT_CONFIG_NOSYSTEM": "1",
                "GH_LOG": str(base / "gh.log"),
                "ONLY": "",
            }
            branches = [f"main:refs/heads/formula/{tool}-v1.1.0" for tool in tools] if existing_branches else []
            for arguments in (
                ["init", "--quiet", "--initial-branch=main"],
                ["add", "."],
                ["-c", "user.name=t", "-c", "user.email=t@example.com", "commit", "--quiet", "-m", "base"],
                ["init", "--quiet", "--bare", "../origin.git"],
                ["remote", "add", "origin", "../origin.git"],
                ["push", "--quiet", "origin", "main", *branches],
            ):
                # git is found on PATH, and the arguments are the literal lists above.
                subprocess.run(["git", *arguments], cwd=checkout, env=env, check=True, capture_output=True)  # noqa: S603, S607
            command = ["bash", "-c", step_script()]
            # bash is found on PATH and runs the script of this repository's workflow.
            result = subprocess.run(command, cwd=checkout, env=env, capture_output=True, text=True)  # noqa: S603
            return result.returncode, result.stdout.splitlines()[-1], (base / "gh.log").read_text()

    def test_a_publish_failure_fails_the_run_after_the_remaining_formulae(self) -> None:
        status, summary, calls = self.run_step(("create", "merge", "start", "works"), existing_branches=False)
        self.assertEqual((status, summary), (1, "::error::not updated: create merge start"))
        self.assertIn("pr merge formula/works-v1.1.0 --auto --squash", calls)

    def test_an_existing_branch_fails_the_run_unless_its_pull_request_needs_nothing(self) -> None:
        tools = ("absent", "closed", "manual", "merged", "open", "unreadable")
        status, summary, calls = self.run_step(tools, existing_branches=True)
        self.assertEqual((status, summary), (1, "::error::not updated: absent manual unreadable"))
        self.assertNotIn("pr create", calls)


if __name__ == "__main__":
    unittest.main()
