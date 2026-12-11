# [RFC] Blend: Bind the activity proof to the index of its declaration

**Motivation and proposal:** [PR #561](https://github.com/logos-co/logos-lips/pull/561)

## Change log

| **Revision** | **Description** | **Date** |
| --- | --- | --- |
| v1 | Initial RFC | 2026-12-01 |
| v2 | The node $`l`$ is fixed by the active message once, for the whole activity proof; the index is taken in $`\mathcal N = \text{SDP}(e)`$ of the Notation, without restating $`N`$; Details quote the spec lines exactly; removed the sentence on the order of the list; added a ledger test task | 2026-12-01 |

## Reviewer Orientation

Single-document change: read the [Activity Proof](../blend-protocol.md#activity-proof) section of the Blend Protocol; focus on which node $`l`$ is, which index the proof of selection is verified against, and the node absent from $`\mathcal N`$. See [Details](#details).

# Discussion

## The index of the node whose declaration the active message names

The proof of selection proves an index: `m = CSPRNG(H_N(rho)) mod N`, with `rho` the selection randomness that also derives the nullifier of the proof of quota. Verifying it means comparing that index with an expected one, and the activity proof takes the expected index from the active message that carries it. The active message names its declaration through `declaration_id`, and the `provider_id` of that declaration signs the transaction ([Active](../bedrock-service-declaration-protocol.md#active)). The node $`l`$ is the node of that declaration, for the proof of quota, the proof of selection and the key $`K^n_l`$ alike. The index is its position in $`\mathcal N = \text{SDP}(e)`$, the core nodes of the attested epoch `e`, whose size `N` the proof of selection reduces by and whose keys the proof of quota is proven against.

This index is what makes a blending token evidence of processing. The sender of a message chooses `rho` for every layer it builds, so it holds a valid proof of quota and proof of selection for each layer, whatever node the layer is addressed to. The node a layer selects learns `rho` only by decapsulating it ([Processing](../blend-protocol.md#processing)). A token whose proof of selection points to the index of the submitting declaration was therefore built for that node: the node decapsulated it, or built the layer for itself, which the proof of selection restricts to the layers whose `rho` happens to select it. Any other token, including one already published by another node, fails.

## A node absent from the set

A node whose declaration is not in $`\mathcal N`$ for epoch `e` has no index, so its activity proof is false. It provided no Blend service in epoch `e`: no proof of selection of that epoch could point to it.

## Agreement with the node

The node already verifies the proof of selection against this index. `TargetEpochState::verify_proof` (`ledger/src/mantle/sdp/rewards/blend/target_epoch.rs`) looks up the `provider_id` of the declaration that the active message names in the providers of the target epoch, rejects an unknown one (`Error::UnknownProvider`), and passes its index and the number of providers to `ActivityProof::verify_and_build` (`blend/message/src/reward/activity.rs`). That function verifies the proof of quota with the signing key, then the proof of selection with `expected_node_index` set to the index, `total_membership_size` set to `N` and the key nullifier of the proof of quota (`blend/proofs/src/selection/mod.rs`): the index must be below `N`, equal the index `rho` selects, and `rho` must derive the key nullifier. The providers and their indices are built in `CurrentEpochTracker::providers_and_zk_root` (`ledger/src/mantle/sdp/rewards/blend/current_epoch.rs`) from the Blend declarations of the target epoch. The `provider_id` is unique per service, so keying the lookup by `provider_id` finds the same node as keying it by declaration. The change is a specification-only clarification, a patch bump of the Blend Protocol.

## Compatibility

No field, encoding or parameter changes. An implementation that verified the proof of selection without this index accepts active messages that the node rejects; it must add the check. Bedrock has no deployed network, so the change needs no migration.

# Details

The [Activity Proof](../blend-protocol.md#activity-proof) names the node $`l`$ and the index its proof of selection is verified against:

```diff
-The node activity proof ($`\pi_{A}^{l,t,e}`$) is a construction that attests in a probabilistic manner that a node $`l`$ was active during the epoch $`e`$, by presenting a blending token $`t`$.
+The node activity proof ($`\pi_{A}^{l,t,e}`$) is a construction that attests in a probabilistic manner that a node $`l`$ was active during the epoch $`e`$, by presenting a blending token $`t`$. The node $`l`$ is the node whose declaration the `declaration_id` of the [Active Message](#active-message) carrying the proof names.
 
 In other words, the activity proof is $`\text{true}`$ when:
 
 - A node $`l`$ has a [blending token](blend-protocol.md#activity-proof) $`t \in \mathcal{T}^{l,s}`$ collected during epoch $`e`$, and that:
   - [Proof of Quota](#proof-of-quota) $`\pi^{K^{n}_l}_{Q} \in t`$ is true assuming epoch $`e`$.
-  - [Proof of Selection](#proof-of-selection) $`\pi^{K^{n}_l,l}_{S} \in t`$ is true assuming epoch $`e`$.
+  - [Proof of Selection](#proof-of-selection) $`\pi^{K^{n}_l,l}_{S} \in t`$ is true assuming epoch $`e`$, with $`m_l`$ the index of the node $`l`$ in $`\mathcal N = \text{SDP}(e)`$ ([Notation](#notation)); a node absent from $`\mathcal N`$ has no index, and its activity proof is false. The sender of a message chooses the selection randomness $`\rho`$ of every layer it builds, so it holds a valid proof of quota and proof of selection for each of them; the index ties the token to the one node the selection points to, the node that processed the message.
   - $`K^{n}_l`$, a public key from the set $`\mathbf K^n_h`$, that is used to verify the above proofs.
```

# Implementation

- [ ] No implementation required (specification-only change): the node already verifies the proof of selection of an activity proof against the index of the node whose declaration its active message names, in `ledger/src/mantle/sdp/rewards/blend/target_epoch.rs`
- [ ] Add a ledger test: an active message whose proof of selection is valid for the index of another provider is rejected with `Error::InvalidProof` (`ledger/src/mantle/sdp/rewards/blend/mod.rs`)
- [ ] Verify the implementation matches this specification

# Affected Specifications

| Specification | Status | Note |
| --- | --- | --- |
| [Blend Protocol](../blend-protocol.md) | Modified | 1.9.4: the node of an activity proof and the index its proof of selection is verified against |
