# [RFC] Cryptarchia: Define the bytes the block size limit measures

**Motivation and proposal:** [PR #569](https://github.com/logos-co/logos-lips/pull/569)

## Change log

| **Revision** | **Description** | **Date** |
| --- | --- | --- |
| v1 | Initial RFC | 2026-12-01 |
| v2 | Replaced the author question on the fork digest with a statement of how the node's 32-byte fork digest relates to rule 2 and to PR #439; removed the Compatibility section | 2026-12-01 |

## Reviewer Orientation

| # | Priority | Document / Change | What to look for |
| --- | --- | --- | --- |
| 1 | Critical | **Start here**: [Cryptarchia Protocol](#affected-specifications), [rule 2](#1-the-operand-of-rule-2) | the sum counts each `SignedMantleTx` encoding and nothing else; the body wording agrees with rule 4 |
| 2 | Low | [Block Construction](#affected-specifications), [the `Block` sentence](#2-the-block-section-links-rule-2) | skim: one sentence pointing at rule 2 |

# Discussion

## What is measured

Rule 2 measures each transaction by the bytes of its own `SignedMantleTx` encoding and adds them up. The count of the list is not part of the sum, so the limit is the same whatever framing carries a block: the count of a stored block, the length prefix of a network message, or none. The header and the uncle headers are outside the limit; `MAX_UNCLES` bounds the uncle headers and `MAX_BLOCK_TXS` the number of transactions, so the count adds at most a fixed number of bytes that no limit needs to cover.

A leader fills a block by adding transactions one at a time. With this measure, it adds the size of each transaction to a running total and stops before the total passes `MAX_BLOCK_SIZE`. Every node computes the same total from the transactions alone.

## The reference node already measures this sum

The node counts the same bytes on every path:

- the ledger, while it applies a block, adds `storage_size()` of each transaction and rejects the block with `TransactionsTooLarge` once the total passes `max_transactions_size` (`try_apply_block_transactions` in `ledger/src/lib.rs`);
- `storage_size()` of a signed transaction is its canonical encoded length (`SignedOps` in `core/src/mantle/transactions/tx_list/signed_ops.rs`);
- block creation and decoding apply the same sum (`Block::validate_total_transactions_size` in `core/src/block/mod.rs`), whose `BlockLimits` documents `max_transactions_size` as "the most bytes a block's transactions may take in their canonical encoding, their count aside";
- the leader selects transactions under the same sum (`txs_for_block` in `services/chain/chain-leader/src/lib.rs`);
- `max_transactions_size` is 2,097,152 bytes in the era schedule (`nodes/node/binary/src/config/deployment/era/schedule/0.yaml`), the value of `MAX_BLOCK_SIZE`.

So the change is a specification-only clarification, and the two specifications take a patch revision.

The node's `SignedMantleTx` encoding begins with a 32-byte fork digest (`OpRefs` in `core/src/mantle/transactions/tx_list/op_refs.rs`), which the Mantle Transaction Encoding of this base does not carry and the era-based versioning RFC ([PR #439](https://github.com/logos-co/logos-lips/pull/439)) adds as the first field of `MantleTx`. Rule 2 measures the `SignedMantleTx` encoding whatever fields it holds, so the node and the specification count the same bytes once that field is specified, with no change to rule 2.

# Details

## 1. The operand of rule 2

Rule 2 of [Block Header Validation](../cryptarchia-protocol.md#block-header-validation) defines `bytes(transactions)` as a sum over the transactions of the block, each measured by its encoding from [Mantle Transaction Encoding](../bedrock-mantle-encoding.md#signed-mantle-tx). It speaks of the transactions of the block body, as rule 4 defines the body as the uncle headers and the transactions.

```diff
 2. bytes(transactions) <= MAX_BLOCK_SIZE
-  Ensure the block body, i.e. the serialized sequence of transactions, does
-  not exceed the maximum allowed size. The header is not part of the body and
-  does not count towards this limit.
+  Ensure the transactions of the block body do not exceed the maximum allowed
+  size. Their size is bytes(transactions) = sum(bytes(tx) for tx in
+  transactions), where bytes(tx) is the length in bytes of the SignedMantleTx
+  encoding of tx. Each transaction counts for the bytes of its own encoding,
+  so a leader can add up the sizes of the transactions as it selects them, and
+  the measure is the same whatever framing carries the block over the network
+  or in storage. The header and the uncle headers do not count towards this
+  limit; the uncle headers are bounded by MAX_UNCLES.
```

The `MAX_BLOCK_SIZE` row of the [Constants](../cryptarchia-protocol.md#constants) table describes the same quantity:

```diff
-| MAX_BLOCK_SIZE | max block size | The maximum size of the block body (not including the header) | 2 MiB (2,097,152 bytes) |
+| MAX_BLOCK_SIZE | max block size | The maximum size of the transactions of the block body, measured as in rule 2 of Block Header Validation | 2 MiB (2,097,152 bytes) |
```

The Cryptarchia Protocol revision is 1.3.3.

## 2. The `Block` section links rule 2

The closing paragraph of [Block](../bedrock-block-construction.md#block) states what `MAX_BLOCK_SIZE` bounds and points at rule 2 for the measure. Its first sentence reads:

```markdown
As with the header, `uncle_headers` does not count towards `MAX_BLOCK_SIZE`,
which bounds the `transactions` of the block body only: the sum of the lengths
of their `SignedMantleTx` encodings, as rule 2 of Block Header Validation
measures it.
```

The Block Construction revision is 1.5.1.

# Implementation

- [ ] No implementation change: the node already measures the sum of the canonical encodings of the transactions of a block (see [The reference node already measures this sum](#the-reference-node-already-measures-this-sum)).
- [ ] Add a ledger test that a block whose transactions take exactly `max_transactions_size` bytes is accepted, next to `a_block_is_held_to_the_transaction_limits_of_its_era` in `ledger/src/lib.rs`, which checks one byte less.
- [ ] Verify the implementation matches this specification.

# Affected Specifications

| Specification | Status | Note |
| --- | --- | --- |
| [Cryptarchia Protocol](../cryptarchia-protocol.md) | Modified | Revision 1.3.3 |
| [Block Construction, Validation and Execution](../bedrock-block-construction.md) | Modified | Revision 1.5.1 |
