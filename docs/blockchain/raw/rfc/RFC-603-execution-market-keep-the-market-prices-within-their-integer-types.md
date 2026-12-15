# [RFC] Execution-Market: Keep the market prices within their integer types

**Motivation and proposal:** [PR #603](https://github.com/logos-co/logos-lips/pull/603)

## Change log

| **Revision** | **Description** | **Date** |
| --- | --- | --- |
| v1 | Initial RFC | 2026-12-15 |

## Reviewer Orientation

| # | Priority | Document / Change | What to look for |
| --- | --- | --- | --- |
| 1 | Critical | **Start here** — [Execution Market](#1-execution-market-cap-the-base-fee-and-state-its-widths): base fee cap | a new bound on a consensus value; the reference code's `min` |
| 2 | High | [Eras](#2-eras-bound-the-market-parameters-of-a-record): two record rules | the derivation of each bound; whether a planned era breaks one |

# Discussion

## Why a cap for the base fee and an era rule for the storage price

The storage price rises only in an update whose timeframe has positive usage. A transaction of that timeframe paid the price out of its balance, which is at most $`S_{cap} = 10^{19}`$ LEPTA, and one update multiplies the price by at most $`1 + \alpha`$. So the price never exceeds $`\lceil S_{cap} \cdot (1+\alpha) \rceil`$, and a rule on $`\alpha`$ is enough.

The base fee has no such bound. It rises whenever the smoothed average is above target, and the average stays above target for some blocks after the last paid block. The growth in those blocks depends on $`q`$, $`\phi`$ and $`G_{\max}`$, with no closed form. The table gives the peak base fee when every block is full while the base fees paid stay within $`10^{19}`$ LEPTA, and every block is empty after that, at $`G_{\max} = 3{,}196{,}459`$ and a starting base fee of 7:

| $`q`$ | $`\phi`$ | Peak base fee (LEPTA per gas) | Above $`2^{64}-1`$ |
| --- | --- | --- | --- |
| 9/10 | 1/8 | $`4.8 \cdot 10^{11}`$ | no |
| 9/10 | 7/8 | $`1.3 \cdot 10^{13}`$ | no |
| 99/100 | 1/8 | $`9.0 \cdot 10^{12}`$ | no |
| 999/1000 | 1/8 | $`8.8 \cdot 10^{15}`$ | no |
| 9999/10000 | 1/8 | $`3.0 \cdot 10^{17}`$ | no |
| 9999/10000 | 7/8 | $`4.8 \cdot 10^{19}`$ | yes |

<details>
<summary>Simulation (Python, integer-exact, the base fee update of master without the cap)</summary>

```python
from fractions import Fraction as F

SUPPLY, G_MAX = 10**19, 3_196_459

def peak(q, phi):
    g_t = G_MAX // 2
    b, g_avg, spent, top = 7, 0, 0, 7
    def step(b, g_avg, gas):
        g_avg = ((q.denominator - q.numerator) * gas + q.numerator * g_avg) // q.denominator
        num = b * ((phi.denominator - phi.numerator) * g_t + phi.numerator * g_avg)
        return -(-num // (phi.denominator * g_t)), g_avg
    while spent + G_MAX * b <= SUPPLY:  # full blocks while the payers can pay
        spent += G_MAX * b
        b, g_avg = step(b, g_avg, G_MAX)
        top = max(top, b)
    while g_avg > g_t:                  # empty blocks while the base fee still rises
        b, g_avg = step(b, g_avg, 0)
        top = max(top, b)
    return top

for q, phi in [(F(9, 10), F(1, 8)), (F(9, 10), F(7, 8)), (F(99, 100), F(1, 8)),
               (F(999, 1000), F(1, 8)), (F(9999, 10000), F(1, 8)), (F(9999, 10000), F(7, 8))]:
    print(q, phi, f"{peak(q, phi):.2e}")
```

</details>

A rule on $`q`$ and $`\phi`$ would have to bound this growth for every $`G_{\max}`$. The cap bounds the stored value directly and does not depend on the era.

## Why the cap is the largest `TokenValue`

A cap of $`\lfloor (2^{64}-1)/G_{\max} \rfloor`$ would keep the fee of a full block within a `uint64`, but it changes with the $`G_{\max}`$ of the era, and a lower $`G_{\max}`$ leaves the current base fee above the new cap. [Mantle Transaction Fee](../bedrock-mantle.md#mantle-transaction-fee) already computes every fee product as a checked `uint64` and rejects a transaction whose fee does not fit. So the base fee only needs to fit its own type. At the cap, no transaction that consumes Execution Gas is valid, the blocks carry no Execution Gas, the smoothed average falls below target, and the base fee falls.

## The limit on $`\alpha`$

At $`S_{cap} = 10^{19}`$ LEPTA, the rule allows $`\alpha \le (2^{64}-1-10^{19})/10^{19} \approx 0.8447`$. The current $`\alpha = 1/8`$ is far below it.

## Compatibility

The current era satisfies both era rules, and its base fee cannot reach the cap. No current behaviour changes. A node that truncates or wraps the quotient instead of capping it diverges from this specification only above $`2^{64}-1`$.

# Details

## 1. Execution Market: cap the base fee and state its widths

The integer update caps the rounded quotient at $`2^{64}-1`$, the largest `TokenValue` of [Mantle](../bedrock-mantle.md#arithmetic):

$$
b_\text{exec}[s+1] = \min\left(2^{64}-1,\ \left\lceil b_\text{exec}[s] \cdot \frac{(\phi_d - \phi_n) \cdot G_\text{target} + \phi_n \cdot G_\text{avg}[s]}{\phi_d \cdot G_\text{target}} \right\rceil\right)
$$

```diff
 G_TARGET = G_MAX // 2
+MAX_BASE_FEE = 2**64 - 1  # largest TokenValue
 # ...
 def update_base_fee(base_fee: int, g_avg: int) -> int:
     numerator = base_fee * ((FEE_RATE_DENOMINATOR - FEE_RATE_NUMERATOR) * G_TARGET + FEE_RATE_NUMERATOR * g_avg)
-    return ceil_div(numerator, FEE_RATE_DENOMINATOR * G_TARGET)
+    return min(MAX_BASE_FEE, ceil_div(numerator, FEE_RATE_DENOMINATOR * G_TARGET))
```

The base fee is a `TokenValue` and the smoothed average a `uint64`. Both updates compute their numerators and quotients in `uint128`.

## 2. Eras: bound the market parameters of a record

Two rules join the record rules of [Era Parameters](../bedrock-eras.md#era-parameters):

1. `max_gas_per_block` times the denominator of `fee_adjustment_rate` is at most $`2^{64}`$. The base fee update numerator is below $`2^{64} \cdot \phi_d \cdot G_{\max}`$, as its multiplier is at most $`\phi_d \cdot G_{\max}`$ and the rounding term is below $`\phi_d \cdot G_{\max}`$. The rule therefore keeps it within a `uint128`. The smoothed average numerator is at most $`q_d \cdot G_{\max} < 2^{96}`$, since a `ratio` holds 32-bit parts.
2. $`S_{cap} \cdot (1 + \alpha)`$, with $`\alpha`$ the `max_adjustment_factor` of `storage_market`, is at most $`2^{64}-1`$. This keeps the storage price within a `TokenValue`.

# Implementation

- [ ] Cap the base fee at `u64::MAX` before converting the `u128` quotient in `update_execution_market` (`ledger/src/cryptarchia/mod.rs`), which now truncates
- [ ] Reject an era record that breaks either new rule
- [ ] Add a test that the base fee update holds at `u64::MAX` under full blocks, and a test for each era rule at its boundary
- [ ] Verify the implementation matches this specification

# Affected Specifications

| Specification | Status | Note |
| --- | --- | --- |
| [Execution Market](../execution-market.md) | Modified | 1.5.0: base fee cap, `uint128` updates |
| [Eras](../bedrock-eras.md) | Modified | 1.3.0: two record rules on the market parameters |
