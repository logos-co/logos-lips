# [RFC] Execution Market: Cap the base fee at `UINT64_MAX`

**Motivation and proposal:** [PR #609](https://github.com/logos-co/logos-lips/pull/609)

## Change log

| **Revision** | **Description** | **Date** |
| --- | --- | --- |
| v1 | Initial RFC | 2026-12-18 |
| v2 | Rebuilt on master, with the cap on the base fee only. | 2026-12-22 |

## Reviewer Orientation

Single-document change, in the reference code of the base fee update. Read the PR's Motivation first, then check that the cap applies to the base fee and not to the average, in the [Execution Market](#execution-market).

# Discussion

## Why cap rather than wrap

The base fee is a `uint64`, while the update computes it from a product that can exceed `UINT64_MAX`. Wrapping keeps the low 64 bits, so a base fee just above `UINT64_MAX` becomes close to 0 and execution becomes almost free at the moment demand is highest. Capping keeps the base fee at its highest value, which is what the update intends.

## Why only the base fee

The smoothed execution gas `G_avg` is a weighted mean of two `uint64` values, so it always fits.

## Compatibility

No deployed network has reached a base fee near `UINT64_MAX`, so the change needs no migration. logos-blockchain caps the base fee at `Value::MAX` (logos-blockchain/logos-blockchain#4463).

# Details

## Execution Market

`update_base_fee` in the [integer reference code](../execution-market.md) returns `min(ceil_div(numerator, FEE_RATE_DENOMINATOR * G_TARGET), UINT64_MAX)`. The code defines `UINT64_MAX` as [Arithmetic](../bedrock-mantle.md#arithmetic) does, and a sentence under the code states the cap. The Execution Market revision is 1.5.0.

# Implementation

- [x] Cap the base fee at `Value::MAX` (logos-blockchain/logos-blockchain#4463).
- [ ] Verify the implementation matches this specification.

# Affected Specifications

| Specification | Status | Note |
| --- | --- | --- |
| [Execution Market](../execution-market.md) | Modified | Revision 1.5.0 |
