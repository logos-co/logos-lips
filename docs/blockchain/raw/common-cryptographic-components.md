# COMMON-CRYPTOGRAPHIC-COMPONENTS

| Field | Value |
| --- | --- |
| Name | Common Cryptographic Components |
| Slug | 200 |
| Status | raw |
| Category | Standards Track |
| Editor | Mehmet Gonen <mehmet@logos.co> |
| Contributors | Filip Dimitrijevic <filip@logos.co> |

<!-- timeline:start -->

## Timeline

- **2026-05-27** — [`b7602ed`](https://github.com/logos-co/logos-lips/blob/b7602ed8a225d41ca0bfaaa432524dc84d2ded7e/docs/blockchain/raw/common-cryptographic-components.md) — chore: move blockchain specs from notion to github

<!-- timeline:end -->

# Revision History

| Version | Changes | Date |
| --- | --- | --- |
| 1.0.0 | Initial revision. | 2025-11-18 |
| 1.0.1 | Renamed Nomos to Logos Blockchain | 2026-04-23 |
| 1.0.2 | Clarification of the Poseidon2 function Add test values | 2026-05-07 |
| 1.1.0 | [RFC] Replace the BLAKE2b-Based PRNG with ChaCha20 (ChaCha20Rng) | 2026-08-28 |
| 1.2.0 | Strict EdDSA verification: reject small-order public keys and small-order `R` | 2026-09-22 |
| 1.3.0 | Removed the ZkSignature scheme, no longer used by any Operation. The three-element nullifier uses the hash function mode | 2026-10-07 |
| 1.3.1 | Links to Mantle point to `bedrock-mantle.md` | 2026-11-25 |
| 1.4.0 | The nullifier key derivation `zkhash(NF_KDF_V1, spending_sk)` uses the compression mode, and the note nullifier hashes the nullifier key `nf_sk` | 2026-11-25 |
| 1.4.1 | EdDSA: point encoding and decoding, and the complete verification rule: `S < ℓ`, no small-order `A` or `R`, `k` reduced modulo `ℓ`, `R` compared by its canonical encoding | 2026-12-01 |
| 1.4.2 | Poseidon2: width 3, with rate 1 and capacity 2; the S-box and the linear layers, the hash and compression modes step by step, the bytes to field conversion for any length up to 32 bytes; Groth16 proof size for BN254; test values padded to 32 bytes | 2026-12-03 |
| 1.5.0 | Every Ed25519 public key a structure carries, and the key of every EdDSA verification, is of order `ℓ`, but for the Genesis null key; a key of mixed order no longer verifies | 2026-12-21 |
| 1.6.0 | Added X-Wing, the hybrid key encapsulation mechanism of the Blend message layers | 2026-12-21 |

# Introduction

The Logos Blockchain relies on a variety of cryptographic primitives to ensure security, privacy, and verifiability across its components. This document defines the common cryptographic building blocks used throughout the Logos Blockchain design.

Its primary purpose is to standardize the selection and usage of these primitives, provide rationale for each choice, and establish consistency across implementations. It also offers guidance for developers and researchers working on different parts of the system so that all components rely on a coherent and interoperable cryptographic foundation.

# Overview

This document specifies the cryptographic primitives selected for the Logos Blockchain and explains how they interconnect across different layers of the protocol stack. It outlines their technical foundations, rationale, and security considerations to ensure consistent usage across Logos Blockchain components.

The primitives span multiple domains:

- Hash functions (Poseidon2, BLAKE2b) serve as the base layer for commitments, nullifier derivation, Merkle trees, signature key derivation and general purpose hashing.
- The stream cipher (ChaCha20) provides deterministic pseudorandom byte generation and keystream encryption.
- Signature schemes (EdDSA) authenticate messages and participants.
- Proof systems (Groth16) enable succinct and verifiable computation. Groth16 is used in hand-written circuits.
- The key encapsulation mechanism (X-Wing) gives a sender and the holder of a published key a shared secret, and stays secure if either X25519 or ML-KEM-768 does.

Each primitive is chosen for its suitability in a particular context, balancing efficiency, cryptographic strength, and developer usability.

The table below summarizes the recommended component for each context:

| Context | Recommended Component |
| --- | --- |
| ZK Hashing | [Poseidon2](#poseidon2-zk-friendly-hash-function) |
| General Hashing | [BLAKE2b](#blake2bgeneral-purpose-hashing) |
| PRNG & Keystreams | [ChaCha20](#chacha20-based-prng-construction) |
| General Signatures | [EdDSA](#eddsa) |
| Proof System (SNARK) | [Groth16](#groth16-zk-snark) |
| Key Encapsulation | [X-Wing](#x-wing) |

# 1. Hash Functions

The Logos Blockchain utilizes different hash functions depending on the use case context—primarily distinguishing between zero-knowledge circuit contexts and general usage scenarios. The Logos Blockchain selects hash functions based on their performance characteristics: Poseidon2 for arithmetic-oriented handwritten circuits, and Blake2 for bit-oriented operations in ZkVM and general computations. In specifications, we refer to these arithmetic hash function as zkhash and the general purpose hash function as Hash.

## [BLAKE2b](https://www.blake2.net/blake2.pdf)[(General-Purpose Hashing)](https://eprint.iacr.org/2013/322)

Description:

BLAKE2b is a cryptographic hash function providing strong security and high performance. It supports variable-length outputs through parameterization, making it flexible for different cryptographic contexts.

Technical Details:

- Construction: ARX-based (Addition, Rotation, XOR) design.
- Output Size: Configurable, typically 256-bit or 512-bit.
- Internal State: 64-bit words, utilizing ChaCha-inspired quarter-round operations.
- Performance: Faster than SHA-2/SHA-3 in software implementations.

Use in the Logos Blockchain:

BLAKE2b is used for cryptographic hashing outside of zk-circuits in the Logos Blockchain, such as in data integrity checks, identifier generation, and other non-zk cryptographic operations.

Throughout the Logos Blockchain specifications, BLAKE2b is referred to simply as Hash.

Domain separation tags (DSTs) are included by treating the DST as a byte string (by convention ASCII-compatible) and prefixing it to the input before hashing.

Rationale for Use:

- Proven cryptographic strength as a well-studied and mature construction, with BLAKE2b being a finalist in the NIST SHA-3 competition.
- It was selected because of its high software performance and efficiency compared to SHA-2/SHA-3, while providing comparable security guarantees.
- Its adjustable output length and ARX-based design offer flexibility and practical deployment advantages over the SHA family.

Security Considerations:

- Considered secure under standard cryptanalytic models.
- Resistant to collision, preimage, and second-preimage attacks at intended security levels.

### ChaCha20-Based PRNG Construction

The Logos Blockchain uses the [ChaCha20](https://cr.yp.to/chacha/chacha-20080128.pdf) stream cipher as a deterministic pseudorandom byte generator, suitable for different purposes, including keystream encryption.

Construction:

Given a 32-byte seed, the PRNG output is the ChaCha20 keystream:

```text
PRNG(seed) = ChaCha20Keystream(key = seed, nonce = 0, initial_counter = 0)
```

- ChaCha20 is used in its original variant: 20 rounds, 256-bit key, 64-bit nonce (fixed to zero), 64-bit block counter (starting at zero).
- seed: exactly 32 bytes, used directly as the ChaCha20 key (in the Logos Blockchain protocols, a domain-separated 32-byte BLAKE2b digest). A protocol deriving the seed from longer material MUST truncate it to 32 bytes explicitly before seeding; this construction performs no truncation itself.
- This construction is byte-for-byte the output of `ChaCha20Rng` (Rust crate [`rand_chacha`](https://docs.rs/rand_chacha)) seeded with the key, using the default stream identifier.

Output:

- For generating n bytes, take the first n bytes of the keystream.
- For generating k bits, take enough keystream bytes to cover at least k bits, then truncate the last byte to the required bit-length.

Notes:

- Seed choice and domain separation must be handled at the protocol level.
- A seed MUST NOT be reused across two different generation contexts: with the nonce fixed to zero, keystream security relies on each key producing a single stream.

Interoperability:

- Implementations MAY use the IETF variant of ChaCha20 ([RFC 8439](https://datatracker.ietf.org/doc/html/rfc8439): 32-bit block counter, 96-bit nonce) with the nonce set to zero. With a zero nonce the two variants produce identical keystreams for the first $`2^{32}`$ blocks (256 GiB) of output: the original variant's upper counter word is zero in that range and coincides with the IETF variant's zero nonce words.
- Every use of this construction in the Logos Blockchain generates far less than $`2^{32}`$ blocks per seed, so any RFC 8439 implementation with a zero nonce and an initial counter of zero is byte-for-byte compatible with the definition above.

## [Poseidon2 (](https://eprint.iacr.org/2023/323)[ZK Friendly Hash Function)](https://eprint.iacr.org/2023/323)

Description:

Poseidon2 is a cryptographic sponge permutation that can be used in different modes. It’s often used as a hash function or compression function designed specifically for arithmetic circuits, frequently used in zero-knowledge proofs. It follows the HADES permutation construction, consisting of multiple rounds of full and partial substitution-box (S-box) applications separated by linear layers.

Technical Details:

- Structure: HADES permutation (substitution-permutation network).
- Rounds: Clearly defined full and partial round structure, typically around 8 full rounds and ~60 partial rounds, depending on the security parameter.
- S-box: Nonlinear exponentiation-based S-box, typically of the form $`x \mapsto x^\alpha`$ over a finite field (often $\alpha = 5$ or $\alpha = 3$).
- Field: Operates over prime fields ($`\mathbb{F}_p`$), usually matching the field used in zk-SNARK circuits.

Use in the Logos Blockchain:

Used as the hash function and compression function for all hand-written zero-knowledge circuits (e.g., note commitments, membership proofs) in the Logos Blockchain. For these protocols, the Logos Blockchain relies on the BN254 elliptic curve, so the $`\mathbb{F}_p`$ elements are taken from the prime field corresponding to BN254. The parameters of the Poseidon2 permutation are the following in the Logos Blockchain:

- The width = 3, the number of field elements of the state.
- The rate = 1.
- The capacity = 2.
- 8 external rounds and 56 internal rounds.
- The rounds constants are derived following the original Poseidon paper following their [implementation referenced in the paper](https://extgit.isec.tugraz.at/krypto/hadeshash/-/blob/master/code/generate_params_poseidon.sage?ref_type=heads).
- The state of the sponge is initialized with three 0s.
- The S-box is $`x \mapsto x^5`$.
- The rounds run in this order: 4 external rounds, then the 56 internal rounds, then 4 external rounds. An external round applies the S-box to the three elements, an internal round to the first element only.
- The external linear layer is the matrix $`M_E`$ and the internal one the matrix $`M_I`$, and $`M_E`$ is applied once to the state before the first round:

  $$
  M_E = \begin{pmatrix} 2 & 1 & 1 \\ 1 & 2 & 1 \\ 1 & 1 & 2 \end{pmatrix}, \qquad
  M_I = \begin{pmatrix} 2 & 1 & 1 \\ 1 & 2 & 1 \\ 1 & 1 & 3 \end{pmatrix}
  $$

We provide test values in [Poseidon2 Test Values](#poseidon2-test-values).

We use the 10* padding rule for the hash mode of Poseidon2. Since our rate is 1, this means a single field element with value 1 is appended to the input before absorption. The hash mode starts from the state $`(0, 0, 0)`$ and, for each element of the padded input in order, adds the element to the first element of the state and applies the permutation. The output is the first element of the final state.

The compression mode takes two elements $a$ and $b$, applies the permutation once to the state $`(a, b, 0)`$ and outputs the first element of the result. It has no padding and no feed-forward: compared to the Poseidon2 paper, the output is not added to $a$.

Throughout the Logos Blockchain specifications, Poseidon2 is referred to as zkhash.

In the Logos Blockchain, bytes and $`\mathbb{F}_p`$ elements are frequently converted between formats (such as when interpreting DST byte strings as Poseidon2 inputs). To convert from an $`\mathbb{F}_p`$ element to bytes, we interpret the little-endian unsigned representation of the $`\mathbb{F}_p`$ number as 32 bytes. Conversely, a byte string of at most 32 bytes converts to an $`\mathbb{F}_p`$ element by reading it as a little-endian unsigned integer and reducing it modulo $p$. A field element encoded in a transaction or a message is a different case: its 32 bytes must encode a number smaller than $p$.

> We use Poseidon2 in hash function mode everywhere except in Merkle proofs, public key derivation, the [nullifier key](bedrock-mantle.md#keys) derivation `zkhash(NF_KDF_V1, spending_sk)` and the Proof of Quota key nullifier `zkhash(KEY_NULLIFIER_V1, selection_randomness)`, where we use the modified compression mode. The [note nullifier](bedrock-mantle.md#note-commitment-and-nullifier) `zkhash(NOTE_NF_V1, commitment, nf_sk)` hashes three elements and uses the hash function mode.

Rationale for Use:

- Optimized for SNARK systems (minimizes constraint amount for hand-written circuit).
- Allows significantly fewer constraints compared to SHA or BLAKE, drastically reducing proving time. Reduces the number of constraints by a factor of approximately 100 compared to SHA256 or BLAKE2b, drastically lowering proving time and computational effort in zero-knowledge circuits.

Security Considerations:

- Subjected to ongoing cryptanalysis, including differential and algebraic attacks.
- Current research demonstrates security at 100-bit+ levels when using recommended round parameters.
- Resistant to collision, preimage, and second-preimage attacks at intended security levels.

## References

- Poseidon2: [https://eprint.iacr.org/2023/323](https://eprint.iacr.org/2023/323)
- Poseidon Cryptanalysis Initiative: [https://www.poseidon-initiative.info/](https://www.poseidon-initiative.info/)
- Algebraic Cryptanalysis of Poseidon: [https://eprint.iacr.org/2023/537](https://eprint.iacr.org/2023/537)
- BLAKE2b Specification: [https://eprint.iacr.org/2013/322](https://eprint.iacr.org/2013/322)

# 2. Digital Signature Schemes

## [EdDSA](https://datatracker.ietf.org/doc/html/rfc8032)

Description:

EdDSA is a digital-signature scheme built on twisted Edwards curves. Ed25519 is a widely used instantiation of EdDSA over the Edwards25519 curve that provides approximately 128 bits of security.

Technical Details:

- Curve: Twisted Edwards curve Edwards25519 (it is birationally equivalent to Curve25519):
  $`(x,y) \in \big(\mathbb{Z}/(2^{255}-19) \mathbb{Z}\big)^2`$ such that $`-x^2 + y^2 = 1 - (121665/121666)x^2y^2`$.
- Signature Size: 64 bytes: the 32-byte encoding $`\underline{R}`$ of a point $`R`$, then the 32-byte little-endian encoding $`\underline{S}`$ of an integer $`S`$.
- Public Key Size: 32 bytes: the encoding $`\underline{A}`$ of a point $`A`$.
- Security Level: Approximately 128 bits.
- Operations: Efficient scalar multiplications with Montgomery ladder for constant-time execution.
- Point Encoding: with $`p = 2^{255} - 19`$ and $`d = -121665/121666`$, the canonical encoding of a point $`(x, y)`$, $`x, y \in [0, p)`$, is the 32-byte little-endian encoding of $`y`$ with bit 255 set to the least significant bit of $`x`$. Decoding 32 bytes takes bit 255 as $`x_0`$ and the integer of the other 255 bits, reduced modulo $`p`$, as $`y`$. It fails when $`(y^2 - 1)/(d y^2 + 1)`$ is not a square modulo $`p`$, and otherwise takes as $`x`$ the square root whose least significant bit is $`x_0`$ when one exists, and $`0`$ when the only square root is $`0`$. Decoding thus accepts the non-canonical encodings, $`y \geq p`$ or $`x = 0`$ with $`x_0 = 1`$; accepting them is harmless, since verification hashes a public key as its 32 bytes and accepts only the canonical encoding of $`R`$.
- Verification: $`B`$ is the base point of Ed25519 ([RFC 8032 §5.1](https://datatracker.ietf.org/doc/html/rfc8032#section-5.1)) and $`\ell = 2^{252} + 27742317777372353535851937790883648493`$ its prime order; a point $`P`$ is of small order when $`[8]P`$ is the neutral element (order 1, 2, 4 or 8), and of order $`\ell`$ when $`[\ell]P`$ is the neutral element and $`P`$ is not. A signature $`\underline{R} \| \underline{S}`$ on a message $`M`$ under the public key $`\underline{A}`$ is valid if and only if:
  1. $`S < \ell`$;
  2. $`\underline{A}`$ decodes to a point $`A`$ of order $`\ell`$, and $`\underline{R}`$ to a point $`R`$ not of small order;
  3. the canonical encoding of $`[S]B - [k]A`$ equals $`\underline{R}`$ byte for byte, where $`k`$ is the digest $`\text{SHA-512}(\underline{R} \| \underline{A} \| M)`$ read as a 512-bit little-endian integer and reduced modulo $`\ell`$.

  So $`\underline{R}`$ is the canonical encoding of $`R`$, and $`[S]B = R + [k]A`$ holds without the cofactor, with $`k`$ reduced modulo $`\ell`$. This rule is `VerifyingKey::verify_strict` of `ed25519-dalek` 2, without its `legacy_compatibility` feature, on the point decoding of `curve25519-dalek` 4, with $`A`$ also torsion-free (`EdwardsPoint::is_torsion_free`). Ed25519 implementations differ on the reduction of $`k`$, on the encodings they accept and on points of small and mixed order ([Taming the many EdDSAs](https://eprint.iacr.org/2020/1244)), and a signature that some nodes accept and others reject splits the chain, so every node applies exactly these checks.
- Public keys: every Ed25519 public key a structure carries decodes to a point of order $`\ell`$, and a structure carrying any other key is invalid. The one exception is the null key, the 32 zero bytes, in two places only: as the signer of the Genesis inscriptions and as the only accredited key of the genesis channel ([Genesis Parameters](bedrock-genesis-block.md#genesis-parameters)).

Use in the Logos Blockchain:

- General-purpose digital signatures: EdDSA is used for authenticating operations in the Logos Blockchain that require standard digital signatures outside of hand-written ZK circuits.

Rationale for Use:

- High-performance, constant-time implementations available.
- Well-studied cryptographic primitives, broadly adopted (e.g., TLS, SSH, blockchain ecosystems).

Security Considerations:

- Standard security assumptions: discrete logarithm hardness on Curve25519.
- Resistant to timing and side-channel attacks due to uniform implementation characteristics.
- Public keys not of order $`\ell`$ are rejected. Anyone can produce a signature under a key of small order without knowing a secret key, and whoever knows the secret key of a key $`A`$ of order $`\ell`$ can also sign under $`A`$ plus any point of small order. Honestly generated keys are always of order $`\ell`$.
- Requiring $`S < \ell`$ and the canonical encoding of $`R`$ leaves each valid signature a single valid encoding, so nobody can re-encode a valid signature into another valid one.

## References

- IETF RFC for EdDSA: [https://datatracker.ietf.org/doc/html/rfc8032](https://datatracker.ietf.org/doc/html/rfc8032)
- EdDSA original paper: High-speed high-security signatures. Daniel J. Bernstein, Niels Duif, Tanja Lange, Peter Schwabe, Bo-Yin Yang.  [https://eprint.iacr.org/2011/368](https://eprint.iacr.org/2011/368)
- Curve25519: [https://iacr.org/archive/pkc2006/39580209/39580209.pdf](https://iacr.org/archive/pkc2006/39580209/39580209.pdf)
- Taming the many EdDSAs. Konstantinos Chalkias, François Garillot, Valeria Nikolaenko. [https://eprint.iacr.org/2020/1244](https://eprint.iacr.org/2020/1244)

# 3. Proof Systems

## [Groth16 (zk-SNARK)](https://eprint.iacr.org/2016/260.pdf)

Description: Groth16 is a succinct zero-knowledge proof system that allows proving arbitrary statements about computations with very short proofs and fast verification.

Technical Details:

- Proof Size: 128 bytes per proof with compressed points over BN254 (256 bytes uncompressed).
- Verification Complexity: Efficient pairing checks (typically ~3 pairing operations).
- Trusted Setup: Required.
- Curve Family: Pairing-friendly elliptic curves (e.g., BN254 or BLS12-381).

Use in the Logos Blockchain:

- Groth16 is the primary zk-SNARK proving system used in Bedrock.

Rationale for Use:

- Produces the shortest possible zk-SNARK proofs, a provably optimal size among practical zk-SNARK constructions.
- Minimal verifier cost makes it highly suitable for on-chain verification in resource-constrained environments.
- Extensive adoption and availability of well-supported libraries.

Security Considerations:

- Groth16 is a zk-SNARK in the Common Reference String (CRS) model. Its knowledge soundness is proved in the generic bilinear group model, under the assumption that the structured CRS was generated honestly and that the trapdoor was destroyed. In practice, producing such a CRS via a one-time multi-party trusted setup ceremony (see [Trusted Setup Ceremony](trusted-setup-ceremony.md)) relies on standard hardness assumptions for the chosen pairing groups and on the at-least-one-honest-participant with secure erasure.
- Groth16’s security has been thoroughly analyzed in the literature, and the protocol is widely used in production zk-blockchain stacks.

## References

- Groth16: [https://eprint.iacr.org/2016/260.pdf](https://eprint.iacr.org/2016/260.pdf)

# 4. Key Encapsulation Mechanisms

## [X-Wing](https://datatracker.ietf.org/doc/draft-connolly-cfrg-xwing-kem/11/)

Description:

X-Wing is a hybrid key encapsulation mechanism built on X25519 and ML-KEM-768. A sender encapsulates a shared secret to an encapsulation key, and the holder of the matching decapsulation key recovers it from the ciphertext.

Technical Details:

- Specification: revision 11 of the X-Wing Internet-Draft, Section 5, with ML-KEM-768 of FIPS 203 and X25519 of RFC 7748.
- Encapsulation Key Size: 1216 bytes, the ML-KEM-768 encapsulation key (1184 bytes) followed by the X25519 public key (32 bytes).
- Decapsulation Key Size: 32 bytes, a seed that both component keys are expanded from. An implementation may keep the expanded keys in memory between decapsulations (Section 5.5.1 of the Internet-Draft). The expanded keys are not transmitted between implementations.
- Ciphertext Size: 1120 bytes, the ML-KEM-768 ciphertext (1088 bytes) followed by the X25519 ephemeral public key (32 bytes).
- Shared Secret Size: 32 bytes.
- Operations: `GenerateKeyPair() -> (decapsulation_key, encapsulation_key)`, `Encapsulate(encapsulation_key) -> (shared_secret, ciphertext)` and `Decapsulate(ciphertext, decapsulation_key) -> shared_secret`.
- Encapsulation key check, `CheckEncapsulationKey(encapsulation_key) -> bool`: the first 1184 bytes of the key pass the encapsulation key check of ML-KEM-768 (FIPS 203, Section 7.2), and the X25519 public key is not a point of small order. `Encapsulate` fails on a key that does not pass.
- Points of small order: a 32-byte value `u` is a point of small order, an order that divides 8, if and only if `X25519(k, u)` is the all-zero value, which does not depend on the scalar `k` ([RFC 7748 §6.1](https://datatracker.ietf.org/doc/html/rfc7748#section-6.1)). X25519 ignores the most significant bit of the last byte of `u`. With that bit cleared, the points of small order are seven values: the integers $`0`$, $`1`$, $`2^{255}-20`$, $`2^{255}-19`$ and $`2^{255}-18`$ in little-endian order, and the byte strings `0xe0eb7a7c3b41b8ae1656e3faf19fc46ada098deb9c32b1fd866205165f49b800` and `0x5f9c95bca3508c24b1d0b1559c83ef5b04445cc4581c8e86d8224eddd09f1157`.
- Decapsulation: `Decapsulate` fails on a ciphertext whose X25519 public key is a point of small order, and returns a shared secret for every other 1120-byte input. A ciphertext made for another key yields an unrelated shared secret, not an error.

Use in the Logos Blockchain:

- Blend message encapsulation: the shared key of each layer is derived from an X-Wing encapsulation to the KEM key of the selected node ([Message Encapsulation Mechanism](message-encapsulation.md)).

Rationale for Use:

- A layer recorded today stays confidential against an adversary that later breaks X25519, and against one that breaks ML-KEM-768.
- One construction with fixed parameters and test vectors, built from two standardized components.

Security Considerations:

- X-Wing is IND-CCA secure if SHA-3 is modelled as a random oracle and either ML-KEM-768 is IND-CCA secure or the gap Diffie-Hellman problem is hard on Curve25519.
- The Internet-Draft states that the shared secret binds the encapsulation key and the ciphertext.
- X-Wing is an Internet-Draft. This specification fixes revision 11. A later revision does not apply until this document names it.

## References

- X-Wing Internet-Draft, revision 11: [https://datatracker.ietf.org/doc/draft-connolly-cfrg-xwing-kem/11/](https://datatracker.ietf.org/doc/draft-connolly-cfrg-xwing-kem/11/)
- X-Wing: The Hybrid KEM You've Been Looking For. Manuel Barbosa, Deirdre Connolly, João Diogo Duarte, Aaron Kaiser, Peter Schwabe, Karolin Varner, Bas Westerbaan. [https://eprint.iacr.org/2024/039](https://eprint.iacr.org/2024/039)
- FIPS 203, Module-Lattice-Based Key-Encapsulation Mechanism Standard: [https://csrc.nist.gov/pubs/fips/203/final](https://csrc.nist.gov/pubs/fips/203/final)
- IETF RFC for X25519: [https://datatracker.ietf.org/doc/html/rfc7748](https://datatracker.ietf.org/doc/html/rfc7748)

# Annex

## Poseidon2 Test Values

### Hash Mode

| Input | Output |
| --- | --- |
| [0] | 0x1fed118d9f4466859761f22cad078722b8c4a743b5ebe90443b2dce6bbeb7b23 |
| [1] | 0x1eda5b2807bb78c5d061263409295d5115b7793a68c5220e37ea8ab2e94068f8 |
| [0,0] | 0x20579a2bf857cd36947250ec60f374c1faf02a40130b5fc867c2bde4da940fd2 |
| [1,2] | 0x1f36d032e4a519d0fbe1502fd8e4ad5fad61868c72c03f4294589f506bb52b6b |
| [2,1] | 0x26418d3cada2e7ad9e17b50731f6de916c80fc0ef88ea3ea6520dafbd37f4d7b |
| [1,0,0] | 0x129e88e8d9ae077e2e750222bc131da8b2268ad957cbf83d2b9beed6b9eed7c2 |
| [0,0,1] | 0x2a29cf254d2376ef660166c0647bcbed3decee8b3903eadeebecf304cd404dd0 |
| [0,1,0,1] | 0x0793b1db3204a1bbb8cd7d06dac0b8ef98ae2664aa1ed57fccd37baf01682d3d |

### Compression Mode

| Input | Output |
| --- | --- |
| [0,0] | 0x2ed1da00b14d635bd35b88ab49390d5c13c90da7e9e3a5f1ea69cd87a0aa3e82 |
| [1,0] | 0x063c4e8cac9a858304f0035b069255b069288c2af698ececf362cd8ec8c96665 |
| [0,1] | 0x222816f2669279d4c256ed2f196e8b0d54df83d35d61811bac36ea4e858483fc |
| [1,1] | 0x277530b5f2b87dfe4535f43bb1998eda77736b4b05d15d983503566743c88031 |
