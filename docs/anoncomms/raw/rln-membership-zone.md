# RLN-MEMBERSHIP-ZONE

| Field | Value |
| --- | --- |
| Name | RLN Membership Zone |
| Status | raw |
| Category | Standards Track |
| Tags | rln, membership, registry, zone |
| Editor | Vinh Trinh [vinh@status.im](mailto:vinh@status.im) |
| Contributors | |

<!-- timeline:start -->
<!-- timeline:end -->

## Abstract

This document specifies the RLN Membership Zone:
a registry, in the sense of the
[RLN-API](https://lip.logos.co/anoncomms/raw/rln-api.html),
for RLN memberships on the Logos Blockchain.

A membership is bought with a deposit through a registration program on the Logos Execution Zone (LEZ).
The program also handles refunds and slashing, so LEZ holds the current state of every membership.

The membership set is a Merkle tree, and no one stores it on chain.
Fixed rules derive it from the registration program's transactions, so anyone who reads LEZ computes the same tree.
The Zone Sequencer computes it and publishes its roots on Bedrock; Zone Indexers compute it too and check every published root.

The RLN Module that RLN-API specifies ("the Module" for short), one in every user's node, holds no tree.
It proves and validates against the published roots, and reads them and the rest through a registry access it chooses:

- the roots, its Merkle proof path and its membership state from a Zone Sequencer, as soon as a batch is adopted on Bedrock;
- the roots from Bedrock through its own Bedrock node, when it wants to check them;
- a Zone Indexer of its own on top, when it wants every batch confirmed against the finalized LEZ blocks.

RLN-API itself does not change; its `logos` namespace binding is filled in as [Module Requirements](#module-requirements) states.

The Zone holds no user funds and has no general-purpose execution environment;
all deposits stay in the registration program.

## Motivation

The testnet runs the `logos` registry as [logos-lez-rln](https://github.com/logos-co/logos-lez-rln):
it keeps the membership set in LEZ accounts and recomputes every level of the Merkle tree inside the RISC Zero zkVM
at each registration. That is expensive, and it does not scale:

- a registration is one of the costliest transactions on LEZ, too costly for routine use.
  It fills most of a LEZ block, so registrations also raise the fee of every other LEZ user;
- the depth of the tree is limited by the program and by the fee:
  every level is one more hash in the same transaction, which has to fit in a LEZ block and be paid for.
  The tree therefore stays small, with a circuit of its own instead of the one Zerokit ships.

None of it is intrinsic to RLN. A registry needs ordered, available, verifiable changes to its membership set.
LEZ already provides them to anyone who reads it, and the hashing can run outside the zkVM.

Deriving the membership set from LEZ:

- keeps only the deposit logic on LEZ: the hashing leaves the zkVM, and with it nearly all of that cost,
  so a registration becomes an ordinary LEZ transaction;
  reading LEZ costs nothing, so the registry adds no LEZ load beyond its own transactions;
- raises the tree depth to 20, the default depth Zerokit ships;
- makes the registry a public record on Bedrock that anyone can recompute and check.

## Semantic

The key words "MUST", "MUST NOT", "REQUIRED", "SHALL", "SHALL NOT",
"SHOULD", "SHOULD NOT", "RECOMMENDED", "MAY", and "OPTIONAL" in this document
are to be interpreted as described in [RFC 2119](https://www.ietf.org/rfc/rfc2119.txt).

## Terminology

Every term not listed here keeps the meaning and spelling of its source:
RLN-API first, then RLN Membership Allocation, RLN-V1 and RLN-V2, the Zerokit-API,
and the Logos Blockchain specifications and code ([References](#references)).

"Epoch" is the RLN epoch; the epoch of Bedrock's consensus is always written "Cryptarchia epoch".

This document adds:

| Term | Meaning |
| --- | --- |
| The Module | The RLN Module that RLN-API specifies, one instance in every user's node: it registers, generates and validates proofs, and holds no tree. RLN-API calls it the proof generator at `generate_proof` and the validator at `validate_proof`; the same Module plays both. |
| The Zone | The RLN Membership Zone specified here; "a Zone" or "Zones" means any Logos Zone (Logos glossary), LEZ included. The Zone never writes to LEZ, and LEZ never reads the Zone. It carries one or more registries ([Registries of a Zone](#registries-of-a-zone)). |
| Batch | The payload of one `CHANNEL_INSCRIBE` in the Zone channel, carrying the membership-set changes of a contiguous range of LEZ blocks `[from_lez_block_id, to_lez_block_id]`, for every registry of the Zone. |
| Reader | A Zone Sequencer or a Zone Indexer: it applies the derivation rules to the LEZ blocks on Bedrock, holds the tree, follows the Zone channel and serves the registry ([Reader](#reader)). |
| Zone Sequencer | A reader holding an accredited key of the Zone channel: it publishes the batches, from the LEZ blocks adopted on Bedrock ([Zone Sequencer](#zone-sequencer)). |
| Zone Indexer | A reader without an accredited key: it derives the tree from the LEZ blocks finalized on Bedrock, and judges every batch of the Zone channel against it. Not the indexer LEZ ships ([Zone Indexer](#zone-indexer)). |
| Zone operator | The party that holds the accredited keys of the Zone channel, runs the Zone Sequencers and pays their fees; one party at first ([Funding](#funding)). |
| Adopted | An inscription, and the LEZ block or the batch it carries, is adopted once it is in a Bedrock block on the current branch, finalized or not: the Zone SDK's word. "On Bedrock" means adopted. |
| Finalized state | What Bedrock finalized of a channel, as a reader keeps it; irreversible. For the LEZ channel the tree of the finalized LEZ blocks, for the Zone channel the finalized batches ([Reader](#reader)). |
| Unfinalized lineage | The entries of a channel in Bedrock blocks not finalized yet, on top of the finalized state; a reorg rewrites it. For the LEZ channel the adopted LEZ blocks, for the Zone channel the batches adopted or in flight ([Reader](#reader)). |
| Current state | The finalized state with the unfinalized lineage applied on top, where a reader works: the tree at the newest adopted LEZ block, the channel at its tip ([Reader](#reader)). |
| Parked | A batch that failed a check. It is never applied and is held with its cause; the tip freezes before it and every later batch parks after it, until a batch applies on that tip ([Reader](#reader)). |
| Registry access | What a Module reads the registry through, the "registry access" of RLN-API: a Zone Sequencer's interface or the Zone channel through the Module's own node, with or without a Zone Indexer of its own to confirm them ([Module Requirements](#module-requirements)). |

## Overview

### Assumptions

- Bedrock orders and finalizes channel inscriptions and keeps them available;
  only accredited keys write to a channel, anyone reads it
  ([Mantle channel operations](https://lip.logos.co/blockchain/raw/bedrock-v1.1-mantle-specification.html)).
- A LEZ block is one inscription in the LEZ channel. It is on Bedrock once that inscription is adopted,
  final once it is finalized, and nothing before. A block the LEZ Sequencer has closed but not inscribed
  can come back with other contents after a restart, so readers take LEZ blocks from Bedrock only.
- A LEZ block holds its transactions and one receipt per transaction, both under the block hash.
  The receipt says whether the transaction succeeded; a transaction the program reverted stays in the block.
- A LEZ block's timestamp (Unix milliseconds, from the clock program) is the registry's clock,
  the `logos` time base RLN-API requires. Every reader expires a leaf on it;
  the program judges on `now_ms`, which LEZ keeps within 15 minutes behind it ([LEZ Requirements](#lez-requirements)).
  - The LEZ Sequencer sets it and is trusted for it. LEZ requires only that block ids advance by one:
    it bounds the timestamp neither against the previous block nor against Bedrock slot time.
  - A jump forward expires leaves early, and a membership past its grace period cannot be extended again.
    A jump back, or a clock that stands still, keeps expired leaves live and holds `Erase` back.
  - A reader does not check the clock, it only counts a block dated before the previous one.
    The program runs on that clock too, so a reader that refused a block for its timestamp
    would hold a tree the membership accounts on LEZ contradict. Keeping the clock right is LEZ's job.
- The Zone Sequencers are trusted for liveness: only their accredited keys write the Zone channel,
  so only they publish batches and corrections.
  For the roots a Module trusts them until another reader contradicts them ([Registry access](#registry-access)):
  an honest Zone Sequencer answers a wrong batch with a correction, a Zone Indexer catches it at finality and holds its tip there,
  and with no honest Zone Sequencer left the Zone channel is replaced ([Funding](#funding)).

### Components

| Component | Runs where | Holds | Interacts with |
| --- | --- | --- | --- |
| User interface | the user's node: the Basecamp RLN membership UI, a CLI, or an app such as a Logos Delivery node | nothing RLN-specific | calls its Module through RLN-API (`register`, `generate_proof`, `validate_proof`) |
| Module | inside the user's node | its RLN-API state (keystore, membership records, nullifier log, message-id allocation), what it reads from the registry, a funded account on LEZ | sends `Register`, `Extend`, `Erase` and `Slash` to LEZ; reads roots, the slashed identity secrets, its Merkle proof path, its membership state and the LEZ clock from its registry access |
| LEZ Sequencer | LEZ | LEZ state and mempool | receives transactions from the Module and the slasher; inscribes each LEZ block it closes in the LEZ channel on Bedrock, the only place readers take LEZ blocks from |
| Registration program | LEZ | configuration account, escrow, membership accounts | runs when the LEZ Sequencer executes a transaction that sends it a message |
| Bedrock | Bedrock nodes | the LEZ channel (LEZ blocks) and the Zone channel (batches), totally ordered and finalized up to the latest immutable block (LIB); the notes that pay Mantle Transaction fees | orders and finalizes both channels |
| Zone Sequencer | the Zone operator's hosts | a reader's copies of the two channels ([Reader](#reader)), the accredited key, node wallet notes, the batch in flight | reads the LEZ blocks adopted on Bedrock; publishes batches to the Zone channel; serves Modules; takes no input from any Module |
| Zone Indexer | any node, local to a Module or as a service; holds no accredited key | a reader's copies of the two channels, the parked batches and the stall | reads the LEZ blocks finalized on Bedrock; judges every batch; serves the stall and the registry as finality confirmed it |
| Slasher | any host | a funded account on LEZ | gets `recovered_secret` from its Module; sends `Slash` to LEZ |

### Registries of a Zone

A Zone carries one or more registries of the registration program:
every registry whose `ConfigState` names the Zone channel in `zone_channel_id`.

- Each registry has its own `tree_id`, configuration, leaf indices, tree, valid roots and valid-root window.
  A Module belongs to one registry and reads that one only.
- The registries share the Zone channel, its accredited keys and its batches:
  a batch covers a range of LEZ blocks for all of them and carries one entry per tree it changes ([Batch format](#batch-format)).
- They share its failures too: a parked batch stalls every registry of the channel,
  and a correction re-covers the roots of all of them ([Failure Handling](#failure-handling)).
- Everywhere else this document speaks of one registry and its tree; what it says holds for each registry of the Zone.
- Testnet: one registry per Zone channel. The deployed program has no `zone_channel_id`,
  so a reader is configured with the registry it carries.

### Membership lifetime

1. **Register.** The Module generates an identity credential and sends `Register` from its funded account.
   The registration program moves the deposit to the escrow and opens the membership account.
2. **Pending.** Once the LEZ block holding the `Register` is adopted, the Zone Sequencer inserts the leaf into its tree;
   a Zone Indexer does once that block is final.
   The Module reports `MEMBERSHIP_PENDING`.
3. **Active.** The Zone Sequencer publishes the `Insert` in a batch. Once the batch is adopted on Bedrock,
   its root is a valid root at every validator: the membership is `MEMBERSHIP_ACTIVE`.
   Every Zone Indexer checks the batch against what it derived, once the finalized LEZ blocks reach it.
4. **Extend.** During the grace period, the last part of the membership's life, an `Extend` from the holder buys another term.
5. **Expiry.** At expiry every reader removes the leaf, and the next batch carries the removal to every validator.
6. **Erase.** After the withdrawal delay an `Erase` from the holder closes the membership and returns the deposit.

If the member double-signals, a validator recovers the identity secret and a slasher sends `Slash`:
the deposit goes to the treasury, the Zone Sequencer removes the leaf once the LEZ block holding the `Slash` is adopted,
validators refuse the revealed secret, and the leaf stops proving once the roots from before the removal have left their window.

### End-to-end flow

Registration (steps 1-9). A user action reaches the registration program on LEZ. Every reader derives the new root from the LEZ block,
the Zone's batch publishes it, and validators accept it once the batch is adopted on Bedrock.

![Registration: steps 1 to 9](images/rln-membership-zone-registration.png)

Messaging and slashing (steps 10-15). A double-signal reveals the identity secret and a slasher slashes the deposit.
Every reader removes the leaf, and the Zone's batch carries the removal to every validator.

![Messaging and slashing: steps 10 to 15](images/rln-membership-zone-slashing.png)

| Step | Action | When |
| --- | --- | --- |
| 1 | The user interface calls the Module through RLN-API. | When the user registers a membership or withdraws one. An `Extend` is the Module's own, when it is configured to renew. |
| 2 | The Module sends `Register`, `Extend` or `Erase` to the LEZ Sequencer. | `Register` once per membership; `Extend` in the grace period; `Erase` after the withdrawal delay. |
| 3 | The LEZ Sequencer executes it with the registration program, which checks it against `ConfigState` and the membership account; the block records the transaction with its receipt. | In the LEZ block that includes the transaction. |
| 4 | The LEZ Sequencer inscribes the LEZ block in the LEZ channel on Bedrock. | Every LEZ block. |
| 5 | Every reader (the Zone Sequencer, every Zone Indexer) reads the LEZ block from the LEZ channel on Bedrock, takes the registration program's messages from the transactions whose receipt says they succeeded, and applies the derivation rules. A reader that starts empty, or missed blocks while stopped, reads them from the LEZ channel too: it has no other source of LEZ blocks. | The Zone Sequencer once the block's inscription is adopted on Bedrock; a Zone Indexer once it is finalized. |
| 6 | The Zone Sequencer publishes a batch with the changes and the root to the Zone channel. | At a poll with changes, or at the heartbeat, covering every LEZ block not yet covered. |
| 7 | Every reader reads the batch from the Zone channel, replays its changes on its tip and compares `root_after` with the root it derived at step 5; a Zone Indexer judges it with its finalized state, and applies it or parks it. | Once the batch is in a Bedrock block; a Zone Indexer judges it once its finalized LEZ blocks reach the batch's `to_lez_block_id`. |
| 8 | The Module reads from its registry access ([Registry access](#registry-access)) the newest valid root, its Merkle proof path at that root and its membership state; the membership is `MEMBERSHIP_ACTIVE` from here. | Once the batch is adopted on Bedrock. |
| 9 | A Module that starts, or lost its registry access, answers `RLN_ERR_NOT_READY` until its registry access serves a batch recent enough ([Writes, roots and status](#writes-roots-and-status)). | At start, or after a disconnection. |
| 10 | The sender's Module, as proof generator, sends a message with its RLN proof; another node's Module, as validator, checks it. | Every message. |
| 11 | The validator detects a double-signal and hands `recovered_secret`, the identity secret, to a slasher, or sends the `Slash` itself. | When a nullifier repeats with a different `share_x`. |
| 12 | The slasher sends `Slash` with the identity secret; the registration program slashes the deposit to the treasury. | As soon as the slasher has the identity secret. |
| 13 | Every reader applies the LEZ block holding the `Slash` and removes the leaf. | The Zone Sequencer once that block is adopted on Bedrock; a Zone Indexer once it is finalized. |
| 14 | Steps 6-7 run again: the next batch carries `Remove{leaf_index}` for the slashed leaf. | In the next batch. |
| 15 | Validators refuse the revealed secret from the `Slash` on; the roots that still hold the leaf leave their window, and nothing proves the leaf any more. | Once that batch is adopted on Bedrock and the earlier roots have left the window. |

The sections that follow specify each part, with the steps above they cover:

- [Derivation Rules](#derivation-rules): the rules every reader applies (steps 5 and 13);
- [Reader](#reader): how a Zone Sequencer or a Zone Indexer keeps its copies of the two channels, checks a batch (step 7)
  and serves the registry (step 8);
- [Zone Sequencer](#zone-sequencer) (steps 6 and 14) and [Zone Indexer](#zone-indexer) (step 7);
- [Failure Handling](#failure-handling): where the registry runs ahead of Bedrock finality, the four responses and the cases;
- [LEZ Requirements](#lez-requirements) (steps 3 and 12) and [Module Requirements](#module-requirements) (steps 1-2, 8-11 and 15).

## Derivation Rules

These rules turn the messages the registration program received into the membership set.
The Zone Sequencer and every Zone Indexer apply the same rules to the same LEZ blocks, so they hold the same tree and the same roots.

- **Input.** The registration program's messages in the successful transactions of each LEZ block
  ([LEZ Requirements](#lez-requirements)).
  - A LEZ block carries one receipt per transaction.
    A transaction whose receipt says it failed changed nothing on LEZ, and the reader skips it.
  - A message is read from the root call of a transaction. For a privacy-preserving transaction it is read
    from its public root call and from every message it delivers to a public account.
    The registry's accounts are public, so every change to them is in the public part of a transaction,
    however the transaction was sent and paid.
  - The reader takes a message only when it is addressed to the registration program, is for a registry of the Zone
    and goes to the account its action belongs to: the owner's account for `Initialize`,
    the configuration account for `Register`, the membership account for `Extend`, `Erase` and `Slash`.
  - A chained call, the message another program sends to the registration program while a transaction executes,
    is not in the block, so no reader can read it; the program refuses it ([LEZ Requirements](#lez-requirements)).
- **Output.** A change is an `Insert{leaf_index, rate_commitment}` or a `Remove{leaf_index}`.
- **The tree.** A Merkle tree of depth 20, append-only in leaf indices: a removed leaf is set to the empty value and its index
  is never reused. A leaf is the rate commitment `poseidon(id_commitment, rate_limit)`,
  Poseidon or Poseidon2 over BN254 as in the Zerokit-API; the hash is a parameter of the registry.
  Testnet: Poseidon, and depth 9, the depth of the tree the deployed program still keeps, so every leaf compares with that tree.

Every message carries the `tree_id` of its registry, except `Initialize`, whose `tree_id` the reader derives
from the owner's account and the `tree_label`; a reader takes the messages of the Zone's registries only, each into its own tree.
For every LEZ block, in order,
and every such message in that LEZ block, in transaction order:

- `Initialize` produces no change: the reader takes the registry's configuration from it, once,
  and carries the registry when that configuration names the Zone channel.
- `Register` produces `Insert{leaf_index, rate_commitment}`.
  The leaf index is the count of the registry's successful `Register` messages so far, never reused,
  so the message needs no index field.
  The reader dates the membership as the program does: its `grace_period_start_timestamp_ms` is `now_ms`
  plus the configuration's active duration, and its expiry is that plus the grace period.
- `Slash` produces `Remove{leaf_index}`, if the leaf is live.
  A `Slash` after the leaf expired produces no change,
  but the Module still reports `MEMBERSHIP_SLASHED` ([Membership status](#membership-status)).
- `Extend` produces no change; the reader moves `grace_period_start_timestamp_ms` forward by the membership's grace period
  plus its active duration, as the program does, and keeps the new expiry for the expiry step below.
  An `Extend` whose leaf the expiry step already removed produces `Insert{leaf_index, rate_commitment}` again:
  the program judges the grace period on `now_ms`, which can still be inside it when the block is already past the expiry.
- `Erase` produces no change when the expiry step has already removed the leaf, the usual case.
  If the leaf is still live, it produces `Remove{leaf_index}`.

After the transactions of a LEZ block, every live leaf whose expiry is at or below
that LEZ block's timestamp produces `Remove{leaf_index}`, in increasing leaf index.
A leaf expires once per expiry it carries.

A successful message that contradicts what the reader holds is an inconsistency, for instance a `Register` for an identity commitment
whose membership is open, an `Extend`, `Erase` or `Slash` for a membership the reader does not know,
a `Slash` whose identity secret does not hash to the identity commitment, or a successful transaction that touches
an account of the registration program and carries no message the reader can read.
The reader skips it, counts it and serves the count; it never stops for one.
The program this document requires accepts none of these, so a count above zero means the reader and LEZ disagree.

![A leaf's states under the derivation rules](images/rln-membership-zone-derivation.png)

| Leaf before | Message | Change | Leaf after |
| --- | --- | --- | --- |
| not in the tree | `Register` | `Insert` | live |
| live | `Extend` | none | live |
| live | `Slash`, `Erase` or expiry | `Remove` | removed |
| removed | `Extend` after expiry | `Insert` | live |
| removed | `Erase` or `Slash` | none | removed |

## Reader

A reader is a Zone Sequencer or a Zone Indexer: the same program, with or without an accredited key.
It keeps a copy of each of the two channels, the LEZ channel and the Zone channel, the way LEZ keeps its own.
Each copy is a hash-chained lineage of inscriptions, in memory and on disk, in three parts:

- **Finalized state.** What Bedrock finalized, irreversible.
- **Unfinalized lineage.** The entries in Bedrock blocks not finalized yet, as the Zone SDK reports them,
  on top of the finalized state; a reorg rewrites it.
- **Current state.** The finalized state with the unfinalized lineage applied on top, where the reader works.

Everything a reader holds is derived from the two channels, so any of it can be dropped and read again.

### The LEZ channel

What the reader keeps of the LEZ channel is the membership tree:

- The finalized state is the tree of the LEZ blocks finalized on Bedrock, in a store on disk.
- The unfinalized lineage is the LEZ blocks adopted since, each applied in memory on top of the tree before it;
  the tree after the last one is the current state.

How the lineage moves:

- A LEZ block enters the unfinalized lineage when its inscription is in a Bedrock block on the current branch
  and its header chains by hash to the previous block; otherwise it is refused.
- A Bedrock reorg (`Conflict`) rebuilds the unfinalized lineage from the branch Bedrock now holds;
  finality moves a block from the lineage into the store.
- A block the LEZ Sequencer has produced but not inscribed is not read at all:
  the LEZ channel is the reader's only source of LEZ blocks, at start and after a stop as well.

The Zone Sequencer batches from the current state, minutes behind LEZ.
A Zone Indexer judges with the finalized state only, hours behind, so what it judged with is never rewritten.

### The Zone channel

What the reader keeps of the Zone channel is the batches, and the tree each one leads to:

- The finalized state holds the batches Bedrock finalized.
- The unfinalized lineage holds the batches in Bedrock blocks since, and the Zone Sequencer's own batches not in a block yet,
  each with where it stands (`pending`, `adopted` or `finalized`, the Zone SDK's words).

The tip is the last batch the reader applied. A new batch is applied on the tip when it passes three checks:

1. **Range.** The batch continues the tip: its `from_lez_block_id` is the tip's `to_lez_block_id` plus one.
   The first batch of a channel starts at the first block of the LEZ channel, so a reader reads the `Initialize` of every registry itself.
   The one exception is a correction ([Failure Handling](#failure-handling)): a batch that starts at or before
   the tip's `to_lez_block_id` and ends at or after it. It starts right after an applied batch that no correction superseded,
   the one whose `to_lez_block_id` is the correction's `from_lez_block_id` minus one, or at the first LEZ block.
2. **Replay.** Every entry names one tree, once, in the order the format states, and replaying its `changes`
   on that tree at the tip gives exactly its `root_after`. A tree the reader does not hold yet is the empty tree,
   and a tree without an entry stays as it is.
   A correction is replayed on the trees after the batch it starts after, the empty trees for one from the first LEZ block.
3. **Judge.** After the batch, every tree has the root the reader itself derived from LEZ at `to_lez_block_id`,
   and the batch names no tree that derivation does not have.
   A Zone Indexer judges with its finalized state; while it has not read LEZ that far, this check has no answer yet.
   A Zone Sequencer applies a batch on the first two checks and judges it afterwards: at every poll it compares
   the applied roots with its current state, and answers a difference with a correction ([Zone Sequencer](#zone-sequencer)).

The outcomes:

- **Applied.** The batch becomes the tip, and the `root_after` of each entry joins the valid roots of its tree,
  with `to_lez_block_id`, once the batch is adopted.
  A correction also supersedes every applied batch whose span it re-covers: their roots leave the valid roots.
- **Parked.** The batch failed a check. The tip freezes before it and every later batch parks after it,
  until a batch applies on the frozen tip, a correction as a rule; the batches parked meanwhile stay parked.
  The first parked batch of the finalized state is kept with its cause as the stall.
  The stall ends when a batch applies on the frozen tip; the parked batch stays, as evidence.
  A parked batch is public evidence against the key that signed it, unless a Bedrock reorg of the LEZ channel explains it;
  its root is never a valid root, and what follows is outside this document.
- **Waiting.** The judge check could not decide yet: the batch, and every batch after it, is applied or parked
  once the LEZ channel copy reaches it.

The unfinalized lineage follows Bedrock. A batch that a reorg drops leaves the lineage, and its root leaves the valid roots.
A batch that finality holds moves into the finalized state. After either, the reader applies the batches from the change on again.

### Valid roots

The valid roots of a tree are the `root_after` of its entries, each with the `to_lez_block_id` of its batch,
in every batch adopted on Bedrock that applied and that no correction superseded.
A root is valid as soon as its batch is adopted, and a batch a reorg drops is published again
([Failure Handling](#failure-handling)).
Each carries where its batch stands on Bedrock, adopted or finalized; the Module applies its valid-root window to them
([Module Requirements](#module-requirements)).

### Serving

The Zone Sequencer and a Zone Indexer serve the same interface.
The Zone Sequencer serves the registry Modules prove and validate with, minutes after a LEZ block is adopted.
A Zone Indexer serves the registry as finality confirmed it, hours behind: what it adds is the stall, and a second answer to compare.
The interface serves:

- the valid roots, each with where its batch stands on Bedrock, adopted or finalized, and the stall: the first parked batch with its cause,
  public to anyone who asks;
- the batches applied since the oldest root it serves, heartbeats included, so a Module can count its window;
- the identity secret every `Slash` revealed, with the LEZ block that holds it,
  for as long as a root that holds the leaf is in the valid-root window, so the list stays short;
- for a leaf, its Merkle proof path at the newest valid root, with that root;
- for an identity commitment, the membership state as the messages give it
  (live or removed, and how it was removed, `leaf_index`, `rate_limit`, its dates and its expiry,
  its holder, the `payer` of its `Register`, and the LEZ blocks and transactions of its registration and removal)
  and the LEZ clock;
- `ConfigState`, as `Initialize` set it with the counters kept in step, and the count of inconsistencies
  ([Derivation Rules](#derivation-rules)).

A reader has no access to LEZ accounts: everything it serves comes from the two channels.

A request for a path or a state names a leaf, so the reader learns which leaf the Module holds.
The serving interface is the HTTP API of the reader.

A Zone Indexer that starts either reads the LEZ channel from its first block,
or takes a snapshot from another Zone Indexer, checks it, and applies the LEZ blocks since. The checks:

- the snapshot's root equals the `root_after` of an applied batch no correction superseded, with the same `to_lez_block_id`;
- every non-empty leaf equals the rate commitment of the membership account the snapshot names for it,
  and its dates are taken from that account, since the root commits the leaves
  but neither whose they are nor when they expire.

The snapshot format is not specified yet. The second check is the one place a reader would need LEZ accounts.

## Zone Sequencer

A Zone Sequencer publishes what its current state says, so that every Zone Indexer has a reference to check,
every Module has roots to prove and validate against, and anyone can audit the registry from public data.

### Batch format

```protobuf
syntax = "proto3";

message Batch {
  uint64             from_lez_block_id = 1;  // first LEZ block_id covered, inclusive
  uint64             to_lez_block_id   = 2;  // last LEZ block_id covered, inclusive
  repeated TreeEntry entries           = 3;  // one per tree the range changes
}

message TreeEntry {
  bytes           tree_id     = 1;  // 32 bytes: the registry
  uint32          tree_number = 2;  // leaf_index / 2^20: 0 until the registry's first tree is full
  repeated Change changes     = 3;  // the changes to this tree, in derivation-rule order
  bytes           root_after  = 4;  // 32 bytes, little-endian, root of this tree after the changes
}

message Change {
  oneof kind {
    Insert insert = 1;
    Remove remove = 2;
  }
}
message Insert { uint64 leaf_index = 1; bytes rate_commitment = 2; }  // 32 bytes, little-endian
message Remove { uint64 leaf_index = 1; }
```

One batch per `CHANNEL_INSCRIBE`, carried by one Mantle Transaction.
A batch carries only what changes a tree; each leaf's expiry and the reason for a removal are read from LEZ.

- An entry exists for every tree the range changes and for no other:
  a heartbeat has none, and a registry nothing happened to costs no bytes.
- Entries are in increasing `tree_id`, compared as bytes, then in increasing `tree_number`,
  so the batch of a range is the same whoever builds it.
- `leaf_index` is the registry's leaf index; the leaf sits in the tree at `leaf_index mod 2^20`
  (Leaf indices, in [LEZ Requirements](#lez-requirements)).
- Testnet: one registry per Zone channel and one tree, so a batch has no entries:
  it carries that tree's `changes` and `root_after` itself, as its fields 3 and 4.

### Publishing

- At every poll, the Zone Sequencer publishes one batch when there are changes.
  It covers every LEZ block adopted on Bedrock that no applied or in-flight batch covers.
  Without changes, it publishes an empty batch over the blocks adopted since, once the heartbeat interval has passed.
  The heartbeat interval, the poll interval and the fee cap of its node wallet are Zone Sequencer configuration.
  Nothing else enforces the pace.
  The heartbeat changes no root; it moves `to_lez_block_id`, which is how a Module tells a quiet registry from a stalled one.
  It therefore stays below the ready bound of the Modules ([Writes, roots and status](#writes-roots-and-status));
  otherwise every Module turns `RLN_ERR_NOT_READY` between two heartbeats.
  It also counts in the valid-root window, which bounds how long a removed leaf still proves on a quiet registry.
- A batch covers whole LEZ blocks. One inscription holds at most 1,835,008 bytes, the Bedrock node's limit:
  the 2 MiB Bedrock block less 1/8 for the rest of the Mantle Transaction.
  When the changes would exceed it, the batch stops at the last LEZ block whose changes still fit
  and the next batch continues from there ([Failure Handling](#failure-handling) for a block that does not fit).
- An empty batch is valid: it states that the LEZ blocks in its range left every tree unchanged
  and moves `to_lez_block_id` forward, so anyone can tell how far the Zone has followed LEZ.
  The first batch of a channel MAY be empty: it creates the channel.
- A batch is in flight (queued or in the mempool) until its Mantle Transaction is in a Bedrock block,
  and the node wallet holds one whole note for it until then.
  One batch in flight is the rule: it needs no note management and loses no throughput,
  since the next batch covers every LEZ block adopted in the meantime.
- Before publishing, a Zone Sequencer applies the batch on its own current state
  and publishes nothing it would park itself. It records its own publishes in its unfinalized lineage at once,
  so it sees them orphaned, finalized or parked like any reader.
- At every poll it also compares the roots at the channel's tip with its own trees at the tip's `to_lez_block_id`.
  A difference means LEZ contradicts a batch already on Bedrock, or a key published a wrong root;
  the answer is a correction from the first applied batch with a root that differs ([Failure Handling](#failure-handling)).
  The Zone Sequencer batches a LEZ block as soon as it is adopted: a reorg is answered, not waited out.
- One Zone Sequencer runs at first ([Funding](#funding)). With several accredited keys, one Zone Sequencer each,
  they take turns in Mantle's round-robin, `posting_timeout` passing a missed turn to the next one;
  each publishes on its turn what the rules above say, and each judges the others' batches like any reader,
  answering a wrong one with a correction.

### Funding

- The Zone operator pays for the batches, each a Mantle Transaction, from its node wallets on Bedrock. A batch of `N` insertions costs about
  `(59 + 590) × execution_gas_base_price + (632 + 45 × N) × permanent_storage_gas_price`
  ([Execution Market](https://lip.logos.co/blockchain/raw/execution-market.html),
  [Storage Markets](https://lip.logos.co/blockchain/raw/storage-markets.html)):
  about 58 Bedrock fee units per membership with both prices at 1 and `N = 100`.
  - The execution gas is that of the two operations of the transaction:
    the `CHANNEL_INSCRIBE` (59) and the transfer that pays the fee (590).
  - The Zone Sequencer funds the transaction with a reserve on top of that fee.
    The reserve absorbs a price rise before the transaction is mined; what is left of it goes to the block builder as a tip.
    Testnet: a reserve of 12 percent.
- Users pay on LEZ, not on Bedrock: every `Register` and every `Extend` pays the non-refundable `registration_fee`
  to `operator_account_id`, and a slashed deposit goes to `treasury_account_id`.
  There is no slasher reward: slashers would race each other, and the LEZ Sequencer could copy a pending `Slash`
  and send it first.
- At first Logos funds the node wallet and runs the one Zone Sequencer; the fee accrues on LEZ.
  Once the bridge `Withdraw` from LEZ works, the fee tops up the node wallets,
  as in the [Logos Oracle Zone](https://lip.logos.co/anoncomms/raw/logos-oracle-zone.html),
  and funds the Zone Sequencers that come later; the Zone operator decides whether the treasury does too.
  The fee was chosen over the Zone operator funding the Zone for good, as a cost of running the network,
  because the fee also bounds the leaf capacity ([LEZ Requirements](#lez-requirements)).
- A batch's transaction pays the storage price of the Cryptarchia epoch that mines it,
  and Bedrock re-prices storage at every Cryptarchia epoch rotation,
  so a batch still pending across a rotation is dropped by the block builders, not delayed.
  The Zone Sequencer re-funds a batch that stays unmined for some Bedrock slots under a new transaction, same message;
  a slow batch re-funded by mistake is harmless, the first of the two to land wins.
  Testnet: 300 slots, as the LEZ Sequencer.
- Four limits are known and left as they are:
  - The fee is a fixed amount on LEZ while Bedrock gas moves.
  - Removals cost Bedrock bytes nobody pays for separately.
  - A fee above the fee cap of the Zone Sequencer's node wallet stops the batches; the cap is the Zone operator's to adjust.
  - A registry joins a Zone by naming its channel. Its batches then cost the Zone operator Bedrock bytes,
    while its `registration_fee` goes to its own `operator_account_id`.
    Who may create a registry on a channel is part of governance.
- Governance is not specified here. A registry's configuration is fixed by its `Initialize`,
  so new prices, bounds or durations, another `treasury_account_id` or `operator_account_id`,
  or another `zone_channel_id` after lost keys or a misbehaving Zone operator all mean a new registry:
  another `tree_id`, to which members move by registering there.
  With several Zone Sequencers comes the question of who creates it, holds those accounts and splits the income.

## Zone Indexer

A Zone Indexer is a reader without an accredited key: it keeps the same two channel copies,
judges every batch with the finalized state of its LEZ channel copy, and publishes nothing.

- A Zone Indexer does not trust the Zone Sequencers for the roots: it derives the tree itself, runs the range and replay checks
  once the batch is in a Bedrock block, and judges it once the finalized LEZ blocks reach its `to_lez_block_id`.
  A dishonest Zone Sequencer is caught by any reader, not prevented.
- It is not where a Module takes its roots from. It confirms, hours after adoption, the roots validators already use,
  and its stall tells them when one was wrong. It keeps the unfinalized lineage of the LEZ channel like any reader,
  and judges with the finalized state only.
- It runs in any node, local to a Module or as a service, and can run on and off.

## Failure Handling

The registry runs ahead of Bedrock finality in three places. Finality later confirms each one, or shows it was wrong:

- The Zone Sequencer batches LEZ blocks as soon as they are adopted on Bedrock, not once they are finalized.
- Every reader takes a batch into its unfinalized lineage as soon as the batch is in a Bedrock block.
  A Zone Indexer applies it only once its finalized state reaches the batch; a Zone Sequencer applies it at once.
- A Module takes a root as soon as its batch is adopted on Bedrock, not at finality.

Everything a failure can touch is derived, so no case below loses data or funds. What a failure costs is time:
while it lasts the roots trail LEZ, new memberships stay `MEMBERSHIP_PENDING`, and removals wait at the validators.

### The four responses

Every case below ends in one of four responses, needs none, or is not handled yet.
Each response moves a reader's finalized state or unfinalized lineage, nothing else.
Several cases can hit at once, and a Zone Sequencer remembers no verdict: at every poll it judges again
from the channel's current tip, keeping only the batches it published and has not seen on Bedrock yet.

- **Wait.** Nothing new is on Bedrock, or the reader cannot judge a batch yet.
  Nothing is applied or published; the batch waits, with every batch after it, until Bedrock, LEZ or the reader moves again.
  A restart is a Wait too: the reader resumes from the finalized state, the unfinalized lineage it persisted and its checkpoint.
- **Rebuild.** A Bedrock reorg replaced adopted LEZ blocks that no batch covered yet.
  The reader rebuilds the unfinalized lineage of its LEZ channel copy from the branch Bedrock holds now;
  the next batch covers the blocks adopted now.
- **Republish.** A batch of the Zone's fell out of Bedrock: a reorg orphaned its block, the mempool dropped it,
  finality landed on a lineage without it, or the reader was down through a reorg.
  The Zone Sequencer publishes it again, unchanged and in order, on the new tip, and keeps it until it is back.
  The same batch on the same parent is the same message, since a message id commits to the payload, the parent and the signer.
  A publish that fails is queued and goes out first at the next poll. A Zone Indexer only follows the reorg; nothing parks.
- **Correction.** A batch already on Bedrock carries a root, and the tree derived from LEZ no longer matches it.
  The rule in one line: a batch from an accredited key that starts at or before the tip and ends at or after it
  supersedes every batch it re-covers. In detail:
  - Two causes: a reorg dropped a LEZ block that a batch covered and the LEZ Sequencer produced that block again
    with other contents, or an accredited key published a wrong batch.
  - Every Zone Indexer parks the first such batch at the judge check, and its tip freezes before it.
  - The Zone Sequencer sees the tip root differ from its own tree and publishes a correction:
    a batch that starts at the first wrong batch's `from_lez_block_id`, ends at its current state,
    and carries, for every tree that differs, the changes that take the tree before that batch to the current tree.
    Its size is what changed since the wrong batch, not the whole trees.
  - The correction replays on the tree before the wrong batch and supersedes every batch it re-covers.
    To a reader whose tip froze before the wrong batch it is the next batch; the wrong batch stays parked there,
    the evidence, while a reader that applied it unjudged counts it superseded. Neither lists its root.
    A Zone Sequencer that parked the wrong batch itself, at the range or replay check, corrects the same way:
    its next batch starts right after its frozen tip.
  - The roots the correction re-covers leave the valid roots, in every registry of the channel;
    a proof made against one is made again at the newest valid root.

### The cases

The cases, from LEZ down to the reader:

| Case | Response | A Module meanwhile |
| --- | --- | --- |
| LEZ stops inscribing. | Wait: no LEZ block is adopted, so no batch, not even a heartbeat. | `MEMBERSHIP_PENDING`; no expiry either, since the clock is the LEZ blocks'; `RLN_ERR_NOT_READY` once the ready bound has passed. |
| A transaction the program reverted. | None: its receipt says so, and every reader skips it. | Nothing. |
| A privacy-preserving transaction. | None: its public root call and the messages it delivers to public accounts are read like any other. | Nothing. |
| A chained call: a message another program sends to the registration program. | Not handled by a reader, which cannot read it: the program MUST refuse it ([LEZ Requirements](#lez-requirements)). A reader counts the transaction as an inconsistency. | If the program accepts one, LEZ holds a membership the tree does not: it is paid for and never `MEMBERSHIP_ACTIVE`. |
| A Bedrock reorg orphans a LEZ inscription no batch covers. | Rebuild. | Nothing; the root comes a little later. |
| A Bedrock reorg orphans a LEZ inscription a batch covers, on Bedrock or in flight, and the LEZ Sequencer produces that block again with other contents. | Correction. | The roots from the wrong batch on leave the valid roots; proofs are made again. |
| A batch of the Zone's leaves Bedrock or never reaches it. | Republish. | Roots trail; the orphaned roots leave the valid roots until the batches are back. |
| An accredited key publishes a batch the derivation refutes: a change omitted or invented, a wrong root. | Correction, by an honest Zone Sequencer, from the wrong batch's block; every Zone Indexer parks the wrong batch, the evidence. | Roots trail; proofs are made again. |
| The changes of one LEZ block, or of a correction, exceed one inscription. | Not handled; a correction covers minutes of LEZ blocks as a rule, so this takes a wrong batch unnoticed for days. | Roots trail until the Zone operator intervenes. |
| A reader restarts, or rebuilds its tree. | Wait; a rebuilt tree judges the parked batches again. | Roots trail; `RLN_ERR_NOT_READY` from that registry access until it serves. |
| The Bedrock node a reader reads stands still, or is catching up after a restart. | Wait: the reader does not start while the node catches up, and warns when no block has come for long. | Roots trail at the Modules that read this node. |
| Every Zone Sequencer is down for longer than the Modules' ready bound, or every accredited key is lost. | Wait: a long outage is a late restart; lost keys are a governance case. Liveness is operational: more than one Zone Sequencer, and an alert when a heartbeat is late. | `RLN_ERR_NOT_READY` by design, rather than validating on roots that may miss a removal; new memberships `MEMBERSHIP_PENDING`. |

## LEZ Requirements

The registry depends on a registration program on LEZ, and this document requires the following of it.

The requirements follow the program the testnet runs, with two additions: an escrow that holds a refundable deposit,
and the fields that tie a registry to its Zone. Each "Testnet:" note below says where the deployed program still differs.

- **Clock.** A message that depends on time carries `now_ms`, the sender's reading of the LEZ clock.
  The transaction succeeds only in a block whose timestamp lies in `[now_ms, now_ms + 900,000)`; outside it, it is reverted.
  So `now_ms` is never ahead of the block and at most 15 minutes behind it. The program dates and judges a membership by `now_ms`.
- **Custody.** Every deposit sits in an escrow that only the program can spend;
  the program keeps no Merkle tree.
  Testnet: the deployed program takes a payment to the treasury instead of a deposit, at `Register` and again at every `Extend`,
  and still keeps a tree in a second program.
- **Accounts.** `ConfigState` is the anchor of the registry; one `MembershipState` exists per identity commitment.
  Timestamps are in milliseconds, durations in seconds:

  ```rust
  struct ConfigState {
      tree_id: [u8; 32],              // the registry this configuration belongs to
      price_per_unit: u128,           // deposit = rate_limit * price_per_unit
      treasury_account_id: [u8; 32],  // receives slashed deposits
      total_registrations: u64,       // open memberships
      max_total_rate_limit: u64,      // cap on current_total_rate_limit
      current_total_rate_limit: u64,  // sum of rate_limit over the open memberships
      active_duration_for_new_memberships_sec: u32,        // the term a Register or an Extend buys
      grace_period_duration_for_new_memberships_sec: u32,  // the grace period that follows the term
      min_rate_limit: u64,            // lowest rate_limit a Register may take
      max_rate_limit: u64,            // highest rate_limit a Register may take; below 2^16, the circuits' bound
      // added to the deployed program
      zone_channel_id: [u8; 32],      // Zone channel on Bedrock that carries the batches
      operator_account_id: [u8; 32],  // receives registration_fee
      registration_fee: u128,         // non-refundable, paid by Register and by Extend
      withdrawal_delay_for_new_memberships_sec: u32,       // Erase refunds from expiry + delay
  }

  struct MembershipState {
      rate_limit: u64,                       // messages per epoch; part of the rate commitment
      id_commitment: [u8; 32],
      grace_period_start_timestamp_ms: u64,  // end of the paid term: now_ms + active at Register
      active_duration_sec: u32,              // fixed at Register, from ConfigState
      grace_period_duration_sec: u32,        // fixed at Register, from ConfigState
      // added to the deployed program
      holder: [u8; 32],                      // the payer of Register; Erase refunds here
      deposit_amount: u128,                  // rate_limit * price_per_unit, held in the escrow
      withdrawal_delay_sec: u32,             // fixed at Register, from ConfigState
  }
  ```

  - A membership's expiry is `grace_period_start_timestamp_ms` plus its grace period.
    The grace period is the last part of a membership's life, `[grace_period_start_timestamp_ms, expiry)`:
    the member still proves in it, and `Extend` is accepted only in it.
  - The configuration of a registry never changes after the message that creates it; only its two counters move.
    The term, the grace period and the withdrawal delay of a membership are those of the configuration when it registered.
- **Withdrawal delay.** The withdrawal delay SHOULD cover the time a removal takes to reach every validator
  plus the time to detect a double-signal and include the `Slash`. Then every validator has stopped accepting the leaf,
  and any slash has landed, before the deposit can leave the escrow.
  - The number is set per deployment from what the running network shows: the removal latency
    (batch publishing, Bedrock inclusion, the earlier roots leaving the window and how far behind a validator reads)
    plus the slash latency, plus a margin.
  - The window is a count of batches, so the earlier roots leave it within that many heartbeat intervals
    however quiet the registry is ([Writes, roots and status](#writes-roots-and-status)): the removal latency has a bound,
    and a withdrawal delay above it keeps the deposit behind every proof the leaf can still make.
  - Testnet: the deployed program holds no deposit.
    `Slash` and `Erase` only remove the leaf, `Erase` from expiry on, so there is nothing to withdraw and no delay.
- **Rate limit bound.** `max_rate_limit` MUST be below 2^16: the RLN circuits bound `messageId` to 16 bits
  and do not range-check `userMessageLimit`, so a limit at or above 2^16 cannot be fully used.
  The registry is where the bound is enforced (yAcademy 2023 Low-1, RLN-01 of the internal circuit review).
- **Leaf indices.** The program assigns none: a leaf's index is the place of its `Register` among the registry's
  successful ones, which every reader counts the same way, and an index is never reused.
  A tree of depth 20 is full at 2^20, a cap the scaling below lifts.
  Testnet: the deployed program keeps a tree of depth 9 and fails at 512.
  - Capacity: a tree holds 2^20 memberships over its lifetime. Deposits come back: a round is register at the minimum `rate_limit`,
    wait out the term, the grace period and the withdrawal delay, `Erase`, register again with a new credential.
    A round costs `registration_fee` plus the LEZ transaction fee, so 2^20 rounds use up a tree
    at about `2^20 × registration_fee`.
  - Scaling: when a depth-20 tree is full, every reader opens the next one. Leaf index `i` lives in tree `i / 2^20`
    at position `i mod 2^20`, so nothing changes on LEZ: a batch names that tree in `tree_number` ([Batch format](#batch-format)).
    Each tree has its own root, a proof is made
    against the root of the member's tree, and validators keep one valid-root window per tree that still has live leaves.
    No circuit change and no hard capacity, at the cost of several roots in what the Module reads;
    readers and Modules grow this once a tree fills.
  - Chosen over a deeper tree: another depth needs its own circuit and proving key,
    and proofs grow with the depth.
  - Chosen over index reuse ("lowest free index" after `Erase` or `Slash`).
    The monotonic index keeps the registry's state at the tree plus one count,
    and makes the scaling tree a pure function of the index.
    - The free set is not derivable from the tree: an expired membership nobody erased has an empty leaf
      yet still owns its index, since an `Extend` can bring it back.
    - Every reader and every snapshot would carry the free set as extra state, a rule every reader mirrors exactly.
- **Closed accounts.** `Erase` and `Slash` empty the membership account.
  The same identity commitment can register again after that, as a new membership with a new leaf index;
  while its account is not empty, a second `Register` for it is refused.
- **Holder only.** The program MUST accept an `Extend` and an `Erase` only from the membership's holder:
  nobody else acts on a membership.
  - An `Extend` moves the expiry by a whole term and `Erase` waits for the expiry,
    so anyone else could keep the holder's deposit in the escrow for one `registration_fee` per term.
  - `Slash` is the one exception, by design: whoever holds the identity secret sends it.
  - A holder that never sends `Erase` leaves its membership open: the deposit stays in the escrow
    and its `rate_limit` stays counted in `current_total_rate_limit`.
  - Testnet: the deployed program accepts an `Extend` from any funded account and an `Erase` from anyone.
- **Receipts.** LEZ MUST record in every block, under the block hash, whether each transaction succeeded.
  A reader applies a message only from a transaction that did, and trusts the receipt as it trusts the block.
- **Messages that describe the change.** The messages below are the only input of the derivation rules,
  so each carries every value the rules use: `tree_id` and the identity commitment in all four, `rate_limit` in `Register`,
  `now_ms` in `Register` and `Extend`, the identity secret in `Slash`; the durations come from the configuration.
  - `tree_id` names the registry within the program: one deployed program hosts several registries,
    each with its own `ConfigState`, membership accounts and escrow under that id.
  - The leaf index is in no message: it is the order of the registry's successful `Register` messages.
  - A reader reads the registry's configuration once, from `Initialize`, and keeps the two counters in step itself.
- **No chained calls from other programs.** The program MUST accept `Register`, `Extend`, `Erase` and `Slash`
  only as the root call of a transaction or as a message a privacy-preserving transaction delivers,
  and MUST refuse one that reaches it as a chained call, the message another program sends while a transaction executes.
  A chained call is not in the block, so the change it makes would reach no reader.
  Testnet: the deployed program does not refuse a chained `Register`, `Extend`, `Erase` or `Slash` yet.

![A membership account's states](images/rln-membership-zone-membership-account.png)

| Account before | Action | Account after |
| --- | --- | --- |
| empty | `Register` | open |
| open | `Extend` by the holder, in the grace period | open, later expiry |
| open | `Erase` by the holder, after expiry + withdrawal delay | empty, deposit refunded |
| open | `Slash`, with the identity secret | empty, deposit slashed |

The program's messages, as the deployed program has them, with the added configuration fields:

```rust
enum Message {
    // sent to the account of the registry's owner, which signs; tree_id is derived from the owner and tree_label
    Initialize {
        tree_label: [u8; 32],
        price_per_unit: u128,
        treasury_account_id: [u8; 32],
        max_total_rate_limit: u64,
        active_duration_for_new_memberships_sec: u32,
        grace_period_duration_for_new_memberships_sec: u32,
        min_rate_limit: u64,
        max_rate_limit: u64,
        // added to the deployed program
        zone_channel_id: [u8; 32],
        operator_account_id: [u8; 32],
        registration_fee: u128,
        withdrawal_delay_for_new_memberships_sec: u32,
    },
    // sent to the configuration account
    Register { tree_id: [u8; 32], id_commitment: [u8; 32], rate_limit: u64, payer: [u8; 32], now_ms: u64 },
    // sent to the membership account
    Slash    { tree_id: [u8; 32], id_commitment: [u8; 32], identity_secret: [u8; 32] },
    Extend   { tree_id: [u8; 32], id_commitment: [u8; 32], payer: [u8; 32], now_ms: u64 },  // payer: the holder
    Erase    { tree_id: [u8; 32], id_commitment: [u8; 32], now_ms: u64 },  // signed by the holder
}
```

The messages the program's own accounts send each other are internal: the program refuses them from anyone else,
and a reader never sees one as a successful root call.
Testnet: the deployed `Initialize` also names its tree program, a second message creates that tree,
and `Slash` and `Erase` carry the leaf index as a hint for it.

The table leaves `tree_id` out of each message:

| Action | Signer | Allowed when | Effect |
| --- | --- | --- | --- |
| `Register{id_commitment, rate_limit, payer, now_ms}` | `payer`, a funded account | `rate_limit` within the bounds; `current_total_rate_limit + rate_limit` at most `max_total_rate_limit`; membership account empty | deposit `rate_limit × price_per_unit` to the escrow, `registration_fee` to `operator_account_id`; `payer` becomes the holder; the term ends at `now_ms` plus the active duration; both counters go up |
| `Extend{id_commitment, payer, now_ms}` | `payer`, the holder | open; `payer` is the holder; `now_ms` in the membership's grace period | `registration_fee` to `operator_account_id`; `grace_period_start_timestamp_ms` moves forward by the grace period plus the active duration; the deposit stays |
| `Erase{id_commitment, now_ms}` | the holder | open; sent by the holder; `now_ms` at or past the membership's expiry plus its withdrawal delay | deposit refunded to the holder; account emptied; both counters go down |
| `Slash{id_commitment, identity_secret}` | anyone | open; `poseidon(identity_secret)` is the identity commitment | deposit to `treasury_account_id`; account emptied; both counters go down |

There is no early exit: a membership lasts until its expiry.

## Module Requirements

The Module uses this registry through RLN-API, under the `logos` namespace binding of RLN-API Appendix A.
Everything not stated here is as in RLN-API; this document requires the following.

![The Module, its registry access and LEZ](images/rln-membership-zone-module.png)

| From | To | What | Trust |
| --- | --- | --- | --- |
| Registry access | Module | valid roots, slashed identity secrets, Merkle proof path, membership state, `ConfigState`, LEZ clock | the accredited keys, for the roots ([Registry access](#registry-access)) |
| Module | LEZ Sequencer | `Register`, `Extend`, `Erase`, `Slash` | the LEZ Sequencer, for the receipt |
| Module | User interface | RLN-API | |

### Registry access

The Module reads from the registry the valid roots, the slashed identity secrets,
its Merkle proof path at the newest valid root, its membership state, `ConfigState` and the LEZ clock.

- A wrong answer can make it generate proofs that fail, stop it generating, make it miss the grace period or report a wrong status.
  It cannot move funds: only the holder sends `Extend` and `Erase`, and the refund goes to the holder.
- Only the roots need trust. A wrong path fails to reproduce the root at the Module itself, before any proof leaves it;
  a wrong state only misreports; a wrong secret matches no proof.

**Where the roots come from.** A Module takes its roots in one of two ways, its deployment choice:

- **From a Zone Sequencer.** The Module reads everything from a Zone Sequencer it is configured with, the roots included.
  This is the simplest way, for a Module whose operator runs the Zone or trusts who does.
  The Module's registry is then as available as that Zone Sequencer; with several, the Module takes the first that answers.
- **From Bedrock.** The Module's own node is a Bedrock node, so the Module reads the Zone channel itself.
  Without a tree it cannot replay a batch: it checks the range and the accredited signature of every batch
  and takes the `root_after` of its tree's entries as soon as the batch is adopted.
  A Zone Sequencer then serves only the path, the state and the slashed identity secrets,
  and the path is checked against those roots.
  No Zone Sequencer can tell this Module a root it did not publish to everyone.

Either way a root is taken when its batch is adopted on Bedrock, so every Module holds the same valid roots.
One difference: a Module that reads Bedrock cannot replay a batch, so it also takes the root of a batch
a reader parks at the replay check, until the correction that follows.

**Who is trusted for the roots.** Either way the Module trusts the accredited keys. It holds no tree,
so it can check who signed a batch, not what the batch holds: a batch with an invented member, or without a removal,
is a valid root at every Module from the moment it is adopted. What bounds that:

- With several Zone Sequencers, each judges the others' batches against its own tree and answers a wrong one
  with a correction at its next turn, minutes later ([Zone Sequencer](#zone-sequencer)).
  This, and not only liveness, is why the Zone runs more than one.
- With one Zone Sequencer, as at first, nobody else can correct: a wrong batch stands until that Zone Sequencer corrects itself.
- A compromised key keeps its turns until it is taken off the channel, and Zone Sequencers that share a fault agree on the wrong root.
  Behind both stands the Zone Indexer.

**A Zone Indexer to confirm.** A Module's node MAY also run a Zone Indexer, or the Module MAY name one somebody else runs:

- It derives the tree from the finalized LEZ blocks and judges every batch once they reach it,
  hours after the root was first used.
  It is never where a Module takes the roots it proves or validates with:
  two Modules whose roots were hours apart would refuse each other's proofs.
- It tells what it parked to anyone who asks, and can do no more: it holds no accredited key.
  A Module that reads one stops generating and validating while it serves a stall, and reports.
- Running one costs a tree: about 64 MB at the leaf capacity. Testnet: a few megabytes.

A Module configured with several sources that disagree on the root for the same `to_lez_block_id`
MUST stop generating and validating and report, rather than follow a majority:
one of them misread LEZ or Bedrock, or lies, and a majority can be wrong against Bedrock.

### Writes, roots and status

- **Writes to LEZ.** The Module sends `Register`, `Extend` and `Erase` from the funded account, the holder,
  and `Slash` from any funded account, to the LEZ Sequencer, and reads back only the receipt.
- **Roots at adoption.** A root is valid as soon as its batch is adopted on Bedrock, minutes after its LEZ block.
  Every Module follows this one rule, so all of them hold the same roots.
  - Nobody waits for finality. It takes hours, about 18 at the protocol default of 2160 blocks,
    and Modules that took their roots at different moments would refuse each other's proofs. Testnet: 8 to 10 hours.
  - A Bedrock reorg can orphan a batch for a while. Its root leaves the valid roots until the batch is published again,
    and a proof made against it is made again ([Failure Handling](#failure-handling)).
  - Finality confirms afterwards: a Zone Indexer judges each batch once the finalized LEZ blocks reach it,
    and its stall tells a Module of a wrong one.
- **Valid-root window.** A validator accepts a proof against any root in its window:
  the newest valid root of its registry's tree, and each earlier one until the window drops it.
  The window length is a count of batches: an earlier root is dropped once that many batches have applied
  after the batch that replaced it, whatever they carry, a heartbeat or the changes of another registry included.
  The newest root is never dropped, and each root carries the `to_lez_block_id` of its batch.
  - Why an earlier root stays, across a removal too: a proof made just before a batch reaches the validators must not fail for it.
    Dropping the earlier roots at every removal would fail the proofs in flight of every member,
    and expiry alone removes leaves all the time.
  - What it costs: a removed leaf still proves against the earlier roots until the window has dropped them,
    which takes as many batches as the window is long: at most that many heartbeat intervals, on a quiet registry too.
    A Zone that stops publishing does not stretch it: past the ready bound every Module answers `RLN_ERR_NOT_READY`.
    An expired membership gains that time, within its own `rate_limit`;
    a slashed one is refused by its revealed secret (Slashed before removed, below).
    A proof does not tell which leaf it was made for, so a validator cannot keep the earlier roots and exclude a removed leaf.
  - A root that a correction supersedes, or whose batch a reorg drops, leaves the window at once.
  - Every validator reads the same batches in the same order, so all hold the same window up to how far each has read Bedrock.
  - The length: validators read Bedrock at slightly different times, so the window has to hold a root long enough
    for a validator ahead of a proof generator to still hold the generator's root.
    Longer covers more skew, shorter bounds how long a removed leaf still proves.
    The length is set per deployment. Testnet: the newest five roots, counted as roots,
    so an earlier root leaves only when newer roots push it out.
- **Roots for proofs.** A proof generator SHOULD prove against the newest valid root its registry access serves.
  A validator that receives a proof against a root it does not hold first reads the batches
  its registry access has served since, and checks its window again; a root it still does not hold is invalid.
  It runs this at most once per Bedrock block interval, so unknown roots cannot make it poll.
- **Slashed before removed.** A `Slash` reveals the identity secret, and the leaf still proves against every root
  in the window that holds it: from the `Slash` until the roots from before the batch carrying its `Remove`
  have left the window.
  - A reader serves the identity secret of every such `Slash` with the valid roots, from the LEZ block that holds it.
  - A validator SHOULD refuse a proof made with one of them. With the proof's `share_x`, `share_y` and nullifier
    and a secret `s`, the proof is refused when the hash of `(share_y - s) / share_x` equals the nullifier (RLN-V2):
    one hash per secret. A validator that recovered the secret itself does the same without waiting for a reader.
  - The secrets need no trust. One that belongs to no member matches no proof,
    and one that matches a proof is a secret somebody else already holds.
  - A validator that holds no secret accepts at most `rate_limit` messages per epoch from the slashed leaf
    for that time, the spam its member could send anyway.
- **Ready.** A Module is ready while its registry access answers
  and the newest applied batch it serves, a heartbeat included, is no older than the ready bound,
  a Module parameter set above the Zone's heartbeat interval. The age of a batch is the Module's own clock
  less the LEZ timestamp at the batch's `to_lez_block_id`;
  otherwise it answers `RLN_ERR_NOT_READY` rather than validating on roots that may miss a removal.
- **Binding.** The anchor account is `ConfigState`.
  - `funding_holding_account_id` is the `payer` of `Register`: it pays the deposit and `registration_fee`.
    It SHOULD be a public account:
    `Erase` refunds the holder, and a refund to a private account id lands in an account no key can spend.
  - `rate_limit` is the `rate_limit` of `Register`. The program has no default and grants no other value than the one asked:
    without the option the Module's configuration supplies it,
    and the Module answers `RLN_ERR_PERMANENT` to a value outside `min_rate_limit` and `max_rate_limit` without sending anything.
  - The time base is the LEZ clock its registry access serves, in Unix milliseconds.
    The durations of `ConfigState` and of `MembershipState` are in seconds.
  - The active duration is the registry's: a Module chooses none.
  - `Extend` has no call in RLN-API. Whether a Module renews is its configuration;
    one that does sends `Extend` once its membership is `MEMBERSHIP_GRACE_PERIOD`, the only time the program accepts it,
    and only for a membership its own funded account holds.
  - `Erase` is the Withdrawal extension of RLN-API,
    and `ConfigState` is what its Registry parameters read extension returns.
  - The Module configuration names its LEZ access and its registry access: where its roots come from,
    the Zone Sequencer endpoints, and the Zone Indexer that confirms, if it has one.
- **Registration.** The Module sends `Register` with `now_ms` set to the LEZ clock its registry access serves,
  and `payer` set to its funded account; `Extend` and `Erase` take `now_ms` the same way.
  - That clock is the newest adopted LEZ block, minutes behind LEZ. A registry access more than 15 minutes behind
    makes every such transaction fail, reverted and charged, so a Module that is not ready sends none.
  - The program dates the term from `now_ms`, not from the block that includes the transaction,
    so a transaction held back before sending shortens the term, by at most the 15 minutes LEZ allows. The Module sends at once.
  - Under delegated registration the membership provider sends that same `Register` from its own funded account
    and therefore becomes the holder. Nothing on LEZ or in the registry tells the two apart.
    Only the holder can `Extend` or `Erase`, so the provider renews and closes such a membership,
    and the refund goes to the provider.
- **Usability.** The Module generates proofs only while three things hold: its membership account is open,
  the LEZ clock is before its expiry, and its leaf is live in a root of the valid-root window.
  It stops as soon as one of them fails. This protects an honest Module only.

### Membership status

`MembershipStatus` follows RLN-API, read from the membership state and the valid roots the registry access serves.
A leaf is usable only from the first valid root that holds it, and LEZ moves ahead of that;
the cases below state what the Module reports in between:

- **Registered on LEZ, no valid root holds the leaf yet**: `MEMBERSHIP_PENDING`, never `MEMBERSHIP_FAILED`.
  The confirmation window covers LEZ inclusion, the batch and its adoption on Bedrock.
- **Expired on the LEZ clock, removal not yet in a valid root**: `MEMBERSHIP_EXPIRED` at once.
- **Past the withdrawal delay on the LEZ clock its registry access serves**: `MEMBERSHIP_ERASED_AWAITS_WITHDRAWAL`, not before.
  Testnet: never reported, since there is no deposit to recover;
  an expired membership stays `MEMBERSHIP_EXPIRED` until its `Erase`.
- **Closed by `Erase` or `Slash` on LEZ**: `MEMBERSHIP_ERASED` or `MEMBERSHIP_SLASHED` at once,
  from the LEZ transaction that closed the account, whether or not a valid root carries the removal yet; batches do not carry the reason.
- **Membership account held by someone else**, neither the Module's funded account nor its membership provider's: counts as absent, `MEMBERSHIP_FAILED` after the confirmation window;
  the Module registers again with a new identity credential.

## Copyright

Copyright and related rights waived via [CC0](https://creativecommons.org/publicdomain/zero/1.0/).

## References

- [RLN-API](https://lip.logos.co/anoncomms/raw/rln-api.html)
- [RLN Membership Allocation](https://lip.logos.co/anoncomms/raw/rln-membership-service.html)
- [32/RLN-V1](https://github.com/logos-co/logos-lips/blob/master/docs/anoncomms/draft/32/rln-v1.md)
- [RLN-V2](https://lip.logos.co/anoncomms/raw/rln-v2.html)
- [Zerokit-API](https://lip.logos.co/anoncomms/raw/zerokit-api.html)
- [Logos Oracle Zone](https://lip.logos.co/anoncomms/raw/logos-oracle-zone.html)
- [Logos glossary](https://docs.logos.co/get-started/glossary)
- [Bedrock v1.1 Mantle specification](https://lip.logos.co/blockchain/raw/bedrock-v1.1-mantle-specification.html)
- [Cryptarchia v1](https://lip.logos.co/blockchain/raw/cryptarchia-v1-protocol.html)
- [Storage Markets](https://lip.logos.co/blockchain/raw/storage-markets.html)
- [Execution Market](https://lip.logos.co/blockchain/raw/execution-market.html)
- [LEE v0.3 specification](https://lip.logos.co/blockchain/raw/lez/lee-v0.3-specifications.html)
- [Zone SDK](https://github.com/logos-blockchain/logos-zone-sdk/tree/v0.2.1)
- [LEZ](https://github.com/logos-blockchain/logos-execution-zone/tree/v0.4.1): the block, its transactions and their receipts
- [logos-lez-rln](https://github.com/logos-co/logos-lez-rln): the current `logos` registry
