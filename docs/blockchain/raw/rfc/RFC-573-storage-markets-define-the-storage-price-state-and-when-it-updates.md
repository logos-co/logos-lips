# [RFC] Storage-Markets: Define the storage price state and when it updates

**Motivation and proposal:** [PR #573](https://github.com/logos-co/logos-lips/pull/573)

## Change log

| **Revision** | **Description** | **Date** |
| --- | --- | --- |
| v1 | Initial RFC | 2026-12-01 |
| v2 | Discussion states that the node starts the Genesis price at the `storage_gas_price` of its Genesis inscription, and Implementation gains the task starting it at $`P_{\text{storage}}(0)`$. The usage bound says that the storage gas of a transaction is its encoded size. The Genesis value column of the State Variables table is replaced with one sentence. The revision numbers stay only in Affected Specifications, and the Chores section is removed | 2026-12-01 |
| v3 | Discussion states that the Genesis inscription of the node carries $`P_{\text{storage}}(0)`$, and the implementation task starting the Genesis at that price is removed | 2026-12-01 |
| v4 | The bound of the usage reads the number of slots of the epoch and the `MAX_BLOCK_SIZE` of its era, and Bedrock Eras keeps their product below $`2^{64}`$. The bound of the price reads the $`\alpha`$ of the era, which the era rule of [PR #603](https://github.com/logos-co/logos-lips/pull/603) limits | 2026-12-15 |

## Reviewer Orientation

Read the PR's Motivation first.

| # | Priority | Document / Change | What to look for |
| --- | --- | --- | --- |
| 1 | Critical | **Start here**: [Storage Markets](#affected-specifications), [when the update runs](#1-the-update-runs-at-the-first-block-of-an-epoch) | the update block, the blocks tallied, the epochs without a block |
| 2 | Critical | [Block Construction, Validation and Execution](#affected-specifications), [the Block Execution steps](#2-block-execution) | the update before the transactions, the usage added after them |
| 3 | High | [Storage Markets](#affected-specifications), [types and bounds](#3-types-and-bounds) | the bounds on the usage and the price under the values of the era, and the 128-bit intermediates |
| 4 | Medium | [Bedrock Genesis Block](#affected-specifications), [Genesis values](#4-genesis-values) | the three initial values |
| 5 | Medium | [Bedrock Eras](#affected-specifications), [era rule](#5-era-rule) | the bound on the epoch length times `max_transactions_size` |

# Discussion

## The first block of an epoch runs the update

The price of a timeframe must be the same for every transaction of that timeframe, at every node. The update therefore runs at the first block of an epoch, before its transactions: a node recognizes that block from its slot and the slot of its parent alone, so every node applies the new price from the same block. The node does this: `LedgerState::update_epoch_state` in `ledger/src/cryptarchia/mod.rs`, called from `try_apply_header` before any transaction is applied, calls `update_storage_market` when the slot of the block lies in a later epoch than the slot of its parent, and resets `storage_gas_consumed_in_epoch` to `0`.

The usage of a timeframe is a running total kept in the state of each block. Each block adds its storage gas once its transactions have run (`LedgerState::try_finish_block` in `ledger/src/lib.rs`, through `add_storage_gas_consumed`). The tally of a timeframe is then the storage gas of the blocks of that timeframe on the chain of the block that runs the update, which keeps two forks apart, and the update reads a single value.

## Epochs without a block

When a block follows its parent by more than one epoch, the update runs once per elapsed timeframe, the first with the usage the chain accumulated and each later one with a usage of `0`. The node does this in the third case of `update_epoch_state`, looping over the skipped epochs. An epoch without a block is a timeframe in which nothing was stored, so the price after an idle period depends only on the number of epochs it lasted, and the usage EMA decays as it would over epochs with blocks that store nothing. The cost is one run of the update per skipped epoch, a handful of integer operations each.

## Types and bounds

The price is a `TokenValue`, the type Mantle charges it as, and the usage and the usage EMA are `uint64` counts of storage gas, as in the node (`GasPrice` and `Gas`, both wrapping a `u64`, in `core/src/mantle/gas.rs`). Each value is bounded within its type, so no cap is needed. An era record sets the epoch length, `MAX_BLOCK_SIZE` and $`\alpha`$ without changing any specification, so each bound reads the values of the era and holds for every value the era rules allow:

- the usage of an epoch is at most the number of slots of the epoch times the `MAX_BLOCK_SIZE` of its era, the storage gas of a transaction being the size of its encoding ([Mantle Transaction Fee](../bedrock-mantle.md#mantle-transaction-fee)), and an era rule keeps that product below $`2^{64}`$;
- the usage EMA is at most the larger of the usage and its previous value;
- the price rises only after a timeframe in which some transaction paid at least the price for its storage, out of a balance of at most the $`10^{19}`$ LEPTA supply, and an update multiplies it by at most $`1 + \alpha`$, so the price stays at or below $`\lceil 10^{19} \cdot (1 + \alpha) \rceil`$, which the era rule of [PR #603](https://github.com/logos-co/logos-lips/pull/603), $`S_{cap} \cdot (1 + \alpha) \le 2^{64}-1`$, keeps within a `TokenValue`.

The reference code computes on unsigned 128-bit integers, as `update_storage_market` does: each product multiplies two `uint64` values, such as the previous price by the usage, which a `uint64` cannot hold. Since every value fits its type, checked arithmetic never fails in the update, and the node's conversion of the results back to `u64` (`as Value`) never truncates.

## Genesis values

Genesis sets the price to $`P_{\text{storage}}(0)`$ and the usage EMA to $`T_{\text{RA}}(-1) = 0`$, the values of the Protocol Constants, and the usage of epoch 0 to `0`. The Genesis Mantle Transaction is accounted as costing no gas, so it adds nothing to that usage. The node initializes `storage_gas_ema` and `storage_gas_consumed_in_epoch` to `0` when it builds the Genesis ledger state (`CryptarchiaLedger::from_commitments` in `ledger/src/cryptarchia/mod.rs`), and applies no `add_storage_gas_consumed` for the Genesis transaction (`LedgerState::from_genesis_tx` in `ledger/src/lib.rs`).

The node takes the initial price from the `storage_gas_price` of the Genesis parameters it inscribes (`GenesisParameters` in `core/src/mantle/transactions/genesis_tx.rs`), and its deployment inscriptions (`deployment/ceremony/genesis/*/inscribe.yaml`) carry $`P_{\text{storage}}(0) = 8 \cdot 10^{5}`$ LEPTA per Permanent Storage Gas, the Protocol Constant the specification fixes.

The node already behaves as the four specifications read with this change, the Genesis value of the price included, so each takes a patch bump.

# Details

## 1. The update runs at the first block of an epoch

[State Variables](../storage-markets.md#state-variables) states that the price, the usage EMA and the usage of the current timeframe are consensus state, kept in the ledger state each block leaves, as the block reward stocks are, and that:

- each block adds the Logos Blockchain Storage Gas of its transactions to $`C_{\text{usage}}`$ once they have run;
- the [Price Update Algorithm](../storage-markets.md#price-update-algorithm) runs at the first block of an epoch, before its transactions;
- for a block of epoch $e$ whose parent belongs to epoch $s < e$, it runs for each timeframe from $s$ to $e-1$ in order, each run starting from the result of the previous one, the run for $s$ with the usage the chain accumulated and every later run with a usage of $`0`$, after which $`C_{\text{usage}}`$ restarts at $`0`$.

The Price Update Algorithm opens with "For each timeframe $s$, at the block defined in State Variables", and its Tally Usage step defines $`\mathcal{B}_s`$ as the set of transactions of the blocks of timeframe $s$ on the chain of the block that runs the update.

## 2. Block Execution

In [Block Execution](../bedrock-block-construction.md#block-execution):

- step 1, at the first block of an epoch, also updates the price per Logos Blockchain Storage Gas and the usage EMA for each timeframe elapsed since the parent;
- step 4 also adds the Logos Blockchain Storage Gas of the transactions of the block to the usage of its timeframe;
- the sentence listing what steps 1 and 2 read adds the state of the Storage Markets; the two steps read no transaction of the block.

## 3. Types and bounds

The State Variables table gains a type column and a third row:

| Symbol | Name | Type |
| --- | --- | --- |
| $`P_{\text{storage}}(s)`$ | Price Per Logos Blockchain Storage Gas | `TokenValue` |
| $`T_{\text{RA}}(s)`$ | Usage EMA | `uint64` |
| $`C_{\text{usage}}(s)`$ | Timeframe Usage | `uint64` |

The price row names it the `permanent_storage_gas_price` that [Mantle Validation](../bedrock-mantle.md#validation) charges. A list under the table gives the bound of each value, as in [the Discussion](#types-and-bounds); the bound of the usage states that the Logos Blockchain Storage Gas of a transaction is the size of its encoding ([Mantle Transaction Fee](../bedrock-mantle.md#mantle-transaction-fee)). The bound of the usage is the number of slots of epoch $s$ times the `MAX_BLOCK_SIZE` of its era, and the bound of the price is $`\lceil 10^{19} \cdot (1 + \alpha) \rceil`$ with the $`\alpha`$ of the era of timeframe $s$, each kept within its type by [Era Parameters](../bedrock-eras.md#era-parameters). After the reference code of [Implementation](../storage-markets.md#implementation), one paragraph states that it computes on unsigned 128-bit integers and that every intermediate value fits.

## 4. Genesis values

[Mantle Ledger Initialization](../bedrock-genesis-block.md#mantle-ledger-initialization) initializes the state of the Permanent Storage market: the price to $`P_{\text{storage}}(0)`$, the usage EMA to $`T_{\text{RA}}(-1) = 0`$ and the usage of epoch 0 to `0`, linking [State Variables](../storage-markets.md#state-variables). State Variables states in one sentence that Genesis sets the price to $`P_{\text{storage}}(0)`$ and the usage EMA to $`T_{\text{RA}}(-1)`$, both Protocol Constants, and the usage to `0`, and that the Genesis Mantle Transaction, accounted as costing no gas, adds nothing to $`C_{\text{usage}}(0)`$.

## 5. Era rule

[Era Parameters](../bedrock-eras.md#era-parameters) gains a rule after the one on the largest block:

> In every record, the number of slots of an epoch, `epoch_length` of [Era Boundaries](../bedrock-eras.md#era-boundaries), times `max_transactions_size` is below $`2^{64}`$. Otherwise the storage gas of an epoch can exceed the `uint64` Timeframe Usage of [State Variables](../storage-markets.md#state-variables).

The bound of the price relies on the rule of [PR #603](https://github.com/logos-co/logos-lips/pull/603) in the same section, $`S_{cap} \cdot (1 + \alpha) \le 2^{64}-1`$.

# Implementation

- [ ] No implementation required (specification-only change): the node keeps `storage_gas_price`, `storage_gas_ema` and `storage_gas_consumed_in_epoch` in its ledger state, updates them as specified (`ledger/src/cryptarchia/mod.rs`, `ledger/src/lib.rs`) and starts the price at the $`P_{\text{storage}}(0)`$ its Genesis inscription carries.
- [ ] Add a test applying a block whose parent lies two epochs earlier, checking that the price and the usage EMA equal two runs of `update_storage_market`, the second with a usage of `0`, and that the usage restarts at `0`.
- [ ] Verify the implementation matches this specification.

# Affected Specifications

| Specification | Status | Note |
| --- | --- | --- |
| [Storage Markets](../storage-markets.md) | Modified | Revision 1.3.2 |
| [Block Construction, Validation and Execution](../bedrock-block-construction.md) | Modified | Revision 1.8.3 |
| [Bedrock Genesis Block](../bedrock-genesis-block.md) | Modified | Revision 1.5.3 |
| [Bedrock Eras](../bedrock-eras.md) | Modified | Revision 1.2.1 |
