# [RFC] Cryptarchia: Make the lottery follow the slot activation coefficient of each era

**Motivation and proposal:** [PR #608](https://github.com/logos-co/logos-lips/pull/608)

## Change log

| **Revision** | **Description** | **Date** |
| --- | --- | --- |
| v1 | Initial RFC | 2026-12-17 |

## Reviewer Orientation

Read the PR's Motivation first.

| # | Priority | Document / Change | What to look for |
| --- | --- | --- | --- |
| 1 | Critical | **Start here**: [Total Stake Inference](#affected-specifications), [the derived floor](#1-the-floor-derives-from-f) | the bound `-ln(1-f) < f/(1-f)`; the ceiling; which era's `f` the floor reads |
| 2 | High | [Bedrock Eras](#affected-specifications), [the 64-bit bound](#2-the-floor-of-every-era-record-fits-in-64-bits) | a new condition on era records, which the node checks when it loads a schedule |
| 3 | High | [Proof of Leadership](#affected-specifications), [the lottery constants](#3-the-lottery-constants-follow-the-f-of-the-era) | the era whose `f` an epoch's lottery uses; exact integer parts |
| 4 | Low | [Proof of Leadership](#affected-specifications), [the corner case](#4-the-corner-case-states-the-bound-in-terms-of-c) | skim |

# Discussion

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

While the total active stake is below the floor, the estimate stays at the floor. Slots then fill below `f` in proportion to the total active stake over the floor. At `f = 1/30`, with 1-second slots, `k = 2160` and `s = 3⌊k/f⌋` slots, a network that starts with 100 to 200 million LOGOS of active stake gets:

| Total active stake (LOGOS) | Floor `S_cap/50`: block interval, time to depth `k`, blocks expected in `s` slots | Derived floor `S_cap/58` |
| --- | --- | --- |
| 100 million | 59 s, 36 h, 3,267 | 51 s, 31 h, 3,785 |
| 150 million | 40 s, 24 h, 4,881 | 34 s, 21 h, 5,650 |
| 200 million | 30 s, 18 h, 6,480 | 30 s, 18 h, 6,480 |

The rates assume stake spread over many notes, and an estimate equal to the total active stake once that stake is above the floor.

## What the floor still allows

Between `1/c` and `2/c` the threshold falls as the value of a note grows. With the estimate at the floor and `f = 1/30`, a note reaches the peak `1/c` at 5.09 billion LOGOS, 51% of the supply. One note at the peak wins with 0.79 of the probability of the same stake split over small notes. One note of `S_cap` wins with 0.04 of it. This lasts while the estimate sits at the floor and lags the active stake. At `beta = 1/1` the estimate grows by up to a factor `1/f = 30` per epoch, so one epoch can take it from the floor to more than 5 billion LOGOS.

## Alternatives

- `⌈S_cap · f / (1-f)⌉`, `S_cap / 29` at `f = 1/30` (345 million LOGOS), keeps every note at or below the peak `1/c`, so the threshold always grows with the value of a note. At 100 million LOGOS of active stake it fills slots at 0.29 `f`, and expects 1,902 blocks in `s` slots, fewer than `k = 2160`.
- A floor carried as a field of the era record. A new era that raises `f` without raising the field loses the bound, and nothing checks it.

## The 64-bit bound

The estimate is capped at `2^64 - 1`. The floor stays within the cap while `S_cap · f / (2(1-f)) ≤ 2^64 - 1`, that is for `f` below about 0.787. Above that, the cap would win over the floor. The bound is a condition on era records, beside the existing one that keeps `f` below 1.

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

## 2. The floor of every era record fits in 64 bits

[Bedrock Eras](../bedrock-eras.md), after the condition that keeps `slot_activation_coeff` below 1:

```diff
+In every record, `MIN_TOTAL_STAKE_ESTIMATE` of Total Stake Inference is at most $`2^{64}-1`$. Otherwise the cap of $`2^{64}-1`$ on the estimate keeps it below the floor.
```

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
- [ ] When loading a schedule, reject an era record whose floor exceeds `u64::MAX`.
- [ ] Give the unit-test configurations a `max_supply` that fits their stakes, or update the tests that expect an estimate of 1 to expect the floor.
- [ ] Add tests: the floor at `f = 1/30` is `172413793103448276` LEPTA, an observation period with no occupied slot sets the estimate to the floor, and at the floor a note of `max_supply` gets a threshold below `p/2`.
- [ ] Verify the implementation matches this specification.

# Affected Specifications

| Specification | Status | Note |
| --- | --- | --- |
| [Total Stake Inference](../cryptarchia-total-stake-inference.md) | Modified | Revision 1.5.0 |
| [Bedrock Eras](../bedrock-eras.md) | Modified | Revision 1.5.0 |
| [Proof of Leadership](../cryptarchia-proof-of-leadership.md) | Modified | Revision 1.5.0 |
