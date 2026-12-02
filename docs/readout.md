# Memo: where the store loses buyers, and what to do next

**To:** Senior product leader  **Data:** GA4 sample, 1 Dec 2020 to 25 Jan 2021 (229,292 sessions, $213,685 revenue)

## Problem
Only 0.98% of sessions (CI 0.94 to 1.02%) complete the full journey from landing to purchase. We need to know which step to fix first and what it is worth.

## Findings
1. **Product page to cart is the largest opportunity.** 26.3% of sessions that view an item add one to the cart (CI 25.9 to 26.8%), against 33.3% in the best week. Closing half that gap would be worth up to 178 orders a month. Cart to checkout is next, at 139.
2. **Returning visitors convert almost five times better than new ones** (2.40% vs 0.51%), but only 7.8% of new visitors return within 7 days.
3. **1.6% of users generate 99.9% of revenue.** A further 18% browse seriously but almost never buy.
4. **Tracking was broken for part of the period.** `add_to_cart` was mostly missing until late November, and revenue from 26 January. Full-period funnels are misleading.

## Recommendation
- Test a product-page change that shows shipping cost and returns beside the add-to-cart button. The data shows where people stop, not why, so this is a hypothesis.
- Add daily alerts on event counts and missing transaction IDs before relying on any dashboard.

## Expected impact
| | Low | Base | High |
|---|---:|---:|---:|
| Extra orders per month | 14 | 89 | 178 |
| Extra revenue per month | $869 | $5,863 | $11,725 |

Low uses January volume and assumes the extra cart users convert at a quarter of today's rate. High assumes they convert as well as today's. The benchmark week is a holiday peak, so plan on low to base. Build cost is not included.

## Next experiment
- **Change:** shipping cost and returns beside add-to-cart. **Unit:** item viewers, split 50/50.
- **Primary metric:** users who add to cart, baseline 20.1% (January). **Guardrails:** AOV and revenue per user, no drop over 5%.
- **Size:** 6,488 users per arm to detect a 10% relative lift. At January traffic (about 4,287 new-to-test viewers a week) that is roughly 3 weeks.
- **Stop rule:** run the full sample, and check for sample ratio mismatch before reading results.

Our test toolkit was validated on a *simulated* checkout experiment: it recovered an injected +3.0 point lift as +2.96 on average over 2,000 runs. That is evidence the method works, not evidence that any checkout change does.
