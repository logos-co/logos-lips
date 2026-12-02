# [RFC] Cryptography: Specify the Poseidon2 instance and its two modes

**Motivation and proposal:** [PR #583](https://github.com/logos-co/logos-lips/pull/583)

## Change log

| **Revision** | **Description** | **Date** |
| --- | --- | --- |
| v1 | Initial RFC | 2026-12-02 |

## Reviewer Orientation

Read the PR's Motivation first. No behavior changes: each item states what the circuits and the node already compute.

| # | Priority | Document / Change | What to look for |
| --- | --- | --- | --- |
| 1 | High | **Start here** — [Common Cryptographic Components](../common-cryptographic-components.md#poseidon2-zk-friendly-hash-function), the compression mode | one permutation of `(a, b, 0)`, first element out, checked against the Annex values |
| 2 | High | Same section, the parameters | width 3, capacity 2, S-box, the two matrices, the round order |
| 3 | Medium | Same section, the bytes to field conversion | reduction modulo `p` for DSTs and digests, a value below `p` for a field element on the wire |
| 4 | Low | [Key Types and Generation](../key-types-and-generation.md#non-ephemeral-encryption-key) | the two conversion rules against `ed25519-dalek` |

# Discussion

## The text follows the circuits

The parameters are read from the Poseidon2 circuit of logos-blockchain-circuits (`hash_bn/poseidon2_perm.circom`, `poseidon2_sponge.circom`): a permutation of 3 elements, `PoseidonSponge(3, 2, n, 1)` for the hash mode, that is capacity 2 and rate 1, and `Compression` as one permutation of `(a, b, 0)`. The node's hasher (`zk/poseidon2/src/hasher.rs`) has the same state of 3 elements. The twelve values of the Annex are reproduced with these parameters, and with no reading of capacity 3.

The round constants keep their existing description. This change does not restate how they are generated; the Annex values fix them in practice.

## Two cases of bytes to field

The former sentence allowed 32 bytes below `p` only, while Mantle converts DSTs of 3 to 15 bytes and reduces 32-byte digests modulo `p`. The rule now covers both, and keeps the strict form for a field element carried on the wire, where a second encoding of the same element must not be accepted.

# Details

## 1. Poseidon2 parameters

```diff
-- The rate = 1.
-- The capacity = 3.
-- 8 external rounds and 56 internal rounds.
+- The state has 3 elements: the rate = 1 and the capacity = 2.
+- The S-box is x^5.
+- 4 external rounds, then the 56 internal rounds, then 4 external rounds.
+- External layer M_E = circ(2, 1, 1), internal layer M_I = M_E with 3 in the last diagonal entry,
+  and M_E applied once before the first round.
```

## 2. The hash mode and the compression mode

The hash mode starts from `(0, 0, 0)`, adds each element of the padded input to the first element of the state and applies the permutation, and outputs the first element of the final state.

The compression mode applies the permutation once to `(a, b, 0)` and outputs the first element, with no padding and no feed-forward. It replaces the sentence that described it as `zkhash(a,b)`.

## 3. Bytes to field conversion

A byte string of at most 32 bytes is read as a little-endian integer and reduced modulo `p`. This is the `FiniteField(bytes, byte_order="little", modulus=p)` of the specifications. The 32 bytes of a field element read from the wire must encode a number below `p`.

## 4. Ed25519 to X25519

[Key Types and Generation](../key-types-and-generation.md#non-ephemeral-encryption-key) states the conversion the Blend encapsulation relies on: the public key is the Montgomery coordinate `u = (1 + y) / (1 - y)`, and the private key is the first 32 bytes of the SHA-512 hash of the seed, clamped as X25519 specifies. These are `VerifyingKey::to_montgomery` and `SigningKey::to_scalar_bytes` of `ed25519-dalek` 2, which the node calls (`kms/keys/src/keys/ed25519/public.rs`, `private.rs`).

## Chores

- Groth16 proof size: 128 bytes with compressed points over BN254, 256 uncompressed. The former 192 is the compressed size over BLS12-381.
- Two Annex outputs are padded to 32 bytes: hash mode `[0,1,0,1]` and compression mode `[1,0]`.
- Key Types and Generation named the recipient's key of the shared secret "the derived X25519 key from the NEK"; the NEK is already that key.
- Revision History rows 1.4.2 and 1.1.3.

# Implementation

- [ ]  Add the Annex values as test vectors of the node's Poseidon2 hasher, for both modes, if not already covered
- [ ]  Verify the implementation matches this specification

# Affected Specifications

| Specification | Status | Note |
| --- | --- | --- |
| [Common Cryptographic Components](../common-cryptographic-components.md) | Modified | Revision 1.4.2 |
| [Key Types and Generation](../key-types-and-generation.md) | Modified | Revision 1.1.3 |
