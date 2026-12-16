# [RFC] SDP: Bound the Blend declarations by the Proof of Quota tree

**Motivation and proposal:** [PR #606](https://github.com/logos-co/logos-lips/pull/606)

## Change log

| **Revision** | **Description** | **Date** |
| --- | --- | --- |
| v1 | Initial RFC | 2026-12-16 |

## Reviewer Orientation

Read the PR's Motivation first. `SDP_DECLARE` gains one validity condition: its service holds fewer than `MAX_DECLARATIONS[service]` declarations, $`2^{20}`$ for the Blend Network. That is the number of leaves of the Merkle tree of core nodes, in which the Proof of Quota proves a `zk_id`. Every stored declaration counts until it is removed, inactive and withdrawn ones included. The node checks the same condition in logos-blockchain#4477.

| # | Priority | Document / Change | What to look for |
| --- | --- | --- | --- |
| 1 | Critical | **Start here**: [Service Declaration Protocol](../bedrock-service-declaration-protocol.md#maximum-declarations), [details](#1-maximum-declarations) | `MAX_DECLARATIONS`, $`2^{20}`$ for `BN`; which declarations count |
| 2 | Critical | [Service Declaration Protocol](../bedrock-service-declaration-protocol.md#sdp_declare), [details](#2-declaration-validity) | the new condition of Declare and step 2 of the `SDP_DECLARE` validation |
| 3 | Low | [Proof of Quota](../proof-of-quota.md#constraints), [details](#3-proof-of-quota) | the tree of core nodes points to the bound |

# Discussion

## Source of the change

The Proof of Quota proves the `zk_id` of a core node in the Merkle tree of core nodes, whose depth of 20 the circuit fixes: `core_path` has 20 entries ([Proof of Quota](../proof-of-quota.md#constraints)). The tree holds at most $`2^{20}`$ `zk_id`s. Until this RFC, the Blend declarations grew with the stake their declarers locked, each with a minimum stake and identifiers unbound in the service, and could outnumber the leaves.

With more core nodes than leaves, the `zk_id`s of an epoch overflow the tree and its core nodes lose their Proof of Quota, a case the specifications leave open. The node builds the tree when an epoch starts, in the ledger for the Blend rewards and in the Blend service for the membership of the epoch, and panics on an overflow. Every node would stop at the same epoch boundary.

[logos-blockchain#4477](https://github.com/logos-blockchain/logos-blockchain/pull/4477) rejects a Blend declaration once the service holds $`2^{20}`$ declarations. This RFC specifies the same rule.

## Why every stored declaration counts

The bound counts every `DeclarationInfo` of the service:

- An accepted active message makes an inactive declaration active again ([Active](../bedrock-service-declaration-protocol.md#active)), so a declaration can rejoin the active set at any epoch before its `withdraw_at`.
- The active set of an epoch is derived from a snapshot of the registry ([Snapshots](../bedrock-service-declaration-protocol.md#snapshots)). A bound that holds after every block holds in every snapshot, and an active set is a subset of the declarations of its snapshot.
- A withdrawn declaration counts until it is removed at `withdraw_at + 1`, one epoch after it stops serving. Counting it keeps the check a comparison with the size of the service's map, as in the node.

## A constant of the circuit

`MAX_DECLARATIONS` follows the depth of the tree, a constant of the Proof of Quota circuit. A circuit with another depth changes both.

## A full registry

Once the Blend Network holds $`2^{20}`$ declarations, a new one is rejected until one is removed, which takes a withdrawal ([SDP Epoch Finalization](../bedrock-service-declaration-protocol.md#sdp-epoch-finalization)). An inactive declaration keeps its place until it is withdrawn, so the places stay taken for as long as their declarers keep their stake locked. Filling the registry locks $`2^{20}`$ minimum stakes. Reclaiming the places of inactive declarations would take a removal rule of its own, left to a later RFC.

## Compatibility

The rule rejects only a declaration into a service that already holds $`2^{20}`$ declarations. Every Bedrock chain holds far fewer, so every past block stays valid and the rule takes effect with the release that carries it. A node that predates the rule accepts a block that declares past the bound, and could then stop at a later epoch boundary, as described above.

## Node status

At logos-blockchain#4477 (`b0027ef`):

- `ServiceType::max_declarations` (`core/src/sdp/mod.rs`) gives `TOTAL_MERKLE_LEAVES` for the Blend Network, `1 << CORE_MERKLE_TREE_HEIGHT` (`blend/crypto/src/merkle.rs`), the $`2^{20}`$ leaves of the tree of core nodes.
- The `SDP_DECLARE` validation (`core/src/mantle/ops/sdp/declare.rs`) rejects a declaration with `RegistryFull` when its service holds `max_declarations` declarations or more. It checks this after the identifiers, as step 2 here does.
- The test `verify_rejects_a_declaration_into_a_full_registry` accepts a declaration while the service holds $`2^{20} - 1`$ declarations, and rejects it once the service holds $`2^{20}`$.
- The ledger (`CurrentEpochTracker::providers_and_zk_root`, `ledger/src/mantle/sdp/rewards/blend/current_epoch.rs`) and the Blend service (`membership_info_from_epoch_state`, `services/blend/src/membership/service.rs`) still panic on a tree overflow, and their `expect` messages now name the invariant this rule keeps.

# Details

## 1. Maximum declarations

A new section of the Service Declaration Protocol, [Maximum Declarations](../bedrock-service-declaration-protocol.md#maximum-declarations), follows Service Parameters:

```python
MAX_DECLARATIONS: dict[ServiceType, int] = {
    ServiceType.BN: 2**20,
}
```

- `BN` takes $`2^{20}`$, the number of leaves of the tree of core nodes of the Proof of Quota.
- Every `DeclarationInfo` of the service counts until it is removed, whatever its `active` and `withdraw_at`.
- [Common SDP Structures](../bedrock-service-declaration-protocol.md#common-sdp-structures) defines the same `MAX_DECLARATIONS`.

## 2. Declaration validity

[Declare](../bedrock-service-declaration-protocol.md#declare) gains a condition:

```diff
 - The `zk_id` and the `provider_id` are each unbound in the `service_type` of the message ([Identifier Uniqueness](#identifier-uniqueness)).
+- The `service_type` of the message holds fewer than `MAX_DECLARATIONS[service_type]` declarations ([Maximum Declarations](#maximum-declarations)).
```

The [`SDP_DECLARE`](../bedrock-service-declaration-protocol.md#sdp_declare) validation checks it as its step 2, and its steps 2 to 4 become 3 to 5:

````diff
+  2. Ensure the service holds fewer than its maximum number of declarations
+     ([Maximum Declarations](#maximum-declarations)).
+      ```python
+      assert len(declarations[declaration.service_type]) < MAX_DECLARATIONS[declaration.service_type]
+      ```
````

## 3. Proof of Quota

Step 2 of the [Constraints](../proof-of-quota.md#constraints) of the Proof of Quota:

```diff
-This structure supports up to 1M validators.
+This structure holds up to $`2^{20}`$ `zk_id`s, the most Blend declarations the SDP holds ([Maximum Declarations](bedrock-service-declaration-protocol.md#maximum-declarations)).
```

## Chores

- Revision-history rows added to every edited specification.

# Implementation

- [ ] `ServiceType::max_declarations` (`core/src/sdp/mod.rs`) and the `RegistryFull` check of the `SDP_DECLARE` validation (`core/src/mantle/ops/sdp/declare.rs`), in logos-blockchain#4477.
- [ ] Verify the implementation matches this specification.

# Affected Specifications

| Specification | Status | Note |
| --- | --- | --- |
| [Service Declaration Protocol](../bedrock-service-declaration-protocol.md) | Modified | Revision 1.13.0: `MAX_DECLARATIONS`, $`2^{20}`$ for the Blend Network, checked by `SDP_DECLARE` |
| [Proof of Quota](../proof-of-quota.md) | Modified | Revision 1.5.1: the tree of core nodes points to the bound |
