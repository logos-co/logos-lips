# [RFC] Bedrock: Bound the storage price and the genesis total stake

**Motivation and proposal:** [PR #623](https://github.com/logos-co/logos-lips/pull/623)

## Change log

| **Revision** | **Description** | **Date** |
| --- | --- | --- |
| v1 | Initial RFC | 2026-12-21 |
| v2 | From review: item 3 of Initial Epoch State and its revision row end at the clamp, the open difference names `consensus_excluded_keys` alone, the genesis clamp counts as met at `1c138b0`, and Node status and Implementation link [logos-blockchain#4523](https://github.com/logos-blockchain/logos-blockchain/pull/4523) | 2026-12-21 |

## Reviewer Orientation

Read the PR's Motivation first. Two bounds that the node keeps, and that other specifications rely on, each gain a rule. [Storage Markets](../storage-markets.md#state-variables) bounds the storage price by $`\lceil 10^{19} \cdot (1 + \alpha) \rceil`$, and relies on [Era Parameters](../bedrock-eras.md#era-parameters) to keep that bound within the `uint64` of the price: Bedrock Eras gains that record rule. The lottery divides by the total stake estimate $`D`$, which [Total Stake Inference](../cryptarchia-total-stake-inference.md#algorithm) keeps at least 1 at every update: the [Initial Epoch State](../bedrock-genesis-block.md#initial-epoch-state) of Genesis keeps the first estimate at least 1 as well. The two changes are independent. Each has one subsection in [Discussion](#discussion) and one in [Details](#details), under the same name.

| # | Priority | Document / Change | What to look for |
| --- | --- | --- | --- |
| 1 | High | **Start here**: [Storage price bound](#1-storage-price-bound), [Bedrock Eras](#affected-specifications) | the rule against the argument of [State Variables](../storage-markets.md#state-variables); the largest $`\alpha`$ it allows, about 0.8447 |
| 2 | Medium | [Genesis total stake](#2-genesis-total-stake), [Bedrock Genesis Block](#affected-specifications) | the clamp at 1, the one the inference applies |

# Discussion

## Source of the change

The node enforces Clippy's `arithmetic_side_effects` lint, under which each operation states what keeps it in range. Two of those bounds need a rule in the specifications, which this RFC adds.

## 1. Storage price bound

[State Variables](../storage-markets.md#state-variables) of Storage Markets shows that a `uint64` holds each of its state variables. For the price, a transaction of timeframe $s$ paid at least $`P_{\text{storage}}(s)`$ out of a balance of at most the maximum supply of $`10^{19}`$ LEPTA, and an update multiplies the price by at most $`1 + \alpha`$, rounded up. The price therefore stays at most $`\lceil 10^{19} \cdot (1 + \alpha) \rceil`$, "which [Era Parameters](../bedrock-eras.md#era-parameters) keeps at most $`2^{64}-1`$".

Era Parameters requires each ratio of `storage_market` to lie strictly between 0 and 1. For an $`\alpha`$ above $`(2^{64} - 1 - 10^{19}) / 10^{19}`$, about 0.8447, the bound passes $`2^{64}-1`$, and it nears $`2 \cdot 10^{19}`$ as $`\alpha`$ nears 1.

The rule: in every record, $`\lceil S_{cap} \cdot (1 + \alpha) \rceil`$ is at most $`2^{64}-1`$, with $`S_{cap}`$ the maximum supply of [Parameters](../block-rewards.md#parameters), $`10^{19}`$ LEPTA, and $`\alpha`$ the `max_adjustment_factor` of `storage_market`. It names $`S_{cap}`$, as the rule on `block_rewards` does, and Storage Markets uses its value.

- $`2^{64}-1`$ is an integer, so the rule holds exactly when $`S_{cap} \cdot (\alpha_d + \alpha_n) \le (2^{64}-1) \cdot \alpha_d`$, with $`\alpha = \alpha_n / \alpha_d`$ as the record gives it. The node computes $`\lceil S_{cap} \cdot (\alpha_d + \alpha_n) / \alpha_d \rceil`$ in 128 bits and compares it with $`2^{64}-1`$.
- At $`S_{cap} = 10^{19}`$, the rule allows an $`\alpha`$ up to 0.8446744073709551615. Of the ratios over 100, 84/100 meets it and 85/100 exceeds it.
- The reference value $`\alpha = 1/8`$ gives a bound of $`1.125 \cdot 10^{19}`$.

[RFC-609](https://github.com/logos-co/logos-lips/pull/609) caps each price update at `U64_MAX`. Under this rule, every price of a valid record is at most $`\lceil S_{cap} \cdot (1 + \alpha) \rceil`$, so the argument of State Variables holds as written and the cap of RFC-609 serves as a safety net. The two RFCs are independent.

## 2. Genesis total stake

[Initial Epoch State](../bedrock-genesis-block.md#initial-epoch-state) sets $`D`$ to the total of the tokens distributed at genesis, the amounts of the `SDP_DECLARE` Operations included, leaving out the notes of the keys in `consensus_excluded_keys`. That total is 0 when the distribution and the declarations add up to 0, or when every initial note belongs to an excluded key. The lottery values $`t_0`$ and $`t_1`$ of [Lottery Approximation](../cryptarchia-proof-of-leadership.md#lottery-approximation) divide by $`D`$ and $`D^2`$.

[Total Stake Inference](../cryptarchia-total-stake-inference.md#algorithm) returns `max(new_total_stake_estimate, 1)`, so every estimate it computes is at least 1. The first estimate takes the same clamp: it is the larger of 1 and the total at genesis.

## Compatibility

The devnet, testnet and standalone deployment templates and the node's era schedule set $`\alpha = 1/8`$, which meets the rule of [Storage price bound](#1-storage-price-bound). A genesis with a positive total keeps its $`D`$. Every encoding and digest stays as it is.

## Node status

At logos-blockchain master `1c138b0`:

- The deployment accepts every $`\alpha`$ strictly between 0 and 1, and the price update caps the price at `u64::MAX`, as RFC-609 specifies. [logos-blockchain#4523](https://github.com/logos-blockchain/logos-blockchain/pull/4523) refuses, when the deployment loads, an era whose $`\lceil S_{cap} \cdot (1 + \alpha) \rceil`$ exceeds `u64::MAX`, with $`S_{cap}`$ the supply cap of the genesis (`storage_price_fits` in `nodes/node/binary/src/config/deployment/mod.rs`). Its test accepts $`\alpha`$ = 84/100 and refuses 85/100.
- The ledger sets the genesis $`D`$ to the larger of 1 and the total, as the rule of [Genesis total stake](#2-genesis-total-stake) requires (`genesis_total_stake` in `ledger/src/cryptarchia/mod.rs`). [logos-blockchain#4523](https://github.com/logos-blockchain/logos-blockchain/pull/4523) holds the total stake in a `NonZeroU64`, from the genesis estimate through the inference to the lottery values, so its type states the clamp.

## Differences this RFC leaves open

- The node's $`D`$ counts the notes of every key, as `consensus_excluded_keys` of [Genesis Parameters](../bedrock-genesis-block.md#genesis-parameters) is yet to reach its `GenesisParameters` (`core/src/mantle/transactions/genesis_tx.rs`). The difference predates this RFC, and needs its own, with the node change.

# Details

## 1. Storage price bound

[Era Parameters](../bedrock-eras.md#era-parameters), after the rule on the number of slots of an epoch times `max_transactions_size`:

> In every record, $`\lceil S_{cap} \cdot (1 + \alpha) \rceil`$ is at most $`2^{64}-1`$, with $`S_{cap}`$ of [Parameters](../block-rewards.md#parameters) and $`\alpha`$ the `max_adjustment_factor` of `storage_market`. Otherwise the storage price, which [State Variables](../storage-markets.md#state-variables) bounds by that value, can exceed the `uint64` that holds it.

## 2. Genesis total stake

[Initial Epoch State](../bedrock-genesis-block.md#initial-epoch-state) of Bedrock Genesis Block:

```diff
-3. $`D`$: The initial estimate of total stake is the total of the tokens distributed at genesis, the amounts of the `SDP_DECLARE` Operations included, leaving out the notes of the keys in [`consensus_excluded_keys`](#genesis-parameters).
+3. $`D`$: The initial estimate of total stake is the larger of 1 and the total of the tokens distributed at genesis, the amounts of the `SDP_DECLARE` Operations included, leaving out the notes of the keys in [`consensus_excluded_keys`](#genesis-parameters).
```

## Chores

- Revision-history rows added to Bedrock Eras and Bedrock Genesis Block.

# Implementation

- [ ] Refuse, when the deployment loads, an era whose $`\lceil S_{cap} \cdot (1 + \alpha) \rceil`$ exceeds `u64::MAX` (`storage_price_fits` in `nodes/node/binary/src/config/deployment/mod.rs`), from [logos-blockchain#4523](https://github.com/logos-blockchain/logos-blockchain/pull/4523)
- [x] Keep the genesis $`D`$ at least 1 (`genesis_total_stake` in `ledger/src/cryptarchia/mod.rs`), met at master `1c138b0`; [logos-blockchain#4523](https://github.com/logos-blockchain/logos-blockchain/pull/4523) also holds the total stake in a `NonZeroU64`, as a node detail
- [ ] Verify the implementation matches this specification

# Affected Specifications

| Specification | Status | Note |
| --- | --- | --- |
| [Bedrock Eras](../bedrock-eras.md) | Modified | Revision 1.4.1: storage price bound |
| [Bedrock Genesis Block](../bedrock-genesis-block.md) | Modified | Revision 1.6.1: genesis total stake at least 1 |
