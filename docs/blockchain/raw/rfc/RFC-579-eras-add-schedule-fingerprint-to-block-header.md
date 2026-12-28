# [RFC] Eras: Add schedule fingerprint to block header

**Motivation and proposal:** [PR #579](https://github.com/logos-co/logos-lips/pull/579)

## Change log

| **Revision** | **Description** | **Date** |
| --- | --- | --- |
| v1 | Initial RFC | 2026-12-01 |
| v2 | Review: a node whose schedule changes should report the new fingerprint from the next epoch, across restarts, so that the share does not step at its restart; the Block ID hashes the canonical encoding of the header, as the reference implementation does; the specifications define the fingerprint once, in Readiness and `schedule_fingerprint()`, state its validity once, in Block Header Validation, and link to them elsewhere. | 2026-12-08 |
| v3 | Review: a node reports the fingerprint of the next era in its schedule, the first that has not begun, or of the era in force when its schedule holds no later era, rather than that of the last era, so that a node of an older release counts the nodes of newer releases, which keep its eras and schedule more, as ready for the era it schedules next; the fingerprint follows the era of the block's slot, so it changes when an era begins, and a node changes the fingerprint it reports only at the first slot of an epoch. | 2026-12-14 |
| v4 | Rebased onto master, which restructured the specifications this RFC edits ([PR #480](https://github.com/logos-co/logos-lips/pull/480)): the header carries no signature, and its proof of leadership is bound to the Block ID, which enumerates every header field but the proof, so the Block ID absorbs `schedule_fingerprint` after `slot` rather than hashing the canonical encoding of the header; the header and an uncle entry grow from 272 to 274 bytes, the largest proposal to 17,757 bytes and an encapsulated Blend message to 18,883 bytes; the test vectors that hash a header are recomputed from master's; the links follow the renamed specifications, and the revision rows are renumbered after master's. | 2026-12-15 |
| v5 | Review: a node keeps the schedule it reports from across restarts, as the first epoch and the first two bytes of the fork digest of each of its eras, rather than the fingerprint it reported last, which goes stale when an era begins while the node is stopped, and reports from its own schedule at once when both give the same fingerprint; Bedrock has no mainnet, and a testnet on the old layout restarts at the release that carries this change, so version 1 of the parameter record changes in place; Bedrock Eras says once, in Readiness, that the fork digest of an era covers no era after it. | 2026-12-15 |

## Reviewer Orientation

Read the PR's Motivation first. This RFC builds on [Bedrock Eras](../bedrock-eras.md) and its RFC ([RFC-439](RFC-439-eras-introduce-era-based-protocol-versioning.md)), which define the era schedule and the fork digest. Every block header gains `schedule_fingerprint`, two bytes right after `slot`: the proposer's **schedule fingerprint**, the first two bytes of the fork digest of the next era in its schedule, the first that has not begun, or of the era in force when its schedule holds no later era. A node updated to a release that changes its next era should report the new fingerprint from the next epoch. No rule reads it.

| # | Priority | Document / Change | What to look for |
| --- | --- | --- | --- |
| 1 | Critical | **Start here**: [Bedrock Eras](../bedrock-eras.md), [details](#1-the-schedule-fingerprint) | `schedule_fingerprint(sl)` takes the first two bytes of `fork_digest(min(era_of_slot(sl) + 1, len(SCHEDULE) - 1))`, the fork digest of the next era, which no later era enters; what the share of blocks that carry a fingerprint estimates, and that a node of an older release counts the newer releases that keep its eras; a node changes the schedule it reports from only at the first slot of an epoch, and keeps that schedule, not a fingerprint, across restarts; an era begins at such a slot |
| 2 | Critical | [Block Construction, Validation and Execution](../bedrock-block-construction.md), [details](#2-the-header-field) | `schedule_fingerprint` second in the header and `2BYTE` in the grammar, a byte string rather than an integer; sizes 274 and 17,757; the construction step that sets it |
| 3 | Critical | [Cryptarchia Protocol](../cryptarchia-protocol.md), [details](#3-block-id-and-validation) | the Block ID absorbs the two bytes after `slot`, and the proof of leadership, bound to the Block ID, covers them; no rule of Block Header Validation reads them; the new limitation on leader privacy |
| 4 | High | [Bedrock Genesis Block](../bedrock-genesis-block.md), [details](#4-genesis-block) | two zero bytes |
| 5 | Medium | [Payload Formatting](../payload-formatting.md), [Message Formatting](../message-formatting.md), [Message Encapsulation Mechanism](../message-encapsulation.md), [Blend Protocol](../blend-protocol.md), [details](#5-size-cascade) | `Max_Body_Length` 17757, `Max_Payload_Length` 17760, an encapsulated message 18,883 bytes |
| 6 | Medium | [Cryptarchia Protocol](../cryptarchia-protocol.md#test-vectors), [details](#6-test-vectors) | the recomputed 2-uncle `body_root` and header `block_id`, and their inputs |

# Discussion

## What the signal measures

An era begins at the epoch its schedule names, whether or not the stake has installed a release that knows it. Nothing shows beforehand how much has. Protocol identifiers carry the fork digest of the era in force, so a node that lacks an era shows only once the era has begun, through the warning of [Outdated Releases](../bedrock-eras.md#outdated-releases), and by then it has split off. The leaders that have not upgraded go on extending a chain of their own. The new era's chain is produced only by the upgraded stake, so it is slower, and an adversary needs a smaller share of all the stake to hold a majority of its leaders.

The schedule fingerprint names the next era of a node's schedule, through a fork digest that covers the schedule up to that era and nothing after it. While era `n - 1` is in force, every node updated to a release that schedules era `n`, or to any later release that keeps the eras up to `n`, whatever it schedules after `n`, reports the same two bytes from the next epoch, long before era `n` begins. Waiting for the epoch boundary keeps the share from stepping at a node's restart ([Leader privacy](#leader-privacy)), and delays the signal by up to an epoch, 7.5 days at the reference parameters. A leader wins its slot in proportion to the stake it holds, so the share of the blocks of a window that carry a fingerprint estimates the share of the stake that runs a schedule with that fingerprint. From a day of blocks at the reference parameters, about 2,880, a share near one half is known to within about one percentage point, one standard error. From an epoch, about 21,600 blocks, it is known to within about a third of a point. The carried uncle headers hold their own proposers' fingerprints, so a reader can count the referenced uncles with the canonical blocks, as [Total Stake Inference](../cryptarchia-total-stake-inference.md) counts occupied slots.

The signal counts stake, not nodes. A node with no stake, or with too little to lead in the window, proposes no block and does not show. Stake is what an era change depends on, and a share of blocks cannot be inflated by running more nodes, because leading takes stake. A count of nodes would be open to anyone who runs many of them.

## Why the fork digest of the next era

- The fork digest of era `n` commits to the genesis block and to the first epoch and parameter record of every era up to `n` ([Fork Digest](../bedrock-eras.md#fork-digest)). While era `n - 1` is in force, the nodes of two releases that schedule era `n` report the same fingerprint only if their schedules agree on every era up to `n`, which is what they need to stay on one chain when era `n` begins. A node updated to a release that postpones the next era, corrects its record, or schedules one where none was pending reports a new fingerprint from the next epoch, and so does a node that runs a rival schedule. A version number or a count of eras could not tell a postponed or corrected era from the one it replaces.
- The eras after the next do not enter the fingerprint. A node of an older release that schedules era `n` last reads the fingerprint of a newer release that keeps the eras up to `n` and adds more as its own, and counts that stake as ready for `n`, which it is. With the fork digest of the last era, the newer release would report a value the older one does not know, and the share that the older release measures for `n` would fall as the newer release rolls out, although readiness for `n` rises.
- The fingerprint names a schedule up to an era, not a build. Releases that change no era up to the next one share it, which is the distinction the next era change depends on.
- Fork digests are already the names the network gives eras, in its protocol identifiers, and a node computes the fork digest of every era of its schedule. A reader matches the two bytes against the eras it knows, with no registry of signal values.
- When two eras are pending, the fingerprint shows readiness for the first of them only. Readiness for the second shows from the first slot of the first, when the nodes that schedule the second switch to its fingerprint, and a reader measures it over the time between the two eras. Once the chain reaches the last scheduled era, the fingerprint is the first two bytes of the fork digest in force, the same for every node of a current release.

## Why two bytes

Every header byte is repeated in each carried uncle header, and Blend pads every message, cover traffic included, to the largest proposal. Two bytes add 10 bytes to the largest proposal at `MAX_UNCLES = 4`, and so to every Blend message. At the Blend read bound of 124 messages a round, that is at most 1.2 kB/s per node. The full 32-byte digest would add 160 bytes to every message, up to 19.8 kB/s per node.

The field only has to tell apart the schedules in circulation at one time, which are few, and which a reader knows by their full digests. With ten schedules in circulation, the chance that two of them share their first byte is 16%, and that two share their first two bytes is 0.07%. More bytes buy no security: the value is self-reported, so a collision gives a leader nothing it could not get by writing any value it likes.

## Why right after the slot

`slot` is the first header field and the only one no era may change ([Era of Chain Data](../bedrock-eras.md#era-of-chain-data)). `schedule_fingerprint` follows it, so it sits at bytes 8 and 9 of every header of this layout. A reader takes it, with the slot, without decoding the rest. The [Block ID](../cryptarchia-protocol.md#block-id), which enumerates the header fields, absorbs it right after `slot` too.

The field is not frozen like `slot`: a later era may move or remove it with a new version, as it may any field after `slot`. Readiness for an era is measured on the blocks of the era before it, which an up-to-date reader parses under that era's layout, so freezing the field would constrain every later era without serving the measurement. Whether to freeze it anyway is an [open question](#open-questions).

## Why no rule reads it

Nodes of different releases must accept each other's blocks until the era that separates them begins, which is what lets a release roll out while the chain runs. A rule comparing the field with the validating node's own schedule would split the chain at the first block of a node that runs another release. A node's schedule is not on chain, so there is nothing else to check the value against. Fork choice reads only the block tree and the slots of its blocks, so it ignores the field as well.

The Block ID covers the field, and so does the proof of leadership, which is bound to the Block ID, so no relay can change it, and every value can be attributed to a lottery win. The value is still self-reported: a leader can write any two bytes. A leader that writes a false value moves the measured share by at most its own share of the blocks. An adversary with a third of the stake can make readiness look up to a third higher or lower than it is. The signal informs the decision to keep or postpone a pending era. It does not make that decision.

## Leader privacy

Cryptarchia keeps a leader anonymous among all leaders and its blocks unlinkable ([Privacy](../cryptarchia-protocol.md#privacy)). The field partitions the leaders by their schedule up to its next era:

- Outside a rollout, the nodes on current releases schedule no era after the one in force and report its fingerprint, and the field narrows nothing.
- During a rollout, a block places its leader among the nodes that have installed a release that schedules the next era, or among those that have not. The first set is small early in a rollout, the second late. Releases that add eras after the next one do not split the first set.
- A node whose next era no other node schedules, such as one built from an unreleased branch that changes it, makes its blocks linkable, and their frequency reveals its stake.
- When an era begins, the nodes whose schedule holds a later era all switch to the fingerprint of the era after it at the era's first slot. The switch follows the clock, so it singles out no node.
- The share rises in steps as stake upgrades. A node that switched fingerprint at its restart would let an observer that knows when it restarted, from the peer-to-peer layer, estimate its stake from the step that follows. Small stakes stand out too when no other node upgrades around the restart: with a quiet day on each side, a stake of 4% makes a step of at least three standard errors, and with three quiet days, a stake of 2.3% does. A node therefore should change the schedule it reports from only at the first slot of an epoch, across restarts, and keep reporting from its previous schedule until then ([Readiness](../bedrock-eras.md#readiness)). Every node whose schedule changes within an epoch then switches at the same slot, and the step is that of all of them. A node that is alone to change schedule in its epoch still shows its stake to an observer that saw it restart.
- The node keeps the schedule it reports from, not the fingerprint it reported last, which follows the era of the slot and goes stale when an era begins while the node is stopped. A node that kept the fingerprint and started again in that era, with the same release, would report the fingerprint of the era in force until the next epoch, as the nodes that schedule no later era do, and then switch alone, a step that shows its stake as a switch at its restart would. From the schedule it kept, it reports what the other nodes of that schedule report. It reports from its own schedule at once when both give the same fingerprint, as after an update that only adds eras after the next, so that a restart in a later era finds the schedule it runs.

The field reveals the release cohort, and a node's stake only through the steps of the share. Truncation to two bytes changes nothing here, because every value a reader cares about maps to a known schedule. Blend still hides where a proposal comes from. [Limitations of Cryptarchia V1](../cryptarchia-protocol.md#limitations-of-cryptarchia-v1) lists the cost.

## Alternatives

- **The fork digest of the last era**, as revisions v1 and v2 of this RFC proposed. It names the whole schedule, so it would show readiness for an era that follows a pending one before the pending one begins. But a reader can match only the schedules it knows: a node of a release that schedules era `n` last could not count the nodes of a newer release that adds an era after `n` as ready for `n` ([Why the fork digest of the next era](#why-the-fork-digest-of-the-next-era)).
- **Readiness in identify or another network message.** It would count nodes rather than stake, so anyone running many nodes skews it. It would tie a release to a network address, where the header ties it to an anonymous block. It leaves no record that a reader can count again later.
- **Keeping the fingerprint a node reported last**, as revision v3 did. The fingerprint follows the era of the slot, so a node stopped while an era begins would switch alone, an epoch after its restart ([Leader privacy](#leader-privacy)).
- **Switching at the next block.** The share would show an upgrade at once, but a restart would reveal the stake of the node that restarted ([Leader privacy](#leader-privacy)).
- **A safe slot.** A new era parameter would name the slot from which nodes report the new fingerprint, and every node that upgraded before it would switch together, a larger group the later the slot. The share would show nothing of the rollout before that slot, where the epoch boundary delays it by at most an epoch.
- **A transaction or an Operation.** It costs a fee, is optional, and binds the signal to the keys that sign it.
- **The full fork digest, or one byte.** See [Why two bytes](#why-two-bytes).
- **A count of scheduled eras, or a release version.** Neither tells a postponed, corrected or rival schedule from the one it replaces.
- **Bits that signal support for named changes, as in BIP 9.** They express approval rather than the schedule a node runs, and they need a registry of bits and an activation rule. Stake-weighted approval and voting are out of the scope of [RFC-439](RFC-439-eras-introduce-era-based-protocol-versioning.md), each for an RFC of its own, and they can build on this field.

## Compatibility

The header grows by two bytes, so every block ID, with the proof of leadership bound to it, and the size of every proposal and Blend message change. Bedrock has no mainnet. A testnet on the old layout restarts at the release that carries this change, so version 1 of the parameter record names the new layout, as it does after the header changes of [RFC-439](RFC-439-eras-introduce-era-based-protocol-versioning.md), and the change needs no era and no migration.

## Open questions

- Should `schedule_fingerprint` join `slot` as a header component that no era changes, so that a reader finds it at bytes 8 and 9 of every header of every era?
- May an operator hold back the fingerprint of a new era, reporting the first two bytes of the fork digest in force until that era begins, so that its blocks do not stand out during a rollout? Readiness would then look lower than it is.
- Should a node warn its operator when a share of recent blocks above a threshold carries a value that matches none of its own schedule's fork digests? A node of an outdated release would then learn before the boundary that much of the stake runs an era it lacks, where the warning of [Outdated Releases](../bedrock-eras.md#outdated-releases) comes only after it.

# Details

## 1. The schedule fingerprint

[Bedrock Eras](../bedrock-eras.md) defines the fingerprint in a new Details section, [Schedule Fingerprint](../bedrock-eras.md#schedule-fingerprint):

```python
def schedule_fingerprint(sl: uint64) -> bytes:
    # The first two bytes of the fork digest of the next era of the schedule,
    # the first that has not begun at slot sl, or of the era of slot sl when
    # the schedule holds no later era.
    return fork_digest(min(era_of_slot(sl) + 1, len(SCHEDULE) - 1))[:2]
```

- Eras begin in increasing order, so the first era that has not begun at slot `sl` is the one after `era_of_slot(sl)`. For one schedule, the fingerprint changes only at the first slot of an era, which is the first slot of an epoch.
- The bytes are the first two that `hash` outputs, in that order, so the fingerprint reads as the first four hexadecimal digits of the fork digest.
- A new Protocol section, [Readiness](../bedrock-eras.md#readiness), defines the schedule fingerprint, which a node reports in every header it proposes. It states what the share of blocks that carry one estimates, and, from [Fork Digest](../bedrock-eras.md#fork-digest), that a node of an older release counts the nodes of newer releases that keep its eras. A node should change the schedule it reports from only at the first slot of an epoch, across restarts, and keeps that schedule, the first epoch and the first two bytes of the fork digest of each of its eras: when it starts, it reports what the schedule it kept gives until the next epoch begins, or the fingerprint of the era in force if it has kept none, and reports from its own schedule from the first slot of that epoch, or at once if both give the same fingerprint.
- Notation lists the schedule fingerprint. The Overview extends its example of two releases with the fingerprints their nodes report during era 1, and calls the fork digest a hash of the chain and the schedule rather than a fingerprint of them.

## 2. The header field

[Block Construction, Validation and Execution](../bedrock-block-construction.md):

```diff
-class Header:                                   # 272 bytes
+class Header:                                   # 274 bytes
     slot: SlotNumber                            # 8 bytes
+    schedule_fingerprint: ScheduleFingerprint   # 2 bytes
     parent_block: hash                          # 32 bytes
     body_root: hash                             # 32 bytes
     proof_of_leadership: ProofOfLeadership      # 200 bytes
```

```diff
-Header            = Slot ParentBlock BodyRoot ProofOfLeadership
+Header            = Slot ScheduleFingerprint ParentBlock BodyRoot ProofOfLeadership
 Slot              = UINT64
+ScheduleFingerprint = 2BYTE         ; the proposer's schedule fingerprint, see Readiness in Bedrock Eras
 ParentBlock       = Hash32
```

- `ScheduleFingerprint` is a byte string, not a `UINT16`, so the field carries the digest's bytes as they are and no byte order applies.
- Step 1 of the Construction Procedure sets `schedule_fingerprint` to the fingerprint the builder reports, so the proof of leadership of step 6, bound to the Block ID of the header, covers it.
- The field description, the grammar comment and step 1 link to [Readiness](../bedrock-eras.md#readiness) rather than restate the definition.

## 3. Block ID and validation

[Cryptarchia Protocol](../cryptarchia-protocol.md):

```diff
 def block_id(header: Header) -> hash
     return hash(
         b"BLOCK_ID_V1",
         header.parent_block,
         header.slot.to_bytes(8, byteorder='little'),
+        header.schedule_fingerprint,
         header.body_root,
         # PoL fields
         header.proof_of_leadership.reward_commitment,
         header.proof_of_leadership.reward_value.to_bytes(8, byteorder='little'),
         header.proof_of_leadership.entropy_contribution,
     )
```

- The Block ID absorbs `schedule_fingerprint` after `slot`, where the header carries it, as the implementation of [logos-blockchain#4338](https://github.com/logos-blockchain/logos-blockchain/pull/4338) does. The proof of leadership is bound to the Block ID ([Linking the Proof of Leadership to a Block](../cryptarchia-proof-of-leadership.md#linking-the-proof-of-leadership-to-a-block)), so it covers the field too. The tag stays `BLOCK_ID_V1`, as it did when [RFC-439](RFC-439-eras-introduce-era-based-protocol-versioning.md) removed `bedrock_version`.
- The Block Header gains the field, and a note after the rules of [Block Header Validation](../cryptarchia-protocol.md#block-header-validation) states that no rule reads the `schedule_fingerprint` of the header or of a carried uncle header, which the Block ID and the proof of leadership of rule 8 cover, and that a block is valid whatever value it carries. The specifications state this rule there alone.
- [Limitations of Cryptarchia V1](../cryptarchia-protocol.md#limitations-of-cryptarchia-v1) gains the leak of [Leader privacy](#leader-privacy), and §Versioning and Protocol Upgrades points to [Readiness](../bedrock-eras.md#readiness).

## 4. Genesis block

[Bedrock Genesis Block](../bedrock-genesis-block.md): the Genesis block header carries a `schedule_fingerprint` of two zero bytes, and both header examples set `schedule_fingerprint=bytes(2)`. Every fork digest hashes the Genesis block ID, so the Genesis block cannot carry the fingerprint of one, as its Mantle Transaction carries the zero `fork_digest`.

## 5. Size cascade

| Quantity | Before | After |
| --- | --- | --- |
| `Header` | 272 | 274 |
| `UncleHeaders`, at most | 1,089 | 1,097 |
| `Proposal` | 275..17,747 | 277..17,757 |
| `Max_Body_Length` ([Payload Formatting](../payload-formatting.md), [Message Encapsulation Mechanism](../message-encapsulation.md)) | 17747 | 17757 |
| `Max_Payload_Length` ([Message Formatting](../message-formatting.md)) | 17750 | 17760 |
| Encapsulated Blend message ([Blend Protocol](../blend-protocol.md)) | 18,873 | 18,883 |
| Full-hash proposal of the compression annex | 34,131 | 34,141 |

The maxima are at the reference limits, `MAX_UNCLES = 4` and `MAX_BLOCK_TXS = 1024`, and follow the era of the block's slot as before. The derived figures keep their rounded values: the encapsulation overhead of about 6.3%, the Blend read rate of 2.34 MB/s, the 0.15 s that one encapsulated message takes over a 1 Mbit/s link, and the reduction of about 1.9× over a full-hash proposal. Every record still keeps its largest proposal within 65,535 bytes ([Era Parameters](../bedrock-eras.md#era-parameters)).

## 6. Test vectors

In [Test Vectors](../cryptarchia-protocol.md#test-vectors), the rows that hash a header are recomputed. The leaf hashes, the transaction Merkle root and the `body_root` without uncles do not read a header and are unchanged.

- **`body_root` with 2 uncles.** Each uncle header is built from one byte, as before, and its `schedule_fingerprint` is the two bytes that follow that byte: 0x6768 for 0x66 and 0x7879 for 0x77. Neither value is a palindrome, and neither matches the runs around it, so a field written at the wrong offset or in the wrong byte order changes the vector. The entries are 274 bytes: the `body_root` is 0x2a0dda44208b7bb89e4157e63268f8508b1b80ee072290b1c28f5f4b1adf190f.
- **Header `block_id`.** The header takes a `schedule_fingerprint` of 0x8899, a value no other field of the vector contains, which the Block ID absorbs after `slot`: the `block_id` is 0x1208934877ba3a3d4af618a651b58ace851560d1482fcd6375595a25d954df1f.

The values were computed with BLAKE2b-256 from the inputs in the Cryptarchia table, by a script that first reproduces the base's 2-uncle `body_root`, 0x9480c2ac065a82f4e395e6f0b986f075d5c56d1fa8390e9e710edc04266dd1e8, and header `block_id`, 0x7d7f2d7c9bdd8b3b2ccd16dd61b5810d1c3d42e9368d7cc994be92ad76c03461. The implementation's generator is to reproduce them ([Implementation](#implementation)).

## Chores

- Revision-history rows added to every edited specification.

# Implementation

- [ ] Add `schedule_fingerprint`, two bytes, to `Header` after `slot` (`core/src/header/mod.rs`): in its canonical encoding, in the Block ID preimage after the slot, and in `CANONICAL_ENCODED_SIZE` and `HEADER_BINCODE_SIZE`. `Header::genesis` sets two zero bytes. `Proposal::max_encoded_size`, and with it Blend's payload body size, follow from `Header::CANONICAL_ENCODED_SIZE`.
- [ ] Take the node's schedule fingerprint at each slot from the first two bytes of the fork digest of the entry of its era schedule after the era of that slot, or of the slot's era when the schedule holds no later entry, and pass the fingerprint the node reports through `Block::create` (`core/src/block/mod.rs`) from the leader (`services/chain/chain-leader/src/lib.rs`).
- [ ] Persist the schedule the node reports from, as the first epoch and the first two bytes of the fork digest of each of its eras, and change it only at the first slot of an epoch. When the node starts, report what the persisted schedule gives until the next epoch begins, or the fingerprint of the era in force if none is persisted, then report from the node's own schedule and persist it, or at once if both give the same fingerprint.
- [ ] Read the field nowhere in validation, fork choice or uncle selection, and reject or deprioritize no block, proposal or uncle for its value.
- [ ] Return `schedule_fingerprint` with every header the node's API serves, and serve in full the fork digest the node's fingerprint is taken from, so that explorers can count the signal and releases can publish the fingerprint they report.
- [ ] Regenerate the vectors with `generate_body_root_test_vectors` (`core/src/header/mod.rs`), with each uncle's `schedule_fingerprint` set to `[byte + 1, byte + 2]` and vector 5's to `0x8899`, and check that they match the Cryptarchia vectors.
- [ ] Add tests: the field sits at bytes 8 and 9 of the encoded header and round-trips; a leader whose schedule holds an era that has not begun reports the fingerprint of the first such era, whatever eras follow it, and a leader whose schedule holds none reports that of the era in force; at the first slot of an era, a leader whose schedule holds a later era switches to that era's fingerprint; a node whose schedule changed reports what its previous schedule gives until the next epoch begins, also after a restart, and its own schedule fingerprint from the first slot of that epoch; a node that starts again with the same schedule, in an era that began while it was stopped, reports what that schedule gives at once; a block whose `schedule_fingerprint` matches no known schedule, or is zero, is valid; changing the field changes the Block ID, and with it the input of the proof of leadership.
- [ ] Verify the implementation matches this specification.

# Affected Specifications

| Specification | Status | Note |
| --- | --- | --- |
| [Bedrock Eras](../bedrock-eras.md) | Modified | Revision 1.3.0: the schedule fingerprint and Readiness |
| [Block Construction, Validation and Execution](../bedrock-block-construction.md) | Modified | Revision 1.9.0: header field, encoding grammar, sizes, construction step |
| [Cryptarchia Protocol](../cryptarchia-protocol.md) | Modified | Revision 1.6.0: header, Block ID preimage, validation note, limitation, test vectors |
| [Bedrock Genesis Block](../bedrock-genesis-block.md) | Modified | Revision 1.6.0: two zero bytes |
| [Payload Formatting](../payload-formatting.md) | Modified | Revision 1.2.4: `Max_Body_Length` |
| [Message Formatting](../message-formatting.md) | Modified | Revision 1.1.3: `Max_Payload_Length` |
| [Message Encapsulation Mechanism](../message-encapsulation.md) | Modified | Revision 1.4.3: `PAYLOAD_BODY_SIZE` at the reference limits |
| [Blend Protocol](../blend-protocol.md) | Modified | Revision 1.10.1: overhead calculation and message size |
