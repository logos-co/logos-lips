# [RFC] Blend: Derive the layer key from a hybrid KEM

**Motivation and proposal:** [PR #594](https://github.com/logos-co/logos-lips/pull/594)

## Change log

| **Revision** | **Description** | **Date** |
| --- | --- | --- |
| v1 | Initial RFC | 2026-12-08 |
| v2 | Added `kem_key` to the `DeclarationInfo` of Mantle and to the declarations of the Genesis Block, added a test vector of the layer key, allowed an implementation to keep the expanded decapsulation key, and stated what a change of `kem_key` costs a node | 2026-12-10 |
| v3 | Rejected an X25519 public key of small order in the encapsulation key check and in decapsulation, stated in Message Formatting that a layer leaves a ciphertext unencrypted at position 1 only, added the length check to the decapsulation pseudocode and a test of ciphertext visibility, took the computation cost from the node code, gave the read rate in Mbit/s, removed the Raspberry Pi 5 measurement task, and set the Genesis Block revision to 1.4.0 | 2026-12-14 |
| v4 | Merged the base, which now carries master: `kem_key` follows `zk_id` in the `SDP_DECLARE` of the private ledger, whose validation and `DeclarationInfo` are in the Service Declaration Protocol; the layer key is written with the Hash of Common Cryptographic Components; the sizes follow `Max_Payload_Length` = 17760 (22243 bytes, 22.1 Mbit/s); the Cryptarchia vectors that hash the `SDPDeclare` encoding are regenerated and the header key stream vector takes the layer key; `derive_x25519` is removed with the two keys that used it; removed the repeated sentence of decapsulation step 1; recorded MLKEM1024-P384 as the alternative that was measured and deferred | 2026-12-21 |

## Reviewer Orientation

Read the PR's Motivation first. This RFC builds on [#578](https://github.com/logos-co/logos-lips/pull/578), [#580](https://github.com/logos-co/logos-lips/pull/580) and [#581](https://github.com/logos-co/logos-lips/pull/581): the single key stream of the private header and the signature over the private header are assumed.

| # | Priority | Document / Change | What to look for |
| --- | --- | --- | --- |
| 1 | Critical | **Start here**: [Message Encapsulation](#affected-specifications): [the ciphertext in the blending header](#1-the-ciphertext-in-the-blending-header-message-encapsulation-message-formatting) | The key stream of a layer skips the ciphertext of the blending header at position 1. Check that a ciphertext is readable at its own layer only, that the reconstructed blending headers still match what the sender signed, and that the signatures cover the ciphertext. |
| 2 | Critical | **Start here**: [Message Encapsulation](#affected-specifications): [the layer key](#2-the-layer-key-message-encapsulation) | The key is a hash of the X-Wing shared secret and the one-time key of the layer. Check that binding and whether anything else must enter the hash. |
| 3 | High | [Service Declaration Protocol, Mantle, Mantle Transaction Encoding, Cryptarchia Protocol, Genesis Block](#affected-specifications): [`kem_key` in the declaration](#3-kem_key-in-the-declaration-service-declaration-protocol-mantle-mantle-transaction-encoding) | A new field of `SDP_DECLARE` with a validity rule. Check that a key a sender cannot encapsulate to cannot enter the node set, and check the regenerated vectors. |
| 4 | High | [Common Cryptographic Components](#affected-specifications): [X-Wing](#4-x-wing-common-cryptographic-components) | The construction is an Internet-Draft, fixed at revision 11. The key check also rejects an X25519 public key of small order, which the draft does not. See [Why X-Wing](#why-x-wing-and-not-a-combiner-of-our-own). |
| 5 | Medium | [Key Types and Generation](#affected-specifications): [node keys](#5-node-keys-key-types-and-generation) | Two key types are removed and one is added. No key is derived from `provider_id` any more. |
| 6 | Low | [Blend Protocol](#affected-specifications): [sizes](#6-sizes-blend-protocol) | 4483 / 22243 / ≈25.2%, 22.1 Mbit/s, 0.18 s. Arithmetic check. |

# Discussion

## Why X-Wing, and not a combiner of our own

X-Wing is X25519 and ML-KEM-768 with fixed parameters and one combiner. It has a security proof ([ePrint 2024/039](https://eprint.iacr.org/2024/039)) and test vectors. A combiner of our own would reuse the one-time key of the layer for X25519, as the specification does today, and would save 32 bytes per layer and per declaration. It would need its own security argument and its own vectors.

X-Wing also ends the conversion of Ed25519 keys to X25519. The decryption key of a node is no longer derived from its `provider_id`, and the one-time key of a layer only signs.

X-Wing is an Internet-Draft: revision 11 of September 2026, in the Independent Submission stream, with Informational as its intended status. Common Cryptographic Components fixes revision 11, so a later revision changes nothing here until that document names it. The draft marks its test vectors as due for replacement.

## MLKEM1024-P384

Review proposed MLKEM1024-P384 of [draft-irtf-cfrg-concrete-hybrid-kems-03](https://datatracker.ietf.org/doc/draft-irtf-cfrg-concrete-hybrid-kems/03/) in place of X-Wing: ML-KEM-1024 with P-384, combined as X-Wing combines its two secrets. Its key and its ciphertext are 1665 bytes each, so a message would be 23878 bytes. In the node, a decapsulation attempt takes 193 µs on AWS-LC and 924 µs on the RustCrypto crates ([research#30](https://github.com/logos-blockchain/research/pull/30), section 4), against 55 µs and 126 µs for X-Wing.

This RFC keeps X-Wing for now. On the RustCrypto crates the attempt is about five times slower than on AWS-LC, so the node would depend on AWS-LC for this path. The change would replace the KEM section, the two sizes and the key check, and nothing else in the design. A change of KEM after launch is a new era and a new declaration for every node ([Compatibility](#compatibility)), so the choice is settled before mainnet.

## Why the ciphertext sits in the blending header

A node needs the ciphertext before it can decrypt anything, so the ciphertext of a layer must be readable at that layer. A message has $`\beta_{max}`$ blending headers and at most $`\beta_{max}`$ layers, and the blending header at position 1 already belongs to the current layer: it carries that layer's proof of selection. The ciphertext joins it there. The layer's key stream skips those 1120 bytes, and every layer above encrypts them, so a ciphertext is readable at its own layer and nowhere else.

Putting the ciphertext beside the key in the public header would need four fields for three ciphertexts. The innermost key has no layer below it, so 1120 bytes of every message would carry nothing.

The signatures of the public header and of the blending headers cover the private header ([#580](https://github.com/logos-co/logos-lips/pull/580)), so they cover the ciphertext without a new rule. A relay that alters a ciphertext invalidates the signature of the public header, and the message fails the [Relaying](../blend-protocol.md#relaying) check at the next node.

## Why the one-time key enters the key derivation

With X25519, the shared secret depends on the one-time key of the sender by construction. An X-Wing ciphertext does not: anyone can copy it under another public header. Hashing the one-time key $`K^{n}_{i}`$ with the shared secret restores the dependence. A copied ciphertext then yields another key, and the copied layer decrypts to noise.

The proof of selection already ties a layer to the proof of quota of its public header, and a copied layer fails that check too. The hash makes the confidentiality of a layer independent of it.

## Recipient anonymity

A ciphertext must not reveal which node it was made for. A blend node releases a processed message after a random delay, and an observer cannot tell which of the messages in that delay it comes from. An observer that knew the receiver of each message would only have to match it against the messages addressed to that node.

Today nothing in a message depends on the key of the receiver: the public header holds a fresh one-time key. With X-Wing the X25519 part of the ciphertext is again a fresh public key, and the ML-KEM part is computed from the receiver's key. The ciphertext at position 1 is always a real one, for a cover message as for a data message, so it does not have to look like random bytes. It has to look the same for every receiver.

What is established:

- In the random oracle model, X-Wing is anonymous under chosen-ciphertext attack if ML-KEM-768 is IND-CCA secure, is weakly anonymous, and returns a pseudorandom key when a ciphertext is decapsulated under another key ([ePrint 2026/396](https://eprint.iacr.org/2026/396), PKC 2026, Corollary 1). Weak anonymity means that the ciphertext alone does not reveal the key. X25519 needs no assumption for this. The ML-KEM ciphertext is sent in the clear, so the anonymity of X-Wing rests on ML-KEM-768 and does not fall back on X25519.
- The same paper proves the last two properties for ML-KEM-768 as FIPS 203 defines it (Theorems 4 and 6), from properties of its encryption scheme K-PKE. The one that carries the anonymity is that a K-PKE ciphertext of a random message does not reveal the key it was made under.
- The CRYPTREC evaluation of ML-KEM ([CRYPTREC-EX-3502-2025](https://pqshield.com/wp-content/uploads/2026/03/cryptrec-ex-3502-2025.pdf), Section 4.2) states that the anonymity results for Kyber ([ePrint 2021/1323](https://eprint.iacr.org/2021/1323), [ePrint 2021/708](https://eprint.iacr.org/2021/708)) hold for ML-KEM by the same arguments, in the quantum random oracle model.

What is not established: the proof for X-Wing is in the classical random oracle model, and the paper leaves the quantum random oracle model as an open problem. An adversary that opens a recording has a quantum computer. Against it, the anonymity of X-Wing is supported by the classical proof and by the post-quantum results on ML-KEM, and not by a proof of its own.

A combiner whose anonymity does not need both components to be anonymous exists ([ePrint 2025/408](https://eprint.iacr.org/2025/408), CRYPTO 2025). It needs an outer KEM with uniform ciphertexts, a length-preserving symmetric encryption scheme, a split-key PRF and a PRG, and it is not X-Wing. This RFC keeps X-Wing: the adversary it is written against has broken X25519, and against that adversary the anonymity of any combiner rests on ML-KEM.

Two points follow from the design and need no assumption on the KEM:

- Anonymity is needed among honestly generated keys only. A node that declares a crafted key can make the ciphertexts sent to itself recognizable, and learns nothing it does not already know as their receiver.
- A node gives no answer to a ciphertext copied from another message. The layer key hashes the one-time key, so under another public header the copy decrypts to noise at every node, its receiver included.

## Cost

**Message size.** Each layer adds 1120 bytes. An encapsulated message grows from 18883 to 22243 bytes, 17.8% more. A node that reads its 124 messages in a round reads 22.1 Mbit/s in place of 18.7 Mbit/s. An edge node sends its message in 0.18 s over a 1 Mbit/s link in place of 0.15 s, so $`T_E`$ stays one round.

**Computation.** Every core node attempts to decapsulate every message it relays, because it learns whether it is the receiver from the proof of selection. The decapsulation key is a 32-byte seed, and expanding it includes an ML-KEM-768 key generation, so a node keeps the expanded keys in memory and does not expand the seed for each message. Measured in the `blend/message` crate of the node on an Apple M3 ([research#30](https://github.com/logos-blockchain/research/pull/30), section 4), a node that is not the receiver spends 56 µs on the attempt today. With X-Wing it spends 55 µs on AWS-LC, 126 µs on the RustCrypto crates with the expanded keys held, and 188 µs on the `x-wing` crate, which expands the seed for each decapsulation. The RustCrypto figures use `ml-kem` 0.3.4. The check of the public header comes first, does not change, and takes 1.64 ms. At 124 novel messages in a round the attempt takes 7 ms of each second today and 7, 16 or 23 ms with X-Wing, next to 203 ms for the public header.

**Ledger.** A declaration grows by 1216 bytes. Its locators may already take 8 × 329 = 2632 bytes.

**Gas.** `EXECUTION_SDP_DECLARE_GAS` is not changed here. The key check decodes 1152 bytes into 768 values and compares each with the ML-KEM modulus, and compares the X25519 public key with the seven points of small order. Measuring it is an [Implementation](#implementation) task.

## Compatibility

The message format and the encoding of `SDP_DECLARE` change, and neither is compatible with the previous one. At genesis this needs nothing more: every declaration carries a `kem_key` from the start.

On a running network the change is a new era ([Bedrock Eras](../bedrock-eras.md)). All nodes change the message format at the boundary. Declarations made before it have no `kem_key`, and an era migration cannot supply one, because a migration is a function of the recorded chain state alone. Such a network would need a way to add the key to a declaration before the boundary. This RFC does not specify one.

## Limits

- The `kem_key` of a node is long-lived, as the key it replaces is. Whoever later obtains the decapsulation key of a node opens the recorded layers that were sent to it. A declaration cannot be changed, so a node changes its key by withdrawing and declaring again. With the same identifiers and service note, a withdrawal included in epoch $`e`$ takes the node out of the set from epoch $`e+2`$, the identifiers are free at $`e+3`$, and a declaration included then serves from $`e+5`$: three epochs outside the set ([Snapshots](../bedrock-service-declaration-protocol.md#snapshots)).
- The signatures of a message, the Proof of Quota and the proof of selection are unchanged. They authenticate a message when it is relayed, so a recording of today's traffic does not help a later forgery.
- The transport between nodes is the subject of [#429](https://github.com/logos-co/logos-lips/pull/429).

# Details

## 1. The ciphertext in the blending header (Message Encapsulation, Message Formatting)

The blending header gains a last field, the X-Wing ciphertext of its layer. Its size grows from 289 to 1409 bytes.

```diff
 class BlendingHeader:
     # ... unchanged fields elided
     is_last: bool  # 1 byte
+    kem_ciphertext: KemCiphertext
```

The blending header $`\mathbf B_i`$ that layer $`i`$ inserts carries $`\mathbf c^{n,l_i}_i`$, the ciphertext for the node $`l_i`$ that its proof of selection points to.

The key stream of a layer over the blending headers is $`\mathbf S(k)`$: the generator output with the bytes $`[|\mathbf b|-|\mathbf c|,~ |\mathbf b|)`$ replaced by zeros. These are the bytes of the ciphertext at position 1. Every other position is encrypted in full, so the next layer up encrypts the ciphertext with the rest of the header.

```diff
 def header_keystream(shared_key: bytes) -> bytes:
-    return pseudo_random(
+    stream = pseudo_random(
         b"BlendHeader", shared_key, BlendingHeader.SIZE * (ENCAPSULATION_COUNT + 1)
     )
+    # The layer does not encrypt the ciphertext of the blending header at position 1.
+    start = BlendingHeader.SIZE - KEM_CIPHERTEXT_SIZE
+    return stream[:start] + bytes(KEM_CIPHERTEXT_SIZE) + stream[BlendingHeader.SIZE :]
```

Decapsulation reads the ciphertext before it derives the key. The length check of the private header moves to step 1, ahead of the read.

```diff
-    encryption_private_key = signing_private_key.derive_x25519()
-    shared_key = diffie_hellman(
-        encryption_private_key,
-        public_header.signing_public_key.derive_x25519()
-    )
+    assert len(private_header_bytes) == BlendingHeader.SIZE * ENCAPSULATION_COUNT
+    kem_ciphertext = private_header_bytes[
+        BlendingHeader.SIZE - KEM_CIPHERTEXT_SIZE : BlendingHeader.SIZE
+    ]
+    shared_secret = XWing.Decapsulate(kem_ciphertext, kem_decapsulation_key)
+    shared_key = layer_key(shared_secret, public_header.signing_public_key)
```

A message whose ciphertext `Decapsulate` rejects (§4) is discarded.

A reconstructable blending header gains a fifth pseudo-random field of $`|\mathbf c|`$ bytes, $`r_{i,5} = \text{CSPRBG}(H_\mathbf{I}(\kappa^{n,l_i}_i|5))_{|\mathbf c|}`$, placed last. A reconstructable blending header never reaches position 1, so its last field is never read as a ciphertext.

The example in the appendix keeps its tables.

## 2. The layer key (Message Encapsulation)

The shared key of layer $`i`$ between the sender $`n`$ and the node $`m`$ was $`k^{n}_{i} \cdot P^{m}`$, an X25519 secret between keys converted from Ed25519. It becomes:

- the sender computes $`(z, \mathbf c^{n,m}_{i}) = \text{Encapsulate}(P^{m})`$, with $`P^{m}`$ the `kem_key` of the node;
- the node computes $`z = \text{Decapsulate}(\mathbf c^{n,m}_{i}, p^{m})`$;
- both derive $`\kappa^{n,m}_{i} = H_{\mathbf K}(z | K^{n}_{i})`$, with $`H_{\mathbf K}`$ the Hash of Common Cryptographic Components with the domain separation tag `b"BlendLayerKey"`.

```python
def layer_key(shared_secret: bytes, signing_public_key: Ed25519PublicKey) -> SharedKey:
    return Blake2b.hash256(b"BlendLayerKey" + shared_secret + signing_public_key)
```

`derive_shared_keys` takes the KEM keys of the selected nodes and returns the ciphertexts with the shared keys.

```diff
-        encryption_private_key = keypair.signing_private_key.derive_x25519()
-        blend_node_encryption_public_key = blend_node_signing_public_key.derive_x25519()
-        shared_key = diffie_hellman(encryption_private_key, blend_node_encryption_public_key)
-        shared_keys.append(shared_key)
+        shared_secret, kem_ciphertext = XWing.Encapsulate(kem_key)
+        shared_keys.append(layer_key(shared_secret, keypair.signing_public_key))
+        kem_ciphertexts.append(kem_ciphertext)
```

Every use of the shared key after its derivation is unchanged: the payload key stream, the header key stream and the reconstructable blending headers.

The appendix gains a test vector of `layer_key`, with the shared secret of the first test vector of the X-Wing draft. The Header Key Stream vector takes that layer key as its shared key: the key stream of the reconstructed blending header is the bytes $`[4227,~5636)`$ of the 5636-byte key stream.

## 3. `kem_key` in the declaration (Service Declaration Protocol, Mantle, Mantle Transaction Encoding)

A declaration carries `kem_key`, the X-Wing encapsulation key of the validator, 1216 bytes. `DeclarationInfo` stores a copy. The declarations of the Genesis Mantle Transaction carry the field as every declaration does.

```diff
 class DeclarationMessage:
     # ... unchanged fields elided
     zk_id: ZkPublicKey
+    kem_key: KemKey
     note_pk: ZkPublicKey
```

```diff
-SDPDeclare    = ServiceType Locators ProviderId ZkId NotePk NoteStakePk Inputs CommitmentRoot Value
+SDPDeclare    = ServiceType Locators ProviderId ZkId KemKey NotePk NoteStakePk Inputs CommitmentRoot Value
+KemKey        = 1216BYTE      ; X-Wing encapsulation key
```

A declaration is valid only if its `kem_key` passes the encapsulation key check of X-Wing (§4). A sender selects nodes without regard to their keys, so it cannot avoid a node whose key it cannot encapsulate to. `SDP_DECLARE` validation gains the check as step 3.

The key has no uniqueness rule. A node that declares the key of another node gives that node the layers sent to itself.

The `SDP_DECLARE` row of the Operation Id vectors and the transaction with one of each operation are regenerated, with the encapsulation key of the first test vector of the X-Wing draft as `kem_key`. The `SDPDeclare` leaf, the transaction Merkle root, the two body roots and the block ID of the Cryptarchia Protocol follow from them. The computations reproduce every vector published before the change.

## 4. X-Wing (Common Cryptographic Components)

A new section, Key Encapsulation Mechanisms, defines X-Wing by reference to revision 11 of its Internet-Draft:

- encapsulation key 1216 bytes, decapsulation key 32 bytes, ciphertext 1120 bytes, shared secret 32 bytes;
- `GenerateKeyPair`, `Encapsulate` and `Decapsulate` as the draft defines them;
- `CheckEncapsulationKey`: the first 1184 bytes of the key pass the encapsulation key check of ML-KEM-768 (FIPS 203, Section 7.2), and the X25519 public key is not a point of small order. The draft has no second check: its X25519 returns the all-zero value for such a point. X25519 of AWS-LC returns an error there and `x25519-dalek` returns the all-zero value, so implementations would disagree on such a key;
- `Decapsulate` fails on a ciphertext whose X25519 public key is a point of small order, for the same reason, and returns a shared secret for every other 1120-byte input. The rejection depends on the ciphertext alone, so it is the same at every node;
- an implementation may keep the expanded decapsulation key in memory between decapsulations (Section 5.5.1 of the draft).

## 5. Node keys (Key Types and Generation)

- The Non-ephemeral Encryption Key and the Ephemeral Encryption Key are removed, and `derive_x25519` with them.
- The Non-ephemeral KEM Key (NKK) is added: an X-Wing key pair, generated independently of the Non-ephemeral Signing Key. Its encapsulation key is the `kem_key` of the declaration.
- The Non-ephemeral Signing Key authenticates the node on the network level and derives no other key.

## 6. Sizes (Blend Protocol)

- A hop takes 1409 bytes in place of 289, and the encapsulation of 3 hops 4483 bytes in place of 1123: ≈ 25.2% of `Max_Payload_Length` in place of ≈ 6.3%.
- An encapsulated message is 22243 bytes in place of 18883.
- The two figures computed from that size follow: 22.1 Mbit/s read in a round, and 0.18 s for one message over a 1 Mbit/s link. `T_E` stays one round.

# Implementation

- [ ]  Add X-Wing, revision 11 of the draft, to the node and pass the test vectors of the draft.
- [ ]  Generate and store the Non-ephemeral KEM Key of a node, apart from its `provider_id` key, and keep its expanded form in memory.
- [ ]  Add `kem_key` to `DeclarationMessage`, `DeclarationInfo`, the `SDPDeclare` encoding and the genesis declarations, and reject a declaration whose key fails `CheckEncapsulationKey`.
- [ ]  Add `kem_ciphertext` to the blending header, mask the header key stream at position 1, and derive the layer key under `BlendLayerKey`.
- [ ]  Remove the conversion of Ed25519 keys to X25519 from the message path.
- [ ]  Measure `SDP_DECLARE` with the key check and update `EXECUTION_SDP_DECLARE_GAS` if it moves.
- [ ]  Add tests: a round trip for every number of layers up to $`\beta_{max}`$; a node that is not the receiver fails; an altered ciphertext fails the relay check; at every hop, the ciphertexts of the layers still to come do not appear in the message; a declaration with a key that fails the check is rejected, for the ML-KEM-768 part and for each X25519 point of small order; a ciphertext with an X25519 point of small order fails decapsulation; the `SDP_DECLARE` vectors, the layer key vector and the header key stream vector of the specification.
- [ ]  Verify the implementation matches this specification.

# Affected Specifications

| Specification | Status | Note |
| --- | --- | --- |
| [Message Encapsulation Mechanism](../message-encapsulation.md) | Modified | Revision 1.7.0: layer key and its test vector, ciphertext in the blending header, key stream |
| [Message Formatting](../message-formatting.md) | Modified | Revision 1.3.0: `kem_ciphertext` field |
| [Blend Protocol](../blend-protocol.md) | Modified | Revision 1.14.0: blending header field and sizes |
| [Key Types and Generation](../key-types-and-generation.md) | Modified | Revision 1.2.0: NKK in place of NEK and EEK, `derive_x25519` removed |
| [Service Declaration Protocol](../bedrock-service-declaration-protocol.md) | Modified | Revision 1.13.0: `kem_key`, its check, `SDP_DECLARE` validation and `DeclarationInfo` |
| [Mantle Transaction Encoding](../bedrock-mantle-encoding.md) | Modified | Revision 2.3.0: `KemKey` in `SDPDeclare` |
| [Mantle](../bedrock-mantle.md) | Modified | Revision 2.1.2: `SDP_DECLARE` vectors |
| [Cryptarchia Protocol](../cryptarchia-protocol.md) | Modified | Revision 1.6.1: vectors that hash the `SDPDeclare` encoding |
| [Common Cryptographic Components](../common-cryptographic-components.md) | Modified | Revision 1.6.0: X-Wing |
| [Genesis Block](../bedrock-genesis-block.md) | Modified | Revision 1.7.0: `kem_key` in the Blend declarations |
