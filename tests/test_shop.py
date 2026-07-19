"""Tests for the cosmetic shop listing + buy orchestration (p4-s3).

No-score design (AC-SH-1, AC-SH-2): the shop lists ONLY currently-affordable
items and NEVER prints the points balance -- no grind, no "N more to go",
no progress bar toward an item.
"""

from __future__ import annotations

import os
import tempfile
import unittest

from lararium import cosmetics, default_state, events as E
from lararium.action import do, shop_listing
from lararium.storage import load, save
from lararium.transition import transition


class ShopListing(unittest.TestCase):
    def test_lists_only_affordable(self):
        """AC-SH-1: only items whose cost <= P appear as available."""
        cheapest_cost = min(item["cost"] for item in cosmetics.CATALOG.values())
        state = default_state() | {"points": cheapest_cost}
        listing = shop_listing(state)
        for item_id, item in cosmetics.CATALOG.items():
            if item["cost"] <= cheapest_cost:
                self.assertIn(item_id.replace("_", " "), listing)
            else:
                self.assertNotIn(item_id, listing)

    def test_no_balance_shown(self):
        """AC-SH-2: the output contains no numeric points balance."""
        state = default_state() | {"points": 12345}
        listing = shop_listing(state)
        self.assertNotIn("12345", listing)
        # Stronger: no price, no balance, no number of any kind leaks through.
        self.assertFalse(any(ch.isdigit() for ch in listing))

    def test_owned_items_are_not_relisted(self):
        rich_owner_item = next(iter(cosmetics.CATALOG))
        state = default_state() | {
            "points": 999,
            "cosmetics": [rich_owner_item],
        }
        listing = shop_listing(state)
        self.assertNotIn(rich_owner_item.replace("_", " "), listing)

    def test_nothing_affordable_reads_as_a_gentle_future_surprise(self):
        state = default_state() | {"points": 0}
        listing = shop_listing(state)
        self.assertNotIn("locked", listing.lower())
        self.assertNotIn("behind", listing.lower())
        self.assertFalse(any(ch.isdigit() for ch in listing))


class Buy(unittest.TestCase):
    def setUp(self):
        self._dir = tempfile.TemporaryDirectory()
        self._prev = os.environ.get("LARARIUM_STATE")
        os.environ["LARARIUM_STATE"] = os.path.join(self._dir.name, "state.json")
        self.item, self.entry = next(iter(cosmetics.CATALOG.items()))

    def tearDown(self):
        if self._prev is None:
            os.environ.pop("LARARIUM_STATE", None)
        else:
            os.environ["LARARIUM_STATE"] = self._prev
        self._dir.cleanup()

    def test_unaffordable_buy_grants_nothing(self):
        """AC-SH-4: points below cost -> cosmetics does not contain item."""
        do("buy", self.item)  # fresh pet starts at 0 points -- unaffordable
        state = load()
        self.assertNotIn(self.item, state["cosmetics"])
        self.assertEqual(state["points"], 0)

    def test_affordable_buy_grants_and_equips(self):
        """Spec: "/buy <item> applies BUY then EQUIP" -- a freshly bought
        cosmetic shows immediately, matching Story 2's penalty-free reveal."""
        state = default_state()
        for _ in range(20):
            state = transition(state, {"type": E.WIN})  # seed enough points
        save(state)

        do("buy", self.item)
        after = load()
        self.assertIn(self.item, after["cosmetics"])
        self.assertEqual(after["equipped"], self.item)

    def test_buying_never_touches_bond_or_stage(self):
        state = default_state()
        for _ in range(20):
            state = transition(state, {"type": E.WIN})
        save(state)
        before = load()

        do("buy", self.item)
        after = load()
        self.assertEqual(after["bond"], before["bond"])
        self.assertEqual(after["stage"], before["stage"])
        self.assertEqual(after["milestones"], before["milestones"])
        self.assertEqual(after["sessions"], before["sessions"])


if __name__ == "__main__":
    unittest.main()
