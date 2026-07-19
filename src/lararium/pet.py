"""CLI entrypoint for the /pet check-in. Prints a warm status; never fails loudly."""

from __future__ import annotations

import sys


def main() -> int:
    try:
        from .render import checkin
        from .storage import load

        sys.stdout.write(checkin(load()) + "\n")
    except Exception:
        sys.stdout.write("🥚 Lar · keeping you company.\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
