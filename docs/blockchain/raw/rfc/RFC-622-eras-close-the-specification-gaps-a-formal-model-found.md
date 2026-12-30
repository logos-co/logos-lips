# [RFC] Eras: Close the specification gaps a formal model found

**Motivation and proposal:** [PR #622](https://github.com/logos-co/logos-lips/pull/622)

## Change log

| **Revision** | **Description** | **Date** |
| --- | --- | --- |
| v1 | Initial RFC | 2026-12-21 |
| v2 | Corrected the Discussion of recent roots, the Blend reward after an epoch with no block and the bounds on the Blend difficulty. Moved the claim transaction into the record rules of Details, and stated in Implementation where the node differs. | 2026-12-21 |
| v3 | Moved the Blend reward after an epoch with no block from the open questions to Details, following the node. Added the Service Reward Distribution Protocol to the Affected Specifications. | 2026-12-21 |
| v4 | Made Blend's Reward Calculation read its income from the Service Reward Distribution Protocol, named the paying block in SDP Epoch Finalization, and stated when an unpaid share returns to the reserve. Added the Service Declaration Protocol to the Affected Specifications. | 2026-12-21 |
| v5 | Named the paying block in the Introduction and the Overview of Block Rewards. | 2026-12-21 |
| v6 | Moved the minimum SDP stake from the open questions to Details: a reference value of 100,000 LOGOS, marked as subject to change. | 2026-12-22 |
| v7 | Added the node's two bounds on the Blend difficulty to the record rules of Details, and narrowed open question 1 to the size of the Blend radicand. | 2026-12-22 |
| v8 | Made the declarations of the Genesis examples stake the minimum stake, and noted the supply of the analysis's worked example. | 2026-12-22 |
| v9 | Merged master, whose revision 1.5.0 of Bedrock Eras made this change its revision 1.6.0. | 2026-12-22 |
| v10 | Moved the size of the Blend radicand from the open questions to Details: integers of any size, as the node computes it. | 2026-12-22 |
| v11 | Moved $`F_1`$ below $`r_1`$ from the open questions to Details as a record rule, with $`F_T`$ read from `target_transactions_per_block`, and added its node check to Implementation. | 2026-12-22 |
| v12 | Merged master, which now bounds the proof-of-work parameters, the inputs of the core quota and the first slot of every era, computes the difficulty updates in unbounded integers, and writes the window of pooled fees as $`T`$ blocks. Dropped those from this change, and renumbered four revisions above master's. | 2026-12-22 |
| v13 | Added the passing value 169 to the test of the traffic rule, and renamed Details 10 after its arithmetic moved to master. | 2026-12-22 |
| v14 | Merged master, whose revisions 1.13.0 and 1.13.1 of Blend Protocol made this change its revision 1.14.0. | 2026-12-24 |
| v15 | Moved transaction selection from the open questions to Details: the block construction example of Execution Market sorts the valid transactions by their priority tip and packs them by their Execution Gas. | 2026-12-24 |
| v16 | Took transaction selection out of this change: restored master's block construction example of Execution Market, and recorded its conflict with the block building of Mempool under Findings outside this change. | 2026-12-24 |
| v17 | Added record rules on the minimal network size, the minimum emission rate, the core handshake deadline and the smoothing precision of proof of work, stated the size of the claim transaction, made the `key_nullifier` of a Proof of Quota a `FieldElement`, and defined $`\eta`$ once in Blend Protocol. Reworked the example of the minimum-stake analysis at $`S_{cap}`$, made the timing tables of the Service Declaration Protocol state that every epoch has a block, and corrected the window of pooled fees after it starts over and the coverage of the Mantle opcode table. | 2026-12-25 |

## Reviewer Orientation

Read the PR's Motivation first. The changes are independent of each other. The node at master [`1c138b09c`](https://github.com/logos-blockchain/logos-blockchain/tree/1c138b09c) already computes what each one states, except as [Implementation](#implementation) notes. Check that each rule reads as the node behaves, and that no other text contradicts it.

| # | Priority | Document / Change | What to look for |
| --- | --- | --- | --- |
| 1 | Critical | **Start here**: [Recent roots and the block height](#1-recent-roots-and-the-block-height), [Mantle](#affected-specifications) | the window compares sums and keeps the same roots recent |
| 2 | Critical | **Start here**: [Rules of a record and a schedule](#2-rules-of-a-record-and-a-schedule), [Bedrock Eras](#affected-specifications) | the traffic rule, which the node does not check yet; each other bound against the derivation it protects |
| 3 | Critical | [Proof decoding](#3-proof-decoding), [Mantle Transaction Encoding](#affected-specifications), [Proof of Quota](#affected-specifications) | the two rejections that now apply to every `Groth16Proof`, and the field-element rule on the `key_nullifier` |
| 4 | Critical | [Full note set trees](#4-full-note-set-trees), [Mantle](#affected-specifications) | a block that adds to a full tree is invalid |
| 5 | Critical | [Step 1 of Block Execution](#5-step-1-of-block-execution), [Block Construction](#affected-specifications) | step 1 runs only at the first block of an epoch |
| 6 | Critical | [Blend reward after an epoch with no block](#6-blend-reward-after-an-epoch-with-no-block), [Block Rewards](#affected-specifications) | the epoch paid when the parent lies two or more epochs back |
| 7 | High | [Blend providers and clocks](#7-blend-providers-and-clocks), [Blend Protocol](#affected-specifications) | the provider set that the active-message checks read, and how long it is kept |
| 8 | High | [Chain data across eras](#8-chain-data-across-eras), [Bedrock Eras](#affected-specifications) | the era of the operation data limit; delays in rounds of the previous era |
| 9 | High | [Minimum emission rate](#9-minimum-emission-rate), [Block Rewards](#affected-specifications) | the offset inside the clamp; four constants rounded down once |
| 10 | Medium | [Reward floor and spent tickets](#10-reward-floor-and-spent-tickets), [Proof of Work](#affected-specifications) | the derived floor; the slot kept with a spent ticket |
| 11 | Medium | [Genesis block](#11-genesis-block), [Bedrock Genesis Block](#affected-specifications) | the recomputed example inscription |
| 12 | Medium | [Minimum stake](#12-minimum-stake), [Service Declaration Protocol](#affected-specifications), [Static Minimum Stake Estimation](#affected-specifications) | the reference value, marked as subject to change |
| 13 | Low | [Message size and block tips](#13-message-size-and-block-tips), [Chores](#chores) | skim |

# Discussion

## Compatibility

No change alters an encoding. Some rules change what the node does. It refuses an era record whose $`F_1`$ is not below $`r_1`$, whose `min_emission_rate` is not below `max_emission_rate`, whose $`T_H \cdot \Delta_n`$ is not below $`2^{64}`$ seconds, or whose `ema_smoothing_precision` is below 2. The reference values and the node's shipped era records pass all four. The node already refuses a `minimum_network_size` below 2. It rejects a `key_nullifier` not less than $`p`$. Two values of the Genesis examples change: `POW_REWARD_POOL`, which the node already uses, and the `amount` of each declaration, which now reads the minimum stake. Every record of the reference schedule meets the new rules.

## Recent roots

As integers, the new comparisons keep the same roots recent as the old ones. The old ones compute `block_height - ROOT_WINDOW`, which is negative below height 1,024. In a `uint64` it wraps, and a block then finds the Genesis root not recent. The new ones subtract nothing.

## Findings outside this change

- [Block Builder Mechanism](../execution-market.md#block-builder-mechanism-block-construction) of Execution Market sorts the candidate transactions by revenue, and its example reads `tx.execution_gas_price`, `tx.revenue` and `tx.gas_limit`, which a Mantle Transaction does not have. [Block Building Input](../mempool.md#block-building-input) of Mempool has a leader pass over the pending transactions in admission order, and include those that depend on each other. The node follows Mempool.

# Details

## 1. Recent roots and the block height

[Mantle](../bedrock-mantle.md#ledger) defines the block height. A `BlockHeight` is a `uint64`. The Genesis block has height 0, and every other block has the height of its parent plus one.

A recent root records `replaced_at`, the height of the block at whose end it stopped being the root of its set, in place of `last_block`. The prune, the recency rule and the check of a commitment root compare `replaced_at + ROOT_WINDOW` with `block_height`. None of them subtracts from a height.

```diff
 class RecentRoot:
     peaks: list[(MerkleRoot, int)]
-    last_block: BlockHeight | None
+    replaced_at: BlockHeight | None

 # record_commitment_root
-        self.recent_commitment_roots[self.current_commitment_root].last_block = block_height - 1
+        self.recent_commitment_roots[self.current_commitment_root].replaced_at = block_height
 # ...
-            if recent.last_block is not None and recent.last_block < block_height - ROOT_WINDOW + 1:
+            if recent.replaced_at is not None and recent.replaced_at + ROOT_WINDOW <= block_height + 1:

 # check of a commitment root
-        assert last_block is None or last_block >= block_height - ROOT_WINDOW
+        assert replaced_at is None or replaced_at + ROOT_WINDOW > block_height
```

## 2. Rules of a record and a schedule

[Era Parameters](../bedrock-eras.md#era-parameters) gains these rules. Each one states what breaks without it.

- In every record, `slot_window` is at least 1.
- In every record, `target_peering_degree` is at least 3 and at most 5.
- In every record, `minimum_network_size` is at least 2.
- In every record, `min_emission_rate` is below `max_emission_rate`.
- In every record, $`T_H \cdot \Delta_n`$ is below $`2^{64}`$ seconds, beside $`T_E \cdot \Delta_n`$ and $`T \cdot \Delta_n`$.
- In every record, $`F_1`$ of [Expected Traffic](../blend-protocol.md#expected-traffic) is below $`r_1`$. $`F_D`$ is $`f`$, since a round lasts one slot, and $`F_T`$ is `target_transactions_per_block` times $`F_D`$. Since $`F_1`$ is above 0, the rule implies $`r_1 \ge 1`$, which the rule on `verification_rate_per_second` no longer states.

A size rule of Era Parameters reads a claim transaction. That transaction holds one `TRANSFER`, which spends the claim's note into one output, and is 365 bytes.

[Era Boundaries](../bedrock-eras.md#era-boundaries) gains one rule: in every schedule, `start_time_of_era(n)` is below $`2^{64}`$ for every era `n`.

The statements these rules replace are deleted or link to them:

- [Expected Traffic](../blend-protocol.md#expected-traffic) links to the record rule in place of stating $`F_1 < r_1`$, and sizes the reference `TARGET_TXS_PER_BLOCK`. [Global Parameters](../blend-protocol.md#global-parameters) derives $`F_T`$ from it, and [Parameters](../proof-of-work.md#parameters) no longer defines it as $`F_T / F_D`$.
- [Global Parameters](../blend-protocol.md#global-parameters) drops the bound $`3 \le \Phi_{CC} \le 5`$ and links to the record rule.

## 3. Proof decoding

[Mantle Transaction Encoding](../bedrock-mantle-encoding.md):

- A decoder MUST reject a `Groth16Proof` whose `pi_a`, `pi_b` or `pi_c` has bit 6 set or a coordinate not less than $`q`$. These are the two rejections that the point encoding states.
- $`q`$, the modulus of the base field of BN254, is `0x30644e72e131a029b85045b68181585d97816a916871ca8d3c208c16d87cfd47`.
- The `proof_of_selection` of a `BlendActivityProof` is a `FieldElement`. Its `proof_of_quota` is a `ProofOfQuota`, which ends in a `Groth16Proof`.
- [Proof Serialization](../proof-of-quota.md#proof-serialization) of Proof of Quota: the `key_nullifier` is a `FieldElement`.
- The length of a `Locator` is a `UINT16`, in place of `2Byte`.

## 4. Full note set trees

[Mantle](../bedrock-mantle.md#ledger): a block is invalid if, outside its transactions, it appends a commitment to a full commitment MMR or inserts a nullifier into a full nullifier IMT. A transaction that does so already fails check 2 of [Validation](../bedrock-mantle.md#validation).

## 5. Step 1 of Block Execution

Step 1 of [Block Execution](../bedrock-block-construction.md#block-execution) runs only at the first block of an epoch. The condition covered only its second half before. Step 1 now lists its two actions under the condition:

1. the reward distribution, which pays the Blend rewards and removes the withdrawn declarations;
2. the epoch PoW reward, and the update of the storage price and its usage EMA.

## 6. Blend reward after an epoch with no block

- [Block Rewards](../block-rewards.md#deterministic-implementation): the first block of an epoch pays the Blend reward of the epoch before the epoch of its parent. When the parent is in the previous epoch, this is the epoch before the previous one, as before.
- The [Service Reward Distribution Protocol](../bedrock-service-reward-distribution.md) distributes the rewards of epoch $`N`$ in the block that follows the last block of epoch $`N+1`$, in place of the first block of epoch $`N+2`$. [Rewarding Distribution Logic](../blend-protocol.md#rewarding-distribution-logic), [SDP Epoch Finalization](../bedrock-service-declaration-protocol.md#sdp-epoch-finalization) and the Introduction and Overview of Block Rewards name the same block.
- Step 4 of [Reward Calculation](../blend-protocol.md#reward-calculation) takes $`I`$ from [Service Reward Calculation](../bedrock-service-reward-distribution.md#service-reward-calculation), in place of naming a block.
- When epoch $`N+1`$ holds no block, no block pays the reward of epoch $`N`$. Its share moves into `blend_rewards_closed` at the next first block of an epoch, and returns to `rewards_reserve` at the one after, where no reward is calculated.
- The summaries in [Overview Cryptoeconomics](../overview-cryptoeconomics.md) and the Overview diagram of the Service Reward Distribution Protocol show every epoch holding a block, and are unchanged. The timing tables of [Message Timing](../bedrock-service-declaration-protocol.md#message-timing) state that they assume it, and link to the paying rule.

## 7. Blend providers and clocks

[Blend Protocol](../blend-protocol.md):

- At the first block of epoch $`e+1`$, the ledger takes $`\mathcal N = \text{SDP}(e)`$ from the [Active Set](../bedrock-service-declaration-protocol.md#active-set) of epoch $`e`$. It keeps $`\mathcal N`$ until the last block of epoch $`e+1`$. The checks of an [Active Message](../blend-protocol.md#active-message) read $`\mathcal N`$ and the values derived from it.
- The clock difference $`T_C`$ between nodes is below one round of every era ([Transition Period](../blend-protocol.md#transition-period)).

## 8. Chain data across eras

[Bedrock Eras](../bedrock-eras.md#era-of-chain-data):

- A transaction is parsed under the era whose fork digest it carries, except for `MAX_OPERATION_DATA_SIZE`. The list of eras and the paragraph of exceptions now say so, as the paragraph after them already did.
- During the [Era Transition Period](../bedrock-eras.md#era-transition-period), a node counts the delay of a Blend message of the previous era in rounds of that era.

## 9. Minimum emission rate

[Deterministic Implementation](../block-rewards.md#deterministic-implementation):

- The integer rule adds `MIN_EMISSION_OFFSET`, $`D_{0,target} \cdot I_{min} / \alpha_d`$, inside the clamp of `a_numerator`. Its reference value is 0, so the reference rewards do not change.
- `STAKE_TARGET`, `A_SCALE`, `FEE_AVG_NUMERATOR` and `MIN_EMISSION_OFFSET` are each computed from the exact $`D_{0,target}`$ and rounded down once.

```diff
 FEE_AVG_NUMERATOR: int128 = 10_512       # alpha_a / (I_max * D_1_target * Delta_t * T), over A_SCALE
+MIN_EMISSION_OFFSET: int128 = 0          # I_min / I_max, over A_SCALE
 # ...
-    a_numerator: int128 = min(max(STAKE_TARGET - stake + FEE_AVG_NUMERATOR * sum_fees, 0), A_SCALE)
+    a_numerator: int128 = min(
+        max(STAKE_TARGET - stake + MIN_EMISSION_OFFSET + FEE_AVG_NUMERATOR * sum_fees, 0),
+        A_SCALE)
```

## 10. Reward floor and spent tickets

[Proof of Work](../proof-of-work.md):

- `REWARD_TARGET_FLOOR` is computed from the smoothing parameters, $`\max(1, \lceil F/(P-F) \rceil)`$, in place of the constant 9. It is 9 at the reference smoothing.
- `EMA_SMOOTHING_PRECISION` is at least 2, and the record rule of [Bedrock Eras](../bedrock-eras.md#era-parameters) on the fields of `cryptarchia` names it.
- `pow_nullifiers` maps each spent ticket to the slot of its claim's referenced block, which the retention rule reads. Execution records that slot.

```diff
-pow_nullifiers: set[zkhash]      # Spent solutions, retained for the acceptance window
+pow_nullifiers: dict[zkhash, SlotNumber]  # Spent solutions, each with the slot of its claim's referenced block
```

## 11. Genesis block

[Bedrock Genesis Block](../bedrock-genesis-block.md):

- The two Genesis inscriptions carry no mini-block.
- Every byte of a placeholder proof is zero.
- `pooled_fees_window` starts with $`T`$ zeros, $`T`$ being the look-back window of the era of Genesis.
- Each example declaration sets `amount` to `min_stake.threshold` of the era of the Genesis slot, in place of 1000, which the reference minimum stake refuses.
- Both examples set `POW_REWARD_POOL = 50_000_000_000_000_000`, the five thousandths of $`S_{cap}`$ that the document specifies. The example inscription is recomputed.

## 12. Minimum stake

[Minimum Stake](../bedrock-service-declaration-protocol.md#minimum-stake): the reference value of `threshold` is $`10^{14}`$ LEPTA, which is 100,000 LOGOS, and the text marks it as subject to change. It is the 0.001% of the supply at launch that the [analysis](../analysis-static-minimum-stake-estimation-for-service-declaration-protocol.md) gives, with that supply at $`S_{cap}`$.

The [analysis](../analysis-static-minimum-stake-estimation-for-service-declaration-protocol.md#minimum-stake-in-fiat-terms-textstaketextfiat) works its example at a maximum supply of $`S_{cap}`$, 10 billion LOGOS, in place of 100,000,000. Its minimum stake is then 100,000 LOGOS, still valued at 0.001% of the FDV. The example supplies of its Generic Model scale to match.

## 13. Message size and block tips

- [Cryptarchia Bootstrapping and Synchronization](../cryptarchia-bootstr-sync.md#message-encoding): a `Message` is at most 16 MiB, $`2^{24}`$ bytes. The rule of Bedrock Eras on the largest block links to it in place of repeating the size.
- [Overview Cryptoeconomics](../overview-cryptoeconomics.md): `get_execution_market_tips(b)` is the sum of the `tx_priority_tip` that step 3 of [Validation](../bedrock-mantle.md#validation) derives for each Mantle Transaction of `b`.

## Chores

- [Block Rewards](../block-rewards.md): the average pooled reward, the window state and the comment of `block_reward` count `0` for the blocks before the window last started over, as the update of the window already does.
- [Mantle](../bedrock-mantle.md#opcodes): the opcode table, the gas table and the test vectors do not give the two ZK channel gas values that [Gas Determination](../bedrock-mantle.md#gas-determination) leaves to their measurement.
- [Blend Protocol](../blend-protocol.md): $`\eta`$ is defined once, in [Notation](../blend-protocol.md#notation). [Global Parameters](../blend-protocol.md#global-parameters) links to it, and [Transition Period](../blend-protocol.md#transition-period) no longer calls it the absorption of one hop.
- [Mantle Transaction Encoding](../bedrock-mantle-encoding.md): the variant of an `OpProof` is the one that the section of its Operation specifies, in place of the undefined `ProofFor`.
- [Bedrock Eras](../bedrock-eras.md) and [Block Rewards](../block-rewards.md): the constants derived from `block_rewards` fit an unsigned 64-bit integer, and the `int128` comment of `block_reward` points to that record rule.

# Implementation

- [ ] Refuse an era record whose $`F_1`$ is not below $`r_1`$ ([Details 2](#2-rules-of-a-record-and-a-schedule)). Test it at the reference values: a `target_transactions_per_block` of 130 or 169 passes, and 170 and 171 are refused
- [ ] Refuse an era record whose `min_emission_rate` is not below `max_emission_rate`, whose $`T_H \cdot \Delta_n`$ is not below $`2^{64}`$ seconds ([Details 2](#2-rules-of-a-record-and-a-schedule)), or whose `ema_smoothing_precision` is below 2 ([Details 10](#10-reward-floor-and-spent-tickets))
- [ ] Reject a `key_nullifier` not less than $`p`$ on every decoding path ([Details 3](#3-proof-decoding))
- [ ] No implementation required for the other changes: the node at master `1c138b09c` computes what each of them states, and refuses every record and schedule that their rules refuse. It is stricter on the start time of an era, since its date type ends at the year 9999. It already refuses a `minimum_network_size` below 2. The bound on $`T_C`$ constrains the clocks of nodes and has no code. The node's Genesis builder writes the placeholder proofs as zeros, and no check requires them to be zero. Its two first-era records set `threshold` to 1 LEPTA and to $`10^{9}`$ LEPTA, as deployment values
- [ ] Verify the implementation matches this specification

# Affected Specifications

| Specification | Status | Note |
| --- | --- | --- |
| [Bedrock Eras](../bedrock-eras.md) | Modified | Revision 1.8.0 |
| [Mantle](../bedrock-mantle.md) | Modified | Revision 2.2.0 |
| [Mantle Transaction Encoding](../bedrock-mantle-encoding.md) | Modified | Revision 2.3.0 |
| [Proof of Quota](../proof-of-quota.md) | Modified | Revision 1.6.0 |
| [Block Construction, Validation and Execution](../bedrock-block-construction.md) | Modified | Revision 1.11.0 |
| [Blend Protocol](../blend-protocol.md) | Modified | Revision 1.14.0 |
| [Block Rewards](../block-rewards.md) | Modified | Revision 1.6.0 |
| [Service Reward Distribution Protocol](../bedrock-service-reward-distribution.md) | Modified | Revision 1.7.0 |
| [Service Declaration Protocol](../bedrock-service-declaration-protocol.md) | Modified | Revision 1.13.0 |
| [Proof of Work](../proof-of-work.md) | Modified | Revision 1.6.0 |
| [Bedrock Genesis Block](../bedrock-genesis-block.md) | Modified | Revision 1.7.0 |
| [Cryptarchia Bootstrapping and Synchronization](../cryptarchia-bootstr-sync.md) | Modified | Revision 1.4.2 |
| [Overview Cryptoeconomics](../overview-cryptoeconomics.md) | Modified | Revision 1.5.2 |
| [Static Minimum Stake Estimation](../analysis-static-minimum-stake-estimation-for-service-declaration-protocol.md) | Modified | Revision 1.0.4 |
