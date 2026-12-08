# [RFC] Eras: Add schedule fingerprint to block header

**Motivation and proposal:** [PR #579](https://github.com/logos-co/logos-lips/pull/579)

## Change log

| **Revision** | **Description** | **Date** |
| --- | --- | --- |
| v1 | Initial RFC | 2026-12-01 |
| v2 | Review: a node whose schedule changes should report the new fingerprint from the next epoch, across restarts, so that the share does not step at its restart; the Block ID hashes the canonical encoding of the header, as the reference implementation does; the specifications define the fingerprint once, in Readiness and `schedule_fingerprint()`, state its validity once, in Block Header Validation, and link to them elsewhere. | 2026-12-08 |

## Reviewer Orientation

Read the PR's Motivation first. This RFC builds on [Bedrock Eras](../bedrock-eras.md) and its RFC ([RFC-439](RFC-439-eras-introduce-era-based-protocol-versioning.md)), which define the era schedule and the fork digest. Every block header gains `schedule_fingerprint`, two bytes right after `slot`: the proposer's **schedule fingerprint**, the first two bytes of the fork digest of the last era in its schedule, which need not be the era in force. A node updated to a release that schedules a new era should report the new fingerprint from the next epoch. No rule reads it.

| # | Priority | Document / Change | What to look for |
| --- | --- | --- | --- |
| 1 | Critical | **Start here**: [Bedrock Eras](../bedrock-eras.md), [details](#1-the-schedule-fingerprint) | `schedule_fingerprint()` takes the first two bytes of `fork_digest(len(SCHEDULE) - 1)`, a function of the schedule alone and not of the era in force; what the share of blocks that carry a fingerprint estimates; a node whose schedule changes switches at the next epoch boundary |
| 2 | Critical | [Block Construction, Validation and Execution](../bedrock-v1.1-block-construction.md), [details](#2-the-header-field) | `schedule_fingerprint` second in the header and `2BYTE` in the grammar, a byte string rather than an integer; sizes 298, 362 and 18,197; the construction step that sets it |
| 3 | Critical | [Cryptarchia Protocol](../cryptarchia-v1-protocol.md), [details](#3-block-id-and-validation) | the Block ID hashes the canonical encoding of the header, so it absorbs the two bytes after `slot`; no step of Block Header Validation reads them; the new limitation on leader privacy |
| 4 | High | [Bedrock Genesis Block](../bedrock-genesis-block.md), [details](#4-genesis-block) | two zero bytes |
| 5 | Medium | [Payload Formatting](../payload-formatting.md), [Message Formatting](../message-formatting.md), [Message Encapsulation Mechanism](../message-encapsulation.md), [Blend Protocol](../blend-protocol.md), [details](#5-size-cascade) | `Max_Body_Length` 18197, `Max_Payload_Length` 18200, an encapsulated message 19,323 bytes |
| 6 | Medium | [Cryptarchia Protocol](../cryptarchia-v1-protocol.md#test-vectors), [details](#6-test-vectors) | the recomputed 2-uncle `body_root` and header `block_id`, and their inputs |

# Discussion

## What the signal measures

An era begins at the epoch its schedule names, whether or not the stake has installed a release that knows it. Nothing shows beforehand how much has. Protocol identifiers carry the fork digest of the era in force, so a node that lacks an era shows only once the era has begun, through the warning of [Outdated Releases](../bedrock-eras.md#outdated-releases), and by then it has split off. The leaders that have not upgraded go on extending a chain of their own. The new era's chain is produced only by the upgraded stake, so it is slower, and an adversary needs a smaller share of all the stake to hold a majority of its leaders.

The schedule fingerprint depends on a release's schedule alone, not on the era in force. Every node updated to a release that schedules era `n`, or to any later release with the same schedule, reports the same two bytes from the next epoch, long before era `n` begins. Waiting for the epoch boundary keeps the share from stepping at a node's restart ([Leader privacy](#leader-privacy)), and delays the signal by up to an epoch, 7.5 days at the reference parameters. A leader wins its slot in proportion to the stake it holds, so the share of the blocks of a window that carry a fingerprint estimates the share of the stake that runs a schedule with that fingerprint. From a day of blocks at the reference parameters, about 2,880, a share near one half is known to within about one percentage point, one standard error. From an epoch, about 21,600 blocks, it is known to within about a third of a point. The carried uncle headers hold their own proposers' fingerprints, so a reader can count the referenced uncles with the canonical blocks, as [Total Stake Inference](../cryptarchia-total-stake-inference.md) counts occupied slots.

The signal counts stake, not nodes. A node with no stake, or with too little to lead in the window, proposes no block and does not show. Stake is what an era change depends on, and a share of blocks cannot be inflated by running more nodes, because leading takes stake. A count of nodes would be open to anyone who runs many of them.

## Why the fork digest of the last era

- The fork digest of the last era commits to the genesis block and to the first epoch and parameter record of every era in the schedule ([Fork Digest](../bedrock-eras.md#fork-digest)). Two releases share it only if their schedules are equal. A node updated to a release that adds an era, postpones one or corrects a pending era's record reports a new fingerprint from the next epoch, and so does a node that runs a rival schedule. A version number or a count of eras could not tell a postponed or corrected era from the one it replaces.
- The fingerprint names a schedule, not a build. Releases that change no era share it, which is the distinction an era change depends on.
- Fork digests are already the names the network gives eras, in its protocol identifiers, and a node computes the fork digest of every era of its schedule. A reader matches the two bytes against the schedules it knows, with no registry of signal values.
- When two eras are pending, the last one's digest covers both, so one fingerprint describes the whole schedule. Once the chain reaches the last scheduled era, the fingerprint is the first two bytes of the fork digest in force.

## Why two bytes

Every header byte is repeated in each carried uncle header, and Blend pads every message, cover traffic included, to the largest proposal. Two bytes add 10 bytes to the largest proposal at `MAX_UNCLES = 4`, and so to every Blend message. At the Blend read bound of 124 messages a round, that is at most 1.2 kB/s per node. The full 32-byte digest would add 160 bytes to every message, up to 19.8 kB/s per node.

The field only has to tell apart the schedules in circulation at one time, which are few, and which a reader knows by their full digests. With ten schedules in circulation, the chance that two of them share their first byte is 16%, and that two share their first two bytes is 0.07%. More bytes buy no security: the value is self-reported, so a collision gives a leader nothing it could not get by writing any value it likes.

## Why right after the slot

`slot` is the first header field and the only one no era may change ([Era of Chain Data](../bedrock-eras.md#era-of-chain-data)). `schedule_fingerprint` follows it, so it sits at bytes 8 and 9 of every header of this layout. A reader takes it, with the slot, without decoding the rest. The [Block ID](../cryptarchia-v1-protocol.md#block-id), a hash of the header's canonical encoding, absorbs it right after `slot` too.

The field is not frozen like `slot`: a later era may move or remove it with a new version, as it may any field after `slot`. Readiness for an era is measured on the blocks of the era before it, which an up-to-date reader parses under that era's layout, so freezing the field would constrain every later era without serving the measurement. Whether to freeze it anyway is an [open question](#open-questions).

## Why no rule reads it

Nodes of different releases must accept each other's blocks until the era that separates them begins, which is what lets a release roll out while the chain runs. A rule comparing the field with the validating node's own schedule would split the chain at the first block of a node that runs another release. A node's schedule is not on chain, so there is nothing else to check the value against. Fork choice reads only the block tree and the slots of its blocks, so it ignores the field as well.

The proposer's signature and the Block ID cover the field, so no relay can change it, and every value can be attributed to a lottery win. The value is still self-reported: a leader can write any two bytes. A leader that writes a false value moves the measured share by at most its own share of the blocks. An adversary with a third of the stake can make readiness look up to a third higher or lower than it is. The signal informs the decision to keep or postpone a pending era. It does not make that decision.

## Leader privacy

Cryptarchia keeps a leader anonymous among all leaders and its blocks unlinkable ([Privacy](../cryptarchia-v1-protocol.md#privacy)). The field partitions the leaders by the schedule they run:

- Outside a rollout, the nodes on current releases share one schedule, and the field narrows nothing.
- During a rollout, a block places its leader among the nodes that have installed the release, or among those that have not. The first set is small early in a rollout, the second late.
- A node whose schedule no other node runs, such as one built from an unreleased branch, makes its blocks linkable, and their frequency reveals its stake.
- The share rises in steps as stake upgrades. A node that switched fingerprint at its restart would let an observer that knows when it restarted, from the peer-to-peer layer, estimate its stake from the step that follows. Small stakes stand out too when no other node upgrades around the restart: with a quiet day on each side, a stake of 4% makes a step of at least three standard errors, and with three quiet days, a stake of 2.3% does. A node therefore should keep reporting its previous fingerprint until the next epoch begins, across restarts ([Readiness](../bedrock-eras.md#readiness)). Every node whose schedule changes within an epoch then switches at the same slot, and the step is that of all of them. A node that is alone to change schedule in its epoch still shows its stake to an observer that saw it restart.

The field reveals the release cohort, and a node's stake only through the steps of the share. Truncation to two bytes changes nothing here, because every value a reader cares about maps to a known schedule. Blend still hides where a proposal comes from. [Limitations of Cryptarchia V1](../cryptarchia-v1-protocol.md#limitations-of-cryptarchia-v1) lists the cost.

## Alternatives

- **Readiness in identify or another network message.** It would count nodes rather than stake, so anyone running many nodes skews it. It would tie a release to a network address, where the header ties it to an anonymous block. It leaves no record that a reader can count again later.
- **Switching at the next block.** The share would show an upgrade at once, but a restart would reveal the stake of the node that restarted ([Leader privacy](#leader-privacy)).
- **A safe slot.** A new era parameter would name the slot from which nodes report the new fingerprint, and every node that upgraded before it would switch together, a larger group the later the slot. The share would show nothing of the rollout before that slot, where the epoch boundary delays it by at most an epoch.
- **A transaction or an Operation.** It costs a fee, is optional, and binds the signal to the keys that sign it.
- **The full fork digest, or one byte.** See [Why two bytes](#why-two-bytes).
- **A count of scheduled eras, or a release version.** Neither tells a postponed, corrected or rival schedule from the one it replaces.
- **Bits that signal support for named changes, as in BIP 9.** They express approval rather than the schedule a node runs, and they need a registry of bits and an activation rule. Stake-weighted approval and voting are out of the scope of [RFC-439](RFC-439-eras-introduce-era-based-protocol-versioning.md), each for an RFC of its own, and they can build on this field.

## Compatibility

The header grows by two bytes, so every block ID, every header signature, and the size of every proposal and Blend message change. Bedrock has no deployed network, so version 1 of the parameter record names the new layout, as it does after the header changes of [RFC-439](RFC-439-eras-introduce-era-based-protocol-versioning.md), and the change needs no era and no migration.

A network that already holds blocks in the 296-byte layout, such as the testnet that the reference implementation carries across eras, cannot change that layout under the eras that produced them: a release that changes the layout a version names defines a new version, used by the eras that adopt it ([Era Parameters](../bedrock-eras.md#era-parameters)). There, the field arrives with an era of a new version, from the first slot of that era, and the blocks of earlier eras keep their layout.

## Open questions

- Should `schedule_fingerprint` join `slot` as a header component that no era changes, so that a reader finds it at bytes 8 and 9 of every header of every era?
- May an operator hold back the fingerprint of a new era, reporting the first two bytes of the fork digest in force until that era begins, so that its blocks do not stand out during a rollout? Readiness would then look lower than it is.
- Should a node warn its operator when a share of recent blocks above a threshold carries a value that matches none of its own schedule's fork digests? A node of an outdated release would then learn before the boundary that much of the stake runs an era it lacks, where the warning of [Outdated Releases](../bedrock-eras.md#outdated-releases) comes only after it.

# Details

## 1. The schedule fingerprint

[Bedrock Eras](../bedrock-eras.md) defines the fingerprint in a new Details section, [Schedule Fingerprint](../bedrock-eras.md#schedule-fingerprint):

```python
def schedule_fingerprint() -> bytes:
    # The first two bytes of the fork digest of the last era of the schedule,
    # which need not be the era in force.
    return fork_digest(len(SCHEDULE) - 1)[:2]
```

- The bytes are the first two that `hash` outputs, in that order, so the fingerprint reads as the first four hexadecimal digits of the fork digest. It depends on the schedule alone, not on the era in force or on the block's slot.
- A new Protocol section, [Readiness](../bedrock-eras.md#readiness), defines the schedule fingerprint, which a node reports in every header it proposes, and states what the share of blocks that carry one estimates. A node whose schedule changes should keep reporting its previous fingerprint until the next epoch begins, across restarts, and report the new one from the first slot of that epoch.
- Notation lists the schedule fingerprint. The Overview extends its example of two releases with the fingerprints their nodes report before slot 50, and calls the fork digest a hash of the chain and the schedule rather than a fingerprint of them.

## 2. The header field

[Block Construction, Validation and Execution](../bedrock-v1.1-block-construction.md):

```diff
-class Header:                                   # 296 bytes
+class Header:                                   # 298 bytes
     slot: SlotNumber                            # 8 bytes
+    schedule_fingerprint: ScheduleFingerprint   # 2 bytes
     parent_block: hash                          # 32 bytes
     body_root: hash                             # 32 bytes
     proof_of_leadership: ProofOfLeadership      # 224 bytes
```

```diff
-Header            = Slot ParentBlock BodyRoot ProofOfLeadership
+Header            = Slot ScheduleFingerprint ParentBlock BodyRoot ProofOfLeadership
 Slot              = UINT64
+ScheduleFingerprint = 2BYTE         ; the proposer's schedule fingerprint, see Readiness in Bedrock Eras
 ParentBlock       = Hash32
```

- `ScheduleFingerprint` is a byte string, not a `UINT16`, so the field carries the digest's bytes as they are and no byte order applies.
- Step 1 of the Construction Procedure sets `schedule_fingerprint` to the fingerprint the builder reports, and step 5 signs the 298-byte header.
- The field description, the grammar comment and step 1 link to [Readiness](../bedrock-eras.md#readiness) rather than restate the definition.
- The note on the field order of `ProofOfLeadership` states that the Block ID hashes the canonical encoding of the header, so the wire order fixes block identity too ([Block ID and validation](#3-block-id-and-validation)).

## 3. Block ID and validation

[Cryptarchia Protocol](../cryptarchia-v1-protocol.md):

```diff
 def block_id(header: Header) -> hash
     return hash(
         b"BLOCK_ID_V1",
-        header.parent_block,
-        header.slot.to_bytes(8, byteorder='little'),
-        header.body_root,
-        # PoL fields
-        header.proof_of_leadership.leader_voucher,
-        header.proof_of_leadership.entropy_contribution,
-        header.proof_of_leadership.proof.serialize(),
-        header.proof_of_leadership.leader_key.compressed(),
+        serialize(header),  # 298 bytes, in the field order of the Block Header
     )
```

- The Block ID hashes the [canonical encoding](../bedrock-v1.1-block-construction.md#canonical-encoding) of the header, the bytes its proposer signs, as the reference implementation does since [logos-blockchain#4322](https://github.com/logos-blockchain/logos-blockchain/pull/4322). It absorbs `schedule_fingerprint` after `slot`, where the header carries it. The tag stays `BLOCK_ID_V1`, as it did when [RFC-439](RFC-439-eras-introduce-era-based-protocol-versioning.md) removed `bedrock_version`.
- The Block Header gains the field, and a note after the steps of [Block Header Validation](../cryptarchia-v1-protocol.md#block-header-validation) states that no step reads the `schedule_fingerprint` of the header or of a carried uncle header, which the signature of step 8 and the Block ID cover, and that a block is valid whatever value it carries. The specifications state this rule there alone.
- [Limitations of Cryptarchia V1](../cryptarchia-v1-protocol.md#limitations-of-cryptarchia-v1) gains the leak of [Leader privacy](#leader-privacy), and §Versioning and Protocol Upgrades points to [Readiness](../bedrock-eras.md#readiness).

## 4. Genesis block

[Bedrock Genesis Block](../bedrock-genesis-block.md): the Genesis block header carries a `schedule_fingerprint` of two zero bytes, and both header examples set `schedule_fingerprint=bytes(2)`. Every fork digest hashes the Genesis block ID, so the Genesis block cannot carry the fingerprint of one, as its Mantle Transaction carries the zero `fork_digest`.

## 5. Size cascade

| Quantity | Before | After |
| --- | --- | --- |
| `Header` | 296 | 298 |
| `SignedHeader` | 360 | 362 |
| `UncleHeaders`, at most | 1,441 | 1,449 |
| `Proposal` | 363..18,187 | 365..18,197 |
| `Max_Body_Length` ([Payload Formatting](../payload-formatting.md), [Message Encapsulation Mechanism](../message-encapsulation.md)) | 18187 | 18197 |
| `Max_Payload_Length` ([Message Formatting](../message-formatting.md)) | 18190 | 18200 |
| Encapsulated Blend message ([Blend Protocol](../blend-protocol.md)) | 19,313 | 19,323 |
| Full-hash proposal of the compression annex | 34,569 | 34,579 |

The maxima are at the reference limits, `MAX_UNCLES = 4` and `MAX_BLOCK_TXS = 1024`, and follow the era of the block's slot as before. The derived figures keep their rounded values: the encapsulation overhead of about 6.2%, the Blend read rate of 2.4 MB/s, the 0.15 s that one encapsulated message takes over a 1 Mbit/s link, and the reduction of about 1.9× over a full-hash proposal. Every record still keeps its largest proposal within 65,535 bytes ([Era Parameters](../bedrock-eras.md#era-parameters)).

## 6. Test vectors

In [Test Vectors](../cryptarchia-v1-protocol.md#test-vectors), the rows that hash a header are recomputed. The leaf hashes, the transaction Merkle root and the `body_root` without uncles do not read a header and are unchanged.

- **`body_root` with 2 uncles.** Each uncle header is built from one byte, as before, and its `schedule_fingerprint` is the two bytes that follow that byte: 0x6768 for 0x66 and 0x7879 for 0x77. Neither value is a palindrome, and neither matches the runs around it, so a field written at the wrong offset or in the wrong byte order changes the vector. The entries are 362 bytes, and each header is signed again: the `body_root` is 0xa3376fb31bba4d4155a7d40fd02eaa1de850677ff3928233dfd7c5d8bd3187e0.
- **Header `block_id`.** The header takes a `schedule_fingerprint` of 0x8899, a value no other field of the vector contains, and the Block ID hashes its canonical encoding, in whose field order the table lists the inputs: the `block_id` is 0x18c3720a0d53bf0a442c69c1f31fee9626d77e4bdfcf7a1ac3210dae5a47df68.

The values were computed with BLAKE2b-256 and Ed25519 (RFC 8032) from the inputs in the Cryptarchia table, by a script that first reproduces the base's vectors, both signatures included, and the `block_id` that the canonical encoding gives the base's 296-byte header, 0xdb1109bb3f5425bb53db1ffd5f704cb76ed1a5cd8ecceb63abcea20b3ac70b0a, as the reference implementation computes it. The implementation's generator is to reproduce them ([Implementation](#implementation)).

## Chores

- Revision-history rows added to every edited specification.

# Implementation

- [ ] Add `schedule_fingerprint`, two bytes, to `Header` after `slot` (`core/src/header/mod.rs`): in its canonical encoding, which `Header::id` hashes, and in `CANONICAL_ENCODED_SIZE` and `HEADER_BINCODE_SIZE`. `Header::genesis` sets two zero bytes. `Proposal::max_encoded_size`, and with it Blend's payload body size, follow from `Header::CANONICAL_ENCODED_SIZE`.
- [ ] Take the node's schedule fingerprint, once at startup, from the first two bytes of the fork digest of the last entry of its era schedule, whatever the era in force, and pass the fingerprint the node reports through `Block::create` (`core/src/block/mod.rs`) from the leader (`services/chain/chain-leader/src/lib.rs`).
- [ ] Persist the fingerprint the node reports. When the node's schedule fingerprint differs from it, keep reporting the persisted one until the next epoch begins, then report and persist the new one.
- [ ] Read the field nowhere in validation, fork choice or uncle selection, and reject or deprioritize no block, proposal or uncle for its value.
- [ ] Return `schedule_fingerprint` with every header the node's API serves, and serve in full the fork digest the node's fingerprint is taken from, so that explorers can count the signal and releases can publish the fingerprint they report.
- [ ] On the testnet, whose blocks already use the 296-byte layout, bring the field in with an era of a new ruleset, and keep that layout for the blocks of the earlier eras, each header parsed under the era of its slot.
- [ ] Regenerate the vectors with `generate_body_root_test_vectors` (`core/src/header/mod.rs`), with each uncle's `schedule_fingerprint` set to `[byte + 1, byte + 2]` and vector 5's to `0x8899`, and check that they match the Cryptarchia vectors.
- [ ] Add tests: the field sits at bytes 8 and 9 of the encoded header and round-trips; a leader whose schedule holds an era that has not begun reports that era's fingerprint; a node whose schedule changed reports its previous fingerprint until the next epoch begins, also after a restart, and the new one from the first slot of that epoch; a block whose `schedule_fingerprint` matches no known schedule, or is zero, is valid; changing the field changes the Block ID and invalidates the signature.
- [ ] Verify the implementation matches this specification.

# Affected Specifications

| Specification | Status | Note |
| --- | --- | --- |
| [Bedrock Eras](../bedrock-eras.md) | Modified | Revision 1.2.0: the schedule fingerprint and Readiness |
| [Block Construction, Validation and Execution](../bedrock-v1.1-block-construction.md) | Modified | Revision 1.7.0: header field, encoding grammar, sizes, construction step |
| [Cryptarchia Protocol](../cryptarchia-v1-protocol.md) | Modified | Revision 1.5.0: header, Block ID over the canonical encoding, validation note, limitation, test vectors |
| [Bedrock Genesis Block](../bedrock-genesis-block.md) | Modified | Revision 1.4.0: two zero bytes |
| [Payload Formatting](../payload-formatting.md) | Modified | Revision 1.2.2: `Max_Body_Length` |
| [Message Formatting](../message-formatting.md) | Modified | Revision 1.1.2: `Max_Payload_Length` |
| [Message Encapsulation Mechanism](../message-encapsulation.md) | Modified | Revision 1.3.1: `PAYLOAD_BODY_SIZE` at the reference limits |
| [Blend Protocol](../blend-protocol.md) | Modified | Revision 1.9.2: overhead calculation and message size |
