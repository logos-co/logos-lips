# [RFC] Blend: List the checks of an active message

**Motivation and proposal:** [PR #565](https://github.com/logos-co/logos-lips/pull/565)

## Change log

| **Revision** | **Description** | **Date** |
| --- | --- | --- |
| v1 | Initial RFC | 2026-12-01 |
| v2 | Split the rationale of check 1 into two sentences, gave check 1 in full in Details, and added a task confirming the ledger tests cover each check | 2026-12-01 |

## Reviewer Orientation

Single-document change. Read the PR's Motivation first, then [the checks](#1-the-checks-of-an-active-message) in the [Blend Protocol](#affected-specifications). Check that each of the seven checks points at the definition it applies, and that a failing check makes the `SDP_ACTIVE` Operation invalid.

# Discussion

## The ledger verifies the activity proof at inclusion

Checks 4 to 6 make the activity proof of every accepted message true. A message that attests no service is therefore never stored: it does not set the `active` field of its declaration, so a provider cannot stay in the [Active Set](../bedrock-service-declaration-protocol.md#active-set) without serving, and the [Reward Calculation](../blend-protocol.md#reward-calculation) counts every stored proof. The reference node verifies the proofs and the threshold when it applies the Operation, in `TargetEpochState::verify_proof` (`ledger/src/mantle/sdp/rewards/blend/target_epoch.rs`), which calls `ActivityProof::verify_and_build` (`blend/message/src/reward/activity.rs`) and then evaluates the token against the epoch randomness. Any error fails the Operation (`apply_active_msg` in `ledger/src/mantle/sdp/mod.rs`).

## The ledger accepts messages only for an epoch it holds

Check 1 rejects every message attesting an epoch `e` that the chain holds no block of, or whose `SDP(e)` is below the [Minimal Network Size](../blend-protocol.md#minimal-network-size). The ledger fixes `SDP(e)` and the public inputs of the proofs of quota of epoch `e` when it moves from a block of epoch `e` to one of epoch `e+1`, so it has nothing to verify against when no block of epoch `e` exists. Below the minimal network size, no reward is calculated for the epoch, and the Blend network does not run. The node applies both in `CurrentEpochTracker::finalize` (`ledger/src/mantle/sdp/rewards/blend/current_epoch.rs`), which leaves the rewards without a target epoch, and `Rewards::update_active` (`ledger/src/mantle/sdp/rewards/blend/mod.rs`) then rejects every message.

The cost is that no Blend declaration refreshes its `active` field for such an epoch. The Blend `inactivity_period` of 2 tolerates no missed report ([Default Service Parameters](../bedrock-service-declaration-protocol.md#blend-network)), so every Blend declaration that misses this report leaves the active set together.

> **TODO (author):** Should a Blend network that falls below the Minimal Network Size, or an epoch with no block, cost every Blend declaration its place in the active set, or should a message attesting such an epoch still refresh `active` without a reward?

## A second message is detected per `provider_id`

The `nonce` of a declaration orders its messages but does not tell their attested epochs apart, so two messages for one epoch both pass the [SDP_ACTIVE](../bedrock-service-declaration-protocol.md#sdp_active) checks. The Blend logic keeps, for the attested epoch, the `provider_id` of every accepted message, and check 7 reads it. The node keeps the same set in `TargetEpochTracker` (`ledger/src/mantle/sdp/rewards/blend/target_epoch.rs`), keyed by the `provider_id` of the declaration the message names, with the Hamming distance of the token beside it, and clears it once the reward of the epoch is calculated. The `provider_id` is unique among the declarations of a service ([Identifier Uniqueness](../bedrock-service-declaration-protocol.md#identifier-uniqueness)), and the [Rewarding Distribution Logic](../blend-protocol.md#rewarding-distribution-logic) ties a node to a single `provider_id`.

## Order of the checks

A message is accepted only when all checks hold, so their order does not change which blocks are valid. The list follows the order in which the node runs them: the checks on the epoch and the provider come first, so the node verifies proofs only for a message that passes them.

## Compatibility

The reference node applies all seven checks, and its tests cover each of them (`ledger/src/mantle/sdp/rewards/blend/mod.rs`), so its behavior does not change. Bedrock has no deployed network, so the change needs no migration.

# Details

## 1. The checks of an active message

The [Active Message](../blend-protocol.md#active-message) section of the Blend Protocol lists the checks under which the ledger accepts an active message included in a block of epoch `e+1`. The list takes the place of the two sentences that stated checks 2 and 7:

```diff
-The active message for epoch $`e`$ must be included in a block of epoch $`e+1`$; otherwise, it must be rejected.
-
 The node $`l`$ selects the activity proof ...
 # ...
-The ledger must only accept a single active message per node per attested epoch. Any duplicate must be rejected.
+The ledger accepts an active message included in a block of epoch $`e+1`$ only when all of the following checks hold. A message failing any of them is rejected, which makes its `SDP_ACTIVE` Operation invalid ([SDP_ACTIVE](bedrock-service-declaration-protocol.md#sdp_active)).
+
+1. The chain holds a block of epoch $`e`$, and $`N = |\mathcal N|`$, with $`\mathcal N = \text{SDP}(e)`$ ([Notation](#notation)), is at least the [Minimal Network Size](#minimal-network-size). The proofs of epoch $`e`$ are verified against the ledger state of that epoch, which exists only when the chain holds a block of epoch $`e`$. Below the minimal network size, no reward is calculated for the epoch ([Reward Calculation](#reward-calculation)).
+2. `epoch_number` is $`e`$: the active message for epoch $`e`$ is included in a block of epoch $`e+1`$.
+3. The `provider_id` of the declaration named by `declaration_id` identifies a node $`l \in \mathcal N`$.
+4. `proof_of_quota` is a true [Proof of Quota](#proof-of-quota) $`\pi^{K^{n}_l}_{Q}`$ assuming epoch $`e`$, with `signing_key` as $`K^{n}_l`$.
+5. `proof_of_selection` is a true [Proof of Selection](#proof-of-selection) $`\pi^{K^{n}_l,l}_{S}`$ assuming epoch $`e`$, for the PoQ nullifier of `proof_of_quota`.
+6. The Hamming distance between the blending token $`t`$ these fields form and the next epoch randomness $`R_{e+1}`$ is at most the [Activity Threshold](#activity-threshold) $`{\mathcal A}_{\epsilon}`$, as defined in [Activity Proof](#activity-proof).
+7. The ledger has accepted no other active message for epoch $`e`$ with the same `provider_id`.
+
+Checks 4 to 6 make the activity proof $`\pi_{A}^{l,t,e}`$ of the message true, so a message that attests no service neither sets the `active` field of its declaration ([Active](bedrock-service-declaration-protocol.md#active)) nor enters the reward. For epoch $`e`$, the ledger keeps the `provider_id` of every accepted active message, which check 7 reads, and the Hamming distance of its blending token, which the [Reward Calculation](#reward-calculation) reads.
```

- Check 1 carries two sentences of rationale, given in [Discussion](#the-ledger-accepts-messages-only-for-an-epoch-it-holds).
- Each check refers to an existing definition; the change adds no identifier, parameter or encoding.
- The Blend Protocol revision is 1.8.3, a patch: the reference node already applies every check.

# Implementation

- [ ] No implementation change: the node applies the seven checks in `Rewards::update_active`, `TargetEpochState::verify_proof` and `TargetEpochTracker::insert` (`ledger/src/mantle/sdp/rewards/blend/`), and `ActivityProof::verify_and_build` (`blend/message/src/reward/activity.rs`).
- [ ] Confirm the ledger tests cover each check: `test_blend_network_too_small`, `test_blend_multi_epoch_jump`, `test_blend_invalid_epoch`, `test_blend_active_message_from_unknown_provider`, `test_blend_invalid_proofs`, `test_blend_proof_distance_larger_than_activity_threshold`, `test_blend_duplicate_active_messages` (`ledger/src/mantle/sdp/rewards/blend/mod.rs`).
- [ ] Verify the implementation matches this specification.

# Affected Specifications

| Specification | Status | Note |
| --- | --- | --- |
| [Blend Protocol](../blend-protocol.md) | Modified | Revision 1.8.3 |
