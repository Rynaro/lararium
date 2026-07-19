"""The decorative cosmetic catalog for the shop (Phase 4 / s3).

Data only -- no cosmetic here has ANY effect beyond its glyph showing next to
the pet when equipped (``render.py``). Costs are denominated in the same
silently-accruing ``points`` currency feed/play/win already grant
(``transition.py``); the shop itself never prints a price or a balance --
that discipline lives in ``action.py``'s ``shop_listing``.

Shape::

    CATALOG = {
        "<item_id>": {"glyph": "<emoji>", "cost": <int>, "blurb": "<str>"},
        ...
    }

Costs are intentionally small and reachable from a handful of feed/play/win
moments (1-3 points each) -- a gentle, quick invitation, never a grind.
"""

from __future__ import annotations

CATALOG = {
    "tiny_hat": {
        "glyph": "🎩",
        "cost": 3,
        "blurb": "a tiny top hat, just for fun",
    },
    "bandana": {
        "glyph": "🧣",
        "cost": 3,
        "blurb": "a cozy little bandana",
    },
    "bow": {
        "glyph": "🎀",
        "cost": 5,
        "blurb": "a bright bow",
    },
    "monocle": {
        "glyph": "🧐",
        "cost": 8,
        "blurb": "a distinguished monocle",
    },
}


def glyph_for(item) -> str:
    """The decorative glyph for a known catalog item id, or ``""`` otherwise.

    Never raises: an unknown or malformed ``item`` degrades to no glyph at
    all rather than breaking a caller (same discipline as the rest of
    Lararium's presentation layer).
    """
    entry = CATALOG.get(item) if isinstance(item, str) else None
    return entry["glyph"] if entry else ""
