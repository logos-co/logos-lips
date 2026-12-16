# [RFC] Cryptarchia: Floor the total stake estimate at a fiftieth of the supply

**Motivation and proposal:** [PR #571](https://github.com/logos-co/logos-lips/pull/571)

## Change log

| **Revision** | **Description** | **Date** |
| --- | --- | --- |
| v1 | Initial RFC | 2026-12-01 |
| v2 | Costs state that the low-participation cost lasts while participation is below the floor, its rates and times to depth `k`, and that below a third of the floor fewer than `k` blocks are expected in `s` slots; the Total Stake Inference says slots fill below `f` under the floor. Implementation sets the floor as a share of `max_supply` in the era ruleset and lists the node tests it breaks. Large notes fall below their stake from `α = 20` on, in the Proof of Leadership and in Costs. Scenario drops its sentence that repeated the first cause | 2026-12-01 |
| v3 | `S_cap / 50` is the chosen level: the author question on it is removed, and Level of the floor states that a floor below `S_cap / 59` gives up the bound | 2026-12-01 |
| v4 | Built on [PR #529](https://github.com/logos-co/logos-lips/pull/529): the floor applies to its integer estimate, in the algorithm, in the node's clamp and in its tests, the statements that depend on the learning rate hold for any `beta`, and the Total Stake Inference revision is 1.4.0 | 2026-12-16 |
| v5 | The corner case of the Proof of Leadership is one paragraph stating the bound from the floor, the Discussion keeps the reasoning, and the Proof of Leadership revision is 1.4.0 | 2026-12-16 |

## Reviewer Orientation

Read the PR's Motivation first. The PR contains [PR #529](https://github.com/logos-co/logos-lips/pull/529), whose integer Total Stake Inference the floor applies to. The lottery approximation and its constants are in [Lottery Approximation](../cryptarchia-proof-of-leadership.md#lottery-approximation), unchanged.

| # | Priority | Document / Change | What to look for |
| --- | --- | --- | --- |
| 1 | Critical | **Start here**: [Total Stake Inference](#affected-specifications), [the floor](#1-the-total-stake-estimate-has-a-floor) | the new parameter and the `max` it enters; its level against the crossing at `2/c ≈ 59` |
| 2 | High | [Proof of Leadership](#affected-specifications), [the corner case](#2-the-corner-case-states-the-bound-from-the-floor) | the one paragraph that states the bound from the floor |

# Discussion

## Why a floor on the estimate bounds the lottery

The threshold of a note depends on its value `v` only through `α = v / D`, where `D` is the total stake estimate. In the reals, relative to `p`, it is `α(c - (c²/2)α)` with `c = -ln(1-f) ≈ 0.0339`. It peaks at `1/2` for `α = 1/c ≈ 29.5` and crosses zero at `α = 2/c ≈ 58.99`. Past the crossing, the threshold is negative in the reals and `F_p` wraps it modulo `p`, so the win probability of a note becomes a pseudo-random function of its exact value, unrelated to its stake. Since `t0` and `t1` are public for the epoch, a holder could choose note values whose threshold is close to `p` and win nearly every slot with little stake. A `TokenValue` never exceeds the `10^19` LEPTA supply `S_cap` ([Mantle Arithmetic](../bedrock-mantle.md#arithmetic)). So a lower bound of `S_cap / 50` on `D` gives `α ≤ 50` for every note, and the threshold never crosses zero.

The integer divisions that give `t0` and `t1` move the threshold by less than `3v²`, at most `3·10^38`. At `α = 50` the threshold is `0.258p`, about `5.6·10^75`, and for small `α` it is about `c·p·v/D`, at least `10^55` per LEPTON. So the computation in `F_p` returns the integer threshold itself and never wraps.

Below the crossing, `α(c - (c²/2)α) ≤ cα`. A holder's notes therefore win together with a probability at most `c` times its relative stake, whatever values it picks. That is the property the wrapped regime breaks.

The floor needs no circuit change. The Proof of Leadership circuit (`mantle/pol_lib.circom` in logos-blockchain-circuits) computes `value * (t0 + t1 * value)` on the note value bound by the commitment, with no bound of its own. The leader branch of the Proof of Quota takes the same `t0` and `t1`, so the same floor covers it. Only the node's inference changes: `ledger/src/cryptarchia/stake.rs` clamps the estimate between `1` and `u64::MAX`, and the floor replaces the lower bound `1`. The epoch transition in `ledger/src/cryptarchia/mod.rs` applies the same function with zero density to each skipped epoch, so the floor also covers a halt that spans whole epochs.

## Level of the floor

`S_cap / 50 = 2·10^17` LEPTA is 2% of the supply. It is a round fraction of `S_cap` and keeps a margin under the crossing at `58.99`.

The floor holds only while `50 < 2/c`, that is while `f < 1 - e^{-1/25} ≈ 0.0392`. With `f = 1/30` this holds. A larger `f` needs a higher floor.

A floor below `S_cap · c / 2 ≈ S_cap / 59` gives up the bound. A higher floor slows the chain over a wider range of low participation ([Costs](#costs)).

## Costs

- **Low participation.** When the stake that takes part in the lottery is below 2% of the supply, the estimate cannot follow it down: every inference clamps it back to the floor, so the cost lasts as long as participation stays below the floor. A slot is occupied with probability about `1 - exp(-c·x/0.02)` for a participating share `x` of the supply, so the block rate falls in proportion to `x`, and the time to reach depth `k` grows in inverse proportion. With `k = 2160` and 1 s slots:

  | Participating share | Slots per block | Blocks in `s = 3⌊k/f⌋` slots | Time to depth `k` |
  | --- | --- | --- | --- |
  | 2% | 30 | 3k | 18 h |
  | 1% | 59.5 | 1.51k | 36 h |
  | 0.67% | 88.6 | 1.02k | 53 h |
  | 0.5% | 118 | 0.76k | 71 h |
  | 0.1% | 590 | 0.15k | about 15 days |

  Below about a third of the floor, `S_cap / 150`, fewer than `k` blocks are expected in the `s` slots that the [epoch schedule](../cryptarchia-protocol.md#epoch-schedule) relies on to make the stake snapshot and the epoch nonce immutable before use. That weakens safety, not only liveness, and it applies in the halt-and-partial-restart case.
- **Large notes.** One note of relative stake `α` wins a slot with probability `α(c - c²α/2)`, while the same stake spread over small notes wins with `1 - (1-f)^α`. The ratio is 0.98 at `α = 10`, 0.91 at `α = 20`, 0.79 at the peak `α = 1/c ≈ 29.5` and 0.32 at `α = 50`. With `D` at the floor, `α = 20` is one note holding 40% of the supply. So while `D` is depressed, a note holding tens of percent of the supply leads less than its stake, and past the peak a larger note wins less often than a smaller one. This lasts until the estimate recovers. The estimate grows by up to a factor `1 - beta + beta/f` per epoch, since the measured density is at most one occupied slot per slot. At `beta = 1/1` that factor is `1/f = 30`, and from the floor it takes one or two epochs to reach a stake of a few tens of percent of the supply.

## Effects on other specifications

- **Block Rewards.** The emission rate factor saturates at `1` whenever the estimate is at most `STAKE_TARGET - A_SCALE = 2.88·10^9` LOGOS. The floor, `2·10^8` LOGOS, is below that, so every block reward stays as it is.
- **Genesis.** The initial estimate is every token distributed at Genesis ([Initial Epoch State](../bedrock-genesis-block.md#initial-epoch-state)). With the `10^18` LEPTA rewards reserve and the proof of work pool set aside, that is about `8.95·10^18` LEPTA, above the floor. At Genesis no note exceeds the estimate. The floor applies from the first inference on.

# Details

## 1. The total stake estimate has a floor

[Total Stake Inference](../cryptarchia-total-stake-inference.md#parameters-and-variables) gains one parameter:

| Symbol | Value | Name |
| --- | --- | --- |
| `MIN_TOTAL_STAKE_ESTIMATE` | `S_cap / 50 = 2·10^17` LEPTA | minimum total stake estimate |

The [algorithm](../cryptarchia-total-stake-inference.md#algorithm) returns at least that value:

```diff
     denominator = beta.den * f.num * PERIOD
-    return min(max(numerator // denominator, 1), 2**64 - 1)
+    return min(max(numerator // denominator, MIN_TOTAL_STAKE_ESTIMATE), 2**64 - 1)
```

The paragraph after the algorithm states that a negative numerator makes the result `MIN_TOTAL_STAKE_ESTIMATE`. A paragraph after it gives the reason for the floor: no note value reaches the zero crossing of the lottery threshold. It also states that an observation period with no occupied slot multiplies the estimate by `1 - beta`, never below this floor, so that with `beta` at least 1 it reaches the floor in one epoch, and that slots fill below `f` while the participating stake is below it.

The Total Stake Inference revision is 1.4.0, a minor bump, since the node changes.

## 2. The corner case states the bound from the floor

[Corner Case: Note Value Exceeding Inferred Total Stake](../cryptarchia-proof-of-leadership.md#corner-case-note-value-exceeding-inferred-total-stake) in the Proof of Leadership keeps its heading, and one paragraph replaces its introduction and its Scenario, What happens and Severity subsections:

> The approximation holds for $`\alpha = v/\text{inferred\_total\_stake} \ll 1`$. Past $`\alpha = 2/c \approx 59`$, with $`c = -\ln(1-f)`$, the threshold would cross zero and wrap in $`\mathbb{F}_p`$, making the win probability of a note unrelated to its stake. The floor `MIN_TOTAL_STAKE_ESTIMATE` of the [Total Stake Inference](../cryptarchia-total-stake-inference.md#algorithm) keeps $`\alpha \le 50`$ for every note, so this never happens.

The reasoning behind the bound is in the [Discussion](#why-a-floor-on-the-estimate-bounds-the-lottery).

The Proof of Leadership revision is 1.4.0, a minor bump, as for the Total Stake Inference.

# Implementation

- [ ] Add the floor to the `cryptarchia` section of the era ruleset (`nodes/node/binary/src/config/deployment/era/ruleset/v1/cryptarchia/mod.rs`, the deployment templates and `era/schedule/*.yaml`) as a share of the genesis `max_supply` (`GenesisParameters::max_supply`), like `stake_target`: 1/50 in the mainnet deployment. Read it for the era of the inferred epoch, like the learning rate in `StakeInference::after_epoch`. A test network whose stake is far below the floor sets a smaller share, and gives up the bound for notes above `2/c` times its floor.
- [ ] In `StakeInference::total_stake_inference` (`ledger/src/cryptarchia/stake.rs`), replace the lower bound `1` of the clamp between `1` and `u64::MAX` with that floor.
- [ ] Give the node's unit-test configurations a share that fits their stakes. A test in `ledger/src/cryptarchia/mod.rs` checks that the stake stays at its minimum, and breaks under a mainnet floor.
- [ ] Update the tests of an observation period with no occupied slot at `β` = 1/1 and `β` = 2/1, which expect an estimate of 1, to expect the floor.
- [ ] Verify the implementation matches this specification.

# Affected Specifications

| Specification | Status | Note |
| --- | --- | --- |
| [Total Stake Inference](../cryptarchia-total-stake-inference.md) | Modified | Revision 1.4.0 |
| [Proof of Leadership](../cryptarchia-proof-of-leadership.md) | Modified | Revision 1.4.0 |
