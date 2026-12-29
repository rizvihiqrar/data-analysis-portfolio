# Funnel summary

Made-up events for a web shop, with seeded tracking faults.

- Events: 7,958 before removing repeats, 7,943 after
- Sessions showing a step without the step before it: 50
- Purchases: 573 counted naively, 543 when a session must reach every earlier step
- Overall conversion, view to purchase: 10.90%
- Step counts that break the never-larger rule after counting strictly: 0

| Step | Sessions | From the step before |
|---|---:|---:|
| view_item | 4,980 |  |
| add_to_cart | 1,530 | 30.7% |
| begin_checkout | 840 | 54.9% |
| purchase | 543 | 64.6% |
