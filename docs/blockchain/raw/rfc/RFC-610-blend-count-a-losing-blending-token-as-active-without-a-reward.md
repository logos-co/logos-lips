# [RFC] Blend: Count a losing blending token as active, without a reward

**Motivation and proposal:** [PR #610](https://github.com/logos-co/logos-lips/pull/610)

## Change log

| **Revision** | **Description** | **Date** |
| --- | --- | --- |
| v1 | Initial RFC | 2026-12-18 |
| v2 | Master merged: the rows become Blend Protocol 1.14.0 and Bedrock Eras 1.8.0. | 2026-12-24 |

## Reviewer Orientation

Read the PR's Motivation first.

| # | Priority | Document / Change | What to look for |
| --- | --- | --- | --- |
| 1 | Critical | **Start here** — [Blend Protocol](#affected-specifications): [the active message](#1-a-node-sends-its-closest-token-and-the-ledger-accepts-it-whatever-its-distance) | a node sends its closest token for every epoch in which it has one; the distance check is gone; an accepted message sets `active` whatever the distance |
| 2 | High | [Blend Protocol](#affected-specifications): [the reward](#2-only-a-true-activity-proof-earns-a-reward) | `B` and `P` count true activity proofs only, and only a true proof is paid |
| 3 | Medium | [Bedrock Eras](#affected-specifications): [the era of the reward](#3-the-reward-is-calculated-under-the-era-of-the-epoch-it-is-for) | the reward is calculated under the era of the epoch the message is for |
| 4 | Low | [Chores](#chores) | skim |

# Discussion

## The reward does not change

Before this change the ledger accepted only true activity proofs. After it, the ledger also accepts false ones but keeps a Hamming distance only for a true one, and the [Reward Calculation](../blend-protocol.md#reward-calculation) counts only the true ones in `B` and `P`. For the same set of true proofs, `R`, the base reward and the premium reward are therefore those of today.

## A node with no token

A node with no blending token of epoch `e` sends no active message for it ([Active Message](../blend-protocol.md#active-message)). It misses the report, as it does today.

## Every node registers a token

Every node with a token now registers one per epoch, where today only a node with a token within the activity threshold does. A blending token holds the proof of quota of a message the node processed ([Processing](../blend-protocol.md#processing)). An observer who saw that message learns one hop of its path, one epoch later. No analysis in the specifications models this, before or after the change.

The cost is accepted.

## The era of the reward

Bedrock Eras named the era of an active message only for verifying it. The Reward Calculation reads `minimum_network_size`, a parameter of the era. Eras now names the same era for calculating the reward.

## Compatibility

The reference node sends a token only when it is within the activity threshold (`compute_activity_proof`, `blend/message/src/reward/mod.rs`). Its ledger rejects a token beyond it (`HammingDistanceTooLarge`, `TargetEpochState::verify_proof`, `ledger/src/mantle/sdp/rewards/blend/target_epoch.rs`). It needs the changes listed in [Implementation](#implementation). Bedrock has no deployed network, so the change needs no migration.

# Details

## 1. A node sends its closest token, and the ledger accepts it whatever its distance

In the [Active Message](../blend-protocol.md#active-message) section of the Blend Protocol, a node sends its closest token for every epoch in which it has one, and check 6 of the ledger, the distance test, is removed. The ledger keeps a token's distance only when it is within the activity threshold:

```diff
-A node $`l`$ for every epoch must construct an active message, which must follow ...
+For every epoch $`e`$ for which it has a blending token of epoch $`e`$, a node $`l`$ must construct and send an active message, which must follow ...
 # ...
-The node $`l`$ selects the activity proof to include in the active message such that the Hamming distance between the proof and the new randomness is minimal.
-
-$$
-\pi_{A}^{l,t,e} = \min_{\Delta_{\mathcal H}}(\mathrm{true}(\pi_{A}^{i,t,e}))
-$$
+The node $`l`$ includes in the active message its blending token of epoch $`e`$ with the smallest Hamming distance to the next epoch randomness, whether or not that distance is within $`{\mathcal A}_{\epsilon}`$.
 # ...
-6. The Hamming distance between the blending token $`t`$ these fields form and the next epoch randomness $`R_{e+1}`$ is at most the [Activity Threshold](#activity-threshold) $`{\mathcal A}_{\epsilon}`$, as defined in [Activity Proof](#activity-proof).
-7. The ledger has accepted no other active message for epoch $`e`$ with the same `provider_id`.
+6. The ledger has accepted no other active message for epoch $`e`$ with the same `provider_id`.

-Checks 4 to 6 make the activity proof $`\pi_{A}^{l,t,e}`$ of the message true, so a message that attests no service neither sets the `active` field of its declaration ([Active](bedrock-service-declaration-protocol.md#active)) nor enters the reward. For epoch $`e`$, the ledger keeps the `provider_id` of every accepted active message, which check 7 reads, and the Hamming distance of its blending token, which the [Reward Calculation](#reward-calculation) reads.
+An accepted message sets the `active` field of its declaration ([Active](bedrock-service-declaration-protocol.md#active)), whatever the Hamming distance of its blending token. For epoch $`e`$, the ledger keeps the `provider_id` of every accepted active message, which check 6 reads. It keeps the Hamming distance of the blending token only when that distance is within the [Activity Threshold](#activity-threshold) $`{\mathcal A}_{\epsilon}`$ of epoch $`e`$. The [Reward Calculation](#reward-calculation) counts each kept distance as a true activity proof.
```

- The Blend Protocol revision is 1.14.0, a minor revision: a validity rule changes.

## 2. Only a true activity proof earns a reward

[Rewarding](../blend-protocol.md#rewarding), [Mechanics](../blend-protocol.md#mechanics) and [Reward Calculation](../blend-protocol.md#reward-calculation) now name the true activity proof where they named an active or correct message:

```diff
-4. Every node that submitted a token receives a **premium** reward if the token is in the set of the most similar tokens (as defined below) to the next epoch randomness.
+4. Every node that receives a base reward receives a **premium** reward if its token is in the set of the most similar tokens (as defined below) to the next epoch randomness.
 # ...
-Every active core node receives a reward. ...
+Every core node whose activity proof is true receives a reward. ...
 # ...
-    1. The number of correct active messages is calculated.
-    2. The number of correct and winning messages is calculated, where a winning message is defined by a lottery mechanism.
-    3. Every node that sends a correct active message receives a base reward.
-    4. Every node that sends a correct and winning message receives a premium reward.
+    1. The number of active messages with a true activity proof is calculated.
+    2. The number of these messages that are winning is calculated, where a winning message is defined by a lottery mechanism.
+    3. Every node that sends an active message with a true activity proof receives a base reward.
+    4. Every node that sends such a message that is winning receives a premium reward.
 # ...
-    This value is used for calculating the base reward paid for all active nodes.
+    This value is used for calculating the base reward paid for all nodes with a true activity proof.
 # ...
-3. Count the number of true activity proofs registered on the ledger with the smallest Hamming distance—that is, calculate the number of nodes with the minimal distance among all submitted active messages:
+3. Count the number of true activity proofs registered on the ledger with the smallest Hamming distance—that is, calculate the number of nodes with the minimal distance among the true activity proofs:
 # ...
-    This value is used for calculating the premium reward, which is paid for all active nodes that have their activity proofs closest to the epoch randomness.
+    This value is used for calculating the premium reward, which is paid for all nodes that have the true activity proofs closest to the next epoch randomness.
```

- The formulas for `B`, `P` and `R` do not change.

## 3. The reward is calculated under the era of the epoch it is for

In [Chain Data](../bedrock-eras.md#chain-data), [Era of Chain Data](../bedrock-eras.md#era-of-chain-data) and [Era Migration](../bedrock-eras.md#era-migration) of Bedrock Eras, the era of the epoch an active message is for also governs the calculation of its reward:

```diff
-- an active message, when verifying it: the era of the epoch it is for;
+- an active message, when verifying it and when calculating its reward: the era of the epoch it is for;
 # ...
-... an active message, which is verified as [Era Migration](#era-migration) specifies, ...
+... an active message, which is verified and whose reward is calculated as [Era Migration](#era-migration) specifies, ...
 # ...
-A node verifies an active message ([Active Message](blend-protocol.md#active-message)) under the rules of the era of the epoch it is for, whatever the era of the block that carries it. ...
+A node verifies an active message ([Active Message](blend-protocol.md#active-message)), and calculates its reward ([Reward Calculation](blend-protocol.md#reward-calculation)), under the rules of the era of the epoch it is for, whatever the era of the block that carries it or distributes its reward. ...
```

- The Bedrock Eras revision is 1.8.0, a minor revision.

# Chores

- [Activity Threshold](../blend-protocol.md#activity-threshold): the sentence on `θ = 1` says "exclude from the rewards" in place of "eliminate".

# Implementation

- [ ] Send the token with the smallest Hamming distance to the next epoch randomness, whatever its distance, and send nothing without a token (`compute_activity_proof`, `blend/message/src/reward/mod.rs`).
- [ ] Accept an active message whose Proof of Quota and Proof of Selection are true, whatever the distance, and let it set the declaration's `active` field. Remove `HammingDistanceTooLarge` (`TargetEpochState::verify_proof`, `ledger/src/mantle/sdp/rewards/blend/target_epoch.rs`; `core/src/sdp/mod.rs`).
- [ ] Count only true proofs in `B` and in the premium set. Keep a false proof only for the duplicate check (`TargetEpochTracker`, same file).
- [ ] Calculate the reward under the rules of the era of the epoch the message is for.
- [ ] Tests:
  - a node whose tokens all exceed the threshold sends a message, and a node with no token sends none;
  - a message beyond the threshold is accepted and sets `active`;
  - a proof beyond the threshold, beside a true one, counts towards neither `B` nor `P`;
  - the reward uses the era of its epoch.
- [ ] Verify the implementation matches this specification.

# Affected Specifications

| Specification | Status | Note |
| --- | --- | --- |
| [Blend Protocol](../blend-protocol.md) | Modified | 1.14.0 |
| [Bedrock Eras](../bedrock-eras.md) | Modified | 1.8.0 |
