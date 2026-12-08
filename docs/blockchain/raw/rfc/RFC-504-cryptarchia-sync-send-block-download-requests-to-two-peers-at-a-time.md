# [RFC] Cryptarchia-Sync: Send block download requests to one peer at a time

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

## Reviewer Orientation

Single-document change. Read the PR's Motivation first, then [one peer at a time](#1-one-peer-at-a-time) and [the timeout](#2-a-peer-times-out) in [Cryptarchia Bootstrapping & Synchronization](#affected-specifications). Check when the node moves to the next peer, and that the list mixes connected and discovered peers.

# Discussion

## What one peer at a time saves

Today a request goes to up to `N_conn + N_disc`, 32, peers at once. Each of them starts to stream blocks, and the node uses the first response and drops the others. A dropped peer keeps sending until it sees its stream close. A request also connects to as many as 16 discovered peers. When the first peer in the list answers, a request now reaches one peer and opens at most one new connection.

## Peer order

The node puts connected and discovered peers in one list, in random order. Selecting Peers for Downloading selects discovered peers to spread requests beyond the current connections, which are often the peers the node bootstrapped from. A random order keeps that. When both pools are full, a request's first peer is a discovered peer with probability `N_disc / (N_conn + N_disc)`, which is 1/2 with the recommended values. An implementer who lowers `N_disc` sends more first attempts to connected peers.

Asking connected peers first would open fewer connections. Most requests would then go to the current connections, which for a new node are mostly its bootstrap peers.

## Why responsive peers are not preferred

Choosing a peer that keeps timing out after every other peer would save the delay it causes. Asked one at a time, such a peer receives a request only when every peer ahead of it fails. An attacker on the node's network path could make each honest peer time out by dropping three requests to it every five minutes. With one responsive peer of its own in the list, the attacker's peer would then be asked first on nearly every request. In random order, the attacker must drop the request to every honest peer that comes before its own, on every request.

## Cost of a silent peer

A silent peer delays a request by `T_resp` when it comes first in the list, and the node then moves on. A peer that rejects the request or refuses the connection costs only its round trip. A discovered peer that has left the network costs the connection attempt, up to the transport's handshake timeout.

With `s` silent peers among `n` selected peers in random order, the node asks on average `s / (n − s + 1)` silent peers before the first one that answers. A simulation of 200,000 random orders per row agrees to within 0.003. With 32 selected peers and `T_resp` of 5 seconds:

| Silent peers among the 32 | Mean delay per request |
| --- | --- |
| 1 | 0.16 s |
| 2 | 0.32 s |
| 4 | 0.69 s |
| 8 | 1.60 s |
| 16 | 4.71 s |

## What the rule does not defend against

A malicious peer that comes first in the list can send each block just under `T_resp` after the previous one, and so serve that request slowly. The next request of the download selects peers in a new random order. Today such a peer serves a request whenever its first item arrives first.

## Why the specification states the timeout

Without a time limit, a node cannot tell a silent peer from a slow one, and it would wait on the first peer in the list without end. 5 seconds is the timeout the reference implementation already uses for each message, a reply or a streamed block.

## Open question

- **The first attempt.** Should it go to two peers? One peer gives the full saving. Two would hide the delay of one silent peer, and cost a second copy of each batch whenever both answer.

# Details

## 1. One peer at a time

[Selecting Peers for Downloading](../cryptarchia-v1-bootstr-sync.md#selecting-peers-for-downloading) orders the selected peers and sends the request to them in turn:

```diff
 3. Randomly select up to $`N_\text{disc}`$ peers from the peers that are discovered (e.g. via the peer discovery protocol) but not connected. The node connects to them to send the request.
+4. Put all selected peers in one list, in random order.

-The node sends the same request to all selected peers concurrently. It reads the first item of each response, and uses the response of the first peer whose first item is not an error. All other responses are dropped. If no peer returns a usable response, the request is considered failed.
+The node sends the request to one selected peer at a time, in the order of the list. It sends the request to the next peer if the current peer cannot be reached, rejects the request, returns an error as the first item of its response, or times out before that first item. The node uses the response of the first peer whose first item is not an error. If every selected peer fails, the request is considered failed.
```

`select_peers` shuffles the list, and `send_request_to_peers` asks one peer at a time:

```diff
     discovered = (discovered_peers() & eligible) - connected
-    return random.sample(connected, min(N_conn, len(connected))) \
+    peers = random.sample(connected, min(N_conn, len(connected))) \
         + random.sample(discovered, min(N_disc, len(discovered)))
+    random.shuffle(peers)
+    return peers

 def send_request_to_peers(peers: List[Node], req: DownloadBlocksRequest) -> Optional[DownloadBlocksResponse]:
-    # Send the request to all peers concurrently.
+    # Send the request to one peer at a time, in order.
     # Return the first response whose first item is not an error.
-    # Return None if no such response arrives.
+    # Return None if every peer fails.
     ...
```

## 2. A peer times out

[Downloading Blocks](../cryptarchia-v1-bootstr-sync.md#downloading-blocks) gains the timeout after the rule on rejections:

```diff
 The requesting node treats the rejection as a failed request.
+A peer **times out** on a request if it neither rejects the request nor begins its response within $`T_\text{resp}`$ of the node sending it.
+It also times out if the node is reading its `DownloadBlocksResponse` and the next item does not arrive within $`T_\text{resp}`$ of the previous one.
+The node stops reading from a peer that times out.
```

A timeout during the stream ends that response. `download_blocks` then sends the next request of the download, as it does when a response ends.

## 3. The response timeout

[Constants](../cryptarchia-v1-bootstr-sync.md#constants) gains its value:

```diff
 | $`N_\text{disc}`$ | Discovered Peers per Download | … | 16 (recommended) |
+| $`T_\text{resp}`$ | Response Timeout | The time a peer has to reject a request, begin its response, or send the next item of a response, as defined in [Downloading Blocks](#downloading-blocks). Implementers can choose a different value. | 5 seconds (recommended) |
```

## Chores

- The paragraph on the duplicate traffic of sending one request to many peers is removed, with the sending it describes.
- The comment on the request in `download_blocks` says it goes to the selected peers one at a time.
- Revision History: row 1.2.0.

# Implementation

- [ ] Send a download request to one peer at a time in `request_blocks_from_peers` (`services/chain/chain-network/src/network/adapters/libp2p.rs`), in place of `select_ok` over every selected peer. Move to the next peer when the current one cannot be reached, returns a `Failure` reply or an error as its first item, or does not begin its response within `T_resp`.
- [ ] Put the selected peers in one random list. Today `choose_peers_to_request_blocks` returns the discovered peers, then the connected ones.
- [ ] Check that `peer_response_timeout` (5 seconds, `libp2p/src/config/mod.rs`) bounds the first item and each later block of a download, and that a timeout during the stream ends the response without ending the download.
- [ ] Add tests: when the first peer answers, no other peer receives the request; a silent first peer passes the request to the second after `T_resp`; a peer that rejects passes it on at once; the request fails when every peer fails; the list mixes connected and discovered peers.
- [ ] Verify the implementation matches this specification.

# Affected Specifications

| Specification | Status | Note |
| --- | --- | --- |
| [Cryptarchia Bootstrapping & Synchronization](../cryptarchia-v1-bootstr-sync.md) | Modified | 1.2.0 |
