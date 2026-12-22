# [RFC] Execution Market: Cap the base fee at `UINT64_MAX`

**Motivation and proposal:** [PR #609](https://github.com/logos-co/logos-lips/pull/609)

## Change log

| **Revision** | **Description** | **Date** |
| --- | --- | --- |
| v1 | Initial RFC | 2026-12-18 |
| v2 | Rebuilt on master, with the cap on the base fee only. Arithmetic names the update as an exception. | 2026-12-22 |
| v3 | Both updates of the execution market compute in unbounded integers, and Implementation adds the node change to wider integers. | 2026-12-22 |

## Reviewer Orientation

Two-document change. Read the PR's Motivation first, then check that the cap applies to the base fee and not to the average, in the [Execution Market](#execution-market), and that [Mantle](#mantle) names the updates as exceptions to its bounds.

# Discussion

## Why cap rather than wrap

The base fee is a `uint64`, while the update computes it from a product that can exceed `UINT64_MAX`. Wrapping keeps the low 64 bits, so a base fee just above `UINT64_MAX` becomes close to 0 and execution becomes almost free at the moment demand is highest. Capping keeps the base fee at its highest value, which is what the update intends.

## Why only the base fee

The smoothed execution gas `G_avg` is a weighted mean of two `uint64` values, so it always fits.

## Compatibility

No deployed network has reached a base fee near `UINT64_MAX`, so the change needs no migration. logos-blockchain caps the base fee at `Value::MAX` (logos-blockchain/logos-blockchain#4463). It computes the base fee update in `u128`, which an era with a large `fee_adjustment_rate` denominator and `max_gas_per_block` can overflow (logos-blockchain/logos-blockchain#4540).

# Details

## Execution Market

`update_base_fee` in the [integer reference code](../execution-market.md) returns `min(ceil_div(numerator, FEE_RATE_DENOMINATOR * G_TARGET), UINT64_MAX)`. The code defines `UINT64_MAX` as [Arithmetic](../bedrock-mantle.md#arithmetic) does. The integer formula of the base fee takes the same minimum. A sentence under the code states that the two updates compute in unbounded integers and that the base fee update caps the base fee. The Execution Market revision is 1.5.0.

## Mantle

[Arithmetic](../bedrock-mantle.md#arithmetic) names the updates of the execution market as exceptions to its bounds, beside the proof of work difficulty updates, and links its [Base Fee Update Rule](../execution-market.md#base-fee-update-rule). The Mantle revision is 2.1.3.

# Implementation

- [x] Cap the base fee at `Value::MAX` (logos-blockchain/logos-blockchain#4463).
- [ ] Compute the base fee update in integers of at least 160 bits (logos-blockchain/logos-blockchain#4540).
- [ ] Verify the implementation matches this specification.

# Affected Specifications

| Specification | Status | Note |
| --- | --- | --- |
| [Execution Market](../execution-market.md) | Modified | Revision 1.5.0 |
| [Mantle](../bedrock-mantle.md) | Modified | Revision 2.1.3 |
