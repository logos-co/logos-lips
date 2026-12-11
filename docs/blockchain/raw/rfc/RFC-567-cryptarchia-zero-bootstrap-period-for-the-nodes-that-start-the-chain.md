# [RFC] Cryptarchia: Zero bootstrap period for the nodes that start the chain

**Motivation and proposal:** [PR #567](https://github.com/logos-co/logos-lips/pull/567)

## Change log

| **Revision** | **Description** | **Date** |
| --- | --- | --- |
| v1 | Initial RFC | 2026-12-01 |
| v2 | The zero period is an operator recommendation; a node starts the chain when no running node extends it, which covers a restart before the chain has `k` blocks; the 24-hour rule, the constant and the flowchart are scoped to the other nodes; the nodes that start the chain should hold most of the stake; Discussion states the eclipse and split costs; Implementation gains a test task | 2026-12-01 |
| v3 | The nodes that start the chain are tied to the outage: the nodes that restart the network together after an outage in which no running node extended the chain, so a late restarter belongs to the starting set; the Discussion states the condition without a contrast | 2026-12-01 |

## Reviewer Orientation

Single-document change. Read the PR's Motivation first, then [the zero period of the nodes that start the chain](#1-the-operator-of-a-node-that-starts-the-chain-sets-a-prolonged-bootstrap-period-of-zero) and [the proposing rule](#2-a-node-proposes-once-it-uses-the-online-rule) in [Cryptarchia Bootstrapping & Synchronization](#affected-specifications). Check that the zero period reaches every case where no running node extends the chain, that every other node keeps its long range protection, and that the [costs](#costs) are acceptable.

# Discussion

## A zero period, set by the operator

The Prolonged Bootstrap Period lets a node compare the chain it synced with the chains a broader set of peers extend, so it can switch to a better chain before it commits under the Online rule. A node that starts the chain has no such chain to compare with: at the launch of the network only Genesis exists, and after an outage of the whole network no running node extends the chain until some node proposes again. For these nodes the period protects nothing, and its only effect is that no block is proposed for `T_boot` = 24 hours, 86400 slots.

The nodes that start the chain are the genesis nodes at launch, and the nodes that restart the network together after an outage in which no running node extended the chain. The condition is tied to the outage, so a node that comes back a few minutes after the first restarted nodes belongs to the same starting set and adds its stake to it. The definition rests on that condition because of the first `k` blocks: until the chain has `k` blocks, `B_imm` is the Genesis block, so a node that restarts takes the Bootstrap rule whatever its offline time. A short restart of all launch nodes in that window, for an upgrade or a crash fix, is then a restart of the whole network, and the zero period covers it. The node orders its startup checks the same way: `choose_engine_state` tests whether the latest immutable block is Genesis before it reads the offline time.

Whether a node starts the chain is a fact about the network that the node cannot learn locally: a node starting from Genesis looks the same whether the network is launching or running, and a node offline for a while looks the same whether the rest of the network is running or halted. Its operator knows it, as for the `--bootstrap` override of [Setting the Fork Choice Rule](../cryptarchia-bootstr-sync.md#setting-the-fork-choice-rule). No check enforces the setting, so the spec recommends it: the operator should set the period to zero for that start, through the node configuration. The node keeps the Bootstrap rule during Initial Block Download, so nodes that restart the network with configured IBD peers pick their common chain under the Bootstrap rule before they commit to it under the Online rule.

The node already works this way. `choose_engine_state` in `services/chain/chain-service/src/bootstrap/state.rs` starts a node whose latest immutable block is Genesis, or that was offline longer than the grace period, in `Bootstrapping`. The `ProlongedBootstrapPeriod` phase (`services/chain/chain-service/src/service/phases/pbp.rs`) runs a timer of the configured `prolonged_bootstrap_period` (`cryptarchia.service.bootstrap.prolonged_bootstrap_period`, `BootstrapConfig` in `services/chain/chain-service/src/bootstrap/config.rs`, which accepts zero), then switches the chain to `Online`. The leader (`services/chain/chain-leader/src/lib.rs`) waits for `wait_until_chain_becomes_online` before its first proposal. The configuration tooling for local and test networks launches them with a period of one second (`SHORT_PROLONGED_BOOTSTRAP_PERIOD` in `tools/config/src/consensus.rs`), the standalone node configuration (`nodes/node/standalone-node-config.yaml`) with five seconds, and several tests set it to zero.

## Costs

The zero period changes the fork choice of the node whose operator sets it, and of no other node. It has three costs.

- **The node trusts its own start.** A node with a zero period and configured IBD peers commits under the Online rule to the chain those peers serve, with no window to compare it with a broader set of peers. An operator misled into believing the network is restarting, or a node eclipsed at that start, is exposed to the long range fork the period guards against. An operator who leaves the period at zero after that start has the same exposure at the next long restart of the node. The period is set for the start that launches or restarts the chain.
- **The chain grows from the stake of the starting set.** Until the other nodes reach the Online rule, only the nodes that start the chain propose. Under the Bootstrap rule the other nodes pick the denser chain after the point where two chains diverge. An adversary holding more stake than the starting set, yet a minority overall, can build a denser chain from Genesis or from the restart point. The other nodes adopt it and commit to it after `T_boot`, while the nodes that start the chain, under the Online rule, reject it once it diverges more than `k` blocks back: the network splits. Safety in that window needs the starting set to hold more stake than any adversary, so the spec recommends that the nodes that start the chain together hold most of the stake.
- **The operator decides.** Liveness at launch and after an outage depends on operators setting the period, since the node cannot detect either case.

## The proposing rule

A node that chose the Online rule at startup never has a Prolonged Bootstrap Period, so the proposing rule names the Online rule itself: a node proposes from startup when it chose that rule, or once its period is complete when it chose the Bootstrap rule. The node's chain-online notifier (`services/chain/chain-service/src/notifier.rs`) starts as online when the chain starts `Online`, so its leader proposes from startup in that case.

# Details

## 1. The operator of a node that starts the chain sets a Prolonged Bootstrap Period of zero

[Prolonged Bootstrap Period](../cryptarchia-bootstr-sync.md#prolonged-bootstrap-period) gains a paragraph after the 24-hour setting:

- The operator of a node that starts the chain should set its Prolonged Bootstrap Period to zero for that start (e.g., by a configuration value).
- The nodes that start the chain are the genesis nodes at the launch of the network from the Genesis block, and the nodes that restart the network together after an outage in which no running node extended the chain.
- The rationale: when such a node starts with the Bootstrap rule, there is no chain to compare its own with, and a period of `T_boot` would leave every slot of that period without a block.
- With a period of zero the node switches to the Online rule as soon as Initial Block Download is completed or skipped, and starts proposing. The other nodes keep `T_boot` and follow the chain these nodes build.
- The nodes that start the chain should together hold most of the stake: until the other nodes reach the Online rule, only their stake extends the chain the other nodes compare.

The rules that set the period are scoped to the other nodes:

- The same section: a node keeps the Bootstrap rule during its Prolonged Bootstrap Period, `T_boot` or zero as defined in the new paragraph, and the protocol configures the period to 24 hours except for a node that starts the chain.
- The `T_boot` row of [Constants](../cryptarchia-bootstr-sync.md#constants): the Bootstrap rule is used continuously after Initial Block Download, except by a node that starts the chain, with a link to the section.
- The [Overview](../cryptarchia-bootstr-sync.md#overview) flowchart: the timer node reads `24h, or 0 for a node that starts the chain`.

The [Overview](../cryptarchia-bootstr-sync.md#overview) text states that a node proposes once it uses the Online rule, and that the operator of a node that starts the chain should set its period to zero, so the node proposes as soon as its Initial Block Download is completed or skipped, with links to both sections.

## 2. A node proposes once it uses the Online rule

In [Proposing New Blocks](../cryptarchia-bootstr-sync.md#proposing-new-blocks):

```diff
-Unlike [Listening for New Blocks](#listening-for-new-blocks), a node can start proposing blocks after [Prolonged Bootstrap Period](#prolonged-bootstrap-period) is complete. In other words, the node should not propose blocks before switching to the Online fork choice rule.
+Unlike [Listening for New Blocks](#listening-for-new-blocks), a node can start proposing blocks only once it uses the Online fork choice rule: from startup if it chose the Online rule at [Setting the Fork Choice Rule](#setting-the-fork-choice-rule), or once its [Prolonged Bootstrap Period](#prolonged-bootstrap-period) is complete if it chose the Bootstrap rule. In other words, the node should not propose blocks while it uses the Bootstrap fork choice rule.
```

The Cryptarchia Bootstrapping & Synchronization revision is 1.2.1.

# Implementation

- [ ] Add a test: a node started from Genesis with no IBD peer and `prolonged_bootstrap_period` set to zero switches to `Online` and proposes in its first leader slot, while a node with a non-zero period proposes nothing before the period ends (`services/chain/chain-service/src/service/phases/pbp.rs`, `services/chain/chain-leader/src/lib.rs`).
- [ ] Verify the implementation matches this specification.

# Affected Specifications

| Specification | Status | Note |
| --- | --- | --- |
| [Cryptarchia Bootstrapping & Synchronization](../cryptarchia-bootstr-sync.md) | Modified | Revision 1.2.1 |
