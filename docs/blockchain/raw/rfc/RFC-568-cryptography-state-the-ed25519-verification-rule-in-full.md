# [RFC] Cryptography: State the Ed25519 verification rule in full

**Motivation and proposal:** [PR #568](https://github.com/logos-co/logos-lips/pull/568)

## Change log

| **Revision** | **Description** | **Date** |
| --- | --- | --- |
| v1 | Initial RFC | 2026-12-01 |
| v2 | Decoding: `x = 0` when the only square root is `0`, and accepting non-canonical encodings stated as harmless rather than deterministic (specification and Details); Discussion: the cost for implementations on other libraries, `A` decoded when the node reads the key, the small-order `R` sentence, and the decoding-time key checks completed with the Blend `signing_key` and the three cases whose outcome diverges | 2026-12-01 |

## Reviewer Orientation

Single-document change. Read the PR's Motivation first, then the [EdDSA section](../common-cryptographic-components.md#eddsa) of [Common Cryptographic Components](#affected-specifications), Point Encoding and Verification. Check that each of the three checks matches [`verify_strict`](#one-rule-verify_strict-of-ed25519-dalek-2) and that no reading of the text leaves `k`, the decoding of `A` or the comparison of `R` open.

# Discussion

## One rule: `verify_strict` of `ed25519-dalek` 2

Ed25519 implementations agree on honestly generated signatures and disagree on the rest: whether `k` is reduced modulo `ℓ`, which encodings of `A` and `R` they accept, whether they reject points of small or mixed order, and whether the equation is multiplied by the cofactor 8 (Chalkias, Garillot, Nikolaenko, [Taming the many EdDSAs](https://eprint.iacr.org/2020/1244)). A ledger signature that some nodes accept and others reject splits the chain, so the specification states one rule in full and names one function that implements it.

That function is the one the node calls. Every ledger signature goes through `UnverifiedPublicKey::verify` in `kms/keys/src/keys/ed25519/public.rs`, which calls `VerifyingKey::verify_strict`; `PublicKey::verify` delegates to it. The call sites are `CHANNEL_INSCRIBE` (`core/src/mantle/ops/channel/inscribe.rs`), `CHANNEL_CONFIG` (`core/src/mantle/ops/channel/config.rs`), `SDP_DECLARE` (`DeclarationMessage::preverify` in `core/src/sdp/mod.rs`), `SDP_ACTIVE` (`core/src/mantle/ops/sdp/active.rs`) and `SDP_WITHDRAW` (`core/src/mantle/ops/sdp/withdraw.rs`). `Cargo.lock` pins `ed25519-dalek` 2.2.0 on `curve25519-dalek` 4.1.3, and the feature set the workspace builds (`alloc`, `fast`, `rand_core`, `serde`, `std`, `zeroize`) leaves out `legacy_compatibility`, which would relax the check on `S`. The specification names that feature so the reference cannot be read with it on.

Each check of the specification is one step of `verify_strict` in `ed25519-dalek` 2.2.0 (`src/verifying.rs`, `src/signature.rs`):

| Check | `verify_strict` |
| --- | --- |
| `S < ℓ` | `InternalSignature::try_from` takes `S` through `Scalar::from_canonical_bytes`, which fails for `S ≥ ℓ` |
| `A` and `R` decode, neither of small order | `A` is decoded by `VerifyingKey::from_bytes` when the node reads the key (`UnverifiedPublicKey` in `kms/keys/src/keys/ed25519/public.rs`), so a key that is no point never reaches `verify_strict`; `verify_strict` decompresses `R` with `signature.R.decompress()`; `is_small_order` (`[8]P` is the identity) rejects `A` or `R` |
| `k` | `Scalar::from_hash` over `R ‖ A ‖ M`, that is `from_bytes_mod_order_wide`: the 64-byte digest, little-endian, reduced modulo `ℓ`. `A` is the 32 bytes of the key as given, since `VerifyingKey` keeps them |
| comparison | `RCompute::finish` computes `[S]B - [k]A` with `vartime_double_scalar_mul_basepoint`, compresses it, and the result must equal the 32 bytes of `R` |

## Point decoding

`CompressedEdwardsY::decompress` in `curve25519-dalek` 4 reads `y` through `FieldElement::from_bytes`, which masks bit 255 and reduces the remaining 255 bits modulo `p` without rejecting `y ≥ p`. It recovers `x` with `sqrt_ratio_i`, which returns the even root, and negates it when bit 255 is set, so `x = 0` with the bit set decodes to `x = 0`. This decoding accepts two cases that RFC 8032 §5.1.3 rejects, `y ≥ p` and `x = 0` with the bit set, and the specification lists them so that every node decodes a key the same way.

Its cost falls on implementations built on other libraries. They must reproduce this decoding and the three checks exactly, and these differ both from the decoding of RFC 8032 §5.1.3 and from the ZIP-215 rule many libraries follow, so the default verification function of most Ed25519 libraries does not implement the rule unchanged.

Accepting the non-canonical encodings is harmless. A public key is hashed as its 32 bytes, so two encodings of one point are two keys with distinct signatures, and `R` must equal the canonical encoding of the computed point, so a non-canonical `R` never verifies. Requiring `S < ℓ` and the canonical `R` leaves each valid signature a single valid encoding, so no third party can re-encode a signature into another valid one.

## Small and mixed order

A point of small order is rejected as `A` because anyone can sign under it without a secret key. `verify_strict` rejects a small-order `R` as well, and the rule follows it. A point of mixed order, a point of order `ℓ` plus a point of small order other than the neutral element, passes. With `k` reduced modulo `ℓ` and `R` compared by its canonical encoding, every node computes the same point from the same bytes, so such a key verifies the same everywhere; it signs only for whoever knows the discrete logarithm of its order-`ℓ` part. Verification therefore needs no prime-order check.

The equation is cofactorless, as in the node. Its cost: a batch of signatures cannot be checked with one combined equation that always agrees with checking each signature alone, so each signature is verified on its own. The node does so, and [Gas Cost Determination](../analysis-gas-cost-determination.md) prices one strict verification per signature.

## Keys checked when a transaction is decoded

The node also checks keys before any signature is verified. Every `Ed25519PublicKey` field is decoded with `VerifyingKey::from_bytes`, so 32 bytes that are no point make the transaction fail to decode. Three fields use the checked `PublicKey`, which also rejects small order at decoding:

- `ProviderId` (`core/src/sdp/mod.rs`), the `provider_id` of `SDP_DECLARE`;
- the accredited keys of a `CHANNEL_CONFIG` (`VerifiedChannelKeys` in `core/src/mantle/ops/channel/mod.rs`);
- the `signing_key` of the Blend activity proof (`ActivityProof` in `core/src/sdp/blend.rs`), decoded inside the metadata of `SDP_ACTIVE` (`ActivityMetadata::decode` in `core/src/sdp/mod.rs`), the `signing_key` of `BlendActivityProof` in the [encoding](../bedrock-mantle-encoding.md) and of the [Active Message](../blend-protocol.md#active-message).

The inscription `signer` keeps the unchecked type, since the null key of the Genesis inscription is of small order. The [encoding](../bedrock-mantle-encoding.md) specifies `Ed25519PublicKey = 32BYTE` with no such rule.

The decoding check changes the outcome only for a key under which no signature is verified. Where a signature is verified under the key, check 2 of the verification rule rejects the same keys, so the Operation is invalid either way: this covers the inscription `signer`, the accredited keys that sign a `CHANNEL_CONFIG`, and the `provider_id` of `SDP_DECLARE` outside Genesis, which `DeclarationMessage::preverify` verifies a signature under. Three cases diverge, each malformed for the node and valid for the specification when it carries a small-order key or 32 bytes that are no point:

- a `CHANNEL_CONFIG` that accredits such a key without a signature under it;
- an `SDP_ACTIVE` whose Blend `signing_key` is such a key, since no ledger Ed25519 signature is verified under it;
- a declaration of the Genesis block with such a `provider_id`, since Genesis verifies no signature.

> **TODO (author):** these decoding checks belong to the encoding, to `CHANNEL_CONFIG`, to the Blend activity proof and to the Genesis declarations rather than to the verification rule. Specify them in this change, or in a follow-up?

# Details

## 1. Point encoding and decoding

[Common Cryptographic Components, EdDSA](../common-cryptographic-components.md#eddsa) gains a Point Encoding item, and the size items say what the bytes hold:

- A signature is 64 bytes, the 32-byte encoding `R̲` of a point `R` and the 32-byte little-endian encoding `S̲` of an integer `S`; a public key is the 32-byte encoding `A̲` of a point `A`.
- The canonical encoding of `(x, y)`, with `x, y` in `[0, p)` and `p = 2^255 - 19`, is `y` in 32 little-endian bytes with bit 255 set to the least significant bit of `x`.
- Decoding takes bit 255 as `x_0` and the other 255 bits, reduced modulo `p`, as `y`; it fails when `(y^2 - 1)/(d y^2 + 1)` is not a square modulo `p`, and otherwise takes the square root whose least significant bit is `x_0` when one exists, and `0` when the only square root is `0`.

## 2. Verification

The Verification item defines `B`, `ℓ` and small order, then lists the checks a signature `R̲ ‖ S̲` on `M` under `A̲` passes if and only if it is valid:

```diff
-valid only if S < ℓ, neither A nor R is a point of small order (order 1, 2, 4 or 8),
-and [S]B = R + [k]A with k = SHA-512(R ‖ A ‖ M). This is the cofactorless equation
-of RFC 8032 §5.1.7 with the small-order checks added (verify_strict in ed25519-dalek).
+valid if and only if:
+  1. S < ℓ;
+  2. A̲ and R̲ decode to points A and R, neither of small order;
+  3. the canonical encoding of [S]B - [k]A equals R̲ byte for byte, where k is
+     SHA-512(R̲ ‖ A̲ ‖ M) read as a 512-bit little-endian integer and reduced modulo ℓ.
```

The item then states the consequences (`R̲` canonical, the cofactorless equation with `k` reduced modulo `ℓ`, mixed-order points pass and need no prime-order check), names `VerifyingKey::verify_strict` of `ed25519-dalek` 2 without `legacy_compatibility`, on the decoding of `curve25519-dalek` 4, as the rule, and says why every node applies exactly these checks. Security Considerations gains the single-encoding property of `S < ℓ` and the canonical `R`, and References gains *Taming the many EdDSAs*.

The Common Cryptographic Components revision is 1.4.1.

# Implementation

- [ ] Add Ed25519 test vectors to the node, run through `UnverifiedPublicKey::verify` (`kms/keys/src/keys/ed25519/public.rs`), for a mixed-order key with a signature valid only with `k` reduced modulo `ℓ`, a non-canonical `R`, a non-canonical `A` (`y ≥ p`), `S ≥ ℓ` and a small-order `R`, with the outcome the specification gives each; the vectors of *Taming the many EdDSAs* cover most of these cases.
- [ ] Verify the implementation matches this specification.

# Affected Specifications

| Specification | Status | Note |
| --- | --- | --- |
| [Common Cryptographic Components](../common-cryptographic-components.md) | Modified | Revision 1.4.1 |
