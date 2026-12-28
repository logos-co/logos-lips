# [RFC] Cryptarchia-Sync: Give up on IBD tips that cannot be downloaded

**Motivation and proposal:** [PR #605](https://github.com/logos-co/logos-lips/pull/605)

## Change log

| **Revision** | **Description** | **Date** |
| --- | --- | --- |
| v1 | Initial RFC | 2026-12-15 |

## Reviewer Orientation

Single-document change to [Initial Block Download](../cryptarchia-bootstr-sync.md#initial-block-download) in [Cryptarchia Bootstrapping & Synchronization](#affected-specifications).

# Discussion

IBD completes when every tip fetched in a round is in the local block tree. An IBD peer on a tip that no peer can serve, such as a dead fork, keeps IBD from ever completing ([logos-blockchain#4365](https://github.com/logos-blockchain/logos-blockchain/issues/4365)).

The node now gives up on a tip that is fetched and still not in the local block tree for more than `N_tip` rounds in a row. IBD completes once every fetched tip is in the local block tree or given up on. If every fetched tip is given up on, the node has caught up with no IBD peer and IBD fails, as it does when no IBD peer returns a tip.

# Details

- New constant `N_tip`, IBD Tip Download Attempts: 10 (recommended).
- [Initial Block Download](../cryptarchia-bootstr-sync.md#initial-block-download) states the rule above, in its text and in the `initial_block_download` pseudocode.
- The [Overview](../cryptarchia-bootstr-sync.md#overview) flowchart names "no tip downloadable" as a failure.

The Cryptarchia Bootstrapping & Synchronization revision is 1.3.0.

# Implementation

- [x] [logos-blockchain#4404](https://github.com/logos-blockchain/logos-blockchain/pull/4404)

# Affected Specifications

| Specification | Status | Note |
| --- | --- | --- |
| [Cryptarchia Bootstrapping & Synchronization](../cryptarchia-bootstr-sync.md) | Modified | Revision 1.3.0 |
