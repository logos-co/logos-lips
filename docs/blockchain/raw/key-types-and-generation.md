# KEY-TYPES-AND-GENERATION

| Field | Value |
| --- | --- |
| Name | Key Types and Generation |
| Slug | 84 |
| Status | raw |
| Category | Standards Track |
| Editor | Mehmet Gonen <mehmet@logos.co> |
| Contributors | Marcin Pawlowski <marcin@logos.co>, Youngjoon Lee <youngjoon@logos.co>, Alexander Mozeika <alexander@logos.co>, Thomas Lavaur <thomas@logos.co>, Álvaro Castro-Castilla <alvaro@logos.co>, Filip Dimitrijevic <filip@logos.co> |

<!-- timeline:start -->

## Timeline

- **2026-05-27** — [`b7602ed`](https://github.com/logos-co/logos-lips/blob/b7602ed8a225d41ca0bfaaa432524dc84d2ded7e/docs/blockchain/raw/key-types-and-generation.md) — chore: move blockchain specs from notion to github
- **2026-05-18** — [`58b5698`](https://github.com/logos-co/logos-lips/blob/58b56988429f4d69a9e10a9fc118725e229e37c5/docs/blockchain/raw/key-types-and-generation.md) — chore(blockchain): migrate contributor emails to @logos.co (#338)
- **2026-01-19** — [`f24e567`](https://github.com/logos-co/logos-lips/blob/f24e567d0b1e10c178bfa0c133495fe83b969b76/docs/blockchain/raw/key-types-and-generation.md) — Chore/updates mdbook (#262)
- **2026-01-16** — [`89f2ea8`](https://github.com/logos-co/logos-lips/blob/89f2ea89fc1d69ab238b63c7e6fb9e4203fd8529/docs/blockchain/raw/key-types-and-generation.md) — Chore/mdbook updates (#258)

<!-- timeline:end -->

# Revision History

| **Version** | **Changes** | **Date** |
| --- | --- | --- |
| 1.0.0 | Initial revision. | 2026-04-09 |
| 1.0.1 | [RFC] Remove Concept of a Session | 2026-06-22 |
| 1.1.0 | Add the Proof of Work Nonce | 2026-08-31 |
| 1.1.1 | The Non-ephemeral Quota Key is a `ZkSecretKey` whose public key is derived as in Mantle | 2026-10-07 |
| 1.1.2 | Links to Mantle point to `bedrock-mantle.md` | 2026-11-25 |
| 1.1.3 | `derive_x25519` derives the X25519 keys of the NEK and the EEK from Ed25519 keys: the clamped first half of SHA-512 of the seed for a private key, the Montgomery u-coordinate for a public key, a public key of small order being rejected | 2026-12-03 |

# Introduction

This document defines the key types used in the Blend protocol and describes the process of generating them.

# Overview

This document ensures that the keys are used and generated in a common manner, which is necessary for making the Blend protocol work. The keys include:

- **Non-ephemeral Quota Key (NQK)** — used for proving that a node is a core node.
- **Non-ephemeral Signing Key (NSK)** — used to authenticate the node on the network level and derive the Non-ephemeral Encryption Key.
- **Ephemeral Signing Key (ESK)** — used for signing Blend messages, one per encapsulation.
- **Proof of Work Nonce (PWN)** — used for proving that a node holds a proof of work solution, one per solution. It is a secret, not a key.
- **Non-ephemeral Encryption Key (NEK)** — used for deriving shared secrets for message encryption.
- **Ephemeral Encryption Key (EEK)** — used for encrypting Blend messages, one per encapsulation.

# Construction

## Non-ephemeral Quota Key

A node generates a Non-ephemeral Quota Key (NQK) that is a `ZkSecretKey`, whose `ZkPublicKey` is derived with the `KDF` derivation of the [Zero Knowledge Transfer Proof (ZkTransfer)](bedrock-mantle.md#zero-knowledge-transfer-proof-zktransfer). The NQK public key is stored on the ledger as the `zk_id` field in the `DeclarationInfo` of the node’s outcome of the participation in the Service Declaration Protocol (SDP — [Service Declaration Protocol](bedrock-service-declaration-protocol.md)).

The NQK is used to prove that the node is part of the set of core nodes as indicated through the SDP.

## Non-ephemeral Signing Key

A node generates a Non-ephemeral Signing Key (NSK) that is a Ed25519 key. The NSK is stored on the ledger as the `provider_id` field in the `DeclarationInfo` of the node’s outcome of the participation in the Service Declaration Protocol (SDP — [Service Declaration Protocol](bedrock-service-declaration-protocol.md)).

The NSK is used to authenticate the node on the network level and to derive Non-ephemeral Encryption Key.

## Ephemeral Signing Key

A node generates Ephemeral Signing Keys (ESK) that are proved to be limited in number by the Proof of Quota (PoQ — [Proof of Quota](proof-of-quota.md)). The PoQ for core nodes requires a valid NQK for the epoch for which the PoQ is generated.

A unique signing key must be generated for every encapsulation as required by the [Message Encapsulation Mechanism](message-encapsulation.md).

The key must not be reused. Otherwise, the messages that reuse the same key can be linked together. The node is responsible for not reusing the key.

## Proof of Work Nonce

The Proof of Work Nonce (PWN) is a scalar field element found by search: the node samples candidates with full entropy until the puzzle ticket derived from the candidate and the epoch nonce falls below the Blend threshold of the epoch, as defined in [Proof of Quota](proof-of-quota.md). It is a private witness of the PoQ circuit, never appears in a message, and is bound to the epoch it was found for.

## Non-ephemeral Encryption Key

A node generates a Non-ephemeral Encryption Key (NEK). It is the X25519 key pair derived from the NSK (Ed25519) with `derive_x25519` ([X25519 Key Derivation](#x25519-key-derivation)). The node derives the NEK private key from its NSK private key, and a sender derives the NEK public key of the node from the NSK public key retrieved from the `provider_id`, which is stored on the ledger when the node executes the SDP protocol.

The NEK key is used for deriving a shared secret (alongside EEK defined below) for the Blend message encapsulation purposes.

## Ephemeral Encryption Key

A node derives an Ephemeral Encryption Key (EEK) pair from the ESK with `derive_x25519` ([X25519 Key Derivation](#x25519-key-derivation)).

A unique encryption key must be generated for every encapsulation as required by the [Message Encapsulation Mechanism](message-encapsulation.md).

The derivation of a shared secret for the encryption of an encapsulated message requires the EEK private key of the sender and the NEK public key of the recipient. The recipient derives the same secret from its NEK private key and the EEK public key, which it derives from the ESK public key the message carries.

The key must not be reused. Otherwise, the messages that reuse the same key can be linked together. The node is responsible for not reusing the key.

## X25519 Key Derivation

`derive_x25519` maps an Ed25519 key to an X25519 key ([RFC 7748](https://datatracker.ietf.org/doc/html/rfc7748)), so that one Ed25519 key pair serves both to sign and to derive shared secrets:

- The X25519 private key of an Ed25519 private key is the first 32 bytes of the SHA-512 hash of its 32-byte seed, the secret scalar of [RFC 8032 §5.1.5](https://datatracker.ietf.org/doc/html/rfc8032#section-5.1.5), which X25519 clamps as [RFC 7748 §5](https://datatracker.ietf.org/doc/html/rfc7748#section-5) defines.
- The X25519 public key of an Ed25519 public key is the u-coordinate $`u = (1 + y) / (1 - y)`$ of the Montgomery point birationally equivalent to the Edwards point $`(x, y)`$ of the key, encoded as 32 little-endian bytes. A public key of small order (its point multiplied by 8 is the neutral element) is rejected and converts to no X25519 key, since a Diffie-Hellman with it gives a shared secret that does not depend on the private key of the other side.

RFC 8032 and RFC 7748 clamp a scalar the same way, so the X25519 public key derived from an Ed25519 private key equals the one converted from its Ed25519 public key, and the sender and the recipient derive the same shared secret.
