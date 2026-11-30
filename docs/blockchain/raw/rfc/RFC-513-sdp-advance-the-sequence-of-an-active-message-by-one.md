# [RFC] SDP: Advance the sequence of an active message by one

**Motivation and proposal:** [PR #513](https://github.com/logos-co/logos-lips/pull/513)

## Change log

| **Revision** | **Description** | **Date** |
| --- | --- | --- |
| v1 | Initial RFC | 2026-11-04 |
| v2 | A withdraw message also carries the stored `sequence` plus one. Renamed the document from `RFC-513-sdp-advance-the-sequence-of-an-active-message-by-one.md` to match the new title | 2026-11-04 |
| v3 | A withdraw message carries no `nonce`, so the rule covers the active message alone. Renamed the document to `RFC-513-sdp-advance-the-sequence-of-an-active-message-by-one.md` to match the new title | 2026-11-30 |

## Reviewer Orientation

Read the PR's Motivation first.

| # | Priority | Document / Change | What to look for |
| --- | --- | --- | --- |
| 1 | Critical | **Start here** — [Service Declaration Protocol](#affected-specifications), [the sequence rule](#1-an-active-message-advances-the-sequence-by-one) | an active message carries the stored `sequence` plus one |
| 2 | Critical | [Mantle](#affected-specifications), [`SDP_ACTIVE` validation](#2-sdp_active-checks-the-increment) | the check matches the rule and does not wrap at 2³²−1 |

# Discussion

## Why the bound holds

A declaration's `sequence` changes only when the ledger accepts one of its active messages, and each accepted message adds one. The ledger accepts a single active message per node per attested epoch, included in the epoch that follows the one it attests to ([Active Message](../blend-protocol.md#active-message), [Message Timing](../bedrock-service-declaration-protocol.md#message-timing)). The `sequence` therefore grows by at most one per epoch. An epoch is 10⌊k/f⌋ = 648,000 slots of one second, 7.5 days ([Epoch Schedule](../cryptarchia-v1-protocol.md#epoch-schedule)). Reaching 2³²−1 would take 2³²−1 epochs, about 88 million years.

The bound relies on that limit of the service. A service that accepted several active messages per epoch from one declaration would rely on the fees of 2³²−1 transactions instead.

## A message is valid against one stored sequence

A message carrying the stored `sequence` plus one is valid against that stored value alone. A node builds its message from the `sequence` the ledger holds on the fork it is building on, and two events can change that value before the message is included:

- Another active message of the same declaration is accepted first. Only a holder of the `provider_id` key can produce one, and the metadata it carries is the node's own activity proof, so the declaration stays active and the node builds its message again.
- A reorganization drops the block that carried the last accepted active message, returning the stored `sequence` to its earlier value. A message already built for the higher value is then invalid, and the node builds it again for the lower one.

Under the previous rule a message survived both, because any greater `sequence` passed. A node must therefore read the `sequence` of the fork it builds on rather than count the messages it has sent.

## Alternatives

- **An active message keeps any greater `sequence`.** The rule today. One message at 2³²−1 ends the declaration's active messages, and with them its rewards, for the life of the declaration.
- **Sign the activity metadata with the key that produced it.** The [Proof of Quota](../proof-of-quota.md) commits the signing key of a blending token as a public input, but no part of the activity metadata is signed by that key: the `provider_id` alone signs the Operation. A signature by the signing key over the `mantle_txhash` would bind the proof to the transaction that carries it, as [every other Operation proof is bound](../bedrock-v1.1-mantle-specification.md#mantle-transaction-hash). It costs 64 bytes and one signature verification, and changes no proof. A holder of the `provider_id` key could then post no active message at all, so this reaches further than one increment. It reaches it for one service: the activity metadata is a service-specific variant, while the `sequence` rule holds for every service that declares. The two are complementary, and this one belongs to the Blend service.

## Compatibility

The reference node builds its active messages with the ledger's `sequence` plus one (`next_message_nonce` in `services/sdp/src/lib.rs`), so its messages already meet the rule and only validation changes. The chain has not launched, so no stored declaration needs a migration.

# Details

## 1. An active message advances the sequence by one

[Declaration Storage](../bedrock-service-declaration-protocol.md#declaration-storage) states the `sequence` rule:

```diff
 An active message is valid only if its `nonce`:
 - has the `created` of the `DeclarationInfo` as its `lifecycle_epoch`;
-- has a `sequence` greater than the `sequence` of the `nonce` of the `DeclarationInfo`.
+- has a `sequence` equal to the `sequence` of the `nonce` of the `DeclarationInfo` plus one.
```

## 2. `SDP_ACTIVE` checks the increment

[`SDP_ACTIVE`](../bedrock-v1.1-mantle-specification.md#sdp_active) validation compares the `sequence` with the stored one plus one:

```diff
 assert active.nonce >> 32 == declaration_info.created
-assert active.nonce & 0xFFFFFFFF > declaration_info.nonce & 0xFFFFFFFF
+assert active.nonce & 0xFFFFFFFF == (declaration_info.nonce & 0xFFFFFFFF) + 1
```

The sum is not reduced to 32 bits. Once the stored `sequence` is 2³²−1, no active message is valid. A withdraw message carries no `nonce` and is not checked against the `sequence`.

- The Service Declaration Protocol revision is 1.10.0, and the Mantle revision is 2.3.0.

# Implementation

- [ ] Accept an `SDPActiveOp` only if its `sequence` is the declaration's `sequence` plus one. `validate_nonce` (`core/src/mantle/ops/sdp/mod.rs`) accepts any greater `sequence` today, and serves `SDPWithdrawOp` as well until the withdraw message loses its `nonce`. Compute the sum with checked addition, so that a stored `u32::MAX` rejects every message instead of wrapping to 0.
- [ ] Add tests: a message at the stored `sequence` plus one is accepted; one that skips a `sequence` or repeats the stored one is rejected; no message is accepted once the stored `sequence` is `u32::MAX`.
- [ ] Verify the implementation matches this specification.

# Affected Specifications

| Specification | Status | Note |
| --- | --- | --- |
| [Service Declaration Protocol](../bedrock-service-declaration-protocol.md) | Modified | Revision 1.10.0 |
| [Mantle](../bedrock-v1.1-mantle-specification.md) | Modified | Revision 2.3.0 |
