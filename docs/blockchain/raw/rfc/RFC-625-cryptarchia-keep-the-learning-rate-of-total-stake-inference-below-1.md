# [RFC] Cryptarchia: Keep the learning rate of total stake inference below 1

**Motivation and proposal:** [PR #625](https://github.com/logos-co/logos-lips/pull/625)

## Change log

| **Revision** | **Description** | **Date** |
| --- | --- | --- |
| v1 | Initial RFC | 2026-12-22 |

## Reviewer Orientation

Read the PR's Motivation first.

| # | Priority | Document / Change | What to look for |
| --- | --- | --- | --- |
| 1 | Critical | **Start here** — [Bedrock Eras](#affected-specifications): [the bound on the learning rate](#1-bedrock-eras-bounds-the-learning-rate-below-1) | a record whose learning rate is 1 or more is now invalid |
| 2 | Medium | [Total Stake Inference](#affected-specifications): [the reference learning rate](#2-total-stake-inference-sets-beta-to-910) | 9/10 against the analysis's choice of 1 |

# Discussion

## The reference value

The [analysis](../analysis-total-stake-inference.md#convergence-speed-and-optimal-learning-rate) finds the fastest convergence at a `beta` slightly above 1, and chooses 1. Below 1, the estimate converges more slowly, and an observation period without an occupied slot keeps `1 - beta` of the estimate.

The table runs the reference code of Total Stake Inference at `k` = 2160 and `f` = 1/30, with the occupancy model of the analysis at `q` = 0.85. The estimate starts at twice the true stake.

| `beta` | Error left per epoch, analysis bound | Error after epoch 1 / 2 / 3 | Kept by a period without an occupied slot |
| --- | --- | --- | --- |
| 1/1 | 2% | 1.2% / 0.0% / 0.0% | nothing |
| 19/20 | 7% | 7.9% / 0.5% / 0.0% | 1/20 |
| 9/10 | 12% | 14.6% / 1.7% / 0.2% | 1/10 |
| 4/5 | 22% | 28.1% / 6.0% / 1.3% | 1/5 |

At 9/10 the estimate is within 2% of its equilibrium after two epochs, and a period without an occupied slot keeps a tenth of it. The spread of the settled estimate is proportional to `beta` in the [analysis](../analysis-total-stake-inference.md#precision), so it is 10% narrower than at 1.

The bound lies inside the [Stability Condition](../analysis-total-stake-inference.md#stability-condition), which holds up to about 2 at `f` = 1/30, so the Bedrock Eras rule no longer cites it.

## Compatibility

An era record whose learning rate is 1 or more becomes invalid. A network whose genesis record carries 1/1 restarts with the release that carries this change.

# Details

## 1. Bedrock Eras bounds the learning rate below 1

In [Era Parameters](../bedrock-eras.md#era-parameters):

```diff
-In every record, `learning_rate` is above 0 and at most 2. Otherwise [Total Stake Inference](cryptarchia-total-stake-inference.md#algorithm) never changes the estimate, or can fail the [Stability Condition](analysis-total-stake-inference.md#stability-condition) of its analysis, which holds for every learning rate up to 2.
+In every record, `learning_rate` is above 0 and below 1. Otherwise [Total Stake Inference](cryptarchia-total-stake-inference.md#algorithm) never changes the estimate, or an observation period without an occupied slot drops the estimate to its lowest value.
```

## 2. Total Stake Inference sets `beta` to 9/10

In [Parameters and variables](../cryptarchia-total-stake-inference.md#parameters-and-variables):

```diff
-| `beta` | 1/1 | learning rate | Scales each correction of the estimate. |
+| `beta` | 9/10 | learning rate | Scales each correction of the estimate. |
```

## Chores

- Total Stake Inference drops the sentence "A negative numerator makes the result 1 under either rounding, so truncating division gives the same result." With `beta` below 1, the numerator of the [Algorithm](../cryptarchia-total-stake-inference.md#algorithm) is positive.

# Implementation

- [ ] Hold `stake_inference_learning_rate` (`consensus/cryptarchia-engine/src/config.rs`) as a fraction strictly between 0 and 1, so that the node refuses a record whose learning rate is 0 or at least 1. ([logos-blockchain#4537](https://github.com/logos-blockchain/logos-blockchain/pull/4537))
- [ ] Set `learning_rate` to 9/10 in the devnet and testnet genesis templates (`deployment/ceremony/genesis/*/deployment-template.yaml`). ([logos-blockchain#4537](https://github.com/logos-blockchain/logos-blockchain/pull/4537))
- [ ] Add tests at `k` = 2160 and `f` = 1/30: at `beta` = 9/10, an estimate of `3 · 10^18` stays unchanged at 12,960 occupied slots and falls to `3 · 10^17` with none, and a record with learning rate 1/1 is refused.
- [ ] Verify the implementation matches this specification.

# Affected Specifications

| Specification | Status | Note |
| --- | --- | --- |
| [Bedrock Eras](../bedrock-eras.md) | Modified | Revision 1.6.0 |
| [Total Stake Inference](../cryptarchia-total-stake-inference.md) | Modified | Revision 1.4.0 |
