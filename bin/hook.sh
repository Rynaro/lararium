#!/usr/bin/env sh
# Lararium hook glue: feed a hook event (JSON on stdin) to the pet engine.
# ALWAYS exits 0 and prints nothing, so it can never block or delay the user.
set -u

script_dir="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"

PYTHONPATH="$script_dir/../src" python3 -m lararium.hook >/dev/null 2>&1 || true
exit 0
