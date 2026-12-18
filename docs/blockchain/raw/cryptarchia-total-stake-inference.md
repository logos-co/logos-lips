# TOTAL-STAKE-INFERENCE

| Field | Value |
| --- | --- |
| Name | Total Stake Inference |
| Slug | 94 |
| Status | raw |
| Category | Standards Track |
| Editor | David Rusu <davidrusu@logos.co> |
| Contributors | Alexander Mozeika <alexander.mozeika@logos.co>, Daniel Kashepava <danielkashepava@logos.co>, Filip Dimitrijevic <filip@logos.co> |

<!-- timeline:start -->

## Timeline

- **2026-05-27** — [`b7602ed`](https://github.com/logos-co/logos-lips/blob/b7602ed8a225d41ca0bfaaa432524dc84d2ded7e/docs/blockchain/raw/cryptarchia-total-stake-inference.md) — chore: move blockchain specs from notion to github
- **2026-05-18** — [`58b5698`](https://github.com/logos-co/logos-lips/blob/58b56988429f4d69a9e10a9fc118725e229e37c5/docs/blockchain/raw/cryptarchia-total-stake-inference.md) — chore(blockchain): migrate contributor emails to @logos.co (#338)
- **2026-01-19** — [`f24e567`](https://github.com/logos-co/logos-lips/blob/f24e567d0b1e10c178bfa0c133495fe83b969b76/docs/blockchain/raw/cryptarchia-total-stake-inference.md) — Chore/updates mdbook (#262)
- **2026-01-16** — [`89f2ea8`](https://github.com/logos-co/logos-lips/blob/89f2ea89fc1d69ab238b63c7e6fb9e4203fd8529/docs/blockchain/raw/cryptarchia-total-stake-inference.md) — Chore/mdbook updates (#258)

<!-- timeline:end -->

# Revision History

| **Version** | **Changes** | **Date** |
| --- | --- | --- |
| 1.0.0 | Initial revision. | 2026-01-20 |
| 1.1.0 | Changed `density_over_slots` to count **distinct occupied slots** instead of blocks, including the slots of the [uncles](cryptarchia-v1-protocol.md#uncle-references) referenced by the honest chain's in-period blocks, due to updated [Cryptarchia Protocol](cryptarchia-v1-protocol.md). | 2026-08-06 |
| 1.1.1 | A carried uncle header has no signature: its Proof of Leadership is bound to it | 2026-10-14 |
| 1.2.0 | `beta` and `f` are double-precision values, their products with `PRECISION` are double-precision products, and `PERIOD` is that of the epoch schedule ([Bedrock Eras](bedrock-eras.md)). | 2026-11-05 |
| 1.2.1 | Links to the Cryptarchia Protocol point to `cryptarchia-protocol.md` | 2026-11-25 |
| 1.2.2 | Changed `tse_p` to a signed 128-bit integer, as the stake estimate counts [LEPTA](overview-cryptoeconomics.md#token-units-and-precision). | 2026-12-02 |
| 1.2.3 | Stated the integer arithmetic of the [Algorithm](#algorithm): every division rounds toward zero on `i128`. | 2026-12-01 |
| 1.3.0 | Computed the next estimate from the ratios `beta` and `f` with a single floor division, and capped it at $`2^{64}-1`$. | 2026-11-10 |
| 1.4.0 | The total stake estimate never falls below `MIN_TOTAL_STAKE_ESTIMATE`, $`S_{cap}/50`$, which keeps the value of every note below the zero crossing of the lottery threshold of the [Proof of Leadership](cryptarchia-proof-of-leadership.md#corner-case-note-value-exceeding-inferred-total-stake) | 2026-12-01 |
| 1.5.0 | `MIN_TOTAL_STAKE_ESTIMATE` derives from `f`, $`\lceil S_{cap} \cdot f/(2(1-f)) \rceil`$, which keeps the value of every note below the zero crossing of the lottery threshold for every `f` | 2026-12-17 |

# Introduction

As with any Proof of Stake (PoS) consensus protocol, the probability that an eligible Cryptarchia participant wins the right to propose a block depends on that participant’s stake relative to the total active stake. Because leader selection in Cryptarchia is private, the total active stake is not directly observable. Instead, nodes must infer it from observable chain growth.

# Overview

The total active stake can be inferred by observing the slot occupancy rate: a higher fraction of occupied slots implies more stake participating in consensus. By observing the rate of occupied slots from the previous epoch and knowing the total stake estimate used during that period, we can infer a correction to the total stake estimate to compensate for any changes in consensus participation. This inference process is done by each node following the chain. Leaders will use this *total stake estimate* to calculate their *relative stake* as part of the leadership lottery *without revealing their stake* to others.

The stake inference algorithm adjusts the previous total stake estimate based on the difference between the empirical slot activation rate (measured as the growth rate of the honest chain) and the expected slot activation rate. A large difference serves as an indicator that the total stake estimate is not accurate and must be adjusted.

To measure the slot activation rate more accurately, the block count also includes the [uncle blocks](cryptarchia-protocol.md#uncle-references) referenced by the honest chain. An uncle is a genuine lottery win, backed by a valid Proof of Leadership, that was lost to a fork instead of becoming part of the honest chain. Each block may reference several uncles, and the same uncle may be referenced by more than one block; the count is taken over distinct occupied slots, so each slot — whether occupied by a canonical block, a referenced uncle, or both — is counted only once. Without uncle references, these occupied slots would not be observed and the inference would underestimate the participation. Every uncle referenced from within the observation period contributes to the count, with no verification-based filtering: the headers are carried with the referencing blocks, and their validity is a condition of those blocks' own validity, so an uncle present in the chain has already been verified and every node holding the chain counts exactly the same set. Since forks are predominantly caused by network delays, counting referenced uncles also mitigates the accuracy loss under increased network delays noted below.

This algorithm has been analyzed and shown to have good accuracy, precision and convergence speed. A caveat to note is that accuracy decreases with increased network delays. The analysis can be found in [\[Analysis\] Total Stake Inference](analysis-total-stake-inference.md).

# Construction

## Definitions

### Parameters and variables

| Symbol | Value | Name | Description |
| --- | --- | --- | --- |
| `beta` | 1/1 | learning rate | Scales each correction of the estimate. |
| `PERIOD` | *inherited from* [Epoch Schedule](cryptarchia-protocol.md#epoch-schedule) | observation period | The length of the observation period in slots. |
| `f` | *inherited from* [Constants](cryptarchia-protocol.md#constants) | slot activation coefficient | The target rate of occupied slots. Not all slots contain blocks, many are empty. |
| `MIN_TOTAL_STAKE_ESTIMATE` | $`\lceil S_{cap} \cdot f/(2(1-f)) \rceil`$ [LEPTA](overview-cryptoeconomics.md#token-units-and-precision) | minimum total stake estimate | The lowest value the total stake estimate takes. $`S_{cap}`$ is the maximum token supply of [Block Rewards](block-rewards.md#parameters), and $`f`$ is the `slot_activation_coeff` of the [parameter record](bedrock-eras.md#era-parameters) of the era of the epoch the estimate is for. With $`f = 1/30`$, it is $`\lceil 10^{19}/58 \rceil = 172\,413\,793\,103\,448\,276`$ LEPTA. |

### Functions

- $`\textbf{density\_over\_slots}(s, p)`$
  *Returns the number of distinct occupied slots among the* $`p`$ *slots following slot* $`s`$*: a slot in* $`[s, s+p)`$ *counts if it holds a block of the honest chain and/or one or more* [uncles](cryptarchia-protocol.md#uncle-references) *referenced by the blocks of the honest chain that lie in* $`[s, s+p)`$ *themselves, and each slot is counted at most once — a slot that holds both a canonical block and a referenced uncle, or several referenced uncles, still counts once. A block outside the range contributes neither its own slot nor the slots of the uncles it references, so the value for a past range is closed once that range ends.*

## Algorithm

For a current epoch’s estimate `total_stake_estimate` and the epoch’s first slot `epoch_slot`, the next epoch’s estimate is calculated as shown below:

```python
def total_stake_inference(total_stake_estimate: int, epoch_slot: int) -> int:
    measured_density = density_over_slots(epoch_slot, PERIOD)
    # total_stake_estimate * (1 - beta + beta * measured_density / (f * PERIOD)),
    # over a single denominator so that only the last division rounds.
    numerator = total_stake_estimate * (
        (beta.den - beta.num) * f.num * PERIOD + beta.num * f.den * measured_density
    )
    denominator = beta.den * f.num * PERIOD
    return min(max(numerator // denominator, MIN_TOTAL_STAKE_ESTIMATE), 2**64 - 1)
```

`beta.num` and `beta.den` are the numerator and denominator of `beta`, and `f.num` and `f.den` those of `f`. A negative numerator makes the result `MIN_TOTAL_STAKE_ESTIMATE` under either rounding, so truncating division gives the same result. With `total_stake_estimate` and `PERIOD` below $`2^{64}`$ and the parts of `beta` and `f` below $`2^{32}`$, every intermediate value lies strictly between $`-2^{193}`$ and $`2^{193}`$, so a signed 256-bit integer holds each one.

The estimate never falls below `MIN_TOTAL_STAKE_ESTIMATE`, so the value of a note, at most $`S_{cap}`$, is at most $`2(1-f)/f`$ times the estimate. Since $`-\ln(1-f) \lt f/(1-f)`$, this keeps every note below the zero crossing of the lottery threshold of the [Proof of Leadership](cryptarchia-proof-of-leadership.md#corner-case-note-value-exceeding-inferred-total-stake), at $`2/(-\ln(1-f))`$ times the estimate. An observation period with no occupied slot, after a halt of the chain, multiplies the estimate by `1 - beta`, never below this floor. With `beta` at least 1, as for `beta = 1/1`, it sets the estimate to the floor in one epoch. While the stake taking part in the lottery is below `MIN_TOTAL_STAKE_ESTIMATE`, slots fill below `f` in proportion to it.

# Annex

[\[Analysis\] Total Stake Inference](analysis-total-stake-inference.md)
