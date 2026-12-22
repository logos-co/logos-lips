# MEMPOOL

| Field | Value |
| --- | --- |
| Name | Mempool |
| Slug | 251 |
| Status | raw |
| Category | Standards Track |
| Editor | Marcin Pawlowski <marcin@logos.co> |
| Contributors |  |

<!-- timeline:start -->

## Timeline

- **2026-09-04** — [`5de1e93`](https://github.com/logos-co/logos-lips/blob/5de1e9348b010157222d99fbac2649e5e68aa278/docs/blockchain/raw/mempool.md) — docs(blockchain): retire on joining the chain, not on becoming the tip
- **2026-09-02** — [`15e9269`](https://github.com/logos-co/logos-lips/blob/15e92695a7a5b3c23b0b1528a2dd33beb42eceb9/docs/blockchain/raw/mempool.md) — docs(blockchain): drop mempool state that nothing reads
- **2026-09-01** — [`6a9d9c9`](https://github.com/logos-co/logos-lips/blob/6a9d9c98df738c49489a1911abff1741fb5d1ae0/docs/blockchain/raw/mempool.md) — docs(blockchain): remove restated and non-normative text
- **2026-08-24** — [`8e11a5f`](https://github.com/logos-co/logos-lips/blob/8e11a5f027660e97c925c4d0fc6d645f1673d4bd/docs/blockchain/raw/mempool.md) — docs(blockchain): add the mempool specification

<!-- timeline:end -->

# Revision History

| **Version** | **Changes** | **Date** |
| --- | --- | --- |
| 1.0.0 | Initial revision. | 2026-11-03 |
| 1.1.0 | The claim clock is the highest slot in the block tree, rebuilt on recovery, so a recovered claim expires at its deadline. | 2026-12-02 |
| 1.2.0 | A transaction is decoded under the era its fork digest names, admitted only when the era in force accepts that digest, applied under the era of the block's slot, and retired when the era in force stops accepting its digest or a block of the block's era cannot carry it ([Bedrock Eras](bedrock-eras.md)). | 2026-12-02 |
| 1.3.0 | `TRANSACTION_TTL` is an era parameter in place of a node setting, and expiry cannot be disabled; `RETIREMENT_GRACE` is an era parameter too, and must outlast the propagation of a selected transaction. | 2026-12-02 |
| 1.4.0 | Follows the private ledger of Mantle: `preverify` checks no output value, which a commitment hides, and no `CHANNEL_TRANSFER` or `transfer_threshold`, but checks that a `ZK_CHANNEL_DEPOSIT` and each transfer of a `ZK_CHANNEL_PROVE` has an input, and block building checks no signature of a reward claim. Links point to `bedrock-mantle.md`, `bedrock-block-construction.md`, `bedrock-mantle-encoding.md`, `proof-of-work.md` and `cryptarchia-protocol.md` | 2026-12-11 |
| 1.5.0 | References are keyed by the proposal's header: a node resolves them against a reference index it builds once per (`slot`, `entropy_contribution`) pair, and resolves a reference with several candidates by a bounded combination search. | 2026-12-21 |

# Introduction

A leader can include only transactions it holds, and a validator can rebuild a block proposal only from transactions it holds. A transaction submitted to one node is therefore of no use until the nodes that build and check blocks hold it too.

The mempool removes this obstacle. The mempool is a node's store of Mantle Transactions that have been submitted but are not yet in the canonical chain. Nodes pass these transactions to each other, offer them to block building, and resolve the references of block proposals against them.

This document specifies how a node admits and disseminates transactions, what it offers to block building, how it resolves references, when it retires a transaction, what it persists, and what it exposes to local clients. [Mantle](bedrock-mantle.md) specifies when a transaction applies, [Block Construction, Validation and Execution](bedrock-block-construction.md) specifies what a validator does with a resolved or unresolved reference, and [P2P Network](../draft/p2p-network.md) specifies the topic transactions travel on.

# Overview

Each node keeps its own mempool. Nodes admit and retire independently, so their pending sets differ.

A transaction reaches a node from a local client, out of the Blend network, by gossip from another node, or back from a block that a fork switch removed from the chain. The node checks only that the transaction is well formed, that the era in force accepts its fork digest, and that a reward claim it carries has not expired. It does not consult the ledger, so its mempool can hold transactions that will never apply.

Take a miner whose reward claim leaves the Blend network at node A in slot 12. The claim names the block of slot 10, and node B leads slot 15.

```mermaid
---
config:
  sequence:
    mirrorActors: false
---
sequenceDiagram
    participant M as miner
    participant A as node A
    participant B as node B
    M->>A: claim for the block of slot 10,<br/>through Blend in slot 12
    A->>B: gossip
    Note over B: leads slot 15 and puts<br/>the claim in its block
    B->>A: proposal of slot 15,<br/>with a reference to the claim
    Note over A: rebuilds the proposal<br/>from its own mempool
    Note over A,B: the block enters both chains,<br/>and both nodes retire the claim
```

The claim reaches node B before B leads, so node A can rebuild B's proposal from its own copy. A proposal names each transaction by a short reference. If a reference matches nothing in a node's mempool, or matches several transactions, the node cannot rebuild the proposal from its mempool.

A leader's block building receives every transaction in its mempool, oldest first, and keeps those that apply on its chain. A transaction that applies but does not fit in the block stays for the next leader.

A transaction leaves block building when a block on the node's chain carries it, when a leader's block building cannot apply it, when it grows older than its time to live, or, for a reward claim, a set time after no block may include it any more. The node keeps it for ten minutes after that, and can still rebuild a proposal that references it.

A block may include the example's claim up to slot 20. A node keeps the claim for twenty slots after that, unless a block carries it first.

```mermaid
---
displayMode: compact
config:
  gantt:
    useWidth: 800
---
gantt
    title A claim for the block of slot 10 that no block includes
    dateFormat X
    axisFormat slot %s
    tickInterval 10second
    todayMarker off
    section Blocks
        up to the named block : done, b0, 0, 11s
        may include the claim : b1, after b0, 10s
    section Node A
        before the claim arrives : done, a0, 0, 12s
        holds it : a1, after a0, 9s
        grace : a2, after a1, 20s
        retires it : milestone, a3, after a2, 0s
```

With a window of ten slots and a grace of twenty, a node retires the claim once it holds a block of slot 41 or later.

A node keeps its mempool across a restart.

# Protocol

## Admission Pipeline

A node accepts transactions from local clients and from any peer, so it must turn malformed ones away before it stores them. It does so without reading ledger state.

A transaction arrives by local submission, from a client, the node itself or the [Blend Protocol](blend-protocol.md), by gossip, or by re-insertion after a fork switch. It becomes **pending** if it passes these checks, in this order, and stays pending until the node **retires** it:

- its encoding is no larger than `MAX_BLOCK_SIZE`;
- it decodes, and decoding consumes the whole payload;
- the era in force accepts its fork digest ([Era of Chain Data](bedrock-eras.md#era-of-chain-data));
- it passes `preverify`, a set of rules of Mantle's [Validation](bedrock-mantle.md#validation) that read no ledger state;
- it is not already pending;
- it carries no [Proof of Work](proof-of-work.md) reward **claim** whose **deadline** has passed.

A local submission is decoded and passes `preverify` before its size is checked.

`highest_slot` is the highest slot in the block tree that [Chain Maintenance](cryptarchia-protocol.md#chain-maintenance) keeps. A claim's deadline passes when `highest_slot` is more than `CLAIM_GRACE` slots past the end of its [Acceptance Window](proof-of-work.md#acceptance-window). A claim that names a block the node does not hold has no deadline. A transaction that is already pending is a duplicate. It is dropped if it came by gossip, and broadcast again otherwise, and a local client is answered as success. [Transaction Admission](#transaction-admission) specifies the procedure.

## Gossip

A transaction must reach every node, whichever node it was submitted to. Nodes pass transactions on by gossip.

[Dissemination](#dissemination) specifies the topic, the message identity, and when a node relays and broadcasts.

## Block Building Input

A leader must fill its block with transactions that apply on its chain, including transactions that depend on each other. The mempool offers it every pending transaction, and block building finds the ones that apply.

The leader passes over the pending transactions in admission order and applies each one that succeeds, repeating until a pass applies nothing new. It stops early at the first transaction that would take the block's Execution Gas past `G_max`. A transaction is **inapplicable** if its encoding is larger than `MAX_BLOCK_SIZE`, if its own Execution Gas exceeds `G_max`, or if no pass applies it and the leader did not stop early. The leader then fills the block in the order it applied the transactions, up to `MAX_BLOCK_TXS` and `MAX_BLOCK_SIZE`. A transaction that applies but does not fit stays pending. [Block Building View](#block-building-view) specifies both steps.

## Proposal References

A block proposal carries a short reference to each of its transactions instead of the transaction itself. Every validator rebuilds the proposal from its own mempool.

A **reference** is a keyed hash of the transaction's hash, under a key derived from the proposal's header. It resolves to the transactions the mempool holds whose reference under that key matches, and `body_root` decides among several. [Block Construction, Validation and Execution](bedrock-block-construction.md) specifies what an unresolved reference means for the proposal, and [Reference Resolution](#reference-resolution) specifies the procedure.

## Retirement Reasons

Without retirement, the pending set would only grow. A node retires a transaction for one of five reasons:

- a block that carries it enters the node's canonical chain;
- a leader's block building finds it inapplicable;
- its age reaches `TRANSACTION_TTL`;
- it carries a claim whose deadline has passed;
- the era in force changes to one that does not accept its fork digest.

A retired transaction stays in the mempool for `RETIREMENT_GRACE`, and still resolves references. The node then discards everything it kept for it. When a fork switch displaces blocks from the canonical chain, the node re-admits the transactions they carried that the new canonical chain does not carry. [Retirement](#retirement) and [Reorganisation](#reorganisation) specify the rules.

## A Transaction Step by Step

A transaction passes through these steps from submission to retirement. The numbers in the diagram match the list below.

```mermaid
---
config:
  sequence:
    mirrorActors: false
---
sequenceDiagram
    autonumber
    participant C as client
    participant A as node A
    participant B as node B, a leader
    C->>A: submit through the Node API
    A->>A: admit: decoding, fork digest,<br/>preverify, size, duplicate, claim
    A->>B: broadcast on the mempool topic
    B->>B: relay to its mesh, then admit
    B->>B: apply the pending transactions<br/>and select them into a block
    B->>A: block proposal referencing<br/>the transaction
    A->>A: resolve the reference<br/>from its mempool
    A->>A: the block enters the canonical<br/>chain: retire the transaction
    B->>B: the block enters the canonical<br/>chain: retire the transaction
```

1. A client submits the transaction to node A through the [Node API](#node-api).
2. Node A admits it ([Transaction Admission](#transaction-admission)).
3. Node A broadcasts it, since it arrived by local submission ([Dissemination](#dissemination)).
4. Node B relays it to its mesh neighbours, then admits it ([Dissemination](#dissemination)).
5. Node B leads a slot. It applies its pending transactions and selects this one into its block ([Block Building View](#block-building-view)).
6. Node B's proposal references the transaction by a keyed hash of its hash ([References](bedrock-block-construction.md#references)).
7. Node A resolves the reference from its mempool ([Reference Resolution](#reference-resolution)).
8. The block enters node A's canonical chain, and node A retires the transaction ([Inclusion in a Canonical Block](#inclusion-in-a-canonical-block)).
9. The block enters node B's canonical chain, and node B retires the transaction ([Inclusion in a Canonical Block](#inclusion-in-a-canonical-block)).

## Node State

A node keeps these values for its mempool, defined in [Mempool State](#mempool-state):

- `pending`, the pending hashes in admission order, which changes on [Transaction Admission](#transaction-admission) and on [Retirement](#retirement);
- `retired`, the retirement time of each retired transaction the node still holds, which changes on [Retirement](#retirement), on [Transaction Admission](#transaction-admission) and as [Effects of Retirement](#effects-of-retirement) specifies;
- `bodies`, the body of each pending or retired transaction, which changes on [Transaction Admission](#transaction-admission) and as [Effects of Retirement](#effects-of-retirement) specifies;
- `admitted_at`, the admission time of each pending transaction, which changes with `pending`;
- `indexes`, for each (`slot`, `entropy_contribution`) pair of a proposal the node has resolved, the reference key it rehashed its mempool under and the resulting reference index, which changes on [Reference Resolution](#reference-resolution), on [Transaction Admission](#transaction-admission) and as [Effects of Retirement](#effects-of-retirement) specifies;
- `highest_slot`, the highest slot in the block tree, which rises when Chain Maintenance adds a block of a higher slot.

[Persistence and Recovery](#persistence-and-recovery) specifies what the node persists and rebuilds. Local clients read the pending set through the [Node API](#node-api).

# Details

## Notation

| Symbol | Name | Description |
| --- | --- | --- |
| `WINDOW` | acceptance window | The window of [Acceptance Window](proof-of-work.md#acceptance-window), in slots. |
| `MAX_BLOCK_SIZE` | maximum block size | From [Constants](cryptarchia-protocol.md#constants). |
| `MAX_BLOCK_TXS` | maximum block transactions | From [Constants](cryptarchia-protocol.md#constants). |
| `G_max` | maximum Execution Gas per block | The limit on a block's total Execution Gas, $`G_{\max}`$ in the [Notation](execution-market.md#notation) of Execution Market. |
| `reference_key`, `reference` | reference key and reference | The functions of [References](bedrock-block-construction.md#references). |
| `body_root` | body root | The commitment to the carried uncle headers and the transaction hashes, as step 3 of [Block Header Validation](cryptarchia-protocol.md#block-header-validation) computes it. |

## Parameters

```python
TRANSACTION_TTL: uint64 = 60 * 60            # seconds a transaction may stay pending before it is retired
RETIREMENT_GRACE: uint64 = 10 * 60           # seconds a retired transaction stays resolvable before it is discarded
CLAIM_GRACE: uint64 = 2 * WINDOW             # slots a claim stays pending after its acceptance window closes
SEEN_TTL: uint64 = 24 * 60 * 60              # seconds a node remembers a message identity on the mempool topic
BROADCAST_RETRIES: uint64 = 3                # retries of a broadcast that finds no peer on the mempool topic
BROADCAST_BACKOFF: uint64 = 5                # base, in seconds, of the wait before each retry
MAX_RECONSTRUCTION_COMBINATIONS: uint64 = 8192  # assignments of candidates a node tries for one proposal
```

`TRANSACTION_TTL` and `RETIREMENT_GRACE` are era parameters, the `transaction_ttl_in_seconds` and `retirement_grace_in_seconds` of the parameter record ([Era Parameters](bedrock-eras.md#era-parameters)). Those in force are those of the era in force.

`SEEN_TTL` is a node setting, and the value above is its default.

The wait before retry `i`, counting from `0`, is `BROADCAST_BACKOFF ** i` seconds. With `BROADCAST_BACKOFF` at 5, the retries follow the first attempt by 1, 6 and 31 seconds.

With `WINDOW` at 300 slots, `CLAIM_GRACE` is 600 slots.

`CLAIM_GRACE` must exceed the time, in slots, that a block proposal takes to reach every node. Otherwise a node can retire a claim before a proposal that selected it in the last slot of its acceptance window arrives.

`RETIREMENT_GRACE` must exceed the time a transaction takes to reach every node by gossip, plus the time between two consecutive blocks, plus the time a block proposal takes to reach every node. Otherwise a node can discard a transaction that it retired for its age before a proposal that selected it arrives.

## Mempool State

```python
@dataclass
class Mempool:
    pending: OrderedSet[TxHash]         # admitted, not yet retired, in admission order
    retired: Map[TxHash, Timestamp]     # retirement time, per retired transaction still held
    bodies: Map[TxHash, SignedMantleTx] # transaction bodies
    admitted_at: Map[TxHash, Timestamp] # admission time, per pending transaction
    indexes: Map[Tuple[SlotNumber, FieldElement], ReferenceIndex]  # per (slot, entropy_contribution)
    highest_slot: SlotNumber            # highest slot in the block tree

@dataclass
class ReferenceIndex:
    key: bytes                                       # the reference key rehashed under
    by_reference: Optional[Map[bytes, Set[TxHash]]]  # pending and retired hashes, keyed by reference; None once discarded
```

A transaction `tx` is keyed by `mantle_txhash(tx)`, the [Mantle Transaction Hash](bedrock-mantle.md#mantle-transaction-hash) of `tx.tx`.

An `OrderedSet` iterates in insertion order. A `Timestamp` is a time in seconds, as an unsigned 64-bit integer, and `now()` is the node's current time as a `Timestamp`. A transaction's age is `now()` minus its `admitted_at` entry.

`by_reference` maps `reference(key, hash)` to the pending and retired hashes with that reference. A reference that no such hash has maps to an empty set.

`highest_slot` is the highest slot of any block that [Chain Maintenance](cryptarchia-protocol.md#chain-maintenance) has added to the node's block tree.

## Transaction Admission

A transaction reaches the mempool by local submission, by gossip on the mempool topic, or by re-insertion after a [Reorganisation](#reorganisation). A local submission is a transaction submitted through the [Node API](#node-api), one that the node's own services create, such as the SDP activity it posts, or one extracted from a data message as [Message Lifecycle](blend-protocol.md#message-lifecycle) in Blend Protocol specifies. All three follow this procedure.

```python
def admit(mempool, encoded: bytes) -> Result:
    if len(encoded) > MAX_BLOCK_SIZE:
        return Reject(TransactionTooLarge)

    tx = decode_signed_mantle_tx(encoded)
    if tx is None:
        return Reject(Malformed)

    if not accepts_fork_digest(era_in_force(), tx.tx.fork_digest):
        return Reject(UnacceptedForkDigest)

    if not preverify(tx):
        return Reject(FailedStatelessValidation)

    key = mantle_txhash(tx)
    if key in mempool.pending:
        return Duplicate(key)

    if claim_expired(mempool, tx):
        return Reject(ExpiredClaim)

    mempool.retired.pop(key, None)
    mempool.bodies[key] = tx
    mempool.admitted_at[key] = now()
    mempool.pending.add(key)
    for index in mempool.indexes.values():
        if index.by_reference is not None:
            index.by_reference[reference(index.key, key)].add(key)
    return Accept(key)
```

Admission reads the transaction, the mempool, the node's block tree and the era in force, and no other state. A node must not treat membership of the mempool as evidence that a transaction can be applied.

`decode_signed_mantle_tx` returns the transaction that [Decoding](#decoding) describes, or `None` if `encoded` does not decode. `claim_expired` is defined in [Expired Claim](#expired-claim). `accepts_fork_digest` is that of [Era of Chain Data](bedrock-eras.md#era-of-chain-data), and `era_in_force` that of [Era Boundaries](bedrock-eras.md#era-boundaries). `admit` returns `Accept(key)` when it admits the transaction, `Duplicate(key)` when the transaction is already pending, and `Reject` with the reason otherwise.

For a local submission, a node decodes the transaction and runs `preverify` first, and then checks the size of its canonical encoding.

### Decoding

The payload is the canonical encoding defined in [Mantle Transaction Encoding](bedrock-mantle-encoding.md), carried in the envelope defined in [Network Wire Format](network-wire-format.md): the length of the encoding as an unsigned 64-bit little-endian integer, followed by the encoding. The encoding is that of the era whose fork digest the transaction carries ([Era of Chain Data](bedrock-eras.md#era-of-chain-data)), and a fork digest of no era of the node's schedule does not decode. Decoding must consume the payload exactly. A transaction submitted through the [Node API](#node-api) arrives in JSON instead.

### Stateless Validation

`preverify` applies these rules of Mantle's [Validation](bedrock-mantle.md#validation), under the era in force, none of which reads ledger state:

1. Rule 1 of [Validation](bedrock-mantle.md#validation) holds.
2. Each proof bound only to the transaction hash and the operation payload verifies.
3. A `TRANSFER`, `CHANNEL_DEPOSIT`, `CHANNEL_WITHDRAW` or `ZK_CHANNEL_DEPOSIT`, and each transfer of a `ZK_CHANNEL_PROVE`, has at least one input.
4. A `CHANNEL_CONFIG` has a `configuration_threshold` greater than `0`, and at least one key.

### Reorganisation

```python
def reorganise(mempool, displaced: list[Block], adopted: list[Block]) -> None:
    carried = {mantle_txhash(tx) for block in adopted for tx in block.transactions}
    for block in displaced:
        for tx in block.transactions:
            if mantle_txhash(tx) not in carried:
                admit(mempool, encode_signed_mantle_tx(tx))
```

A node runs `reorganise` when a fork switch displaces blocks from the canonical chain. `displaced` holds the blocks that leave the canonical chain, newest first, and `adopted` holds the blocks that enter it. `Block` is defined in [Block](bedrock-block-construction.md#block). `encode_signed_mantle_tx` produces the payload that [Decoding](#decoding) consumes.

### Duplicates

When `admit` returns `Duplicate`:

- A duplicate received by gossip is dropped.
- A duplicate received by local submission is answered as success, and the transaction is broadcast again.
- A duplicate received by re-insertion is broadcast again.

## Dissemination

Transactions are gossiped on the mempool topic defined in [Gossiping](../draft/p2p-network.md#gossiping), which carries the fork digest of an era. [Network Protocol Identity](bedrock-eras.md#network-protocol-identity) specifies which era's topic a node broadcasts on.

A message's identity on that topic is the Blake2b-256 digest of its payload. A node remembers the identity of each message it receives or publishes on that topic for `SEEN_TTL`.

A node drops a received message whose identity it remembers. It relays any other received message to its mesh neighbours on receipt, before admission.

A node broadcasts a transaction it admits by local submission or by re-insertion. It does not broadcast a transaction it received by gossip. A broadcast of a message whose identity the node remembers sends nothing.

A broadcast that finds no connected peer subscribed to the topic sends nothing and leaves the identity unremembered. The node retries it up to `BROADCAST_RETRIES` times.

## Block Building View

The mempool supplies the bodies of every pending transaction in admission order.

```python
def applicability(mempool, parent_state, header) -> tuple[list[SignedMantleTx], list[TxHash]]:
    state = apply_header(parent_state, header)       # the working state
    applied, remaining = [], list(mempool.pending)   # remaining in admission order
    over_limit, gas = [], 0                          # gas: the Execution Gas applied so far
    progress = True
    while progress:
        # A transaction may depend on one admitted after it,
        # so passes repeat until a pass applies nothing.
        progress = False
        for key in list(remaining):
            tx = mempool.bodies[key]
            # A transaction admitted under an era with a larger MAX_BLOCK_SIZE
            # may fit no block of the block's era.
            if encoded_size([tx]) > MAX_BLOCK_SIZE:
                over_limit.append(key)
                remaining.remove(key)
                continue
            after = apply_transaction(state, tx)
            # The proofs are checked before the gas, so that a transaction
            # whose proof fails cannot end the determination at G_max.
            if after is None or not batched_proofs_verify(state, tx):
                continue
            tx_gas = execution_gas(state, tx)
            if tx_gas > G_max:
                over_limit.append(key)
                remaining.remove(key)
            elif gas + tx_gas > G_max:
                # The transactions not yet applied may fit another block,
                # so none of them is inapplicable.
                return applied, over_limit
            else:
                state, gas = after, gas + tx_gas
                applied.append(tx)
                remaining.remove(key)
                progress = True
    return applied, over_limit + remaining

def selection(applied: list[SignedMantleTx]) -> list[SignedMantleTx]:
    block = []
    for tx in applied:
        # Stopping, rather than skipping, keeps every transaction a later one depends on.
        if len(block) == MAX_BLOCK_TXS or encoded_size(block + [tx]) > MAX_BLOCK_SIZE:
            break
        block.append(tx)
    return block
```

`applicability` is the leader's **applicability determination**. Its second result holds the inapplicable transactions.

`parent_state` is the ledger state after the parent of the block being built, migrated to the era of the block's slot ([Era Migration](bedrock-eras.md#era-migration)), and the functions below apply the rules of that era. `apply_header(parent_state, header)` returns the state against which [Block Execution](bedrock-block-construction.md#block-execution) executes the first transaction of a block with that header. `apply_transaction(state, tx)` returns the state after executing `tx` against `state` as [Mantle](bedrock-mantle.md) specifies, or `None` if `tx` is not valid against `state`. It does not verify the ZK proofs that [Batch verification of ZK proofs](bedrock-block-construction.md#batch-verification-of-zk-proofs) verifies together, and `batched_proofs_verify(state, tx)` holds when those of `tx` verify. `execution_gas(state, tx)` is the Execution Gas of `tx` against `state`, as [Gas Determination](bedrock-mantle.md#gas-determination) derives it. `encoded_size(txs)` is the total length of the canonical encodings of the transactions in `txs`, which rule 1 of [Block Header Validation](cryptarchia-protocol.md#block-header-validation) bounds by `MAX_BLOCK_SIZE`.

## Reference Resolution

A block proposal carries a reference of each transaction it selects, under the reference key of its header ([References](bedrock-block-construction.md#references)). A validator resolves the references against the mempool.

```python
def reference_index(mempool, header) -> Optional[Map[bytes, Set[TxHash]]]:
    pair = (header.slot, header.proof_of_leadership.entropy_contribution)
    key = reference_key(header)
    held = mempool.indexes.get(pair)
    if held is None:
        by_reference = defaultdict(set)
        for tx_hash in mempool.bodies:
            by_reference[reference(key, tx_hash)].add(tx_hash)
        mempool.indexes[pair] = ReferenceIndex(key, by_reference)
        return by_reference
    if held.key != key or held.by_reference is None:
        return None                        # the rehash bound of the pair is spent
    return held.by_reference

def resolve(mempool, proposal) -> Optional[list[SignedMantleTx]]:
    by_reference = reference_index(mempool, proposal.header)
    if by_reference is None:
        return None
    candidates = [by_reference.get(r, set()) for r in proposal.references]
    if any(len(c) == 0 for c in candidates):
        return None                        # a transaction is missing
    if product(len(c) for c in candidates) > MAX_RECONSTRUCTION_COMBINATIONS:
        return None                        # ambiguity beyond the bound
    for assignment in cartesian_product(candidates):
        if body_root(proposal.uncle_headers, assignment) == proposal.header.body_root:
            return [mempool.bodies[tx_hash] for tx_hash in assignment]
    return None                            # no assignment matches
```

`product` multiplies its arguments, and `cartesian_product` yields every list that takes one hash from each candidate set, in the order of `references`.

A node rehashes its mempool at most once per (`slot`, `entropy_contribution`) pair. A proposal whose key differs from the one indexed for its pair does not resolve.

The product runs over up to `MAX_BLOCK_TXS` factors and must be evaluated so that it cannot overflow: stop multiplying as soon as the bound is exceeded.

The entries of `references` are pairwise distinct, and a transaction has one reference under a key, so the candidate sets of different references are disjoint. At most one assignment reproduces `header.body_root`, since two assignments differ in at least one full transaction hash ([Why `body_root` alone binds the reference list](bedrock-block-construction.md#why-body_root-alone-binds-the-reference-list)). The order in which assignments are tried therefore does not matter.

A node may set the `by_reference` of a pair to `None` at any time. Later proposals under its key then do not resolve, so a node should do so only once a copy carrying that key has been accepted.

Resolution reads the proposal, `indexes` and `bodies`, and changes only `indexes`.

How a validator uses the result, and what a failure to resolve establishes about the block, are specified in [Block Proposal Reconstruction](bedrock-block-construction.md#block-proposal-reconstruction) and [Block Proposal Validation](bedrock-block-construction.md#block-proposal-validation).

## Retirement

A transaction leaves `pending` for one of five reasons.

### Inclusion in a Canonical Block

When a block enters the node's canonical chain, each pending transaction it carries is retired.

### Inapplicability

A transaction that the applicability determination of [Block Building View](#block-building-view) finds inapplicable is retired.

### Expiry

A pending transaction whose age reaches `TRANSACTION_TTL` is retired.

### Expired Claim

A claim is the payload of a `CLAIM_POW_REWARD` Operation, defined in [CLAIM_POW_REWARD](proof-of-work.md#claim_pow_reward).

```python
def claim_expired(mempool, tx) -> bool:
    slots = [block_slot(claim.block_hash) for claim in claims(tx)]
    known = [slot for slot in slots if slot is not None]
    if not known:
        return False
    # One claim the ledger rejects invalidates the whole transaction, so the
    # earliest deadline decides. A block at slot s + window(s) is the last
    # that can include a claim referencing a block at slot s.
    return mempool.highest_slot >= min(s + window(s) for s in known) + 1 + CLAIM_GRACE
```

A pending transaction for which `claim_expired` holds is retired.

`claims(tx)` is the list of claims in `tx`. `block_slot(h)` is the slot of the block with hash `h` in the node's block tree, or `None` if the block tree holds no such block. `window(s)` is the `WINDOW` of the era of slot `s` ([Acceptance Window](proof-of-work.md#acceptance-window)).

### Era Change

A pending transaction whose fork digest the era in force does not accept, by `accepts_fork_digest` of [Era of Chain Data](bedrock-eras.md#era-of-chain-data), is retired.

### Effects of Retirement

```python
def retire(mempool, key: TxHash) -> None:
    mempool.pending.remove(key)
    del mempool.admitted_at[key]
    mempool.retired[key] = now()

def prune(mempool) -> None:
    for key, retired_at in list(mempool.retired.items()):
        if now() - retired_at >= RETIREMENT_GRACE:
            del mempool.retired[key]
            for index in mempool.indexes.values():
                if index.by_reference is not None:
                    index.by_reference[reference(index.key, key)].discard(key)
            del mempool.bodies[key]
```

A node retires a transaction by running `retire`. It runs `prune` before it admits a transaction, retires one, or processes a block. It retires the transactions that [Expiry](#expiry) and [Expired Claim](#expired-claim) select when it processes a block, and after it retires transactions for [Inclusion in a Canonical Block](#inclusion-in-a-canonical-block) or [Inapplicability](#inapplicability). It retires those that [Era Change](#era-change) selects when the era in force changes and when it recovers its mempool.

## Persistence and Recovery

A node persists the pending hashes with their admission timestamps, the retired hashes with their retirement times, and the bodies of both.

A node does not persist `indexes` or `highest_slot`. It rebuilds them on recovery:

```python
def recover(saved, block_tree) -> Mempool:
    return Mempool(pending=saved.pending, retired=saved.retired, bodies=saved.bodies,
                   admitted_at=saved.admitted_at, indexes={},
                   highest_slot=max(block.header.slot for block in block_tree))
```

`saved` holds what the node persisted, and `block_tree` holds the blocks of the node's block tree.

## Node API

A node exposes the mempool to local clients through endpoints that carry no consensus meaning.

| Operation | Description |
| --- | --- |
| Submit transaction | Admit a transaction by local submission. Returns success when [Transaction Admission](#transaction-admission) admits the transaction or finds it a duplicate, and an error otherwise. |
| View | The hashes of the pending transactions, in admission order. |
| Status | For each queried hash, whether the transaction is pending. Any other hash is reported as unknown. |
| Metrics | The number of pending transactions, and the time of the most recent admission, which survives a restart, in milliseconds since the Unix epoch, or `0` before the first. |
| Transaction | The body of a pending or retired transaction that the node holds, by its hash. |
