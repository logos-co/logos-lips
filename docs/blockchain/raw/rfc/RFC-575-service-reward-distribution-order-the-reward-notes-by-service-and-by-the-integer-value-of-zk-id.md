# [RFC] Service-Reward-Distribution: Order the reward notes by service and by the integer value of zk_id

**Motivation and proposal:** [PR #575](https://github.com/logos-co/logos-lips/pull/575)

## Change log

| **Revision** | **Description** | **Date** |
| --- | --- | --- |
| v1 | Initial RFC | 2026-12-01 |
| v2 | The notes of the services are appended in ascending order of their `ServiceType` discriminant, with its node task; the open question on the order across services removed; revision 1.6.0 in place of 1.5.1; the test uses `zk_id`s whose integer and byte orders differ, and the task saying no implementation is required removed | 2026-12-01 |
| v3 | Retitled "Order the reward notes by service and by the integer value of zk_id", the document renamed to match; the PR Motivation gives the reason for the order of the services | 2026-12-01 |
| v4 | The order of the notes is explained in the bullet on identical execution; the paragraph on the nonce keeps the definition of the output number | 2026-12-16 |

## Reviewer Orientation

Single-document change: read the [Service Reward Distribution](#affected-specifications) section of the Service Reward Distribution Protocol; focus on the [comparison of `zk_id`s](#1-the-output-number-follows-the-integer-order-of-zk_id) (integer value of the field element, smallest first), then on the [order of the services](#2-the-services-are-taken-in-servicetype-order), which the consistency requirement states with the order within a service.

# Discussion

## The comparison is on integers

A `zk_id` is a field element, encoded as 32 little-endian bytes ([Mantle Transaction Encoding](../bedrock-mantle-encoding.md)). The reward notes compare the integer values of the field elements, smallest first. The order is a property of the keys, so it is the same whatever encoding a node stores them in. It is also the comparison the other specifications already use on field elements: the Proof of Quota orders the `zk_id` leaves of its Merkle tree of core nodes from the smallest to the biggest as natural numbers ([Constraints](../proof-of-quota.md#constraints)), and every `<` between field elements in the Proof of Leadership compares their canonical integer representatives ([Zero-knowledge Proof Statement](../cryptarchia-proof-of-leadership.md#zero-knowledge-proof-statement)).

The cost falls on an implementation that keeps the keys as bytes: it decodes each `zk_id` to its integer, or compares the encodings from the last byte to the first, before sorting. A plain byte-by-byte sort of the little-endian encodings gives a different order and a different ledger.

## The order is total

The `zk_id`s of the declarations of one service are unique ([Identifier Uniqueness](../bedrock-service-declaration-protocol.md#identifier-uniqueness)), so no two rewarded `zk_id`s take the same position and every node derives the same output numbers.

## The node already uses this order

`distribute_rewards` in `ledger/src/mantle/sdp/rewards/mod.rs` drops the zero rewards, sorts the rest with `sort_by_key` on the `zk_id`, and takes each note's index in that list as its output number, which it passes to `derive_note_nonce`. The `zk_id` type, `PublicKey` in `kms/keys/src/keys/zk/public.rs`, derives `Ord` over its inner `Fr`, and arkworks (`ark-ff` 0.5) orders `Fr` by its canonical integer (`into_bigint`, most significant limb first). The order within a service is the node's order.

## Services in ServiceType order

The notes of the services are appended in ascending order of their `ServiceType` discriminant, the one-byte value the `op_id` hashes ([Service Types](../bedrock-service-declaration-protocol.md#service-types)). Each service pays its notes under its own `op_id`, `hash(ServiceType || epoch_number)`, so the notes of two services never share a nonce; the order across services fixes their positions in the commitment MMR of the ledger note set. Every implementation holds the discriminant, so the rule needs no extra state and gives the same order on every node. The Service Declaration Protocol defines one service, Blend, and states that the number of services may grow, so the rule is set before a second service pays rewards in the same block.

The node collects the reward notes in the iteration order of its map of services (`try_apply_header` in `ledger/src/mantle/sdp/mod.rs`, over an `rpds::HashTrieMapSync` keyed by `ServiceType`). With one service this matches the rule. With several, the order would be a hash order, the same on every node only because the workspace builds `rpds` without its `std` feature, so the map hashes with `SipHasher` under fixed zero keys; enabling `std` anywhere in the dependency graph makes the hasher `RandomState`, and the order would then change from one process to the next. Another implementation could reproduce that order only by copying the rpds trie traversal and Rust's `SipHasher` over the derived `Hash` of `ServiceType`. The cost of the rule is a node change: collecting the reward notes iterates the services in `ServiceType` order. The change is therefore a minor bump.

# Details

## 1. The output number follows the integer order of zk_id

In [Service Reward Distribution](../bedrock-service-reward-distribution.md#service-reward-distribution), the sentence defining the output number names the comparison:

```diff
-The output number is the position of the `zk_id` among the rewarded `zk_id`s, sorted in ascending order.
+The output number is the position of the `zk_id` among the rewarded `zk_id`s, ordered by `zk_id`,
+smallest first, compared by the integer value of its field element.
```

## 2. The services are taken in ServiceType order

The requirement that every node executes the distribution identically orders the services, then the notes of a service by their output numbers, and says why both orders are the same on every node:

```diff
-  - Be executed identically by every node processing the first block of epoch N+2. This happens by inserting notes in the ledger in ascending order of `zk_id`.
+  - Be executed identically by every node processing the first block of epoch N+2. This happens by appending the notes by service, in ascending order of the `ServiceType` discriminant, and within a service in the order of their output numbers. Both orders depend on the keys alone, so every node appends the notes alike, however it stores its services or encodes the `zk_id`s.
```

The Service Reward Distribution Protocol revision is 1.6.0.

# Implementation

- [ ] In `try_apply_header` (`ledger/src/mantle/sdp/mod.rs`), collect the reward notes of the services in ascending `ServiceType` order, by sorting the service keys or by holding the services in an ordered map such as the `RedBlackTreeMapSync` already used for declarations.
- [ ] Add a test to `ledger/src/mantle/sdp/rewards/mod.rs` that rewards the `zk_id`s `1` and `256`, whose integer order and little-endian byte order differ, and checks that `distribute_rewards` gives `1` output number `0` and `256` output number `1` (the node already sorts by the integer value of `zk_id`; the test pins it).
- [ ] Verify the implementation matches this specification.

# Affected Specifications

| Specification | Status | Note |
| --- | --- | --- |
| [Service Reward Distribution Protocol](../bedrock-service-reward-distribution.md) | Modified | Revision 1.6.0 |
