# [RFC] Eras: Start every era within the slot range

**Motivation and proposal:** [PR #600](https://github.com/logos-co/logos-lips/pull/600)

## Change log

| **Revision** | **Description** | **Date** |
| --- | --- | --- |
| v1 | Initial RFC | 2026-12-17 |
| v2 | Synced with master: the Bedrock Eras row becomes 1.7.0. | 2026-12-22 |

## Reviewer Orientation

Single-document change: read [the rule](#1-every-era-starts-before-slot-264) in [Bedrock Eras](#affected-specifications), and check that it bounds the sum `first_slot_of_era` computes rather than the `uint64` it returns.

# Discussion

## Why the rule bounds the sum

`first_slot_of_era` is typed `-> uint64`, so a bound stated on its result would hold for every schedule by its type. The rule bounds the sum the function computes, so it constrains the schedule.

## What the implementation does

logos-blockchain resolves the schedule when it loads a deployment. `EraSchedule::new` (`time/src/era.rs`) computes each era's first slot with checked 64-bit arithmetic and refuses the schedule with "era n starts beyond the slots or the time this node can represent". The test `an_era_starting_past_the_last_slot_is_rejected` covers the refusal. Outside its tests, the node asks for the first slot only of epochs the chain has reached, so it never asks for one that would start at or after slot `2^64`.

## Times are outside this change

The node also refuses an era whose start time it cannot represent. Its time type, `OffsetDateTime` from the `time` crate, ends with the year 9999, 253,402,300,799 seconds after the Unix epoch. This specification gives a time as an unsigned 64-bit count of seconds, which reaches `2^64`. The gap affects every conversion between slots and times in the node, not only where an era starts, so this change leaves it open.

## Reach and compatibility

An era that starts past slot `2^64` needs about 584 billion years of 1-second slots, so no network reaches the rule. It matters because two implementations must agree on whether a schedule is valid. The rule refuses no schedule a network runs, so it needs no migration.

# Details

## 1. Every era starts before slot 2^64

In [Era Boundaries](../bedrock-eras.md#era-boundaries), after the paragraph that defines a slot and a time:

```diff
 `wallclock_time().to_slot()` of [Block Header Validation](cryptarchia-protocol.md#block-header-validation) is `slot_of_time(wallclock_time())`.
+
+In every schedule, every era starts before slot $`2^{64}`$: for every era $`n`$, the sum over the eras before it of their number of epochs times their epoch length is below $`2^{64}`$. Otherwise `first_slot_of_era(n)` does not fit the `uint64` it returns, and era $`n`$ starts at a slot that the `slot` of a [Block Header](cryptarchia-protocol.md#block-header) cannot hold. An epoch whose first slot would be $`2^{64}`$ or more does not exist, so `first_slot_of_epoch` is defined only for epochs that start before it.
```

A schedule with an era that starts at slot `2^64` or later becomes invalid.

# Implementation

- [ ] No implementation change required (specification-only change): `EraSchedule::new` (`time/src/era.rs`) already refuses a schedule whose era starts at slot `2^64` or later, and `an_era_starting_past_the_last_slot_is_rejected` tests it.
- [ ] Verify the implementation matches this specification.

# Affected Specifications

| Specification | Status | Note |
| --- | --- | --- |
| [Bedrock Eras](../bedrock-eras.md) | Modified | Revision 1.7.0 |
