# [RFC] Proof-of-Work: Check a reward claim against the chain its block extends

**Motivation and proposal:** [PR #572](https://github.com/logos-co/logos-lips/pull/572)

## Change log

| **Revision** | **Description** | **Date** |
| --- | --- | --- |
| v1 | Initial RFC | 2026-12-01 |
| v2 | The `block_slots` comment names the chain the validated block extends; the `BlockHash` comment of the Mantle Encoding and the claim lookup of the Gas Cost Determination follow the rule, each with a revision row | 2026-12-01 |

## Reviewer Orientation

Read the PR's Motivation first.

| # | Priority | Document / Change | What to look for |
| --- | --- | --- | --- |
| 1 | Critical | **Start here**: [the claim check](#1-the-referenced-block-is-on-the-chain-the-including-block-extends) in [Proof of Work](#affected-specifications) | every place naming the referenced block ties it to the chain of the block including the claim; nothing in the check reads the chain the validating node follows |
| 2 | Low | [Mantle Encoding and Gas Cost Determination](#chores) | skim: the two other mentions of the referenced block |

# Discussion

## The chain the block extends

A block's validity must be the same at every node, whichever fork that node follows when it validates the block. The node validating a block holds the block and the chain it extends, and nothing else is shared by every node. So the referenced block is looked up among the ancestors of the block including the claim, within the acceptance window. The [uncle rules of Cryptarchia](../cryptarchia-protocol.md#uncle-references) are stated against the same chain, for the same reason.

The node already checks claims this way. `Ledger::prepare_update` (`ledger/src/lib.rs`) validates a block against the ledger state of its parent. That state carries the `block_slots` map of `PowState` (`ledger/src/mantle/pow/mod.rs`): each applied block records its slot in the state it produces, and entries leave once outside the acceptance window. `ClaimPoWRewardVerificationContext::accept_claim` (`core/src/mantle/ops/pow.rs`) rejects a claim whose block is not in that map with `MissingBlock`, and one too old with `OutOfWindowSlot`. The map of a block's state therefore holds only blocks of that block's own chain.

The node records a block in its map before it applies that block's transactions, so the map also holds the block including the claim. No claim can reference it: the Block ID commits to the transactions through `body_root` ([Block ID](../cryptarchia-protocol.md#block-id)), so a claim would have to contain the hash of a block that contains the claim. The two lookups accept the same claims.

## Cost

A claim is valid only in blocks that descend from the block it references. If that block leaves the chain in a fork, the claim cannot be included on the winning chain, and its ticket cannot be moved to another block, since the ticket hashes `block_hash`. The miner mines again against a block of the winning chain. A miner lowers this risk by referencing a block some depth below its tip, which leaves less of the 300-slot window to get the claim included.

# Details

## 1. The referenced block is on the chain the including block extends

In [Proof of Work](../proof-of-work.md), the referenced block of a `CLAIM_POW_REWARD` must be on the chain the block including the claim extends (the ancestors of that block), and at most `WINDOW` slots older than that block. Step 2 of [CLAIM_POW_REWARD](../proof-of-work.md#claim_pow_reward) validation:

```diff
-# 2. The referenced block must be canonical and within the acceptance window.
-block = get_block_from_hash(claim.block_hash)   # None if unknown or not canonical
+# 2. The referenced block must be on the chain the block including this claim extends,
+#    and within the acceptance window.
+block = get_block_from_hash(claim.block_hash)   # None unless a block of that chain
 assert block is not None
 assert 0 <= current_slot - block.slot <= WINDOW
```

The same rule replaces "canonical" in the list of claim checks of the Protocol section and in [Acceptance Window](../proof-of-work.md#acceptance-window), which also gains its rationale: the check reads only the block and the chain it extends, so every node reaches the same verdict on the block whichever fork it follows, and a claim is valid only in the blocks that descend from the block it references.

The validator state `block_slots` holds the slots of the recent blocks of the chain the validated block extends, and the payload comment of `block_hash` names the recent block the solution is anchored to.

The Proof of Work revision is 1.4.1.

## Chores

- [Mantle Transaction Encoding](../bedrock-mantle-encoding.md#proof-of-work-operations): the comment of `BlockHash` in `ClaimPowReward` reads "Block ID of the recent block the solution is anchored to", as the payload comment of Proof of Work. Revision 2.2.2.
- [Gas Cost Determination](../analysis-gas-cost-determination.md#claim-pow-reward): the Execution Gas of `CLAIM_POW_REWARD` covers "the lookup confirming the referenced block is on the chain the including block extends and within the acceptance window". The gas value does not move. Revision 1.8.3.

# Implementation

- [ ] Add a ledger test with two branches from one parent: a block on one branch carrying a claim that references a block of the other branch is rejected with `MissingBlock`, and the same claim is accepted in a block of the branch it references.
- [ ] Verify the implementation matches this specification.

# Affected Specifications

| Specification | Status | Note |
| --- | --- | --- |
| [Proof of Work](../proof-of-work.md) | Modified | Revision 1.4.1 |
| [Mantle Transaction Encoding](../bedrock-mantle-encoding.md) | Modified | Revision 2.2.2 |
| [Gas Cost Determination](../analysis-gas-cost-determination.md) | Modified | Revision 1.8.3 |
