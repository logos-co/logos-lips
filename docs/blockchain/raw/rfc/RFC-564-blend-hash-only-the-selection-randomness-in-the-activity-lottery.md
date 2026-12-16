# [RFC] Blend: Hash only the selection randomness in the activity lottery

**Motivation and proposal:** [PR #564](https://github.com/logos-co/logos-lips/pull/564)

## Change log

| **Revision** | **Description** | **Date** |
| --- | --- | --- |
| v1 | Initial RFC | 2026-12-01 |
| v2 | The digest hashes the selection randomness, which relays never see, in place of the PoQ nullifier; the proof of work cost is stated for the base reward, from the fixing of $`R_{e+1}`$ inside epoch $`e`$; the two claims of the Blend Protocol that the node cannot bias the lottery are scoped; Compatibility removed; Details quotes the spec text in one item; the encoding of $`R_{e+1}`$ is left to the Epoch Randomness | 2026-12-01 |
| v3 | The Discussion names both other hashes of $`\rho`$, the PoQ nullifier and the selection hash, each with its own tag | 2026-12-01 |
| v4 | Removed the author question on the proof of work cost; the Discussion states that cost | 2026-12-01 |
| v5 | The definition of $`H()`$ in the Activity Proof is shortened to the hash, its inputs, the distance and one sentence of reasons; the Discussion keeps the full reasoning | 2026-12-14 |
| v6 | $`H()`$ hashes the tag `BLENDING_TOKEN_EVALUATION_V1` followed by its input, as the node does; the definition of $`H()`$ leaves the encoding of $`R_{e+1}`$ to the bullet before it, and the Discussion and Implementation name the node's current functions | 2026-12-15 |
| v7 | The change is stated against the tagged hash of the Blend Protocol 1.10.0, which hashes the token in its 224-byte encoding: Details replace the bullet on that encoding and the example, the Discussion states why the two 32-byte inputs can share the tag, the Implementation updates `test_token_evaluation`, and the Blend Protocol revision is 1.11.0 | 2026-12-16 |

## Reviewer Orientation

Single-document change: read the [Activity Proof](../blend-protocol.md#activity-proof) of the Blend Protocol, the definition of $`H(t)`$ under the Hamming distance condition and the example after the definition of $`\epsilon`$, then the paragraph after it and the premium bullet of the [Motivations](../blend-protocol.md#motivations). Focus on [the digest input](#1-the-digest-of-a-token-is-the-digest-of-its-selection-randomness) (Critical: it decides which activity proofs are true, and so the reward notes the ledger creates).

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

- `H` is BLAKE2b with the digest length set to $`\epsilon / 8`$ bytes and no key, salt or personalization (`Blake2bVarCore::new_with_params(&[], &[], 0, output_size)` in `hash`), over the ASCII bytes `BLENDING_TOKEN_EVALUATION_V1` followed by its input. BLAKE2b puts the digest length in its parameter block, so this is a different function from BLAKE2b-512 truncated to $`\epsilon / 8`$ bytes, and the spec names the digest length for that reason.
- $`\Delta_{\mathcal H}`$ is `HammingDistance::new`: the number of bits set in the bytewise XOR of the two digests. The count needs no bit order, since bit $`i`$ of a byte is compared only with bit $`i`$ of the byte at the same position.
- `H(R_{e+1})` hashes the canonical encoding of `EpochRandomness` (`encode()`), the 32-byte encoding of the epoch nonce of epoch $`e+1`$ that the [Epoch Randomness](../blend-protocol.md#epoch-randomness) defines.

The tag `BLENDING_TOKEN_EVALUATION_V1` separates the lottery digests from any other BLAKE2b digest of the same bytes. The other hashes of $`\rho`$, the PoQ nullifier under `KEY_NULLIFIER_V1` and the selection hash $`H_{\mathbf N}`$ of the [Proof of Selection](../blend-protocol.md#proof-of-selection), each carry their own tag, so the lottery digest of a token is independent of its nullifier and of the index it selects. The token and the randomness share the tag and the 32-byte field-element encoding, so a token whose $`\rho`$ equals $`R_{e+1}`$ has a distance of 0; that token wins as any token with a close enough digest does, and no node can make $`\rho`$ equal a given field element. A node cannot choose the input of the digest of a given token: $`\rho`$ is fixed by the quota and checked by the ledger through the proof of selection, and $`R_{e+1}`$ is set by consensus.

## What bounds the tokens a node presents

The digest fixes the lottery value of each token, so a node can improve its distance only by presenting another token, and each token spends a quota:

- A core token uses one of the $`Q_C`$ quota indices of a core node. Their $`\rho`$ derive from its `core_sk` and the epoch nonce of epoch $`e`$, so they are fixed at the start of the epoch, before $`R_{e+1}`$.
- A leader token uses one of the $`Q_L`$ indices of a slot won by a note eligible when the stake distribution was frozen, so its $`\rho`$ are fixed at the start of the epoch, before $`R_{e+1}`$.
- A proof of work token needs a puzzle solution below the Blend difficulty of epoch $`e`$, and each solution gives $`Q_W = \beta_{max} = 3`$ tokens. The activity proof checks no trace of the token on the network, so a node can mine solutions from the start of the Lottery Constants Finalization phase of epoch $`e`$, once $`R_{e+1}`$ is fixed, until its active message is included in epoch $`e+1`$, and keep a token whose proof of selection points at its own index and whose digest passes.

The exposure is the base reward. About one token in $`N`$ selects a given node, so each candidate costs about $`N / Q_W`$ solutions, and its $`\epsilon`$-bit digest is uniform. At $`\epsilon = 24`$ and $`{\mathcal A}_{\epsilon} = 10`$ ($`N = 1000`$), a candidate passes the activity threshold with probability $`\sum_{k \le 10} \binom{24}{k} / 2^{24} \approx 0.27`$, so a node with no activity buys the base reward for about $`N / (Q_W \cdot 0.27) \approx 1{,}200`$ solutions, fewer than the $`Q_C = 1944`$ messages of an honest node's core quota. The premium needs a distance below the minimum of about $`2^{21}`$ honest tokens, on the order of $`2^{\epsilon} \cdot N / Q_W`$ solutions. Neither cost can be lowered from the ledger: the branch of a proof of quota is a private witness, so the ledger cannot tell a proof of work token from another, and a proof of quota binds the epoch nonce and the Blend difficulty but no time, so the ledger cannot tell when a token was minted. Either exclusion needs a change of the proof of quota circuit or of the protocol. The Activity Proof states this cost where it says what a node that knows the randomness can do.

# Details

## 1. The digest of a token is the digest of its selection randomness

In the [Activity Proof](../blend-protocol.md#activity-proof), the definitions under the Hamming distance condition read:

```diff
-  - $`t`$ is hashed in its 224-byte encoding: `signing_key`, `proof_of_quota` and `proof_of_selection`, concatenated in that order and encoded as the [Active Message](#active-message) encodes them.
+  - $`H(t)`$ hashes the selection randomness $`\rho`$ of the [proof of selection](#proof-of-selection) $`\pi^{K^{n}_l,l}_{S} \in t`$, as the `proof_of_selection` field of the [Active Message](#active-message) encodes it. Only $`\rho`$ is hashed because the quota fixes it ([Constraints](proof-of-quota.md#constraints)), while the proof of quota and the signing key of a token can vary. $`\rho`$ travels encrypted, so a relay cannot tell which tokens would win.
   - $`R_{e+1}`$ is the [epoch randomness](#epoch-randomness) of epoch $`e+1`$, hashed in its 32-byte encoding.
-  - $`H(x)`$ is BLAKE2b with a digest length of $`\epsilon/8`$ bytes, unkeyed, without salt or personalization, over the 28 ASCII bytes of the domain separation tag `BLENDING_TOKEN_EVALUATION_V1` followed by $`x`$.
+  - $`H(x)`$ is BLAKE2b with a digest length of $`\epsilon/8`$ bytes, unkeyed, without salt or personalization, over the 28 ASCII bytes of the domain separation tag `BLENDING_TOKEN_EVALUATION_V1` followed by $`x`$. $`\Delta_{\mathcal H}`$ counts the bits set in the XOR of the two digests.
```

The example after the definition of $`\epsilon`$ reads:

```diff
-  For example, at $`\epsilon = 16`$, the token of the `signing_key` 0x3b6a27bcceb6a42d62a3a8d02a6f0d73653215771de243a63ac048a18b59da29, the Ed25519 public key of the all-zero secret key, with a `proof_of_quota` of 160 zero bytes and a `proof_of_selection` of 32 zero bytes, hashes to 0x0d1e, and $`R_{e+1} = 0`$ hashes to 0xfe7f: their Hamming distance is 9.
+  For example, at $`\epsilon = 16`$, a token with a `proof_of_selection` of 32 zero bytes hashes to 0xfe7f, whatever its `signing_key` and `proof_of_quota`, and $`R_{e+1} = 1`$ hashes to 0x7fa0: their Hamming distance is 9.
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

- [ ] In `blend/message/src/reward/token.rs`, make `BlendingToken::hamming_distance` hash the 32 bytes of the selection randomness, `<[u8; PROOF_OF_SELECTION_SIZE]>::from(self.proof_of_selection.as_ref())` (`fr_to_bytes(selection_randomness)`), in place of `self.encode()`, keeping the `BLENDING_TOKEN_EVALUATION_V1` prefix of `hash`.
- [ ] Update the expected value of `test_blending_token_hamming_distance`, and those of `test_token_evaluation` (`blend/message/src/reward/epoch.rs`): its token of 32 zero bytes of selection randomness has a distance of 0 to the randomness `0` and of 9 to the randomness `1`, so both evaluations give an activity proof. Add one test that two tokens with the same selection randomness and different proof of quota bytes and signing keys have the same distance.
- [ ] Verify the implementation matches this specification.

# Affected Specifications

| Specification | Status | Note |
| --- | --- | --- |
| [Blend Protocol](../blend-protocol.md) | Modified | Revision 1.11.0 |
