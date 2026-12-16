# SERVICE-DECLARATION-PROTOCOL

| Field | Value |
| --- | --- |
| Name | Service Declaration Protocol |
| Slug | 87 |
| Status | raw |
| Category | Standards Track |
| Editor | Marcin Pawlowski <marcin@logos.co> |
| Contributors | Mehmet Gonen <mehmet@logos.co>, Daniel Sanchez Quiros <danielsq@logos.co>, Álvaro Castro-Castilla <alvaro@logos.co>, Thomas Lavaur <thomas@logos.co>, Gusto Bacvinka <augustinas@logos.co>, David Rusu <davidrusu@logos.co>, Filip Dimitrijevic <filip@logos.co> |

<!-- timeline:start -->

## Timeline

- **2026-05-27** — [`b7602ed`](https://github.com/logos-co/logos-lips/blob/b7602ed8a225d41ca0bfaaa432524dc84d2ded7e/docs/blockchain/raw/bedrock-service-declaration-protocol.md) — chore: move blockchain specs from notion to github
- **2026-05-18** — [`58b5698`](https://github.com/logos-co/logos-lips/blob/58b56988429f4d69a9e10a9fc118725e229e37c5/docs/blockchain/raw/bedrock-service-declaration-protocol.md) — chore(blockchain): migrate contributor emails to @logos.co (#338)
- **2026-01-19** — [`f24e567`](https://github.com/logos-co/logos-lips/blob/f24e567d0b1e10c178bfa0c133495fe83b969b76/docs/blockchain/raw/bedrock-service-declaration-protocol.md) — Chore/updates mdbook (#262)
- **2026-01-16** — [`89f2ea8`](https://github.com/logos-co/logos-lips/blob/89f2ea89fc1d69ab238b63c7e6fb9e4203fd8529/docs/blockchain/raw/bedrock-service-declaration-protocol.md) — Chore/mdbook updates (#258)

<!-- timeline:end -->

# Revision History

| **Version** | **Changes** | **Date** |
| --- | --- | --- |
| 1.0.0 | Initial revision. | 2026-04-09 |
| 1.1.0 | [RFC] Remove Concept of a Session | 2026-06-22 |
| 1.2.0 | [RFC] Per-service uniqueness of `provider_id` and `zk_id` | 2026-07-08 |
| 1.3.0 | Length-prefix the `locators` list in the `declaration_id` preimage | 2026-07-30 |
| 1.4.0 | [RFC] One canonical encoding for `ServiceType` and `Locator` | 2026-08-14 |
| 1.4.1 | Replaced the `uint64` width given to the `epoch` fields with a reference to [`EpochNumber`](cryptarchia-v1-protocol.md#epoch), which is 32 bits | 2026-08-25 |
| 1.4.2 | Renamed locked notes into service notes: `locked_note_id` becomes `service_note_id` in the declaration and withdraw messages and in `DeclarationInfo` | 2026-08-27 |
| 1.4.3 | Identifier uniqueness covers every stored declaration, not only activated ones, matching the implementation | 2026-09-01 |
| 1.5.0 | Defined `active` as the epoch of the block that contained the latest accepted active message, initialised to `created + 2`, and `withdraw_at` as the epoch at which the node stops providing the service, matching the implementation. Added the participant-set exclusion rule and [Message Timing](#message-timing) | 2026-09-02 |
| 1.6.0 | Declarations are removed at `withdraw_at + 1`, one epoch after the node stops, making the last served epoch rewardable | 2026-09-03 |
| 1.7.0 | [RFC] The `declaration_id` is the hash of the service and the `zk_id`; a declaration covers one service, a note backs one declaration per service, and a `nonce` carries the `created` epoch of its declaration | 2026-10-01 |
| 1.8.0 | The minimum stake is one `MinStake` of `threshold` and the block number `timestamp`, matching the implementation | 2026-10-27 |
| 1.9.0 | The minimum stake and the service parameters are those of the era of a block's slot, and carry neither a `timestamp` nor an epoch; service-type bytes run from 0 without gaps ([Bedrock Eras](bedrock-eras.md)) | 2026-11-05 |
| 1.10.0 | Support the private ledger of Mantle: a declaration consumes notes and creates its own service note under the `note_pk` it names in the SDP note set, the withdrawal consumes it with a ZkTransfer, releases its outputs when the declaration is removed and carries no `nonce`, and the active and withdraw messages are signed by the `provider_id` | 2026-11-06 |
| 1.10.1 | The SDP Operations `SDP_DECLARE`, `SDP_WITHDRAW` and `SDP_ACTIVE`, their common structures and the SDP epoch finalization are specified in this document. Links to Mantle point to `bedrock-mantle.md`, links to the Cryptarchia Protocol to `cryptarchia-protocol.md` and links to Mantle Transaction Encoding to `bedrock-mantle-encoding.md` | 2026-11-25 |
| 1.11.0 | A declaration names the staking key `note_stake_pk` of its service note, and its `DeclarationInfo` keeps `note_pk` and `note_stake_pk`, the keys the rewards of the validator are created under. The `zk_id` is the key the validator proves in the Proof of Quota and holds no funds | 2026-11-25 |
| 1.12.0 | [RFC] The `declaration_id` hashes the domain separation tag `DECLARATION_ID_V1` before `service` and `zk_id`, a 50-byte preimage | 2026-12-15 |
| 1.13.0 | [RFC] A service holds at most `MAX_DECLARATIONS[service]` declarations, $`2^{20}`$ for the Blend Network, the number of leaves of the Merkle tree of core nodes of the Proof of Quota. Every stored declaration counts until it is removed, and `SDP_DECLARE` is invalid when its service already holds that many | 2026-12-16 |

# Introduction

This document defines a mechanism enabling validators to declare their participation in specific protocols that require a known and agreed-upon list of participants. One example of this is the Blend Network. We create a single repository of identifiers which is used to establish secure communication between validators and provide services. Before being admitted to the repository, the validator proves that it locked at least a minimum stake through a service note.

## Requirements

The requirements for the protocol are defined as follows:

- A declaration must be backed by a confirmation that the sender of the declaration owns a certain value of the stake.
- A declaration is valid until it is withdrawn or is not actively used for a service-specific amount of time.

# Overview

The SDP enables nodes to declare their eligibility to provide a specific [service](#service-types) in the system, and withdraw their declarations.

## Actions and Lifecycle

The protocol defines the following actions:

- **[Declare](#declare):** A node sends a [declaration](#declaration-message) that confirms its willingness to provide a specific service, which is confirmed by locking a stake above a certain [threshold](#minimum-stake) in a [service note](bedrock-mantle.md#service-notes).
- **[Active](#active):** A node marks that its participation in the protocol is active according to the [service-specific activity logic](#service-parameters). This action enables the protocol to monitor the node’s activity. We utilize this as a non-intrusive differentiator of node activity. It is crucial to exclude inactive nodes from the [active set](#active-set), as it enhances the stability of services.
- **[Withdraw](#withdraw):** A node withdraws its declaration and stops providing a service.

The logic of the protocol is straightforward.

1. A node sends a declaration message for a specific service and proves it has a minimum stake.
2. The declaration is [registered on the Ledger](#declaration-storage), and the node can commence its service according to the service-specific service logic.
3. After a service-specific service-providing time, the node [confirms its activity](#active-message).
4. The node must confirm its activity with a service-specific minimum frequency; otherwise, its declaration is inactive.
5. The node sends a [withdrawal message](#withdraw-message). It provides the service for one more [epoch](cryptarchia-protocol.md#epoch). Its declaration is [removed](#sdp-epoch-finalization) and the notes of its withdrawal released once that epoch has been [rewarded](bedrock-service-reward-distribution.md).

> The protocol messages are subject to a [finality](cryptarchia-protocol.md#latest-immutable-block) that means messages become part of the immutable ledger after a delay. The delay at which it happens is defined by the consensus. Therefore, the protocol’s progress must be tracked from the perspective of the latest finalized block, not the tip of the chain. Otherwise, the protocol and services using it would need to handle chain reorganizations, which we must avoid due to their potential to break services. Hence, the services must use a [snapshot](#snapshots) from a fully finalized epoch: `finalized_epoch = current_epoch - 2`. For more details about finalization, refer to [Cryptarchia Protocol](cryptarchia-protocol.md).

# Construction

In this section, we present the main constructions of the protocol. First, we start with data definitions. Second, we describe the protocol actions. Finally, we present part of the Bedrock Mantle design responsible for storing and processing SDP-related messages and data.

## Data

In this section, we discuss and define data types, messages, and their storage.

### **Service Types**

We define the following service type:

- `BN`: for Blend Network service.

```python
class ServiceType(Enum):
    BN=0 # Blend Network
```

A declaration can be generated for any of the services above. Any declaration that is not one of the above must be rejected. The number of services might grow in the future.

Each service type is assigned a one-byte discriminant, given by the enum value above. With $`N`$ service types, the discriminants are 0 to $`N-1`$, each used once, so a new service type takes the next byte. Otherwise the service parameters of an era's parameter record, an array indexed by this byte ([Era Parameters](bedrock-eras.md#era-parameters)), have an entry with no service type. This byte is the canonical encoding of a `ServiceType` and is used wherever a `ServiceType` is serialized or hashed: the transaction wire form ([Mantle Transaction Encoding](bedrock-mantle-encoding.md)), the `declaration_id` preimage ([Declaration Storage](#declaration-storage)), and the reward `op_id` preimage ([Service Reward Distribution](bedrock-service-reward-distribution.md)).

### Minimum Stake

The minimum stake defines the minimum stake a node must have to perform any service. It is an era parameter, the `min_stake` of the era's parameter record ([Era Parameters](bedrock-eras.md#era-parameters)). The minimum stake in force for a block is that of the era of the block's slot ([Era of Chain Data](bedrock-eras.md#era-of-chain-data)).

The minimum stake is one `MinStake`, which holds the `threshold`, a [`TokenValue`](bedrock-mantle.md#notes).

```python
class MinStake:
    threshold: TokenValue
```

For more information on how the minimum stake is calculated, please refer to the [\[Analysis\] Static Minimum Stake Estimation for Service Declaration Protocol](analysis-static-minimum-stake-estimation-for-service-declaration-protocol.md).

### **Service Parameters**

The service parameters structure defines the parameters set necessary for correctly handling interaction between the protocol and services. Each of the service types defined above must be mapped to a set of the following parameters:

- `inactivity_period` defines the number of epochs after the epoch recorded in `active` for which the declaration remains active; after that, it is inactive and excluded from the service's participant set in the same way as a withdrawn declaration ([**Withdraw**](#withdraw)). A value of `2 + k` tolerates `k` consecutive missed reports ([Message Timing](#message-timing)). Any value below 2 excludes every declaration.

```python
class ServiceParameters:
    inactivity_period: NumberOfEpochs
```

The service parameters are an era parameter, the `service_params` of the era's parameter record ([Era Parameters](bedrock-eras.md#era-parameters)). Those in force for a block are those of the era of the block's slot ([Era of Chain Data](bedrock-eras.md#era-of-chain-data)).

### Maximum Declarations

A service holds at most `MAX_DECLARATIONS[service]` declarations:

```python
MAX_DECLARATIONS: dict[ServiceType, int] = {
    ServiceType.BN: 2**20,
}
```

- `BN`: $`2^{20}`$, the number of leaves of the Merkle tree of core nodes, of depth 20, in which the [Proof of Quota](proof-of-quota.md#constraints) proves a `zk_id`. The core nodes of an epoch are taken from the declarations of the service ([Active Set](#active-set)), so the tree holds them all.

Every `DeclarationInfo` of the service counts ([Declaration Storage](#declaration-storage)) until it is removed ([SDP Epoch Finalization](#sdp-epoch-finalization)), whatever its `active` and `withdraw_at`. Inactive declarations count because an accepted active message makes one active again ([Active](#active)). A declaration into a service that already holds `MAX_DECLARATIONS[service]` declarations is rejected ([Declare](#declare)).

### Snapshots

At the start of epoch $`n`$, each node takes a snapshot of the SDP registry at the last block from the finalized epoch.
Each snapshot updates the common view of the registry. Changes to the declaration registry take effect with up to a two-epoch delay: messages sent during epoch `n` are included in the next snapshot (for epoch `n+2`).

Epochs 0 and 1 read the snapshot at the genesis block, because the chain has not yet progressed far enough to provide a later finalized block. While at epoch 2, the last block of epoch 0 is read, and so forth according to the above logic.

### Message Timing

The tables below trace each SDP message from the epoch `e` of the block that contained it. Reward timing follows the [Service Reward Distribution Protocol](bedrock-service-reward-distribution.md).

#### Declaration timing

| Epoch | What happens |
| --- | --- |
| `e` | The message is included and the declaration is stored, with `created = e`. |
| `e+1` | The declaration is in no snapshot; the node does not provide the service. |
| `e+2` | The first snapshot containing the declaration is taken; the node starts providing the service. |
| `e+3` | The node's first report is included; `active = e+3`. |
| `e+4` | The epoch-`e+2` reward is distributed in the first block. |

#### Activity timing

| Epoch | What happens |
| --- | --- |
| `e-1` | The node provides the service. |
| `e` | The message is included, attesting to epoch `e-1`; on acceptance, `active = e`. |
| `e+1` | The epoch-`e-1` reward is distributed in the first block. |
| `e+2` | The report is included in a snapshot for the first time. |

At any epoch `n`, the most recent report a snapshot can contain was included in epoch `n-2` and attests to epoch `n-3`.

#### Withdrawal timing

| Epoch | What happens |
| --- | --- |
| `e` | The message is included, with `withdraw_at = e+2`. |
| `e+1` | The node is in the participant set (`n < withdraw_at`) and provides the service. It reports its epoch-`e` activity. |
| `e+2` | Every service excludes the declaration (`n >= withdraw_at`). The node reports its epoch-`e+1` activity. The epoch-`e` reward is distributed in the first block. |
| `e+3` | The epoch-`e+1` reward is distributed and the declaration is removed in the first block ([SDP Epoch Finalization](#sdp-epoch-finalization)). |

### Identifiers

We define the following set of identifiers which are used for service-specific cryptographic operations:

- `provider_id`: used to sign the SDP messages and to establish secure links between validators; it is `Ed25519PublicKey`.
- `zk_id`: the `ZkPublicKey` the validator proves in the [Proof of Quota](proof-of-quota.md); a one-time random key, not proven by the declaration. It holds no funds: the rewards of the validator go to the keys of its service note.

### **Locators**

A `Locator` is the address of a validator which is used to establish secure communication between validators. It follows the [multiaddr addressing scheme from libp2p](https://docs.libp2p.io/concepts/fundamentals/addressing/), but it must contain only the location part and must not contain the node identity (`peer_id`).

The `provider_id` must be used as the node identity. Therefore, the `Locator` must be completed by adding the `provider_id` at the end of it, which makes the `Locator` usable in the context of libp2p.

The canonical form of a `Locator` is the multiaddr **binary (byte) form**. Wherever a `Locator` is serialized — the transaction wire form ([Mantle Transaction Encoding](bedrock-mantle-encoding.md)) — its binary form is used. The human-readable string form (e.g. `/ip4/203.0.113.10/tcp/4001`) is presentational only and must never appear in an encoding.

The length of the binary form of a `Locator` is restricted to 329 bytes.

Implementations that accept the string form as input must parse it into the binary form before serialization, and every part of the address must be explicit (no implicit defaults).

### **Declaration Message**

The construction of the declaration message is as follows.

```python
class DeclarationMessage:
    service_type: ServiceType
    locators: list[Locator]
    provider_id: Ed25519PublicKey
    zk_id: ZkPublicKey
    note_pk: ZkPublicKey
    note_stake_pk: ZkPublicKey
    inputs: list[NoteNullifier]
    commitment_root: MerkleRoot
    amount: TokenValue
```

The `locators` list must be non-empty and its length must be limited to reduce the potential for abuse. Therefore, the length of the list cannot be longer than 8.

The message must be signed by the `provider_id` key to prove ownership of the key that is used for network-level authentication of the validator.

Where:

- `service_type` is the service declared;
- `locators` are the addresses of the validator ([Locators](#locators));
- `provider_id` and `zk_id` are the identifiers of the validator ([Identifiers](#identifiers));
- `note_pk` is the public key the service note and the rewards of the validator are created under. No check reads it and no proof covers its secret, so, as for the outputs of a Transfer, the wallet is responsible for it: a `note_pk` whose secret nobody holds locks the stake and the rewards for good;
- `note_stake_pk` is the [staking key](bedrock-mantle.md#keys) of the service note and of the rewards. Both keys can belong to a cold wallet, so the node keeps online only what serving and leading need ([Wallet Technical Standard](wallet-technical-standard.md#staking-keys));
- `inputs` are the [`NoteNullifier`](bedrock-mantle.md#note-commitment-and-nullifier) of the notes the declaration consumes, proven by a [ZkTransfer](bedrock-mantle.md#zero-knowledge-transfer-proof-zktransfer) against `commitment_root`;
- `commitment_root` is the root of the [commitment Merkle Mountain Range (MMR)](bedrock-mantle.md#commitment-merkle-mountain-range) of the ledger note set at the end of one of the last [`ROOT_WINDOW`](bedrock-mantle.md#ledger) blocks;
- `amount` is the value of the one service note the declaration creates under the `note_pk` and the `note_stake_pk`, used for minimum stake threshold verification purposes.

### **Declaration Storage**

Only valid declaration messages can be stored on the ledger. A declaration covers exactly one service. We define the `DeclarationInfo` as follows:

```python
class DeclarationInfo:
    service: ServiceType
    provider_id: Ed25519PublicKey
    service_note: NoteCommitment
    locators: list[Locator]
    zk_id: ZkPublicKey
    note_pk: ZkPublicKey
    note_stake_pk: ZkPublicKey
    created: EpochNumber
    active: EpochNumber
    withdraw_at: EpochNumber | None
    nonce: Nonce
```

Where:

- `service` is the service the declaration covers;
- `provider_id` is the `Ed25519PublicKey` the validator signs its messages with;
- `service_note` is the `NoteCommitment` of the service note created by the declaration in the SDP note set, whose value meets the minimum stake threshold;
- `locators` is a copy of the `locators` from the `DeclarationMessage`;
- `zk_id` is the `ZkPublicKey` the validator proves in the Proof of Quota;
- `note_pk` and `note_stake_pk` are copies of those of the `DeclarationMessage`, the keys the rewards of the validator are created under;
- `created` is the epoch of the block that contained the declaration;
- `active` is the epoch of the block that contained the latest accepted active message, initialised to `created + 2` ([Message Timing](#message-timing));
- `withdraw_at` is the epoch at which the node stops providing the service ([**Withdraw**](#withdraw)), and is `None` until the declaration is withdrawn;
- `nonce` is the `nonce` of the latest accepted active message, initialised with `created` as its `lifecycle_epoch` and a `sequence` of 0.

A `Nonce` is a 64-bit unsigned integer, `lifecycle_epoch · 2^32 + sequence`:

- `lifecycle_epoch` is the high 32 bits, an [`EpochNumber`](cryptarchia-protocol.md#epoch);
- `sequence` is the low 32 bits.

An active message is valid only if its `nonce`:

- has the `created` of the `DeclarationInfo` as its `lifecycle_epoch`;
- has a `sequence` greater than the `sequence` of the `nonce` of the `DeclarationInfo`.

Two declarations with the same `declaration_id` never share a `created` epoch, because a declaration is removed no earlier than epoch `created + 3` ([**Withdraw**](#withdraw)). If they could, a message signed for the earlier declaration would be valid for the later one.

The `declaration_id` (of a `DeclarationId` type) is the hash of the concatenation of the tag `DECLARATION_ID_V1`, `service` and `zk_id`:

```python
declaration_id = Hash(b"DECLARATION_ID_V1"||service||zk_id)
```

where:

- `b"DECLARATION_ID_V1"` is the 17 ASCII bytes of the domain separation tag of the `declaration_id`;
- `service` is the `ServiceType` production, one byte ([Service Types](#service-types));
- `zk_id` is the `ZkId` production, 32 bytes ([Mantle Transaction Encoding](bedrock-mantle-encoding.md#sdp-operations));
- `||` is byte concatenation, so the preimage is 50 bytes;
- `Hash` is BLAKE2b with a digest length of 32 bytes, unkeyed, without salt or personalization.

The `declaration_id` is not stored as part of the `DeclarationInfo` but is used to index it. All `DeclarationInfo` entries are held in `declarations`, indexed by service and then by `declaration_id`.

```python
declarations: dict[ServiceType, dict[DeclarationId, DeclarationInfo]]
```

### Identifier Uniqueness

Within the declarations of one service, each of the following is bound to at most one `DeclarationInfo`:

- the `zk_id`, so the `declaration_id` is unique;
- the `provider_id`.

The same identifier may be bound in several services. An identifier becomes available for reuse in a service once its declaration in that service has been removed (see [**Withdraw**](#withdraw)).

### Active Set

The **active set** of a service for an epoch $`n`$ is derived from that service's declarations in the snapshot read for that epoch ([Snapshots](#snapshots)) by keeping those for which both of the following hold:

- activity has been reported recently enough: `active + inactivity_period >= n`;
- the withdrawal has not taken effect: `withdraw_at` is `None`, or `n < withdraw_at`.

Both conditions are evaluated against the epoch $`n`$ the set is being derived for, not against the epoch the snapshot was taken in.

### Active Message

The construction of the active message is as follows:

```python
class ActiveMessage:
    declaration_id: DeclarationId
    nonce: Nonce
    metadata: Metadata
```

Where:

- `declaration_id` is the declaration the message attests for;
- `nonce` follows [Declaration Storage](#declaration-storage);
- `metadata` is service-specific node activeness metadata.

The message must be signed by the `provider_id` key of the declaration.

An active message attests to a single past epoch during which the node provided the service. The service defines when the message may be sent (see [Active Message](blend-protocol.md#active-message) for the Blend Network).

The `metadata` layout is service-defined; the SDP does not parse it.

### Withdraw Message

The construction of the withdraw message is as follows:

```python
class WithdrawMessage:
    declaration_id: DeclarationId
    service_note_nullifier: NoteNullifier
    outputs: list[NoteCommitment]
    excess_value: TokenValue
```

Where:

- `declaration_id` is the declaration withdrawn;
- `service_note_nullifier` is the `NoteNullifier` of the service note of the declaration, which the message consumes;
- `outputs` are the `NoteCommitment` of the notes returning its value;
- `excess_value` is the part of its value paying the fees.

The message must be signed by the `provider_id` key of the declaration.

A [ZkTransfer](bedrock-mantle.md#zero-knowledge-transfer-proof-zktransfer) by the holder of the service note, who has the spending secret key of the `note_pk`, proves the spend, against the service note of the declaration only. The message carries no `nonce`: it is valid only while the declaration has no withdrawal scheduled, and its nullifier is consumed once. The service note is consumed when the message is included, so its stake leaves Proof of Stake at once, and the `outputs` are released to the ledger when the declaration is removed.

### Serialization

Each message is the payload of one Mantle Operation ([SDP Operations](#service-declaration-protocol-sdp-operations)), serialized as the production of the [Mantle Transaction Encoding](bedrock-mantle-encoding.md#sdp-operations) named below, its fields in the order the message lists them:

| Message | Operation | Production |
| --- | --- | --- |
| `DeclarationMessage` | `SDP_DECLARE` | `SDPDeclare` |
| `ActiveMessage` | `SDP_ACTIVE` | `SDPActive` |
| `WithdrawMessage` | `SDP_WITHDRAW` | `SDPWithdraw` |

The signatures a message requires are carried in the Operation's proof and cover the Mantle transaction hash.

### Indexing

Every event must be correctly indexed to enable lighter synchronization of the changes. Therefore, we index every `declaration_id` according to `EventType`, `ServiceType`, and `Epoch`. Where `EventType = { "created", "active", "withdrawn" }` follows the type of the message.

The `Epoch` key is the epoch of the block that contained the message, for all three event types.

```python
events = {
    event_type: {
        service_type: {
            epoch: {
                declarations: list[declaration_id]
            }
        }
    }
}
```

## Protocol

### Declare

The Declare action associates a validator with a service it wants to provide. It requires sending a valid `DeclarationMessage` (as defined in [**Declaration Message**](#declaration-message)), which is then processed (as defined below) and stored (as defined in [**Declaration Storage**](#declaration-storage)).

The declaration message is considered valid when all of the following are met:

- The `inputs` are spendable and owned by the sender, and the `amount` meets the minimum stake threshold.
- The `zk_id` and the `provider_id` are each unbound in the `service_type` of the message ([Identifier Uniqueness](#identifier-uniqueness)).
- The `service_type` of the message holds fewer than `MAX_DECLARATIONS[service_type]` declarations ([Maximum Declarations](#maximum-declarations)).
- The sender holds the private key corresponding to the `provider_id`.
- The `locators` list is non-empty and not longer than 8 entries.

If all of the above conditions are fulfilled, then the declaration is stored on the ledger under its service and `declaration_id`; otherwise, the message is discarded.

### Active

The Active action marks a provider as actively providing its service. It requires sending a valid `ActiveMessage` (as defined in [Active Message](#active-message)), which is relayed to the service-specific node activity logic (as indicated by the service type in [Common SDP Structures](#common-sdp-structures)).

The Active action updates the `active` value of the `DeclarationInfo`. A declaration considered inactive is not removed from the registry, and an accepted active message makes it active again. A declaration is removed only by withdrawal ([**Withdraw**](#withdraw)); a removed declaration cannot become active again.

The SDP active action logic is:

1. A node sends an `ActiveMessage` transaction.
2. The `ActiveMessage` is verified by the SDP logic:
    1. The `declaration_id` returns an existing `DeclarationInfo`.
    2. The transaction containing `ActiveMessage` is signed by the `provider_id`.
    3. The `nonce` is valid for the `DeclarationInfo` ([Declaration Storage](#declaration-storage)).
3. If any of these conditions fail, discard the message and stop processing.
4. The message is processed by the service-specific activity logic, together with the epoch of the block that contained the message.
5. If the service-specific activity logic rejects the message, discard the message and stop processing.
6. The `active` field of the `DeclarationInfo` is set to that epoch.

An active message is valid only while the current epoch is at most `withdraw_at` (see [**Withdraw**](#withdraw)).

### **Withdraw**

The Withdraw action withdraws a service declaration. It requires sending a valid `WithdrawMessage` (as defined in [Withdraw Message](#withdraw-message)). The withdrawal marks the intent to stop providing the service.

Let `e` be the epoch of the block that contained the `WithdrawMessage`; `withdraw_at` records `e+2` ([Snapshots](#snapshots)). A declaration whose `withdraw_at` an epoch has reached is excluded from that epoch's [Active Set](#active-set).

The node provides the service through epoch `withdraw_at - 1`, its last rewardable epoch. The declaration is removed and the notes of its withdrawal released to the ledger at epoch `withdraw_at + 1` ([SDP Epoch Finalization](#sdp-epoch-finalization)).

The logic of the withdraw action is:

1. A node sends a `WithdrawMessage` transaction.
2. The `WithdrawMessage` is verified by the SDP logic.
    1. The `declaration_id` returns an existing `DeclarationInfo`.
    2. The transaction containing `WithdrawMessage` is signed by the `provider_id`.
    3. The `withdraw_at` of the `DeclarationInfo` is `None`.
    4. The ZkTransfer consumes the unspent service note of the declaration and balances the `outputs`.
3. If any of the above is not correct, then discard the message and stop.
4. Set the `withdraw_at` of the `DeclarationInfo` to the current epoch number plus two, consume the service note, and keep the `outputs` pending until the first slot of epoch `withdraw_at + 1` ([SDP_WITHDRAW](#sdp_withdraw)).
5. At epoch `withdraw_at + 1`, right after the final reward is paid out, the Mantle epoch finalization step removes the `DeclarationInfo`, and the pending `outputs` are released to the ledger ([SDP Epoch Finalization](#sdp-epoch-finalization)).

### Query

A node must answer the following queries from the finalized state ([Snapshots](#snapshots)):

- `GetDeclarationInfo(declaration_id)`, returns the `DeclarationInfo` held under the `declaration_id`.
- `GetAllDeclarationInfo(service_type)`, returns every `DeclarationInfo` of the `service_type`, keyed by `declaration_id`.

A query for a `declaration_id` or a `service_type` the finalized state does not hold returns an error.

## Service Declaration Protocol (SDP) Operations

These Operations implement the Service Declaration Protocol.

Validators must keep the following state when implementing SDP Operations:

```python
providers: dict[ServiceType, dict[Ed25519PublicKey, DeclarationId]]
declarations: dict[ServiceType, dict[DeclarationId, DeclarationInfo]]
```

`declarations` holds one map per `ServiceType`, keyed by `declaration_id`.
`providers` maps a provider identity to its declaration in each service.
`find_declaration` returns the service and the entry of a `declaration_id`, or
`None` when no service holds it:

```python
def find_declaration(declarations, declaration_id):
    for service, entries in declarations.items():
        if declaration_id in entries:
            return service, entries[declaration_id]
    return None
```

### Common SDP Structures

```python
class ServiceType(Enum):
    BN=0 # Blend Network; the one-byte discriminant is the canonical encoding

# the most declarations a service holds, every stored declaration counting
# (see SDP: Maximum Declarations)
MAX_DECLARATIONS: dict[ServiceType, int] = {
    ServiceType.BN: 2**20,
}

class Locator(bytes):
    # multiaddr binary form; the canonical encoding
    # (see SDP: Locators)
    def validate(self):
        assert len(self) <= 329
        assert validate_multiaddr(self)

class MinStake:
    threshold: TokenValue # stake value

class ServiceParameters:
    inactivity_period: NumberOfEpochs # number of epochs

class DeclarationInfo:
    service: ServiceType
    provider_id: Ed25519PublicKey
    service_note: NoteCommitment            # the note of the SDP note set staked by the declaration
    locators: list[Locator]
    zk_id: ZkPublicKey
    note_pk: ZkPublicKey        # the public key of the service note and of the rewards
    note_stake_pk: ZkPublicKey  # the staking key of the service note and of the rewards
    created: EpochNumber
    active: EpochNumber
    withdraw_at: EpochNumber | None
    # lifecycle_epoch << 32 | sequence, see Declaration Storage in the SDP
    nonce: int
```

### SDP_DECLARE

The service registration follows the definition given in [**Declaration Message**](#declaration-message):

#### Payload

```python
class DeclarationMessage:
    service_type: ServiceType
    locators: list[Locator]
    provider_id: Ed25519PublicKey
    zk_id: ZkPublicKey
    note_pk: ZkPublicKey
    note_stake_pk: ZkPublicKey
    inputs: list[NoteNullifier]
    commitment_root: MerkleRoot
    amount: TokenValue
```

`note_pk` is the public key and `note_stake_pk` the [staking key](bedrock-mantle.md#keys) the service note and the rewards of the validator are created under. No check reads them and no proof covers their secrets, so getting them right is the wallet's responsibility, as for the outputs of a Transfer: a `note_pk` whose secret nobody holds locks the stake for good, and a declarer can keep both keys in a cold wallet.

Service notes are introduced in [Service notes](bedrock-mantle.md#service-notes) and serve as Service collaterals. They cannot be spent before the owner withdraws its participation from the declared service.

#### Proof

```python
class DeclarationProof:
    zk_proof: ZkTransfer             # proving spendability over inputs
    provider_sig: Ed25519Signature  # signature proving ownership of provider key
```

  see: [Zero Knowledge Transfer Proof (ZkTransfer)](bedrock-mantle.md#zero-knowledge-transfer-proof-zktransfer).

#### Execution Gas

  SDP Declare Operations have a fixed Execution Gas cost of `EXECUTION_SDP_DECLARE_GAS`. See [Gas Determination](bedrock-mantle.md#gas-determination) for the Execution Gas values.

#### Validation

  *Given*

```python
txhash: hash                    # the txhash of the transaction we are validating
declaration: DeclarationMessage # the declaration we are validating
proof: DeclarationProof

min_stake: MinStake      # the minimum stake of the era of the block's slot
ledger: Ledger           # the note sets
providers: dict[ServiceType, dict[Ed25519PublicKey, DeclarationId]]
declarations: dict[ServiceType, dict[DeclarationId, DeclarationInfo]]
```

  *Validate*

  The declaration is verified according to [Declare](#declare).

  1. Ensure no identifier is already taken
     ([Identifier Uniqueness](#identifier-uniqueness)),
     the `declaration_id` being derived as in [Declaration Storage](#declaration-storage).
      ```python
      declare_id = declaration_id(declaration)
      assert declare_id not in declarations[declaration.service_type]
      assert declaration.provider_id not in providers[declaration.service_type]
      ```

  2. Ensure the service holds fewer than its maximum number of declarations
     ([Maximum Declarations](#maximum-declarations)).
      ```python
      assert len(declarations[declaration.service_type]) < MAX_DECLARATIONS[declaration.service_type]
      ```

  3. Ensure the locators list is non-empty and has no more than 8 entries.
      ```python
      assert len(declaration.locators) >= 1
      assert len(declaration.locators) <= 8
      ```

  4. Ensure the inputs are spendable and the value is sufficient for joining the service.
      ```python
      ledger.sets[LEDGER_SET].assert_spendable(declaration.inputs)
      assert declaration.amount >= min_stake.threshold
      ```

  5. Ensure ownership over the inputs and `provider_id`.
      ```python
      assert ledger.sets[LEDGER_SET].verify_transfer(declaration.inputs,
                                                     [], # no outputs
                                                     declaration.amount,
                                                     declaration.commitment_root,
                                                     FiniteField(txhash, byte_order="little", modulus = p),
                                                     proof.zk_proof)
      assert Ed25519_verify(txhash, declaration.provider_id, proof.provider_sig)
      ```

#### Execution

  *Given*

```python
declaration: DeclarationMessage # the declaration we are executing
current_epoch: EpochNumber
ledger: Ledger
providers: dict[ServiceType, dict[Ed25519PublicKey, DeclarationId]]
declarations: dict[ServiceType, dict[DeclarationId, DeclarationInfo]]
```

  *Execute*

  1. Consume the inputs in the ledger note set.
      ```python
      ledger.sets[LEDGER_SET].execute_spending(declaration.inputs)
      ```

  2. Create the service note under the `note_pk` and the `note_stake_pk` in the [SDP note set](bedrock-mantle.md#ledger), `SDP_SET`, its nonce and commitment derived as in [Note Commitment and Nullifier](bedrock-mantle.md#note-commitment-and-nullifier).
      ```python
      declaration_op_id = derive_op_id(declaration)
      service_note = Note(
          value=declaration.amount,
          nonce=derive_note_nonce(declaration_op_id, 0, declaration.amount, declaration.note_pk),
          public_key=declaration.note_pk,
          stake_public_key=declaration.note_stake_pk
      )
      ledger.sets[SDP_SET].execute_adding([derive_note_commitment(service_note)])
      ```

  3. Index the provider identity by this declaration.
      ```python
      declare_id = declaration_id(declaration)
      providers[declaration.service_type][declaration.provider_id] = declare_id
      ```

  4. Store the declaration as explained in [**Declaration Storage**](#declaration-storage).
      ```python
      declarations[declaration.service_type][declare_id] = DeclarationInfo(
          service=declaration.service_type,
          provider_id=declaration.provider_id,
          service_note=derive_note_commitment(service_note),
          locators=declaration.locators,
          zk_id=declaration.zk_id,
          note_pk=declaration.note_pk,
          note_stake_pk=declaration.note_stake_pk,
          created=current_epoch,
          active=current_epoch + 2,
          withdraw_at=None,
          nonce=current_epoch << 32,  # lifecycle_epoch = created, sequence = 0
      )
      ```

### SDP_WITHDRAW

The service withdrawal follows the definition given in [Withdraw Message](#withdraw-message).

#### Payload

```python
class WithdrawMessage:
    declaration: DeclarationId
    service_note_nullifier: NoteNullifier  # nullifier of the service note of the declaration
    outputs: list[NoteCommitment]          # commitments of the notes created in the ledger note set
    excess_value: TokenValue               # the excess to pay the fees
```

The withdrawal consumes the service note of the declaration and creates the notes that return its value. Its ZkTransfer is proven against the root of an empty MMR to which only the service note is appended. That root is computed from the commitment held in the declaration, so the nullifier is the one of this service note and of no other note. A withdrawal carries no nonce: it is valid only while the declaration has no withdrawal scheduled, and that single nullifier is consumed once, so it cannot be replayed.

The service note is consumed when the withdrawal is posted, so the stake leaves Proof of Stake at once and its excess pays the fees. The outputs wait in the [`pending_withdrawals`](bedrock-mantle.md#ledger) of the ledger, as an entry with no input, until the declaration is removed at the first slot of epoch `withdraw_at + 1`, where [`release_withdrawals`](bedrock-mantle-channels.md#channel_withdraw) creates them in the ledger note set. Having no input to check, the entry is always released, so the value of the service note is counted once.

#### Proof

  A signature from the `provider_id` attached to the declaration and a [Zero Knowledge Transfer Proof (ZkTransfer)](bedrock-mantle.md#zero-knowledge-transfer-proof-zktransfer) by the holder of the service note, who has the secret of the `note_pk`, are required for withdrawing from a service.

```python
class WithdrawProof:
    zk_proof: ZkTransfer             # consuming the service note
    provider_sig: Ed25519Signature   # signature proving ownership of provider key
```

#### Execution Gas

  SDP Withdraw Operations have a fixed Execution Gas cost of `EXECUTION_SDP_WITHDRAW_GAS`. See [Gas Determination](bedrock-mantle.md#gas-determination) for the Execution Gas values.

#### Validation

  *Given*

```python
txhash: hash # Mantle transaction hash of the tx containing this operation
withdraw: WithdrawMessage
proof: WithdrawProof

ledger: Ledger
declarations: dict[ServiceType, dict[DeclarationId, DeclarationInfo]]
```

  *Validate*

  Validate SDP withdrawal according to [**Withdraw**](#withdraw).

  1. Ensure declaration exists.
      ```python
      found = find_declaration(declarations, withdraw.declaration)
      assert found is not None
      _, declare_info = found
      ```
  2. Ensure the declaration is not already scheduled for withdrawal.
      ```python
      assert declare_info.withdraw_at is None
      ```
  3. Ensure the `provider_id` attached to this declaration authorized this Operation.
      ```python
      assert Ed25519_verify(txhash, declare_info.provider_id, proof.provider_sig)
      ```
  4. Ensure the service note of the declaration is unspent, consumed by its holder and balances the outputs, with [`ZkTransfer_verify`](bedrock-mantle.md#zero-knowledge-transfer-proof-zktransfer) against the [`mmr_root`](bedrock-mantle.md#commitment-merkle-mountain-range) of the single peak holding the service note.
      ```python
      ledger.sets[SDP_SET].assert_spendable([withdraw.service_note_nullifier])
      assert ZkTransfer_verify([withdraw.service_note_nullifier],
                               withdraw.outputs,
                               withdraw.excess_value,
                               mmr_root([(declare_info.service_note, 0)]),  # one peak, the service note
                               FiniteField(txhash, byte_order="little", modulus = p),
                               proof.zk_proof)
      ```

#### Execution

  *Given*

```python
withdraw: WithdrawMessage

current_epoch: EpochNumber # current epoch
ledger: Ledger
declarations: dict[ServiceType, dict[DeclarationId, DeclarationInfo]]
```

  *Execute*

  Executes the withdrawal protocol [**Withdraw**](#withdraw).

  1. Update the declaration info with the withdrawal epoch.
      ```python
      _, declare_info = find_declaration(declarations, withdraw.declaration)
      declare_info.withdraw_at = current_epoch + 2
      ```

  2. Consume the service note in the SDP note set.
      ```python
      ledger.sets[SDP_SET].execute_spending([withdraw.service_note_nullifier])
      ```

  3. Keep the outputs in the [`pending_withdrawals`](bedrock-mantle.md#ledger) of the ledger, with no input, until the first slot of epoch `withdraw_at + 1`, `first_slot_of_epoch` being that of [Era Boundaries](bedrock-eras.md#era-boundaries).
      ```python
      ledger.pending_withdrawals.append((first_slot_of_epoch(declare_info.withdraw_at + 1),
                                         SDP_SET,
                                         [],
                                         withdraw.outputs))
      ```

### SDP Epoch Finalization

Withdrawn declarations are removed by Mantle as part of the epoch transition,
not when the `WithdrawMessage` is processed. The rewards of epoch
`withdraw_at - 1` ([Withdraw](#withdraw))
are distributed in the first block of epoch `withdraw_at + 1` (see
[Service Reward Distribution Protocol](bedrock-service-reward-distribution.md)).
In that same block, after the rewards have been distributed, every declaration
with `withdraw_at + 1 <= current_epoch` is removed and the outputs of its withdrawal
released, through its [pending withdrawal](#sdp_withdraw).
Declarations that withdrew without earning a final reward are removed by the
same step.

  *Given*

```python
current_epoch: EpochNumber
providers: dict[ServiceType, dict[Ed25519PublicKey, DeclarationId]]
declarations: dict[ServiceType, dict[DeclarationId, DeclarationInfo]]
```

  *Execute*

  For every `service`, `declare_id`, `declare_info` in `declarations` where
  `declare_info.withdraw_at is not None and declare_info.withdraw_at + 1 <= current_epoch`:

  1. Release the provider identity the declaration held.
      ```python
      del providers[service][declare_info.provider_id]
      ```

  2. Remove the declaration.
      ```python
      del declarations[service][declare_id]
      ```

### SDP_ACTIVE

The service active action follows the definition given in [Active Message](#active-message).

#### Payload

```python
class Active:
    declaration: DeclarationId
    nonce: int
    metadata: ActivityMetadata # tagged service-specific activity metadata
```

#### Proof

  A signature from the `provider_id` attached to the declaration.

```python
Ed25519Signature
```

#### Execution Gas

  SDP Active Operations have a fixed Execution Gas cost of `EXECUTION_SDP_ACTIVE_GAS`. See [Gas Determination](bedrock-mantle.md#gas-determination) for the Execution Gas values.

#### Validation

  *Given*

```python
txhash: hash # Mantle transaction hash of the tx containing this operation
active: Active
signature: Ed25519Signature

declarations: dict[ServiceType, dict[DeclarationId, DeclarationInfo]]
```

  *Validate*

`active.metadata` MUST satisfy the encoding and validation rules of its selected [activity-metadata variant](bedrock-mantle-encoding.md#sdp-operations). The current Blend variant follows [Blend Protocol — Active Message](blend-protocol.md#active-message).

```python
found = find_declaration(declarations, active.declaration)
assert found is not None
_, declaration_info = found

assert active.nonce >> 32 == declaration_info.created
assert active.nonce & 0xFFFFFFFF > declaration_info.nonce & 0xFFFFFFFF

assert Ed25519_verify(txhash, declaration_info.provider_id, signature)
```

#### Execution

  *Given*

```python
active: Active

current_epoch: EpochNumber # epoch of the block containing this operation
declarations: dict[ServiceType, dict[DeclarationId, DeclarationInfo]]
```

  *Execute*

  Executes the active protocol [Active](#active). If the service-specific activity logic rejects the message, the Operation is invalid.

  1. Update the declaration info with the nonce and the epoch.
      ```python
      _, declaration_info = find_declaration(declarations, active.declaration)
      declaration_info.nonce = active.nonce
      declaration_info.active = current_epoch
      ```

# Default Service Parameters

## Blend Network

```python
class BlendNetworkServiceParameters:
    inactivity_period: 2
```
