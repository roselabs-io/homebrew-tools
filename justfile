# The command-contract recipes of this tap. The repository holds formulae and workflows and starts no local
# stack, so it defines no `up`, `down` or `logs`.
#
# `brew style` and `brew audit` read the formulae through a tap and refuse one they do not trust, and an
# installed tap is another copy of this repository: both are steps of the `gate` job of
# `.github/workflows/ci.yml`, whose setup links this checkout as `roselabs-io/tools`. Every recipe here runs
# on a plain checkout; the two that need that link report the command CI runs and change nothing.

# Switch to main and fast-forward it from origin, refusing a dirty tree or a diverged main.
ff:
    #!/usr/bin/env sh
    set -eu
    if [ -n "$(git status --porcelain)" ]; then echo "ff: the working tree has changes" >&2; exit 1; fi
    git switch main
    git fetch origin main
    git merge --ff-only origin/main

# Ruby syntax check of every formula (`ruby -c` over each `Formula/*.rb`), then the tests of `tools/`. Offline.
test:
    sh -c 'for f in Formula/*.rb; do ruby -c "$f" > /dev/null || exit 1; done'
    python3 -B -m unittest discover -s tools/tests/integration

# The deterministic gate: the checks that run on a plain checkout of the repository.
gate: test

# Report the audit CI runs, which reads the formulae through that job's tap link.
audit:
    @echo "audit: brew audit --strict --tap roselabs-io/tools runs under the tap link of the gate job in ci.yml"

# Report where the style corrections come from: this repository holds no autofix of its own.
fix:
    @echo "fix: no autofix in this repository; brew style --fix runs under the tap link of the gate job in ci.yml"