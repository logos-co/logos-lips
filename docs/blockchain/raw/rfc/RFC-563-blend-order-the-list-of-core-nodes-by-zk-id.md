# [RFC] Blend: Order the list of core nodes by zk_id

**Motivation and proposal:** [PR #563](https://github.com/logos-co/logos-lips/pull/563)

## Change log

| **Revision** | **Description** | **Date** |
| --- | --- | --- |
| v1 | Initial RFC | 2026-12-01 |

## Reviewer Orientation

Read the PR's Motivation first.

| # | Priority | Document / Change | What to look for |
| --- | --- | --- | --- |
| 1 | Critical | **Start here**: [Blend Protocol](#affected-specifications), [the list of core nodes](#1-the-list-of-core-nodes) | the order (`zk_id`, integer value of the field element, ascending), the index range `0` to `N-1`, and that it matches the leaf order of the Proof of Quota tree |
| 2 | High | [Blend Protocol](#affected-specifications), [Proof of Selection and Processing](#2-the-proof-of-selection-and-the-processing-check-use-the-list) | the index `m_i` points to the list, and a message is checked against the list of the epoch it was generated in |
| 3 | Medium | [Message Encapsulation](#affected-specifications), [node collection](#3-message-encapsulation-indexes-its-nodes-in-the-same-order) | `Nodes` is a list in the order of the list of core nodes |

# Discussion

## One order for routing, the Proof of Quota and the ledger

The Proof of Quota already orders the `zk_id`s of the core nodes from the smallest to the biggest, seen as natural numbers below `p`, to build its Merkle tree ([Constraints](../proof-of-quota.md#constraints)). The list of core nodes takes the same order, so a node's index on the list is the index of its `zk_id` leaf in that tree. Every party that needs the index (the sender building a path, the recipient checking its Proof of Selection, the ledger checking an activity proof) already builds this tree from the same SDP snapshot, so the order costs no extra state and leaves a single ordering rule in the Blend specifications.

The order is total. The `zk_id`s of the declarations of one service are unique ([Identifier Uniqueness](../bedrock-service-declaration-protocol.md#identifier-uniqueness)), so no two nodes take the same position.

## The comparison is on integers

A `zk_id` is a field element, encoded as 32 little-endian bytes ([Mantle Transaction Encoding](../bedrock-mantle-encoding.md)). The list compares the integer values of the field elements, the comparison the Proof of Quota tree uses. The specification names it because the order of the encoded bytes differs from the integer order.

## The node already uses this order

The node builds the list exactly this way, for both uses:

- Message routing: `services/blend/src/membership/service.rs` (`membership_info_from_epoch_state`) collects the Blend declarations of the epoch state, sorts them with `sort_nodes_and_build_merkle_tree` keyed by `zk_id`, and passes them in that order to `Membership::new` (`blend/membership/src/lib.rs`), whose `node_indices` are the indices the Proof of Selection is generated and checked against.
- Rewards: `ledger/src/mantle/sdp/rewards/blend/current_epoch.rs` (`providers_and_zk_root`) sorts the Blend declarations of the target epoch with the same function and records each provider's position as the index passed to the activity-proof check in `target_epoch.rs`.
- `sort_nodes_and_build_merkle_tree` (`blend/crypto/src/merkle.rs`) sorts by the `Fr` value of the `zk_id`, and arkworks orders `Fr` by its canonical integer (`into_bigint`).

During the Transition Period the node decapsulates past-epoch messages with the processor of the old epoch, which holds the old epoch's membership; the Processing check names the list of the epoch the message was generated in accordingly. This matches the [Transition Period](../blend-protocol.md#transition-period) rule that proofs are verified against the public inputs of their own epoch.

## Compatibility

The node's behavior does not change, so both specifications take a patch bump. Bedrock has no deployed network, so the change needs no migration.

# Details

## 1. The list of core nodes

The [Notation](../blend-protocol.md#notation) of the Blend Protocol defines the list after `N`:

```diff
 - N = |𝒩| denote a number of core nodes providing the Blend service;
+- the list of core nodes denotes the nodes of 𝒩 ordered by their zk_id from the
+  smallest to the biggest, each zk_id compared as the integer value of its field
+  element, and indexed from 0 to N-1. This is the order of the leaves of the
+  Merkle tree of core nodes in the Proof of Quota, so the index of a node on the
+  list is the index of its zk_id leaf. Senders, recipients and the ledger read the
+  same zk_ids from the SDP and derive the same index for each node, and the zk_ids
+  of a service are unique, so no two nodes share an index;
```

## 2. The Proof of Selection and the Processing check use the list

- [Proof of Selection](../blend-protocol.md#proof-of-selection): `m_i` is the index of the node on the list of core nodes, in the description of the public output and in the condition `m_i = CSPRNG(H_N(rho))_8 mod N`.
- [Processing](../blend-protocol.md#processing-2), step 2.1: a valid Proof of Selection points to the index of the node `l` on the list of core nodes of the epoch the message was generated in.
- The Blend Protocol revision is 1.8.3.

## 3. Message Encapsulation indexes its nodes in the same order

In the [Notation](../message-encapsulation.md#notation) of Message Encapsulation, `𝒩 = SDP(e)` is indexed in the order of the list of core nodes, and its type is a list:

```diff
-  Nodes = set[Ed25519PublicKey]  # set of signing public keys
+  Nodes = list[Ed25519PublicKey]  # signing public keys, in the order of the list of core nodes
```

The `select_nodes` pseudocode, which reads `nodes[index]`, then indexes that list. The Message Encapsulation revision is 1.3.1.

# Implementation

- [ ] No implementation required (specification-only change): the node already orders the Blend membership and the reward providers by the integer value of `zk_id`.
- [ ] Add a test that builds the membership from declarations whose `zk_id` byte order and integer order differ, and checks that `Membership::get_node_at` and the ledger's provider index agree with the ascending integer order.
- [ ] Verify the implementation matches this specification.

# Affected Specifications

| Specification | Status | Note |
| --- | --- | --- |
| [Blend Protocol](../blend-protocol.md) | Modified | Revision 1.8.3 |
| [Message Encapsulation](../message-encapsulation.md) | Modified | Revision 1.3.1 |
