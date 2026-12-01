# [RFC] Blend: Hash only the PoQ nullifier in the activity lottery

**Motivation and proposal:** [PR #564](https://github.com/logos-co/logos-lips/pull/564)

## Change log

| **Revision** | **Description** | **Date** |
| --- | --- | --- |
| v1 | Initial RFC | 2026-12-01 |

## Reviewer Orientation

Single-document change: read the [Activity Proof](../blend-protocol.md#activity-proof) of the Blend Protocol, the definition of $`H()`$ under the Hamming distance condition. Focus on [what the digest of a token takes](#1-the-digest-of-a-token-is-the-digest-of-its-poq-nullifier) (Critical: it decides which activity proofs are true, and so the reward notes the ledger creates) and on [the exact hash and comparison](#2-the-hash-its-encoding-and-the-comparison).

# Discussion

## What the digest takes

The digest of a blending token is the digest of its PoQ nullifier, and of nothing else in the token. Two parts of the token can vary while the quota it proves stays the same:

- The Groth16 proof of quota. Anyone holding a valid proof can re-randomize it into other valid proofs of the same statement, without the witness. A digest over the proof bytes would give one token as many digests as its holder cares to compute.
- The signing key. The signing key is a public input of the proof of quota, and the PoQ nullifier does not depend on it: the node test `same_key_nullifier_for_different_public_keys` in `blend/proofs/src/quota/tests.rs` proves one quota for two keys and gets one nullifier. The node that generated a token, which is the node itself for a core key whose proof of selection points at its own index, can prove the same quota again for a fresh key, so a digest over the key could be ground at the cost of one Groth16 proof per try.

The PoQ nullifier is `zkhash(b"KEY_NULLIFIER_V1", selection_randomness)`, and the selection randomness is fixed by the secret, the index and the period nonce of the quota ([Constraints](../proof-of-quota.md#constraints)). It also determines the proof of selection: the selection randomness must hash to the nullifier for the proof of selection to hold. The nullifier thus identifies the token, as it does for the relays that deduplicate messages by it, so distinct tokens give the hash distinct inputs. With the nullifier alone, the claim of the [Activity Proof](../blend-protocol.md#activity-proof) that a node "does not control the process of generating blending tokens" holds for every token a node received.

## What bounds the tokens a node presents

The digest fixes the lottery value of each token, so a node can improve its distance only by presenting another token, and each token spends a quota:

- A core token uses one of the $`Q_C`$ quota indices of a core node. Their nullifiers derive from its `core_sk` and the epoch nonce of the epoch, so they are fixed at the start of the epoch.
- A leader token uses one of the $`Q_L`$ indices of a slot won by a note eligible when the stake distribution was frozen, so its nullifiers are fixed before the epoch ends.
- A proof of work token needs a puzzle solution below the Blend difficulty of the epoch, and each solution gives $`Q_W`$ nullifiers. The activity proof checks no trace of the token on the network, so a node can mine solutions for epoch $`e`$ after the epoch ends, once $`R_{e+1}`$ is known, and present the nullifier whose proof of selection points at its own index and whose digest is closest. About one nullifier in $`N`$ selects a given node, so each try costs about $`N / Q_W`$ solutions.

> **TODO (author):** Decide whether the Blend difficulty prices this post-epoch mining of proof of work tokens enough, or whether the activity proof should exclude proof of work tokens or tokens minted after the epoch. This RFC fixes the digest of a given token and leaves this bound as it is.

## The hash and the comparison

The hash, the encoding and the comparison are the ones the node implements in `blend/message/src/reward/token.rs` and `blend/message/src/reward/epoch.rs`:

- `H` is BLAKE2b with the digest length set to $`\epsilon / 8`$ bytes (`Blake2bVar::new(token_count_byte_len)`). BLAKE2b puts the digest length in its parameter block, so this is a different function from BLAKE2b-512 truncated to $`\epsilon / 8`$ bytes, and the spec names the digest length for that reason.
- Its input is the 32-byte little-endian encoding of a field element: `fr_to_bytes` for the epoch randomness (`EpochRandomness::as_bytes`), and the same encoding for the nullifier, which is also how the nullifier is serialized in the `ProofOfQuota`.
- $`\Delta_{\mathcal H}`$ is `HammingDistance::new`: the number of bits set in the bytewise XOR of the two digests. The count needs no bit order, since bit $`i`$ of a byte is compared only with bit $`i`$ of the byte at the same position.

`H` carries no domain-separation tag, as in the node. A tag separates one use of a hash from another, and the lottery needs no such separation: its digests serve only as uniform samples of $`\epsilon`$ bits, compared with each other under the same function, and a node gains only by choosing an input. Both inputs are out of its choice: the nullifier is checked by the ledger through the proof of quota and the proof of selection, and $`R_{e+1}`$ is set by consensus.

## Compatibility

The node hashes the bincode serialization of the whole token, so the lottery value of every token changes. Activity proofs are evaluated by the ledger when it counts $`B`$ and $`P`$ ([Reward Calculation](../blend-protocol.md#reward-calculation)), and the counts set the reward notes created in the first block of epoch $`e+2`$, so nodes on the two rules disagree on those notes and fork. The node must change before any network relies on the activity reward. The `SDP_ACTIVE` metadata keeps its 229-byte layout: the token carries the signing key and both proofs, which the ledger verifies, and the digest reads the nullifier alone.

# Details

## 1. The digest of a token is the digest of its PoQ nullifier

In the [Activity Proof](../blend-protocol.md#activity-proof), the condition $`\Delta_{\mathcal H}(H(t)_{\epsilon},H(R_{e+1})_{\epsilon}) \leq {\mathcal A}_{\epsilon}`$ keeps its form, and $`H(t)`$ is defined as the hash of the PoQ nullifier of the proof of quota in $`t`$, the `key_nullifier` of its [serialization](../proof-of-quota.md#proof-serialization). The definition carries its reason: the proof of quota can be re-randomized and re-signed, while the nullifier is fixed by the quota and determines the proof of selection, so each token has one digest.

## 2. The hash, its encoding and the comparison

```diff
-  - $`H()`$ is a hash function (the implementation of the hash function is `blake2b` returning $`\epsilon`$ bits).
+  - $`H()`$ is BLAKE2b with a digest length of $`\epsilon / 8`$ bytes, unkeyed, without salt or personalization,
+    over the 32-byte little-endian field-element encoding of its argument.
+    $`H(t)`$ hashes the PoQ nullifier of the proof of quota $`\pi^{K^{n}_l}_{Q} \in t`$, and $`H(R_{e+1})`$ hashes $`R_{e+1}`$.
+    $`H(\cdot)_{\epsilon}`$ is the whole $`\epsilon`$-bit digest, and $`\Delta_{\mathcal H}`$ counts the bits set
+    in the bytewise XOR of the two digests.
+    ... (the reason the nullifier is the input, see section 1)
```

The width $`\epsilon`$, rounded up to whole bytes, and the [Activity Threshold](../blend-protocol.md#activity-threshold) keep their definitions.

# Implementation

- [ ] In `blend/message/src/reward/token.rs`, make `BlendingToken::hamming_distance` hash `fr_to_bytes(&self.proof_of_quota.key_nullifier())` in place of `self.to_bytes()`.
- [ ] Update the expected value of `test_blending_token_hamming_distance`, and add one test that two tokens with the same key nullifier and different proof bytes and signing keys have the same distance.
- [ ] Verify the implementation matches this specification.

# Affected Specifications

| Specification | Status | Note |
| --- | --- | --- |
| [Blend Protocol](../blend-protocol.md) | Modified | Revision 1.9.0 |
