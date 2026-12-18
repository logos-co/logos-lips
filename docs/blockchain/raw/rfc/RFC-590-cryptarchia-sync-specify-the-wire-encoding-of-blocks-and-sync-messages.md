# [RFC] Cryptarchia-Sync: Specify the wire encoding of blocks and sync messages

**Motivation and proposal:** [PR #590](https://github.com/logos-co/logos-lips/pull/590)

## Change log

| **Revision** | **Description** | **Date** |
| --- | --- | --- |
| v1 | Initial RFC | 2026-12-07 |
| v2 | A stream that closes without its closing message is a failed request; the size table bounds `FrameLength`; reason `1` of `DownloadBlocksFailure` means no starting block was found; the fixture task asks for several transactions. | 2026-12-08 |
| v4 | The block carries no signature, following Block Construction 1.5.0: it is the header, the uncle headers and the transactions, at most 2,098,525 bytes. The encodings are checked against node `f91398e`. | 2026-12-18 |

## Reviewer Orientation

| # | Priority | Document / Change | What to look for |
| --- | --- | --- | --- |
| 1 | Critical | **Start here** — [Block Construction](#block-encoding), [entry](#affected-specifications) | the block's fields and the 2-byte transaction count |
| 2 | Critical | **Start here** — [Bootstrapping & Synchronization](#sync-message-encoding), [entry](#affected-specifications) | the message tags, the frame, the order of `additional_blocks`, the size limits and the failure reasons |

# Discussion

## Source of the format

Every byte this RFC specifies is what the node sends today, at logos-blockchain commit `f91398e`. The new schema was checked against the node's codec fixtures in `consensus/cryptarchia-sync/src/fixtures.rs` and against its block fixture in `core/src/block/fixtures/mod.rs`. All fixtures matched byte for byte, and so did the largest sizes the node accepts: 258 bytes for a request, 49 for a tip response, and 1 byte plus the largest block for a blocks response. The node therefore needs no change.

## Size of the transactions

`MAX_BLOCK_SIZE` bounds the encoded transactions without their 2-byte count, as the node checks it. The size table in Block Construction states this through the term `t`.

## Open questions

- The reason code for "any other failure" is `255` in a tip failure and `2` in a blocks failure. This RFC keeps the node's values. A follow-up could make them the same.
- The limit of 5 additional blocks is now written three times in the sync specification. A named constant would give it one place.
- Bedrock Eras requires the largest block to fit "a synchronization message of at most 16 MiB". The sync specification does not define that limit. Its receivers check each message against that message's own largest size.

# Details

## Block encoding

[Canonical Encoding](../bedrock-block-construction.md#canonical-encoding) now covers the block as well as the proposal. The schema gains:

```diff
 Reference         = 16BYTE          ; REFERENCE_PREFIX_LENGTH bytes
+
+Block             = Header UncleHeaders Transactions
+Transactions      = TransactionCount *SignedMantleTx
+TransactionCount  = UINT16          ; MUST NOT exceed MAX_BLOCK_TXS
```

`SignedMantleTx` is that of [Mantle Transaction Encoding](../bedrock-mantle-encoding.md#signed-mantle-tx). The list rule gives `Transactions` a `UINT16` count. In the [Block](../bedrock-block-construction.md#block) class:

```diff
-    transactions: list[SignedMantleTx]       # up to MAX_BLOCK_SIZE
+    transactions: list[SignedMantleTx]       # 2-byte count + up to MAX_BLOCK_SIZE bytes
```

The size table gains a row, where `t` is the encoded size of the transactions without their count:

| Structure | Encoded size | Minimum | Maximum |
| --- | --- | --- | --- |
| `Block` | `274 + (1 + 274u) + (2 + t)` | 277 | 2,098,525 |

The maximum block is at `u = MAX_UNCLES` and `t = MAX_BLOCK_SIZE`, both values of the era of the block's slot.

## Sync message encoding

[Message Encoding](../cryptarchia-bootstr-sync.md#message-encoding) is a new subsection at the end of Downloading Blocks.

- A requester opens one stream per request and writes one request frame. The responder writes one `GetTipResponse`, or one `BlockResponse` per block followed by one `NoMoreBlock` or one `DownloadBlocksFailure`. Then it closes the stream.
- A requester treats a stream that closes before `NoMoreBlock` or `DownloadBlocksFailure` as a failed request.
- A frame is a `UINT32` length followed by exactly one message of that length.
- Each message starts with a one-byte tag:

  | Message | Tag | Payload |
  | --- | --- | --- |
  | `DownloadBlocksRequest` | `0` | target block, local tip, latest immutable block, `AdditionalBlocks` |
  | `GetTipRequest` | `1` | none |
  | `Tip` | `0` | tip ID, `Slot`, height as `UINT64` |
  | `GetTipFailure` | `1` | reason byte |
  | `BlockResponse` | `0` | `Block` |
  | `NoMoreBlock` | `1` | none |
  | `DownloadBlocksFailure` | `2` | reason byte, and the target block ID for reason `0` |

- `AdditionalBlocks` is a 1-byte count of at most 5 followed by block IDs in strictly increasing byte order. A responder rejects a list that is out of order or repeats an ID.
- A receiver rejects a frame whose length is over the largest size of the message it expects, before reading the rest. These sizes are 258 bytes for a request, 49 for a tip response, and 1 byte plus the largest `Block` of any era the node knows for a blocks response.
- The reasons for `GetTipFailure` are `0`, meaning the responder cannot serve requests yet, and `255`, meaning any other failure. The reasons for `DownloadBlocksFailure` are `0`, meaning the target block is unknown, `1`, meaning the responder finds no block in `known_blocks` to start the stream from, and `2`, meaning any other failure.

## Chores

- The `DownloadBlocksResponse` class lists a failure as a possible stream item, and its comment says the stream ends with `NoMoreBlock` or a failure.
- The sentence about rejecting requests links to the failure responses.

# Implementation

- [x] No node change expected: the node's block codec (`core/src/block/mod.rs`) and sync codec (`consensus/cryptarchia-sync/src/messages.rs`, `src/lib.rs`, `src/libp2p/messages.rs`, `src/libp2p/packing.rs`) already match this specification at `f91398e`
- [ ] Add a codec fixture for a block that carries uncle headers and multiple signed transactions of different encoded lengths
- [ ] Verify the implementation matches this specification

# Affected Specifications

| Specification | Status | Note |
| --- | --- | --- |
| [Block Construction, Validation and Execution](../bedrock-block-construction.md) | Modified | canonical encoding of a block |
| [Cryptarchia Bootstrapping & Synchronization](../cryptarchia-bootstr-sync.md) | Modified | encoding and framing of the sync messages |
