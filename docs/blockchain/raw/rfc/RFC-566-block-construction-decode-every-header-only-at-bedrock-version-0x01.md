# [RFC] Block-Construction: Decode every header only at bedrock version 0x01

**Motivation and proposal:** [PR #566](https://github.com/logos-co/logos-lips/pull/566)

## Change log

| **Revision** | **Description** | **Date** |
| --- | --- | --- |
| v1 | Initial RFC | 2026-12-01 |
| v2 | The version check of Decoding discharges rule 1, and Header Validation applies rules 5 through 9. Reference Resolution states the version case in its own sentence. The `bedrock_version` bullet gives why the value is checked at decoding, and Cryptarchia rule 1 points to it for the no-verdict reasoning. The schema comment reads `MUST be 0x01`. Fixed a comma splice in the classification paragraph. In this document: removed the Compatibility subsection, added the costs of the design, kept the upgrade question as a TODO only, replaced the rule 1 diff with the spec's text, and reworded the first Implementation task | 2026-12-01 |

## Reviewer Orientation

Read the PR's Motivation first.

| # | Priority | Document / Change | What to look for |
| --- | --- | --- | --- |
| 1 | Critical | **Start here**: [Block Construction, Validation and Execution](#affected-specifications), [the version rule](#1-the-version-is-a-decoding-rule-for-every-header) | the rule covers each entry of `uncle_headers`; a wrong version leaves no verdict, and why none is needed |
| 2 | High | [Cryptarchia Protocol](#affected-specifications), [rule 1](#2-rule-1-of-block-header-validation) | rule 1 and the note under rule 10 agree with the decoding rule |
| 3 | Medium | [Block Construction, Validation and Execution](#affected-specifications), [the verdict classification](#3-the-verdict-classification) | "a wrong version" leaves the list of failures that condemn a block |

# Discussion

## Where the version is enforced

The version is a rule of the Canonical Encoding. The node does this: `Header::decode` in `core/src/header/mod.rs` reads the first byte and rejects any value other than `BEDROCK_VERSION = 1`. The node's `Header` holds no version field, and its `block_id` hashes the constant. The value is checked at decoding because the version tells a node which rules parse the rest of the header, so a node that implements version `0x01` only cannot parse a header of another version.

## Every header, uncle headers included

Each entry of `uncle_headers` is a `Header` and decodes through the same `Header::decode`: `UncleHeaders` in `core/src/block/uncle.rs` decodes an `UpperRuntimeBoundedVec<Header, u8>`, and both `Proposal::decode` and `Block::decode` in `core/src/block/mod.rs` decode the header and then the uncle headers. A block carrying an uncle header of another version therefore does not decode, on the proposal path and on the synchronization path alike. Every node reaches the same outcome, so a leader cannot split the network with such an entry. The note under rule 10 of Block Header Validation, which lists the constraints the serialization schema already rejects, names the version of each entry next to the `MAX_UNCLES` bound.

## No verdict, and why none is needed

A frame that does not decode is discarded with no verdict against a `block_id`, as for any other decoding failure. The node drops such a frame in `decode_proposal` and `decode_block` (`services/chain/chain-network/src/network/adapters/libp2p.rs`) before any block ID is computed. A verdict is not needed for safety: `block_id` covers the version byte of the header and, through `body_root`, those of the carried uncle headers. Every copy of the block those bytes name holds the same version bytes, so no copy of it decodes at any node, and the block is never accepted. A tampered copy of a genuine block, with one version byte changed, also fails to decode and leaves no verdict, so it cannot censor the genuine block.

## Costs

A node cannot tell a block of a version it does not implement from a malformed frame. It discards both alike and records nothing, so a node that has not upgraded drops the blocks of a new version without a verdict. A copy with a wrong version is decoded again each time it arrives; the check costs one byte read.

## Upgrades

This RFC fixes the single version `0x01`. [Versioning and Protocol Upgrades](../cryptarchia-protocol.md#versioning-and-protocol-upgrades) schedules a new version by block height.

> **TODO (author):** are the rules for uncle headers across a version change (a block of a new version carrying an uncle header of the previous one, inside the uncle window) left to the upgrade that defines the new version?

# Details

## 1. The version is a decoding rule for every header

In [Header](../bedrock-block-construction.md#header), the `bedrock_version` bullet states:

- the field is the version of the header structure and signals protocol upgrades, linking [Versioning and Protocol Upgrades](../cryptarchia-protocol.md#versioning-and-protocol-upgrades);
- its value `0x01` is a rule of the [Canonical Encoding](../bedrock-block-construction.md#canonical-encoding), for the block's own `header` and each entry of `uncle_headers`;
- a header of another version does not decode, the frame carrying it is discarded with no verdict, and no verdict is needed since `block_id` covers the byte, directly and through `body_root`;
- the value is checked at decoding because the version tells a node which rules parse the rest of the header.

The schema comment follows:

```diff
-Version           = Byte            ; fixed to 0x01
+Version           = Byte            ; MUST be 0x01
```

In [Block Proposal Validation](../bedrock-block-construction.md#block-proposal-validation), step 1 (Decoding) adds the check: the `bedrock_version` of the `header` and of every entry of `uncle_headers` must be `0x01`. The check discharges rule 1 of Block Header Validation, so step 2 (Header Validation) applies rules 5 through 9.

## 2. Rule 1 of Block Header Validation

Rule 1 of [Block Header Validation](../cryptarchia-protocol.md#block-header-validation) covers the carried uncle headers. Its formula is $`header.\text{bedrock\_version} = 1`$, and $`U.\text{bedrock\_version} = 1`$ for every $`U \in uncle\_headers`$, and its text reads:

> Ensure the bedrock version of the header and of every carried uncle header. The value is a rule of the Canonical Encoding, so a block holding a header of another version does not decode and this rule holds of every decoded block, and a copy holding another version is discarded without a verdict ([Header](../bedrock-block-construction.md#header)).

The note under rule 10 lists the version of each entry (rule 1) with the `MAX_UNCLES` bound as constraints of the serialization schema, rejected at decode time.

## 3. The verdict classification

"A wrong version" leaves the examples of failures that condemn the block the header names, in [Reference Resolution](../bedrock-block-construction.md#reference-resolution) and at the end of [Block Proposal Validation](../bedrock-block-construction.md#block-proposal-validation). Reference Resolution adds one sentence: a header of another version does not decode, so no copy of the block it names is ever validated.

## Chores

- The rule 1 formula reads `header.bedrock_version`, the name of the field.
- The sentences of Block Construction touched above use colons, commas and parentheses in place of dashes.
- Block Construction, Validation and Execution revision 1.5.1; Cryptarchia Protocol revision 1.3.3.

# Implementation

- [ ] No change to decoding: the node already rejects every header, uncle headers included, whose version byte is not `0x01` (`core/src/header/mod.rs`, test `header_with_a_version_byte_other_than_one_is_rejected`).
- [ ] Add a test decoding a proposal and a block that carry an uncle header with version byte `0x02`, both rejected.
- [ ] Verify the implementation matches this specification.

# Affected Specifications

| Specification | Status | Note |
| --- | --- | --- |
| [Block Construction, Validation and Execution](../bedrock-block-construction.md) | Modified | Revision 1.5.1 |
| [Cryptarchia Protocol](../cryptarchia-protocol.md) | Modified | Revision 1.3.3 |
