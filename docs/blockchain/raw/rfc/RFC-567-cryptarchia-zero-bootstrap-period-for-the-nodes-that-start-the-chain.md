# [RFC] Cryptarchia: Zero bootstrap period for the nodes that start the chain

**Motivation and proposal:** [PR #567](https://github.com/logos-co/logos-lips/pull/567)

## Change log

| **Revision** | **Description** | **Date** |
| --- | --- | --- |
| v1 | Initial RFC | 2026-12-01 |

## Reviewer Orientation

Single-document change. Read the PR's Motivation first, then [the zero period of the nodes that start the chain](#1-the-nodes-that-start-the-chain-have-a-prolonged-bootstrap-period-of-zero) and [the proposing rule](#2-a-node-proposes-once-it-uses-the-online-rule) in [Cryptarchia Bootstrapping & Synchronization](#affected-specifications). Check that the zero period reaches every case where no node extends the chain, and that it leaves the long range protection of every other node in place.

# Discussion

## A zero period, set by the operator

The Prolonged Bootstrap Period lets a node compare the chain it synced with the chains a broader set of peers extend, so it can switch to a better chain before it commits under the Online rule. A node that starts the chain has no such chain to compare with: at the launch of the network only Genesis exists, and after an outage of the whole network no node extends the chain until some node proposes again. For these nodes the period protects nothing, and its only effect is that no block is proposed for `T_boot` = 24 hours, 86400 slots.

Whether a node starts the chain is a fact about the network that the node cannot learn locally: a node starting from Genesis looks the same whether the network is launching or running, and a node offline longer than `T_offline` looks the same whether the rest of the network is running or halted. Its operator knows it, as for the `--bootstrap` override of [Setting the Fork Choice Rule](../cryptarchia-bootstr-sync.md#setting-the-fork-choice-rule). So the operator sets the period to zero for that start, through the node configuration. The node keeps the Bootstrap rule during Initial Block Download, so nodes that restart the network with configured IBD peers still pick their common chain under the Bootstrap rule before they commit to it under the Online rule.

The node already works this way. `choose_engine_state` in `services/chain/chain-service/src/bootstrap/state.rs` starts a node whose latest immutable block is Genesis, or that was offline longer than the grace period, in `Bootstrapping`. The `ProlongedBootstrapPeriod` phase (`services/chain/chain-service/src/service/phases/pbp.rs`) runs a timer of the configured `prolonged_bootstrap_period` (`cryptarchia.service.bootstrap.prolonged_bootstrap_period`, `BootstrapConfig` in `services/chain/chain-service/src/bootstrap/config.rs`, which accepts zero), then switches the chain to `Online`. The leader (`services/chain/chain-leader/src/lib.rs`) waits for `wait_until_chain_becomes_online` before its first proposal. The configuration tooling for local and test networks launches them with a period of one second (`SHORT_PROLONGED_BOOTSTRAP_PERIOD` in `tools/config/src/consensus.rs`), the standalone node configuration (`nodes/node/standalone-node-config.yaml`) with five seconds, and several tests set it to zero.

The cost: a node whose operator leaves the period at zero after that start skips the comparison window at its next long restart, and loses the long range protection the period gives. The period is set for the start that launches or restarts the chain, and the other nodes keep `T_boot` and follow the chain these nodes build. The chain grows from the stake of the nodes that start it until the other nodes reach the Online rule.

## The proposing rule

A node that chose the Online rule at startup never has a Prolonged Bootstrap Period, so the proposing rule names the Online rule itself: a node proposes from startup when it chose that rule, or once its period is complete when it chose the Bootstrap rule. The node's chain-online notifier (`services/chain/chain-service/src/notifier.rs`) starts as online when the chain starts `Online`, so its leader proposes from startup in that case.

# Details

## 1. The nodes that start the chain have a Prolonged Bootstrap Period of zero

[Prolonged Bootstrap Period](../cryptarchia-bootstr-sync.md#prolonged-bootstrap-period) gains a paragraph after the 24-hour setting:

- A node that starts the chain has a Prolonged Bootstrap Period of zero, set by its operator for that start (e.g., by a configuration value).
- Such a node is one of the genesis nodes at the launch of the network from the Genesis block, or one of the nodes that restart the network after every node has been offline longer than `T_offline`. These nodes start with the Bootstrap rule, as [Setting the Fork Choice Rule](../cryptarchia-bootstr-sync.md#setting-the-fork-choice-rule) defines.
- The rationale: no other node extends the chain, so there is no chain to compare with, and a period of `T_boot` would leave every slot of that period without a block.
- With a period of zero the node switches to the Online rule as soon as Initial Block Download is completed or skipped, and starts proposing. The other nodes keep `T_boot`.

The [Overview](../cryptarchia-bootstr-sync.md#overview) states that a node proposes once it uses the Online rule, and that a node starting the chain has a period of zero and proposes from its start, with a link to the section.

## 2. A node proposes once it uses the Online rule

In [Proposing New Blocks](../cryptarchia-bootstr-sync.md#proposing-new-blocks):

```diff
-Unlike [Listening for New Blocks](#listening-for-new-blocks), a node can start proposing blocks after [Prolonged Bootstrap Period](#prolonged-bootstrap-period) is complete. In other words, the node should not propose blocks before switching to the Online fork choice rule.
+Unlike [Listening for New Blocks](#listening-for-new-blocks), a node can start proposing blocks only once it uses the Online fork choice rule: from startup if it chose the Online rule at [Setting the Fork Choice Rule](#setting-the-fork-choice-rule), or once its [Prolonged Bootstrap Period](#prolonged-bootstrap-period) is complete if it chose the Bootstrap rule. In other words, the node should not propose blocks while it uses the Bootstrap fork choice rule.
```

The Cryptarchia Bootstrapping & Synchronization revision is 1.0.5.

# Implementation

- [ ] No implementation required: the node reads the Prolonged Bootstrap Period from `cryptarchia.service.bootstrap.prolonged_bootstrap_period`, which accepts zero, and its leader proposes once the chain service is `Online`.
- [ ] Verify the implementation matches this specification.

# Affected Specifications

| Specification | Status | Note |
| --- | --- | --- |
| [Cryptarchia Bootstrapping & Synchronization](../cryptarchia-bootstr-sync.md) | Modified | Revision 1.0.5 |
