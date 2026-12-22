# Unit economics (28 Sep–22 Nov 2026 IST)

INR, unrounded calculations; only the displayed table is rounded.
Net revenue = 0.22 × (GMV − discounts) + delivery fees (exact cost sheet definition).
Contribution = net revenue − hourly rider cost − packaging − full night store cost.
Refunds reduce net GMV and are separately reported; the supplied net revenue formula does not subtract them. Do not silently change the competition definition.

## By hour band
| hour_band | orders | gmv | discounts | delivery_fees | net_revenue | rider_cost | packaging_cost | store_cost | contribution_margin | margin_per_order |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| day | 144383 | 83,063,651.18 | 1,693,106.82 | 2,165,745.00 | 20,067,264.76 | 5,026,270.00 | 1,010,681.00 | 0.00 | 14,030,313.76 | 97.17 |
| night | 29343 | 13,940,154.26 | 318,078.94 | 339,725.00 | 3,336,581.57 | 1,701,894.00 | 205,401.00 | 2,060,800.00 | -631,513.43 | -21.52 |

## By city and hour band
| city | hour_band | orders | gmv | discounts | delivery_fees | net_revenue | rider_cost | packaging_cost | store_cost | contribution_margin | margin_per_order |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Bengaluru | day | 48679 | 27,962,302.45 | 569,550.80 | 730,185.00 | 6,756,590.36 | 1,694,742.00 | 340,753.00 | 0.00 | 4,721,095.36 | 96.98 |
| Bengaluru | night | 10070 | 4,806,626.25 | 108,174.99 | 118,275.00 | 1,151,934.28 | 584,060.00 | 70,490.00 | 515,200.00 | -17,815.72 | -1.77 |
| Gurugram | day | 25770 | 14,882,048.36 | 306,093.25 | 386,550.00 | 3,593,260.12 | 897,068.00 | 180,390.00 | 0.00 | 2,515,802.12 | 97.63 |
| Gurugram | night | 5239 | 2,469,618.56 | 57,209.25 | 59,625.00 | 590,355.05 | 303,862.00 | 36,673.00 | 515,200.00 | -265,379.95 | -50.65 |
| Hyderabad | day | 25581 | 14,712,791.02 | 301,868.26 | 383,715.00 | 3,554,118.01 | 890,202.00 | 179,067.00 | 0.00 | 2,484,849.01 | 97.14 |
| Hyderabad | night | 5061 | 2,420,228.80 | 56,052.32 | 60,150.00 | 580,268.83 | 293,538.00 | 35,427.00 | 515,200.00 | -263,896.17 | -52.14 |
| Mumbai | day | 44353 | 25,506,509.35 | 515,594.51 | 665,295.00 | 6,163,296.26 | 1,544,258.00 | 310,471.00 | 0.00 | 4,308,567.26 | 97.14 |
| Mumbai | night | 8973 | 4,243,680.65 | 96,642.38 | 101,675.00 | 1,014,023.42 | 520,434.00 | 62,811.00 | 515,200.00 | -84,421.58 | -9.41 |

## Store-night coverage
| city | store_nights | zero_order_nights | fixed_cost |
| --- | --- | --- | --- |
| Bengaluru | 224 | 0 | 515,200.00 |
| Gurugram | 224 | 0 | 515,200.00 |
| Hyderabad | 224 | 0 | 515,200.00 |
| Mumbai | 224 | 0 | 515,200.00 |

Fixed costs come from the complete store-night calendar, including any zero-order night. Per-order allocation is only for order-level exploration; the ledger is authoritative for total contribution.

## Refund-sensitive scenario (not the official Q06 formula)
If the 22% goods margin were also lost on refunded GMV, subtract 0.22 × refunds from total contribution. This is a sensitivity check only, not an accounting claim.
| hour_band | refunds | refund_sensitive_margin_per_order |
| --- | --- | --- |
| day | 1,503,782.75 | 94.88 |
| night | 378,998.28 | -24.36 |
