# [RFC] Blend: Hash only the selection randomness in the activity lottery

**Motivation and proposal:** [PR #564](https://github.com/logos-co/logos-lips/pull/564)

## Change log

| **Revision** | **Description** | **Date** |
| --- | --- | --- |
| v1 | Initial RFC | 2026-12-01 |
| v2 | The digest hashes the selection randomness, which relays never see, in place of the PoQ nullifier; the proof of work cost is stated for the base reward, from the fixing of $`R_{e+1}`$ inside epoch $`e`$; the two claims of the Blend Protocol that the node cannot bias the lottery are scoped; Compatibility removed; Details quotes the spec text in one item; the encoding of $`R_{e+1}`$ is left to the Epoch Randomness | 2026-12-01 |
| v3 | The Discussion names both other hashes of $`\rho`$, the PoQ nullifier and the selection hash, each with its own tag | 2026-12-01 |

## Reviewer Orientation

Single-document change: read the [Activity Proof](../blend-protocol.md#activity-proof) of the Blend Protocol, the definition of $`H()`$ under the Hamming distance condition, then the paragraph after it and the premium bullet of the [Motivations](../blend-protocol.md#motivations). Focus on [the digest input](#1-the-digest-of-a-token-is-the-digest-of-its-selection-randomness) (Critical: it decides which activity proofs are true, and so the reward notes the ledger creates).

# Discussion

## What the digest takes

The digest of a blending token is the digest of its selection randomness $`\rho`$, the value the proof of selection carries, and of nothing else in the token. Two parts of the token can vary while the quota it proves stays the same:

- The Groth16 proof of quota. Anyone holding a valid proof can re-randomize it into other valid proofs of the same statement, without the witness. A digest over the proof bytes would give one token as many digests as its holder cares to compute.
- The signing key. The signing key is a public input of the proof of quota, and neither $`\rho`$ nor the PoQ nullifier depends on it: the node test `same_key_nullifier_for_different_public_keys` in `blend/proofs/src/quota/tests.rs` proves one quota for two keys and gets one nullifier. The node that generated a token, which is the node itself for a core key whose proof of selection points at its own index, can prove the same quota again for a fresh key, so a digest over the key could be ground at the cost of one Groth16 proof per try.

$`\rho`$ is `zkhash(b"SELECTION_RANDOMNESS_V1", sk, index, period_nonce)`, fixed by the secret, the index and the period nonce of the quota ([Constraints](../proof-of-quota.md#constraints)). It determines the PoQ nullifier, `zkhash(b"KEY_NULLIFIER_V1", ρ)`, which the proof of selection checks, and the selected index. It identifies the token as the nullifier does, so distinct tokens give the hash distinct inputs.

$`\rho`$ travels only in the encrypted private header of a message, while the nullifier sits in its public header and every relay caches it. $`R_{e+1}`$ is fixed at the start of the Lottery Constants Finalization phase of epoch $`e`$ ([Epoch Schedule](../cryptarchia-protocol.md#epoch-schedule)), so from then on a digest over the nullifier would let any relay rank the messages it forwards, and a relay holding every link to a node could drop the few messages whose token would win that node the premium, too few for connection monitoring to notice. With $`\rho`$, only the sender and the recipient can compute the digest until the active message publishes it. The sender can withhold a winning message, as the Activity Proof states; no third party can.

The choice costs nothing on the ledger: $`\rho`$ is the `proof_of_selection` field of the [Active Message](../blend-protocol.md#active-message), a 32-byte little-endian field element, and the ledger reads it to verify the proof of selection. The node holds it in `ProofOfSelection`, whose byte form is `fr_to_bytes(selection_randomness)` (`blend/proofs/src/selection/mod.rs`).

## The hash and the comparison

The hash and the comparison are the ones the node implements in `blend/message/src/reward/token.rs` and `blend/message/src/reward/epoch.rs`:

- `H` is BLAKE2b with the digest length set to $`\epsilon / 8`$ bytes (`Blake2bVar::new(token_count_byte_len)`). BLAKE2b puts the digest length in its parameter block, so this is a different function from BLAKE2b-512 truncated to $`\epsilon / 8`$ bytes, and the spec names the digest length for that reason.
- $`\Delta_{\mathcal H}`$ is `HammingDistance::new`: the number of bits set in the bytewise XOR of the two digests. The count needs no bit order, since bit $`i`$ of a byte is compared only with bit $`i`$ of the byte at the same position.
- `H(R_{e+1})` hashes the bytes `EpochRandomness::as_bytes` gives. The spec takes the value and encoding of $`R_{e+1}`$ from the [Epoch Randomness](../blend-protocol.md#epoch-randomness), where PR #560 defines it as the epoch nonce of epoch $`e+1`$, an $`\mathbb{F}_p`$ element; the two PRs should merge so that encoding has one home.

`H` carries no domain-separation tag, as in the node. The lottery needs no separation of its own: its digests serve only as uniform samples of $`\epsilon`$ bits, compared with each other under the same function. The other hashes of $`\rho`$, the PoQ nullifier under `KEY_NULLIFIER_V1` and the selection hash $`H_{\mathbf N}`$ of the [Proof of Selection](../blend-protocol.md#proof-of-selection), each carry their own tag, so the lottery digest of a token is independent of its nullifier and of the index it selects. A node cannot choose the input of the digest of a given token: $`\rho`$ is fixed by the quota and checked by the ledger through the proof of selection, and $`R_{e+1}`$ is set by consensus.

## What bounds the tokens a node presents

The digest fixes the lottery value of each token, so a node can improve its distance only by presenting another token, and each token spends a quota:

- A core token uses one of the $`Q_C`$ quota indices of a core node. Their $`\rho`$ derive from its `core_sk` and the epoch nonce of epoch $`e`$, so they are fixed at the start of the epoch, before $`R_{e+1}`$.
- A leader token uses one of the $`Q_L`$ indices of a slot won by a note eligible when the stake distribution was frozen, so its $`\rho`$ are fixed at the start of the epoch, before $`R_{e+1}`$.
- A proof of work token needs a puzzle solution below the Blend difficulty of epoch $`e`$, and each solution gives $`Q_W = \beta_{max} = 3`$ tokens. The activity proof checks no trace of the token on the network, so a node can mine solutions from the start of the Lottery Constants Finalization phase of epoch $`e`$, once $`R_{e+1}`$ is fixed, until its active message is included in epoch $`e+1`$, and keep a token whose proof of selection points at its own index and whose digest passes.

The exposure is the base reward. About one token in $`N`$ selects a given node, so each candidate costs about $`N / Q_W`$ solutions, and its $`\epsilon`$-bit digest is uniform. At $`\epsilon = 24`$ and $`{\mathcal A}_{\epsilon} = 10`$ ($`N = 1000`$), a candidate passes the activity threshold with probability $`\sum_{k \le 10} \binom{24}{k} / 2^{24} \approx 0.27`$, so a node with no activity buys the base reward for about $`N / (Q_W \cdot 0.27) \approx 1{,}200`$ solutions, fewer than the $`Q_C = 1944`$ messages of an honest node's core quota. The premium needs a distance below the minimum of about $`2^{21}`$ honest tokens, on the order of $`2^{\epsilon} \cdot N / Q_W`$ solutions. Neither cost can be lowered from the ledger: the branch of a proof of quota is a private witness, so the ledger cannot tell a proof of work token from another, and a proof of quota binds the epoch nonce and the Blend difficulty but no time, so the ledger cannot tell when a token was minted. Either exclusion needs a change of the proof of quota circuit or of the protocol. The Activity Proof states this cost where it says what a node that knows the randomness can do.

> **TODO (author):** Decide whether the Blend difficulty prices the base reward high enough at about 1,200 solutions per epoch at $`N = 1000`$, or whether a circuit or protocol change should bind activity tokens to the network, for example by excluding proof of work tokens from the activity proof.

# Details

## 1. The digest of a token is the digest of its selection randomness

In the [Activity Proof](../blend-protocol.md#activity-proof), the definition of $`H()`$ reads:

```diff
-  - $`H()`$ is a hash function (the implementation of the hash function is `blake2b` returning $`\epsilon`$ bits).
+  - $`H()`$ is BLAKE2b with a digest length of $`\epsilon / 8`$ bytes, unkeyed, without salt or personalization. $`H(t)`$ hashes the secret selection randomness $`\rho`$ of the [proof of selection](#proof-of-selection) $`\pi^{K^{n}_l,l}_{S} \in t`$, in the 32-byte little-endian [field-element encoding](common-cryptographic-components.md#poseidon2-zk-friendly-hash-function) of the `proof_of_selection` field of the [Active Message](#active-message), and $`H(R_{e+1})`$ hashes the [Epoch Randomness](#epoch-randomness) $`R_{e+1}`$. $`H(\cdot)_{\epsilon}`$ is the whole $`\epsilon`$-bit digest, and $`\Delta_{\mathcal H}`$ counts the bits set in the bytewise XOR of the two digests. The selection randomness is the part of the token its holder cannot vary: anyone holding a valid Groth16 proof of quota can re-randomize it into other valid proofs of the same statement, and the node that generated the proof can prove the same quota for another signing key, while $`\rho`$ is fixed by the secret, the index and the period nonce of the quota ([Constraints](proof-of-quota.md#constraints)) and determines the PoQ nullifier. Each blending token thus has a single digest. $`\rho`$ travels only in the encrypted private header, so until the active message only the sender and the recipient of a message can compute the digest of its token, and a relay cannot single out the messages whose token would win.
```

The `SDP_ACTIVE` metadata keeps its 229-byte layout.

## 2. What a node that knows the randomness can do

The paragraph after the Hamming distance condition states what a node can and cannot do with $`R_{e+1}`$:

```diff
-The Hamming distance verification prevents nodes from the grinding or pre-computation attacks due to the unpredictability of the randomness of the next epoch. Even if a node knows the value of the randomness in advance, it will not increase its chance for getting a reward as the node does not control the process of generating blending tokens. However, a dishonest node could use that knowledge to refrain from sending a message with a token that has a potential (probabilistic, not deterministic) of granting a premium reward for the recipient blend node.
+The Hamming distance verification prevents nodes from the grinding or pre-computation attacks due to the unpredictability of the randomness of the next epoch. Even if a node knows the value of the randomness in advance, it cannot change the digest of a token it holds, which the quota of the token fixes; it can only present another token, and every token spends a quota. A node that mines proof of work tokens for the epoch once the randomness is fixed pays a puzzle solution below the Blend difficulty for every $`Q_W`$ of them. However, a dishonest node could use that knowledge to refrain from sending a message with a token that has a potential (probabilistic, not deterministic) of granting a premium reward for the recipient blend node.
```

The premium bullet of the [Motivations](../blend-protocol.md#motivations) reads:

```diff
-  - The distinction between the base and premium reward is necessary to reward nodes for the work they perform and to continue to motivate them. The base reward provides a level of fairness, meaning every node should receive it if they were active enough. However, a lazy node might stop providing service after collecting just enough tokens to get the reward, which might be less than what an honest node collects. Therefore, the premium reward continues to motivate the lazy node to work more and collect more tokens. The premium reward is paid on a randomized competition basis, which cannot be biased by the node.
+  - The distinction between the base and premium reward is necessary to reward nodes for the work they perform and to continue to motivate them. The base reward provides a level of fairness, meaning every node should receive it if they were active enough. However, a lazy node might stop providing service after collecting just enough tokens to get the reward, which might be less than what an honest node collects. Therefore, the premium reward continues to motivate the lazy node to work more and collect more tokens. The premium reward is paid on a randomized competition basis, in which each blending token has a single lottery value, so a node raises its chances only by presenting more tokens.
```

# Implementation

- [ ] In `blend/message/src/reward/token.rs`, make `BlendingToken::hamming_distance` hash the 32 bytes of the selection randomness, `<[u8; PROOF_OF_SELECTION_SIZE]>::from(self.proof_of_selection.as_ref())` (`fr_to_bytes(selection_randomness)`), in place of `self.to_bytes()`.
- [ ] Update the expected value of `test_blending_token_hamming_distance`, and add one test that two tokens with the same selection randomness and different proof of quota bytes and signing keys have the same distance.
- [ ] Verify the implementation matches this specification.

# Affected Specifications

| Specification | Status | Note |
| --- | --- | --- |
| [Blend Protocol](../blend-protocol.md) | Modified | Revision 1.9.0 |
