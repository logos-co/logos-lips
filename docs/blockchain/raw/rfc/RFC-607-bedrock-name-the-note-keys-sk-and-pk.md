# [RFC] Bedrock: Name the note keys `_sk` and `_pk`

**Motivation and proposal:** [PR #607](https://github.com/logos-co/logos-lips/pull/607)

## Change log

| **Revision** | **Description** | **Date** |
| --- | --- | --- |
| v1 | Initial RFC | 2026-12-16 |
| v2 | Synced with master: the Block Construction row becomes 1.10.1. | 2026-12-22 |

## Reviewer Orientation

Read the PR's Motivation first. This is a rename: no encoding, hash, circuit, constraint or validation rule changes, so the review question is whether the names are the right ones and whether any occurrence was missed.

| # | Priority | Document / Change | What to look for |
| --- | --- | --- | --- |
| 1 | Medium | **Start here**: [Mantle](../bedrock-mantle.md#keys), [the key chain](#1-the-key-chain) | `spend_sk → nf_sk → spend_pk` and `stake_sk → stake_pk` in the Keys section, the `Note` fields and the ZkTransfer witness |
| 2 | Medium | [Proof of Leadership](../cryptarchia-proof-of-leadership.md#zero-knowledge-proof-statement), [Proof of Quota](../proof-of-quota.md), [the proofs](#2-the-proofs) | the witness names; the circuits keep their inputs and order |
| 3 | Low | [SDP](../bedrock-service-declaration-protocol.md), [Mantle Transaction Encoding](../bedrock-mantle-encoding.md#sdp-operations), [the declaration](#3-the-service-note-of-a-declaration) | `note_spend_pk` and the `NoteSpendPk` production, same bytes |
| 4 | Low | the remaining documents in [Other documents](#4-other-documents) | skim |

# Discussion

## Why

The specifications name the keys of a note three ways at once:

- **Secrets** take a short `_sk` suffix: `spending_sk`, `nf_sk`, `staking_sk`.
- **Public keys** are spelled out in Mantle, in the `Note` fields and the Keys section: `public_key`, `stake_public_key`, and `reward_public_key` in the Proof of Leadership. But the ZkTransfer circuit of the same document writes `inputs_pk`, `outputs_pk` and `inputs_stake_pk`, the Proof of Leadership circuit `pk` and `stake_pk`, the Wallet Technical Standard `pk` and `stake_pk`, and the SDP `note_pk` and `note_stake_pk`.
- **Prefixes** disagree within a pair: the staking secret is `staking_sk` and its public key `stake_public_key` or `stake_pk`.

A reader following one key across Mantle, the proofs and the wallet meets up to three names for it, and nothing in the name says which secret a public key belongs to: `public_key` and `pk` derive from `nf_sk`, itself derived from the spending secret, while `stake_pk` derives from the staking secret.

## The convention

Every key of a note is named by its role and its kind, `<role>_sk` or `<role>_pk`, and a secret and the public key it derives share their role:

```text
spend_sk ──► nf_sk ──► spend_pk
stake_sk ──────────► stake_pk
```

- `spend_sk` (was `spending_sk`) is the spending secret key; it derives `nf_sk`, which derives `spend_pk` (was `public_key`, `pk`).
- `stake_sk` (was `staking_sk`) derives `stake_pk` (was `stake_public_key`; already `stake_pk` in the circuits).
- `nf_sk` keeps its name: it is the nullifier secret key, between the two.
- A prefix naming whose key it is comes first and keeps the role: `inputs_spend_sk`, `outputs_spend_pk`, `reward_spend_pk`, `reward_stake_pk`, `note_spend_pk`, `note_stake_pk`, `pol_nf_sk`, `pol_stake_sk`.

`spend_pk` rather than a bare `pk` says which secret the key comes from, and pairs with `stake_pk`, since a note carries both.

## What stays

- **Prose.** "Spending secret key", "staking secret key", "public key" and "staking key" stay as they are: they read as English and the code names follow them.
- **Types and constants.** `ZkPublicKey`, `ZkSecretKey`, `PK0` and `NF_SK0` keep their names. `PK0` is the public key of the spending secret `0`; renaming it `SPEND_PK0` is left to review.
- **Other keys.** The Blend keys of Message Encapsulation and Message Formatting (`signing_public_key`, `blend_node_signing_public_key`, `blend_node_encryption_public_key`, which RFC-587 aligned with the node), the `core_sk` of the Proof of Quota, the proving key `pk` of the trusted setup and the LEZ keys are not note keys and keep their names.
- **History.** Revision-history rows, past RFCs and deprecated documents keep the names they were written with.

## Compatibility

Nothing a node computes or sends changes: the renamed fields are witness, payload and pseudocode names, and the encoding renames one production, `NotePk`, without changing its bytes or its place. Implementations need no change; they may follow the names.

# Details

## 1. The key chain

[Mantle](../bedrock-mantle.md#keys):

```diff
 class Note:
     value: TokenValue
     nonce: NoteNonce
-    public_key: ZkPublicKey
-    stake_public_key: ZkPublicKey
+    spend_pk: ZkPublicKey
+    stake_pk: ZkPublicKey

-nf_sk = zkhash(NF_KDF_V1, spending_sk)
-public_key = zkhash(KDF, nf_sk)
-stake_public_key = zkhash(KDF, staking_sk)
+nf_sk = zkhash(NF_KDF_V1, spend_sk)
+spend_pk = zkhash(KDF, nf_sk)
+stake_pk = zkhash(KDF, stake_sk)
```

- `derive_note_nonce` takes `spend_pk`, and `derive_note_commitment` hashes `note.spend_pk` and `note.stake_pk`.
- The ZkTransfer witness takes `inputs_spend_sk` and `outputs_spend_pk`, and the constraints name `inputs_spend_pk`.
- A service note is created under the declaration's `note_spend_pk` and `note_stake_pk`.
- Mantle is revision 2.1.2.

## 2. The proofs

- [Proof of Leadership](../cryptarchia-proof-of-leadership.md#zero-knowledge-proof-statement): the witness takes `stake_sk` and `reward_spend_pk`, and the constraints derive `spend_pk` and `stake_pk`. The public signals and the circuit do not change. Revision 1.3.1.
- [Proof of Quota](../proof-of-quota.md): the leader branch takes `pol_nf_sk` and `pol_stake_sk`. Revision 1.5.1.
- [Common Cryptographic Components](../common-cryptographic-components.md): the nullifier key derivation reads `zkhash(NF_KDF_V1, spend_sk)`. Revision 1.4.3.

## 3. The service note of a declaration

- [Service Declaration Protocol](../bedrock-service-declaration-protocol.md): `DeclarationMessage` and `DeclarationInfo` carry `note_spend_pk`, and the service note is created with `spend_pk = note_spend_pk` and `stake_pk = note_stake_pk`. Revision 1.12.1.
- [Mantle Transaction Encoding](../bedrock-mantle-encoding.md#sdp-operations): `SDPDeclare = ServiceType Locators ProviderId ZkId NoteSpendPk NoteStakePk Inputs CommitmentRoot Value`. Revision 2.2.3.
- [Service Reward Distribution](../bedrock-service-reward-distribution.md): the reward notes go to `note_spend_pk` and `note_stake_pk`. Revision 1.6.1.

## 4. Other documents

- [Mantle ZK Channels](../bedrock-mantle-zk-channels.md): the deposit note sets `spend_pk=PK0` and `stake_pk=0`. Revision 1.0.1.
- [Block Construction](../bedrock-block-construction.md): the leader reward note is created under `reward_spend_pk` and `reward_stake_pk`. Revision 1.10.1.
- [Genesis Block](../bedrock-genesis-block.md): the initial notes are created under `spend_pk`, and the Genesis declarations name `note_spend_pk = NOTE_SPEND_PK_0`. Revision 1.6.1.
- [Proof of Work](../proof-of-work.md): `ClaimPowRewardOp.spend_pk` is the key the reward note is paid to. Revision 1.4.2.
- [Wallet Technical Standard](../wallet-technical-standard.md): the Keys and Staking Keys sections use the new names. Revision 1.3.1.

## Chores

- Revision-history rows added to every edited specification.
- Code comments realigned where a renamed field changed their column.

# Implementation

- [ ] None required: no encoding, hash or circuit changes.
- [ ] Optionally, follow the names in the node and in `logos-blockchain-circuits`.

# Affected Specifications

| Specification | Status | Note |
| --- | --- | --- |
| [Mantle](../bedrock-mantle.md) | Modified | Revision 2.1.2 |
| [Mantle ZK Channels](../bedrock-mantle-zk-channels.md) | Modified | Revision 1.0.1 |
| [Mantle Transaction Encoding](../bedrock-mantle-encoding.md) | Modified | Revision 2.2.3 |
| [Proof of Leadership](../cryptarchia-proof-of-leadership.md) | Modified | Revision 1.3.1 |
| [Proof of Quota](../proof-of-quota.md) | Modified | Revision 1.5.1 |
| [Block Construction](../bedrock-block-construction.md) | Modified | Revision 1.10.1 |
| [Genesis Block](../bedrock-genesis-block.md) | Modified | Revision 1.6.1 |
| [Proof of Work](../proof-of-work.md) | Modified | Revision 1.4.2 |
| [Service Declaration Protocol](../bedrock-service-declaration-protocol.md) | Modified | Revision 1.12.1 |
| [Service Reward Distribution](../bedrock-service-reward-distribution.md) | Modified | Revision 1.6.1 |
| [Wallet Technical Standard](../wallet-technical-standard.md) | Modified | Revision 1.3.1 |
| [Common Cryptographic Components](../common-cryptographic-components.md) | Modified | Revision 1.4.3 |
