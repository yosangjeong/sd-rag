# Items whose gold never entered the candidate pool (2026-12-03)

The rerank rows store their whole candidate pool, so an item whose gold (or `also`) span
overlaps no candidate is a miss of the first stage, which no reranking can fix.
Computed from the stored rows with `evalset.overlaps` (no model calls).

| System (generated + real, 475) | all: hit@1 / hit@10 / MRR | gold in pool | without the others: hit@1 / hit@10 / MRR |
|---|---|---|---|
| served (`wide+rerank+jur`, pool up to 78) | 0.88 / 0.97 / 0.92 | 465 | 0.90 / 1.00 (0.996) / 0.94 |
| agent mode (`agent+pool+rerank+jur`, pool up to 95) | 0.88 / 0.98 / 0.92 | 471 | 0.89 / 0.99 / 0.93 |

Never in the served pool (10): f0056, f0245, f0316, f0324, f0332, f0465, f0475, f0503,
f0570, efl-012. The agent's own searches bring 6 of them in (left: f0056, f0316, f0465,
f0503). Supplement (19): every gold in the served pool.
