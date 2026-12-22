# BLOCK-CONSTRUCTION-VALIDATION-AND-EXECUTION

| Field | Value |
| --- | --- |
| Name | Block Construction, Validation and Execution |
| Slug | 93 |
| Status | raw |
| Category | Standards Track |
| Editor | Marcin Pawlowski <marcin@logos.co> |
| Contributors | Thomas Lavaur <thomaslavaur@logos.co>, Daniel Sanchez Quiros <danielsq@logos.co>, David Rusu <davidrusu@logos.co>, Álvaro Castro-Castilla <alvaro@logos.co>, Mehmet Gonen <mehmet@logos.co>, Filip Dimitrijevic <filip@logos.co> |

<!-- timeline:start -->

## Timeline

- **2026-05-27** — [`b7602ed`](https://github.com/logos-co/logos-lips/blob/b7602ed8a225d41ca0bfaaa432524dc84d2ded7e/docs/blockchain/raw/bedrock-v1.1-block-construction.md) — chore: move blockchain specs from notion to github
- **2026-05-18** — [`58b5698`](https://github.com/logos-co/logos-lips/blob/58b56988429f4d69a9e10a9fc118725e229e37c5/docs/blockchain/raw/bedrock-v1.1-block-construction.md) — chore(blockchain): migrate contributor emails to @logos.co (#338)
- **2026-02-09** — [`afd94c8`](https://github.com/logos-co/logos-lips/blob/afd94c8bc1420376ae9af7e14a4feb246f2ed621/docs/blockchain/raw/bedrock-v1.1-block-construction.md) — chore: add math support (#287)
- **2026-01-19** — [`f24e567`](https://github.com/logos-co/logos-lips/blob/f24e567d0b1e10c178bfa0c133495fe83b969b76/docs/blockchain/raw/bedrock-v1.1-block-construction.md) — Chore/updates mdbook (#262)
- **2026-01-16** — [`89f2ea8`](https://github.com/logos-co/logos-lips/blob/89f2ea89fc1d69ab238b63c7e6fb9e4203fd8529/docs/blockchain/raw/bedrock-v1.1-block-construction.md) — Chore/mdbook updates (#258)

<!-- timeline:end -->

# Revisions History

| **Version** | **Changes** | **Date** |
| --- | --- | --- |
| 1.0.0 | Initial revision. | 2025-12-03 |
| 1.1.0 | Removed `service_rewards` due to updated [SERVICE-REWARD-DISTRIBUTION-PROTOCOL](bedrock-service-reward-distribution.md). Extended the [Block Execution](#block-execution) logic with rewards distribution due to updated [SERVICE-REWARD-DISTRIBUTION-PROTOCOL](bedrock-service-reward-distribution.md). Removed **Block Samples** subsection of the [Batch verification of ZK proofs](#batch-verification-of-zk-proofs) from the [Annex](#annex). Reordered the [Block Execution](#block-execution) steps to enable immediate use of reward notes as inputs for transactions included in the proposal. | 2026-03-27 |
| 1.1.1 | [[RFC] Simplify Mantle Transaction and Refactor Ledger Operations](mantle-transaction-encoding/appendices/rfc-simplify-mantle-transaction-and-refactor-ledger-operations.md) | 2026-05-06 |
| 1.1.2 | Precise that the maximum block size applies to the block body only. | 2026-07-27 |
| 1.1.3 | Corrected `MAX_BLOCK_SIZE` to 2 MiB, to match the implementation. | 2026-08-05 |
| 1.2.0 | Added the `uncle_headers` field — the signed headers of the referenced uncles — to the [Proposal](#block-proposal) and to the newly defined [Block](#block), and replaced `block_root` with `body_root` in the [Header](#header), which commits to them, signatures included, as well as to the transactions. Due to updated [Cryptarchia Protocol](cryptarchia-v1-protocol.md) (uncle references). | 2026-08-06 |
| 1.2.1 | Precise the state each transaction of a block is validated against: the transactions are validated and executed one after the other in the order they appear, each against the state the preceding ones left, which makes block validity order-dependent. Precise that a block whose validation fails at any point is not executed at all. | 2026-08-24 |
| 1.3.0 | Compressed Block Proposal: 16-byte transaction reference prefixes and a variable-length `references` list, reducing the proposal from 34,574 bytes to at most 18,192. Added the [Canonical Encoding](#canonical-encoding) section. | 2026-08-18 |
| 1.4.0 | Reference resolution is specified in [Mempool](mempool.md#reference-resolution), which this document now links to instead of restating the procedure. Before reconstruction a proposal is checked only against the latest immutable block, the genesis slot, the block tree and its signature, as implemented, and Block Header Validation applies to the reconstructed block. Reconstruction checks the size of the resolved transactions before the body root. | 2026-10-21 |
| 1.5.0 | The `leader_voucher` is replaced with `reward_commitment` and `reward_value`: the PoL derives the commitment of the leader reward note and reveals only its value, a value differing from the computed reward condemns the block, and the commitment is inserted in the ledger at the end of the block execution. Channel and SDP withdrawals whose due slot is reached are released before the transactions. The PoL is bound to the header by its block ID and proven once the body is fixed: `leader_key`, the proposal and block signatures and the signatures of the uncle headers are removed, reducing the proposal to at most 17,752 bytes. An invalid proof of leadership condemns only the received copy, since the block ID does not cover the proof. A synchronized block is checked against its body root before its uncle entries and its transactions | 2026-11-06 |
| 1.6.0 | Block Proposal Validation checks every rule of Block Header Validation that reads no transactions before reconstruction, the parent's presence and the proof of leadership included. Reconstruction checks the size of the resolved transactions after the body root, and a block over `MAX_BLOCK_SIZE` is condemned. | 2026-11-17 |
| 1.6.1 | The document is published as `bedrock-block-construction.md`. Links to Mantle point to `bedrock-mantle.md`, links to `CHANNEL_WITHDRAW` to `bedrock-mantle-channels.md`, links to the SDP epoch finalization to `bedrock-service-declaration-protocol.md`, links to the Cryptarchia Protocol to `cryptarchia-protocol.md`, links to Bootstrapping and Synchronization to `cryptarchia-bootstr-sync.md` and links to Mantle Transaction Encoding to `bedrock-mantle-encoding.md` | 2026-11-25 |
| 1.7.0 | The leader reward note has `reward_public_key` as both its public key and its staking key. The ZkTransfers of a `ZK_CHANNEL_PROVE` are verified in the batch of the block, and each STF proof is verified alone under the current key of its ZK channel. The proof of leadership is a `Groth16Proof` | 2026-11-25 |
| 1.8.0 | Removed the `bedrock_version` header field and moved `slot` to the first header field ([Bedrock Eras](bedrock-eras.md)): the header is 296 bytes, a signed header 360, and the maximum proposal 18,187 bytes, which follows the `MAX_UNCLES` and `MAX_BLOCK_TXS` of the era of the block's slot. A block's total Execution Gas is a validation rule. | 2026-12-02 |
| 1.8.1 | The depth of the transaction Merkle tree is bound because its leaves are tagged `mantle_txhash` values, which holds only while every leaf is a tagged hash. Without the `bedrock_version` header field, the leader key and the signatures, the header and an uncle entry are 272 bytes and the maximum proposal 17,747 bytes | 2026-12-03 |
| 1.8.2 | `MAX_BLOCK_SIZE` bounds the sum of the lengths of the `SignedMantleTx` encodings of the transactions of a [Block](#block), as rule 1 of [Block Header Validation](cryptarchia-protocol.md#block-header-validation) measures them | 2026-12-01 |
| 1.8.3 | The first block of an epoch updates the storage price and the usage EMA before its transactions, and every block adds its storage gas to the usage of its timeframe once its transactions have run, as defined in [Storage Markets](storage-markets.md#state-variables) | 2026-12-01 |
| 1.9.0 | Added the `schedule_fingerprint` header field after `slot`, the schedule fingerprint the proposer reports ([Readiness](bedrock-eras.md#readiness)): the header and an uncle entry are 274 bytes, and the maximum proposal 17,757 bytes. | 2026-12-15 |
| 1.10.0 | Defined the canonical encoding of a block. | 2026-12-18 |
| 1.11.0 | A failed proof of a resolved transaction records no verdict against the block, and the node downloads the block in full. | 2026-12-21 |

# Introduction

In this document, we present the specification defining the construction of the block proposal, its validation, and execution. We define the block proposal construction that contains references to transactions (from the mempool) instead of a complete transaction to limit its length. The raw block body increases with the size of transactions it contains up to `MAX_BLOCK_SIZE`, which is 2 MiB and covers the transactions only, and the proposal compresses its size down to at most ≈17.8 kB (17,757 bytes), which saves the bandwidth necessary to broadcast new blocks.

# Overview

For the consensus protocol to make progress, a new **leader** is elected through the leader lottery. The new leader holds a note winning the lottery, and proves it with a proof of leadership (PoL) bound to the block it builds. The main objective of the leader is to construct a new block, hence becoming a **block builder,** and share it with other members of the network as a **block proposer**. The block must be correctly constructed; otherwise, it will be rejected by the consensus nodes who are validating every block. Only a block that validates in full modifies the state of the chain: the transactions it includes are interpreted by all nodes, one after the other in the order they appear, and the state of the chain is modified according to the instructions embedded in them.

## High-level Flow

Below, we present a high-level description of the block lifecycle. The main focus of this section is to build an intuition on the block construction, validation, and execution.

1. A leader is selected. The leader becomes a block builder.
2. The block builder **constructs** a block proposal.
   1. The block builder selects the latest block (parent) as the reference point for the chain state update.
   2. The block builder selects valid Mantle Transactions (as defined in [Mantle](bedrock-mantle.md)) from its mempool and includes references to them in the proposal.
   3. The block builder populates the block header of the block proposal.

3. The block proposer sends the block proposal to the Blend network.
4. The validators receive the block proposal.
5. The validators **validate** the block proposal.
   1. They validate the block header.
   2. They retrieve complete transactions from their mempool that are referred in the block.
   3. They validate each transaction included in the block, in the order the transactions appear, each against the state the preceding ones left.
   4. They check that the reward value of the header is the leader reward of the block.

6. The validators **execute** the block proposal.
   1. They execute the [**Service Reward Distribution Protocol**](bedrock-service-reward-distribution.md) to generate reward notes locally and include them in the ledger.
   2. They apply the channel and SDP withdrawals whose due slot is reached.
   3. They derive the new blockchain state from the previous one by executing transactions as defined in [Mantle](bedrock-mantle.md), in that same pass, adopting the result only once the whole block has validated.
   4. They insert the leader reward of the block in the ledger, as the note whose commitment is the `reward_commitment` of the block.
   5. They record the root of the commitment [Merkle Mountain Range](bedrock-mantle.md#commitment-merkle-mountain-range) (MMR) of every note set the block changed, and the eligible root.

# Constructions

## Hash

We are using two hashing algorithms that have the same output length of 256 bits (32 bytes) that are [Poseidon2 and Blake2b](common-cryptographic-components.md).

## Block Proposal

A block proposal, instead of containing complete Mantle Transactions of an unlimited size, contains short fixed-size references to the transactions. It also carries the full headers of the uncles it references, so that every node holding the block holds those headers as well. Its size therefore varies with both the number of referenced transactions and the number of referenced uncles: from 277 bytes, up to the maximum of 17,757 bytes at `MAX_BLOCK_TXS` references and `MAX_UNCLES` uncles. The indistinguishability of proposals required by the [Blend Protocol](blend-protocol.md) is provided at the message layer: every dispersed proposal is padded up to the maximum payload size `Max_Body_Length = 17757` bytes — set from the maximum proposal size — by [Payload Formatting](payload-formatting.md).

We define the following message structure:

```python
class Proposal:                              # 277..17757 bytes
    header: Header                           # 274 bytes
    uncle_headers: list[Header]              # 1 + u * 274 bytes, u <= MAX_UNCLES
    references: References                   # 2..16386 bytes (2-byte count + entries)
```

Where:

- `header` is the header of the proposal; defined below: [Header](#header).
- `uncle_headers` is a variable-size list carrying the full headers of the referenced uncles, with at most `MAX_UNCLES` entries. Each entry is an uncle block header as originally received with the uncle's own proposal, its Proof of Leadership bound to it. This list *is* the reference: the block ID ([Cryptarchia Protocol](cryptarchia-protocol.md#block-id)) of an uncle is derived from its carried header and is not recorded separately. It is serialized as a 1-byte little-endian element count followed by that many entries, and a decoder must reject a count exceeding `MAX_UNCLES`. Each entry is a fixed 274-byte header, so the list of carried headers parses unambiguously from its element count alone. The whole list is committed by `header.body_root` and therefore by the block ID, so no two blocks sharing an ID can differ in a carried header. The proposal length reveals how many uncles are referenced — proposal indistinguishability is provided by the message-layer padding of [Payload Formatting](payload-formatting.md), not by the encoding. The proposer chooses which uncles to reference according to [Uncle Selection](cryptarchia-protocol.md#uncle-selection), and every entry must satisfy the validity rules of [Uncle References](cryptarchia-protocol.md#uncle-references) or the block is rejected. The same list is carried over into the reconstructed [Block](#block), which is what makes every referenced uncle structurally available: those rules can be evaluated by any node holding the chain, including nodes bootstrapping from genesis that never receive the proposal.
- `references` is a variable-length list of up to `MAX_BLOCK_TXS` [references](#references) to transactions, each being a 16-byte (`REFERENCE_PREFIX_LENGTH`) prefix of the transaction hash defined in [Mantle Transaction](bedrock-mantle.md#mantle-transaction).

The proposal carries no padding of its own. Proposal indistinguishability is provided at the message layer: [Payload Formatting](payload-formatting.md#body) already mandates a fixed body length (`Max_Body_Length`) for every dispersed payload, with shorter messages padded with **random** data and the true length carried in `body_length`. An in-proposal zero-padded layout would duplicate that guarantee while charging every proposal the full `MAX_BLOCK_TXS` cost even when it references few transactions. The padding lies outside the proposal and is discarded via `body_length` on decapsulation, so no consensus meaning ever attaches to it.

Note that this makes the random-padding requirement of [Payload Formatting](payload-formatting.md#body) load-bearing for the first time. While the proposal was a constant size it always filled the body exactly and the padding path never fired for a real proposal. Implementations must pad with random data, not zeros, or the padding region will itself distinguish proposals by their reference count.

### Header

```python
class Header:                                   # 274 bytes
    slot: SlotNumber                            # 8 bytes
    schedule_fingerprint: ScheduleFingerprint   # 2 bytes
    parent_block: hash                          # 32 bytes
    body_root: hash                             # 32 bytes
    proof_of_leadership: ProofOfLeadership      # 200 bytes
```

Where:

- `slot` is the consensus slot number; the size of the `SlotNumber` type is 8 bytes.
- `schedule_fingerprint` is the schedule fingerprint the proposer reports ([Readiness](bedrock-eras.md#readiness)); the size of the `ScheduleFingerprint` type is 2 bytes.
- `parent_block` is the block ID ([Cryptarchia Protocol](cryptarchia-protocol.md)) of the parent block, validated and accepted by the block builder. It is used for the derivation of the eligible roots necessary for validating the PoL ([Eligible Sets](cryptarchia-proof-of-leadership.md#eligible-sets)); the size of the `hash` is 32 bytes.
- `body_root` is the commitment to the block body: both the carried `uncle_headers` and the transactions. It is computed as defined in step 3 of [Block Header Validation](cryptarchia-protocol.md#block-header-validation), which combines the serialized `uncle_headers` list with the root of the Merkle tree constructed from the **full** transaction hashes (defined in [Mantle Transaction](bedrock-mantle.md#mantle-transaction)), the same hashes used for constructing the `mempool_transactions` references list; the size of the `hash` is 32 bytes. Because that Merkle root is taken over the full hashes, `body_root` uniquely binds the proposal to a specific ordered transaction selection even when two transactions share the same `references` prefix, and it also binds the *number* of references; see [Binding of the reference list](#binding-of-the-reference-list). Since the block ID is taken over the header, committing the uncle headers here is what makes two blocks with the same ID carry the same content, differing at most in their proofs: the proof of leadership of their header and the Operation proofs of their transactions, which neither the block ID nor the transaction hashes cover ([Block ID](cryptarchia-protocol.md#block-id)).
- `proof_of_leadership` is the proof confirming that the header is produced by the leader; defined below: [Proof of Leadership](#proof-of-leadership).

### References

Each reference is a fixed-length prefix of the transaction hash rather than the full hash. The prefix length is the protocol parameter `REFERENCE_PREFIX_LENGTH = 16` bytes, and the prefix is taken by:

```python
REFERENCE_PREFIX_LENGTH = 16   # bytes

def prefix(hash_input: bytes, length: int) -> bytes:
    return hash_input[:length]
```

```python
class References:                            # 2..16386 bytes
    mempool_transactions: list[bytes]        # UINT16 count + len * REFERENCE_PREFIX_LENGTH
```

Where `mempool_transactions` is a variable-length list of up to `MAX_BLOCK_TXS` references to transactions, each being `prefix(mantle_txhash(tx), REFERENCE_PREFIX_LENGTH)` of the transaction hash defined in [Mantle Transaction](bedrock-mantle.md#mantle-transaction).

The list is not padded. As specified in [Canonical Encoding](#canonical-encoding), it is serialized as a 2-byte little-endian element count followed by that many `REFERENCE_PREFIX_LENGTH`-byte entries, so its encoded size is `2 + len(mempool_transactions) * REFERENCE_PREFIX_LENGTH` bytes — 2 bytes when the proposal references no transaction, and `2 + 1024 * 16 = 16386` bytes at `MAX_BLOCK_TXS`.

A decoder must reject a count greater than `MAX_BLOCK_TXS` **before** allocating for it or performing any mempool lookup, on every ingress path.

### Proof of Leadership

```python
class ProofOfLeadership:                     # 200 bytes
    proof: Groth16Proof                      # 128 bytes
    entropy_contribution: zkhash             # 32 bytes
    reward_commitment: NoteCommitment        # 32 bytes
    reward_value: TokenValue                 # 8 bytes
```

Where:

- `proof` is the proof confirming that the proposal is constructed by the leader. It is bound to the header by its public input `msg`, the block ID of the header reduced modulo $`p`$, which covers every field of the header but the proof, `body_root` included ([Linking the Proof of Leadership to a Block](cryptarchia-proof-of-leadership.md#linking-the-proof-of-leadership-to-a-block)); the size of the `Groth16Proof` type is 128 bytes (2 compressed $`\mathbb{G}_1`$and 1 compressed $`\mathbb{G}_2`$ BN256 elements).
- `entropy_contribution` is the output of the PoL contribution for Cryptarchia entropy; the size of the `zkhash` type is 32 bytes.
- `reward_commitment` is the commitment of the note paying the leader reward of the block ([Block Execution](#block-execution)), an output of the proof ([Leader Reward Note](cryptarchia-proof-of-leadership.md#leader-reward-note)); the size of the `NoteCommitment` type is 32 bytes.
- `reward_value` is the value of that note, a public input of the proof, which must be the leader reward of the block ([Block Proposal Validation](#block-proposal-validation)); the size of the `TokenValue` type is 8 bytes.

> **Field order.** The order above is the **wire** order, i.e. the order in which these fields are concatenated by [Canonical Encoding](#canonical-encoding). The `block_id` preimage in [Cryptarchia Protocol](cryptarchia-protocol.md#block-id) absorbs `reward_commitment` and `reward_value` before `entropy_contribution`, a *different* order, and leaves out `proof`, which is not unique. This is deliberate, not an inconsistency: `block_id` is a domain-separated enumeration of header fields rather than a re-serialization of the header, so the two orders are independent and both are normative. Changing either one changes a different thing — the wire format in the first case, block identity in the second.

## Canonical Encoding

This section defines the byte-level wire format of the block proposal and of the [block](#block). It follows the same conventions as the [Mantle Transaction Encoding](bedrock-mantle-encoding.md), in particular *"All multi-byte integers use little-endian encoding"* and *"Any lists are length-prefixed with fixed width uints"*, and reuses its primitive terminals rather than redefining them.

The encoding is canonical: every valid proposal and every valid block has exactly one byte representation, and every byte string decodes to at most one proposal or block. The following rules are normative.

1. All multi-byte integers are little-endian.
2. The fields of a structure are concatenated in the order in which they are declared, with no separators, no alignment padding, and no per-field framing.
3. A list is encoded as a fixed-width little-endian element count followed by that many elements, each encoded individually. The width is given per list below — a `UINT16` for `References` and for `Transactions`, a single byte for `UncleHeaders`, whose `MAX_UNCLES` bound one byte covers — following the [Mantle Transaction Encoding](bedrock-mantle-encoding.md) convention that lists are *"length-prefixed with fixed width uints"*. The count must not exceed the list's declared bound.
4. Decoding must consume the input exactly. A decoder must reject input that ends before the structure is complete, and must equally reject input with bytes remaining after it. Accepting trailing bytes would allow two distinct wire messages to decode to the same proposal, which is a parser differential and therefore a consensus-split risk.

```schema
Proposal          = Header UncleHeaders References

Header            = Slot ScheduleFingerprint ParentBlock BodyRoot ProofOfLeadership
Slot              = UINT64
ScheduleFingerprint = 2BYTE         ; the proposer's schedule fingerprint, see Readiness in Bedrock Eras
ParentBlock       = Hash32
BodyRoot          = Hash32

UncleHeaders      = UncleCount *Header
UncleCount        = Byte            ; MUST NOT exceed MAX_UNCLES

ProofOfLeadership = Groth16Proof EntropyContribution RewardCommitment RewardValue
EntropyContribution = FieldElement
RewardCommitment  = FieldElement
RewardValue       = UINT64

References        = ReferenceCount *Reference
ReferenceCount    = UINT16          ; MUST NOT exceed MAX_BLOCK_TXS
Reference         = 16BYTE          ; REFERENCE_PREFIX_LENGTH bytes

Block             = Header UncleHeaders Transactions
Transactions      = TransactionCount *SignedMantleTx
TransactionCount  = UINT16          ; MUST NOT exceed MAX_BLOCK_TXS
```

The terminals `Byte`, `UINT16`, `UINT64`, `Hash32`, `FieldElement` and `Groth16Proof` are those defined in [Mantle Transaction Encoding](bedrock-mantle-encoding.md#common-structures), and `SignedMantleTx` is that of [Signed Mantle Tx](bedrock-mantle-encoding.md#signed-mantle-tx). Note in particular that `FieldElement` is a little-endian BN254 field element, which fixes the byte order of `entropy_contribution` and `reward_commitment`.

This yields the following sizes, where `n` is the number of references, `u` the number of uncles, and `t` the encoded size of a block's transactions without their count:

| Structure | Encoded size | Minimum | Maximum |
| --- | --- | --- | --- |
| `Header` | `8 + 2 + 32 + 32 + 200` | 274 | 274 |
| `ProofOfLeadership` | `128 + 32 + 32 + 8` | 200 | 200 |
| `UncleHeaders` | `1 + 274u` | 1 | 1,097 |
| `References` | `2 + 16n` | 2 | 16,386 |
| `Proposal` | `274 + (1 + 274u) + (2 + 16n)` | 277 | 17,757 |
| `Block` | `274 + (1 + 274u) + (2 + t)` | 277 | 2,098,525 |

The maximum proposal, at `n = MAX_BLOCK_TXS` references and `u = MAX_UNCLES` uncles, is what [Payload Formatting](payload-formatting.md#body) uses as `Max_Body_Length`. The maximum block is at `u = MAX_UNCLES` and `t = MAX_BLOCK_SIZE`. `MAX_UNCLES`, `MAX_BLOCK_TXS` and `MAX_BLOCK_SIZE` are era parameters ([Era Parameters](bedrock-eras.md#era-parameters)), so each maximum is that of the era of the block's slot: 17,757 bytes for a proposal and 2,098,525 bytes for a block at `MAX_UNCLES = 4`, `MAX_BLOCK_TXS = 1024` and `MAX_BLOCK_SIZE = 2,097,152`.

## Block

A **block** is what a proposal becomes once its references have been resolved against the mempool, and it is the unit that nodes store, execute and serve to their peers — in particular over [Downloading Blocks](cryptarchia-bootstr-sync.md#downloading-blocks) during synchronization, where proposals are never transferred.

```python
class Block:
    header: Header                           # 274 bytes
    uncle_headers: list[Header]              # 1 + n × 274 bytes, n <= MAX_UNCLES
    transactions: list[SignedMantleTx]       # 2-byte count + up to MAX_BLOCK_SIZE bytes
```

Where:

- `header` is the header of the proposal the block was reconstructed from, unchanged; defined above: [Header](#header). Its Proof of Leadership is bound to it, so a node that receives the block without ever seeing the proposal, as happens during synchronization, checks step 8 of [Block Header Validation](cryptarchia-protocol.md#block-header-validation) from the header alone.
- `uncle_headers` is the list carried over verbatim from the proposal, defined above: [Block Proposal](#block-proposal). It is committed by `header.body_root`, so it cannot be altered, reordered or truncated without changing the block ID, and every entry must satisfy the validity rules of [Uncle References](cryptarchia-protocol.md#uncle-references) for the block to be valid.
- `transactions` is the sequence of Mantle Transactions resolved from `references` during [Block Proposal Reconstruction](#block-proposal-reconstruction).

The `uncle_headers` list is part of the block rather than only of the proposal because both [Block Header Validation](cryptarchia-protocol.md#block-header-validation) and the [Total Stake Inference](cryptarchia-protocol.md#total-stake-inference) need it. A node that obtained the chain by synchronizing from its peers — which transfers blocks, not proposals — would otherwise hold no record of the referenced uncles at all: it could not apply the validity rules of [Uncle References](cryptarchia-protocol.md#uncle-references) to the blocks it downloads, could not compute $`N_\text{BLOCKS}`$, and therefore could not derive the difficulty $`D`$ that gates Proof-of-Leadership validity in the following epoch. Carrying the list in the block makes both the validation and the inference reproducible from chain data alone, for a bootstrapping node exactly as for a node that followed the chain live.

As with the header, `uncle_headers` does not count towards `MAX_BLOCK_SIZE`, which bounds the `transactions` of the block body only: the sum of the lengths of their `SignedMantleTx` encodings, as rule 1 of [Block Header Validation](cryptarchia-protocol.md#block-header-validation) measures it. The uncle payload is bounded independently by `MAX_UNCLES` entries per block.

## Proposal Construction

In this section, we explain how the block proposal structure presented above is populated by the consensus leader.

The block proposal is constructed by the leader of the current slot, a node holding a note that wins the lottery for a given `(Epoch, Slot)`. It proves its leadership once the block is built.

### Prerequisites

Before constructing the proposal, the block builder must:

1. Select a valid parent block referenced by `ParentBlock` on which they will extend the chain.
2. Derive the eligible roots required by the PoL ([Eligible Sets](cryptarchia-proof-of-leadership.md#eligible-sets)) from the state of the chain including the last block.
3. Select a valid unspent note winning the PoL.

The PoL is bound to the header of the proposal, so it is generated in step 6 of the construction procedure, once the content of the block is fixed (see [Linking the Proof of Leadership to a Block](cryptarchia-proof-of-leadership.md#linking-the-proof-of-leadership-to-a-block)).

### Construction Procedure

1. Initialize proposal metadata with the last known state of the blockchain. Set the:
  - `header`:
    - `slot`
    - `schedule_fingerprint` — the schedule fingerprint the builder reports ([Readiness](bedrock-eras.md#readiness))
    - `parent_block`
    - `body_root` — left unset here; it is computed in step 4, once both parts of the body are known
    - `proof_of_leadership`:
      - `reward_commitment` and `reward_value`, left unset here: they are computed in step 5, once the transactions are selected
      - `entropy_contribution` and `proof`, left unset here: they are computed in step 6, once the rest of the header is known
  - `uncle_headers`: the full headers, as received with the uncle's own proposal, of the uncles chosen by [Uncle Selection](cryptarchia-protocol.md#uncle-selection), in selection order. Every entry must satisfy the validity rules of [Uncle References](cryptarchia-protocol.md#uncle-references) against the chain the proposal extends, or the resulting block will be rejected; because those rules read only that chain and the entry itself, the proposer can verify this before publishing.

2. Construct the `mempool_transactions` object:
1. Select Mantle transactions:
    - Choose up to `MAX_BLOCK_TXS` valid `SignedMantleTx` from the local mempool.
    - Ensure the selected transactions, in the order they are placed in, form a sequence that is valid under [Block Proposal Validation](#block-proposal-validation).

  No prefix-collision avoidance is needed at selection time. At `REFERENCE_PREFIX_LENGTH = 16` a collision between two distinct transaction hashes is infeasible to encounter or to manufacture (see [Prefix length and collision resistance](#prefix-length-and-collision-resistance)), so a 16-byte prefix identifies a transaction as unambiguously as the full hash does for reconstruction purposes.

3. Derive references values:
```python
references: list[bytes] = [prefix(mantle_txhash(tx), REFERENCE_PREFIX_LENGTH)
                           for tx in mempool_transactions]
```

4. Compute the `header.body_root` over both parts of the body, as defined in step 3 of [Block Header Validation](cryptarchia-protocol.md#block-header-validation): the serialized `uncle_headers` list from step 1, combined with the root of the Merkle tree constructed over the full transaction hashes of the selected transactions used to build `references`. The `references` list is left exactly as long as the selection; it is not padded. This step therefore comes after both uncle selection and transaction selection.
5. Compute the leader reward of the block as [Block Execution](#block-execution) does, by executing the selected transactions, and set `header.proof_of_leadership.reward_value` to it. Choose a public key `reward_public_key` and a nonce `reward_nonce` for the note, its staking key `reward_stake_public_key` being `reward_public_key`, and set `header.proof_of_leadership.reward_commitment` to `derive_note_commitment(Note(reward_value, reward_nonce, reward_public_key, reward_stake_public_key))` ([Note Commitment and Nullifier](bedrock-mantle.md#note-commitment-and-nullifier)).
6. Set `header.proof_of_leadership.entropy_contribution` to the entropy contribution of the selected note at the slot, as the [Proof of Leadership](cryptarchia-proof-of-leadership.md#zero-knowledge-proof-statement) derives it. Generate a valid PoL proving leadership eligibility for `(Epoch, Slot)` based on the selected note, with the public inputs `msg`, the `block_id` of the header reduced modulo $`p`$ ([Linking the Proof of Leadership to a Block](cryptarchia-proof-of-leadership.md#linking-the-proof-of-leadership-to-a-block)), and `reward_value`, and the private witnesses `reward_public_key` and `reward_nonce`, and set `header.proof_of_leadership.proof` from it.

7. Assemble the block proposal.
```python
proposal = Proposal(
    header,
    uncle_headers,
    references
)
```

  The PoL is generated against the same Ledger view as mentioned in the [Prerequisites](#prerequisites).

The constructed proposal can now be broadcast to the network for validation.

## Block Proposal Reconstruction

Given a block proposal, we assume *transaction maturity*. This means that the block proposal must include transactions from the mempool that have had enough time to spread across the network to reach all nodes. This ensures that transactions are widely known and recognized before block reconstruction.

This transaction maturity assumption holds true because the block proposal must be sent through the Blend Network before it reaches validators and can be reconstructed. The Blend Network introduces significant delay, ensuring that transactions referenced in the proposal have reached all network participants. This approach is crucial for maintaining smooth network operation and reducing the risk that proposals get rejected due to transactions being unavailable to some validators. Moreover, by increasing the number of nodes that have seen the transaction, anonymity is also enhanced as the set of nodes with the same view is larger. This may result in increased difficulty—or even practical prevention—of executing deanonymization attacks such as tagging attacks.

Upon receipt of a block proposal, validators must confirm the presence of all referenced transactions within their local mempool. This verification is an absolute requirement—if even a single referenced transaction is missing from the validator's mempool, that validator must reject the proposal. This stringent validation protocol ensures only widely-distributed transactions are included in the blockchain, safeguarding against potential network state fragmentation. The check is against a local mempool, so see [Reference Resolution](#reference-resolution) for what such a rejection does and does not establish about the block.

The process works as follows:

1. Transaction is added to the node mempool.
2. Node sends the transaction to all its neighbors.
3. Neighbors add the transaction to their own mempools and propagate it to their neighbors—transaction is gossiped throughout the network.
4. Block builder selects a transaction from its local mempool, which is guaranteed to be propagated through the network due to steps 1-3.
5. Block builder constructs a block proposal with references to selected transactions.
6. Block proposal is sent through the Blend Network, which requires multiple rounds of gossiping. This introduces a delay that ensures the transaction has reached most of the network participants' mempools.
7. Block proposal is received by validators.
8. Validators match each reference prefix in `references` against the transactions in their local mempool.
9. If every reference resolves to a mempool transaction, the resolved transactions fit `MAX_BLOCK_SIZE`, and the resolved set reproduces `header.body_root`, the block proposal is reconstructed and proceeds to further validation steps; otherwise the validator rejects it, without that being a finding of invalidity — see [Reference Resolution](#reference-resolution).

### Reference Resolution

A reference is a 16-byte (`REFERENCE_PREFIX_LENGTH`) prefix of the transaction hash. A validator resolves each reference against its mempool, as specified in [Reference Resolution](mempool.md#reference-resolution). Two distinct transaction hashes cannot be made or found to share a 16-byte prefix at any feasible cost (see [Prefix length and collision resistance](#prefix-length-and-collision-resistance)), so a resolved reference names the transaction the proposer selected.

Reconstruction considers every entry of `references`; the list has no padding. Nothing in the encoding forbids the same reference appearing more than once: each occurrence resolves independently to the same transaction, the reconstructed sequence contains that transaction more than once, and `header.body_root` decides — as for any sequence — whether that is what the proposer committed to. Whether such a sequence is *valid* is not a reconstruction question; it is decided by [Mantle](bedrock-mantle.md) transaction validation and execution, where a repeated transaction conflicts with itself, spending the same notes twice. A proposal whose reference count exceeds `MAX_BLOCK_TXS` is rejected at decode time, as specified in [References](#references). The proposal is reconstructed when every reference resolves to a transaction and the body root over the carried `uncle_headers` and the resolved transactions' full hashes reproduces `header.body_root`; otherwise it is rejected. Resolution is a function of the proposal and the validator's mempool alone, so two validators holding the same mempool always reach the same decision.

A reference resolving to no local transaction means the referenced transaction has not reached this validator's mempool, which the transaction maturity assumption above is designed to prevent. The validator rejects the proposal and does not build on it. It **must not** record that outcome as a verdict on `block_id`: the block may be received again, in full, through chain synchronisation, and is then validated on its merits. This is unlike a failure implied by the header bytes that `block_id` is computed from — a slot that does not follow the parent — which condemns the block the header names, identically at every node, and is final. Note that not every mempool-independent failure is of that kind: a frame that does not decode or an invalid proof of leadership condemns only the received copy, because the bytes at fault lie outside what `block_id` is computed from. [Block Proposal Validation](#block-proposal-validation) states the full classification.

The `header.body_root` check is what makes resolution safe against the residual, cryptographically-negligible case of a prefix matching the wrong transaction: a mismatched set never reproduces the root.

### Binding of the reference list

Neither the reference entries nor their count are covered by the proof of leadership or by `block_id`, both of which range over `header` only. `header.body_root` is therefore the **sole** mechanism binding a proposal to its reference list and to the number of references: any altered reference set, and any altered count, fails to reproduce `header.body_root` and the proposal is rejected. The argument is given in [Why `body_root` alone binds the reference list](#why-body_root-alone-binds-the-reference-list).

Two operational consequences follow:

- Tampered copies of a genuine proposal are cheap to produce, since `references` is unauthenticated. `block_id` is computable from the 274-byte header alone and is shared by every variant of one proposal, which cuts both ways: once a copy has been **accepted**, every later copy carrying that `block_id` can be dropped at a glance, collapsing all tampered variants into a single unit of reconstruction work — but a *rejected* copy must not suppress later ones, or the first tampered variant to arrive would censor the genuine proposal behind it. Duplicate suppression on `block_id` is therefore keyed on acceptance, never on receipt.
- Reconstruction must not be the first expensive step. It is a mempool scan, so it should follow PoL verification, and an unauthenticated proposal must be discarded before any mempool scanning takes place.

Reconstruction assembles the [Block](#block) from the proposal's `header`, its `uncle_headers` copied over verbatim, and the transactions resolved from `references` in the order the references appear. The `uncle_headers` list is retained rather than discarded: it is not recoverable from the mempool, it is committed by `header.body_root` and so cannot be dropped without invalidating the block, and once the proposal has been consumed the block is the only carrier of the uncle headers that [Block Header Validation](cryptarchia-protocol.md#block-header-validation) and the [Total Stake Inference](cryptarchia-protocol.md#total-stake-inference) need.

## Block Proposal Validation

This section defines the procedure followed by a Logos Blockchain node to validate a received block proposal.

Given a `proposal`, a proposed block consisting of a `header`, `uncle_headers` and `references`. This block proposal is considered valid if the following conditions are met, checked **in the order given** so that the cheapest checks discard a malformed or unauthenticated proposal first.

The order is constrained as well as economical. [Block Header Validation](cryptarchia-protocol.md#block-header-validation) is defined over a block $`B = (header, transactions)`$, but a proposal carries `references` rather than transactions, so the rules that range over `transactions` cannot be evaluated until reconstruction has produced them. They are therefore applied in the step where their operand exists, and each is named below.

1. **Decoding**
  The received bytes must decode to a `proposal` under [Canonical Encoding](#canonical-encoding): the frame must be consumed exactly, with no trailing bytes, the `references` element count must not exceed `MAX_BLOCK_TXS`, and the `uncle_headers` element count must not exceed `MAX_UNCLES`. These checks precede any allocation proportional to a count and any mempool lookup. Because reconstruction produces exactly one transaction per reference, the first of them also discharges rule 2 of [Block Header Validation](cryptarchia-protocol.md#block-header-validation), `length(transactions) <= MAX_BLOCK_TXS`.

2. **Header Validation**
  The `header` must satisfy the rules of [Block Header Validation](cryptarchia-protocol.md#block-header-validation) that range over the header and the block tree alone: the slot ordering against the parent, the wallclock check, the presence of the parent in the block tree, the height against the latest immutable block, and the leader's right to propose — that is, rules 4 through 8. These need no mempool access, and rule 8 verifies the proof of leadership, which is bound to the whole header, so an unauthenticated proposal is discarded here, before any mempool scanning. The proof takes `reward_value` and `reward_commitment` from the header, which is what lets it verify before the reward is computed; step 6 compares the value with the reward.

3. **Block Proposal Reconstruction**
  Every `references` prefix must resolve to a local mempool transaction, as defined in [Reference Resolution](#reference-resolution), and the body root computed over the carried `uncle_headers` and the resolved transactions must equal `header.body_root`. This step produces `transactions` and discharges rules 1 and 3 of [Block Header Validation](cryptarchia-protocol.md#block-header-validation). It precedes the verification of the proofs of leadership of the carried uncles, so that a copy with substituted uncle entries costs one Groth16 verification, the one of step 2. A mismatch here means the message was corrupted in transit or malformed by its proposer, not that the block it names is invalid. Corruption of the header itself cannot reach this step — it would have failed the proof of leadership check in step 2 — so a mismatching copy has a genuine header over a tampered or damaged body, and carries the **same** `block_id` as the block it names. When that block is genuine, its well-formed bytes are held by the proposer and by every node that accepted it, and the proposal may be re-requested from any of them. That shared identity is exactly why no verdict about the block may be recorded from the mismatch: condemning the `block_id` of a corrupted copy would condemn the genuine block with it. The total length of the canonical encodings of the resolved transactions must then be at most `MAX_BLOCK_SIZE`, which is rule 1 of [Block Header Validation](cryptarchia-protocol.md#block-header-validation). `header.body_root` fixes which transactions these are, so a failure of this check condemns the block.

4. **Uncle Validation**
  Every entry of `uncle_headers` must be a valid uncle of the block, which is rule 9 of [Block Header Validation](cryptarchia-protocol.md#block-header-validation) (see [Uncle References](cryptarchia-protocol.md#uncle-references)). The carried entries are authenticated at this point, `header.body_root` having confirmed them in the previous step, so a failure here condemns the block.

5. **Mempool Transactions Validation**
  `mempool_transactions` must refer to a valid sequence of Mantle Transactions from the mempool. The transactions are validated in the order the `references` resolve them, against a state that advances with them: each transaction is validated against the state the transactions preceding it left, the first one against the state the block inherits once the steps of [Block Execution](#block-execution) that precede it have been applied. Each transaction must be valid in that state according to the rules defined in the [Mantle](bedrock-mantle.md#validation), which validates and executes its Operations along that same progression. Validation and execution are therefore one pass over one state, not two.

  The Execution Gas of the transactions of the block, summed, must be at most [$`G_{\max}`$](execution-market.md). This keeps a block within the CPU budget of a node and keeps the base fee update within its step.

  Block validity is consequently order-dependent, and the order the transactions appear in is normative. Two transactions consuming the same note make the block invalid whatever their order, since the second consumption finds the note spent.

  A note cannot be consumed by a later transaction of the block that creates it. A transaction proves its inputs against the commitment root of their note set at one of the last [`ROOT_WINDOW`](bedrock-mantle.md#ledger) blocks, extended only with the commitments created earlier in the same transaction ([Mantle Validation](bedrock-mantle.md#validation)). Notes can therefore be chained within a transaction, not across the transactions of a block.

  In order to verify ZK proofs, they are batched for verification as explained in [Batch verification of ZK proofs](#batch-verification-of-zk-proofs) to get better performance. Batching covers the proof checks alone and does not change the state a transaction is validated in: the public inputs of every proof are taken from the state its transaction is reached in, and the state-dependent assertions still run in sequence.

6. **Leader Reward Validation**
  `header.proof_of_leadership.reward_value` must equal `get_leader_reward(block)`, the leader reward step 4 of [Block Execution](#block-execution) computes once the transactions have run. `block_id` covers the value and, through `header.body_root`, the transactions, so a difference condemns the block.

If any of the above checks fail, the block proposal must be rejected. What the rejection establishes depends on which bytes the failed check read. `block_id` is computed from the 274-byte header without its proof of leadership, so the proof and every byte outside the header — `uncle_headers`, `references`, trailing bytes — can be altered in a copy without changing the `block_id` it names, and none of the bytes outside the header are authenticated until `header.body_root` is confirmed in step 3. A failure detected in them is a property of the received copy, not of the block: a frame that does not decode (step 1), an invalid proof of leadership (step 2) and a failure to reconstruct (step 3) each discard the copy **without** recording a verdict against `block_id`, on this path as on [every other](cryptarchia-protocol.md#block-header-validation). Only a failure implied by the bytes that `block_id` covers, directly or through `header.body_root` (a slot that does not follow the parent, resolved transactions over `MAX_BLOCK_SIZE`, an invalid uncle entry, a `reward_value` differing from the computed reward), condemns the block the header names, identically at every node. Treating any of the former as final would let an attacker censor a genuine block by circulating tampered copies of it: one altered proof, one substituted uncle entry, or one altered reference, leaves `block_id` unchanged. The mempool-dependence of step 3 adds one further distinction — a reference that fails to resolve locally may resolve at another node — described in [Reference Resolution](#reference-resolution). Independently of what a rejection establishes about the block, **nothing of the proposal is executed**. The state progression the pass builds is a working one, adopted as the new chain state only once the last transaction of the block has validated and the leader reward has been found equal to `reward_value`: a single failed check anywhere in the block, in any transaction, in any Operation of any transaction, invalidates the whole block, so a node rejecting it holds exactly the state it held before it started processing it.

`block_id` and `header.body_root` cover the hash of each transaction, and that hash covers no `op_proofs` ([Mantle Transaction Hash](bedrock-mantle.md#mantle-transaction-hash)). A node's copy of a transaction can therefore fail where the proposer's copy holds. On a failed proof in step 5 the node records no verdict against `block_id`, and downloads the block in full, as it does for an orphan block ([Listening for New Blocks](cryptarchia-bootstr-sync.md#listening-for-new-blocks)).

This ordering is specific to the proposal path. A block received in full through chain synchronisation carries its transactions from the start, so [Block Header Validation](cryptarchia-protocol.md#block-header-validation) applies to it as written, step 5 to its transactions and step 6 to its leader reward, with rule 3 checked before rule 9 and steps 5 and 6. A failure of rule 1 or rule 2 condemns the block only when found after rule 3: uncle entries and transactions that do not reproduce `header.body_root` are a bad copy whatever they contain, so a peer serving a genuine header with a transaction dropped, added or substituted, or with an uncle entry substituted, cannot get the genuine `block_id` condemned. Those transactions are the copies of the serving peer, so a failed proof records no verdict against `block_id` either.

## Block Execution

This section specifies how a Logos Blockchain node executes a valid block proposal to update its local state.

Given a `ValidBlock` that has successfully passed proposal validation, the node must, in this order:

1. Execute the reward distribution protocol defined in [**Service Reward Distribution Protocol**](bedrock-service-reward-distribution.md) to generate reward notes locally and include them in the ledger, debiting the Blend reward notes from `blend_rewards_closed`, returning what they do not use to `rewards_reserve` and moving `blend_rewards_pending` into `blend_rewards_closed`, then remove the withdrawn declarations, as defined in [SDP Epoch Finalization](bedrock-service-declaration-protocol.md#sdp-epoch-finalization). At the first block of an epoch, also set the epoch PoW reward, as defined in [Reward Pool](proof-of-work.md#reward-pool), and update the price per Logos Blockchain Storage Gas and the usage EMA for each timeframe elapsed since the parent, as defined in [State Variables](storage-markets.md#state-variables).
2. Apply, in the order they were posted, the channel and SDP withdrawals whose due slot is reached and whose inputs are still unspent, as defined in [CHANNEL_WITHDRAW](bedrock-mantle-channels.md#channel_withdraw).
3. Execute the Mantle Transactions included in the block in the order they appear, using the execution rules defined in the [Mantle](bedrock-mantle.md).
4. Update `pooled_fees_window`, `rewards_reserve`, `rewards_pool`, `blend_rewards_pending` and `pow_reward_pool` with the pooled fees, the release, the payout, the Blend share and the proof of work share of the block, as defined in [Block Rewards](block-rewards.md#deterministic-implementation), and insert the leader reward of the block in the ledger, its value computed from the release and the payout of that update and compared with `reward_value` by [Block Proposal Validation](#block-proposal-validation). Add the Logos Blockchain Storage Gas of the transactions of the block to the usage of its timeframe, as defined in [State Variables](storage-markets.md#state-variables).
5. Record the commitment MMR root of every note set a commitment was appended to in the block, as defined in [Ledger](bedrock-mantle.md#ledger), so that the transactions of the next `ROOT_WINDOW` blocks can reference it, `block_height` being the height of the block, and record the [eligible root](cryptarchia-proof-of-leadership.md#eligible-sets) after the block, which validating an uncle or a fork block reads:
    ```python
    for note_set in note_sets_appended_to(block):
        note_set.record_commitment_root(block_height)
    ```

Steps 1 and 2 read the epoch, the slot and the state of the [Service Declaration Protocol](bedrock-service-declaration-protocol.md), of the pending withdrawals and of the [Storage Markets](storage-markets.md#state-variables), never the transactions of the block, which is what lets them run before those transactions are validated.

The leader reward of step 4 is the one defined in [Blend Service and Consensus Leaders](overview-cryptoeconomics.md#blend-service-and-consensus-leaders), computed from the [Block Rewards](block-rewards.md) of the block and the Execution market tips of its transactions, which is why it comes after them. It is paid as a single note, `Note(reward_value, reward_nonce, reward_public_key, reward_stake_public_key)` with `reward_stake_public_key = reward_public_key`, whose commitment is the `reward_commitment` of the block: the [Proof of Leadership](cryptarchia-proof-of-leadership.md#leader-reward-note) proves that the commitment opens to `reward_value` and to a key and a nonce the block does not reveal. The commitment is appended to the ledger note set, `LEDGER_SET`, of the [Mantle Ledger](bedrock-mantle.md#ledger):

```python
assert block.header.proof_of_leadership.reward_value == get_leader_reward(block)
ledger.sets[LEDGER_SET].execute_adding([block.header.proof_of_leadership.reward_commitment])
```

The block reveals the value of the reward and its commitment, and neither its public key nor its nonce. Spending the note reveals neither its commitment nor its value, so the leader cannot be linked to the block through its reward, as long as the leader does not publish its value. An `SDP_DECLARE` publishes the amount it stakes, the sum of the notes it consumes, and every reward value is public: staking reward notes, alone or with notes of known value, can link the blocks they were won in to the declaration.

The leader chooses `reward_public_key` and `reward_nonce` freely. The commitment hides the key as long as the nonce is private and unpredictable, and a leader can then reuse a key for any number of blocks without linking them. Two rewards of the same value under the same key and nonce are identical notes, of which only one can be spent ([Note Commitment and Nullifier](bedrock-mantle.md#note-commitment-and-nullifier)), and they show as a repeated commitment. Avoiding this is up to the leader, and the [Wallet Technical Standard](wallet-technical-standard.md#leader-reward-notes) recommends a nonce that does.

The five steps stand or fall together, on a block that has validated in full: a block that fails validation at any point is not executed at all.

The carried `uncle_headers` are not executed. A referenced uncle is not part of the chain; therefore, its transactions have no effect on the ledger state. The uncles are used only as evidence of consensus participation for the [Total Stake Inference](cryptarchia-protocol.md#total-stake-inference).

# Annex

## Prefix length and collision resistance

`REFERENCE_PREFIX_LENGTH = 16` is chosen so that a collision between two 16-byte prefixes cannot be manufactured. Two distinct attacks have to be priced separately, because they cost very differently.

Write $`b = 8 \cdot`$ `REFERENCE_PREFIX_LENGTH` for the prefix length in bits, so $`b = 128`$ at the chosen parameter.

**Targeted collision.** To make a reference resolve to the wrong transaction — for example to censor one specific transaction `T` — an attacker must produce a transaction whose prefix equals `T`'s. That is a fixed target, matched with probability $`2^{-b}`$ per attempt, so it costs ≈ $`2^{b} = 2^{128}`$ work: infeasible by an enormous margin.

**Self-collision.** To merely create *ambiguity* — two transactions sharing a prefix, so a reference matches more than one — the attacker does not need a specific target. They generate their own candidate transactions and wait for any two to collide. This is a birthday search, which finds a colliding pair after only ≈ $`2^{b/2}`$ candidates rather than $`2^{b}`$: the number of candidate *pairs* grows as the square of the number of candidates, so a collision appears once $`N^2/2 \approx 2^{b}`$, i.e. $`N \approx 2^{b/2}`$. Grinding a candidate is cheap — `mantle_txhash` covers the `MantleTx` alone and not the `op_proofs` of the enclosing `SignedMantleTx`, so each candidate costs one encoding and one hash, and nothing is signed until a pair is found.

The self-collision cost is the one that governs the parameter, because it is the cheaper of the two and it is what an attacker needs to force reconstruction failures. At the 8-byte prefix of an earlier revision ($`b = 64`$) it was only ≈ $`2^{32}`$ — under a second of GPU hashing — which is why that revision needed a construction-side ambiguity bound and a validator-side reconstruction cap to survive grindable collisions. At 16 bytes the birthday cost is ≈ $`2^{64}`$: about 58 years on one GPU at $`10^{10}`$ hashes per second, and still ~214 days against a 100× adversary. Manufacturing even a single ambiguous pair is therefore infeasible, and the whole class of grinding attacks disappears along with the machinery that managed it. Every reference resolves to exactly one transaction, reconstruction is a deterministic lookup, and `header.body_root` remains the backstop for the residual, cryptographically-negligible random collision.

The cost is that references are twice as long as at 8 bytes, so the maximum proposal grows by 8,192 bytes. That still leaves it at 17,757 bytes against the 34,141 of a full-hash layout carrying the same uncles — a ≈1.9× reduction — and it buys reconstruction that no adversary can perturb — for a consensus structure, the stronger property is worth the bytes.

## Why `body_root` alone binds the reference list

This annex substantiates [Binding of the reference list](#binding-of-the-reference-list).

It is not the case that tampering with `references` is caught by the proof of leadership. An attacker who truncates or extends the list and adjusts the 2-byte count to match produces a frame that is still well-formed and whose header bytes are untouched, so the proof of leadership still verifies. Framing gives unambiguity, not tamper-detection.

What rules the tampering out is `body_root`. It is a domain-separated hash over the serialized `uncle_headers` and the Merkle root of the transaction hashes ([Block Header Validation](cryptarchia-protocol.md#block-header-validation)), so by collision-resistance of that outer hash it binds the Merkle root exactly, and the Merkle root binds the transaction set in two steps:

1. The Merkle root is taken over the **full** 32-byte transaction hashes, with the leaf set padded to the next power of two using all-zero leaves. Its nodes hash their two children with no tag, so the number of leaves alone does not fix the depth of the tree: the root of the leaves `[a, b, c, d]` is also the root of the two leaves `[hash(a || b), hash(c || d)]`. The depth is bound because every leaf is a `mantle_txhash`, a hash under the tag `MANTLE_TXHASH_V1`, while an inner node hashes the 64 bytes of two digests, so a leaf equal to an inner node needs a BLAKE2b collision. This holds only while every leaf is such a tagged hash.
2. Within a boundary, an added leaf would have to hash to the all-zero value to leave the root unchanged. Reconstruction rejects any reference that resolves to no mempool transaction, so every leaf must be the hash of a real Mantle Transaction, and producing one whose hash is all-zero is infeasible.

Relative to a design that carries the count in the header, this removes one of two independent mechanisms rather than adding one: the count would be bound both by the proof of leadership and by `body_root`, and is now bound by `body_root` alone. That is an acceptable trade because the count is not a security binding. Its only role is to remove the parsing ambiguity between a genuine all-zero reference and zero padding, and an explicit length prefix removes that ambiguity directly, at the same cost in bytes and without a fixed-size layout.

## Batch verification of ZK proofs

### ZkTransfer

1. For each ZkTransfer proof, the verifier collects the classic Groth16 elements required for verification. It includes the proof $`\pi^{(i)}`$, and the public values $`x_j^{(i)}`$ for each proof.
2. The verifier draws one random value for each proof $`r_i \overset{\$}{\leftarrow} \mathbb{F}_p`$.
3. The verifier computes:
1. $`\pi'_C := \sum_{i=1}^k r_i \cdot \pi_C^{(i)}`$.
2. $`r' := \sum_{i=1}^k r_i`$
3. $`IC := r' \cdot \Psi_0 + \sum_{j=1}^l\left( \sum_{i=1}^k r_i \cdot x_j^{(i)} \right) \cdot \Psi_j`$

4. They test if $`\sum_{i=1}^k e(r_i\pi_A^{(i)},\pi_B^{(i)}) = e(r'[\alpha]_1,[\beta]_2)+ e(IC,[\gamma]_2) + e(\pi'_C,[\delta]_2)`$.

  Note that this batch verification of Groth16 proofs is the same as what is described in the Zcash paper, Appendix B.2.

All the ZkTransfer proofs of a block, those a [`ZK_CHANNEL_PROVE`](bedrock-mantle-zk-channels.md#zk_channel_prove) carries included, are verified in one batch. The multi-scalar multiplication of step 3.3, the three pairings of the right-hand side and the final exponentiation are computed once per batch, while each proof adds two scalar multiplications, $`r_i \cdot \pi_A^{(i)}`$ and $`r_i \cdot \pi_C^{(i)}`$, and one pairing on the left-hand side. The cost of the batch is therefore a fixed part plus a part per proof, measured in [Gas Cost Determination](analysis-gas-cost-determination.md#groth16-proof-batch-verification): the fixed part is deducted from the Execution Gas limit of the block, and each Operation pays for its proofs.

### STF Proof

Each STF proof of a `ZK_CHANNEL_PROVE` is verified alone under the current key of its ZK channel, since the key differs from one ZK channel to the next and can change with each step.
