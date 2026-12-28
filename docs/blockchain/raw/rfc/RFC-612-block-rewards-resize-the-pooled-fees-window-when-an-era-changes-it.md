# [RFC] Block Rewards: Resize the pooled fees window when an era changes it

**Motivation and proposal:** [PR #612](https://github.com/logos-co/logos-lips/pull/612)

## Change log

| **Revision** | **Description** | **Date** |
| --- | --- | --- |
| v1 | Initial RFC | 2026-12-18 |

## Reviewer Orientation

Single-document change: read [Deterministic Implementation](../block-rewards.md#deterministic-implementation) of Block Rewards, [details](#1-the-window-follows-the-era). Check the three-line window update against the node's `PooledFeesWindow::with_block`.

# Discussion

## Why a larger window starts over

Growing the window by padding it with zeros would keep the old fees in it for longer. A fee is paid $`1/T`$ in each block it stays in the window. A fee that stayed beyond the $`T`$ blocks of the era that pooled it could be paid more than in full. Starting over pays no older fee again. What the old fees did not pay out stays in the pool.

## Compatibility

The node implements this rule and tests it (`with_block` and its tests in [`ledger/src/block_rewards.rs`](https://github.com/logos-blockchain/logos-blockchain/blob/f91398e719/ledger/src/block_rewards.rs)). No era in use changes $`T`$, so no current value changes.

# Details

## 1. The window follows the era

[Deterministic Implementation](../block-rewards.md#deterministic-implementation):

- `pooled_fees_window` holds the pooled fees of the last $`T`$ blocks, $`T`$ of the era of the block. When a block's era sets a smaller $`T`$ than the window holds, the window drops its oldest blocks. When it sets a larger $`T`$, the window starts over with `0` for every block.
- The update of a block:

```diff
 pooled_fees = get_collected_fees(block) - pow_share
-pooled_fees_window = pooled_fees_window[1:] + [pooled_fees]
+if FEE_WINDOW > len(pooled_fees_window):
+    pooled_fees_window = [0] * FEE_WINDOW
+pooled_fees_window = pooled_fees_window[len(pooled_fees_window) - FEE_WINDOW + 1:] + [pooled_fees]
 release, payout = block_reward(total_stake, pooled_fees_window, rewards_reserve)
```

With an unchanged $`T`$ the update is the same as before.

## Chores

- "the last 120 blocks" becomes "the last $`T`$ blocks", "across the 120 blocks of its window" becomes "across the $`T`$ blocks", and the comment of `block_reward` says `FEE_WINDOW`. The worked equations and the Annex keep 120, as they evaluate $`T = 120`$.

# Implementation

- [x] Resize the window at an era change: drop the oldest blocks when $`T`$ shrinks, start over when it grows (`PooledFeesWindow::with_block`, [`ledger/src/block_rewards.rs`](https://github.com/logos-blockchain/logos-blockchain/blob/f91398e719/ledger/src/block_rewards.rs))
- [x] Tests for a shrinking and a growing window (`an_era_shrinking_the_window_drops_its_oldest_blocks`, `an_era_growing_the_window_resets_it`, same file)
- [ ] Verify the implementation matches this specification

# Affected Specifications

| Specification | Status | Note |
| --- | --- | --- |
| [Block Rewards](../block-rewards.md) | Modified | 1.5.0: the window follows the $`T`$ of the era |
