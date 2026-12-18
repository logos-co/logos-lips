# [RFC] Execution and Storage Markets: Cap the price at `U64_MAX`

**Motivation and proposal:** [PR #XXX](https://github.com/logos-co/logos-lips/pull/XXX)

## Change log

| **Revision** | **Description** | **Date** |
| --- | --- | --- |
| v1 | Initial RFC | 2026-12-18 |

## Reviewer Orientation

Two-document change, one line of reference code in each. Read the PR's Motivation first, then check that the cap applies to the price and not to the averages, in the [Execution Market](#1-execution-market) and the [Storage Market](#2-storage-market).

# Discussion

## Why cap rather than wrap

A price is a `u64`, while the update computes it from a product that can exceed `U64_MAX`. Wrapping keeps the low 64 bits, so a price just above `U64_MAX` becomes close to 0 and the resource becomes almost free at the moment demand is highest. Capping keeps the price at its highest value, which is what the update intends.

## Why only the prices

The averages, the smoothed execution gas `G_avg` and the storage usage EMA `T_RA`, are weighted means of two `u64` values, so they always fit.

## Compatibility

No deployed network has reached a price near `U64_MAX`, so the change needs no migration. The reference node wraps, and logos-blockchain/logos-blockchain#4463 makes it cap.

# Details

## 1. Execution Market

`update_base_fee` in the [integer reference code](../execution-market.md) returns `min(ceil_div(numerator, BASE_FEE_DENOMINATOR), U64_MAX)`, and a sentence under the code states the cap. The Execution Market revision is 1.3.0.

## 2. Storage Market

`update_storage_price` in the [integer reference code](../storage-markets.md) returns `min(price, U64_MAX)` after its three adjustment cases. The genesis guard returns the previous price, which already fits. A sentence under the code states the cap. The Storage Market revision is 1.3.0.

# Implementation

- [ ] Cap the market prices at `Value::MAX` (logos-blockchain/logos-blockchain#4463).
- [ ] Verify the implementation matches this specification.

# Affected Specifications

| Specification | Status | Note |
| --- | --- | --- |
| [Execution Market](../execution-market.md) | Modified | Revision 1.3.0 |
| [Storage Market](../storage-markets.md) | Modified | Revision 1.3.0 |
