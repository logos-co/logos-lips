# [RFC] Mantle-Encoding: Align twelve specification details with the node

**Motivation and proposal:** [PR #587](https://github.com/logos-co/logos-lips/pull/587)

## Change log

| **Revision** | **Description** | **Date** |
| --- | --- | --- |
| v1 | Initial RFC | 2026-12-03 |

## Reviewer Orientation

Read the PR's Motivation first. The twelve changes are independent; each has one subsection in [Discussion](#discussion) and one in [Details](#details), under the same name. No code changes: the node already follows every rule written here, or no implementation depends on the text.

| # | Priority | Document / Change | What to look for |
| --- | --- | --- | --- |
| 1 | Critical | **Start here**: [Poseidon2 width](#1-poseidon2-width), [Common Cryptographic Components](#affected-specifications) | width 3, rate 1, capacity 2 against the three-zero state and the test values |
| 2 | Critical | **Start here**: [Groth16 proof points](#2-groth16-proof-points), [Mantle Transaction Encoding](#affected-specifications) | curve and subgroup check of `pi_a`, `pi_b`, `pi_c`; a failing proof is invalid |
| 3 | Critical | [Epoch nonce](#3-epoch-nonce), [Cryptarchia Protocol](#affected-specifications) | the four field elements, their order, the hash mode |
| 4 | Critical | [Transaction Merkle root](#4-transaction-merkle-root), [Cryptarchia Protocol](#affected-specifications) and [Block Construction, Validation and Execution](#affected-specifications) | node hash with no tag, padding, empty root; the depth argument of the annex |
| 5 | High | [X25519 keys of Blend](#5-x25519-keys-of-blend), [Key Types and Generation](#affected-specifications) and [Message Encapsulation Mechanism](#affected-specifications) | private and public conversions agree; the sender converts the recipient key |
| 6 | High | [Checkpoint transport](#6-checkpoint-transport), [Cryptarchia Bootstrapping & Synchronization](#affected-specifications) | HTTPS only, certificate validation, renamed anchor |
| 7 | High | [Message encoding bounds](#7-message-encoding-bounds), [Network Wire Format](#affected-specifications) | bincode configuration; rejection before allocation |
| 8 | Medium | [AutoNAT probes](#8-autonat-probes), [P2P Nat Solution](#affected-specifications) | one server per probe, chosen at random; what decides a probe |
| 9 | Medium | [Trusted setup sizing](#9-trusted-setup-sizing), [Trusted Setup Ceremony](#affected-specifications) | Phase 1 sizes for `2^k` constraints; `n`, `m` and the annex agree |
| 10 | Medium | [Blend cover messages](#10-blend-cover-messages), [Blend Protocol](#affected-specifications) | one cover message per data message carrying a proposal |
| 11 | Low | [Channel deposits](#11-channel-deposits), [Mantle Channels](#affected-specifications) | skim: the deposit paragraph |
| 12 | Low | [Validated peer lists](#12-validated-peer-lists), [P2P Network Bootstrapping](#affected-specifications) | skim: one word |

# Discussion

## Poseidon2 width

The width is the number of field elements of the Poseidon2 state, and every `zkhash` depends on it: note commitments, nullifiers, Merkle trees, the epoch nonce, and the Proof of Leadership and Proof of Quota tickets. The node permutes a state of three elements, `Poseidon2Hasher` in `zk/poseidon2/src/hasher.rs` (`state: [Fr; 3]`, `Poseidon2ParamsBn3`), absorbing each input into the first element. The circuits instantiate `PoseidonSponge(3, 2, n, 1)` in `hash_bn/poseidon2_hash.circom`. The hash mode value of `[0]` in the node tests, `0x1fed118d...7b23`, is the first test value of Common Cryptographic Components. Width 3 with rate 1 leaves a capacity of 2.

## Groth16 proof points

The soundness of Groth16 is proved for points of $`\mathbb{G}_1`$ and $`\mathbb{G}_2`$. On BN254, $`\mathbb{G}_1`$ is the whole curve (cofactor 1), so a point on it is in the group. The twist curve of $`\mathbb{G}_2`$ has a large cofactor, so a decompressed `pi_b` can lie on the curve and outside $`\mathbb{G}_2`$. The rule is the one already required for the points of an STF verification key.

The node applies it. `Proof::try_from(&CompressedProof)` in `zk/groth16/src/proof/mod.rs` decompresses each point with arkworks `deserialize_compressed`, which checks that the point is on its curve and in its prime-order subgroup, and rejects the point at infinity.

Cost: one subgroup check of `pi_b` per proof verified, which arkworks runs as part of the decompression the node performs anyway.

## Epoch nonce

The node computes the nonce in `update_nonce` (`ledger/src/cryptarchia/mod.rs`) as Poseidon2 in hash mode over four field elements in this order: `fr_from_bytes(b"EPOCH_NONCE_V1")` (`zk/groth16/src/lib.rs`, little-endian, below the modulus), the parent nonce, the entropy contribution, and `Fr::from(slot as u64)`. The specification writes it in the `FiniteField(..., byte_order="little", modulus= p)` form of the other `zkhash` separators. The slot is below `2^64`, so its reduction modulo `p` changes nothing.

## Transaction Merkle root

`calculate_transactions_root` in `core/src/utils/merkle.rs` hashes each node as BLAKE2b-256 (`Hasher` in `core/src/crypto.rs`) of the concatenation of its children, with no tag, pads the leaves with all-zero leaves up to the next power of two, and pads an empty list to one zero leaf, so its root is 32 zero bytes and a single leaf is its own root. The 13-leaf test vector of Cryptarchia is reproduced by this construction.

The nodes carry no tag, so the number of leaves alone does not fix the depth: the root of `[a, b, c, d]` is also the root of `[hash(a || b), hash(c || d)]`. The depth is bound because every leaf is a `mantle_txhash`, hashed under `MANTLE_TXHASH_V1`, and reconstruction accepts only leaves that are the hashes of real transactions. Cost: the binding rests on the leaves. A later change that puts an untagged value in a leaf would need a node tag, and the annex says so.

## X25519 keys of Blend

The node derives both keys in `kms/keys/src/keys/ed25519/`. A private key becomes `SigningKey::to_scalar_bytes()`, the first 32 bytes of SHA-512 of the seed (`private.rs`), which `x25519-dalek` clamps when it uses the scalar. A public key becomes `VerifyingKey::to_montgomery()`, the u-coordinate `(1 + y) / (1 - y)` (`public.rs`); the `PublicKey` type that holds the keys of other nodes rejects small-order keys (`is_weak`). The sender converts the Ed25519 public key of each selected node (`EncapsulationInput::new` in `blend/message/src/input.rs`), and the recipient converts the ESK public key of the message (`blend/message/src/encap/validated.rs`).

RFC 8032 and RFC 7748 clamp a scalar the same way, so the public key derived from a private key equals the converted public key, and both sides of the exchange compute the same secret. Rejecting small-order keys keeps every exchange contributory: a small-order key would give a shared secret that does not depend on the private key of the other side. Cost: one key pair serves both to sign and to exchange keys, a reuse that RFC 8032 and RFC 7748 allow and the node already makes.

## Checkpoint transport

No block header commits to the ledger state, so the node cannot check the state a provider returns. Its trust in the provider is sound only if the response comes from the provider. HTTPS with a certificate that validates gives that: a party on the network path can no longer alter the response. Cost: the provider needs a certificate the node validates, and the trust extends to the certificate authorities the node accepts. The node has no checkpoint client yet (`services/chain/chain-service/src/bootstrap/state.rs` refers to it as future work), so the rule binds the client when it is written.

## Message encoding bounds

`binary-codec/src/bincode/config.rs` configures bincode 1.3.3 with little-endian, fixed-width integers and rejection of trailing bytes. Each message type declares its maximum encoded size (`BoundedSerializeOp`, `binary-codec/src/bincode/mod.rs`), for example the Cryptarchia sync messages in `consensus/cryptarchia-sync/src/libp2p/messages.rs`. Reading from a byte slice, bincode 1.x checks a byte string against the bytes remaining before copying it, and preallocates at most 1 MiB for a sequence whatever its length prefix (serde's `size_hint::cautious`), failing once the bytes run out, so a short message cannot make the decoder allocate for a large declared length. Cost: the wire format is tied to the bincode 1.x encoding.

## AutoNAT probes

The node uses the AutoNAT v2 client of `libp2p-autonat` 0.16 behind the state machine in `libp2p/src/behaviour/nat/state_machine/`. For each address it tests, the client picks one server uniformly at random among the peers it has dialed that support the dial-request protocol (`random_autonat_server`). The probe succeeds only when the server reports the address reachable and the client received the dial-back with the nonce of the probe. It fails when the server reports a failed dial or dial-back. A timeout, a rejected or refused request, or a server error leaves the address untested, and the client probes it again. The state machine follows each result: `ExternalAddressConfirmed` makes the node Public (`transitions/test_if_public.rs`), and `AutonatClientTestFailed` for the confirmed address ends Public status (`transitions/public.rs`, `transitions/mapped_public.rs`).

The node follows one probe, so detection takes one round trip per address. A server cannot fake a success, since success needs the dial-back nonce. Cost: a single dishonest server can fail a probe. If it is drawn for the probe of a Public node, the node loses Public status, tries a port mapping, and ends Private if the mapping fails, until a restart condition of Network Monitoring holds. An attacker that holds a share `s` of the AutoNAT servers a node has dialed decides each probe of that node with probability `s`.

## Trusted setup sizing

A Groth16 proving key over a domain of `2^k` points holds the circuit polynomials, of degree at most `2^k - 1`, evaluated at tau in G2 and, multiplied by alpha and beta, in G1. The quotient times the vanishing polynomial has degree at most `2^(k+1) - 2`, which sets the highest power of tau in G1. These are the sizes Powers-of-Tau files carry: a snarkjs `.ptau` file of power `k` holds `2^(k+1) - 1` tau powers in G1, `2^k` in G2, `2^k` alpha-tau and beta-tau powers in G1, and `[beta]_2`. The protocol steps keep their `n` and `m` notation, with `n = 2^(k+1) - 2` and `m = 2^k - 1`, and the annex builds `n + 1` and `m + 1` elements. No node code depends on this document; the ceremony tooling does. Cost: the CRS for `2^k` constraints holds about `4 * 2^k` points of G1 and `2^k` points of G2, which every participant downloads, updates and uploads.

## Blend cover messages

A block proposal is sent as `1 + R_D` data messages, two with `R_D = 1`. The node queues `data_replication_factor + 1` copies of each proposal and, for each copy it generates, calls `queue_data_message_and_skip_cover_message`, which drops one unreleased cover message (`services/blend/src/core/mod.rs`). Each generated data message carrying a proposal then takes the place of one cover message, so the number of messages a node generates does not depend on how many slots it wins. Motivations and Releasing state the rule per data message.

## Channel deposits

The paragraph states what the ledger guarantees a depositor, that the holder of each deposit output withdraws it alone, and what a channel sees of a withdrawal, a nullifier it cannot link to a commitment without the key of the holder. No implementation depends on it.

## Validated peer lists

No specification defines a validation of the peer lists a bootstrap node returns, and the node applies none, so the step names none.

# Details

## 1. Poseidon2 width

[Common Cryptographic Components, Poseidon2](../common-cryptographic-components.md#poseidon2-zk-friendly-hash-function):

```diff
+- The width = 3, the number of field elements of the state.
 - The rate = 1.
-- The capacity = 3.
+- The capacity = 2.
```

## 2. Groth16 proof points

[Mantle Transaction Encoding, Common Structures](../bedrock-mantle-encoding.md#common-structures), after "A `Groth16Proof` is decompressed only when it is verified": every decompressed point of the proof, `pi_a`, `pi_b` and `pi_c`, MUST lie on its curve and in its prime-order subgroup, as the points of a verification key must ([ZONE_CREATE](../bedrock-mantle-zones.md#zone_create)), and a proof failing this check is invalid. $`\mathbb{G}_1`$ has cofactor 1, so the curve check suffices for `pi_a` and `pi_c`, while `pi_b` must also lie in $`\mathbb{G}_2`$.

## 3. Epoch nonce

[Cryptarchia Protocol, Epoch Nonce](../cryptarchia-protocol.md#epoch-nonce):

```python
eta_B = zkhash(FiniteField(b"EPOCH_NONCE_V1", byte_order="little", modulus= p),
               eta_parent, rho_LEAD, FiniteField(sl, byte_order="little", modulus= p))
```

`zkhash` is Poseidon2 in hash mode over these four field elements in this order.

## 4. Transaction Merkle root

[Cryptarchia Protocol, Block Header Validation](../cryptarchia-protocol.md#block-header-validation), step 4: `merkle_root` is the root of the Merkle tree whose leaves are the transaction hashes in the order of the block, padded to the next power of two with all-zero 32-byte leaves. A node is BLAKE2b-256(left || right), with no tag. A single leaf is its own root, and the root of an empty list is 32 zero bytes.

[Block Construction, Validation and Execution, annex Why `body_root` alone binds the reference list](../bedrock-block-construction.md#why-body_root-alone-binds-the-reference-list), item 1: the depth of the tree is bound because every leaf is a `mantle_txhash`, hashed under `MANTLE_TXHASH_V1`, while an inner node hashes 64 bytes of two digests, so a leaf equal to an inner node needs a BLAKE2b collision. This holds only while every leaf is such a tagged hash.

## 5. X25519 keys of Blend

[Key Types and Generation](../key-types-and-generation.md#x25519-key-derivation) gains X25519 Key Derivation, which defines `derive_x25519`:

- a private key: the first 32 bytes of SHA-512 of the 32-byte seed (RFC 8032 §5.1.5), clamped by X25519 (RFC 7748 §5);
- a public key: the Montgomery u-coordinate `(1 + y) / (1 - y)` of its Edwards point, 32 little-endian bytes; a small-order key is rejected.

The NEK and EEK sections derive their key pairs with it and state which side uses which key. [Message Encapsulation Mechanism](../message-encapsulation.md#keys-and-proof-generation), `derive_shared_keys`:

```diff
-            encryption_private_key = signing_private_key.derive_x25519()
-            blend_node_encryption_public_key = blend_node_signing_public_key
+            encryption_private_key = keypair.signing_private_key.derive_x25519()
+            blend_node_encryption_public_key = blend_node_signing_public_key.derive_x25519()
```

## 6. Checkpoint transport

[Cryptarchia Bootstrapping & Synchronization, Bootstrapping from Checkpoint](../cryptarchia-bootstr-sync.md#bootstrapping-from-checkpoint): the provider exposes an HTTPS endpoint, at an address the node operator configures; the node fetches the checkpoint only over HTTPS and rejects the response if the certificate of the provider does not validate. The heading Checkpoint Provider HTTP API becomes [Checkpoint Provider HTTPS API](../cryptarchia-bootstr-sync.md#checkpoint-provider-https-api), and its one link follows.

## 7. Message encoding bounds

[Network Wire Format, Encoding and Decoding](../network-wire-format.md#encoding-and-decoding): "Messages use bincode 1.x with little-endian fixed-width integers and no trailing bytes. Each protocol bounds the size of its messages, and a decoder rejects a message larger than that bound, or one whose length prefix exceeds the bytes remaining, before allocating for it."

## 8. AutoNAT probes

[P2P Nat Solution, Phase 1: NAT Detection](../p2p-nat-solution.md#phase-1-nat-detection): an AutoNAT probe tests one address with one server, chosen uniformly at random among the peers the node has dialed that support `/libp2p/autonat/2/dial-request`. It succeeds when the server reports the address reachable and the node received the dial-back with the nonce of the probe, and fails when the server reports a failed dial or dial-back. A timeout, a rejection, a refusal or a server error decides nothing, and the node probes again. The node follows a single probe: one success confirms an address, one failure of the confirmed address of a Public node ends its Public status.

Phase 3 restarts a Public node when an AutoNAT probe of its confirmed address fails, and the diagrams drop "or Timeout" from the AutoNAT outcomes.

## 9. Trusted setup sizing

[Trusted Setup Ceremony, Step 1](../trusted-setup-ceremony.md#step-1-initialization-coordinator): the initialized CRS holds $`[\tau^j]_1`$ for $`0 \le j \le n`$ and $`[\tau^j]_2`$ for $`0 \le j \le m`$. For Groth16 circuits of up to $`2^k`$ constraints, $`n = 2^{k+1} - 2`$, $`m = 2^k - 1`$, and the CRS also holds $`[\alpha\tau^j]_1`$ and $`[\beta\tau^j]_1`$ for $`0 \le j \le 2^k - 1`$ and $`[\beta]_2`$. The NTT note, the overview of the two phases (alpha and beta enter in Phase 1, gamma and delta in Phase 2) and the annex use the same `n` and `m`:

```diff
-#   - n: Max degree of polynomials to support (e.g., #constraints in Groth16)
-#   - m: Usually 1
+#   - n: Highest power of tau in G1 (2^(k+1) - 2 for Groth16 circuits of up to 2^k constraints)
+#   - m: Highest power of tau in G2 (2^k - 1 for Groth16 circuits of up to 2^k constraints)
 # ...
-    crs_G1 = [(1 ** j) * G1 for j in range(n)] # [1]_1, [1]_1, ..., [1]_1
-    crs_G2 = [(1 ** k) * G2 for k in range(m)] # [1]_2, [1]_2
+    crs_G1 = [(1 ** j) * G1 for j in range(n + 1)] # [1]_1, [1]_1, ..., [1]_1
+    crs_G2 = [(1 ** k) * G2 for k in range(m + 1)] # [1]_2, [1]_2, ..., [1]_2
```

## 10. Blend cover messages

[Blend Protocol, Motivations](../blend-protocol.md): "for every data message carrying a block proposal a node generates it must generate one less cover message", as in [Releasing](../blend-protocol.md#releasing).

## 11. Channel deposits

[Mantle Channels, CHANNEL_DEPOSIT](../bedrock-mantle-channels.md#channel_deposit): "A deposit creates its outputs under the keys its depositor chooses, and the holder of each output withdraws it alone. A withdrawal shows only a nullifier, which a channel cannot link to a commitment without the key of the holder."

## 12. Validated peer lists

[P2P Network Bootstrapping](../p2p-network-bootstrapping.md), step 3: "Requests and receive peer lists from bootstrap nodes."

## Chores

- Cryptarchia Protocol: the dash in the `serialize` sentence of step 4 is a colon.

# Implementation

- [ ] No implementation change: the node already follows every rule above (see [Discussion](#discussion)), and no implementation depends on the deposit paragraph, the bootstrapping step or the trusted setup sizing.
- [ ] Add a node test that `Proof::try_from(&CompressedProof)` (`zk/groth16/src/proof/mod.rs`) rejects a proof whose `pi_b` decompresses to a point on the twist curve outside $`\mathbb{G}_2`$.
- [ ] Verify the implementation matches this specification.

# Affected Specifications

| Specification | Status | Note |
| --- | --- | --- |
| [Common Cryptographic Components](../common-cryptographic-components.md) | Modified | Revision 1.4.2 |
| [Mantle Transaction Encoding](../bedrock-mantle-encoding.md) | Modified | Revision 2.1.1 |
| [Cryptarchia Protocol](../cryptarchia-protocol.md) | Modified | Revision 1.3.3 |
| [Block Construction, Validation and Execution](../bedrock-block-construction.md) | Modified | Revision 1.5.1 |
| [Key Types and Generation](../key-types-and-generation.md) | Modified | Revision 1.1.3 |
| [Message Encapsulation Mechanism](../message-encapsulation.md) | Modified | Revision 1.3.1 |
| [Cryptarchia Bootstrapping & Synchronization](../cryptarchia-bootstr-sync.md) | Modified | Revision 1.0.5 |
| [Network Wire Format](../network-wire-format.md) | Modified | Revision 1.0.3 |
| [P2P Nat Solution](../p2p-nat-solution.md) | Modified | Revision 1.0.2 |
| [Trusted Setup Ceremony](../trusted-setup-ceremony.md) | Modified | Revision 1.0.2 |
| [Blend Protocol](../blend-protocol.md) | Modified | Revision 1.8.3 |
| [Mantle Channels](../bedrock-mantle-channels.md) | Modified | Revision 1.1.1 |
| [P2P Network Bootstrapping](../p2p-network-bootstrapping.md) | Modified | Revision 1.0.2 |
