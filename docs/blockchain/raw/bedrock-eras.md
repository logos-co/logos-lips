# BEDROCK-ERAS

| Field | Value |
| --- | --- |
| Name | Bedrock Eras |
| Slug | 247 |
| Status | raw |
| Category | Standards Track |
| Editor | Marcin Pawlowski <marcin@logos.co> |
| Contributors |  |

<!-- timeline:start -->

## Timeline

<!-- timeline:end -->

# Revision History

| **Version** | **Changes** | **Date** |
| --- | --- | --- |
| 1.0.0 | Initial revision. | 2026-09-04 |
| 1.1.0 | Added the `mempool` section, the transaction time to live and the retirement grace of [Mempool](mempool.md). | 2026-11-10 |
| 1.2.0 | Follows the private ledger of Mantle: `gas_profile` holds no `channel_transfer` or `leader_claim`, `block_rewards` holds the parameters of [Block Rewards](block-rewards.md#parameters) and the Blend share, from which the constants of the integer block reward derive, and a reward claim is verified under the era of the block that carries it, its acceptance window under the era of the block it references. Links point to `bedrock-mantle.md`, `bedrock-block-construction.md`, `bedrock-mantle-encoding.md`, `proof-of-work.md`, `cryptarchia-protocol.md` and `cryptarchia-bootstr-sync.md` | 2026-12-11 |
| 1.2.1 | The number of slots of an epoch times `max_transactions_size` is below $`2^{64}`$, so that the usage of an epoch of [Storage Markets](storage-markets.md#state-variables) fits a `uint64` | 2026-12-15 |
| 1.3.0 | Added schedule fingerprints: a block header carries the first two bytes of the fork digest of the next era of its proposer's schedule, or of the era in force when the schedule holds no later era, which no rule reads, and a node should change the schedule it reports from only at the first slot of an epoch, and keep that schedule across restarts ([Readiness](#readiness), [Schedule Fingerprint](#schedule-fingerprint)). | 2026-12-15 |
| 1.4.0 | Encoded `target_peering_degree`, `verification_rate_per_second` and `core_handshake_deadline_in_rounds` as `UINT64`, which changes every era digest and fork digest. A record keeps the values [Blend](blend-protocol.md) derives from it within 64 bits and its quotas within the 20 bits of the [Proof of Quota](proof-of-quota.md#public-values), and keeps the sum of `transaction_ttl_in_seconds` and `retirement_grace_in_seconds` below $`2^{64}`$. | 2026-12-21 |
| 1.5.0 | Encoded `learning_rate` as a ratio above 0 and at most 2, dropped the lower bound that Total Stake Inference put on `slot_activation_coeff`, and bounded the epoch length. | 2026-12-22 |
| 1.6.0 | Every record meets the parameter rules of [Proof of Work](proof-of-work.md) and of the Blend core quota. | 2026-12-22 |
| 1.7.0 | Every era of a schedule starts before slot $`2^{64}`$, and no epoch starts at or after it. | 2026-12-22 |
| 1.8.0 | Bounded the uncle reference window of each record by its Lottery Constants Finalization phase and by `T_M`, and of each era by the Lottery Constants Finalization phase of the era before it, due to updated [Cryptarchia Protocol](cryptarchia-protocol.md) (uncle references). | 2026-12-24 |
| 1.9.0 | Added the finality window `K` and the finality floor `φ` to the `cryptarchia` section. The rules on fork choice and the latest immutable block read `K`. | 2026-12-24 |
| 1.10.0 | `epoch_config` counts the phases in multiples of `K`, and the first two phases together last at least the `ℓ` of [Epoch Schedule](cryptarchia-protocol.md#epoch-schedule). The new `retained_share` holds `gamma` of [Total Stake Inference](cryptarchia-total-stake-inference.md), due to updated [Cryptarchia Protocol](cryptarchia-protocol.md) (epoch schedule). | 2026-12-24 |

# Introduction

The rules and parameters of the protocol change over the life of the chain. Every node must still apply the same rules to the same block, including a node that syncs blocks made before a change.

Eras make this possible. An era is a range of consecutive epochs ([Cryptarchia Protocol](cryptarchia-protocol.md#epoch)) governed by one set of protocol rules. Each release of the node software carries a schedule of eras, so every node changes rules at the same epoch and validates each block under the rules of the block's era.

This document specifies the era schedule and the parameter record of an era, which era governs chain data and the network layer, the migration of the chain state between eras, the transition period at an era boundary, and the protocol identifiers. The rules an era applies are specified where they are defined, in [Cryptarchia Protocol](cryptarchia-protocol.md), [Mantle](bedrock-mantle.md), [Blend Protocol](blend-protocol.md), [Proof of Work](proof-of-work.md) and the other Bedrock specifications.

# Overview

The history of the chain is divided into eras. Each era is a range of consecutive epochs under one set of rules and one set of parameters. Every release carries a schedule that says at which epoch each era begins. The schedule is not read from the chain, so a node learns of a new era by installing a release that names it.

```mermaid
---
displayMode: compact
config:
  gantt:
    useWidth: 800
---
gantt
    title Slots, epochs and eras, for an example schedule
    dateFormat X
    axisFormat slot %s
    tickInterval 10second
    todayMarker off
    section Epochs
        epoch 0 : p0, 0, 10s
        epoch 1 : p1, after p0, 10s
        epoch 2 : p2, after p1, 15s
        epoch 3 : p3, after p2, 15s
        epoch 4 : p4, after p3, 15s
    section Blocks
        era 0 rules : r0, 0, 20s
        era 1 rules : r1, after r0, 30s
        era 2 rules : r2, after r1, 15s
    section Chain state
        migration at slot 20 : milestone, m1, after r0, 0s
        migration at slot 50 : milestone, m2, after r1, 0s
    section Network
        era 0 protocols : n0, 0, 23s
        era 1 protocols : n1, after r0, 33s
        era 2 protocols : n2, after r1, 15s
    section Transition
        old era draining : crit, t1, after r0, 3s
        old era draining : crit, t2, after r1, 3s
```

In this example, the epochs of era 0 are 10 slots long. The schedule starts era 1 at epoch 2, with epochs of 15 slots, and era 2 at epoch 4. An era begins at the first slot of its first epoch: slot 20 for era 1 and slot 50 for era 2. The rules for blocks change exactly at that slot. There, a migration carries the chain state into the new era and leaves unchanged everything the new era does not redefine. Nodes validate the first block at or after that slot against the migrated state. The network follows the local clock: when the clock reaches that slot, a node moves to the protocols of the new era. It keeps those of the old era for a short transition period, only for the messages already in flight, then drops them. The lengths are not to scale. An epoch lasts days, and a transition period lasts seconds.

A node validates a block under the era of the block's slot. It talks to its peers under the era its own clock has reached. A node that syncs from genesis therefore validates old blocks under old rules while it talks to the network under the current ones.

```mermaid
---
config:
  themeVariables:
    fontSize: 13px
  sequence:
    mirrorActors: false
    messageMargin: 20
    boxMargin: 4
    noteMargin: 4
    actorMargin: 40
---
sequenceDiagram
    participant P as a peer
    participant N as a node in era 2
    Note over P,N: sync protocol of era 2
    P->>N: block of slot 7
    Note right of N: validated under era 0
    P->>N: block of slot 31
    Note right of N: validated under era 1
    P->>N: block of slot 56
    Note right of N: validated under era 2
```

The node fetches every block over the sync protocol of era 2, the era of its clock. It validates each block under the rules of the era of the block's slot.

Each era has a fork digest, a hash of the chain and of the schedule up to that era. Protocol identifiers and transactions carry it. Two releases share their protocol identifiers for every era before the first era where their schedules differ, and for no era from it on.

```mermaid
---
config:
  gitGraph:
    mainBranchName: "both releases"
    showCommitLabel: false
---
gitGraph
    commit tag: "genesis"
    commit tag: "era 0"
    commit tag: "era 1"
    branch "release A"
    commit tag: "era 2, parameters A"
    checkout "both releases"
    branch "release B"
    commit tag: "era 2, parameters B"
```

Both releases share the fork digests of eras 0 and 1, and with them the protocol identifiers of those eras. Their era 2 parameters differ, so their era 2 fork digests and protocol identifiers differ too.

The protocol that finds peers carries the genesis block ID in its identifier instead of a fork digest. The protocol that describes peers announces the genesis block ID as its protocol version. Both are the same in every era.

A node whose release misses an upgrade keeps applying the rules it knows. It warns its operator when a peer advertises a fork digest the node does not know, which shows that the peer runs a schedule the node's release lacks.

```mermaid
---
displayMode: compact
config:
  gantt:
    useWidth: 800
---
gantt
    title Two releases, for an example schedule
    dateFormat X
    axisFormat slot %s
    tickInterval 10second
    todayMarker off
    section Epochs
        epoch 0 : p0, 0, 10s
        epoch 1 : p1, after p0, 10s
        epoch 2 : p2, after p1, 15s
        epoch 3 : p3, after p2, 15s
        epoch 4 : p4, after p3, 15s
        epoch 5 : p5, after p4, 15s
        epoch 6 : p6, after p5, 15s
    section Release B
        era 0 : b0, 0, 20s
        era 1 : b1, after b0, 30s
        era 2 : b2, after b1, 45s
    section Release A
        era 0 : a0, 0, 20s
        era 1 : a1, after a0, 75s
    section A warns
        unknown fork digest : milestone, w1, after b1, 0s
```

In this example, release A knows eras 0 and 1. Release B adds era 2 from epoch 4. At slot 50, the nodes of release B enter era 2 and advertise its fork digest. A node of release A does not know that digest and warns its operator. It keeps applying the rules of era 1.

Before slot 50, no protocol identifier carries the fork digest of era 2, so nothing on the network shows which nodes run release B. Block headers show it: each carries the [schedule fingerprint](#readiness) of its proposer, taken from the fork digest of the next era of its schedule. During era 1, a node of release A, which schedules no later era, reports the fingerprint of era 1. A node updated to release B reports that of era 2 from the next epoch. The share of the blocks that carry the fingerprint of era 2 estimates the share of the stake that is ready for it, which a node of release B can measure, as it knows that fingerprint.

A node whose release lacks the rules of an era it must apply halts when it starts or imports a checkpoint.

# Protocol

## Schedule and Parameter Records

Every node must know, for any slot or epoch, which era's rules apply.

A release carries one **era schedule** per network. Each entry gives the first epoch number of an era and its **parameter record**. The record holds the values the era gives to the constants that may change between eras, from [Blend Protocol](blend-protocol.md), [Cryptarchia Protocol](cryptarchia-protocol.md), the [Service Declaration Protocol](bedrock-service-declaration-protocol.md) (SDP), [Proof of Work](proof-of-work.md), [Execution Market](execution-market.md), [Storage Markets](storage-markets.md), [Block Rewards](block-rewards.md) and [Mantle](bedrock-mantle.md). Its encoding starts with a version, which names the era's rules, the layout of its blocks and the fields of the record, followed by its fields, section by section ([Era Parameters](#era-parameters)).

Every slot and every epoch belongs to the last era that begins at or before it. An era may change the epoch length and the slot length, so a node computes the start of each era from the era before it ([Era Boundaries](#era-boundaries)):

- the first slot of an era is the previous era's first slot plus the previous era's length in slots: its number of epochs times its epoch length;
- the start time of an era is the previous era's start time plus the previous era's duration: its number of slots times its slot length.

A schedule changes only under these rules ([Era Schedule](#era-schedule)):

- a release may add or change an era only for an epoch that has not begun;
- a release must not move a published era to an earlier first epoch;
- a release must not change the rules of a published era, or the migration into it, without giving the era a new version;
- an era must not change how the [Cryptarchia Fork Choice Rule](fork-choice.md) compares chains whose common ancestor lies less than $`K`$ slots before the later of their tips, where $`K`$ is the smaller of the finality windows ([Constants](cryptarchia-protocol.md#constants)) of the era and the era before it.

## Fork and Era Digests

Nodes whose releases apply different rules must not exchange data that they would read differently.

Each era has an **era digest**, a hash of its first epoch number and parameter record. It also has a **[fork digest](#fork-digest)**, a hash of the genesis block ID ([Bedrock Genesis Block](bedrock-genesis-block.md)) and the era digest of every era up to it.

```mermaid
---
config:
  flowchart:
    wrappingWidth: 260
---
flowchart BT
    g["genesis block ID"] --> f["fork digest of era 1"]
    d0["era digest of era 0"] --> f
    d1["era digest of era 1"] --> f
    e0["first epoch number<br/>of era 0"] --> d0
    p0["parameter record<br/>of era 0"] --> d0
    e1["first epoch number<br/>of era 1"] --> d1
    p1["parameter record<br/>of era 1"] --> d1
```

Every transaction and most protocol identifiers carry the fork digest of their era. Two releases have the same fork digests up to the first era where their schedules differ, and different ones from that era on ([Era Schedule](#era-schedule)).

## Chain Data

A node handles data from more than one era. A syncing node downloads old blocks, and a transaction signed just before a boundary may arrive after it.

A node interprets each piece of chain data under one era:

- a block or proposal, and everything it carries: the era of its slot;
- a transaction, when parsing it: the era whose fork digest it carries;
- an active message, when verifying it: the era of the epoch it is for;
- the acceptance window of a reward claim: the era of the slot of the block it references;
- a comparison of two chains: the era of the slot of their common ancestor.

[Era of Chain Data](#era-of-chain-data) specifies the rules behind this list:

- A node learns the era before it parses the rest. The slot comes first in the encoding of every block and proposal, and the fork digest comes first in every transaction, each in an encoding no era changes.
- A block may include a transaction that carries the fork digest of the block's era or of an earlier era, unless an era has refused those of the eras before it.
- The fork choice rule of every era reads only the block tree and the slots of its blocks. The latest immutable block moves to its child under the $`K`$ and $`\phi`$ of its own era ([Commit](cryptarchia-protocol.md#commit)).
- At startup and on checkpoint import ([Bootstrapping from Checkpoint](cryptarchia-bootstr-sync.md#bootstrapping-from-checkpoint)), a node halts if its release lacks the rules of an era it must still apply, from the era of the latest immutable block to the era in force.

## Chain State

A new era may change what the chain state holds and how it is laid out, while the state built under the previous era must carry over.

Between eras, the **recorded chain state** passes through a **[migration](#era-migration)** that the new era defines.

A node migrates state recorded in an earlier era before it uses it:

- it validates a block against its parent's state, with every migration from the parent's era to the block's era applied in order;
- it derives a value for an epoch from the chain state as of a slot, migrated to the epoch's era;
- it builds a block from its mempool against its parent's state, migrated to the block's era ([Block Building View](mempool.md#block-building-view)).

The epoch state, the Blend difficulty and the proof-of-work reward derived for an epoch follow the rules of the epoch's own era ([Era Migration](#era-migration)).

## Network Layer

Peers must exchange messages only under rules they share. Their clocks reach a boundary at slightly different times, and messages already on their way at the boundary must still arrive.

A node runs its network protocols under the **era in force**, the era of the current slot by its local clock. Their identifiers and gossipsub topics ([P2P Network](../draft/p2p-network.md)) carry the fork digest of their era. The identifier of Kademlia carries the genesis block ID instead, and identify announces it as its protocol version ([Network Protocol Identity](#network-protocol-identity)).

Each message a node sends goes out on the identifiers of one era: the era in force for what it generates, accepts or broadcasts, and the era of the arriving connection for a Blend message it relays or releases and for the proposal that message carries ([Network Protocol Identity](#network-protocol-identity)).

When the era in force changes, the node keeps the network protocols of the previous era for the **[Era Transition Period](#era-transition-period)**, whose length is the previous era's Blend Transition Period, only for what is already in flight on them:

- it opens and accepts no new connection, request or subscription under the previous era;
- during the period, it validates each Blend message under the era of the connection it arrived on;
- when the period ends, it drops the identifiers of the previous era, with every synchronization request not yet served on them;
- a node whose request is dropped continues downloading under the new era.

```mermaid
stateDiagram-v2
    direction LR
    state "era n−1 in force" as a
    a: protocols named by the fork digest of era n−1
    state "era n in force" as n {
        direction LR
        state "Era Transition Period" as b
        b: protocols of era n, and of era n−1 for what is in flight
        state "after the period" as c
        c: protocols named by the fork digest of era n
        [*] --> b
        b --> c: the period ends
    }
    a --> n: clock reaches the first slot of era n
```

## Outdated Releases

A node learns of an era only from the schedule of its release. A node that misses an upgrade therefore keeps applying the rules it knows, while its fork digest separates it from the upgraded nodes.

The node still meets upgraded peers, because peer discovery does not depend on the fork digest. It warns its operator when one of them advertises a fork digest the node does not know ([Network Protocol Identity](#network-protocol-identity)).

## Readiness

Before an era begins, the chain must show how much of the stake runs a release that schedules it.

A node's **schedule fingerprint** at a slot is the first two bytes of the fork digest of the next era in its schedule, the first that has not begun at that slot, or, when its schedule holds no later era, of the era of that slot ([Schedule Fingerprint](#schedule-fingerprint)). A node reports its schedule fingerprint in the `schedule_fingerprint` field of every block header it proposes ([Header](bedrock-block-construction.md#header)):

- leaders win slots in proportion to the stake they hold, so the share of the blocks of a period that carry a fingerprint estimates the share of the stake whose nodes run a schedule with that fingerprint; a node that proposes no block does not show;
- the fork digest of an era covers no era after it ([Fork Digest](#fork-digest)), so nodes whose schedules agree up to their next era report the same fingerprint, whatever eras they schedule after it. A node of an older release, whose schedule ends with an era that has not begun, therefore counts the nodes of newer releases, which keep its eras and schedule more, among the stake that is ready for that era;
- an era begins at the first slot of an epoch ([Era Boundaries](#era-boundaries)). At that slot, the nodes whose schedule holds an era after it all switch to that era's fingerprint, and the nodes whose schedule ends with it keep reporting its fingerprint, now that of the era in force;
- a node should change the schedule it reports from only at the first slot of an epoch, across restarts. It keeps that schedule, as the first epoch and the first two bytes of the fork digest of each of its eras, rather than the fingerprint it gives, which changes when an era begins. When it starts, as after installing a release that changes its schedule, it reports the fingerprint that the schedule it kept gives, or that of the era in force if it has kept none, until the next epoch begins. It reports from its own schedule, and keeps it, from the first slot of that epoch, or at once if both give the same fingerprint. A node that starts again with the schedule it kept, even in an era that began while it was stopped, thus reports what the other nodes of that schedule report. The nodes whose schedule changes within one epoch switch at the same slot, and the share steps once for all of them rather than at each restart. The share then trails the upgrades by up to an epoch.

## An Era Boundary Step by Step

At the boundary into an era $`n`$, these mechanisms act in a fixed order. The numbers in the diagram match the steps below.

```mermaid
---
config:
  sequence:
    mirrorActors: false
---
sequenceDiagram
    autonumber
    participant C as local clock
    participant S as chain state<br/>and mempool
    participant N as network layer
    participant P as peer
    Note over C,P: era n−1 in force
    P->>N: messages on the identifiers of era n−1
    C->>S: first slot of era n:<br/>the era in force becomes era n
    S->>S: retire the pending transactions<br/>whose fork digest era n does not accept
    C->>N: open the identifiers of era n,<br/>keep those of era n−1 for what is in flight
    rect rgba(255, 200, 0, 0.18)
        Note over N,P: Era Transition Period
        P->>N: message on an identifier of era n−1,<br/>still processed
        P->>S: block of a slot in era n, on the topic of era n,<br/>validated under era n
        S->>S: fork choice: a fork from before the boundary<br/>is compared under the common ancestor's era
        N->>P: messages the node generates, under era n
    end
    C->>N: the period ends:<br/>drop the identifiers of era n−1
```

1. Before the boundary, the node exchanges messages with its peers on the identifiers of era $`n-1`$.
2. When its clock reaches the first slot of era $`n`$, the era in force becomes era $`n`$ ([Era Boundaries](#era-boundaries)).
3. The node retires the pending transactions whose fork digest era $`n`$ does not accept ([Era Change](#era-change)). A transaction that carries the fork digest of an earlier era stays, unless era $`n`$ refuses it ([Era of Chain Data](#era-of-chain-data)).
4. It opens the identifiers of era $`n`$ and keeps those of era $`n-1`$ only for what is in flight on them, which starts the [Era Transition Period](#era-transition-period). It opens and accepts no new connection, request or subscription on those of era $`n-1`$.
5. A message that arrives on an identifier of era $`n-1`$ is still processed ([Era Transition Period](#era-transition-period)).
6. A block whose slot lies in era $`n`$ arrives on the topic of era $`n`$. Once the node's clock has reached the block's slot, the node validates the block under era $`n`$, against its parent's state migrated to era $`n`$ ([Era of Chain Data](#era-of-chain-data), [Era Migration](#era-migration), [Block Header Validation](cryptarchia-protocol.md#block-header-validation)).
7. If the block extends a fork that left the local chain before the boundary, fork choice compares the two chains under the era of their common ancestor's slot, which precedes era $`n`$ ([Era of Chain Data](#era-of-chain-data)).
8. The node sends the messages it generates under era $`n`$. It releases a Blend message it generates no earlier than one round after the era in force changes ([Transition Period](blend-protocol.md#transition-period)).
9. When the period ends, the node drops the identifiers of era $`n-1`$, with every synchronization request not yet served on them ([Era Transition Period](#era-transition-period)).

## Node State

A node keeps three values that depend on the era in force:

- the era in force itself, which changes when the clock reaches the first slot of the next era ([Era Boundaries](#era-boundaries));
- its mempool, which admits only transactions whose fork digest the era in force accepts, and retires the others when the era in force changes ([Mempool](mempool.md#era-change));
- the identifiers it opens and accepts connections on, those of the era in force, while it keeps those of the previous era during the Era Transition Period only for what is already in flight on them ([Era Transition Period](#era-transition-period)).

# Details

## Notation

| Symbol | Name | Description |
| --- | --- | --- |
| $`E_n`$ | first epoch number of era $`n`$ | `first_epoch(n)` of [Era Boundaries](#era-boundaries), the epoch number of entry $`n`$ of the era schedule, counting from 0. |
| $`P_n`$ | parameter record of era $`n`$ | The [parameter record](#era-parameters) of entry $`n`$ of the era schedule. |
| $`L_n`$ | epoch length of era $`n`$ | `epoch_length(n)` of [Era Boundaries](#era-boundaries), in slots. |
| $`\Delta_n`$ | slot length of era $`n`$ | `slot_length(n)` of [Era Boundaries](#era-boundaries), in seconds. |
| $`\textbf{era}(sl)`$ | era of a slot | `era_of_slot(sl)` of [Era Boundaries](#era-boundaries). |
| $`\textbf{epoch}(sl)`$ | epoch of a slot | `epoch_of_slot(sl)` of [Era Boundaries](#era-boundaries). |
| $`\textbf{first\_slot}(ep)`$ | first slot of an epoch | `first_slot_of_epoch(ep)` of [Era Boundaries](#era-boundaries). |
| $`\textbf{slot}(t)`$ | slot of a time | `slot_of_time(t)` of [Era Boundaries](#era-boundaries). |
| *none* | era in force | `era_in_force()` of [Era Boundaries](#era-boundaries). |
| $`F_n`$ | fork digest of era $`n`$ | `fork_digest(n)` of [Fork Digest](#fork-digest). |
| *none* | schedule fingerprint at a slot | `schedule_fingerprint(sl)` of [Schedule Fingerprint](#schedule-fingerprint). |

## Parameters

```python
SCHEDULE: list[tuple[EpochNumber, EraParameters]] = [(0, P_0)]  # (E_n, P_n) of each era
```

## Era Schedule

The era schedule is embedded in each release and is not read from the chain. Each network has its own schedule. The schedule is a list of entries, each an epoch number and a [parameter record](#era-parameters). The epoch numbers strictly increase, and the first of them is 0. Every era lasts longer than the [Era Transition Period](#era-transition-period) into it. Otherwise the next era begins before that period ends, and a node holds the identifiers of three eras.

An era must not change the comparison of chains whose common ancestor lies less than $`K`$ slots before the later of their tips ([Online Fork Choice Rule](fork-choice.md#online-fork-choice-rule)), with $`K`$ the smaller of its own and the previous era's. Otherwise fork choice depends on the order in which forks were seen for the first $`K`$ slots of the era.

The rules of an era decide which blocks, transactions and messages are valid under it, how they execute, how chains compare, and how the state migrates into it. An era is published once a release that schedules it is distributed.

The nodes of two releases apply different rules from the first epoch whose era has a different digest in the two schedules. From that epoch they use different fork digests. A release must not change which era governs an epoch that has begun, or that era's record. Otherwise a node that installs the release holds state executed under the wrong era. A release must not move a published era to an earlier first epoch. Otherwise nodes that have not yet upgraded split off before the epoch their release announced.

## Era Parameters

The parameter record of an era is its `version` followed by the fields of the table below, in table order.

`version` names the era's rules, the layout of its blocks, headers and proposals, and the fields of the record with their encoding. Version 1 names the rules these specifications define, the layout that [Block Construction, Validation and Execution](bedrock-block-construction.md) specifies and the fields of the table below.

A field holds the value of its source constant under the rules of the era. The Encoding column names the encoder that `encode` applies to the field.

| Section | Field | Encoding | Source constant |
| --- | --- | --- | --- |
| `blend` | `num_blend_layers` | `UINT64` | $`\beta_{max}`$ of [Global Parameters](blend-protocol.md#global-parameters) |
| `blend` | `minimum_network_size` | `UINT64` | The minimal network size of [Minimal Network Size](blend-protocol.md#minimal-network-size) |
| `blend` | `network_absorption_in_rounds` | `UINT64` | $`\eta`$ of [Global Parameters](blend-protocol.md#global-parameters) |
| `blend` | `data_replication_factor` | `UINT64` | $`R_D`$ of [Global Parameters](blend-protocol.md#global-parameters) |
| `blend` | `message_frequency_per_round` | `ratio` | $`F_C`$ of [Global Parameters](blend-protocol.md#global-parameters) |
| `blend` | `replication_factor` | `UINT64` | $`R_C`$ of [Global Parameters](blend-protocol.md#global-parameters) |
| `blend` | `maximum_release_delay_in_rounds` | `UINT64` | $`\Delta_{max}`$ of [Global Parameters](blend-protocol.md#global-parameters) |
| `blend` | `target_peering_degree` | `UINT64` | $`\Phi_{CC}`$ of [Global Parameters](blend-protocol.md#global-parameters) |
| `blend` | `verification_rate_per_second` | `UINT64` | $`V`$ of [Global Parameters](blend-protocol.md#global-parameters) |
| `blend` | `edge_node_send_deadline_in_rounds` | `UINT64` | $`T_E`$ of [Global Parameters](blend-protocol.md#global-parameters) |
| `blend` | `core_handshake_deadline_in_rounds` | `UINT64` | $`T_H`$ of [Global Parameters](blend-protocol.md#global-parameters) |
| `blend` | `expected_deliveries_per_observation_window` | `UINT64` | $`\lambda`$ of [Global Parameters](blend-protocol.md#global-parameters) |
| `blend` | `activity_threshold_sensitivity` | `UINT64` | $`\theta`$ of [Activity Threshold](blend-protocol.md#activity-threshold) |
| `cryptarchia` | `epoch_config` | `phases` | The lengths of the three phases of [Epoch Schedule](cryptarchia-protocol.md#epoch-schedule), in multiples of $`K`$ |
| `cryptarchia` | `security_param` | `UINT32` | $`k`$ of [Constants](cryptarchia-protocol.md#constants) |
| `cryptarchia` | `slot_activation_coeff` | `ratio` | $`f`$ of [Constants](cryptarchia-protocol.md#constants) |
| `cryptarchia` | `finality_window_in_slots` | `UINT64` | $`K`$ of [Constants](cryptarchia-protocol.md#constants) |
| `cryptarchia` | `finality_floor_in_slots` | `UINT64` | $`\phi`$ of [Constants](cryptarchia-protocol.md#constants) |
| `cryptarchia` | `learning_rate` | `ratio` | `beta` of [Parameters and variables](cryptarchia-total-stake-inference.md#parameters-and-variables) |
| `cryptarchia` | `retained_share` | `ratio` | `gamma` of [Parameters and variables](cryptarchia-total-stake-inference.md#parameters-and-variables) |
| `cryptarchia` | `uncle_reference_window_in_block` | `UINT32` | $`W`$ of [Constants](cryptarchia-protocol.md#constants) |
| `cryptarchia` | `max_uncles` | `UINT8` | `MAX_UNCLES` of [Constants](cryptarchia-protocol.md#constants) |
| `cryptarchia` | `max_transactions` | `UINT16` | `MAX_BLOCK_TXS` of [Constants](cryptarchia-protocol.md#constants) |
| `cryptarchia` | `max_transactions_size` | `UINT32` | `MAX_BLOCK_SIZE` of [Constants](cryptarchia-protocol.md#constants) |
| `cryptarchia` | `service_params` | `service_params` | [Service Parameters](bedrock-service-declaration-protocol.md#service-parameters) |
| `cryptarchia` | `min_stake` | `min_stake` | [Minimum Stake](bedrock-service-declaration-protocol.md#minimum-stake) |
| `cryptarchia` | `base_difficulty` | `UINT32` | $`j`$ in `BLEND_DIFFICULTY_BASE` $`= \lfloor p / 2^j \rfloor`$ of [Parameters](proof-of-work.md#parameters) |
| `cryptarchia` | `target_transactions_per_block` | `UINT64` | `TARGET_TXS_PER_BLOCK` of [Parameters](proof-of-work.md#parameters) |
| `cryptarchia` | `max_step` | `UINT64` | `BLEND_MAX_STEP` of [Parameters](proof-of-work.md#parameters) |
| `cryptarchia` | `damping_num` | `UINT32` | `BLEND_DAMPING_NUM` of [Parameters](proof-of-work.md#parameters) |
| `cryptarchia` | `damping_den_offset` | `UINT32` | `BLEND_DAMPING_DEN` minus `BLEND_DAMPING_NUM` of [Parameters](proof-of-work.md#parameters) |
| `cryptarchia` | `minimum_difficulty` | `UINT32` | $`j`$ in `REWARD_TARGET_CAP` $`= \lfloor p / 2^j \rfloor`$ of [Parameters](proof-of-work.md#parameters) |
| `cryptarchia` | `ema_smoothing_factor` | `UINT64` | `EMA_SMOOTHING_FACTOR` of [Parameters](proof-of-work.md#parameters) |
| `cryptarchia` | `ema_smoothing_precision` | `UINT64` | `EMA_SMOOTHING_PRECISION` of [Parameters](proof-of-work.md#parameters) |
| `cryptarchia` | `target_claims_per_block` | `UINT64` | `TARGET_CLAIMS_PER_BLOCK` of [Parameters](proof-of-work.md#parameters) |
| `cryptarchia` | `rate_num` | `UINT64` | `EPOCH_POW_DISTRIBUTION_RATE_NUM` of [Parameters](proof-of-work.md#parameters) |
| `cryptarchia` | `rate_den` | `UINT64` | `EPOCH_POW_DISTRIBUTION_RATE_DEN` of [Parameters](proof-of-work.md#parameters) |
| `cryptarchia` | `pow_share` | `UINT64` | `POW_SHARE` of [Parameters](proof-of-work.md#parameters) |
| `cryptarchia` | `share_den` | `UINT64` | `SHARE_DEN` of [Parameters](proof-of-work.md#parameters) |
| `cryptarchia` | `slot_window` | `UINT64` | `WINDOW` of [Parameters](proof-of-work.md#parameters) |
| `execution_market` | `max_gas_per_block` | `UINT64` | $`G_{\max}`$ of [Notation](execution-market.md#notation) |
| `execution_market` | `fee_adjustment_rate` | `ratio` | $`\phi`$ of [Notation](execution-market.md#notation) |
| `execution_market` | `ema_smoothing_factor` | `ratio` | $`q`$ of [Notation](execution-market.md#notation), the weight of the previous average |
| `storage_market` | `max_adjustment_factor` | `ratio` | $`\alpha`$ of [Protocol Constants](storage-markets.md#protocol-constants) |
| `storage_market` | `ema_smoothing_factor` | `ratio` | $`\beta`$ of [Protocol Constants](storage-markets.md#protocol-constants), the weight of the latest usage |
| `block_rewards` | `max_emission_rate` | `ratio` | $`I_{max}`$ of [Parameters](block-rewards.md#parameters) |
| `block_rewards` | `min_emission_rate` | `ratio` | $`I_{min}`$ of [Parameters](block-rewards.md#parameters) |
| `block_rewards` | `stake_target` | `ratio` | $`D_{0,target}`$ over $`S_{cap}`$ of [Parameters](block-rewards.md#parameters) |
| `block_rewards` | `pooled_fees_target` | `ratio` | $`D_{1,target}`$ over $`S_{cap}`$ of [Parameters](block-rewards.md#parameters) |
| `block_rewards` | `stake_deviation_weight` | `ratio` | $`\alpha_d`$ of [Parameters](block-rewards.md#parameters) |
| `block_rewards` | `pooled_fees_weight` | `ratio` | $`\alpha_a`$ of [Parameters](block-rewards.md#parameters) |
| `block_rewards` | `pooled_fees_window` | `UINT16` | $`T`$ of [Parameters](block-rewards.md#parameters) |
| `block_rewards` | `blend_share` | `ratio` | `BLEND_SHARE_NUMERATOR` over `BLEND_SHARE_DENOMINATOR` of [Deterministic Implementation](block-rewards.md#deterministic-implementation) |
| `gas_profile` | `transfer` | `UINT64` | `EXECUTION_TRANSFER_GAS` of [Gas Determination](bedrock-mantle.md#gas-determination) |
| `gas_profile` | `channel_config` | `UINT64` | `EXECUTION_CHANNEL_CONFIG_GAS` of [Gas Determination](bedrock-mantle.md#gas-determination) |
| `gas_profile` | `channel_inscribe` | `UINT64` | `EXECUTION_CHANNEL_INSCRIBE_GAS` of [Gas Determination](bedrock-mantle.md#gas-determination) |
| `gas_profile` | `channel_deposit` | `UINT64` | `EXECUTION_CHANNEL_DEPOSIT_GAS` of [Gas Determination](bedrock-mantle.md#gas-determination) |
| `gas_profile` | `channel_withdraw` | `UINT64` | `EXECUTION_CHANNEL_WITHDRAW_GAS` of [Gas Determination](bedrock-mantle.md#gas-determination) |
| `gas_profile` | `sdp_declare` | `UINT64` | `EXECUTION_SDP_DECLARE_GAS` of [Gas Determination](bedrock-mantle.md#gas-determination) |
| `gas_profile` | `sdp_withdraw` | `UINT64` | `EXECUTION_SDP_WITHDRAW_GAS` of [Gas Determination](bedrock-mantle.md#gas-determination) |
| `gas_profile` | `sdp_active` | `UINT64` | `EXECUTION_SDP_ACTIVE_GAS` of [Gas Determination](bedrock-mantle.md#gas-determination) |
| `gas_profile` | `claim_pow_reward` | `UINT64` | `EXECUTION_CLAIM_POW_REWARD_GAS` of [Gas Determination](bedrock-mantle.md#gas-determination) |
| `time` | `slot_duration_in_seconds` | `UINT64` | The slot length of [Constants](cryptarchia-protocol.md#constants), in seconds |
| `mempool` | `transaction_ttl_in_seconds` | `UINT64` | `TRANSACTION_TTL` of [Parameters](mempool.md#parameters) |
| `mempool` | `retirement_grace_in_seconds` | `UINT64` | `RETIREMENT_GRACE` of [Parameters](mempool.md#parameters) |

```python
def uint(width: int) -> Callable[[int], bytes]:
    return lambda x: x.to_bytes(width, byteorder='little')

def ratio(r: Ratio) -> bytes:
    assert r.den != 0
    return uint(4)(r.num) + uint(4)(r.den)

def phases(lengths: tuple[int, int, int]) -> bytes:
    return b"".join(uint(1)(x) for x in lengths)

def service_params(entries: list[ServiceParameters]) -> bytes:
    # Entry i belongs to the service type whose byte is i, so the array holds
    # exactly one entry per service type.
    assert len(entries) == len(ServiceType)
    return b"".join(uint(4)(e.inactivity_period) for e in entries)

def min_stake(m: MinStake) -> bytes:
    return uint(8)(m.threshold)

ENCODERS = {"UINT8": uint(1), "UINT16": uint(2), "UINT32": uint(4), "UINT64": uint(8),
            "ratio": ratio, "phases": phases,
            "service_params": service_params, "min_stake": min_stake}

def encode(p: EraParameters) -> bytes:
    # This document defines version 1 only.
    assert p.version == 1
    out = uint(2)(p.version)
    for section, fields in FIELDS.items():
        s = getattr(p, section)
        for name, encoding in fields:
            out += ENCODERS[encoding](getattr(s, name))
    return out
```

`FIELDS` maps each section of the table above, in table order, to its rows, as pairs of a field and its encoding. A ratio's parts are `num` and `den`, encoded as the record gives them, without reduction. `service_params` is an array with one entry per [`ServiceType`](bedrock-service-declaration-protocol.md#service-types): the entry at index `i` holds the `inactivity_period` of the service type whose byte is `i`. `min_stake` has `threshold`. A record that `encode` rejects is invalid.

In every record, the numerator of `slot_activation_coeff` and the slot length $`\Delta_n`$ are at least 1. Otherwise [Total Stake Inference](cryptarchia-total-stake-inference.md#algorithm) or $`\textbf{slot}(t)`$ divides by zero.

In every record, the third entry of `epoch_config` is at least 2. Otherwise, with $`K`$ above 1, the Lottery Constants Finalization phase of [Epoch Schedule](cryptarchia-protocol.md#epoch-schedule) is shorter than the $`2K - 1`$ slots that Epoch Schedule requires.

In every record, the Stake Distribution Snapshot and Buffer phases of [Epoch Schedule](cryptarchia-protocol.md#epoch-schedule) together last at least the $`\ell`$ that Epoch Schedule derives under the record's values. Otherwise a condition that Epoch Schedule sets on these phases can fail with a chance above $`\varepsilon`$, or `PERIOD` can be 0 and [Total Stake Inference](cryptarchia-total-stake-inference.md#algorithm) divides by zero.

In every record, the sum of the entries of `epoch_config` times $`K`$ is below $`2^{64}`$. Otherwise `epoch_length(n)` does not fit the `uint64` it returns, and the bound [Total Stake Inference](cryptarchia-total-stake-inference.md#algorithm) states on its intermediate values no longer holds.

In every record, `slot_activation_coeff` is below 1. Otherwise the lottery constants $`t_0`$ and $`t_1`$ of [Proof of Leadership](cryptarchia-proof-of-leadership.md#zero-knowledge-proof-statement) take the logarithm of 0.

In every record, $`\lfloor k/(4f) \rfloor`$ is at least 1. Otherwise $`s_{gen}`$ of [Fork Choice](fork-choice.md#definitions) is 0, and the density check of the bootstrap rule compares empty windows.

In every record, `finality_window_in_slots` meets the conditions of [Finality Window](cryptarchia-protocol.md#finality-window) under the record's values. Otherwise a bound that Finality Window lists breaks, or a block is displaced with a chance above $`\varepsilon`$.

In every record, `finality_floor_in_slots` is the value that [Finality Floor](cryptarchia-protocol.md#finality-floor) derives from `finality_window_in_slots`, `slot_activation_coeff` and $`T_M`$ ([Transition Period](blend-protocol.md#transition-period)) under the record's values. Otherwise the chain misses the floor with a chance above $`\varepsilon`$, or [Commit](cryptarchia-protocol.md#commit) makes blocks immutable on a sparser chain than the derivation allows.

In every record, `learning_rate` and `retained_share` meet the bounds that [Parameters and variables](cryptarchia-total-stake-inference.md#parameters-and-variables) sets for `beta` and `gamma`, with the stake limit of [Finality Window](cryptarchia-protocol.md#finality-window) under the record's values.

In every record, `max_transactions` is at least 1. Otherwise no block can carry a transaction.

In every record, the largest [Block Proposal](bedrock-block-construction.md#block-proposal) is at most 65,535 bytes. Otherwise it does not fit the `body_length` of [Length](payload-formatting.md#length), and Blend cannot carry it. A transaction holding one `CLAIM_POW_REWARD` and the `TRANSFER` that spends its note fits both that size and `max_transactions_size`. Otherwise a reward claim can reach no block.

In every record, the largest block, with `max_uncles` uncle entries and `max_transactions_size` bytes of transactions, fits a synchronization message of at most 16 MiB. Otherwise a node cannot [download](cryptarchia-bootstr-sync.md#downloading-blocks) it.

In every record, $`\lfloor W\cdot f^{-1} \rfloor`$ is at most the length of the Lottery Constants Finalization phase ([Epoch Schedule](cryptarchia-protocol.md#epoch-schedule)) and greater than `T_M` of [Uncle Selection](cryptarchia-protocol.md#uncle-selection). Otherwise the uncle of a valid entry can be won under an epoch state other than that of the chain that references it, or that selection finds no candidate. A $`\textbf{w}(B_\text{imm})`$ ([Notation](cryptarchia-protocol.md#notation)) of 0 makes rule 7 of [Block Header Validation](cryptarchia-protocol.md#block-header-validation) reject every block and [Fork Pruning](cryptarchia-protocol.md#fork-pruning) remove every block after $`B_\text{imm}`$.

In every record, the number of slots of an epoch, `epoch_length` of [Era Boundaries](#era-boundaries), times `max_transactions_size` is below $`2^{64}`$. Otherwise the storage gas of an epoch can exceed the `uint64` Timeframe Usage of [State Variables](storage-markets.md#state-variables).

In every record, `replication_factor` is 0. Otherwise a core node's quota grows while no cover message is replicated.

In every record, `verification_rate_per_second` is at most $`2^{63}-1`$, and $`r_1`$ of [Global Parameters](blend-protocol.md#global-parameters) is at least 1. Otherwise $`2V`$, from which $`r_1`$ and $`r_E`$ derive, does not fit 64 bits, or a node reads no message from a core connection.

In every record, $`T_E \cdot \Delta_n`$ and $`T \cdot \Delta_n`$ are below $`2^{64}`$ seconds, and $`W`$ is below $`2^{64}`$ rounds, with $`T_E`$ and $`W`$ of [Global Parameters](blend-protocol.md#global-parameters), $`T`$ of [Transition Period](blend-protocol.md#transition-period), and a [round](blend-protocol.md#time) lasting $`\Delta_n`$. Otherwise the time a node gives an edge node to send its message, the transition period or the observation window does not fit 64 bits.

In every record, the leadership quota $`Q_L`$ of [Leadership Quota](blend-protocol.md#leadership-quota) is at most $`2^{20}-1`$, and so is the core quota $`Q_C`$ of [Core Quota](blend-protocol.md#core-quota) at $`N`$ = `minimum_network_size`, the largest core quota of an epoch in which Blend runs ([Minimal Network Size](blend-protocol.md#minimal-network-size)). Otherwise a quota does not fit the 20 bits that the [Proof of Quota](proof-of-quota.md#public-values) gives it.

In every record, `expected_deliveries_per_observation_window` is at least 1. Otherwise the observation window $`W`$ of [Global Parameters](blend-protocol.md#global-parameters) is 0 rounds.

In every record, `max_gas_per_block` is at least 2. Otherwise $`G_{\mathrm{target}}`$ of [Notation](execution-market.md#notation) is 0, and the base fee update divides by zero. Each field of `gas_profile` is at most `max_gas_per_block`. Otherwise no block can include an Operation that costs that field or more.

In every record, the ratios of `execution_market` and `storage_market`, and `max_emission_rate`, `stake_target` and `blend_share`, lie strictly between 0 and 1. Otherwise a price can fall to 0 or stop following usage, an average can stop smoothing usage, the reserve releases nothing or at least the supply cap in a year, the stake target is 0 or at least the supply cap, or the Blend nodes or the leaders receive no share of the block reward.

In every record, `stake_deviation_weight` and `pooled_fees_target` are above 0 and `pooled_fees_window` is at least 1. The constants that [Deterministic Implementation](block-rewards.md#deterministic-implementation) derives from `block_rewards` each fit in 64 bits, `A_SCALE` is at least 1, and every step of `block_reward` stays within an `int128` while each pooled fee is at most $`S_{cap}`$. Otherwise deriving the constants divides by zero, or `block_reward` divides by zero or overflows.

In every record, `rate_den`, `share_den`, `target_claims_per_block`, `max_step` and `target_transactions_per_block` are at least 1, and `pow_share` is at most `share_den`. Otherwise a proof of work update divides by zero, a block pools a negative fee, or the Blend difficulty falls to 0.

In every record, the fields of `cryptarchia` meet the rules of [Parameters](proof-of-work.md#parameters) on `EMA_SMOOTHING_FACTOR`, `REWARD_TARGET_CAP`, `BLEND_DAMPING_NUM`, `BLEND_DAMPING_DEN` and `BLEND_DIFFICULTY_BASE`. `num_blend_layers` and `message_frequency_per_round` meet $`C \cdot \beta_{max} \gt 0`$ of [Core Quota](blend-protocol.md#core-quota).

In every record, `transaction_ttl_in_seconds` and `retirement_grace_in_seconds` are at least 1. Otherwise the mempool retires every transaction as it admits it, or discards a retired transaction before a proposal that selected it can be rebuilt.

In every record, the sum of `transaction_ttl_in_seconds` and `retirement_grace_in_seconds` is below $`2^{64}`$. Otherwise the age at which a node discards a transaction retired for its age ([Expiry](mempool.md#expiry), [Effects of Retirement](mempool.md#effects-of-retirement)) does not fit a `uint64` number of seconds.

Every era after the first keeps $`\lfloor W_n \cdot f_n^{-1} \rfloor`$ at most the length of the Lottery Constants Finalization phase of era $`n-1`$, with $`W_n`$ and $`f_n`$ the $`W`$ and $`f`$ of era $`n`$. The epoch state of the first epoch of era $`n`$ is fixed in that phase. Otherwise the uncle of a valid entry can be won under an epoch state other than that of the chain that references it.

A release that changes anything a version names defines a new version, used by the eras that adopt it. Otherwise the nodes of two releases apply different rules under one fork digest.

## Era Boundaries

```python
def first_epoch(n: int) -> EpochNumber:
    return SCHEDULE[n][0]

def epoch_length(n: int) -> uint64:
    p = SCHEDULE[n][1].cryptarchia
    return sum(p.epoch_config) * p.finality_window_in_slots

def slot_length(n: int) -> uint64:
    return SCHEDULE[n][1].time.slot_duration_in_seconds

def first_slot_of_era(n: int) -> uint64:
    if n == 0:
        return 0
    return (first_slot_of_era(n - 1)
            + (first_epoch(n) - first_epoch(n - 1)) * epoch_length(n - 1))

def start_time_of_era(n: int) -> uint64:
    if n == 0:
        return start_time
    return (start_time_of_era(n - 1)
            + (first_slot_of_era(n) - first_slot_of_era(n - 1)) * slot_length(n - 1))

def last_era_from(start, x) -> int:
    # Eras start in increasing order, so the last one that starts at or before x holds x.
    return max(n for n in range(len(SCHEDULE)) if start(n) <= x)

def era_of_slot(sl: uint64) -> int:
    return last_era_from(first_slot_of_era, sl)

def epoch_of_slot(sl: uint64) -> EpochNumber:
    era = era_of_slot(sl)
    return first_epoch(era) + (sl - first_slot_of_era(era)) // epoch_length(era)

def first_slot_of_epoch(ep: EpochNumber) -> uint64:
    era = last_era_from(first_epoch, ep)
    return first_slot_of_era(era) + (ep - first_epoch(era)) * epoch_length(era)

def slot_of_time(t: uint64) -> uint64:
    era = last_era_from(start_time_of_era, t)
    return first_slot_of_era(era) + (t - start_time_of_era(era)) // slot_length(era)

def era_in_force() -> int:
    return era_of_slot(slot_of_time(wallclock_time()))
```

`SCHEDULE` is the era schedule of the node's network ([Parameters](#parameters)). `cryptarchia` and `time` are sections of the [parameter record](#era-parameters). A slot is an unsigned 64-bit integer, as the `slot` of a [Block Header](cryptarchia-protocol.md#block-header) is. A time is the number of whole seconds elapsed since the Unix epoch, an unsigned 64-bit integer. `start_time` is that of the [Genesis Parameters](bedrock-genesis-block.md#genesis-parameters). `slot_of_time(t)` is defined for `t` from `start_time_of_era(0)` on. `wallclock_time().to_slot()` of [Block Header Validation](cryptarchia-protocol.md#block-header-validation) is `slot_of_time(wallclock_time())`.

In every schedule, every era starts before slot $`2^{64}`$: for every era $`n`$, the sum over the eras before it of their number of epochs times their epoch length is below $`2^{64}`$. Otherwise `first_slot_of_era(n)` does not fit the `uint64` it returns, and era $`n`$ starts at a slot that the `slot` of a [Block Header](cryptarchia-protocol.md#block-header) cannot hold. An epoch whose first slot would be $`2^{64}`$ or more does not exist, so `first_slot_of_epoch` is defined only for epochs that start before it.

## Fork Digest

```python
def era_digest(n: int) -> hash:
    return hash(b"ERA_DIGEST_V1",
                first_epoch(n).to_bytes(4, byteorder='little'),
                encode(SCHEDULE[n][1]))

def fork_digest(n: int) -> hash:
    return hash(b"FORK_DIGEST_V1",
                GENESIS_BLOCK_ID,
                *(era_digest(i) for i in range(n + 1)))
```

`hash` is the hash function of [Block ID](cryptarchia-protocol.md#block-id), applied to the concatenation of its arguments. `encode` is the encoding of the [parameter record](#era-parameters). `GENESIS_BLOCK_ID` is the Block ID of the [Genesis Block](bedrock-genesis-block.md).

## Schedule Fingerprint

```python
def schedule_fingerprint(sl: uint64) -> bytes:
    # The first two bytes of the fork digest of the next era of the schedule,
    # the first that has not begun at slot sl, or of the era of slot sl when
    # the schedule holds no later era.
    return fork_digest(min(era_of_slot(sl) + 1, len(SCHEDULE) - 1))[:2]
```

Eras begin in increasing order, so the first era that has not begun at slot `sl` is the one after `era_of_slot(sl)`. The two bytes are the first two that `hash` outputs, in that order, so the fingerprint reads as the first four hexadecimal digits of the fork digest. A node reports it as [Readiness](#readiness) describes. The Genesis block carries two zero bytes ([Block Header Fields](bedrock-genesis-block.md#block-header-fields)), because every fork digest hashes the Genesis block ID.

## Era of Chain Data

A block or proposal, and everything it carries, is parsed, validated and executed under the rules of the era of its slot, $`\textbf{era}(sl)`$. The exceptions are a transaction, which is parsed under the era whose fork digest it carries, an active message, which is verified as [Era Migration](#era-migration) specifies, the acceptance window of a reward claim, which is that of the era of the slot of the block the claim references, and rule 7 of [Block Header Validation](cryptarchia-protocol.md#block-header-validation), which reads $`\textbf{w}(B_\text{imm})`$ ([Notation](cryptarchia-protocol.md#notation)). `slot` is the first field of the header ([Block Header](cryptarchia-protocol.md#block-header)) and has the same encoding in every era. The encoding of every block and proposal begins with its header, in its [canonical encoding](bedrock-block-construction.md#canonical-encoding). Otherwise a node cannot parse a block before it knows the block's era.

Every transaction begins with its fork digest ([Mantle Transaction](bedrock-mantle.md#mantle-transaction)), in the same encoding in every era. Otherwise a node cannot parse a transaction before it knows the transaction's era. The `MAX_OPERATION_DATA_SIZE` that parsing checks ([Channel Operations](bedrock-mantle-encoding.md#channel-operations)) is that of the era that validates the transaction: the era of the slot of the block that carries it, or the era in force when the mempool admits it. A transaction that arrives on the [mempool topic](mempool.md#dissemination) of an era, or in a Blend data message on a connection of an era, must also meet that era's `MAX_OPERATION_DATA_SIZE`. A transaction is valid under era `n` only if `accepts_fork_digest` holds for `n` and the transaction's `fork_digest`:

```python
def accepts_fork_digest(n: int, digest: hash) -> bool:
    # From era n back: an era that refuses earlier transactions ends the search.
    for era in range(n, -1, -1):
        if digest == fork_digest(era):
            return True
        if refuses_earlier_transactions(era):
            return False
    return False
```

`refuses_earlier_transactions(n)` holds when era `n` refuses the transactions of the eras before it. The versions of eras `n - 1` and `n` decide it, so the fork digest commits to it. An era of version 1 that follows an era of version 1 does not refuse them. It does not hold for era 0.

[Fork choice](fork-choice.md) compares two chains under the era of the slot of their $`\textbf{common\_ancestor}`$ ([Fork Pruning](cryptarchia-protocol.md#fork-pruning)). The fork choice rule of an era reads only the block tree and the slot of each block. Otherwise it is undefined on the blocks of a later era that re-encodes a field it reads.

At startup and on checkpoint import ([Bootstrapping from Checkpoint](cryptarchia-bootstr-sync.md#bootstrapping-from-checkpoint)), a node whose release does not implement the rules of every era from $`\textbf{era}(sl_{B_\text{imm}})`$ ([latest immutable block](cryptarchia-protocol.md#latest-immutable-block)) to the era in force must halt. A halted node stops every protocol and exits with an error to the operator.

## Era Migration

Every era after the first defines a migration from the previous era. A migration is a function of the recorded chain state alone. The recorded chain state is the state a Mantle Operation is validated against ([Validation](bedrock-mantle.md#validation), [Proof of Work Operations](proof-of-work.md#proof-of-work-operations)) and the [snapshots](bedrock-service-declaration-protocol.md#snapshots) of the current and later epochs.

A migration must be:

- **Total**: defined for every state reachable under the previous era. A migration undefined for a reachable state halts the network at the boundary.
- **Identity by default**: every state component the new era does not redefine is unchanged.

The rules of the new era must apply to every state the migration produces. Otherwise, from the era's first slot, a rule can read a state component that is missing or still in the previous era's form.

A node validates and executes a block against the state after its parent, migrated from the era of the parent's slot to the era of the block's slot:

```python
def migrate(state: State, from_era: int, to_era: int) -> State:
    # Each migration takes the state of the era before its own.
    for era in range(from_era + 1, to_era + 1):
        state = migrations[era](state)
    return state
```

`State` is the recorded chain state. `migrations` maps each era after the first to the migration it defines. A node applies `migrate` to every block it validates, on any fork and during synchronization, whatever the era in force. For example, with era 1 from slot 20 and era 2 from slot 50, take a parent at slot 18. A child at slot 19 is validated against the parent's state as it is. A child at slot 25 is validated against it after `migrations[1]`, and a child at slot 52 after `migrations[1]` and then `migrations[2]`.

A node derives some values once per epoch: the [Epoch State](cryptarchia-protocol.md#epoch-state), `difficulty_blend` ([Blend Difficulty](proof-of-work.md#blend-difficulty)) and `epoch_pow_reward` ([Reward Pool](proof-of-work.md#reward-pool)). To derive such a value for an epoch `ep`, it:

- applies the rules of the era of `ep`;
- measures a quantity over an epoch, such as a phase boundary, an observation period or an expected block count, with the parameters of the era of the epoch it is measured over;
- reads the chain state as of a slot from the state after the last block before that slot, migrated to the era of `ep` with `migrate`;
- uses a value derived for an earlier epoch as it was derived.

The storage price is derived once per epoch under its own rule ([Price Update Algorithm](storage-markets.md#price-update-algorithm)).

For example, the Epoch State of epoch $`E_n`$ uses the learning rate of era $`n`$. Its observation period is the first `PERIOD` slots of epoch $`E_n - 1`$ ([Epoch Schedule](cryptarchia-protocol.md#epoch-schedule)), with the parameters of era $`n-1`$. Its eligible notes come from the state as of the first slot of epoch $`E_n - 1`$, migrated to era $`n`$. Its stake inference starts from the $`D`$ that era $`n-1`$ derived for epoch $`E_n - 1`$.

A node verifies an active message ([Active Message](blend-protocol.md#active-message)) under the rules of the era of the epoch it is for, whatever the era of the block that carries it. Otherwise the rewards of the last epoch of an era, which are claimed in the next era, are lost. The Execution Gas of the Operation that carries it is excepted: it is that of the era of the block's slot. An active message is for the epoch in its `epoch_number`.

A node verifies a [CLAIM_POW_REWARD](proof-of-work.md#claim_pow_reward) under the rules of the era of the slot of the block that carries it, against the `difficulty_reward` and `epoch_pow_reward` in force at that block. Its acceptance window is excepted: it is the `WINDOW` of the era of the slot of the block it references ([Acceptance Window](proof-of-work.md#acceptance-window)).

## Era Change

When the era in force changes to era `new`, a node retires the pending transactions whose fork digest era `new` does not accept ([Era Change](mempool.md#era-change) of Mempool) and starts the [Era Transition Period](#era-transition-period) into era `new`, before it processes anything under era `new`. [Mempool](mempool.md) specifies how the era in force governs admission, and the era of a block's slot governs block building.

## Era Transition Period

The Era Transition Period is the first $`\lceil T \cdot \Delta_{n-1} / \Delta_n \rceil`$ [rounds](blend-protocol.md#time) after the era in force changes to era $`n`$, with $`T`$ the [Transition Period](blend-protocol.md#transition-period) of era $`n-1`$. It applies to the network layer only. A node that starts during an Era Transition Period runs only the protocols of the era in force.

During the Era Transition Period, a node keeps the identifiers of the previous era only for what is already in flight on them, as Blend keeps the connections of a past epoch ([Transition Period](blend-protocol.md#transition-period)). A node must:

1. Open and accept no new connection, request or topic subscription on an identifier of the previous era. This holds for Blend as for every other protocol.
2. Validate a Blend message under the era of the connection it arrived on.
3. Keep, until the period ends, every input that the previous era's Blend message checks read.
4. Process any other message that arrives on an identifier of either era as it would on an identifier of the era in force, except for the operation data limit of a transaction ([Era of Chain Data](#era-of-chain-data), [Network Protocol Identity](#network-protocol-identity)).

After the Era Transition Period the node must drop the identifiers of the previous era, with every synchronization request on them it has not yet served, and must not process its Blend messages. A node whose request is dropped continues [downloading](cryptarchia-bootstr-sync.md#downloading-blocks) over the identifiers of the era in force.

## Network Protocol Identity

Every protocol identifier and gossipsub topic a Logos Blockchain specification defines is `/logos-blockchain/<genesis_id>/<protocol>` for Kademlia ([P2P Network](../draft/p2p-network.md)), and `/logos-blockchain/<fork_digest>/<protocol>` for every other protocol. Identify keeps the identifier of its [libp2p specification](https://github.com/libp2p/specs/blob/master/identify/README.md). The `protocolVersion` of every identify message a node sends is `/logos-blockchain/<genesis_id>/identify`. `<genesis_id>` is `GENESIS_BLOCK_ID` of [Fork Digest](#fork-digest), in lowercase hexadecimal. `<fork_digest>` is the fork digest $`F_n`$ of an era $`n`$, in lowercase hexadecimal. Such an identifier is an identifier of era $`n`$. `<protocol>` is the identifier the protocol's own specification defines.

A node sends a message it generates over the identifiers of the era in force at generation. A node relays or releases a received or processed Blend message, and broadcasts the proposal it carries, over the identifiers of the era of the connection it arrived on. A node publishes a proposal it accepts, and a transaction it broadcasts, on the topic of the era in force. A [synchronization](cryptarchia-bootstr-sync.md#downloading-blocks) response carries blocks of any era.

A node warns its operator when a peer whose identify message carries the node's own `protocolVersion` lists, in the `protocols` field of that message, an identifier `/logos-blockchain/<fork_digest>/<protocol>` other than that of Kademlia whose `<fork_digest>` is none of the fork digests of the node's schedule. The warning does not stop the node.
