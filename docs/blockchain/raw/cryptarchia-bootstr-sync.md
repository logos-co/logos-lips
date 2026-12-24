# CRYPTARCHIA-BOOTSTRAPPING-SYNCHRONIZATION

| Field | Value |
| --- | --- |
| Name | Cryptarchia Bootstrapping & Synchronization |
| Slug | 96 |
| Status | raw |
| Category | Standards Track |
| Editor | Youngjoon Lee <youngjoon@logos.co> |
| Contributors | David Rusu <david@logos.co>, Giacomo Pasini <giacomo@logos.co>, Álvaro Castro-Castilla <alvaro@logos.co>, Daniel Sanchez Quiros <daniel@logos.co>, Filip Dimitrijevic <filip@logos.co> |

<!-- timeline:start -->

## Timeline

- **2026-05-27** — [`b7602ed`](https://github.com/logos-co/logos-lips/blob/b7602ed8a225d41ca0bfaaa432524dc84d2ded7e/docs/blockchain/raw/cryptarchia-v1-bootstr-sync.md) — chore: move blockchain specs from notion to github
- **2026-05-18** — [`58b5698`](https://github.com/logos-co/logos-lips/blob/58b56988429f4d69a9e10a9fc118725e229e37c5/docs/blockchain/raw/cryptarchia-v1-bootstr-sync.md) — chore(blockchain): migrate contributor emails to @logos.co (#338)
- **2026-01-19** — [`f24e567`](https://github.com/logos-co/logos-lips/blob/f24e567d0b1e10c178bfa0c133495fe83b969b76/docs/blockchain/raw/cryptarchia-v1-bootstr-sync.md) — Chore/updates mdbook (#262)
- **2026-01-16** — [`89f2ea8`](https://github.com/logos-co/logos-lips/blob/89f2ea89fc1d69ab238b63c7e6fb9e4203fd8529/docs/blockchain/raw/cryptarchia-v1-bootstr-sync.md) — Chore/mdbook updates (#258)

<!-- timeline:end -->

# Revision History

| **Version** | **Changes** | **Date** |
| --- | --- | --- |
| 1.0.0 | Initial revision. | 2026-02-17 |
| 1.0.1 | Noted that a streamed `Block` carries the signed headers of the uncles it references, which is what lets a synchronizing node validate those blocks and reproduce the [Total Stake Inference](cryptarchia-v1-protocol.md#total-stake-inference) without ever seeing their proposals, due to updated [Cryptarchia Protocol](cryptarchia-v1-protocol.md) (uncle references). | 2026-08-06 |
| 1.0.2 | Spread block download requests across connected and discovered peers instead of downloading only from the configured IBD peers, which now only provide the chain tips to catch up with. Added [Selecting Peers for Downloading](#selecting-peers-for-downloading) and the `GetTipRequest` message. | 2026-10-20 |
| 1.0.3 | A carried uncle header has no signature: its Proof of Leadership is bound to it | 2026-10-14 |
| 1.1.0 | The sync protocol ID is `chainsync` and carries the fork digest in place of the version; blocks are parsed and validated under the era of their slot; the checkpoint state carries the recorded chain state, encoded under the era of the checkpoint block; a request dropped at the end of an Era Transition Period is not a download failure ([Bedrock Eras](bedrock-eras.md)). | 2026-10-21 |
| 1.1.1 | The document is published as `cryptarchia-bootstr-sync.md`, with its images under `cryptarchia-bootstr-sync/`. Links to the Cryptarchia Protocol point to `cryptarchia-protocol.md` and links to Block Construction to `bedrock-block-construction.md` | 2026-11-25 |
| 1.1.2 | The checkpoint provider serves its API over HTTPS, and the node rejects a checkpoint response whose certificate does not validate | 2026-12-03 |
| 1.2.0 | A restarting node starts with the Online rule only if it establishes that it has been offline for at most $`T_\text{offline}`$ since it last used the Online rule, and with the Bootstrap rule in every other case, including when it cannot measure how long it has been offline. | 2026-12-03 |
| 1.2.1 | The operator of a node that starts the chain, at the launch of the network from Genesis or when the network restarts together after an outage in which no running node extended the chain, should set its [Prolonged Bootstrap Period](#prolonged-bootstrap-period) to zero, so it proposes as soon as its Initial Block Download is completed or skipped; the nodes that start the chain should together hold most of the stake; a node proposes once it uses the Online rule, from startup when it chose that rule. | 2026-12-01 |
| 1.3.0 | [Initial Block Download](#initial-block-download) gives up on a fetched tip that stays out of the local block tree for more than $`N_\text{tip}`$ rounds in a row, so an IBD peer whose tip cannot be downloaded no longer keeps IBD from completing. IBD fails if every fetched tip is given up on. | 2026-12-15 |
| 1.4.0 | Defined the wire encoding of the sync messages and their framing on a stream. | 2026-12-18 |
| 1.4.1 | The orphan check compares the slot of the orphan block with the slot of the latest immutable block. | 2026-12-22 |
| 1.5.0 | Added [Downloading Uncles](#downloading-uncles), served blocks of forks, and bounded how recent a checkpoint may be, due to updated [Cryptarchia Protocol](cryptarchia-protocol.md) (uncle references). | 2026-12-24 |
| 1.6.0 | Added [Switching to the Online Rule](#switching-to-the-online-rule): a last round that downloads each peer's tip from that peer, then [Commit](cryptarchia-protocol.md#commit). Bounded `T_offline` above by the finality window `K` and below by the gaps between blocks, and a node does not start outside these bounds. After a start under the Online rule, Commit waits until Initial Block Download completes or is skipped. A restart loads the stored record, and skips the Prolonged Bootstrap Period if it loads the Online rule and a tip at most `K` behind its clock. A node under the Online rule switches to the Bootstrap rule, when it starts or while it runs, once the later of its tip and its last switch to the Online rule lies more than `T_offline` behind its clock. This replaces the restart test on offline duration and Offline Duration Measurement. | 2026-12-24 |

# Introduction

When a new node joins the network or a previously-bootstrapped node has been offline for a while, it cannot follow the most recent honest chain solely by receiving only new blocks because those new blocks cannot be added to the block tree that does not have their parent block. These nodes must first catch up with the most recent honest chain by fetching missing blocks from their peers before they start listening for new blocks.

This document specifies a protocol for nodes to bootstrap with the honest chain efficiently while mitigating long range attacks. It also defines how to handle the case which the node falls behind after the bootstrapping is complete.

This protocol adheres to the key invariant: We never roll back blocks that are deeper than the latest immutable block $`B_\text{imm}`$ in the local chain $`c_{loc}`$, as defined in [Cryptarchia Protocol](cryptarchia-protocol.md) .

# Overview

This protocol defines the bootstrapping mechanism that covers all of the following cases:

- From the **Genesis** block
- From the **checkpoint** block obtained from a trusted checkpoint provider
- From the **local block tree** (with $`B_\text{imm}`$ newer than the Genesis and the checkpoint)

Additionally, the protocol defines the synchronization mechanism that handles orphan blocks while listening for new blocks after the bootstrapping is completed.

The protocol consists of the following key components:

- Determining the fork choice rule ([Bootstrap Fork Choice Rule](fork-choice.md#bootstrap-fork-choice-rule) or [Online Fork Choice Rule](fork-choice.md#online-fork-choice-rule)) at startup
- Switching the fork choice rule from Bootstrap to Online
- Downloading blocks from peers

The details are described in the [Protocol](#protocol). This section provides only a high-level overview.

```mermaid
flowchart TD
    Start@{shape: circle, label: "Start"} --> SettingForkChoice
    subgraph SettingForkChoice[Setting Fork Choice]
        subgraph CheckBoostrap[Any condition true?]
            direction TB
            Cond1{{Starting from a checkpoint, or from Genesis at slot K or later?}}
            Cond2{{Tip and last switch to Online both more than T_offline old, or either after the clock?}}
            Cond3{{Stopped under the Bootstrap rule?}}
            Cond4{{Bootstrap flag enabled?}}
        end
    CheckBoostrap -->|Yes| SetBootstrap[ForkChoice=BOOTSTRAP]
    CheckBoostrap -->|No| SetOnline[ForkChoice=ONLINE]
    end

    SetBootstrap --> IBD
    SetOnline --> IBD
    subgraph IBD[Initial Block Download]
      IBDPeersConfigured{{IBD peers configured?}} --> |Yes|DownloadUpToTips
        DownloadUpToTips[Download all blocks up to IBD peers' tips] --> |"Failed (e.g. No peers available, no tip downloadable)"| Terminate@{shape: circle, label: "Terminate"}
    end
    IBDPeersConfigured --> |No|IsBootstrapRule
    DownloadUpToTips -->|Completed|IsBootstrapRule
    IsBootstrapRule{{ForkChoice==BOOTSTRAP?}}
    IsBootstrapRule -->|Yes|StartBootstrapPeriod
    IsBootstrapRule -->|Anyway|NewBlocks
    subgraph Prolonged Bootstrap Period
        StartBootstrapPeriod[Start ProlongedBootstrapPeriod timer: 24h, 0 for a node that starts the chain, or none after a short absence] --> |Expired|LastRound[Last round, with IBD and connected peers] --> SetOnlineAfterBootstrap["ForkChoice=ONLINE, then Commit"]
    end
    SetOnlineAfterBootstrap --> ProposeBlocks[Propose Blocks]
    subgraph ListenNewBlocks[Listen for New Blocks]
        NewBlocks[Listen/Process a new block] --> CheckOrphan{{Is orphan?}}
        CheckOrphan -->|Yes| HandleOrphan[Download ancestors]
        CheckOrphan -->|No| NewBlocks
        HandleOrphan --> |Completed|NewBlocks
    end
```

Upon startup, a node **determines the fork choice rule**, as defined in [Setting the Fork Choice Rule](#setting-the-fork-choice-rule). If the Bootstrap rule is selected, it is maintained for the [Prolonged Bootstrap Period](#prolonged-bootstrap-period), after which the node catches up once more with its peers' tips and switches to the Online rule. A node that restarts after a short absence skips the period.

Using the fork choice rule chosen, the node **downloads blocks** to catch up with the tip of the local chain $`c_{loc}`$ of each peer.

After downloading is done, the node starts **listening for new blocks.** Upon receiving a new block, the node validates and adds it to its local block tree. If the ancestors of the block are missing from the local block tree, the node downloads missing ancestors using the same mechanism as above.

The node can **propose blocks** once it uses the Online fork choice rule. The operator of a node that starts the chain, at the launch of the network or when the network restarts together after an outage in which no running node extended the chain, should set its [Prolonged Bootstrap Period](#prolonged-bootstrap-period) to zero.

# Protocol

## Constants

| Constant | Name | Description | Value |
| --- | --- | --- | --- |
| $`T_\text{offline}`$ | Offline Grace Period | A period during which a node can be restarted without switching to the Bootstrap rule. It also limits what the last round of [Switching to the Online Rule](#switching-to-the-online-rule) waits for. It must be shorter than the finality window $`K`$ ([Constants](cryptarchia-protocol.md#constants)) at the slot length of every era ([Era Boundaries](bedrock-eras.md#era-boundaries)), or a fork built entirely while the node was offline can become immutable at the restart. It must be at least $`2 T_M + n`$ slots at the $`f`$ and slot length of every era, where $`n`$ is the least whole number with $`(1 - f)^n \le \varepsilon`$, $`T_M`$ is the message traversal time ([Global Parameters](blend-protocol.md#global-parameters)) and $`\varepsilon`$ the target of [Finality Window](cryptarchia-protocol.md#finality-window). Under the conditions of [Finality Floor](cryptarchia-protocol.md#finality-floor), the leader of the next block receives the tip $`T_M`$ slots after the tip's slot, and its block arrives $`T_M`$ slots after the block's own slot. The next block then arrives more than $`T_\text{offline}`$ after the slot of the tip with a chance of at most $`\varepsilon`$. Below this bound, a running node can switch to the Bootstrap rule in an ordinary gap between blocks, and stop proposing. A node does not start if either bound fails in any era. | 20 minutes |
| $`T_\text{boot}`$ | Prolonged Bootstrap Period | A period during which Bootstrap fork choice rule must be continuously used after Initial Block Download is completed, except by a node that starts the chain or restarts after a short absence ([Prolonged Bootstrap Period](#prolonged-bootstrap-period)). This gives nodes additional time to compare their synced chain with a broader set of peers. | 24 hours |
| $`s_\text{gen}`$ | Density Check Slot Window | A number of slots used by density check of Bootstrap rule. This constant is defined in [Definitions](fork-choice.md#definitions). | $`\lfloor\frac{k}{4f}\rfloor`$ (=4h30m) |
| $`T_\text{round}`$ | IBD Round Delay | A delay between rounds of [Initial Block Download](#initial-block-download), between the repetitions of the steps of [Switching to the Online Rule](#switching-to-the-online-rule), and the first wait before a failed download of an uncle is repeated ([Downloading Uncles](#downloading-uncles)). Implementers can choose a different value. | 1 second (recommended) |
| $`N_\text{tip}`$ | IBD Tip Download Attempts | The number of rounds of [Initial Block Download](#initial-block-download) in a row in which a fetched tip may stay out of the local block tree before the node gives up on it. Implementers can choose a different value. | 10 (recommended) |
| $`N_\text{conn}`$ | Connected Peers per Download | The maximum number of connected peers a download request is sent to, as defined in [Selecting Peers for Downloading](#selecting-peers-for-downloading). Implementers can choose a different value. | 16 (recommended) |
| $`N_\text{disc}`$ | Discovered Peers per Download | The maximum number of discovered but not connected peers a download request is sent to, as defined in [Selecting Peers for Downloading](#selecting-peers-for-downloading). Implementers can choose a different value. | 16 (recommended) |

Where this document measures $`K`$ or $`s_\text{gen}`$ slots between two slots, it uses the $`K`$ or $`s_\text{gen}`$ of the era of the earlier slot: the Genesis block, the tip, or the block the rule names ([Era Boundaries](bedrock-eras.md#era-boundaries)). Where this document compares the time between two slots with $`T_\text{offline}`$, that time runs from the start of the earlier slot to the start of the later one.

## Setting the Fork Choice Rule

Upon startup, a node sets the fork choice rule to the **Bootstrap** rule in one of the following cases. Otherwise, the node uses the **Online** fork choice rule.

- **A node without a stored record is starting from a checkpoint block, or from the Genesis block while the slot of its clock is at least** $`K`$**.**
  The node is setting its latest immutable block $`B_\text{imm}`$ to the Genesis or a checkpoint, which clearly indicates that the node intends to catch up with the subsequent blocks. Regardless of how many subsequent blocks remain, the node should use the Bootstrap rule to mitigate long range attacks.

- **A node is restarting after it stopped under the Bootstrap rule.**

- **A node is restarting while the slot of its clock is earlier than the slot of the tip of the** $`c_{loc}`$ **it loaded or than the slot at which it last switched to the Online rule.**

- **A node operator set the Bootstrap rule explicitly (e.g., by** **`--bootstrap`** **flag).**
  In any case where the node operator is clearly aware that the tip of the node's local chain is more than the finality window $`K`$ old, they should be able to start the node with the Bootstrap rule. For example, the operator may obtain the slot of the latest block from another trusted operator and realize that their node has fallen significantly behind due to some issue.

A node stores $`T`$, $`c_{loc}`$, $`B_\text{imm}`$, the fork choice rule it uses and the slot at which it last switched to the Online rule together: after it sets the rule, after each block it processes, and after it switches to the Online rule and has run Commit. A restart is a start that loads them as last stored. A start that cannot read them is a start without a stored record. A node that sets the Online rule at a start without a stored record has switched to it at the slot of its clock.

A node keeps across a restart, for each block of $`T`$, whether `broadcast` holds ([Uncle Selection](cryptarchia-protocol.md#uncle-selection)). It keeps the ledger state after each block that a block admitted by step 7 of [Block Header Validation](cryptarchia-protocol.md#block-header-validation) can extend.

A node under the Online rule switches to the Bootstrap rule once the later of the slot of the tip of $`c_{loc}`$ and the slot at which it last switched to the Online rule lies more than $`T_\text{offline}`$ behind the slot of its clock ([Clocks](cryptarchia-protocol.md#clocks)). It checks this when it starts, before it processes any block. It also checks this at every slot, and when its process resumes after a suspension. It then stops proposing and continues as a restart that loaded the Online rule and for which the operator did not set the Bootstrap rule: [Initial Block Download](#initial-block-download), the [Prolonged Bootstrap Period](#prolonged-bootstrap-period) or its skip, and [Switching to the Online Rule](#switching-to-the-online-rule).

## Initial Block Download

If peers for Initial Block Download (IBD) are configured, a node performs IBD by downloading blocks to catch up with the tip of the local chain $`c_{loc}`$ of each IBD peer using the fork choice rule chosen in [Setting the Fork Choice Rule](#setting-the-fork-choice-rule). If no peer is configured, the node skips IBD. For example, genesis nodes will configure no IBD peer because they have to build a chain from scratch.

Blocks are downloaded in parent-to-child order, as defined in the [Downloading Blocks](#downloading-blocks) mechanism. This mechanism applies not only when a node starts from the Genesis block, but also when it already has the local block tree (or a checkpoint block)

During Initial Block Download, the configured IBD peers are used only to learn which chain tips the node must catch up with. The blocks themselves are not downloaded only from the IBD peers. Instead, each download request is spread across the connected and discovered peers, as defined in [Selecting Peers for Downloading](#selecting-peers-for-downloading). IBD peers are typically a small set of well-known nodes that every new node is configured with. If every new node downloaded the whole chain from them, they would be overloaded, and the IBD of the whole network would depend on their capacity.

IBD runs in rounds. In each round, the node:

1. Requests the chain tip from every IBD peer in parallel, using `GetTipRequest` defined in [Downloading Blocks](#downloading-blocks).
2. Downloads the blocks up to each fetched tip that is not yet in the local block tree and not given up on, from peers selected as defined in [Selecting Peers for Downloading](#selecting-peers-for-downloading).
3. Downloads the uncles that the node lacks, as defined in [Downloading Uncles](#downloading-uncles).
4. Waits for a short delay $`T_\text{round}`$ before starting the next round. The delay keeps the node from flooding the IBD peers with tip requests when downloads fail immediately, and gives the node time to discover more peers.

A tip that is fetched and still not in the local block tree for more than $`N_\text{tip}`$ rounds in a row is given up on: the node no longer downloads it, for as long as the IBD peers keep returning it. This keeps an IBD peer whose tip no peer can serve, such as one on a dead fork, from holding IBD forever.

IBD completes when every tip fetched in a round is already in the local block tree or given up on, and at least one of them is in the local block tree. If every tip fetched in a round is given up on, IBD fails. Because tips are fetched again in every round, the node also catches up with the blocks that the IBD peers added while the node was downloading.

A node that set the Online rule at startup runs no [Commit](cryptarchia-protocol.md#commit) until it completes or skips IBD. A node still under the Online rule then runs Commit on $`c_{loc}`$ before it processes any further block.

```python
def initial_block_download(ibd_peers: List[Node], local_tree: Tree):
    # Skip IBD if no peer is set.
    # For example, genesis nodes should be able to skip IBD.
    if len(ibd_peers) == 0:
        return

    # For each tip, the number of rounds in a row it was fetched and not in the local tree.
    attempts: dict[BlockId, int] = {}

    while True:
        # Fetch tips from all IBD peers in parallel.
        # Peers that fail to respond are ignored.
        # In real implementation, this can be retried with backoff before giving up.
        tips = {tip for tip in parallel(get_tip(peer) for peer in ibd_peers) if tip is not None}
        # If none of IBD peers returns a tip (e.g. network errors),
        # IBD is considered failed.
        if len(tips) == 0:
            raise IBDFailure

        unsynced_tips = {tip for tip in tips if not local_tree.has(tip)}
        attempts = {tip: attempts.get(tip, 0) + 1 for tip in unsynced_tips}
        # Tips that stayed unsynced for more than N_tip rounds are given up on.
        retryable_tips = {tip for tip in unsynced_tips if attempts[tip] <= N_tip}
        if len(retryable_tips) == 0:
            # If every fetched tip was given up on, IBD is considered failed.
            if len(unsynced_tips) == len(tips):
                raise IBDFailure
            return

        # Blocks are downloaded from peers selected from the connected and discovered peers,
        # not from the IBD peers.
        # In real implementation, these downloads can be run in parallel.
        for tip in retryable_tips:
            download_blocks(local_tree, target_block=tip)

        download_missing_uncles(local_tree)
        sleep(T_round)
```

![Diagram](cryptarchia-bootstr-sync/assets/1fd261aa-09df-81f6-bb41-fdbd8907329f.png)

The downloaded blocks are validated and added to the local block tree using the fork choice rule determined above. Both block headers and block bodies must be validated. Each block is parsed and validated under the era of its slot ([Era of Chain Data](bedrock-eras.md#era-of-chain-data)). The header validation rules are defined in [Block Header Validation](cryptarchia-protocol.md#block-header-validation).

If none of the IBD peers returns its tip (e.g., network errors), or every fetched tip is given up on, the node is terminated with an error, allowing the operator to restart the node with other IBD peers.

If downloading is done successfully, the node starts listening for new blocks as described in [Listening for New Blocks](#listening-for-new-blocks).

## Prolonged Bootstrap Period

After [Initial Block Download](#initial-block-download) is completed, a node must maintain the Bootstrap fork choice rule during its Prolonged Bootstrap Period, $`T_\text{boot}`$ or zero as defined below, if the node chose the Bootstrap rule at [Setting the Fork Choice Rule](#setting-the-fork-choice-rule).

A restarting node skips the period if all of the following hold:

- the fork choice rule it loaded is the Online rule;
- the operator did not set the Bootstrap rule;
- the tip of the $`c_{loc}`$ it loaded lies at most $`K`$ slots behind the slot of its clock when it last set or switched to the Bootstrap rule ([Clocks](cryptarchia-protocol.md#clocks));
- the slot of its clock when it last set or switched to the Bootstrap rule is not earlier than the slot of that tip or than the slot at which it last switched to the Online rule.

The purpose of the Prolonged Bootstrap Period is giving a syncing node additional time to compare its synced chain with a broader set of peers. In other words, it provides the node with an opportunity to connect to different peers and verify whether they are on the same chain. If the syncing node has downloaded blocks only from peers within an isolated network, the result of [Initial Block Download](#initial-block-download) may not reflect the honest chain followed by the majority of the entire network. To resolve such situations, the node should continue using the Bootstrap rule while discovering additional peers, allowing it to switch to a better chain if one is found.

This protocol configures the Bootstrap Period to 24 hours, except for a node that starts the chain, as defined below.

The operator of a node that starts the chain should set its Prolonged Bootstrap Period to zero for that start (e.g., by a configuration value). The nodes that start the chain are the genesis nodes at the launch of the network from the Genesis block, and the nodes that restart the network together after an outage in which no running node extended the chain. The other nodes keep the period of $`T_\text{boot}`$ and follow the chain these nodes build. The nodes that start the chain should together hold most of the stake.

A timer must be started when [Listening for New Blocks](#listening-for-new-blocks) is started after [Initial Block Download](#initial-block-download) is completed. At that time the node also records the latest block of $`c_{loc}`$ whose slot lies at least $`K`$ behind the slot of its tip, or $`B_\text{imm}`$ if there is none. Once the time is completed, or at once if the node skips the period or its period is zero, the node switches to the Online rule as defined in [Switching to the Online Rule](#switching-to-the-online-rule).

### Switching to the Online Rule

Peers that fill the connections of a node can withhold the chain that the rest of the network follows, so that a fork the Bootstrap rule rejected wins after the switch. Before the switch, the node therefore runs a last round: it fetches the tip of every IBD peer and of every other connected peer, and the blocks up to each tip from the peer that returned it. The round waits for a peer that is not an IBD peer for a limited time only, so that such a peer cannot hold the node on the Bootstrap rule.

The node runs the last round under the Bootstrap rule, and keeps [Listening for New Blocks](#listening-for-new-blocks) during it. It handles every IBD peer, and every other peer connected when the round starts, in parallel. For each peer it repeats the following steps:

1. It requests the chain tip of the peer, using `GetTipRequest` defined in [Downloading Blocks](#downloading-blocks). If the request fails, it continues at step 5. The node is not terminated if no tip arrives.
2. If the tip is in the local block tree and `missing_uncles()` ([Downloading Uncles](#downloading-uncles)) returns no entry, the handling of the peer ends.
3. Otherwise it downloads the blocks up to the tip from that peer, as defined in [Downloading Blocks](#downloading-blocks). Each request of the download names in `KnownBlocks.additional_blocks`:
   - the block recorded when the [Prolonged Bootstrap Period](#prolonged-bootstrap-period) started;
   - the last valid block that the peer delivered in an earlier download of the round;
   - if the peer has delivered none, the latest blocks of $`c_{loc}`$ whose slots lie at least $`T_\text{offline}`$, $`s_\text{gen}`$ and $`K`$ behind the slot of its tip, where each exists.

   Each block is named once. A peer that does not hold the tip of $`c_{loc}`$ can then start its stream from one of them, not from $`B_\text{imm}`$.
4. It downloads the uncles that the node lacks, as defined in [Downloading Uncles](#downloading-uncles).
5. It waits $`T_\text{round}`$ and starts again at step 1.

The handling of a peer also ends as follows, in any step:

- The handling of an IBD peer ends when $`T_\text{offline}`$ has passed since the round started, or since the peer last delivered a block that counts, whichever is later. A block counts if it is valid and no download from the peer delivered it earlier in the round. It counts whether or not the local block tree already holds it.
- The handling of any other peer ends $`T_\text{offline}`$ after the round started.

A request or download that is running when the handling ends is cancelled, and the blocks it delivered stay in the local block tree. The round ends when the handling of every peer has ended.

```python
def last_round(ibd_peers: List[Node], local_tree: Tree, recorded: BlockId):
    def catch_up(peer: Node):
        while True:
            tip = get_tip(peer)
            if tip is not None:
                if local_tree.has(tip) and not local_tree.missing_uncles():
                    return
                # The block recorded when the Prolonged Bootstrap Period started, and the last
                # valid block that the peer delivered in an earlier download of the round. If
                # it has delivered none: the latest blocks of the local chain whose slots lie
                # at least T_offline, s_gen and K behind the slot of its tip.
                last = last_delivered(peer)
                known = [recorded] + ([last] if last is not None else
                                      local_tree.blocks_behind_tip([T_offline, s_gen, K]))
                known = list(dict.fromkeys(known))
                download_blocks(local_tree, target_block=tip, peers=[peer], known=known)
                download_missing_uncles(local_tree)
            sleep(T_round)

    # Every peer is handled in parallel. The handling of a peer is cancelled as stated above.
    parallel(catch_up(peer) for peer in set(ibd_peers) | connected_peers())
```

When the round ends, the node switches the fork choice rule to the Online rule and runs [Commit](cryptarchia-protocol.md#commit) on $`c_{loc}`$ before it processes any further block.

## Listening for New Blocks

Once [Initial Block Download](#initial-block-download) is complete and [Prolonged Bootstrap Period](#prolonged-bootstrap-period) is started, a node starts listening for new blocks relayed by its peers.

Upon receiving a new block, the node tries to validate and add it to its local block tree, as defined in [Chain Maintenance](cryptarchia-protocol.md#chain-maintenance). It then downloads the uncles that it lacks, as defined in [Downloading Uncles](#downloading-uncles).

If the parent of the block is missing from the local block tree, the block cannot be fully validated and added. These blocks are called *orphan blocks*. To handle an orphan block, the node downloads missing blocks as described in [Downloading Blocks](#downloading-blocks), from peers selected as defined in [Selecting Peers for Downloading](#selecting-peers-for-downloading). If the download fails, the node may retry with newly selected peers before abandoning the orphan block. The retry policy can be configured by implementers.

Note that downloading missing blocks does not need to be triggered if it is clear that the orphan block is in a fork diverged before the latest immutable (committed) block, as the node should never revert immutable blocks. A block whose slot is not greater than the slot of the latest immutable block is not its descendant, since slots increase along a chain (step 4 of [Block Header Validation](cryptarchia-protocol.md#block-header-validation)).

```python
def listen_and_process_new_blocks(fork_choice: ForkChoice, local_tree: Tree):
    for block in listen_for_new_blocks():
        try:
            # Run the chain maintenance defined in the Cryptarchia spec.
            local_tree.on_block(block, fork_choice)
        except InvalidBlock:
            continue
        except ParentNotFound:
            # Ignore the orphan block proactively,
            # if it's clear that the orphan block is in a fork behind the latest immutable block
            # because immutable blocks should never be revereted.
            # This check doesn't cover all cases, but the uncovered cases will be handled by
            # the Cryptarchia block validation during the `download_blocks` below.
            if block.slot ≤ local_tree.latest_immutable_block().slot:
                continue
            # In real implemention, downloading can be run in background with the retry policy.
            download_blocks(local_tree, target_block=block.id)
        download_missing_uncles(local_tree)
```

## Downloading Blocks

For performing [Initial Block Download](#initial-block-download) and handling orphan blocks while [Listening for New Blocks](#listening-for-new-blocks), a node sends a `DownloadBlocksRequest` to peers selected as defined in [Selecting Peers for Downloading](#selecting-peers-for-downloading). A peer must respond with blocks in parent-to-child order. To learn the tip of a peer's local chain $`c_{loc}`$ (e.g. the tips of the IBD peers in [Initial Block Download](#initial-block-download)), a node sends a `GetTipRequest` to the peer. This communication should be implemented based on the [Libp2p streaming](https://github.com/libp2p/rust-libp2p/tree/master/protocols/stream).

**Libp2p Protocol ID**: `/logos-blockchain/<fork_digest>/chainsync`, with `<fork_digest>` defined in [Network Protocol Identity](bedrock-eras.md#network-protocol-identity).

```python
class DownloadBlocksRequest:
    # Ask blocks up to the target block.
    # The response may not contain the target block if the responder limits the number of blocks returned.
    # In that case, the requester must repeat the request.
    target_block: BlockId
    # To allow the peer to determine the starting block to return.
    known_blocks: KnownBlocks

class KnownBlocks:
    local_tip: BlockId
    latest_immutable_block: BlockId
    # Additional known blocks.
    # A responder will reject a request if this list contains more than 5.
    additional_blocks: list[BlockId]

class DownloadBlocksResponse:
    # A stream of blocks in parent-to-child order.
    # The max number of blocks to be returned can be limited by implementers.
    # A requester can read the stream until the stream returns "NoMoreBlock" or a failure.
    blocks: Stream[Block | "NoMoreBlock" | "Failure"]

class GetTipRequest:
    pass

class GetTipResponse:
    # The tip of the responder's local chain.
    tip: BlockId
    slot: Slot
    height: int
```

A peer that cannot serve these requests yet (e.g. a peer still performing its own [Initial Block Download](#initial-block-download)) may reject them with a failure response ([Message Encoding](#message-encoding)). The requesting node treats the rejection as a failed request. It also treats a `DownloadBlocksResponse` stream that stops before `"NoMoreBlock"` as a failed request. A request dropped at the end of an [Era Transition Period](bedrock-eras.md#era-transition-period) is not a failed request, and a `GetTipRequest` dropped there is sent again over the identifiers of the era in force.

The target block can be on a fork. A peer answers from its whole block tree, not only from its local chain.

The responding peer uses `KnownBlocks` to determine the optimal starting block for the response stream, aiming to minimize the number of blocks to be returned. The requesting node can include any block it believes could assist in this process to the `KnownBlocks.additional_blocks`. To avoid spamming responders, the size of `KnownBlocks.additional_blocks` is limited to 5.

The responding peer finds the latest common ancestor (i.e. LCA) between the `target_block` and each of the known blocks that it holds. It ignores a known block that it does not hold. If it holds none of the known blocks, it rejects the request. Then, it returns a stream of blocks, starting from the block after the highest LCA on the chain of `target_block`. To mitigate malicious downloading requests, the peer limits the number of blocks to be returned. The detailed implementation is up to implementers, depending on their internal architecture (e.g. storage design).

![Diagram](cryptarchia-bootstr-sync/assets/1fd261aa-09df-8138-b041-c737c9e0071c.png)

The requesting node should repeat `DownloadBlocksRequest`s by updating the `KnownBlocks` in order to download the next batches of blocks. The node selects the peers of each repeated request as defined in [Selecting Peers for Downloading](#selecting-peers-for-downloading). The following code shows how the requesting node can be implemented.

```python
def download_blocks(local_tree: Tree, target_block: BlockId,
                    peers: Optional[List[Node]] = None, known: List[BlockId] = [],
                    stop: Callable[[Block], bool] = lambda block: False):
    latest_downloaded: Optional[Block] = None
    while True:
        # Don't start downloading if target is already in local.
        if local_tree.has(target_block):
            return

        req = DownloadBlocksRequest(
            target_block=target_block,
            known_blocks=KnownBlocks(
                local_tip=local_tree.best_tip().id,
                latest_immutable_block=local_tree.latest_immutable_block().id,
                # Provide the latest downloaded block as well
                # to avoid downloading duplicate blocks
                additional_blocks=sorted(set(known + ([latest_downloaded.id] if latest_downloaded is not None else []))),
            )
        )

        # Send the request to the given peers, or to newly selected peers if none are given,
        # and take the first valid response.
        # See the "Selecting Peers for Downloading" section.
        resp = send_request_to_peers(peers or select_peers(), req)
        if resp is None:
            # No peer responded.
            return

        num_received = 0
        for block in resp.blocks():
            num_received += 1
            latest_downloaded = block
            if not local_tree.has(block.id) and stop(block):
                return
            try:
                # Run the chain maintenance defined in the Cryptarchia spec.
                local_tree.on_block(block)
                # Early stop if the target has been reached.
                if block == req.target_block:
                    return
            except:
                return

        # Stop if the response contained no block.
        if num_received == 0:
            return
```

`best_tip()` is the block that the fork choice rule would select if every chain that contains $`B_\text{imm}`$ were [adoptable](cryptarchia-protocol.md#adoptable-chains).

If the node is continuing from a previous `DownloadBlocksRequest`, it is important to include the latest downloaded block to the `KnownBlocks.additional_blocks` to avoid downloading duplicate blocks. This also lets the next request be answered correctly by a different peer from the one that answered the previous request.

![Diagram](cryptarchia-bootstr-sync/assets/1fd261aa-09df-81c8-b0ff-c858bf97c965.png)

If the requesting node is downloading blocks up to the peer’s tip $`c_{loc}`$ (e.g. [Initial Block Download](#initial-block-download)), the $`c_{loc}`$ may switch while the node is downloading blocks. [Initial Block Download](#initial-block-download) handles this case by fetching the most recent tips of the IBD peers in each round, and downloading blocks up to those tips. Each download starts from the highest LCA between the new tip and the blocks the node already has.

![Diagram](cryptarchia-bootstr-sync/assets/1fd261aa-09df-8157-b410-e2246d81a3fb.png)

### Message Encoding

The rules of [Canonical Encoding](bedrock-block-construction.md#canonical-encoding) apply to the messages of [Downloading Blocks](#downloading-blocks), and the terminals and the `Slot` and `Block` rules of its schema are used here.

A requester opens one stream per request and writes one request frame to it. The responder writes its response frames to the same stream and then closes it:

- to a `GetTipRequest`, one `GetTipResponse`;
- to a `DownloadBlocksRequest`, one `BlockResponse` per block in parent-to-child order, ending with one `NoMoreBlock` or one `DownloadBlocksFailure`.

A requester treats a stream that closes before `NoMoreBlock` or `DownloadBlocksFailure` as a failed request.

```schema
Frame                  = FrameLength Message
FrameLength            = UINT32           ; length of Message in bytes
Message                = Request / GetTipResponse / DownloadBlocksResponse

Request                = DownloadBlocksRequest / GetTipRequest
DownloadBlocksRequest  = %x00 TargetBlock KnownBlocks
GetTipRequest          = %x01
TargetBlock            = Hash32
KnownBlocks            = LocalTip LatestImmutableBlock AdditionalBlocks
LocalTip               = Hash32
LatestImmutableBlock   = Hash32
AdditionalBlocks       = AdditionalCount *Hash32
AdditionalCount        = Byte             ; MUST NOT exceed 5

GetTipResponse         = Tip / GetTipFailure
Tip                    = %x00 Hash32 Slot Height
Height                 = UINT64
GetTipFailure          = %x01 GetTipFailureReason
GetTipFailureReason    = %x00 / %xFF

DownloadBlocksResponse = BlockResponse / NoMoreBlock / DownloadBlocksFailure
BlockResponse          = %x00 Block
NoMoreBlock            = %x01
DownloadBlocksFailure  = %x02 DownloadBlocksFailureReason
DownloadBlocksFailureReason = %x00 Hash32 / %x01 / %x02
```

- A `Message` must take exactly `FrameLength` bytes. A receiver knows from the stream which of the three messages to decode.
- `AdditionalBlocks` lists its block IDs in strictly increasing order, comparing their bytes lexicographically. A responder rejects a request whose list is out of order or repeats an ID.
- A receiver reads `FrameLength` first. If it exceeds the largest encoding of the message the receiver expects, the receiver rejects the frame without reading the rest.

| Message | Largest `FrameLength` |
| --- | --- |
| `Request` | `1 + 32 + 32 + 32 + (1 + 5 × 32)` = 258 |
| `GetTipResponse` | `1 + 32 + 8 + 8` = 49 |
| `DownloadBlocksResponse` | `1` plus the largest `Block` ([Canonical Encoding](bedrock-block-construction.md#canonical-encoding)) of any era the node knows |

The failure reasons are:

| Message | Reason | Meaning |
| --- | --- | --- |
| `GetTipFailure` | `0` | The responder cannot serve requests yet. |
| `GetTipFailure` | `255` | Any other failure. |
| `DownloadBlocksFailure` | `0` | The responder does not know the `target_block`, whose ID follows. |
| `DownloadBlocksFailure` | `1` | The responder finds no block in `known_blocks` to start the stream from. |
| `DownloadBlocksFailure` | `2` | Any other failure. |

### Selecting Peers for Downloading

A node should spread its `DownloadBlocksRequest`s across the peers it knows, instead of sending them only to a fixed set of peers such as the IBD peers. This keeps any single peer, in particular the well-known IBD peers, from serving most of the download traffic of the network. It also lets a node download blocks even when some peers are slow, unreachable, or malicious.

This selection does not apply to the downloads up to the tips of the peers in [Switching to the Online Rule](#switching-to-the-online-rule). For every other `DownloadBlocksRequest`, including each repeated request of the same download, the node selects peers as follows:

1. Consider only peers that support the sync protocol (i.e. that advertise the [Libp2p Protocol ID](#downloading-blocks) above).
2. Randomly select up to $`N_\text{conn}`$ peers from the connected peers.
3. Randomly select up to $`N_\text{disc}`$ peers from the peers that are discovered (e.g. via the peer discovery protocol) but not connected. The node connects to them to send the request.

The node sends the same request to all selected peers concurrently. It reads the first item of each response, and uses the response of the first peer whose first item is not an error. All other responses are dropped. If no peer returns a usable response, the request is considered failed.

If no peer can be selected, the request fails immediately.

Selecting discovered peers that are not connected spreads the requests beyond the current connections, which are often the same well-known peers that the node bootstrapped from. It also lets a node with few connections download blocks.

```python
def select_peers() -> List[Node]:
    eligible = sync_protocol_peers()
    connected = connected_peers() & eligible
    discovered = (discovered_peers() & eligible) - connected
    return random.sample(connected, min(N_conn, len(connected))) \
        + random.sample(discovered, min(N_disc, len(discovered)))

def send_request_to_peers(peers: List[Node], req: DownloadBlocksRequest) -> Optional[DownloadBlocksResponse]:
    # Send the request to all peers concurrently.
    # Return the first response whose first item is not an error.
    # Return None if no such response arrives.
    ...
```

Sending one request to many peers costs some duplicate traffic, because peers that respond later have their responses dropped. Implementers can limit this cost by lowering $`N_\text{conn}`$ and $`N_\text{disc}`$, or by closing the dropped streams as early as possible.

### Downloading Uncles

A node downloads the missing uncles of every chain that contains $`B_\text{imm}`$, is not [adoptable](cryptarchia-protocol.md#adoptable-chains), and that the fork choice rule would prefer to $`c_{loc}`$ if it were adoptable. It downloads them as defined in [Downloading Blocks](#downloading-blocks), with these limits for an entry $`u`$ of a block $`A`$:

- It skips $`u`$ if the slot of $`u`$ is not before the slot of $`A`$, or lies $`W\cdot f^{-1}`$ or more slots before it, with the $`W`$ and $`f`$ ([Constants](cryptarchia-protocol.md#constants)) of the era of the slot of $`A`$.
- It stops the download before it adds a block outside the window of $`u`$, as `outside_window` below defines.
- It downloads the entries of the chain of `best_tip()` before any other.
- Of the blocks of one lottery win, which share their slot and `entropy_contribution`, it downloads the missing uncles of one block at a time. After a failure, it moves to the next block of that win.
- It repeats a failed download with newly selected peers. It waits $`T_\text{round}`$ before the first repetition, and twice the previous wait before each further one, but never more than $`f^{-1}`$ slots, with the $`f`$ of the [era in force](bedrock-eras.md#network-layer). The wait is kept per entry. A download fails if it ends without the uncle in $`T`$. The wait ends when `missing_uncles()` no longer returns the entry.

```python
def download_missing_uncles(local_tree: Tree):
    for block, uncle in local_tree.missing_uncles():
        def outside_window(b: Block) -> bool:
            if not local_tree.has(b.parent_block):
                return True
            # b is not in the tree yet; with its parent in the tree, the parent leads to its fork point with the block.
            fork_point = local_tree.common_ancestor(b.parent_block, block.id)
            # W and f of the era of the slot of block.
            return block.slot - fork_point.slot > W / f or (b.slot >= uncle.slot and b.id != uncle.block_id)

        # With the parent as a known block, the response starts after the fork point of the uncle.
        download_blocks(local_tree, target_block=uncle.block_id, known=[block.parent_block], stop=outside_window)
```

`missing_uncles()` returns the entries of these chains that keep them from being adoptable and whose uncles are missing, each with the block that holds it, in the order and with the exclusions that the limits above set.

## Proposing New Blocks

Unlike [Listening for New Blocks](#listening-for-new-blocks), a node can start proposing blocks only once it uses the Online fork choice rule: from startup if it chose the Online rule at [Setting the Fork Choice Rule](#setting-the-fork-choice-rule), or once it has switched to it ([Switching to the Online Rule](#switching-to-the-online-rule)) if it chose the Bootstrap rule.

## Bootstrapping from Checkpoint

Instead of bootstrapping from the Genesis block or from the local block tree, a node can choose to bootstrap the honest chain starting from a checkpoint block obtained from a trusted checkpoint provider. In this case, the node fully trusts the checkpoint provider and considers blocks deeper than the checkpoint block as immutable (including the checkpoint block itself).

A trusted checkpoint provider exposes an HTTPS endpoint, at an address the node operator configures, allowing nodes to download the checkpoint block and the corresponding ledger state. The details are defined in [Checkpoint Provider HTTPS API](#checkpoint-provider-https-api). The node fetches the checkpoint only over HTTPS and rejects the response if the certificate of the provider does not validate: no block header commits to the ledger state, so only the authenticated channel keeps a party on the network path from altering it.

The checkpoint block must lie at least $`\textbf{w}(B_\text{imm})`$ slots ([Notation](cryptarchia-protocol.md#notation)) before the latest immutable block $`B_\text{imm}`$ of the provider. Otherwise a block whose entries the node checks can reference an uncle whose fork point lies before the checkpoint block. The node cannot obtain such an uncle.

The bootstrapping node imports the downloaded checkpoint block and ledger state before starting bootstrapping. The `checkpoint_ledger_state` carries the recorded chain state defined in [Era Migration](bedrock-eras.md#era-migration), encoded under the era of the slot of the checkpoint block. The imported checkpoint block is used as the latest immutable block $`B_{imm}`$ and the local chain tip $`c_{loc}`$. Starting from the checkpoint block, the same [Initial Block Download](#initial-block-download) is used to downloads blocks up to the tip of the local chain of each peer. As defined in [Setting the Fork Choice Rule](#setting-the-fork-choice-rule), the Bootstrap fork choice rule must be used upon startup.

![Diagram](cryptarchia-bootstr-sync/assets/1fd261aa-09df-817b-883e-df4c9ca6ae54.png)

If it turns out that none of the peers’ local chains are connected to the checkpoint block, the node is terminated with an error, allowing the node operator to select a new checkpoint.

![Diagram](cryptarchia-bootstr-sync/assets/1fd261aa-09df-8138-99a6-eab12e93aeb6.png)

# Details

## Offline Grace Period

The offline grace period $`T_\text{offline}`$ is a period during which a node can be restarted without switching to the Bootstrap rule.

This protocol configures $`T_\text{offline}`$ to 20 minutes. Here are the advantages and disadvantages of a short period:

- Advantages
  - Limits the time malicious peers have to grow a fork that a restarted node would make immutable under the Online rule.
  - Conservatively enables the Bootstrap rule to handle long forks.

- Disadvantages
  - Even a short offline duration triggers the Bootstrap rule, under which the node does not propose until it switches to the Online rule.

The following example explains why $`T_\text{offline}`$ should not be set too long.

- A local node stopped under the Online rule in the following situation. A malicious peer is building a fork that diverged a little less than the finality window $`K`$ before the tip of the local chain. The fork is a little shorter than the local chain.
- The local node just restarted, and the tip of its local chain lies at most $`T_\text{offline}`$ behind its clock. As defined in [Setting the Fork Choice Rule](#setting-the-fork-choice-rule), the node keeps the Online fork choice rule.
- During the offline duration, the malicious peer extended its fork. Now the fork is longer than the local chain, its first block lies at least $`K`$ slots behind the tip of the fork, and at least the finality floor $`\phi`$ of occupied slots follows that block.
- If the restarted node has no IBD peer, or the tip of no honest IBD peer is in the local block tree when [Initial Block Download](#initial-block-download) completes, the node can switch to the fork, and [Commit](cryptarchia-protocol.md#commit) will move $`B_\text{imm}`$ past the common ancestor. Even if the node later receives the honest chain from an honest peer, it cannot revert blocks that are already immutable.
- Even if the malicious peer made its fork long enough after $`T_\text{offline}`$, a node offline for longer than $`T_\text{offline}`$ uses the Bootstrap rule, and rejects the fork unless the fork is denser than the honest chain over the $`s_\text{gen}`$ slots after the common ancestor.

```mermaid
%%{init: {'gitGraph': {'showCommitLabel': false, 'mainBranchName': 'local_chain'}}}%%
gitGraph
    commit
    commit tag: "common ancestor"
    branch fork
    checkout local_chain
    commit
    checkout fork
    commit
    checkout local_chain
    commit
    checkout fork
    commit
    checkout local_chain
    commit tag: "tip when the node stopped"
    checkout fork
    commit
    commit tag: "tip at the restart"
```

The fork is shorter than the local chain when the node stops. It passes the local chain while the node is offline. Lengths are not to scale.

## Checkpoint Provider HTTPS API

A trusted checkpoint provider serves the `GET /checkpoint` API, allowing users (which are not connected via p2p) to download the latest checkpoint block and its corresponding ledger state.

```yaml
openapi: 3.0

paths:
    /checkpoint
        get:
            responses:
                '200':
                    description: OK
                    content:
                        multipart/mixed:
                            schema:
                                type: object
                                properties:
                                    checkpoint_block:
                                        type: string
                                        format: binary
                                    checkpoint_ledger_state:
                                        type: string
                                        format: binary
```
