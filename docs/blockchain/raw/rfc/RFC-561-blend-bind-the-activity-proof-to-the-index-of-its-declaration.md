# [RFC] Blend: Bind the activity proof to the index of its declaration

**Motivation and proposal:** [PR #561](https://github.com/logos-co/logos-lips/pull/561)

## Change log

| **Revision** | **Description** | **Date** |
| --- | --- | --- |
| v1 | Initial RFC | 2026-12-01 |

## Reviewer Orientation

Single-document change: read the [Activity Proof](../blend-protocol.md#activity-proof) section of the Blend Protocol; focus on which index the proof of selection is verified against, and on the declaration absent from the list. See [Details](#details).

# Discussion

## The index of the declaration the active message names

The proof of selection proves an index: `m = CSPRNG(H_N(rho)) mod N`, with `rho` the selection randomness that also derives the nullifier of the proof of quota. Verifying it means comparing that index with an expected one, and the activity proof takes the expected index from the active message that carries it. The active message names its declaration through `declaration_id`, and the `provider_id` of that declaration signs the transaction ([Active](../bedrock-service-declaration-protocol.md#active)). The index is the position of that declaration in the SDP list of core nodes of the attested epoch `e`, the same list whose length `N` the proof of selection reduces by, and whose keys the proof of quota is proven against.

This index is what makes a blending token evidence of processing. The sender of a message chooses `rho` for every layer it builds, so it holds a valid proof of quota and proof of selection for each layer, whatever node the layer is addressed to. The node a layer selects learns `rho` only by decapsulating it ([Processing](../blend-protocol.md#processing)). A token that names the submitting declaration was therefore either processed by that node or addressed to it by its own sender, which the proof of selection restricts to the layers whose `rho` happens to select it. Any other token, including one already published by another node, fails.

## A declaration absent from the list

A declaration that is not in the SDP list of core nodes of epoch `e` has no index, so its activity proof is false. It provided no Blend service in epoch `e`: no proof of selection of that epoch could point to it.

## Agreement with the node

The node already verifies the proof of selection against this index. `TargetEpochState::verify_proof` (`ledger/src/mantle/sdp/rewards/blend/target_epoch.rs`) looks up the `provider_id` of the declaration that the active message names in the providers of the target epoch, rejects an unknown one (`Error::UnknownProvider`), and passes its index and the number of providers to `ActivityProof::verify_and_build` (`blend/message/src/reward/activity.rs`). That function verifies the proof of quota with the signing key, then the proof of selection with `expected_node_index` set to the index, `total_membership_size` set to `N` and the key nullifier of the proof of quota (`blend/proofs/src/selection/mod.rs`): the index must be below `N`, equal the index `rho` selects, and `rho` must derive the key nullifier. The providers and their indices are built in `CurrentEpochTracker::providers_and_zk_root` (`ledger/src/mantle/sdp/rewards/blend/current_epoch.rs`) from the Blend declarations of the target epoch. The change is a specification-only clarification, a patch bump of the Blend Protocol.

## Compatibility

No field, encoding or parameter changes. An implementation that verified the proof of selection without this index accepts active messages that the node rejects; it must add the check. Bedrock has no deployed network, so the change needs no migration.

# Details

The [Activity Proof](../blend-protocol.md#activity-proof) condition on the proof of selection names the index it is verified against:

```diff
 - A node $`l`$ has a blending token $`t \in \mathcal{T}^{l,s}`$ collected during epoch $`e`$, and that:
   - Proof of Quota $`\pi^{K^{n}_l}_{Q} \in t`$ is true assuming epoch $`e`$.
-  - Proof of Selection $`\pi^{K^{n}_l,l}_{S} \in t`$ is true assuming epoch $`e`$.
+  - Proof of Selection $`\pi^{K^{n}_l,l}_{S} \in t`$ is true assuming epoch $`e`$, with $`m_l`$ the index of the
+    node $`l`$ in the SDP list of core nodes of epoch $`e`$ and $`N`$ the length of that list. The node $`l`$ is the
+    node of the declaration that the `declaration_id` of the Active Message carrying the proof names; a declaration
+    absent from that list has no index, and its activity proof is false. The sender of a message chooses the
+    selection randomness $`\rho`$ of every layer it builds, so it holds a valid proof of quota and proof of
+    selection for each of them; the index ties the token to the one node the selection points to, the node that
+    processed the message.
   - $`K^{n}_l`$, a public key from the set $`\mathbf K^n_h`$, that is used to verify the above proofs.
```

The order of the SDP list of core nodes is defined where the list is ([Proof of Selection](../blend-protocol.md#proof-of-selection)); this change uses the list as it stands.

# Implementation

- [ ] No implementation required (specification-only change): the node already verifies the proof of selection of an activity proof against the index of the declaration of its active message, in `ledger/src/mantle/sdp/rewards/blend/target_epoch.rs`
- [ ] Verify the implementation matches this specification

# Affected Specifications

| Specification | Status | Note |
| --- | --- | --- |
| [Blend Protocol](../blend-protocol.md) | Modified | 1.8.3: the index the proof of selection of an activity proof is verified against |
