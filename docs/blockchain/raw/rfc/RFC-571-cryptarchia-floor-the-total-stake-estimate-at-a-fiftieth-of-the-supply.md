# [RFC] Cryptarchia: Floor the total stake estimate at a fiftieth of the supply

**Motivation and proposal:** [PR #571](https://github.com/logos-co/logos-lips/pull/571)

## Change log

| **Revision** | **Description** | **Date** |
| --- | --- | --- |
| v1 | Initial RFC | 2026-12-01 |

## Reviewer Orientation

Read the PR's Motivation first. The lottery approximation and its constants are in [Lottery Approximation](../cryptarchia-proof-of-leadership.md#lottery-approximation), unchanged.

| # | Priority | Document / Change | What to look for |
| --- | --- | --- | --- |
| 1 | Critical | **Start here**: [Total Stake Inference](#affected-specifications), [the floor](#1-the-total-stake-estimate-has-a-floor) | the new parameter and the `max` it enters; its level against the crossing at `2/c ≈ 59` |
| 2 | High | [Proof of Leadership](#affected-specifications), [the corner case](#2-the-corner-case-states-the-wrapped-regime-and-its-bound) | the arithmetic of the parabola, the wrap, and the bound that follows from the floor |

# Discussion

## Why a floor on the estimate bounds the lottery

The threshold of a note depends on its value `v` only through `α = v / D`, where `D` is the total stake estimate. In the reals, relative to `p`, it is `α(c - (c²/2)α)` with `c = -ln(1-f) ≈ 0.0339`. It peaks at `1/2` for `α = 1/c ≈ 29.5` and crosses zero at `α = 2/c ≈ 58.99`. A `TokenValue` never exceeds the `10^19` LEPTA supply `S_cap` ([Mantle Arithmetic](../bedrock-mantle.md#arithmetic)). So a lower bound of `S_cap / 50` on `D` gives `α ≤ 50` for every note, and the threshold never crosses zero.

The integer divisions that give `t0` and `t1` move the threshold by less than `3v²`, at most `3·10^38`. At `α = 50` the threshold is `0.258p`, about `5.6·10^75`, and for small `α` it is about `c·p·v/D`, at least `10^55` per LEPTON. So the computation in `F_p` returns the integer threshold itself and never wraps.

Below the crossing, `α(c - (c²/2)α) ≤ cα`. A holder's notes therefore win together with a probability at most `c` times its relative stake, whatever values it picks. That is the property the wrapped regime breaks.

The floor needs no circuit change. The Proof of Leadership circuit (`mantle/pol_lib.circom` in logos-blockchain-circuits) computes `value * (t0 + t1 * value)` on the note value bound by the commitment, with no bound of its own. The leader branch of the Proof of Quota takes the same `t0` and `t1`, so the same floor covers it. Only the node's inference changes: `ledger/src/cryptarchia/stake.rs` ends with `.max(1)`. The epoch transition in `ledger/src/cryptarchia/mod.rs` applies the same function with zero density to each skipped epoch, so the floor also covers a halt that spans whole epochs.

## Level of the floor

`S_cap / 50 = 2·10^17` LEPTA is 2% of the supply. It is a round fraction of `S_cap` and keeps a margin under the crossing at `58.99`.

The floor holds only while `50 < 2/c`, that is while `f < 1 - e^{-1/25} ≈ 0.0392`. With `f = 1/30` this holds. A larger `f` needs a higher floor.

> **TODO (author):** confirm `S_cap / 50` as the level, given the liveness cost below.

## Costs

- **Low participation.** When the stake that takes part in the lottery is below 2% of the supply, the estimate cannot follow it down. Slots then fill below the target rate `f`, by about the ratio of that stake to the floor. At 1% of the supply, about half the target rate: a block every 60 slots on average, against 30 at the target. The chain keeps growing.
- **Large notes past the peak.** While `D` is depressed, a note with `α > 1/c ≈ 29.5` wins less often than a smaller one, so it leads less than its stake. This lasts until the estimate recovers. With `beta = 1`, the estimate grows by up to a factor `1/f = 30` per epoch, since the measured density is at most one occupied slot per slot. From the floor that takes one or two epochs to reach a stake of a few tens of percent of the supply.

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
         let new_total_stake_estimate = (tse_p - correction_p) / PRECISION;

-        max(new_total_stake_estimate, 1) as u64
+        max(new_total_stake_estimate, MIN_TOTAL_STAKE_ESTIMATE) as u64
 }
```

A sentence after the algorithm gives the reason: no note value reaches the zero crossing of the lottery threshold. An observation period with no occupied slot sets the estimate to this floor.

The Total Stake Inference revision is 1.2.0, a minor bump, since the node changes.

## 2. The corner case states the wrapped regime and its bound

[Corner Case: Note Value Exceeding Inferred Total Stake](../cryptarchia-proof-of-leadership.md#corner-case-note-value-exceeding-inferred-total-stake) in the Proof of Leadership:

- **What happens** gives the threshold as `p·α(c - (c²/2)α)`, its peak (`p/2` at `α = 1/c`) and its zero crossing (`α = 2/c`). Past the crossing, the win probability of a note is a pseudo-random function of its exact value, unrelated to its stake. A holder could choose values whose threshold is close to `p`.
- **Bound** (in place of Severity) states that the floor of the Total Stake Inference keeps `α ≤ 50` for every note, that integer rounding cannot make the field computation wrap, and that the notes of a holder then win with a probability at most `c` times its relative stake. It also states the cost past the peak and how fast the estimate recovers.
- The list of causes of a depressed estimate moves under **Scenario**. The halt case adds that an observation period with no occupied slot brings the estimate to its floor in one epoch.

The Proof of Leadership revision is 1.3.1, a patch bump, since its circuit does not change.

## Chores

- The early-bootstrap cause is limited to the first epochs: at Genesis the initial estimate covers every note.
- The threshold formula in What happens loses a duplicated copy of itself.

# Implementation

- [ ] Add `MIN_TOTAL_STAKE_ESTIMATE` to the consensus configuration, `2·10^17` LEPTA on mainnet, settable per network, since test networks run with far smaller stakes.
- [ ] Replace `.max(1)` with `.max(MIN_TOTAL_STAKE_ESTIMATE)` in `StakeInference::total_stake_inference` (`ledger/src/cryptarchia/stake.rs`).
- [ ] Update `test_total_stake_inference_zero_block_density` to expect the floor after an observation period with no occupied slot.
- [ ] Verify the implementation matches this specification.

# Affected Specifications

| Specification | Status | Note |
| --- | --- | --- |
| [Total Stake Inference](../cryptarchia-total-stake-inference.md) | Modified | Revision 1.2.0 |
| [Proof of Leadership](../cryptarchia-proof-of-leadership.md) | Modified | Revision 1.3.1 |
