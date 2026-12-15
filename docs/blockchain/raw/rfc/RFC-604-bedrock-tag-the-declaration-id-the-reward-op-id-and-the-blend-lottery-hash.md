# [RFC] Bedrock: Tag the declaration ID, the reward op_id and the Blend lottery hash

**Motivation and proposal:** [PR #604](https://github.com/logos-co/logos-lips/pull/604)

## Change log

| **Revision** | **Description** | **Date** |
| --- | --- | --- |
| v1 | Initial RFC | 2026-12-15 |

## Reviewer Orientation

Read the PR's Motivation first. Three BLAKE2b hashes of consensus gain a domain separation tag before their preimage: the `declaration_id`, the `op_id` of the service reward notes and the two digests of the Blend activity-proof lottery. Each changes the value it produces. The lottery section also states the bytes of the blending token it hashes, which the node already uses.

| # | Priority | Document / Change | What to look for |
| --- | --- | --- | --- |
| 1 | Critical | **Start here**: [Service Declaration Protocol](../bedrock-service-declaration-protocol.md#declaration-storage), [details](#1-declaration-id) | the 17-byte tag `DECLARATION_ID_V1` before `service` and `zk_id`, a 50-byte preimage |
| 2 | Critical | [Service Reward Distribution](../bedrock-service-reward-distribution.md#service-reward-distribution), [details](#2-reward-op_id) | the 15-byte tag `REWARD_OP_ID_V1` before `ServiceType` and `epoch_number`, a 20-byte preimage; the recomputed example |
| 3 | Critical | [Blend Protocol](../blend-protocol.md#activity-proof), [details](#3-blend-lottery-hash) | the 28-byte tag `BLENDING_TOKEN_EVALUATION_V1` before both inputs; the 224-byte token; the digest length of $`\epsilon/8`$ bytes; the example |
| 4 | Medium | [Mantle](../bedrock-mantle.md#declaration-id), [details](#4-declaration-id-test-vector) | the recomputed `declaration_id` test vector |

# Discussion

## Source of the change

[logos-blockchain#4322](https://github.com/logos-blockchain/logos-blockchain/pull/4322) (merged as `6e84d08`) moved the last consensus-critical hashes, signatures and the chain sync messages of the node onto its canonical binary codec, and gave a domain tag to each BLAKE2b consensus hash that had none. It listed six specifications to update. This RFC covers those that still apply to this repository's master:

| Change of #4322 | Here |
| --- | --- |
| Domain tag `DECLARATION_ID_V1` for the `declaration_id` | [Section 1](#1-declaration-id) and [Section 4](#4-declaration-id-test-vector). The vector `0x964b84f6…94ce` is the one #4322 gives for the RFC-407 input. |
| Domain tag `REWARD_OP_ID_V1` for the reward `op_id`, whose `ServiceType` becomes one byte | [Section 2](#2-reward-op_id). The one-byte `ServiceType` is already specified, since revision 1.3.1 of Service Reward Distribution. |
| Domain tag `BLENDING_TOKEN_EVALUATION_V1` for the lottery hash, over the canonical encodings of the token and of the epoch randomness | [Section 3](#3-blend-lottery-hash). The encodings keep their bytes, 224 and 32. The specification gave the 32 bytes of the randomness only, and now gives those of the token too. |
| Domain tags `CHANNEL_CONFIG_ID_V1` and `INSCRIPTION_ID_V1` for the channel message IDs | Not here. Since [Mantle Channels](../bedrock-mantle-channels.md) 1.1.0, the tip and the configuration tip of a channel are the `op_id`s of its messages, which already hash `OPERATION_ID_V1` ([`derive_op_id`](../bedrock-mantle.md#note-commitment-and-nullifier)). The node computes a message ID as its `op_id` too. |
| Block ID over the canonical encoding of the header | Not here. Since [RFC-480](RFC-480-mantle-private-utxo-ledger.md), the [Block ID](../cryptarchia-protocol.md#block-id) lists every header field except the proof of leadership. A Groth16 proof can be re-randomized, so hashing the encoded header, proof included, would give one block many IDs. The node's `block_id` follows RFC-480 too. |
| Chain sync messages on the canonical codec | Not here. [logos-co/logos-lips#590](https://github.com/logos-co/logos-lips/pull/590) specifies this exact format, checked byte for byte against the codec fixtures #4322 added. |
| Header signature, fork digest era list and Blend signing body built through the codec | Nothing to change, since #4322 kept their bytes. RFC-480 removed the header signature. |

## Why tag these hashes

The other BLAKE2b hashes of consensus each hash a tag before their input, among them `OPERATION_ID_V1`, `BLOCK_ID_V1`, `BODY_ROOT_V1`, `ERA_DIGEST_V1` and `FORK_DIGEST_V1`. These three did not:

- The `declaration_id` hashed 33 bytes and the reward `op_id` 5 bytes, both with the same unkeyed BLAKE2b-256. They stayed apart from each other and from every Operation identifier only by preimage length. Revision 1.5.1 of Service Reward Distribution named the cost: a later identifier derived from a short untagged preimage would have to take a tag of its own.
- The lottery digests hashed the token and the epoch randomness alone. The epoch randomness is the epoch nonce, a public value of the chain. A tag keeps the lottery digest of a value apart from any other digest of the same bytes.

With a tag, two of these hashes can share a preimage only if they share a tag, so the separation no longer depends on any length. No known attack needs the tags. They make the separation hold by construction, as it does for the other hashes.

## One tag for the two lottery inputs

The lottery takes the Hamming distance between the digest of the token and the digest of the randomness, and compares those two digests with nothing else. One tag is therefore enough. The inputs also differ in length, 224 and 32 bytes, so no token is ever hashed as a randomness or the other way round.

## Test vectors

- **`declaration_id`.** The input of the [Declaration Id](../bedrock-mantle.md#declaration-id) vector, the RFC-407 input, gives `0x964b84f6893ded3941937e62dae0c901a751ac86aa924cd62c94ac6bf5b594ce`. The node's test of `DeclarationId::derive` (`core/src/sdp/mod.rs`) checks the same value. The RFC-407 document stays as it was merged, as every past RFC does.
- **Reward `op_id`.** The Blend rewards of epoch 7 give `0x0dc629bbef4d1820adf6659724bb6a4389ac5f7f28401bb59e065dca4fa7db62`, BLAKE2b-256 of the 20 bytes `0x5245574152445f4f505f49445f56310007000000`. No node test checks this digest yet ([Implementation](#implementation)).
- **Lottery.** The example is the input of the node's `test_token_evaluation` (`blend/message/src/reward/epoch.rs`) at $`\epsilon = 16`$: the token hashes to `0x0d1e` and the randomness `0` to `0xfe7f`, a distance of 9, which the test expects. Without the tag the distance is 6, the value the test expected before #4322. For the randomness `1`, the distance is 10, over the threshold of 9, so the test expects no activity proof.

Every value was computed with BLAKE2b, at the digest length given, from the inputs in the specifications.

## Compatibility

Every `declaration_id`, every reward note nonce, and so every reward commitment and every ledger root from the first block that pays a reward, changes. So does the outcome of every Blend lottery. Bedrock has no mainnet, and a testnet restarts at the release that carries the change, so no migration is specified.

## Node status

At logos-blockchain master `c957ef3`:

- The `declaration_id` and the lottery hash the tags as this RFC specifies, as #4322 left them.
- The reward `op_id` hashes `ServiceType || epoch_number` with no tag. [logos-blockchain#3865](https://github.com/logos-blockchain/logos-blockchain/pull/3865), merged after #4322, restored this form to follow Service Reward Distribution 1.5.1. The node therefore has to restore the tag ([Implementation](#implementation)).

## Open questions

- Should the reward `op_id` stay untagged, as revision 1.5.1 of Service Reward Distribution specifies and the node computes today? This RFC proposes the tag, as #4322 did, for the reasons of [Why tag these hashes](#why-tag-these-hashes). Without it, [Section 2](#2-reward-op_id) is dropped and the node needs no change.

# Details

## 1. Declaration ID

[Declaration Storage](../bedrock-service-declaration-protocol.md#declaration-storage) in the Service Declaration Protocol:

```diff
-The `declaration_id` (of a `DeclarationId` type) is the hash of the concatenation of `service` and `zk_id`:
+The `declaration_id` (of a `DeclarationId` type) is the hash of the concatenation of the tag `DECLARATION_ID_V1`, `service` and `zk_id`:

-declaration_id = Hash(service||zk_id)
+declaration_id = Hash(b"DECLARATION_ID_V1"||service||zk_id)

+- `b"DECLARATION_ID_V1"` is the 17 ASCII bytes of the domain separation tag of the `declaration_id`;
 - `service` is the `ServiceType` production, one byte ([Service Types](#service-types));
 - `zk_id` is the `ZkId` production, 32 bytes ([Mantle Transaction Encoding](bedrock-mantle-encoding.md#sdp-operations));
-- `||` is byte concatenation, so the preimage is 33 bytes;
+- `||` is byte concatenation, so the preimage is 50 bytes;
```

`Hash` stays BLAKE2b with a digest length of 32 bytes, unkeyed, without salt or personalization.

## 2. Reward op_id

[Service Reward Distribution](../bedrock-service-reward-distribution.md#service-reward-distribution):

- The `op_id` of the reward notes is `hash(b"REWARD_OP_ID_V1" || ServiceType || epoch_number)`. `ServiceType` and `epoch_number` keep their encodings, one byte and the 4 little-endian bytes of an `EpochNumber`.
- The paragraph after it reads:

  > In the reward `op_id`, `b"REWARD_OP_ID_V1"` is the 15 ASCII bytes of its domain separation tag, `epoch_number` is **N**, the epoch whose service the notes reward, and `hash` is the `Hash` of the `declaration_id`, BLAKE2b with a digest length of 32 bytes, unkeyed, without salt or personalization, taken over the 20 bytes of the preimage. […] Every Operation identifier hashes the tag `OPERATION_ID_V1` before its payload, and a reward `op_id` the tag `REWARD_OP_ID_V1`, so a reward `op_id` equals the `op_id` of an Operation only through a collision of BLAKE2b. For example, the Blend rewards of epoch 7 hash the 20 bytes `0x5245574152445f4f505f49445f56310007000000`, the tag followed by `0x0007000000`, into the `op_id` `0x0dc629bbef4d1820adf6659724bb6a4389ac5f7f28401bb59e065dca4fa7db62`.

  The sentences on the rewarded epoch are unchanged. The paragraph also repairs a sentence of revision 1.5.1 that had lost the words naming `hash`.

## 3. Blend lottery hash

[Activity Proof](../blend-protocol.md#activity-proof) in the Blend Protocol, in the definitions under $`\Delta_{\mathcal H}(H(t)_{\epsilon},H(R_{e+1})_{\epsilon}) \leq {\mathcal A}_{\epsilon}`$:

```diff
+  - $`t`$ is hashed in its 224-byte encoding: `signing_key`, `proof_of_quota` and `proof_of_selection`, concatenated in that order and encoded as the [Active Message](#active-message) encodes them.
   - $`R_{e+1}`$ is the [epoch randomness](#epoch-randomness) of epoch $`e+1`$, hashed in its 32-byte encoding.
-  - $`H()`$ is a hash function (the implementation of the hash function is `blake2b` returning $`\epsilon`$ bits).
+  - $`H(x)`$ is BLAKE2b with a digest length of $`\epsilon/8`$ bytes, unkeyed, without salt or personalization, over the 28 ASCII bytes of the domain separation tag `BLENDING_TOKEN_EVALUATION_V1` followed by $`x`$. Both inputs take the same tag: the lottery compares their digests only with each other, and the inputs differ in length, 224 and 32 bytes.
```

- The token's bytes are the 224 bytes the active message carries after `epoch_number`, which the node hashes already. The digest length is now stated as BLAKE2b's own parameter, $`\epsilon/8`$ bytes, the digest the node computes. A truncated BLAKE2b-512 digest would differ, since BLAKE2b hashes its digest length into its state.
- After the definition of $`\epsilon`$, an example gives the digests and the distance of the [Test vectors](#test-vectors) input.

## 4. Declaration ID test vector

The [Declaration Id](../bedrock-mantle.md#declaration-id) vector of Mantle states the tagged formula, adds a row for the tag, and recomputes the rest:

| Field | Value |
| - | - |
| Tag | `DECLARATION_ID_V1`, 0x4445434c41524154494f4e5f49445f5631 |
| `service` | 0x00 |
| `zk_id` | 0x1900000000000000000000000000000000000000000000000000000000000000 |
| Preimage | 0x4445434c41524154494f4e5f49445f5631001900000000000000000000000000000000000000000000000000000000000000 |
| `declaration_id` | 0x964b84f6893ded3941937e62dae0c901a751ac86aa924cd62c94ac6bf5b594ce |

## Chores

- Revision-history rows added to every edited specification.

# Implementation

- [ ] `DeclarationId::derive` (`core/src/sdp/mod.rs`) hashes `DECLARATION_ID_V1`, from #4322, and its test checks `0x964b84f6893ded3941937e62dae0c901a751ac86aa924cd62c94ac6bf5b594ce`. No change.
- [ ] The lottery `hash` (`blend/message/src/reward/token.rs`) hashes `BLENDING_TOKEN_EVALUATION_V1` before the canonical encodings of the token and of the randomness, from #4322. Extend `test_token_evaluation` to check the digests `0x0d1e` and `0xfe7f` along with the distance of 9.
- [ ] Restore the tag in `create_reward_op_id` (`ledger/src/mantle/sdp/rewards/mod.rs`): `blake2b256(b"REWARD_OP_ID_V1" || service_type || epoch)`, over the canonical encodings, as #4322 had it. Make `reward_op_id_hashes_the_one_byte_service_type_and_the_four_byte_epoch` compare `create_reward_op_id(Epoch::new(7), ServiceType::BlendNetwork)` with the literal digest `0x0dc629bbef4d1820adf6659724bb6a4389ac5f7f28401bb59e065dca4fa7db62`.
- [ ] Verify the implementation matches this specification.

# Affected Specifications

| Specification | Status | Note |
| --- | --- | --- |
| [Service Declaration Protocol](../bedrock-service-declaration-protocol.md) | Modified | Revision 1.12.0: tagged `declaration_id` |
| [Service Reward Distribution Protocol](../bedrock-service-reward-distribution.md) | Modified | Revision 1.6.0: tagged reward `op_id`, recomputed example |
| [Blend Protocol](../blend-protocol.md) | Modified | Revision 1.10.0: tagged lottery hash, token encoding, digest length, example |
| [Mantle](../bedrock-mantle.md) | Modified | Revision 2.1.1: recomputed `declaration_id` test vector |
