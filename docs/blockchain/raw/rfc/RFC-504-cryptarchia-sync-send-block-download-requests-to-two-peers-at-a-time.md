# [RFC] Cryptarchia-Sync: Send block download requests to two peers at a time

**Motivation and proposal:** [PR #504](https://github.com/logos-co/logos-lips/pull/504)

## Change log

| **Revision** | **Description** | **Date** |
| --- | --- | --- |
| v1 | Initial RFC | 2026-10-26 |
| v2 | An unresponsive peer is chosen after every other peer instead of being left out, and an IBD peer is never unresponsive, so that an attacker who drops some of a node's requests cannot keep honest peers out of its downloads | 2026-10-26 |
| v3 | A peer also times out when the node cannot connect to it, unless a different peer answers the connection, so that a discovered peer that cannot be reached is chosen last | 2026-10-29 |
| v4 | Master merged: the revision row becomes 1.2.0. | 2026-12-02 |
| v5 | A download request goes to one selected peer at a time, in random order, and moves to the next peer when a peer fails or times out (#591). The title changes to match. | 2026-12-08 |
|  | Removed the unresponsive state, `N_timeout`, `T_unresp`, the IBD-peer exception and the counting of failed connections. With one peer asked at a time, choosing unresponsive peers last would let an attacker who drops a few requests keep honest peers behind one responsive peer of its own. | 2026-12-08 |
|  | Renamed the document from `RFC-504-cryptarchia-sync-prefer-responsive-peers-for-block-downloads.md`. Details and Affected Specifications name revision 1.2.0. | 2026-12-08 |
| v6 | The request is open at two peers at a time instead of one, which settles v5's open question on the first attempt. The title changes to match. | 2026-12-08 |
|  | Renamed the document from `RFC-504-cryptarchia-sync-send-block-download-requests-to-one-peer-at-a-time.md`. | 2026-12-08 |
| v7 | Master merged: the revision row becomes 1.5.0, and links follow the document's new name `cryptarchia-bootstr-sync.md`. | 2026-12-21 |
| v8 | A response is used only once its first block is valid, and a first item `"NoMoreBlock"` fails. The node closes the other peer's stream once it uses a response. When the used peer fails part-way, the request ends, and the next request starts from the last valid block. A block already in the local tree is skipped. | 2026-12-21 |
| v9 | A download ends when a response adds no block to the local tree, so a known block followed by an invalid one, an error or silence no longer repeats the request. | 2026-12-21 |

## Reviewer Orientation

Single-document change. Read the PR's Motivation first, then [two peers at a time](#1-two-peers-at-a-time) and [the timeout](#2-a-peer-times-out) in [Cryptarchia Bootstrapping & Synchronization](#affected-specifications). Check when the node moves to the next peer, that a response is used only once its first block is valid, what a part-way failure does ([after the first block](#3-after-the-first-block)), and that the list mixes connected and discovered peers.

# Discussion

## What two peers at a time save

Today a request goes to up to `N_conn + N_disc`, 32, peers at once. Each of them starts to stream blocks, and the node uses the first response and drops the others. A dropped peer keeps sending until it sees its stream close. A request also connects to as many as 16 discovered peers. When the first two peers in the list answer, a request now reaches two peers and opens at most two new connections. A batch then crosses the network at most twice.

## Why two peers

A silent peer delays the request by `T_resp`, unless another peer that answers has the request at the same time. With the request open at two peers, one silent peer among them costs nothing. The cost is a second copy of a batch whenever both peers answer.

A silent peer causes delay only while every peer that has the request is silent. With `s` silent peers among `n` selected peers in random order:

- one peer at a time, the node asks on average `s / (n − s + 1)` silent peers before the first one that answers;
- two peers at a time, the request waits `T_resp` once for each leading pair of silent peers, on average the sum over `j ≥ 1` of the probability that the first `2j` peers are all silent.

A simulation of 200,000 random orders per row agrees with both formulas to within 0.01 s. With 32 selected peers and `T_resp` of 5 seconds, the mean delay per request is:

| Silent peers among the 32 | One peer at a time | Two peers at a time |
| --- | --- | --- |
| 1 | 0.16 s | 0 s |
| 2 | 0.32 s | 0.01 s |
| 4 | 0.69 s | 0.06 s |
| 8 | 1.60 s | 0.29 s |
| 16 | 4.71 s | 1.51 s |

A peer that rejects the request or refuses the connection costs only its round trip. A discovered peer that has left the network costs the connection attempt, up to the transport's handshake timeout.

## Peer order

The node puts connected and discovered peers in one list, in random order. Selecting Peers for Downloading selects discovered peers to spread requests beyond the current connections, which are often the peers the node bootstrapped from. A random order keeps that. When both pools are full, each of the first two peers is a discovered peer with probability `N_disc / (N_conn + N_disc)`, which is 1/2 with the recommended values. An implementer who lowers `N_disc` sends more first attempts to connected peers.

Asking connected peers first would open fewer connections. Most requests would then go to the current connections, which for a new node are mostly its bootstrap peers.

## Why responsive peers are not preferred

Choosing a peer that keeps timing out after every other peer would save the delay it causes. Asked two at a time, such a peer receives a request only when the peers ahead of it fail. An attacker on the node's network path could make each honest peer time out by dropping three requests to it every five minutes. With one responsive peer of its own in the list, the attacker's peer would then be among the first two on nearly every request. In random order, the attacker must drop the request to every honest peer that receives it before or with its own peer, on every request.

## After the first block

A peer is chosen by its first valid block, not by its first item. A fast peer that answers with no block, or with an invalid one, fails like a silent peer, and the request moves on to the next peer.

Once a response is used, the node closes the other peer's stream, so at most one batch crosses the network after the first block. If the used peer then sends an invalid block, fails or times out, the request ends, and `download_blocks` sends the next request from the last valid block. That costs one round trip per part-way failure. A request that ends this way has delivered at least one valid block. The download goes on only if that response added a block to the local tree. Otherwise a peer that answers with a known block and then fails would be asked the same request again and again.

## What the rule does not defend against

A malicious peer among the first two can send its first item before the other peer does. It can then send each block just under `T_resp` after the previous one, and so serve that request slowly. The next request of the download selects peers in a new random order. Today such a peer serves a request whenever its first item arrives first among all 32.

## Why the specification states the timeout

Without a time limit, a node cannot tell a silent peer from a slow one, and it would wait on two silent peers without end. 5 seconds is the timeout the reference implementation already uses for each message, a reply or a streamed block.

# Details

## 1. Two peers at a time

[Selecting Peers for Downloading](../cryptarchia-bootstr-sync.md#selecting-peers-for-downloading) orders the selected peers and sends the request to them two at a time:

```diff
 3. Randomly select up to $`N_\text{disc}`$ peers from the peers that are discovered (e.g. via the peer discovery protocol) but not connected. The node connects to them to send the request.
+4. Put all selected peers in one list, in random order.

-The node sends the same request to all selected peers concurrently. It reads the first item of each response, and uses the response of the first peer whose first item is not an error. All other responses are dropped. If no peer returns a usable response, the request is considered failed.
+The node sends the request to the first two peers of the list. A peer fails if it cannot be reached, rejects the request, returns an error or `"NoMoreBlock"` as the first item of its response, returns an invalid first block, or times out before its first block. Each time a peer fails, the node sends the request to the next peer of the list, so that the request is open at up to two peers at a time. The node uses the response of the first peer whose first block is valid, and closes the stream of the other peer. If every selected peer fails, the request is considered failed.
+
+If the used peer sends an invalid block, fails or times out after its first block, the request ends, and the node sends its next request from the last valid block ([Downloading Blocks](#downloading-blocks)).
```

`select_peers` shuffles the list, and `send_request_to_peers` asks two peers at a time:

```diff
     discovered = (discovered_peers() & eligible) - connected
-    return random.sample(connected, min(N_conn, len(connected))) \
+    peers = random.sample(connected, min(N_conn, len(connected))) \
         + random.sample(discovered, min(N_disc, len(discovered)))
+    random.shuffle(peers)
+    return peers

 def send_request_to_peers(peers: List[Node], req: DownloadBlocksRequest) -> Optional[DownloadBlocksResponse]:
-    # Send the request to all peers concurrently.
+    # Send the request to two peers at a time, in order.
-    # Return the first response whose first item is not an error.
-    # Return None if no such response arrives.
+    # Return the first response whose first block is valid, and close the stream of the other peer.
+    # Return None if every peer fails.
     ...
```

## 2. A peer times out

[Downloading Blocks](../cryptarchia-bootstr-sync.md#downloading-blocks) gains the timeout after the rule on rejections:

```diff
 The requesting node treats the rejection as a failed request.
+A peer **times out** on a request if it neither rejects the request nor begins its response within $`T_\text{resp}`$ of the node sending it.
+It also times out if the node is reading its `DownloadBlocksResponse` and the next item does not arrive within $`T_\text{resp}`$ of the previous one.
+The node stops reading from a peer that times out.
```

A timeout during the stream ends that response. `download_blocks` then sends the next request of the download, as it does when a response ends.

## 3. After the first block

`download_blocks` in [Downloading Blocks](../cryptarchia-bootstr-sync.md#downloading-blocks) skips a block already in the local tree, sends the next request when the used peer fails part-way instead of ending the download, and ends the download when a response adds no block to the local tree:

```diff
-        num_received = 0
-        for block in resp.blocks():
-            num_received += 1
-            latest_downloaded = block
-            try:
-                # Run the chain maintenance defined in the Cryptarchia spec.
-                local_tree.on_block(block)
-                # Early stop if the target has been reached.
-                if block == req.target_block:
-                    return
-            except:
-                return
+        num_added = 0
+        try:
+            for block in resp.blocks():
+                # Skip a block already in the local tree.
+                if not local_tree.has(block.id):
+                    # Run the chain maintenance defined in the Cryptarchia spec.
+                    local_tree.on_block(block)
+                    num_added += 1
+                latest_downloaded = block
+                # Early stop if the target has been reached.
+                if block == req.target_block:
+                    return
+        except:
+            # The used peer sent an invalid block, failed or timed out:
+            # send the next request from the last valid block.
+            pass

-        # Stop if the response contained no block.
-        if num_received == 0:
+        # Stop if the response added no block to the local tree.
+        if num_added == 0:
             return
```

## 4. The response timeout

[Constants](../cryptarchia-bootstr-sync.md#constants) gains its value:

```diff
 | $`N_\text{disc}`$ | Discovered Peers per Download | … | 16 (recommended) |
+| $`T_\text{resp}`$ | Response Timeout | The time a peer has to reject a request, begin its response, or send the next item of a response, as defined in [Downloading Blocks](#downloading-blocks). Implementers can choose a different value. | 5 seconds (recommended) |
```

## Chores

- The paragraph on the duplicate traffic of sending one request to many peers is removed, with the sending it describes.
- The comments in `download_blocks` say the request goes to the selected peers two at a time, and that `None` means every selected peer failed.
- Revision History: row 1.5.0.

# Implementation

- [ ] Send a download request to two peers at a time in `request_blocks_from_peers` (`services/chain/chain-network/src/network/adapters/libp2p.rs`), in place of `select_ok` over every selected peer. Send it to the next peer each time a peer cannot be reached, returns a `Failure` reply, an error or `NoMoreBlock` as its first item, returns an invalid first block, or does not send its first block within `T_resp`. Close the other stream once a response is used.
- [ ] Put the selected peers in one random list. Today `choose_peers_to_request_blocks` returns the discovered peers, then the connected ones.
- [ ] When the used peer sends an invalid block, fails or times out after its first block, end the request and send the next one from the last valid block. Skip a block already in the local tree. End the download when a response adds no block to the tree.
- [ ] Check that `peer_response_timeout` (5 seconds, `libp2p/src/config/mod.rs`) bounds the first item and each later block of a download, and that a timeout during the stream ends the response without ending the download.
- [ ] Add tests: when the first two peers answer, no third peer receives the request; one silent peer among the first two delays nothing; when both are silent, the next two receive the request after `T_resp`; a peer that rejects passes the request on at once; a peer whose first block is invalid passes the request on, and its blocks are not applied; a part-way failure leads to a next request from the last valid block; a known block followed by an invalid block, an error or silence ends the download; the request fails when every peer fails; the list mixes connected and discovered peers.
- [ ] Verify the implementation matches this specification.

# Affected Specifications

| Specification | Status | Note |
| --- | --- | --- |
| [Cryptarchia Bootstrapping & Synchronization](../cryptarchia-bootstr-sync.md) | Modified | 1.5.0 |
