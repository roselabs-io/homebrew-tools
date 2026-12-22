# roselabs-io/homebrew-tools

Homebrew tap for Roselabs tools.

## Install

```sh
brew tap roselabs-io/tools
brew trust roselabs-io/tools   # recent Homebrew refuses third-party taps otherwise
brew install sshca       # SSH certificate authority and management CLI
brew install bastionhub  # SSH bastion and reverse-tunnel manager
brew install sshboard    # Web interface over sshca and bastionhub
```

`bastionhub` declares `sshca` as a required dependency. `sshboard` declares both
as recommended: it installs without them, but each view requires the
corresponding binary on `PATH`.

## Supported platforms

| | macOS | Linux (Linuxbrew) |
|---|---|---|
| amd64 | ✓ | ✓ |
| arm64 | ✓ | ✓ |

This tap ships no Windows binaries. On Windows, build from source or download
from each tool's GitHub Releases page.

## Tools

| Formula | Repo | Description |
|---|---|---|
| `sshca` | [roselabs-io/sshca](https://github.com/roselabs-io/sshca) | SSH certificate authority and management CLI. Wraps `ssh-keygen`; adds an issuance log, KRL revocation and renewal. |
| `bastionhub` | [roselabs-io/bastionhub](https://github.com/roselabs-io/bastionhub) | SSH bastion and reverse-tunnel manager. Delegates certificate operations to `sshca`. |
| `sshboard` | [roselabs-io/sshboard](https://github.com/roselabs-io/sshboard) | Web interface over the other two. Reads sshca's issuance log and bastionhub's `endpoints.yaml`, and runs both binaries for actions. |

## Updating formulae

### Scheduled

The formula update workflow runs daily and on manual dispatch (`gh workflow run formula-update.yml`, optionally with the input `tool`). For each formula of `Formula/` it:

1. reads the latest published release of `roselabs-io/<tool>` (`gh api repos/roselabs-io/<tool>/releases/latest`; drafts and prereleases are not returned)
2. runs `tools/formula_update.py <tool> <tag>`, which downloads `https://github.com/roselabs-io/<tool>/releases/download/<tag>/checksums.txt` and rewrites the four `url` lines and the four `sha256` lines of `Formula/<tool>.rb`; Homebrew reads the version from the `url`
3. commits on the branch `formula/<tool>-<tag>`, opens a pull request into `main`, starts the CI workflow on the branch and enables squash auto-merge

| Condition | Result |
|---|---|
| the latest release tag is not `v<X.Y.Z>` | the tool is skipped |
| the latest release cannot be read, or `checksums.txt` lacks one of the four `.tar.gz` archives or does not exist | the formula is not written; the job continues with the next formula and fails at the end, naming each formula it did not update |
| the formula is already at the tag | no pull request |
| committing, pushing, opening the pull request, starting the CI workflow or enabling auto-merge fails | the steps after it are not run for that formula; the job continues with the next formula and fails at the end, naming the formula |
| the branch `formula/<tool>-<tag>` exists, and its pull request is merged, closed, or open with auto-merge | the tool is skipped |
| the branch exists, and it has no pull request, its pull request is open without auto-merge, or the pull request cannot be read | nothing is published; the job continues with the next formula and fails at the end, naming the formula |

After a failed publish, delete the branch `formula/<tool>-<tag>` for the next run to publish it again, or finish its pull request by hand: open it if it is missing, check that CI ran on the branch, and merge it or enable auto-merge.

The workflow uses the job's `github.token` only. A pull request opened with that token does not start workflows, so the job starts the CI workflow on the branch with `workflow_dispatch`; its `Deterministic gate` check is reported on the branch head, which is what the pull request's required check reads. GitHub merges the pull request into `main` when the required checks pass, and `brew update` then serves the new formula. The repository needs these settings:

| Setting | Value |
|---|---|
| Allow auto-merge | on |
| Allow GitHub Actions to create and approve pull requests | on |
| Branch protection rule or ruleset on `main` | requires the status check `Deterministic gate` |

Without the required check, a pull request has no check to wait for, and auto-merge does not wait for the CI run.

### By hand

1. Run `python3 tools/formula_update.py <tool> v<X.Y.Z>`, or fetch the release's `checksums.txt` and update the four `url` lines and the four `sha256` lines of `Formula/<tool>.rb`
2. Run `just gate` (`ruby -c` over each `Formula/*.rb`, then the tests of `tools/formula_update.py` and of the formula update workflow's script, which need `jq` on `PATH`), then open a pull request. The `Deterministic gate` job of CI runs the same checks, then `brew style` and `brew audit --strict`; that job links the checkout as the `roselabs-io/tools` tap. `just audit` and `just fix` print those commands

## Contributing

Pull requests are not accepted. Bug reports are welcome as issues. See [CONTRIBUTING.md](CONTRIBUTING.md).
