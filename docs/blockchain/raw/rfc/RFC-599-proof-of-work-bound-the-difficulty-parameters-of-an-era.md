# [RFC] Proof of Work: Bound the difficulty parameters of an era

**Motivation and proposal:** [PR #599](https://github.com/logos-co/logos-lips/pull/599)

## Change log

| **Revision** | **Description** | **Date** |
| --- | --- | --- |
| v1 | Initial RFC | 2026-12-11 |
| v2 | Implementation links the node change, [logos-blockchain#4410](https://github.com/logos-blockchain/logos-blockchain/pull/4410). | 2026-12-11 |
| v3 | Synced with master: the Bedrock Eras row becomes 1.6.0 and the Proof of Work row 1.5.0, and Implementation links [logos-blockchain#4469](https://github.com/logos-blockchain/logos-blockchain/pull/4469). | 2026-12-22 |

## Reviewer Orientation

| # | Priority | Document / Change | What to look for |
| --- | --- | --- | --- |
| 1 | High | **Start here** — [Proof of Work](#affected-specifications): [the base and damping rules](#the-blend-base-and-the-damping-exponent) | the derivation of 2^16 from the 16-bit `max_transactions`; that each "otherwise" sentence holds |
| 2 | High | [Bedrock Eras](#affected-specifications): [the record rule](#every-era-record-meets-them) | it points to the rules rather than copying them; each named rule can be checked on a record |
| 3 | Medium | [Proof of Work](#affected-specifications): [the smoothing rule](#the-reward-smoothing) | `F < P` as a rule, and its consequence |
| 4 | Medium | [Proof of Work](#affected-specifications): [unbounded integers](#unbounded-integers) | no width is promised; the exactness sentence stays |

# Discussion

## Unbounded integers rather than 512 bits

The 512-bit statement held at the default values only. The Blend radicand `BLEND_DIFFICULTY_BASE ** b * den ** a // num ** a` grows with `b`, with `target_transactions_per_block`, a 64-bit field, and with the number of blocks in an epoch, all era parameters. Keeping 512 bits would need bounds on all of them, and at the calibrated base only (a, b) = (1, 1) and (1, 2) would fit. (2, 2), which is α = 1, needs 522 bits, and `target_transactions_per_block` at its maximum needs about 550. The statement's own figure was also low: at the default values the worst case is 496 bits, not 2^493. The reward retarget's product stays below 2^382 for any era values.

Unbounded integers ask an implementation for a big-integer library. logos-blockchain already computes both updates with one. Mantle's [Arithmetic](../bedrock-mantle.md#arithmetic) names the difficulty updates as its exception and points to Puzzle Target, which states no width now, so Mantle is unchanged.

## A ceiling of 4 on `b`

With unbounded integers, `b` still needs a ceiling. In the era record `b` is `damping_num + damping_den_offset`, the sum of two 32-bit fields, and at `b` near 2^32 the power alone takes about 125 GB at the calibrated base. A ceiling of 4 keeps α a simple fraction: 1, 3/4, 2/3, 1/2, 1/3 or 1/4. An era can then respond more gently or more strongly to load than today's α = 1/2, and `BLEND_DIFFICULTY_BASE ** b` stays under about 1,000 bits at the calibrated base. A later change can raise the ceiling.

## A bound on the base rather than a floor in the update

A Blend difficulty of 0 is permanent. Each update clamps its result to [previous // `BLEND_MAX_STEP`, previous × `BLEND_MAX_STEP`], which is [0, 0], in every later era as well. The base bound keeps the target before the clamp at least 1 for any load, so the difficulty never reaches 0.

The alternative is a floor of 1 in the update, as the reward update has. It changes the consensus rule, and at a difficulty of 1 only ticket 0 passes, so the puzzle stays effectively closed. The bound changes no rule. It refuses only bases that take 2^238 or more expected hashes per ticket.

The bound is conservative. 2^16 − 1 suffices for blocks of fewer than 2^16 transactions, and version 1's 65,535-byte proposal limit caps a block at 4,073 transactions, so base shifts 238 to 241 could not reach 0 either. The rule rests on the width of `max_transactions` so that it holds whatever the proposal limit becomes.

## Compatibility

The values in Parameters meet every rule, as do the values logos-blockchain deploys. No migration is needed. Once implemented, a deployment that breaks a rule fails to load.

# Details

## The Blend base and the damping exponent

[Parameters](../proof-of-work.md#parameters) states two rules after `TARGET_TXS_PER_BLOCK`:

```diff
+`BLEND_DAMPING_NUM` must be at least 1, and `BLEND_DAMPING_DEN` at least `BLEND_DAMPING_NUM` and at most 4. With $`a = 0`$, `difficulty_blend` does not follow the load. With $`a \gt b`$, $`\alpha`$ exceeds 1, and the bound on `BLEND_DIFFICULTY_BASE` no longer keeps `difficulty_blend` above 0. Without an upper bound, $`b`$ can exceed $`2^{32}`$ in an era record, and `BLEND_DIFFICULTY_BASE ** b` cannot be computed.
+
+`BLEND_DIFFICULTY_BASE` must be at least $`2^{16}`$ and at most $`p - 1`$. A block holds fewer than $`2^{16}`$ transactions, as `max_transactions` of [Era Parameters](bedrock-eras.md#era-parameters) is a `UINT16`. With `TARGET_TXS_PER_BLOCK` at least 1, the load ratio of [Blend Difficulty](#blend-difficulty) is below $`2^{16}`$, and with $`\alpha \le 1`$ the target before the clamp is at least 1. With a smaller base and $`\alpha = 1`$, a load ratio above the base gives a target of 0 before the clamp. A run of such epochs can drive `difficulty_blend` to 0, and the clamp of every later update keeps it there. Above $`p - 1`$, the base is not a field element.
```

The era record carries the base as the shift `base_difficulty`, with `BLEND_DIFFICULTY_BASE` = ⌊p / 2^shift⌋. The base rule therefore admits shifts 1 to 237: ⌊p / 2^237⌋ = 99,106 and ⌊p / 2^238⌋ = 49,553. The damping rule holds when `damping_num` is at least 1 and `damping_num + damping_den_offset` is at most 4. `a <= b` holds by the unsigned offset.

## The reward smoothing

[Parameters](../proof-of-work.md#parameters) states the rule its comment held:

```diff
+`EMA_SMOOTHING_FACTOR` must be below `EMA_SMOOTHING_PRECISION`. Otherwise $`P - F`$, the divisor in `REWARD_TARGET_FLOOR` of [Reward Difficulty](#reward-difficulty), is not positive, and the retarget stops lowering the target as claims rise.
```

## Unbounded integers

[Puzzle Target](../proof-of-work.md#puzzle-target) drops the width:

```diff
-The two updates below multiply and divide targets as integers rather than in the fixed-width types of [Arithmetic](bedrock-mantle.md#arithmetic), and cap their result at or below $`p - 1`$, so that it converts back to a field element without reduction. Every intermediate fits in **512 bits**: the reward retarget's product reaches $`2^{261}`$ and the Blend radicand $`2^{493}`$. Each operation is integer addition, multiplication, floor division or comparison, and `integer_nth_root` returns the exact floor, so two implementations agree exactly.
+The two updates below multiply and divide targets as unbounded integers rather than in the fixed-width types of [Arithmetic](bedrock-mantle.md#arithmetic), and cap their result at or below $`p - 1`$, so that it converts back to a field element without reduction. Each operation is integer addition, multiplication, floor division or comparison, and `integer_nth_root` returns the exact floor, so two implementations agree exactly.
```

The comments of both updates follow:

```diff
-    # 512-bit integers over canonical representatives; see Puzzle Target.
+    # Unbounded integers over canonical representatives; see Puzzle Target.
```

## Every era record meets them

[Era Parameters](../bedrock-eras.md#era-parameters) adds one rule after the proof of work rule:

```diff
+In every record, the fields of `cryptarchia` meet the rules of [Parameters](proof-of-work.md#parameters) on `EMA_SMOOTHING_FACTOR`, `REWARD_TARGET_CAP`, `BLEND_DAMPING_NUM`, `BLEND_DAMPING_DEN` and `BLEND_DIFFICULTY_BASE`. `num_blend_layers` and `message_frequency_per_round` meet $`C \cdot \beta_{max} \gt 0`$ of [Core Quota](blend-protocol.md#core-quota).
```

The `REWARD_TARGET_CAP` rule and `C · β_max > 0` predate this change. Only their place among the era rules is new.

## Chores

- The comments of `EMA_SMOOTHING_PRECISION` and `BLEND_DAMPING_DEN` drop "F < P" and "0 < a <= b so that alpha <= 1", which the rules now state.

# Implementation

- [x]  Refuse a deployment whose era sets `base_difficulty` above 237, a base below 2^16, or `damping_num + damping_den_offset` above 4, in the era ruleset's deployment validation ([logos-blockchain#4469](https://github.com/logos-blockchain/logos-blockchain/pull/4469))
- [x]  Add or extend tests: shifts 237 and 238, denominators 4 and 5, overflowing sums, and a later era ([logos-blockchain#4469](https://github.com/logos-blockchain/logos-blockchain/pull/4469))
- [ ]  Verify the implementation matches this specification

# Affected Specifications

| Specification | Status | Note |
| --- | --- | --- |
| [Proof of Work](../proof-of-work.md) | Modified | Revision 1.5.0: the smoothing, damping and base rules, and unbounded integers. |
| [Bedrock Eras](../bedrock-eras.md) | Modified | Revision 1.6.0: every record meets those rules and the Blend core quota rule. |
