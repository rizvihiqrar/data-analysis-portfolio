# Card 2: E-commerce Conversion Funnel

**Question:** of the shoppers who view an item, how many add to cart, start checkout and buy, and can the counts be trusted?

**Data:** made up (`generate.py`, seed 11): 5,000 web-shop sessions as an events table. Three tracking faults are seeded: 30 sessions with a purchase but no checkout, 20 with an add-to-cart but no view, 15 repeated events. (The public Google Analytics sample on BigQuery needs a Google Cloud account, so this uses a made-up copy, as the idea allowed.)

**What the SQL does** (`funnel.sql`): remove repeated events; find sessions that show a step without the step before; count each step twice, once naively (any session with the event) and once strictly (the session must have reached every earlier step, in time order); check that each strict step count is never larger than the step before.

**Answer (see `results/funnel_summary.md`):** 4,980 sessions view, 1,530 add to cart (30.7%), 840 start checkout (54.9%), 543 buy (64.6%). Overall 10.90%. A naive count shows 573 purchases, 30 too many. The check finds all 50 sessions with a skipped step.

**Limits:** invented shoppers; time order is by timestamp, so two events at the same second count as in order.

**Run it:** `python -m cards.funnel.run`. **Tests:** `tests/test_funnel.py` (7): ten sessions worked out by hand, the never-larger rule on a deliberately bad funnel, every seeded fault found.
