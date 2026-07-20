"""Apply an optional-joy action to the pet and print a warm confirmation.

Usage:  python3 -m lararium.action {feed|play|pet|shop|buy|mute|unmute|scene} [arg]

``feed``/``play``/``pet`` act on the pet's *state* (all penalty-free: ``feed``
and ``play`` are small delights that cheer the pet and silently add a few
cosmetic points; ``pet`` is a read-only check-in). ``mute``/``unmute`` are
different in kind -- they flip a *preference* (``config.json``, not
``state.json``); the pet itself is untouched either way (AC-S2-7).

``shop`` (AC-SH-1/AC-SH-2) prints only the cosmetics the pet can *currently*
afford, and NEVER a points balance or a price -- an affordable item reads as
an invitation, never a number to save toward. ``buy <item>`` (AC-SH-3/AC-SH-4)
reuses the existing ``SPEND`` event (silently deducts + grants, no-op when
unaffordable or already owned) and, per the frozen spec, then applies
``EQUIP`` so a freshly-bought cosmetic shows immediately (AC-SH-5).

``scene`` (v1.7 Ritual, AC-S3-8/AC-S3-9) is a pure, read-only pull -- exactly
like ``pet``/``shop``: it renders the standing transition-scene vignette (or a
warm no-scene line) and NEVER saves; the scene marker itself is only ever set
by `transition` at the existing session-boundary seams.
"""

from __future__ import annotations

import sys

from . import config as C
from . import cosmetics as SHOP
from . import events as E
from .render import checkin, creature_for
from .render import scene as render_scene
from .storage import load, save
from .transition import transition

_EVENT = {"feed": E.FEED, "play": E.PLAY}
_MSG = {
    "feed": "{c} {name} nibbles happily — thanks for the snack.",
    "play": "{c} {name} does a little hop. that was fun!",
}
_MUTE_MSG = {
    "mute": "🤫 Lararium muted — the pet line stays empty until you /unmute. No penalty, nothing lost.",
    "unmute": "🥚 Lararium unmuted — welcome back, whenever you like.",
}

_SHOP_HEADER = "🛍  a little something for Lar, whenever you like:"
_SHOP_EMPTY = "🛍  nothing to offer just yet — check back after a bit more time together."


def shop_listing(state) -> str:
    """Pure: the affordable-only cosmetic listing (AC-SH-1, AC-SH-2).

    Lists ONLY items the pet can afford right now, in warm invitation phrasing
    -- never a price, never the points balance, never a "N more to go". Items
    already owned are not re-offered. Not-yet-affordable items are simply
    absent, never shown as locked or behind.
    """
    state = state if isinstance(state, dict) else {}
    points = state.get("points", 0) or 0
    owned = state.get("cosmetics") or []
    offers = [
        f"   {item['glyph']} {item_id.replace('_', ' ')} — {item['blurb']}"
        for item_id, item in SHOP.CATALOG.items()
        if item_id not in owned and item["cost"] <= points
    ]
    if not offers:
        return _SHOP_EMPTY
    return "\n".join([_SHOP_HEADER, *offers])


def _buy(state: dict, item: str) -> dict:
    """Pure: reuse SPEND for the purchase, then EQUIP it once owned (spec:
    "/buy <item> applies BUY then EQUIP"). Unknown items are a no-op; an
    unaffordable or already-owned item is SPEND's own no-op guard, so nothing
    is ever charged twice or granted for a phantom good."""
    entry = SHOP.CATALOG.get(item)
    if entry is None:
        return state
    bought = transition(state, {"type": E.SPEND, "item": item, "amount": entry["cost"]})
    if item in bought.get("cosmetics", []):
        return transition(bought, {"type": E.EQUIP, "item": item})
    return bought


def _buy_message(item: str, before: dict, after: dict) -> str:
    entry = SHOP.CATALOG.get(item)
    name = after.get("name", "Lar")
    c = creature_for(after)
    if entry is None:
        return f"{c} hmm, nothing quite like that in the shop yet — try /shop to see what's on offer."
    owned_before = item in before.get("cosmetics", [])
    owned_after = item in after.get("cosmetics", [])
    if owned_after and not owned_before:
        return f"{c} {name} is delighted with a new {entry['glyph']} — {entry['blurb']}. No strings attached."
    if owned_before:
        return f"{c} {name} already has that one — /shop shows what's new."
    return f"{c} maybe next time — no rush, no penalty either way."


def do(action: str, arg: str = None) -> str:
    if action in _MUTE_MSG:
        C.set_muted(action == "mute")  # a preference toggle, not a pet event
        return _MUTE_MSG[action]
    if action == "shop":
        return shop_listing(load())
    if action == "buy":
        item = (arg or "").strip()
        before = load()
        after = _buy(before, item)
        save(after)
        return _buy_message(item, before, after)
    if action == "scene":
        return render_scene(load())  # read-only pull (shop pattern) -- never saves
    if action not in _EVENT:
        return checkin(load())  # unknown/"pet" -> a warm read-only check-in
    state = transition(load(), {"type": _EVENT[action]})
    save(state)
    return _MSG[action].format(c=creature_for(state), name=state.get("name", "Lar"))


def main() -> int:
    action = sys.argv[1].strip().lower() if len(sys.argv) > 1 else "pet"
    arg = sys.argv[2].strip() if len(sys.argv) > 2 else None
    try:
        sys.stdout.write(do(action, arg) + "\n")
    except Exception:
        sys.stdout.write("🥚 Lar · keeping you company.\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
