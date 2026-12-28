# [RFC] Cryptography: Specify the Poseidon2 instance and its two modes

**Motivation and proposal:** [PR #583](https://github.com/logos-co/logos-lips/pull/583)

## Change log

| **Revision** | **Description** | **Date** |
| --- | --- | --- |
| v1 | Initial RFC | 2026-12-02 |
| v2 | Scope reduced to the S-box, the linear layers, the two modes, the bytes to field conversion, the proof size and the test values. The width and capacity and the X25519 conversion are left to [PR #587](https://github.com/logos-co/logos-lips/pull/587). Reviewer suggestions applied to the compression mode and the conversion paragraph | 2026-12-03 |

## Reviewer Orientation

Read the PR's Motivation first. No behavior changes: each item states what the circuits and the node already compute.

| # | Priority | Document / Change | What to look for |
| --- | --- | --- | --- |
| 1 | High | **Start here**: [Common Cryptographic Components](../common-cryptographic-components.md#poseidon2-zk-friendly-hash-function), the compression mode | one permutation of `(a, b, 0)`, first element out, checked against the Annex values |
| 2 | High | Same section, the parameters | S-box, the two matrices, the round order |
| 3 | Medium | Same section, the bytes to field conversion | reduction modulo `p` for DSTs and digests, a value below `p` for an encoded field element |

# Discussion

## The text follows the circuits

The parameters are read from the Poseidon2 circuit of logos-blockchain-circuits (`hash_bn/poseidon2_perm.circom`, `poseidon2_sponge.circom`): a permutation of 3 elements, `PoseidonSponge(3, 2, n, 1)` for the hash mode, that is capacity 2 and rate 1, and `Compression` as one permutation of `(a, b, 0)`. The node's hasher (`zk/poseidon2/src/hasher.rs`) has the same state of 3 elements. The twelve values of the Annex are reproduced with these parameters.

The round constants keep their existing description. This change does not restate how they are generated; the Annex values fix them in practice.

## Two cases of bytes to field

The former sentence allowed 32 bytes below `p` only, while Mantle converts DSTs of 3 to 15 bytes and reduces 32-byte digests modulo `p`. The rule now covers both, and keeps the strict form for a field element encoded in a transaction or a message, where a second encoding of the same element must not be accepted.

# Details

## 1. Poseidon2 parameters

```diff
+- The S-box is x^5.
+- 4 external rounds, then the 56 internal rounds, then 4 external rounds.
+- External layer M_E = circ(2, 1, 1), internal layer M_I = M_E with 3 in the last diagonal entry,
+  and M_E applied once before the first round.
```

## 2. The hash mode and the compression mode

The hash mode starts from `(0, 0, 0)`, adds each element of the padded input to the first element of the state and applies the permutation, and outputs the first element of the final state.

The compression mode applies the permutation once to `(a, b, 0)` and outputs the first element, with no padding and no feed-forward. It replaces the sentence that described it as `zkhash(a,b)`.

## 3. Bytes to field conversion

A byte string of at most 32 bytes is read as a little-endian integer and reduced modulo `p`. The 32 bytes of a field element encoded in a transaction or a message must encode a number below `p`.

## Chores

- Groth16 proof size: 128 bytes with compressed points over BN254, 256 uncompressed. The former 192 is the compressed size over BLS12-381.
- Two Annex outputs are padded to 32 bytes: hash mode `[0,1,0,1]` and compression mode `[1,0]`.
- Revision History row 1.4.2, shared with RFC-587.

# Implementation

- [ ]  Add the Annex values as test vectors of the node's Poseidon2 hasher, for both modes, if not already covered
- [ ]  Verify the implementation matches this specification

# Affected Specifications

| Specification | Status | Note |
| --- | --- | --- |
| [Common Cryptographic Components](../common-cryptographic-components.md) | Modified | Revision 1.4.2 |
