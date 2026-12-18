# [RFC] Eras: Bound the block gas limit against the fee adjustment rate

**Motivation and proposal:** [PR #611](https://github.com/logos-co/logos-lips/pull/611)

## Change log

| **Revision** | **Description** | **Date** |
| --- | --- | --- |
| v1 | Initial RFC | 2026-12-18 |

## Reviewer Orientation

Single-document change: read the new rule in [Bedrock Eras](../bedrock-eras.md#era-parameters), [details](#1-the-rule). Check that it bounds the numerator of the [Base Fee Update Rule](../execution-market.md#base-fee-update-rule) for every `max_gas_per_block`, `fee_adjustment_rate` and smoothed average an era allows.

# Discussion

## The bound

Write $`\phi = \phi_n / \phi_d`$, $`G_{\max}`$ for `max_gas_per_block` and $`G_{\text{target}} = \lfloor G_{\max} / 2 \rfloor`$. The smoothed average $`G_{\text{avg}}`$ is at most $`G_{\max}`$, since no block consumes more. The numerator of the update is

$$
b \cdot \big((\phi_d - \phi_n) \cdot G_{\text{target}} + \phi_n \cdot G_{\text{avg}}\big) \le b \cdot \frac{\phi_d + \phi_n}{2} \cdot G_{\max} \le b \cdot \Big(\phi_d \cdot G_{\max} - \frac{G_{\max}}{2}\Big).
$$

With $`b \le 2^{64}-1`$ and $`\phi_d \cdot G_{\max} \le 2^{64}`$, the numerator is at most $`(2^{64}-1)^2`$. Adding the denominator less one, as an upward rounding does, still stays below $`2^{128}`$.

The rule is sufficient, not tight. Past it the numerator can overflow: $`\phi = 1/2`$ and $`G_{\max} = 3 \cdot 2^{62}`$ give $`\phi_d \cdot G_{\max} = 1.5 \cdot 2^{64}`$, and a numerator above $`2^{128}`$ at $`b = 2^{64}-1`$ and $`G_{\text{avg}} = G_{\max}`$.

## Compatibility

[Notation](../execution-market.md#notation) sets $`G_{\max}`$ to 3,196,459 and $`\phi`$ to $`1/8`$, a product of 25,571,672. The numerator then needs at most 88 bits. No specified value changes.

## Assumption

The rule assumes the base fee is at most $`2^{64}-1`$, the largest value the node stores for it. [Execution Market](../execution-market.md#base-fee-update-rule) states no width for the base fee or for the update. This RFC does not add one.

# Details

## 1. The rule

[Era Parameters](../bedrock-eras.md#era-parameters), in the paragraph on `max_gas_per_block`:

```diff
 Each field of `gas_profile` is at most `max_gas_per_block`. Otherwise no block can include an Operation that costs that field or more.
+`max_gas_per_block` times the denominator of `fee_adjustment_rate` is at most $`2^{64}`$. Otherwise, with a base fee of at most $`2^{64}-1`$, the numerator of the [Base Fee Update Rule](execution-market.md#base-fee-update-rule) can exceed a `uint128`.
```

A node refuses a deployment whose era breaks the rule, as it does for the other rules of Era Parameters.

# Implementation

- [ ] Refuse, when the deployment loads, an era whose `max_gas_per_block` times the denominator of `fee_adjustment_rate` exceeds $`2^{64}`$
- [ ] Add a test that accepts the product at $`2^{64}`$ and refuses it at $`2^{64}+1`$
- [ ] Verify the implementation matches this specification

# Affected Specifications

| Specification | Status | Note |
| --- | --- | --- |
| [Bedrock Eras](../bedrock-eras.md) | Modified | 1.3.1: the rule in Era Parameters |
