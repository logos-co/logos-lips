# SERVICE-REWARD-DISTRIBUTION-PROTOCOL

| Field | Value |
| --- | --- |
| Name | Service Reward Distribution Protocol |
| Slug | 86 |
| Status | raw |
| Category | Standards Track |
| Editor | Thomas Lavaur <thomas@logos.co> |
| Contributors | David Rusu <davidrusu@logos.co>, Mehmet Gonen <mehmet@logos.co>, Marcin Pawlowski <marcin@logos.co>, Filip Dimitrijevic <filip@logos.co> |

<!-- timeline:start -->

## Timeline

- **2026-05-27** — [`b7602ed`](https://github.com/logos-co/logos-lips/blob/b7602ed8a225d41ca0bfaaa432524dc84d2ded7e/docs/blockchain/raw/bedrock-service-reward-distribution.md) — chore: move blockchain specs from notion to github
- **2026-05-18** — [`58b5698`](https://github.com/logos-co/logos-lips/blob/58b56988429f4d69a9e10a9fc118725e229e37c5/docs/blockchain/raw/bedrock-service-reward-distribution.md) — chore(blockchain): migrate contributor emails to @logos.co (#338)
- **2026-01-19** — [`f24e567`](https://github.com/logos-co/logos-lips/blob/f24e567d0b1e10c178bfa0c133495fe83b969b76/docs/blockchain/raw/bedrock-service-reward-distribution.md) — Chore/updates mdbook (#262)
- **2026-01-16** — [`89f2ea8`](https://github.com/logos-co/logos-lips/blob/89f2ea89fc1d69ab238b63c7e6fb9e4203fd8529/docs/blockchain/raw/bedrock-service-reward-distribution.md) — Chore/mdbook updates (#258)

<!-- timeline:end -->

# Revisions History

| **Version** | **Changes** | **Date** |
| --- | --- | --- |
| 1.0.0 | Initial version. | 2025-11-03 |
| 1.1.0 | Removed references to DA Replaced references to Nomos with Logos Blockchain | 2026-04-17 |
| 1.2.1 | [[RFC] Enforce NoteId uniqueness](mantle-transaction-encoding/appendices/rfc-enforce-noteid-uniqueness.md). | 2026-04-24 |
| 1.3.0 | [RFC] Remove Concept of a Session | 2026-06-22 |
| 1.3.1 | [RFC] One canonical encoding for `ServiceType` and `Locator` | 2026-08-14 |
| 1.3.2 | Pinned the encoding of `epoch_number` in the reward `op_id` preimage to the 4 bytes of an [`EpochNumber`](cryptarchia-v1-protocol.md#epoch) | 2026-08-25 |
| 1.3.3 | One reward note per `zk_id`, and none for a zero reward, matching the implementation | 2026-09-01 |
| 1.3.4 | Adopted "active message" as the single name for the message | 2026-09-02 |
| 1.4.0 | Reward notes are private notes whose commitments are appended to the commitment MMR of the ledger note set, their nonce derived from `hash(ServiceType \|\| epoch_number)` and their output number. The Blend reward is paid from `blend_rewards_pending`, what it does not distribute returning to `rewards_pool` | 2026-10-07 |
| 1.4.1 | Links to Mantle point to `bedrock-mantle.md`, links to `SDP_ACTIVE` and the SDP epoch finalization to `bedrock-service-declaration-protocol.md` and links to the Cryptarchia Protocol to `cryptarchia-protocol.md` | 2026-11-25 |
| 1.5.0 | The reward note of a `zk_id` is created under the `note_pk` and the `note_stake_pk` of its declaration, its nonce derived over `note_pk` | 2026-11-25 |
| 1.5.1 | The reward `op_id` hashes the rewarded epoch **N** with BLAKE2b-256, unkeyed and untagged, with an example | 2026-12-01 |
| 1.6.0 | The reward notes are appended by service, in ascending order of the `ServiceType` discriminant, and within a service by `zk_id`, smallest first, compared by the integer value of its field element | 2026-12-01 |
| 1.6.1 | The reward notes are paid to the `note_spend_pk` and the `note_stake_pk` of the declaration | 2026-12-16 |
| 1.7.0 | The rewards of epoch **N** are distributed in the block that follows the last block of epoch **N+1** | 2026-12-22 |

# Introduction

Logos Blockchain relies on the Blend Network service to operate. The service requires an independent set of known nodes. For sustainability and fairness, these services must compensate service validators based on their participation. Validators first declare their participation through [Service Declaration Protocol](bedrock-service-declaration-protocol.md). The **Service Reward Distribution Protocol** enables deterministic, efficient, and verifiable reward distribution to validators based on their activity within each service.

Each service defines:

- The validator activity rule that distinguishes between active and inactive validators.
- The reward formula for distributing the epoch’s rewards at the end of the epoch.

This document describes the protocol's logic for deterministically distributing rewards through Mantle Transactions for services.

# Overview

The protocol unfolds over three key phases, aligned with validator epochs:

1. **Service Activity Tracking** (epoch N+1): Service validators submit signed active messages to attest to their participation of epoch N through a Mantle Transaction (see [SDP_ACTIVE](bedrock-service-declaration-protocol.md#sdp_active)).
2. **Service Reward Derivation** (End of epoch N+1): Nodes compute each validator’s reward based on validated active messages and the different service reward policies.
3. **Service Reward Distribution** (Block after the last block of epoch N+1): Rewards are distributed to validators marked as active for the service. This is done by inserting new notes in the ledger corresponding to the reward amount for each active validator.

![Diagram](bedrock-service-reward-distribution/assets/341261aa-09df-804b-ae7f-cec3cb5d830c.png)

**Core Properties:**

- Service rewards are distributed to the keys of the service note of each validator [SDP declaration](bedrock-service-declaration-protocol.md), `note_spend_pk` and `note_stake_pk`, counted per `zk_id`.
- Minimal Block Overhead: rewards are directly added to the ledger without involving Mantle Transactions.

# Protocol

## Activity tracking

Throughout epoch **N+1**, the block proposers integrate Mantle Transactions containing [SDP_ACTIVE Operations](bedrock-service-declaration-protocol.md#sdp_active). These transactions originate from service validators and are used to [derive their activity according to the service provided policy](bedrock-service-declaration-protocol.md). The protocol does not prescribe a unique activity rule: each service defines what qualifies as valid participation, enabling flexibility across different services.

Service validators are economically incentivized to participate actively since only active validators will be rewarded. Moreover, by decoupling activity submission from reward calculation, the system remains robust to network latency.

This generalized mechanism accommodates a wide range of services without requiring specialized infrastructure. It enables services to evolve their own activity rules independently while preserving a shared framework for reward distribution.

## Service Reward Calculation

At the end of epoch **N+1**, service rewards for the validator `n` for the epoch **N** are computed by the different services taking as input the rewards of the epoch:

$$
Rewards^n := serviceReward(n,Rewards\_Epoch)
$$

Where $`Rewards\_Epoch`$ are the total rewards of epoch **N**. The $`Rewards\_Epoch`$ of the Blend service is `blend_rewards_closed` at the block that follows the last block of epoch **N+1** ([Block Rewards](block-rewards.md#deterministic-implementation)). $`Rewards^n`$ is stored as an array that maps each validator's `zk_id` to their allocated reward.

## Service Reward Distribution

Service rewards are distributed in the block that follows the last block of epoch **N+1**. The rewards are inserted directly in the ledger without triggering any Mantle validation: the commitment of each reward note is appended to the commitment MMR of the ledger note set of the [Mantle Ledger](bedrock-mantle.md#ledger). The nonce of each note is `derive_note_nonce(op_id, output_number, value, note_spend_pk)`, over the public key of the note as for every note the ledger creates ([Note Commitment and Nullifier](bedrock-mantle.md#note-commitment-and-nullifier)), its uniqueness coming from `(op_id, output_number)`, using the result of `hash(`[`ServiceType`](bedrock-service-declaration-protocol.md)`|| epoch_number)` as the `op_id`, where `ServiceType` is serialized as its canonical one-byte discriminant ([Service Types](bedrock-service-declaration-protocol.md#service-types)) and `epoch_number` as the 4 bytes of an [`EpochNumber`](cryptarchia-protocol.md#epoch). A `zk_id` whose reward amount is zero receives no note. The output number is the position of the `zk_id` among the rewarded `zk_id`s, ordered by `zk_id`, smallest first, compared by the integer value of its field element.

In the reward `op_id`, `epoch_number` is **N**, the epoch whose service the notes reward, the `Hash` of the [`declaration_id`](bedrock-service-declaration-protocol.md#declaration-storage), taken over the 5 bytes of the preimage. Each service rewards an epoch once, so `(ServiceType, N)` names a single distribution, and a rewarded node rebuilds the nonces of its notes from the epoch its active message attests to. Every Operation identifier hashes the 15-byte tag `OPERATION_ID_V1` before its payload ([`derive_op_id`](bedrock-mantle.md#note-commitment-and-nullifier)), so a reward `op_id` equals the `op_id` of an Operation only through a collision of BLAKE2b. For example, the Blend rewards of epoch 7 hash the 5 bytes `0x0007000000` into the `op_id` `0x06f8b4ebc72d94a9f5de5118e06090c9f0ecbf293e3cb65e095350725d5b5761`.

The reward must:

  - Transfer the correct reward amount according to [Service Reward Calculation](#service-reward-calculation).2
  - Be sent to the keys of the service note of the declaration of the `zk_id` ([Declaration Storage](bedrock-service-declaration-protocol.md#declaration-storage)): `note_spend_pk` as the public key of the note and `note_stake_pk` as its [staking key](bedrock-mantle.md#keys).
  - Be distributed as exactly one note per rewarded `zk_id`. Rewards are never summed or merged into a shared note.
  - Be executed identically by every node processing the block that follows the last block of epoch N+1. This happens by appending the notes by service, in ascending order of the `ServiceType` discriminant, and within a service in the order of their output numbers. Both orders depend on the keys alone, so every node appends the notes alike, however it stores its services or encodes the `zk_id`s.
  - Be paid, for the Blend service, from `blend_rewards_closed` ([Block Rewards](block-rewards.md#deterministic-implementation)): the total of the reward notes is debited from it, and the part of the Blend reward of epoch N that the notes do not use, when no reward is calculated or as the remainder of the division among the nodes, moves from it to `rewards_reserve`.

Nodes indirectly verify the correct inclusion of rewards because all consensus-validating nodes must maintain the same ledger view to derive the commitment roots of recent blocks and the eligible roots, which serve as inputs for verifying the transactions and the [Proof of Leadership](cryptarchia-proof-of-leadership.md).

After the epoch-**N** rewards are distributed, withdrawn declarations whose last rewardable epoch was **N** are removed by Mantle as part of the same epoch transition (see [SDP Epoch Finalization](bedrock-service-declaration-protocol.md#sdp-epoch-finalization)).
