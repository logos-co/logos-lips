# [RFC] Cryptarchia-Sync: Send tip ancestors in the first download request

**Motivation and proposal:** [PR #593](https://github.com/logos-co/logos-lips/pull/593)

## Change log

| **Revision** | **Description** | **Date** |
| --- | --- | --- |
| v1 | Initial RFC | 2026-12-08 |
| v2 | Master merged: the revision row becomes 1.5.0, and links follow the documents' new names `cryptarchia-bootstr-sync.md` and `cryptarchia-protocol.md`. | 2026-12-21 |

## Reviewer Orientation

Single-document change. Read [Downloading Blocks](../cryptarchia-bootstr-sync.md#downloading-blocks) from the paragraph on `KnownBlocks` to the paragraph after `download_blocks`. Focus on which blocks the first request lists, [change 1](#1-the-first-request-lists-ancestors-of-the-local-tip).

# Discussion

### Blocks sent again

Let d be the number of blocks between the fork point and the requester's tip, so the tip's parent is the fork point when d is 1. The responder does not have the tip. It starts the stream at the highest listed block that is on its own chain. With this change, that is the ancestor at the smallest listed depth that is at least d. The requester then receives again that depth minus d blocks.

| Fork depth d | Blocks sent again today | Blocks sent again with this change |
| --- | --- | --- |
| 1 or 2 | every block above the latest immutable block, up to the fork point | 0 |
| 3 | same | 1 |
| 5 | same | 3 |
| 9 | same | 7 |
| 16 | same | 0 |
| 17 or more | same | same as today |

In the example of #536 the latest immutable block is 2,159 blocks below the fork point and d is 1. Today the responder sends those 2,159 blocks again. With this change it sends none.

### Choice of depths

Powers of two keep the blocks sent again below d for every fork up to 16 blocks deep. Five depths use the five entries the list already allows, so no parameter is added.

Forks deeper than 16 blocks still start at the latest immutable block. Is that acceptable? Depths spaced from the tip to the latest immutable block would bound the blocks sent again for every fork depth. The cost is more blocks sent again for short forks. With the latest immutable block 2,160 blocks below the tip, each depth is about 4.6 times the previous one: 1, 5, 22, 100 and 465. A fork 2 blocks deep then gets 3 blocks sent again instead of 0.

### Option not taken: one optional block

#536 also proposed replacing the list with a single optional block, `latest_downloaded: Optional[BlockId]`. That changes the request's wire format, and it keeps sending again the blocks this change avoids.

### Blocks sent again are skipped

#536 states that the download aborts at the first block sent again. [Chain Maintenance](../cryptarchia-protocol.md#chain-maintenance) ignores a block already in the block tree, and the node skips it (`DoNotProcessBlock::AlreadyApplied`). Sending blocks again costs bandwidth but does not fail the download, so the specification needs no change for it.

### Compatibility

Only what a requester sends changes. A responder already accepts up to five additional blocks and starts at the highest common ancestor, so it needs no change. On a first request it now looks up as many as five more blocks, within the limit it already enforces. A requester that keeps sending an empty list still works with every responder, and receives blocks again as it does today.

# Details

## 1. The first request lists ancestors of the local tip

In [Downloading Blocks](../cryptarchia-bootstr-sync.md#downloading-blocks), `download_blocks` fills `additional_blocks` on the first request of a download from a new function, `tip_ancestors`:

```diff
                 latest_immutable_block=local_tree.latest_immutable_block().id,
-                # Provide the latest downloaded block as well
-                # to avoid downloading duplicate blocks
-                additional_blocks=[latest_downloaded.id] if latest_downloaded is not None else [],
+                # Provide the latest downloaded block, or the ancestors of the local tip
+                # on the first request, to avoid downloading duplicate blocks
+                additional_blocks=[latest_downloaded.id] if latest_downloaded is not None
+                    else tip_ancestors(local_tree),
```

```python
def tip_ancestors(local_tree: Tree) -> list[BlockId]:
    tip = local_tree.tip()
    lib = local_tree.latest_immutable_block()
    return [
        local_tree.ancestor(tip, depth).id
        for depth in (1, 2, 4, 8, 16)
        if tip.height - depth > lib.height
    ]
```

A new paragraph after the code states the rule. The list holds the ancestors of the local tip 1, 2, 4, 8 and 16 blocks below it, one for each of the five entries the list allows. It leaves out an ancestor that is not above the latest immutable block. The paragraph also defines `local_tree.ancestor(block, depth)`. Later requests of the download still list only the latest downloaded block.

## 2. The requester no longer chooses the additional blocks

The sentence "The requesting node can include any block it believes could assist in this process to the `KnownBlocks.additional_blocks`" is removed. [Change 1](#1-the-first-request-lists-ancestors-of-the-local-tip) now states what the list holds.

## Chores

- Revision History: row 1.5.0.

# Implementation

- [ ] Node: on the first request of a download, send the ancestors of the local tip 1, 2, 4, 8 and 16 blocks below it that are above the latest immutable block, in place of an empty `AdditionalBlocks` (`OrphanBlocksDownloader::get_next_stream_input` in `services/chain/chain-network/src/sync/orphan_handler.rs`). IBD downloads go through the same downloader. `OrphanInfo` holds only the IDs of the tip and the latest immutable block, so the ancestors have to be read from the chain state.
- [ ] Add a test with a requester whose tip is on a fork the responder lacks. For each fork depth from 1 to 16, the requester receives fewer blocks it already has than the fork is deep.
- [ ] Verify the implementation matches this specification.

# Affected Specifications

| Specification | Status | Note |
| --- | --- | --- |
| [Cryptarchia Bootstrapping & Synchronization](../cryptarchia-bootstr-sync.md) | Modified | 1.5.0 |
