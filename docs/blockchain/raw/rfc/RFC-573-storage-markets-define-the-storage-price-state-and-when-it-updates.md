# [RFC] Storage-Markets: Define the storage price state and when it updates

**Motivation and proposal:** [PR #573](https://github.com/logos-co/logos-lips/pull/573)

## Change log

| **Revision** | **Description** | **Date** |
| --- | --- | --- |
| v1 | Initial RFC | 2026-12-01 |

## Reviewer Orientation

Read the PR's Motivation first.

| # | Priority | Document / Change | What to look for |
| --- | --- | --- | --- |
| 1 | Critical | **Start here**: [Storage Markets](#affected-specifications), [when the update runs](#1-the-update-runs-at-the-first-block-of-an-epoch) | the update block, the blocks tallied, the epochs without a block |
| 2 | Critical | [Block Construction, Validation and Execution](#affected-specifications), [the Block Execution steps](#2-block-execution) | the update before the transactions, the usage added after them |
| 3 | High | [Storage Markets](#affected-specifications), [types and bounds](#3-types-and-bounds) | the bound on the price, and the 128-bit intermediates |
| 4 | Medium | [Bedrock Genesis Block](#affected-specifications), [Genesis values](#4-genesis-values) | the three initial values |

# Discussion

## The first block of an epoch runs the update

The price of a timeframe must be the same for every transaction of that timeframe, at every node. The update therefore runs at the first block of an epoch, before its transactions: a node recognizes that block from its slot and the slot of its parent alone, so every node applies the new price from the same block. The node does this: `LedgerState::update_epoch_state` in `ledger/src/cryptarchia/mod.rs`, called from `try_apply_header` before any transaction is applied, calls `update_storage_market` when the slot of the block lies in a later epoch than the slot of its parent, and resets `storage_gas_consumed_in_epoch` to `0`.

The usage of a timeframe is a running total kept in the state of each block. Each block adds its storage gas once its transactions have run (`LedgerState::try_finish_block` in `ledger/src/lib.rs`, through `add_storage_gas_consumed`). The tally of a timeframe is then the storage gas of the blocks of that timeframe on the chain of the block that runs the update, which keeps two forks apart, and the update reads a single value.

## Epochs without a block

When a block follows its parent by more than one epoch, the update runs once per elapsed timeframe, the first with the usage the chain accumulated and each later one with a usage of `0`. The node does this in the third case of `update_epoch_state`, looping over the skipped epochs. An epoch without a block is a timeframe in which nothing was stored, so the price after an idle period depends only on the number of epochs it lasted, and the usage EMA decays as it would over epochs with blocks that store nothing. The cost is one run of the update per skipped epoch, a handful of integer operations each.

## Types and bounds

The price is a `TokenValue`, the type Mantle charges it as, and the usage and the usage EMA are `uint64` counts of storage gas, as in the node (`GasPrice` and `Gas`, both wrapping a `u64`, in `core/src/mantle/gas.rs`). Each value is bounded within its type from rules that already hold, so no cap is needed:

- the usage of an epoch is below $`2^{41}`$ from the epoch length and `MAX_BLOCK_SIZE`;
- the usage EMA is at most the larger of the usage and its previous value;
- the price rises only after a timeframe in which some transaction paid at least the price for its storage, out of a balance of at most the $`10^{19}`$ LEPTA supply, and an update multiplies it by at most $`9/8`$, so the price stays at or below $`1.125 \cdot 10^{19} < 2^{64}`$.

The reference code computes on unsigned 128-bit integers, as `update_storage_market` does: each product multiplies two `uint64` values, such as the previous price by the usage, which a `uint64` cannot hold. Since every value fits its type, checked arithmetic never fails in the update, and the node's conversion of the results back to `u64` (`as Value`) never truncates.

## Genesis values

Genesis sets the price to $`P_{\text{storage}}(0)`$ and the usage EMA to $`T_{\text{RA}}(-1) = 0`$, the values of the Protocol Constants, and the usage of epoch 0 to `0`. The Genesis Mantle Transaction is accounted as costing no gas, so it adds nothing to that usage. The node initializes `storage_gas_ema` and `storage_gas_consumed_in_epoch` to `0` and `storage_gas_price` to the initial price when it builds the Genesis ledger state (`ledger/src/cryptarchia/mod.rs`), and applies no `add_storage_gas_consumed` for the Genesis transaction (`LedgerState::from_genesis_tx` in `ledger/src/lib.rs`).

## Revision numbers

The node already behaves as the three specifications read with this change, so each takes a patch bump: Storage Markets 1.3.1, Block Construction, Validation and Execution 1.5.1, Bedrock Genesis Block 1.4.1.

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

The State Variables table gains a type column and a Genesis value column, and a third row:

| Symbol | Name | Type | Value at Genesis |
| --- | --- | --- | --- |
| $`P_{\text{storage}}(s)`$ | Price Per Logos Blockchain Storage Gas | `TokenValue` | $`P_{\text{storage}}(0)`$ |
| $`T_{\text{RA}}(s)`$ | Usage EMA | `uint64` | $`T_{\text{RA}}(-1) = 0`$ |
| $`C_{\text{usage}}(s)`$ | Timeframe Usage | `uint64` | $`0`$ |

The price row names it the `permanent_storage_gas_price` that [Mantle Validation](../bedrock-mantle.md#validation) charges. A list under the table gives the bound of each value, as in [the Discussion](#types-and-bounds). After the reference code of [Implementation](../storage-markets.md#implementation), one paragraph states that it computes on unsigned 128-bit integers and that every intermediate value fits.

## 4. Genesis values

[Mantle Ledger Initialization](../bedrock-genesis-block.md#mantle-ledger-initialization) initializes the state of the Permanent Storage market: the price to $`P_{\text{storage}}(0)`$, the usage EMA to $`T_{\text{RA}}(-1) = 0`$ and the usage of epoch 0 to `0`, linking [State Variables](../storage-markets.md#state-variables). State Variables states that the Genesis Mantle Transaction, accounted as costing no gas, adds nothing to $`C_{\text{usage}}(0)`$.

## Chores

- Storage Markets revision 1.3.1; Block Construction, Validation and Execution revision 1.5.1; Bedrock Genesis Block revision 1.4.1.

# Implementation

- [ ] No implementation required (specification-only change): the node keeps `storage_gas_price`, `storage_gas_ema` and `storage_gas_consumed_in_epoch` in `LedgerState` and updates them as specified (`ledger/src/cryptarchia/mod.rs`, `ledger/src/lib.rs`).
- [ ] Add a test applying a block whose parent lies two epochs earlier, checking that the price and the usage EMA equal two runs of `update_storage_market`, the second with a usage of `0`, and that the usage restarts at `0`.
- [ ] Verify the implementation matches this specification.

# Affected Specifications

| Specification | Status | Note |
| --- | --- | --- |
| [Storage Markets](../storage-markets.md) | Modified | Revision 1.3.1 |
| [Block Construction, Validation and Execution](../bedrock-block-construction.md) | Modified | Revision 1.5.1 |
| [Bedrock Genesis Block](../bedrock-genesis-block.md) | Modified | Revision 1.4.1 |
