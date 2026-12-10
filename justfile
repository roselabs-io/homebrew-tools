# The command-contract recipes of this tap. The repository holds formulae and workflows and starts no local
# stack, so it defines no `up`, `down` or `logs`.
#
# `brew style` and `brew audit` read the formulae through a tap and refuse one they do not trust; they are the
# two steps of the `gate` job of `.github/workflows/ci.yml`, whose setup links this checkout as the tap
# `roselabs-io/tools`. Every recipe here runs on a plain checkout of the repository.

# Switch to main and fast-forward it from origin, refusing a dirty tree or a diverged main.
ff:
    #!/usr/bin/env sh
    set -eu
    if [ -n "$(git status --porcelain)" ]; then echo "ff: the working tree has changes" >&2; exit 1; fi
    git switch main
    git fetch origin main
    git merge --ff-only origin/main

# Ruby syntax check of every formula: `ruby -c` over each `Formula/*.rb`. Offline.
test:
    sh -c 'for f in Formula/*.rb; do ruby -c "$f" > /dev/null || exit 1; done'

# The deterministic gate: the checks that run on a plain checkout of the repository.
gate: test