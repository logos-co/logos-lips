# [RFC] Service-Reward-Distribution: Define the epoch and the hash of the reward op_id

**Motivation and proposal:** [PR #576](https://github.com/logos-co/logos-lips/pull/576)

## Change log

| **Revision** | **Description** | **Date** |
| --- | --- | --- |
| v1 | Initial RFC | 2026-12-01 |

## Reviewer Orientation

Single-document change: read the [Service Reward Distribution](../bedrock-service-reward-distribution.md#service-reward-distribution) section, the paragraph that introduces `hash(ServiceType || epoch_number)` and the paragraph after it. Focus on [the epoch and the hash](#1-the-epoch-and-the-hash-of-the-reward-op_id) (Critical: the reward commitments every node appends to the ledger note set derive from this `op_id`).

# Discussion

## The rewarded epoch

`epoch_number` is N, the epoch whose service the notes reward; the first block of epoch N+2 pays them. Each service rewards an epoch once, so `(ServiceType, N)` names a single distribution, and the pairs `(op_id, output_number)` of two distributions never meet. A rewarded node attested to epoch N in its active message, so it knows the epoch it rebuilds its nonces from.

The node settles the choice. In `ledger/src/mantle/sdp/rewards/blend/current_epoch.rs`, the epoch transition from N to N+1 makes N the target epoch (`TargetEpochState::new(last_epoch_state.epoch(), ...)`), the epoch whose active messages epoch N+1 collects. In `ledger/src/mantle/sdp/rewards/blend/target_epoch.rs`, the transition from N+1 to N+2 finalizes that target epoch and calls `distribute_rewards(rewards, target_epoch_state.epoch(), ServiceType::BlendNetwork)`, so the `op_id` takes N.

## The hash

`hash` is BLAKE2b with a digest length of 32 bytes, unkeyed, without salt or personalization: the `Hash` that the [Declaration Storage](../bedrock-service-declaration-protocol.md#declaration-storage) of the Service Declaration Protocol defines for the `declaration_id`, and the `Hasher` of `derive_op_id`. The node computes the `op_id` in `create_reward_op_id` (`ledger/src/mantle/sdp/rewards/mod.rs`) with `lb_core::crypto::Hasher`, which is `Blake2b<U32>`, over the canonical one-byte `ServiceType` and then the epoch as `u32::to_le_bytes`.

The preimage carries no domain separation tag, as in the node. Every Operation identifier hashes the 15-byte tag `OPERATION_ID_V1` before its payload, so its preimage is at least 15 bytes long and differs from the 5-byte reward preimage; a reward `op_id` equals the `op_id` of an Operation only through a collision of BLAKE2b. The Genesis distribution and the proof of work claim take their nonces from Operation identifiers, so the same holds for them. The cost is that this separation rests on the length of the preimage alone: a later derivation of a ledger `op_id` from a short untagged `Hash` preimage would have to take a tag of its own.

## The example

The spec gives one example, the `op_id` of the Blend rewards of epoch 7, `0x06f8b4ebc72d94a9f5de5118e06090c9f0ecbf293e3cb65e095350725d5b5761`, the BLAKE2b-256 digest of `0x0007000000`. The node test `reward_op_id_hashes_the_one_byte_service_type_and_the_four_byte_epoch` checks the same preimage against `Hasher`, but not the digest itself; the Implementation adds it.

# Details

## 1. The epoch and the hash of the reward op_id

In the [Service Reward Distribution](../bedrock-service-reward-distribution.md#service-reward-distribution), a paragraph follows the one that derives the nonce of each reward note from `hash(ServiceType || epoch_number)`:

```diff
+In the reward `op_id`, `epoch_number` is **N**, the epoch whose service the notes reward, and `hash` is BLAKE2b with a digest length of 32 bytes, unkeyed, without salt or personalization, the `Hash` of the [`declaration_id`](bedrock-service-declaration-protocol.md#declaration-storage), taken over the 5 bytes of the preimage with no domain separation tag. Each service rewards an epoch once, so `(ServiceType, N)` names a single distribution, and a rewarded node rebuilds the nonces of its notes from the epoch its active message attests to. Every Operation identifier hashes the 15-byte tag `OPERATION_ID_V1` before its payload ([`derive_op_id`](bedrock-mantle.md#note-commitment-and-nullifier)), so a reward `op_id` equals the `op_id` of an Operation only through a collision of BLAKE2b. For example, the Blend rewards of epoch 7 hash the 5 bytes `0x0007000000` into the `op_id` `0x06f8b4ebc72d94a9f5de5118e06090c9f0ecbf293e3cb65e095350725d5b5761`.
```

The encodings of `ServiceType` (one byte) and `epoch_number` (the 4 little-endian bytes of an `EpochNumber`) stay where the paragraph before states them.

# Implementation

- [ ] In `ledger/src/mantle/sdp/rewards/mod.rs`, extend `reward_op_id_hashes_the_one_byte_service_type_and_the_four_byte_epoch` to compare `create_reward_op_id(Epoch::new(7), ServiceType::BlendNetwork)` with the literal digest `0x06f8b4ebc72d94a9f5de5118e06090c9f0ecbf293e3cb65e095350725d5b5761`.
- [ ] Verify the implementation matches this specification.

# Affected Specifications

| Specification | Status | Note |
| --- | --- | --- |
| [Service Reward Distribution Protocol](../bedrock-service-reward-distribution.md) | Modified | Revision 1.5.1 |
