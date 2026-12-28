# [RFC] Cryptarchia-Sync: Bootstrap after a restart unless a short absence is established

**Motivation and proposal:** [PR #584](https://github.com/logos-co/logos-lips/pull/584)

## Change log

| **Revision** | **Description** | **Date** |
| --- | --- | --- |
| v1 | Initial RFC | 2026-12-03 |

## Reviewer Orientation

Single-document change. Read the PR's Motivation first, then [Setting the Fork Choice Rule](../cryptarchia-bootstr-sync.md#setting-the-fork-choice-rule) in [Cryptarchia Bootstrapping & Synchronization](#affected-specifications). Check that a restarting node reaches the Online rule only through an established offline time of at most `T_offline`, and that the [Offline Grace Period](../cryptarchia-bootstr-sync.md#offline-grace-period) and [Offline Duration Measurement](../cryptarchia-bootstr-sync.md#offline-duration-measurement) sections and the flowchart say the same.

# Discussion

## The Bootstrap rule is the default after a restart

The [Online rule](../fork-choice.md#online-fork-choice-rule) ignores every fork that diverges more than `k` blocks back, so a node that starts with it after a long absence and first receives a fork of `k` blocks that a peer built in the meantime commits to that fork and can never revert it. The [Bootstrap rule](../fork-choice.md#bootstrap-fork-choice-rule) compares such deep forks by the density of their blocks after the divergence, so the node switches to the honest chain when it arrives. A node that cannot show its absence was short has no ground to rule out a fork of that length, so it uses the Bootstrap rule. The Online rule is the exception that a node earns by establishing a short absence, and the specification states the reason where the rule is defined.

## What the node does

`choose_engine_state` in `services/chain/chain-service/src/bootstrap/state.rs` picks the rule on startup. It uses the Bootstrap rule when the latest immutable block is the genesis block, when the operator sets `force_bootstrap`, when the recorded state is older than the grace period, and when the elapsed time cannot be measured because the clock reads earlier than the record ("Be conservative and bootstrap"). Within the grace period it resumes the recorded state, so a node that was still bootstrapping keeps the Bootstrap rule. These cases already match the specification.

One case does not: with no recorded state and a latest immutable block other than the genesis block, the node starts with the Online rule. That is the case of a node whose record was lost or never written, and it changes to the Bootstrap rule (see [Implementation](#implementation)).

## Costs

A node that restarts without a usable record keeps the Bootstrap rule for the [Prolonged Bootstrap Period](../cryptarchia-bootstr-sync.md#prolonged-bootstrap-period), 24 hours, and does not propose blocks during that time, even when it was offline for only a few minutes. A lost record therefore costs a stake holder a day of block proposals. The protocol gives the operator a flag to force the Bootstrap rule and none to force the Online rule, so the operator cannot shorten that day.

The measurement trusts the local clock. A clock set back by less than the time the node was offline makes a long absence read as a short one, and the node cannot detect it; only a clock that reads earlier than the record is detected.

# Details

## 1. Setting the Fork Choice Rule

The restart case of [Setting the Fork Choice Rule](../cryptarchia-bootstr-sync.md#setting-the-fork-choice-rule) lists every restart that does not establish a short absence as a Bootstrap trigger:

```diff
-- A node is restarting after being offline longer than T_offline (20 minutes).
+- A node is restarting without establishing that it has been offline for at most T_offline (20 minutes).
   ...
-  If it is certain that a node has been offline longer than the offline grace period
-  T_offline since it last used the Online rule, the node uses the Bootstrap rule upon
-  startup. Otherwise, it starts with the Online rule.
+  A node starts with the Online rule only if it can establish that it has been offline
+  for at most the offline grace period T_offline since it last used the Online rule.
+  In every other case, including when it cannot measure how long it has been offline,
+  it uses the Bootstrap rule upon startup. Starting with the Online rule after an
+  absence of unknown length can commit the node to a fork that a peer grew while the
+  node was offline, as the example in Offline Grace Period shows.
```

## 2. The sections that restate the choice

- The [Overview](../cryptarchia-bootstr-sync.md#overview) flowchart's restart condition reads "Restarting without a short absence established?".
- In [Offline Grace Period](../cryptarchia-bootstr-sync.md#offline-grace-period), the syncing node of the example uses the Bootstrap rule unless it establishes an absence of at most `T_offline`, and the disadvantage of the Prolonged Bootstrap Period applies to a node that was offline longer than `T_offline` or cannot establish how long it was offline.
- [Offline Duration Measurement](../cryptarchia-bootstr-sync.md#offline-duration-measurement) states that a node whose timestamp is missing or unreadable, or whose current time is earlier than the recorded one, cannot establish how long it has been offline and uses the Bootstrap rule.

The Cryptarchia Bootstrapping & Synchronization revision is 1.2.0.

# Implementation

- [ ] In `choose_engine_state` (`services/chain/chain-service/src/bootstrap/state.rs`), return `State::Bootstrapping` when `last_engine_state` is `None`, in place of `State::Online`.
- [ ] Make the test `with_non_genesis_lib`, a non-genesis latest immutable block with no recorded state, expect `State::Bootstrapping`.
- [ ] Verify the implementation matches this specification.

# Affected Specifications

| Specification | Status | Note |
| --- | --- | --- |
| [Cryptarchia Bootstrapping & Synchronization](../cryptarchia-bootstr-sync.md) | Modified | Revision 1.2.0 |
