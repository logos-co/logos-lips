# [RFC] Mantle-Channels: Posting timeout bound and block download fallback

**Motivation and proposal:** [PR #586](https://github.com/logos-co/logos-lips/pull/586)

## Change log

| **Revision** | **Description** | **Date** |
| --- | --- | --- |
| v1 | Initial RFC | 2026-12-03 |

## Reviewer Orientation

Read the PR's Motivation first. The two fixes are independent: entries 1 and 2 bound the posting timeout, entry 3 changes how a node uses the responses to a block download request.

| # | Priority | Document / Change | What to look for |
| --- | --- | --- | --- |
| 1 | Critical | **Start here**: [Mantle Channels](#affected-specifications), [posting timeout bound](#1-the-posting-timeout-is-at-most-the-posting-timeframe) | new validity rule of `CHANNEL_CONFIG`; the zero cases; the claim that the turn only moves forward |
| 2 | Critical | [Mantle ZK Channels](#affected-specifications), [same bound for ZK channels](#1-the-posting-timeout-is-at-most-the-posting-timeframe) | the same assertion in `ZK_CHANNEL_CREATE` and in `ZK_CHANNEL_PROVE` step 6 |
| 3 | High | **Start here**: [Cryptarchia Bootstrapping and Synchronization](#affected-specifications), [download fallback](#2-a-download-uses-a-response-only-once-its-first-block-is-valid) | `"NoMoreBlock"` as a failed first item; fallback to the next response; when a request fails; `download_blocks` |

# Discussion

## The posting timeout is at most the posting timeframe

`round_robin` counts the keys a timeout skips from `tip_sequencer`, one per `posting_timeout` slots since `tip_slot`, and the timeframe branch counts them from `tip_sequencer_starting_slot`, one per `posting_timeframe` slots. With `posting_timeout <= posting_timeframe`, the timeout branch, once it applies, never designates an earlier key than the timeframe branch did the slot before, and it then moves one key every `posting_timeout` slots, at least as often as the timeframe. The turn therefore only moves forward. A turn is longest when the timeout takes over during it, and it ends within `2 * posting_timeframe - 1` slots of its start, since the tip sequencer posted less than `posting_timeframe` slots into its own turn. The fix leaves `round_robin` unchanged: it is one comparison at configuration time.

The bound applies only when both parameters are non-zero. A timeout of `0` never runs the timeout branch, so the timeframe alone rotates the turn. A timeframe of `0` keeps the turn with the tip sequencer, and the timeout is then the only rotation, which hands the turn on after `posting_timeout` silent slots, whatever its value. Reading `0` as infinity in both parameters gives the same rule: a timeout of infinity never fires, and any timeout is at most an infinite timeframe.

Its cost: a configuration cannot keep a sequencer's turn for `posting_timeframe` slots while tolerating a silence longer than that. Such a configuration has no use, since the timeframe already hands the turn on before the timeout would.

The node checks the bound in `ChannelConfigOp::new` (`core/src/mantle/ops/channel/config.rs`), next to the threshold check, since canonical decoding and serde deserialization both build the Operation through it. A transaction carrying a configuration that breaks the bound fails to decode, as one whose threshold exceeds its key count does. The node has no ZK channel Operations yet, so the bound in `ZK_CHANNEL_CREATE` and `ZK_CHANNEL_PROVE` lands with them.

The Test Vectors of [Mantle](../bedrock-mantle.md#test-vectors) keep their configurations, whose timeout is one above the timeframe (`CHANNEL_CONFIG`, `ZK_CHANNEL_CREATE` and the next configuration of `ZK_CHANNEL_PROVE`). They are encoding vectors whose fields hold distinct values, so they need not pass validation: the `CHANNEL_CONFIG` vector also holds a threshold of 12 over two keys.

## A download uses a response only once its first block is valid

A node selects up to $`N_\text{conn}`$ connected and $`N_\text{disc}`$ discovered peers per request, and discovered peers are cheap for an adversary to supply. A response is chosen by the validity of its blocks, so a fast peer cannot end a download: a peer that answers at once with no block or with an invalid block costs the node one response, and the download progresses as long as one selected peer serves valid blocks.

A first item `"NoMoreBlock"` fails the response because the node sends a request only for a target it lacks (`download_blocks` returns first when the target is in the local tree), so the path from the highest common ancestor to the target holds at least one block, and a peer holding the target returns it.

The fallback stays within the request. When the response being read fails after some valid blocks, the next response starts from the same common ancestor, so it repeats those blocks, and the node skips them since they are in its tree. When every response has been read and the request delivered a valid block, the node sends the next request from the latest valid block, to newly selected peers. The request fails only when no response delivered a valid block, and then the retry policy of the caller applies as it does for any failed request.

Its costs:

- The node keeps the responses it has not read open until the request ends, at most $`N_\text{conn} + N_\text{disc} - 1`$ streams, and those peers hold their streams open meanwhile.
- A fallback response re-sends the blocks the failed one delivered, so an adversary whose response fails late in its stream costs the node the transfer of those blocks again.
- A response whose first block is invalid costs one block validation before the node falls back, so adversarial responses that arrive first delay a request by at most $`N_\text{conn} + N_\text{disc} - 1`$ block validations.

In the node, a block's verdict comes from the chain service after the orphan downloader has yielded the block. Both consumers of the downloader take a block only once the previous one is applied: `run` in `services/chain/chain-network/src/ingestion.rs` polls the downloader only when no orphan block is pending, and `drain_downloader` in `services/chain/chain-network/src/bootstrap/ibd.rs` processes each block before the next. A block the downloader yielded and that its consumer has not rejected by the next poll is therefore accepted, which lets the downloader know the latest valid block without a second report.

# Details

## 1. The posting timeout is at most the posting timeframe

[Mantle Channels, Decentralized Sequencing](../bedrock-mantle-channels.md#decentralized-sequencing) gains a paragraph after `round_robin`: what `posting_timeframe` and `posting_timeout` do, their value `0`, the bound when both are non-zero, and why it holds the turn to moving forward.

[`CHANNEL_CONFIG`](../bedrock-mantle-channels.md#channel_config) validation gains the check:

```diff
 assert config.configuration_threshold <= len(config.keys)
+# The timeout must not exceed the timeframe when both are non-zero, otherwise
+# the turn would move back to an earlier key (see Decentralized Sequencing)
+assert (config.posting_timeout <= config.posting_timeframe
+        or config.posting_timeout == 0
+        or config.posting_timeframe == 0)
```

[`ZK_CHANNEL_CREATE`](../bedrock-mantle-zk-channels.md#zk_channel_create) step 2 gains the same assertion on `create.config`, and [`ZK_CHANNEL_PROVE`](../bedrock-mantle-zk-channels.md#zk_channel_prove) step 6 on the next configuration a step carries.

Revisions: Mantle Channels 1.2.0, Mantle ZK Channels 1.1.0.

## 2. A download uses a response only once its first block is valid

[Selecting Peers for Downloading](../cryptarchia-bootstr-sync.md#selecting-peers-for-downloading) states the rule:

- a response fails when its first item is an error or `"NoMoreBlock"`, and the node drops it;
- the node reads the other responses one at a time, in the order their first blocks arrive, and uses a response only once its first block is valid;
- on an invalid block or a failed response, the node drops that response and falls back to the next one;
- the request fails only when no response holds a valid block.

`send_request_to_peers` yields the responses in that order:

```diff
-def send_request_to_peers(peers: List[Node], req: DownloadBlocksRequest) -> Optional[DownloadBlocksResponse]:
+def send_request_to_peers(peers: List[Node], req: DownloadBlocksRequest) -> Iterator[DownloadBlocksResponse]:
     # Send the request to all peers concurrently.
-    # Return the first response whose first item is not an error.
-    # Return None if no such response arrives.
+    # Yield the responses whose first item is a block, in the order their first blocks arrive.
+    # Drop the responses whose first item is an error or "NoMoreBlock".
```

`download_blocks` reads them in turn, skips the blocks already in its tree, records as `latest_downloaded` only blocks that passed, and stops when no response held a valid block:

```python
        received_valid = False
        for resp in send_request_to_peers(select_peers(), req):
            try:
                for block in resp.blocks():
                    # A response read after another one may repeat its blocks.
                    if not local_tree.has(block.id):
                        local_tree.on_block(block)
                    received_valid = True
                    latest_downloaded = block
                    if block == req.target_block:
                        return
            except:
                # The response holds an invalid block or failed: fall back to the next one.
                continue
            # The response ended before the target: send the next request.
            break

        # Stop if no response contained a valid block.
        if not received_valid:
            return
```

The paragraph on duplicate traffic states that the node keeps unread responses open until the request ends and that a fallback response may repeat blocks.

Revision: Cryptarchia Bootstrapping and Synchronization 1.3.0.

# Implementation

Node repository `logos-blockchain`, paths from its root.

- [ ] **Posting timeout bound.** In `core/src/mantle/ops/channel/config.rs`, `ChannelConfigOp::new` returns `Error::InvalidChannelConfig` when `posting_timeout` and `posting_timeframe` are both non-zero and `posting_timeout > posting_timeframe` (compare `u32::from` of each), next to the threshold check, with the one-line reason as a comment; extend the doc comments of `ChannelConfigOp` and `ChannelConfigOp::new` with the bound. `TryFrom<ChannelConfigFields>` calls `new`, so canonical decoding, serde and bincode deserialization reject it with no other change.
- [ ] **Configurations the bound rejects.** Swap the two values so each keeps a distinct value: `ChannelConfigOp::sample()` in `config.rs` (timeframe 10, timeout 11 become 11 and 10); `CHANNEL_CONFIG` in `core/src/mantle/fixtures/ops/op_values.rs` (`0x13`, `0x14` become `0x14`, `0x13`) and, in the same file, `CHANNEL_CONFIG_PAYLOAD_HEX`, `CHANNEL_CONFIG_HEX` and `ALL_OPS_COLUMN_HEX`, where `1300000014000000` becomes `1400000013000000`; in `core/src/mantle/ops/mod.rs` tests, the payload and `op_id` of `channel_config_op_id_matches_the_spec_vector` and the encoding and hash of `one_of_each_operation_hash_matches_its_vector`, where `0a0000000b000000` becomes `0b0000000a000000`; and the `ChannelConfigOp::new` call of `test_decode_signed_mantle_tx_with_multiple_ops` in `core/src/mantle/transactions/codec.rs` (timeframe 1, timeout 2 become 2 and 1).
- [ ] **Responses in first-block order.** In `services/chain/chain-network/src/network/mod.rs`, `NetworkAdapter::request_blocks_from_peers` returns `Result<BoxedStream<BoxedStream<Result<(HeaderId, Self::Block), DynError>>>, DynError>`: the responses of the selected peers whose first item is a block, each with that block put back in front, yielded in the order their first blocks arrive; `Err` only when no peer can be selected. Document it on the trait.
- [ ] **libp2p adapter.** In `services/chain/chain-network/src/network/adapters/libp2p.rs`: `check_first_block_response_ready` returns `Err` for `None` (a response with no block) as it does for an error item, and returns the first block otherwise; `request_available_blocks_stream_from_peer` always puts that block back in front; `request_blocks_from_peers` collects the per-peer futures into a `futures::stream::FuturesUnordered`, keeps the `Ok` streams (logging the failed peers at debug) and returns them boxed, in place of `select_ok`, whose import goes. The test `validate_first_block_response_accepts_empty_stream` becomes `validate_first_block_response_rejects_empty_stream`.
- [ ] **Orphan downloader fallback.** In `services/chain/chain-network/src/sync/orphan_handler.rs`, `ActiveDownload` holds:
    - `responses`, the remaining responses of the current request, beside `block_stream`, the response it reads; `request_blocks_stream` stores the responses with no `block_stream` yet;
    - `last_block_id`, the latest block its consumer accepted, which is the known block of the next request;
    - `pending_block_id`, the block yielded last and not yet accepted, and `accepted_in_request`, whether the current request delivered an accepted block.

  In `poll_next` for `Downloading`, in this order:
    1. A `pending_block_id` still set was accepted: move it into `last_block_id` and set `accepted_in_request`. If it is the orphan, the download completes (`orphan_observe_parent_fetch_ok`, state `Idle`), so an invalid orphan block also falls back.
    2. With no `block_stream`, take the next of `responses`. When `responses` ends, send the next request from `last_block_id` if `accepted_in_request`, and otherwise fail the download as the empty-stream branch of `poll_next` does (remove the orphan, `orphan_blocks_fetch_failed_total`).
    3. A block from `block_stream` is yielded and recorded in `pending_block_id`, with no completion at yield time. A stream error item drops `block_stream` and falls back to the next response, the orphan kept. The end of `block_stream` drops the remaining `responses` and sends the next request from `last_block_id`.

  Replace `cancel_active_download` by `reject_pending_block`, which drops `block_stream` and clears `pending_block_id`, keeping the orphan, `responses` and `last_block_id`, so the next poll reads the next response.
- [ ] **Callers.** `finish_block` in `services/chain/chain-network/src/ingestion.rs` (the `BlockSource::OrphanDownload, Err` arm) and `drain_downloader` in `services/chain/chain-network/src/bootstrap/ibd.rs` call `reject_pending_block`; `insert_rejected_block` stays for non-recoverable errors. Update the `request_blocks_from_peers` mocks of `sync/orphan_handler.rs`, `bootstrap/ibd.rs` and `lib.rs` tests to return their responses as a stream of streams, the `sync/orphan_handler.rs` mock holding several responses per request, and the tests that call `cancel_active_download` (`test_cancel_active_stream_while_processing`, `test_cancel_orphan_during_streaming`, and `block_apply_error_triggers_cancel` in `bootstrap/ibd.rs`) to the new method.
- [ ] **One focused test per fix.** In `core/src/mantle/ops/channel/config.rs`, `new_rejects_a_posting_timeout_above_the_posting_timeframe`: `new` returns `Error::InvalidChannelConfig` for timeframe 10 and timeout 11, and accepts (10, 10), (0, 11) and (10, 0). In `services/chain/chain-network/src/sync/orphan_handler.rs`, `falls_back_to_the_next_response_when_a_block_is_rejected`: one request answered by two responses, the first starting with a block the test rejects with `reject_pending_block`, the second holding the chain up to the orphan; the downloader yields the second response's blocks up to the orphan, the download completes, and the mock records a single request.
- [ ] Verify the implementation matches this specification.

# Affected Specifications

| Specification | Status | Note |
| --- | --- | --- |
| [Mantle Channels](../bedrock-mantle-channels.md) | Modified | Revision 1.2.0: Decentralized Sequencing, `CHANNEL_CONFIG` validation |
| [Mantle ZK Channels](../bedrock-mantle-zk-channels.md) | Modified | Revision 1.1.0: `ZK_CHANNEL_CREATE` and `ZK_CHANNEL_PROVE` validation |
| [Cryptarchia Bootstrapping and Synchronization](../cryptarchia-bootstr-sync.md) | Modified | Revision 1.3.0: Downloading Blocks, Selecting Peers for Downloading |
