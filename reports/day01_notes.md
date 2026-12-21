# Day 1 learning and audit notes

## Dataset summary
340,249 raw records; 42,000 customers and assignment records; 28 stores (16 night-enabled); 240 riders.

## Cleaning results
| Issue | Raw records affected | Fix / after |
|---|---:|---|
| Duplicates by order ID | 3,702 extra records; 1,133 exactly identical | Canonical city and IST time first; all repeated IDs agree after normalization; keep one row |
| City spellings | 102,359 rows; 13 distinct spellings | Map store_id to master city; 4 canonical cities |
| Mixed UTC and IST | 102,224 UTC; 238,025 IST | Convert UTC to IST; all analysis uses created_at_ist |
| Test rows | 917 | 900 distinct rows removed after deduplication; zero in final output |
| Negative refunds | 10,128 | 10,005 unique refund rows linked to original order_id without -R; no unmatched refunds |
| Cancelled records | 8,793 raw | 8,661 distinct non-test cancellations excluded |
| Missing promo codes | 280,899 raw | Retained as missing (no promo recorded); 259,991 in clean output |
| Missing delivered minutes | 18,921 raw | These are non-delivered records; no missing delivery minutes remain |

Raw 340,249 - 3,702 duplicates - 900 distinct test rows - 8,661 genuine cancellations - 10,005 refund-only rows = 316,981 delivered orders. Categories overlap in raw data, so do not add the raw issue counts. Refunds remain linked in clean output.

## Five walkthrough questions
1. Why deduplicate by order ID, rather than all columns? Some duplicate orders use different city aliases and timestamp representations; they become consistent after normalization.
2. Why convert UTC first? A 20:00 UTC order is 01:30 IST the next day, so it belongs to the local night window.
3. Why not drop negative GMV? It represents refunds. Link each refund to the original delivered order so net GMV is correct.
4. Why leave a blank promo code? A blank code is not a missing order; it means no promo was recorded.
5. Why use an authoritative stores table? It gives a consistent city for each store and avoids guessing aliases.

## Your verification task
Run the cleaner and tests yourself. Pick one duplicate order ID in the original file, compare its two raw rows, convert both to IST, and confirm the clean output contains exactly one row. Record what you observed in this log.

## AI assistance (honest log)
ChatGPT inspected the ZIP, drafted the cleaning code and ran it, checking conflicting duplicate IDs, reference IDs, row-count reconciliation, refund reconciliation and output assertions. The student has not yet independently run or signed off. No AI error is fabricated; document any specific mistake that is actually found during subsequent verification.
