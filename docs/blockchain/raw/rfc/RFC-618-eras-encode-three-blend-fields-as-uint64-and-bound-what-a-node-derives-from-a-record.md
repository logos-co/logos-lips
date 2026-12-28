# [RFC] Eras: Encode three Blend fields as UINT64 and bound what a node derives from a record

**Motivation and proposal:** [PR #618](https://github.com/logos-co/logos-lips/pull/618)

## Change log

| **Revision** | **Description** | **Date** |
| --- | --- | --- |
| v1 | Initial RFC | 2026-12-21 |
| v2 | The Blend rule drops $`T_M + 1`$, which the bound on $`T \cdot \Delta_n`$ implies, and the quota rule the formula of $`Q_L`$ and the sentence on $`Q_W`$. The mempool rule is shorter. The open differences drop the minimums of $`\beta_{max}`$ and $`V`$, which Core Quota and the rule on $`r_1`$ imply | 2026-12-21 |

## Reviewer Orientation

Read the PR's Motivation first. The node changes are those of [logos-blockchain#4500](https://github.com/logos-blockchain/logos-blockchain/pull/4500), which merged two stacks of node PRs, up to [logos-blockchain#4505](https://github.com/logos-blockchain/logos-blockchain/pull/4505), into the node's master. They enforce Clippy's cast lints, remove floating point from consensus, and compute the values derived from an era's parameters once, when the deployment loads. Most of that work keeps every value. This RFC states the three parts that change what a record encodes or which records a node accepts, and that no open RFC covers. The three changes are independent. Each has one subsection in [Discussion](#discussion) and one in [Details](#details), under the same name. The node implements all three, except that its check of the transition period predates [RFC-528](https://github.com/logos-co/logos-lips/pull/528) ([Blend bounds](#blend-bounds)).

| # | Priority | Document / Change | What to look for |
| --- | --- | --- | --- |
| 1 | Critical | **Start here**: [Blend field widths](#1-blend-field-widths), [Bedrock Eras](#affected-specifications) | three encodings, which change every era digest and fork digest |
| 2 | High | [Blend bounds](#2-blend-bounds), [Bedrock Eras](#affected-specifications) | each bound against the value the node derives; which ones are new; the node's check of the transition period |
| 3 | Low | [Mempool bound](#3-mempool-bound), [Bedrock Eras](#affected-specifications) | skim: one sum |

# Discussion

## What the node changes, and which RFC states it

| Node change | Specification |
| --- | --- |
| The total stake inference in exact integers, `learning_rate` as a ratio, epochs shorter than $`2^{64}`$ slots ([logos-blockchain#4467](https://github.com/logos-blockchain/logos-blockchain/pull/4467)) | [RFC-529](https://github.com/logos-co/logos-lips/pull/529) |
| `slot_activation_coeff` below $`1 - 1/e`$, so that the lottery constant $`t_0`$ is a field element at an inferred total stake of 1 ([logos-blockchain#4468](https://github.com/logos-blockchain/logos-blockchain/pull/4468)) | [RFC-608](https://github.com/logos-co/logos-lips/pull/608), stacked on RFC-571 and RFC-529, whose rule on $`f`$ also keeps $`t_0`$ below $`p`$. Its Implementation lists this refusal. |
| The Proof of Work parameter bounds and the difficulty updates in unbounded integers ([logos-blockchain#4469](https://github.com/logos-blockchain/logos-blockchain/pull/4469), [logos-blockchain#4471](https://github.com/logos-blockchain/logos-blockchain/pull/4471)) | [RFC-599](https://github.com/logos-co/logos-lips/pull/599) |
| The base fee and the storage price capped at $`2^{64}-1`$ instead of wrapping ([logos-blockchain#4463](https://github.com/logos-blockchain/logos-blockchain/pull/4463)) | [RFC-609](https://github.com/logos-co/logos-lips/pull/609) |
| Three Blend fields encoded as 64-bit integers ([logos-blockchain#4457](https://github.com/logos-blockchain/logos-blockchain/pull/4457)) | this RFC, [Blend field widths](#blend-field-widths) |
| The Blend values checked when the deployment loads ([logos-blockchain#4462](https://github.com/logos-blockchain/logos-blockchain/pull/4462)) | this RFC, [Blend bounds](#blend-bounds) |
| The transaction time to live plus the retirement grace below $`2^{64}`$ seconds ([logos-blockchain#4465](https://github.com/logos-blockchain/logos-blockchain/pull/4465)) | this RFC, [Mempool bound](#mempool-bound) |

The other changes keep every value, and need no specification change:

- What the node computed in floating point outside the total stake inference is now integer arithmetic, with the results the specifications define: the bit widths $`\lceil \log_2(x+1) \rceil`$ of the [Activity Threshold](../blend-protocol.md#activity-threshold) (`blend/message/src/reward/epoch.rs`), and the cover message draws, at the same probabilities (`blend/scheduling/src/cover_traffic.rs`).
- Integer formulas are rearranged so that no intermediate value overflows, with the same results: $`\lfloor 1/f \rfloor`$, $`\lfloor W/f \rfloor`$, $`N_b = \lfloor L \cdot f \rfloor`$ and the widest uncle reference window $`\lfloor 3k/5 \rfloor`$ (`consensus/cryptarchia-engine`).
- Narrowing casts became checked conversions of values that already fit: the SDP nonce, the fee tip, the channel key index, the Proof of Selection index and the block density window.
- The NAT mapping lease is a node setting in whole seconds from 1 to $`2^{32}-1`$ ([logos-blockchain#4466](https://github.com/logos-blockchain/logos-blockchain/pull/4466), [logos-blockchain#4505](https://github.com/logos-blockchain/logos-blockchain/pull/4505)), the lifetimes that NAT-PMP and PCP carry, where 0 deletes a mapping. [P2P Nat Solution](../p2p-nat-solution.md) leaves renewal to the port mapping protocol in use.
- The node's HTTP API and C bindings, its wallet transaction builder, settings and internal indices, its 64-bit target guard, and the Proof of Work reward settings, which take the rules the node already checked.

## Blend field widths

The node holds $`\Phi_{CC}`$ and $`V`$ as `usize` counts, and $`T_H`$ as a `RoundCount`, a non-zero `u64` like every other count of Blend rounds (`blend/primitives/src/time.rs`). It encodes each as eight little-endian bytes (`SETTINGS_HEX` in `nodes/node/binary/src/config/deployment/era/ruleset/v1/blend/codec.rs`). The node refuses to build for a target whose `usize` is not 64 bits wide ([logos-blockchain#4447](https://github.com/logos-blockchain/logos-blockchain/pull/4447)), so a `usize` and a `UINT64` hold the same values. The record carried $`\Phi_{CC}`$ and $`V`$ as `UINT32`, and $`T_H`$ as `UINT128`, the only 16-byte field of the record.

As a `UINT32`, $`V`$ kept $`2V`$, from which $`r_1`$ and $`r_E`$ derive, within 64 bits. As a `UINT64` it does not, so [Blend bounds](#blend-bounds) bounds $`V`$ at $`2^{63}-1`$.

The `blend` section keeps its length, 104 bytes, as the two fields that grow by four bytes make up for the eight that $`T_H`$ loses, but its bytes change, so every era digest and fork digest changes. Bedrock has no mainnet. A testnet running the old encoding restarts at the release that carries this change, which also carries the new encoding of `learning_rate` of RFC-529, so the change needs no migration.

## Blend bounds

[logos-blockchain#4462](https://github.com/logos-blockchain/logos-blockchain/pull/4462) computes the values that the Blend services derive from a record when the deployment loads, instead of where the services use them behind an `expect`, and refuses a record for which one of them does not fit (`validate` in `nodes/node/binary/src/config/deployment/era/ruleset/v1/blend/mod.rs`). Two of the bounds below were already checked when the deployment loads, and a third in another form. None is written in the specifications, and two implementations must agree on which records are valid.

| Bound | Value bounded | Reference value | Before the stacks |
| --- | --- | --- | --- |
| $`V \le 2^{63}-1`$ | $`2V`$, from which $`r_1`$ and $`r_E`$ derive | 156 | not needed while $`V`$ was a `UINT32` |
| $`r_1 \ge 1`$ | the messages a node reads from a core connection per round | 20 | checked, not specified |
| $`T_E \cdot \Delta_n \lt 2^{64}`$ seconds | the time a node gives an edge node to send its message | 1 | refused from $`2^{32}`$ rounds, or past the largest duration |
| $`W \lt 2^{64}`$ rounds | the observation window | 30 | held in 128 bits |
| $`T \cdot \Delta_n \lt 2^{64}`$ seconds | the transition period, at least $`T_M + 1`$ rounds | 30 | an unchecked product |
| $`Q_L \le 2^{20}-1`$ | the leadership quota, $`\beta_{max} \cdot (1 + R_D)`$ | 6 | an `expect` while the era runs |
| $`Q_C \le 2^{20}-1`$ at $`N`$ = `minimum_network_size` | the core quota, largest at the smallest network Blend runs on | 60,750 | checked, not specified |

The reference values are those of [Global Parameters](../blend-protocol.md#global-parameters), with a slot of one second and a minimal network size of 32, so $`Q_C = \lceil C \cdot (\beta_{max} + R_C \cdot \beta_{max}) / 32 \rceil = \lceil 648{,}000 \cdot 3 / 32 \rceil`$, with $`C = E \cdot F_C`$. The proof of work quota $`Q_W = \beta_{max}`$ is at most $`Q_L`$, and fits whenever $`Q_L`$ does.

The bound on $`T \cdot \Delta_n`$ also bounds $`T_M + 1`$, as $`T`$ is at least $`T_M + 1`$ rounds and $`\Delta_n`$ at least 1 second. [RFC-528](https://github.com/logos-co/logos-lips/pull/528) counts the broadcast of the payload in the message traversal time, $`T_M = \beta_{max} \cdot (\eta + \Delta_{max}) + \eta`$, and [logos-blockchain#4483](https://github.com/logos-blockchain/logos-blockchain/pull/4483) computes it so in the services, with checked arithmetic behind an `expect` (`max_data_message_delay_in_rounds` in `services/blend/src/settings/mod.rs`). The check of #4462 predates it: it bounds $`\beta_{max} \cdot (\Delta_{max} + \eta) + 1`$, without the broadcast, and the node then adds the round to $`T_M`$ saturating (`epoch_transition_slots`). A record whose $`T_M`$ does not fit 64 bits while that sum does passes the check, and the node panics computing $`T_M`$ as it loads the deployment. With a slot of one second, a record whose $`T_M`$ is $`2^{64}-1`$ gets a transition period of $`2^{64}-1`$ rounds, where the rule refuses it. The node needs to compute $`T_M`$ with the broadcast, and $`T_M + 1`$ without saturating ([Implementation](#implementation)).

## Mempool bound

The node discards a transaction it retired for its age once its age reaches the time to live plus the retirement grace (`is_due_for_release` in `services/tx-service/src/backend/policy/ttl.rs`). [logos-blockchain#4465](https://github.com/logos-blockchain/logos-blockchain/pull/4465) refuses a record whose sum of the two does not fit a `u64` number of seconds, which would overflow there. The reference values add up to 4,200 seconds.

## Differences this RFC leaves open

- The node's `cryptarchia` section holds `root_window` and `channel_withdraw_delay` after `max_transactions_size`, and its `gas_profile` holds nine fields after `claim_pow_reward`: `kilobyte`, `note_set`, `proof`, `root`, `buffered`, `nullifier`, `commitment`, `signature` and `user_step`. [Era Parameters](../bedrock-eras.md#era-parameters) lists none of them. `ROOT_WINDOW` is a constant of [Ledger](../bedrock-mantle.md#ledger) and `WITHDRAW_DELAY` one of [Mantle Channels](../bedrock-mantle-channels.md#channel_withdraw), and [Gas Determination](../bedrock-mantle.md#gas-determination) has nine costs, one per Operation. The difference predates the stacks and changes every era digest, so it needs its own RFC, with the gas model.
- The node refuses a record whose `rate_den` times `target_claims_per_block` does not fit 64 bits (`RewardPoWConfig::new` in `ledger/src/config.rs`). [Reward Pool](../proof-of-work.md#reward-pool) computes the product in unbounded integers. This predates the stacks. RFC-599, which states the Proof of Work parameter rules, would carry it.
- The node requires `network_absorption_in_rounds`, `maximum_release_delay_in_rounds`, `edge_node_send_deadline_in_rounds` and `core_handshake_deadline_in_rounds` to be at least 1, and `minimum_network_size` to be at least 2. This predates the stacks. `num_blend_layers` and `verification_rate_per_second` are at least 1 by the rule $`C \cdot \beta_{max} \gt 0`$ of [Core Quota](../blend-protocol.md#core-quota) and by the rule $`r_1 \ge 1`$ of this RFC. [Global Parameters](../blend-protocol.md#global-parameters) bounds $`\Phi_{CC}`$ from 3 to 5, which the node checks too.
- [RFC-611](https://github.com/logos-co/logos-lips/pull/611)'s rule on `max_gas_per_block` times the denominator of `fee_adjustment_rate` has no node check yet.

# Details

## 1. Blend field widths

[Era Parameters](../bedrock-eras.md#era-parameters):

```diff
-| `blend` | `target_peering_degree` | `UINT32` | $`\Phi_{CC}`$ of [Global Parameters](blend-protocol.md#global-parameters) |
-| `blend` | `verification_rate_per_second` | `UINT32` | $`V`$ of [Global Parameters](blend-protocol.md#global-parameters) |
+| `blend` | `target_peering_degree` | `UINT64` | $`\Phi_{CC}`$ of [Global Parameters](blend-protocol.md#global-parameters) |
+| `blend` | `verification_rate_per_second` | `UINT64` | $`V`$ of [Global Parameters](blend-protocol.md#global-parameters) |
 | `blend` | `edge_node_send_deadline_in_rounds` | `UINT64` | $`T_E`$ of [Global Parameters](blend-protocol.md#global-parameters) |
-| `blend` | `core_handshake_deadline_in_rounds` | `UINT128` | $`T_H`$ of [Global Parameters](blend-protocol.md#global-parameters) |
+| `blend` | `core_handshake_deadline_in_rounds` | `UINT64` | $`T_H`$ of [Global Parameters](blend-protocol.md#global-parameters) |
```

No field is a `UINT128` any more, and `ENCODERS` drops it.

Test vector, from the node's fixture: a `blend` section whose fields are, in table order, 1, 2, 3, 4, 5/13, 0, 6, 4, 8, 9, 10, 11 and 12 encodes as

```
0100000000000000 0200000000000000 0300000000000000 0400000000000000 05000000 0d000000 0000000000000000
0600000000000000 0400000000000000 0800000000000000 0900000000000000 0a00000000000000
0b00000000000000 0c00000000000000
```

## 2. Blend bounds

[Era Parameters](../bedrock-eras.md#era-parameters), after the rule on `replication_factor`:

> In every record, `verification_rate_per_second` is at most $`2^{63}-1`$, and $`r_1`$ of [Global Parameters](../blend-protocol.md#global-parameters) is at least 1. Otherwise $`2V`$, from which $`r_1`$ and $`r_E`$ derive, does not fit 64 bits, or a node reads no message from a core connection.
>
> In every record, $`T_E \cdot \Delta_n`$ and $`T \cdot \Delta_n`$ are below $`2^{64}`$ seconds, and $`W`$ is below $`2^{64}`$ rounds, with $`T_E`$ and $`W`$ of [Global Parameters](../blend-protocol.md#global-parameters), $`T`$ of [Transition Period](../blend-protocol.md#transition-period), and a [round](../blend-protocol.md#time) lasting $`\Delta_n`$. Otherwise the time a node gives an edge node to send its message, the transition period or the observation window does not fit 64 bits.
>
> In every record, the leadership quota $`Q_L`$ of [Leadership Quota](../blend-protocol.md#leadership-quota) is at most $`2^{20}-1`$, and so is the core quota $`Q_C`$ of [Core Quota](../blend-protocol.md#core-quota) at $`N`$ = `minimum_network_size`, the largest core quota of an epoch in which Blend runs ([Minimal Network Size](../blend-protocol.md#minimal-network-size)). Otherwise a quota does not fit the 20 bits that the [Proof of Quota](../proof-of-quota.md#public-values) gives it.

## 3. Mempool bound

[Era Parameters](../bedrock-eras.md#era-parameters), after the rule that the time to live and the retirement grace are at least 1:

> In every record, the sum of `transaction_ttl_in_seconds` and `retirement_grace_in_seconds` is below $`2^{64}`$. Otherwise the age at which a node discards a transaction retired for its age ([Expiry](../mempool.md#expiry), [Effects of Retirement](../mempool.md#effects-of-retirement)) does not fit a `uint64` number of seconds.

# Implementation

- [x] Encode `target_peering_degree`, `verification_rate_per_second` and `core_handshake_deadline_in_rounds` as eight-byte integers, and refuse a `verification_rate_per_second` above $`2^{63}-1`$ ([logos-blockchain#4457](https://github.com/logos-blockchain/logos-blockchain/pull/4457))
- [x] Refuse, when the deployment loads, a record whose $`T_E \cdot \Delta_n`$, $`W`$, $`T \cdot \Delta_n`$ or $`Q_L`$ does not fit ([logos-blockchain#4462](https://github.com/logos-blockchain/logos-blockchain/pull/4462))
- [ ] Compute $`T_M`$ with the broadcast of RFC-528, $`\beta_{max} \cdot (\eta + \Delta_{max}) + \eta`$, and $`T_M + 1`$ without saturating, in `try_epoch_transition_period` and `epoch_transition_slots` (`nodes/node/binary/src/config/deployment/era/ruleset/v1/blend/mod.rs`), so that the node refuses a record whose transition period does not fit, instead of panicking in `max_data_message_delay_in_rounds` or saturating $`T`$
- [x] Refuse a record whose time to live plus retirement grace does not fit a `u64` number of seconds ([logos-blockchain#4465](https://github.com/logos-blockchain/logos-blockchain/pull/4465))
- [ ] Verify the implementation matches this specification

# Affected Specifications

| Specification | Status | Note |
| --- | --- | --- |
| [Bedrock Eras](../bedrock-eras.md) | Modified | Revision 1.4.0 |
