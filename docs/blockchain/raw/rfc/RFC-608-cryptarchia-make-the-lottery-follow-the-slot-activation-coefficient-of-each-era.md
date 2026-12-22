# [RFC] Cryptarchia: Make the lottery follow the slot activation coefficient of each era

**Motivation and proposal:** [PR #608](https://github.com/logos-co/logos-lips/pull/608)

## Change log

| **Revision** | **Description** | **Date** |
| --- | --- | --- |
| v1 | Initial RFC | 2026-12-17 |
| v2 | Discussion states where a floor of `S_cap/50` lets a note wrap as `f` grows, adds the low-participation figures at `f = 1/20`, the region of falling thresholds under `S_cap/50`, and the floor after a halt | 2026-12-17 |
| v3 | Discussion bounds the win probability of any split between the order 2 expansion and `φ_f` below the zero crossing, and shows that the estimate does not settle where the threshold falls | 2026-12-18 |
| v4 | Bedrock Eras bounds `slot_activation_coeff` below `1 - 1/e`, which replaces the 64-bit rule on the floor and implies it; Cryptarchia Protocol links `f` to the bound | 2026-12-18 |
| v5 | Base updated: the Bedrock Eras row becomes 1.6.0 | 2026-12-22 |

## Reviewer Orientation

Read the PR's Motivation first.

| # | Priority | Document / Change | What to look for |
| --- | --- | --- | --- |
| 1 | Critical | **Start here**: [Total Stake Inference](#affected-specifications), [the derived floor](#1-the-floor-derives-from-f) | the bound `-ln(1-f) < f/(1-f)`; the ceiling; which era's `f` the floor reads |
| 2 | High | [Bedrock Eras](#affected-specifications), [the bound on `f`](#2-a-bound-on-f-for-every-era-record) | a stricter condition on era records, which the node checks when it loads a schedule |
| 3 | High | [Proof of Leadership](#affected-specifications), [the lottery constants](#3-the-lottery-constants-follow-the-f-of-the-era) | the era whose `f` an epoch's lottery uses; exact integer parts |
| 4 | Low | [Proof of Leadership](#affected-specifications), [the corner case](#4-the-corner-case-states-the-bound-in-terms-of-c) | skim |

# Discussion

## A fixed floor and a changing `f`

A floor of `S_cap/50` keeps every note at most 50 times the estimate. The zero crossing `2/c` falls as `f` grows, so the smallest note that wraps shrinks:

| `f` | Zero crossing, times the floor | Smallest note that wraps under `S_cap/50` (LOGOS) |
| --- | --- | --- |
| 1/40 | 79.00 | none: 15.8 billion, above the supply |
| 1/30 | 58.99 | none: 11.8 billion, above the supply |
| 1/25 | 48.99 | 9.8 billion, 98% of the supply |
| 1/20 | 38.99 | 7.8 billion, 78% of the supply |
| 1/15 | 28.99 | 5.8 billion, 58% of the supply |
| 1/10 | 18.98 | 3.8 billion, 38% of the supply |

## Level of the floor

A note holding the whole supply `S_cap` stays below the zero crossing at `2/c` if the estimate is at least `S_cap · c / 2`. `c = -ln(1-f)` is irrational, so the floor uses the bound `c < f/(1-f)`, which holds for every `0 < f < 1`. At `f = 1/30` the derived floor is 1.7% above `S_cap · c / 2`: a note of `S_cap` reaches 58 times the floor, against a crossing at 58.99. With the node's integer arithmetic, its threshold is `0.033 · p`, with no wrap. The same check finds no wrap at any `f` tried between 1/100 and 3/4.

The floor rises with `f`:

| `f` | Floor (LOGOS) |
| --- | --- |
| 1/20 | 263 million |
| 1/25 | 208 million |
| 1/30 | 172 million |
| 1/40 | 128 million |

Every floor that rules out the wrap is at least `S_cap · c / 2`, so every such floor grows with `f`.

## Low participation

While the total active stake is below the floor, the estimate stays at the floor. Slots then fill below `f` in proportion to the total active stake over the floor. An observation period with no occupied slot, after a halt, still sets the estimate to the floor in one epoch at `beta = 1/1`.

With 1-second slots, `k = 2160` and `s = 3⌊k/f⌋` slots, a network that starts with 100 to 200 million LOGOS of active stake gets the following block interval, time to depth `k` and blocks expected in `s` slots:

| `f` | Total active stake (LOGOS) | Floor `S_cap/50` (200 million) | Derived floor |
| --- | --- | --- | --- |
| 1/30 | 100 million | 59 s, 36 h, 3,267 | 51 s, 31 h, 3,785 |
| 1/30 | 150 million | 40 s, 24 h, 4,881 | 34 s, 21 h, 5,650 |
| 1/30 | 200 million | 30 s, 18 h, 6,480 | 30 s, 18 h, 6,480 |
| 1/20 | 100 million | 39 s, 24 h, 3,282 | 52 s, 31 h, 2,502 |
| 1/20 | 150 million | 26 s, 16 h, 4,891 | 35 s, 21 h, 3,734 |
| 1/20 | 200 million | 20 s, 12 h, 6,480 | 26 s, 16 h, 4,955 |

The derived floor is 172 million LOGOS at `f = 1/30` and 263 million at `f = 1/20`. At `f = 1/20` it slows a low-stake network more than `S_cap/50`, which at that `f` lets a note above 7.8 billion LOGOS wrap. Below the derived floor, the block interval depends little on `f`: about 51 s at 100 million LOGOS, at both values. The floor and the target rate `f` grow almost in proportion, so their effects cancel. Every case keeps the expected blocks in `s` slots above `k`.

The rates assume stake spread over many notes, and an estimate equal to the total active stake once that stake is above the floor.

## What the floor protects

Write `φ_T(α) = cα - c²α²/2` for the order 2 expansion and `φ_f(α) = 1 - (1-f)^α` for the exact function. Take a stake of relative value `α`, split over notes that all lie below the zero crossing `2/c`. Its probability of at least one win lies between `φ_T(α)` and `φ_f(α)`:

- Each note misses at least as often as under `φ_f`, because `e^(-y) ≤ 1 - y + y²/2` for every `y ≥ 0`. So no split wins more often than the exact lottery.
- `-ln(1 - φ_T(α))` is concave on `[0, 2/c]` and zero at 0. So no split wins less often than one note holding the whole stake.

The two bounds differ by at most `(cα)³/6`. A party, honest or not, never wins more often than under `φ_f`, however it splits its stake. One note is the worst case for its holder. One note of `α = 1/2` at `f = 1/30` wins 8.1·10⁻⁷ less often than under `φ_f`, 0.0048% of its win probability. The integer rounding of `t0` and `t1` keeps the upper bound: with the estimate at `2^64 - 1` and a note of 1 LEPTA, the gap between `φ_f` and `φ_T` is over 10¹³ times the rounding. Past `2/c` the upper bound fails, since a note just past the crossing wins almost every slot. The floor keeps every note below the crossing, and so keeps the bound.

## What the floor still allows

Between `1/c` and `2/c` the threshold falls as the value of a note grows. With the estimate at the floor and `f = 1/30`, a note reaches the peak `1/c` at 5.09 billion LOGOS, 51% of the supply. Under `S_cap/50` it reaches the peak at 5.9 billion LOGOS, 59% of the supply. One note at the peak wins with 0.79 of the probability of the same stake split over small notes. One note of `S_cap` wins with 0.04 of it. This lasts while the estimate sits at the floor and lags the active stake. At `beta = 1/1` the estimate grows by up to a factor `1/f = 30` per epoch, so one epoch can take it from the floor to more than 5 billion LOGOS.

The estimate does not settle where the threshold falls. A note of relative value between `1/c` and `x₂ = (1 + √(1-2f))/c`, 57.99 at `f = 1/30`, wins with probability at least `f` on its own. Slots then fill at least at `f`, so the correction of Total Stake Inference raises the estimate on average. That lowers the relative value of the note until slots fill at `f` below `1/c`. With the estimate at or above the floor, a note passes `x₂` only if it holds more than 99.99% of the supply. The estimate then falls to the floor, where slots still fill at no less than `0.994 f`.

## Alternatives

- `⌈S_cap · f / (1-f)⌉`, `S_cap / 29` at `f = 1/30` (345 million LOGOS), keeps every note at or below the peak `1/c`, so the threshold always grows with the value of a note. At 100 million LOGOS of active stake it fills slots at 0.29 `f`, and expects 1,902 blocks in `s` slots, fewer than `k = 2160`.
- A floor carried as a field of the era record. A new era that raises `f` without raising the field loses the bound, and nothing checks it.

## The bound on `f`

`f < 1 - 1/e` is the same as `c < 1`. The threshold then peaks at `1/c` times the estimate, above the estimate, so while the estimate is accurate no note wins less as its value grows. The bound also keeps `t0` below `p` for any estimate of at least 1 LEPTA, the genesis estimate included, which no floor covers.

The floor alone needs less. It stays under the 64-bit cap on the estimate for `f` up to about 0.787, and at `f = 1 - 1/e` it is 8.6·10¹⁸ LEPTA. No planned `f` lies between the two limits, and the node already refuses an `f` of `1 - 1/e` or more. So Bedrock Eras takes the stricter limit and states the 64-bit fit as its consequence.

## Compatibility

The change sets the estimate whenever the inference would return less than the derived floor, and through it the lottery constants `t0` and `t1` of the next epoch. Every node must apply the same floor. A network running another floor restarts at the release that carries this one.

# Details

## 1. The floor derives from `f`

[Total Stake Inference](../cryptarchia-total-stake-inference.md), Parameters and variables:

```diff
-| `MIN_TOTAL_STAKE_ESTIMATE` | $`S_{cap}/50 = 2 \cdot 10^{17}`$ LEPTA | minimum total stake estimate | The lowest value the total stake estimate takes, a fiftieth of the maximum token supply $`S_{cap}`$ of Block Rewards. |
+| `MIN_TOTAL_STAKE_ESTIMATE` | $`\lceil S_{cap} \cdot f/(2(1-f)) \rceil`$ LEPTA | minimum total stake estimate | The lowest value the total stake estimate takes. $`S_{cap}`$ is the maximum token supply of Block Rewards, and $`f`$ is the `slot_activation_coeff` of the parameter record of the era of the epoch the estimate is for. With $`f = 1/30`$, it is $`\lceil 10^{19}/58 \rceil = 172\,413\,793\,103\,448\,276`$ LEPTA. |
```

The paragraph after the algorithm states the bound the floor gives: the value of a note, at most `S_cap`, is at most `2(1-f)/f` times the estimate, and `-ln(1-f) < f/(1-f)` keeps it below the zero crossing at `2/(-ln(1-f))` times the estimate.

## 2. A bound on `f` for every era record

[Bedrock Eras](../bedrock-eras.md), Era Parameters:

```diff
-In every record, `slot_activation_coeff` is below 1. Otherwise the lottery constants $`t_0`$ and $`t_1`$ of Proof of Leadership take the logarithm of 0.
+In every record, `slot_activation_coeff` is below $`1 - 1/e`$, about 0.632. Otherwise the lottery threshold of Proof of Leadership peaks at or below the total stake estimate, so a note smaller than the estimate can win less as its value grows. The bound also keeps `MIN_TOTAL_STAKE_ESTIMATE` of Total Stake Inference below $`2^{64}-1`$, the cap on the estimate.
```

[Cryptarchia Protocol](../cryptarchia-protocol.md), Constants: the row of `f` links to this bound.

## 3. The lottery constants follow the `f` of the era

[Proof of Leadership](../cryptarchia-proof-of-leadership.md), the derivation of `t0` and `t1`. The lottery of an epoch uses the `f` of its era, the `slot_activation_coeff` of the era's parameter record. The constant parts become formulas in that `f`, with the hex values as their example at `f = 1/30`:

```diff
-| $`t_0\_constant`$ | 0x1a3fb997fd5838f2a1585ee090a95c88129ab25cc4d2e2d28f1a95f81d85465 |
-| $`t_1\_constant`$ | 0x71e790b4199113a9a00298d823c5716ddac764a110a45fe3b770bbb3e8a57 |
-| $`t_0`$ | $`\frac{t_0\_constant}{inferred\_total\_stake}`$ |
+| $`t_0\_constant`$ | $`\lfloor -p\ln(1-f) \rfloor`$, 0x1a3f…5465 at $`f = 1/30`$ |
+| $`t_1\_constant`$ | $`\lfloor p\ln^2(1-f)/2 \rfloor`$, 0x71e7…8a57 at $`f = 1/30`$ |
+| $`t_0`$ | $`\left\lfloor\frac{t_0\_constant}{inferred\_total\_stake}\right\rfloor`$ |
```

The Sage code takes `f` as an argument:

```python
def constant_parts(f_num: int, f_den: int) -> tuple[int, int]:  # new: was F = R(1) / R(30)
    F = R(f_num) / R(f_den)
    t_0_constant = int(-R(FIELD_ORDER) * (R(1) - F).log())
    t_1_constant = int(R(FIELD_ORDER) * (R(1) - F).log() ** 2 / R(2))
    return t_0_constant, t_1_constant
```

The floor brackets on `t0` match the integer division the code already performs.

## 4. The corner case states the bound in terms of `c`

[Proof of Leadership](../cryptarchia-proof-of-leadership.md), Corner Case: Note Value Exceeding Inferred Total Stake. The crossing is `2/c`, without its value at `f = 1/30`, and the floor keeps `α < 2/c` in place of `α ≤ 50`.

## Chores

- Proof of Leadership: the sentence on splitting stake drops "slightly" and "a third order term that is negligible in practice". The floor lets a note reach 58 times the estimate, where the gain is large.

# Implementation

- [ ] In `StakeInference::total_stake_inference` (`ledger/src/cryptarchia/stake.rs`), clamp the estimate from below at `⌈max_supply · f.num / (2(f.den - f.num))⌉`, with `f` the `slot_activation_coeff` of the era of the inferred epoch, the era whose learning rate `StakeInference::after_epoch` already reads, and `max_supply` from `GenesisParameters`.
- [ ] Check that `LotteryConstants::new` (`zk/proofs/pol/src/lottery.rs`) is built from the `slot_activation_coeff` of the era of each epoch, as `config_for_epoch(eras, new_epoch)` does in `ledger/src/cryptarchia/mod.rs`, and that it gives the integer parts of the formulas for an `f` other than 1/30.
- [ ] Carry no floor in the era ruleset: no record field, no change to the era encoding, its test vector or the fork digests.
- [ ] When loading a schedule, refuse an era record whose `slot_activation_coeff` is `1 - 1/e` or more.
- [ ] Give the unit-test configurations a `max_supply` that fits their stakes, or update the tests that expect an estimate of 1 to expect the floor.
- [ ] Add tests: the floor at `f = 1/30` is `172413793103448276` LEPTA, an observation period with no occupied slot sets the estimate to the floor, and at the floor a note of `max_supply` gets a threshold below `p/2`.
- [ ] Verify the implementation matches this specification.

# Affected Specifications

| Specification | Status | Note |
| --- | --- | --- |
| [Total Stake Inference](../cryptarchia-total-stake-inference.md) | Modified | Revision 1.5.0 |
| [Bedrock Eras](../bedrock-eras.md) | Modified | Revision 1.6.0 |
| [Cryptarchia Protocol](../cryptarchia-protocol.md) | Modified | Revision 1.6.1 |
| [Proof of Leadership](../cryptarchia-proof-of-leadership.md) | Modified | Revision 1.5.0 |
