"""Pure classifier: turn a tool result into a pet event (or nothing).

Kept separate from I/O and from the hook stdin schema so it is fully unit-tested.
The hook entrypoint (``lararium.hook``) extracts ``(tool_name, command, ok)`` from
whatever JSON the harness sends and calls :func:`classify`; everything
schema-specific lives there, everything *decision*-specific lives here.

Philosophy (docs/knowledge-base.md): the pet reacts to *your run*, gently. A
test/build/check passing is a quiet win; the same failing is a reassuring
setback — never blame. Routine reads/edits, and unrelated commands that happen
to fail, are neutral: the pet does not react to them at all.
"""

from __future__ import annotations

import re

from . import events as E

# Commands whose outcome is worth reacting to: test runners, builds, and
# type/lint checks. Matched case-insensitively against the whole command line.
_CHECK = re.compile(
    r"""(?xi)
    \b(
        pytest | py\.test | unittest | tox | nose2? |
        jest | vitest | mocha | ava | jasmine | karma |
        rspec | minitest | bats | cucumber | phpunit |
        go\s+test | cargo\s+(test|build|check) | ctest |
        gradle(w)?\s+\S*test | mvn\s+\S*test | dotnet\s+(test|build) |
        mix\s+test | rebar3\s+\S*test | ctest |
        make(\s+\S+)? | rake | tsc | mypy | pyright | ruff |
        eslint | flake8 | pylint | rubocop | golangci-lint | pre-commit |
        (npm|pnpm|yarn|bun)\s+(run\s+)?(test|build|lint|typecheck|check)
    )\b
    """
)


def is_check_command(command) -> bool:
    """True if ``command`` looks like a test/build/lint/typecheck invocation."""
    return bool(command) and bool(_CHECK.search(str(command)))


def classify(tool_name, command=None, ok: bool = True):
    """Map a tool result to an event type, or ``None`` for "no reaction".

    * a check command that **succeeded** -> ``win`` (a quiet cheer)
    * a check command that **failed**    -> ``setback`` (reassurance)
    * anything else                       -> ``None`` (neutral; pet is unmoved)
    """
    if tool_name == "Bash" and is_check_command(command):
        return E.WIN if ok else E.SETBACK
    return None
