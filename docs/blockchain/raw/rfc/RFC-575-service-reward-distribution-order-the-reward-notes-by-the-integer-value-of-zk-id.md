# [RFC] Service-Reward-Distribution: Order the reward notes by the integer value of zk_id

**Motivation and proposal:** [PR #575](https://github.com/logos-co/logos-lips/pull/575)

## Change log

| **Revision** | **Description** | **Date** |
| --- | --- | --- |
| v1 | Initial RFC | 2026-12-01 |

## Reviewer Orientation

Single-document change: read the [Service Reward Distribution](#1-the-output-number-follows-the-integer-order-of-zk_id) section of the [Service Reward Distribution Protocol](#affected-specifications); focus on the comparison (integer value of the field element, smallest first) and on the consistency requirement pointing to the output numbers.

# Discussion

## The comparison is on integers

A `zk_id` is a field element, encoded as 32 little-endian bytes ([Mantle Transaction Encoding](../bedrock-mantle-encoding.md)). The reward notes compare the integer values of the field elements, smallest first. The order is a property of the keys, so it is the same whatever encoding a node stores them in. It is also the comparison the other specifications already use on field elements: the Proof of Quota orders the `zk_id` leaves of its Merkle tree of core nodes from the smallest to the biggest as natural numbers ([Constraints](../proof-of-quota.md#constraints)), and every `<` between field elements in the Proof of Leadership compares their canonical integer representatives ([Zero-knowledge Proof Statement](../cryptarchia-proof-of-leadership.md#zero-knowledge-proof-statement)).

The cost falls on an implementation that keeps the keys as bytes: it decodes each `zk_id` to its integer, or compares the encodings from the last byte to the first, before sorting. A plain byte-by-byte sort of the little-endian encodings gives a different order and a different ledger.

## The order is total

The `zk_id`s of the declarations of one service are unique ([Identifier Uniqueness](../bedrock-service-declaration-protocol.md#identifier-uniqueness)), so no two rewarded `zk_id`s take the same position and every node derives the same output numbers.

## The node already uses this order

`distribute_rewards` in `ledger/src/mantle/sdp/rewards/mod.rs` drops the zero rewards, sorts the rest with `sort_by_key` on the `zk_id`, and takes each note's index in that list as its output number, which it passes to `derive_note_nonce`. The `zk_id` type, `PublicKey` in `kms/keys/src/keys/zk/public.rs`, derives `Ord` over its inner `Fr`, and arkworks (`ark-ff` 0.5) orders `Fr` by its canonical integer (`into_bigint`, most significant limb first). The specification takes the node's order, so the change is a patch bump.

## Order across services

Each service pays its reward notes under its own `op_id`, `hash(ServiceType || epoch_number)`, so the notes of two services never share a nonce. The specification orders the notes within one service; it does not fix the order in which the notes of different services are appended to the ledger note set. Today only the Blend service pays rewards, so a single order exists. The node concatenates the notes of each service in the iteration order of its map of services (`ledger/src/mantle/sdp/mod.rs`, a `HashTrieMapSync` keyed by `ServiceType`).

> **TODO (author):** fix the order in which the reward notes of different services are appended, for when a second service pays rewards (for example by ascending `ServiceType` discriminant), here or in the change that adds that service.

# Details

## 1. The output number follows the integer order of zk_id

In [Service Reward Distribution](../bedrock-service-reward-distribution.md#service-reward-distribution), the sentence defining the output number names the comparison and says why it is fixed:

```diff
-The output number is the position of the `zk_id` among the rewarded `zk_id`s, sorted in ascending order.
+The output number is the position of the `zk_id` among the rewarded `zk_id`s, ordered by `zk_id`,
+smallest first, compared by the integer value of its field element. This order depends on the keys
+alone, so every node numbers the notes alike whatever encoding it stores them in.
```

The requirement that every node executes the distribution identically points to that order:

```diff
-  - Be executed identically by every node processing the first block of epoch N+2. This happens by inserting notes in the ledger in ascending order of `zk_id`.
+  - Be executed identically by every node processing the first block of epoch N+2. This happens by inserting notes in the ledger in the order of their output numbers.
```

The Service Reward Distribution Protocol revision is 1.5.1.

# Implementation

- [ ] No implementation required (specification-only change): the node already sorts the reward notes by the integer value of `zk_id`.
- [ ] Add a test to `ledger/src/mantle/sdp/rewards/mod.rs` that rewards the `zk_id`s `1` and `256`, whose integer order and little-endian byte order differ, and checks that `distribute_rewards` gives `1` output number `0` and `256` output number `1`.
- [ ] Verify the implementation matches this specification.

# Affected Specifications

| Specification | Status | Note |
| --- | --- | --- |
| [Service Reward Distribution Protocol](../bedrock-service-reward-distribution.md) | Modified | Revision 1.5.1 |
