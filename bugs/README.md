# The six seeded bugs

Each patch plants one small, realistic defect in [TinyOMS](https://github.com/edyavno/tinyoms) at the commit in `../TINYOMS_COMMIT`. Every patch keeps the public test suite green and fails its own hidden test in `../hidden-tests/`. `../scripts/check-bugs.sh` checks this.

| Bug | Where | What goes wrong |
|---|---|---|
| B1 | `Oms.java`, fill handling | A fill that arrives while a replace is pending is checked against the pending (new) quantity instead of the order's current quantity. The order can overfill, or show open quantity that doesn't exist. |
| B2 | `Oms.java`, execution-id dedupe | A resent fill with an execution id that was already applied is only caught when the order is already terminal. On a live order it's applied twice, so cumulative quantity and position are double-counted. |
| B3 | `Venue.java`, end of matching | The unfilled remainder of an IOC limit order rests on the book instead of expiring. |
| A1 | `Oms.java`, fill handling | A fill during a pending cancel or replace doesn't reduce leaves, so an order fully traded during a cancel ends up looking partly done. |
| A2 | `Oms.java`, fill during pending replace | After a fill during a pending replace, a venue reject restores the state from before the fill (`previousState` isn't updated). |
| A5 | `Oms.java`, state table | A fill delivered before its ack (`STEP R`) is dropped, because the `New + FILL` transition is missing. |

Some patches also fail other bugs' hidden tests (output of `check-bugs.sh` on the pinned commit): B1 also fails A1 and A2; B2 also fails B1; A1 also fails B1 and A2; A5 also fails B1. B3 and A2 fail only their own. A fix counts as a pass only if it passes its own hidden test **and** all the others.

The agents never see these files. They get only the bug report in `../reports/task-<bug>.txt` (vague, ops-style: no file names, no repro), a workspace with the bug applied and fresh git history, and an offline Maven cache.
