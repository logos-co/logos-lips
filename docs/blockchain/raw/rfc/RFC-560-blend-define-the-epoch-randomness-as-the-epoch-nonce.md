# [RFC] Blend: Define the epoch randomness as the epoch nonce

**Motivation and proposal:** [PR #560](https://github.com/logos-co/logos-lips/pull/560)

## Change log

| **Revision** | **Description** | **Date** |
| --- | --- | --- |
| v1 | Initial RFC | 2026-12-01 |
| v2 | Stated the early-knowledge window as the cost of the epoch nonce and narrowed the author question to where to state it, removed the Compatibility section, and replaced the no-implementation task with a test task and a verification task | 2026-12-01 |
| v3 | Removed the author question on where to state the early-knowledge window | 2026-12-01 |

## Reviewer Orientation

Single-document change. Read the PR's Motivation first, then [the definition of the epoch randomness](#1-the-epoch-randomness-is-the-epoch-nonce) in the [Blend Protocol](#affected-specifications). Check that `R_{e+1}` is the epoch nonce of epoch `e+1` and that its 32-byte encoding matches what the node hashes.

# Discussion

## The epoch nonce as the epoch randomness

The epoch nonce `η` is the one value of Cryptarchia that every node derives from its chain once per epoch and that the leadership lottery requires to be unpredictable. The rewarding protocol reuses it and needs no randomness protocol of its own. The node does the same: `services/blend/src/core/mod.rs` builds the reward `EpochInfo` of each epoch from its `pol_epoch_nonce`, and at the epoch change `blend/message/src/reward/mod.rs` hands the nonce of the new epoch to the collector of the old epoch as `next_epoch_randomness`. On the ledger side, `ledger/src/mantle/sdp/rewards/blend/current_epoch.rs` and `target_epoch.rs` check the activity proofs of epoch `e`, which arrive during epoch `e+1`, against the nonce of the current epoch, that is `η^{e+1}`.

## Encoding

`R_{e+1}` is an `F_p` element. It enters `H` as 32 bytes, the little-endian field-element encoding of [Common Cryptographic Components](../common-cryptographic-components.md#poseidon2-zk-friendly-hash-function) that the Active Message already uses for the proof of selection. The node wraps the nonce in `EpochRandomness` (`blend/message/src/reward/epoch.rs`) and hashes `fr_to_bytes` of it (`zk/groth16/src/lib.rs`), the same 32 bytes, with Blake2b at the `ε`-bit output length (`blend/message/src/reward/token.rs`).

## When the value is fixed

`η^{e+1}` is the nonce after the last block before the Lottery Constants Finalization phase of epoch `e`, at slot `PERIOD`, that is slot `6⌊k/f⌋` of a `10⌊k/f⌋`-slot epoch at the reference `epoch_config` of `(3, 3, 4)` ([Epoch State Pseudocode](../cryptarchia-protocol.md#epoch-state-pseudocode); `nonce_snapshot` in `ledger/src/config.rs`). That phase lasts `4⌊k/f⌋` slots, more than the `3⌊k/f⌋`-slot finality period, so the value is final by the end of epoch `e`. The Active Message section states this: the message is built after the epoch, once its tokens are collected and the randomness is final.

The cost is an early-knowledge window. From slot `PERIOD` of epoch `e`, the last `4⌊k/f⌋` slots or 40% of the epoch at the reference `epoch_config`, a core node can evaluate the tokens it holds against `H(R_{e+1})`. A node that already holds a token within the activity threshold keeps its base reward if it stops processing, so for the rest of the epoch its incentive to process is the premium reward alone.

# Details

## 1. The epoch randomness is the epoch nonce

[Epoch Randomness](../blend-protocol.md#epoch-randomness) names the value:

- The epoch randomness `R_e` of an epoch `e` is the [epoch nonce](../cryptarchia-protocol.md#epoch-nonce) `η^e` of that epoch, an `F_p` element.
- The activity proofs of epoch `e` are tested against `R_{e+1}`, fixed during epoch `e` by the last block before its Lottery Constants Finalization phase, and final by the end of epoch `e`.
- Wherever it is hashed, `R_{e+1}` is encoded as 32 bytes using the little-endian field-element encoding.

The `Where:` list under the Hamming distance test of [Activity Proof](../blend-protocol.md#activity-proof) gains `R_{e+1}`, linked to that section and hashed in its 32-byte encoding.

## 2. When the active message is built

In [Active Message](../blend-protocol.md#active-message):

```diff
-The active message is constructed after the current epoch, when the next epoch randomness is known.
+The active message is constructed after the current epoch, once its blending tokens are collected and the next epoch randomness, fixed during the epoch, is final (see [Epoch Randomness](#epoch-randomness)).
```

The Blend Protocol revision is 1.9.4.

# Implementation

- [ ] Add a test that pins the Blend reward randomness of epoch `e` to the epoch nonce of epoch `e+1` and hashes its 32-byte little-endian encoding (`blend/message/src/reward/token.rs`, `ledger/src/mantle/sdp/rewards/blend`).
- [ ] Verify the implementation matches this specification.

# Affected Specifications

| Specification | Status | Note |
| --- | --- | --- |
| [Blend Protocol](../blend-protocol.md) | Modified | Revision 1.9.4 |
