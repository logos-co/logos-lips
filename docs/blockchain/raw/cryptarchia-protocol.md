# CRYPTARCHIA-PROTOCOL

| Field | Value |
| --- | --- |
| Name | Cryptarchia Protocol |
| Slug | 92 |
| Status | raw |
| Category | Standards Track |
| Editor | David Rusu <david@logos.co> |
| Contributors | Álvaro Castro-Castilla <alvaro@logos.co>, Giacomo Pasini <giacomo@logos.co>, Thomas Lavaur <thomas@logos.co>, Mehmet <mehmet@logos.co>, Marcin Pawlowski <marcin@logos.co>, Daniel Sanchez Quiros <daniel@logos.co>, Youngjoon Lee <youngjoon@logos.co>, Filip Dimitrijevic <filip@logos.co> |

<!-- timeline:start -->

## Timeline

- **2026-05-27** — [`b7602ed`](https://github.com/logos-co/logos-lips/blob/b7602ed8a225d41ca0bfaaa432524dc84d2ded7e/docs/blockchain/raw/cryptarchia-v1-protocol.md) — chore: move blockchain specs from notion to github
- **2026-05-18** — [`58b5698`](https://github.com/logos-co/logos-lips/blob/58b56988429f4d69a9e10a9fc118725e229e37c5/docs/blockchain/raw/cryptarchia-v1-protocol.md) — chore(blockchain): migrate contributor emails to @logos.co (#338)
- **2026-01-19** — [`f24e567`](https://github.com/logos-co/logos-lips/blob/f24e567d0b1e10c178bfa0c133495fe83b969b76/docs/blockchain/raw/cryptarchia-v1-protocol.md) — Chore/updates mdbook (#262)
- **2026-01-16** — [`89f2ea8`](https://github.com/logos-co/logos-lips/blob/89f2ea89fc1d69ab238b63c7e6fb9e4203fd8529/docs/blockchain/raw/cryptarchia-v1-protocol.md) — Chore/mdbook updates (#258)

<!-- timeline:end -->

# Revision History

| **Version** | **Changes** | **Date** |
| --- | --- | --- |
| 1.0.0 | Initial revision. | 2026-01-20 |
| 1.0.1 | Replaced Logos Blockchain name with Logos Blockchain | 2026-04-17 |
| 1.0.2 | Added details for block root computation | 2026-05-26 |
| 1.1.0 | Precise and make clearer that the max block size is the max body size, and fix the verification of the number of transaction per block to be <= 1024 | 2026-07-27 |
| 1.1.1 | Corrected `MAX_BLOCK_SIZE` to 2 MiB, to match the implementation. | 2026-08-05 |
| 1.2.0 | Added [uncle references](#uncle-references): a block carries the signed headers of the fork blocks it references, every carried entry must be valid for the block itself to be valid, and the [Total Stake Inference](#total-stake-inference) counts their slots. Replaced `block_root` with `body_root`, which commits to those headers as well as to the transactions. | 2026-08-06 |
| 1.2.1 | Defined `EpochNumber`, the type of an epoch number, as a 32-bit unsigned integer encoded little-endian wherever it is serialized or hashed. | 2026-08-25 |
| 1.2.2 | Precise, in [Chain Maintenance](#chain-maintenance), that the execution layer validates the block by applying its transactions in the order they appear starting from the parent block's execution state. | 2026-08-25 |
| 1.2.3 | Update the test vectors to reflect the parent added in the `CHANNEL_CONFIG` payload | 2026-08-27 |
| 1.2.4 | Reordered the `ProofOfLeadership` fields to the wire order defined by the [Canonical Encoding](bedrock-v1.1-block-construction.md#canonical-encoding), and noted that the [Block ID](#block-id) preimage absorbs the same fields in a different order by design. The `Header` layout and the `block_id` preimage are otherwise unchanged. | 2026-08-28 |
| 1.2.5 | Required the slot of a referenced [uncle](#uncle-references) to exceed the slot of its parent. | 2026-10-06 |
| 1.3.0 | Versioning and upgrade activation moved to eras, with uncles, epoch boundaries, the observation period, fork choice and the latest immutable block following the era that governs them ([Bedrock Eras](bedrock-eras.md)). | 2026-11-05 |
| 1.4.0 | Follow the private ledger of Mantle: the eligible leader notes commitment is the eligible root over the note sets of the ledger, and a Proof of Leadership verifies against the latest eligible root. The `leader_voucher` header field is replaced with the `reward_commitment` and the `reward_value` of the note paying the leader reward. The Proof of Leadership is bound to the block by its block ID: the `leader_key` header field and the block signatures are removed, and an uncle entry is a header. The block ID leaves out the proof of leadership, which is not unique. The eligible root of the epoch state is named `eligible_aged`. Rule 4 is checked before rule 10 and the validation of the transactions on every path, and a failure of rule 2 or rule 3 found before it is a bad copy | 2026-11-06 |
| 1.5.0 | Removed the `bedrock_version` header field and moved `slot` to the first header field ([Bedrock Eras](bedrock-eras.md)): the header is 296 bytes and a signed header 360. | 2026-11-18 |
| 1.5.1 | Without the `bedrock_version` header field, the leader key and the block signatures, the header and an uncle entry are 272 bytes, rule 3 is checked before rule 9 and the validation of the transactions on every path, and a failure of rule 1 or rule 2 found before it is a bad copy. The document is published as `cryptarchia-protocol.md`. Links to Mantle point to `bedrock-mantle.md`, links to Block Construction to `bedrock-block-construction.md`, links to Bootstrapping and Synchronization to `cryptarchia-bootstr-sync.md` and links to Mantle Transaction Encoding to `bedrock-mantle-encoding.md` | 2026-11-25 |
| 1.5.2 | The transaction Merkle root, body root and block ID test vectors cover the ZK channel Operations and follow the encoding of `ChannelInscribe` and `SDPDeclare` | 2026-11-25 |
| 1.5.3 | The epoch nonce is the Poseidon2 hash of the four field elements `EPOCH_NONCE_V1`, the parent nonce, the entropy contribution and the slot. `merkle_root` hashes each node as BLAKE2b-256 of its two children with no tag, pads the leaves with all-zero leaves, and gives an empty list the root of 32 zero bytes | 2026-12-03 |
| 1.5.4 | Rule 1 of [Block Header Validation](#block-header-validation) measures the transactions of a block as the sum of the lengths of their `SignedMantleTx` encodings, and `MAX_BLOCK_SIZE` bounds the transactions of the block body | 2026-12-01 |
| 1.5.5 | The nonce of the Genesis block is $`\eta_\text{GENESIS}`$, the `epoch_nonce` of the Genesis Parameters, from which the first block after Genesis derives its nonce, and `epoch_nonce_at_slot` is the nonce of the last block before a slot, the Genesis block included | 2026-12-01 |
| 1.5.6 | [Chain Maintenance](#chain-maintenance) passes to the fork choice rule the density check slot window $`s_\text{gen}`$ of [Notation](#notation), the window over which the [Bootstrap Fork Choice Rule](fork-choice.md#bootstrap-fork-choice-rule) measures density | 2026-12-01 |
| 1.6.0 | Added the `schedule_fingerprint` header field after `slot` ([Readiness](bedrock-eras.md#readiness)), which no rule of [Block Header Validation](#block-header-validation) reads: the header and an uncle entry are 274 bytes, and the [Block ID](#block-id) absorbs the field after `slot`. Listed what the field reveals of a leader among the limitations, and recomputed the test vectors that hash a header. | 2026-12-15 |
| 1.7.0 | Allowed a block to reference any fork block as an [uncle](#uncle-references), by its block ID and slot, raised $`W`$ to 240, and made the fork choice consider only chains whose recent blocks reference valid uncles. | 2026-12-17 |
| 1.8.0 | Counted finality in slots: [Commit](#commit) uses the finality window `K` and the finality floor `φ` of occupied slots in place of the depth `k`. `K` and `φ` are fields of the parameter record of each era. Commit counts an uncle entry only if it is valid at the node. After a start under the Online rule, Commit waits until Initial Block Download completes or is skipped. | 2026-12-17 |
| 1.9.0 | Set the finality window `K` to 36,000 slots, sized for one disturbance at a time under the bound of [Finality Window](#finality-window). Derived the finality floor `φ` from every slot the stake wins, and made [uncle selection](#uncle-selection) a rule for proposers. | 2026-12-17 |
| 1.10.0 | The phases of the [Epoch Schedule](#epoch-schedule) are multiples of `K`, at the reference (3, 0, 3): an epoch of 216,000 slots with an empty Buffer phase. The phases before the lottery constants finalization must hold a block of an honest leader with the snapshot final before it, and the last phase must last at least `2K − 1` slots. | 2026-12-17 |

# Introduction

Cryptarchia is the consensus protocol of the Logos Blockchain’s Bedrock layer. This document specifies how Bedrock comes to agreement to a single history of blocks.

The values that Cryptarchia optimizes for are **resilience and privacy**. These come at the cost of block times and finality. These values have significant implications on user experience and we should understand them well.

## Resilience

In consensus, we are presented with a choice of prioritizing either safety or liveness in the presence of catastrophic failure (this is a re-formalization of the CAP theorem). Choosing safety means the chain never forks, instead the chain halts until the network heals. On the other hand, choosing liveness (a la Bitcoin/Ethereum) means that block production continues, finality is delayed on a side of a partition that makes too few blocks, and each side that makes enough blocks makes its own chain final, leading to confusion around which blocks are on the honest chain.

On the surface both options seem to provide similar guarantees. If finality is delayed indefinitely, is this not equivalent to a halted chain? The differences come down to how safety or liveness is implemented.

### Prioritizing Safety

Chains that provide a safety guarantee do so using quorum-based consensus. This requires a known set of participants (i.e. a permissioned network) and extensive communication between them to reach agreement. This restricts the number of participants in the network. Furthermore, quorum based consensus can only tolerate up to 1/3rd of the participants becoming faulty.

A small participant set and low threshold for faults generally pushes these networks to put large barriers to entry, either through large staking requirements or politics.

### Prioritizing Liveness

Chains that prioritize liveness generally do so by relying on fork choice rules such as the longest chain rule from Nakamoto consensus. These protocols allow each participant to make a local choice about which fork to follow, and therefore do not require quorums and thus can be permissionless.

Additionally, due to a lack of quorums, these protocols can be quite message efficient. Thus, participation does not need to be artificially reduced to remain within bandwidth restrictions.

These protocols tolerate up to 1/2 of participants becoming faulty when blocks are delivered at once, and less under delay. This document sizes immutability against the share stated in [Constants](#constants). The large number of participants provides for much higher resilience to corruption.

## Privacy

The motivation behind the design of Cryptarchia can be boiled down to this statement:

  *A block proposer should not feel the need to self-censor when proposing a block.*

Working to give leaders confidence in this statement has had ripple effects throughout the protocol, including that:

- **The block proposals should not be linkable to a leader**. An adversary should not be able to connect together the block proposals of a leader in order to build a profile. In particular, one should not be able to infer a proposer's stake from their past on-chain activity.
- **Cryptarchia must not reveal the stake of the leader** - that is, it must be a Private Proof of Stake (PPoS) protocol. If the activity of the leader reveals their stake values (e.g. through weighted voting), then this value can be used to reduce the anonymity set for the leader by bucketing the leader as high/low stake and can open him up to targeting.
- **Leaders should be protected against network triangulation attacks**. This is outside of the scope of this document, but it suffices to say that in-protocol cryptographic privacy is not sufficient to guarantee a leader's privacy. This topic is dealt with directly in [Blend Protocol](blend-protocol.md).

## Limitations of Cryptarchia V1

Despite our best efforts, we cannot provide perfect privacy and censorship resistance to all parties. In particular:

- We are unable to protect leaders from leaking information about themselves based on the contents of blocks they propose. The tagging attack is an example of this, where an adversary may distribute a transaction to only a small subset of the network. If the block proposal includes this transaction, the adversary learns that the leader was one of those nodes in that subset.
- A block reveals the era schedule its leader runs, up to the next era, through the `schedule_fingerprint` of its header ([Readiness](bedrock-eras.md#readiness)). While a release that schedules a new era rolls out, this places the leader among the nodes that have installed that release or a later one, or among those that have not, both smaller sets than all leaders. A node whose next era no other node schedules makes its blocks linkable, and their frequency reveals its stake. The share of the blocks that carry a fingerprint steps when a node starts reporting it, so an observer that knows when that happened, such as from a restart seen at the peer-to-peer layer, can estimate the node's stake from the step, a small stake too when no other node switches near it. A node that switches at the next epoch boundary, as [Readiness](bedrock-eras.md#readiness) recommends, shares the step with every node whose schedule changed in the same epoch.
- The leader is a single point of failure (SPOF). Despite all the efforts we go through to protect the leader, the network can be easily censored by the leader. The leader may choose to exclude certain types of transactions from blocks, leading to a worse UX for targeted parties.

As far as we can tell, these limitations are not insurmountable and we have sketches towards solutions that we will develop in following iterations of the protocol.

# Overview

Cryptarchia is a probabilistic consensus protocol with properties similar to Bitcoin’s Nakamoto Consensus.

At a high level, Cryptarchia divides time into slots and at each slot, a leadership lottery is run. To participate in the lottery, a node must have held stake in the chain in the form of a note for a minimum time period. Given a sufficiently aged note, you can check if it has won a slot lottery by cryptographically flipping a weighted coin. The weight of the coin is proportional to the value of your note, thus higher valued notes lead to increased chances of winning. To ensure privacy and avoid revealing the note value, this lottery result is proven within a ZK proof system.

Our design starts from the solid foundation provided by Ouroboros Crypsinous: Privacy-Preserving Proof-of-Stake [eprint.iacr.org](https://eprint.iacr.org/2018/1132.pdf)  and builds upon it, incorporating the latest research at the intersection of cryptography, consensus and network engineering.

# Protocol

## Constants

| Symbol | Name | Description | Value |
| --- | --- | --- | --- |
| $`f`$ | slot activation coefficient | The target rate of occupied slots. Not all slots contain blocks, many are empty.   (see [ANALYSIS-BLOCK-TIMES-BLEND-NETWORK](analysis-block-times-blend-network.md) for analysis leading to the choice of value) | 1/30 |
| $`k`$ | security parameter | A number of blocks from which other constants are derived, each at its definition. | 2160 blocks |
| $`K`$ | finality window | The number of slots a block must lie behind the tip of the local chain before [Commit](#commit) can make it immutable. Each era sets it in its parameter record ([Era Parameters](bedrock-eras.md#era-parameters)). It also sets the [Epoch Schedule](#epoch-schedule). It must meet the conditions of [Finality Window](#finality-window). | 36,000 slots (10 hours) |
| $`\phi`$ | finality floor | The number of occupied slots that must follow a block before [Commit](#commit) can make it immutable, derived in [Finality Floor](#finality-floor). Each era sets it in its parameter record ([Era Parameters](bedrock-eras.md#era-parameters)). A floor above what the chain holds in $`K`$ slots delays finality. | 1,001 occupied slots |
| *none* | slot length | The duration of a single slot. | 1 second |
| MAX_BLOCK_SIZE | max block size | The maximum size of the transactions of the block body, measured as in rule 1 of [Block Header Validation](#block-header-validation) | 2 MiB (2,097,152 bytes) |
| MAX_BLOCK_TXS | max block transactions | The maximum number of transactions in a block | 1024 |
| $`W`$ | uncle reference window | The width of the [uncle](#uncle-references) reference window, in expected block intervals of $`f^{-1}`$ slots each. Its bounds are in [Era Parameters](bedrock-eras.md#era-parameters). | 240 |
| MAX_UNCLES | max uncle references | The maximum number of [uncles](#uncle-references) a block may reference. | 4 |

## Notation

| Symbol | Name | Description | Value |
| --- | --- | --- | --- |
| $`s_\text{gen}`$ | density check slot window | The density check slot window of the [Bootstrap Fork Choice Rule](fork-choice.md#bootstrap-fork-choice-rule), defined in [Definitions](fork-choice.md#definitions). | [Definitions](fork-choice.md#definitions) |
| $`T`$ | the block tree | This is the block tree observed by a node. |  |
| $`F_T`$ | tips of block tree $`T`$ | The set of concurrent forks of some block tree $`T`$. | $`F_T=\{b\in T:\forall c \in T\space \textbf{parent}(c) \neq b \}`$ |
| $`C_T`$ | adoptable tips of block tree $`T`$ | The blocks of $`T`$ whose chain is [adoptable](#adoptable-chains) and that have no child whose chain is. | $`C_T=\{b\in T:\textbf{adoptable}(b) \land \forall c \in T\space (\textbf{parent}(c) = b \Rightarrow \lnot \textbf{adoptable}(c)) \}`$ |
| $`c_{loc}`$ | tip of local chain | The chain that a node considers to be the honest chain. | $`c_{loc} \in C_{T}`$ |
| $`B_\text{imm}`$ | the latest immutable block | The latest block considered immutable, moved by [Commit](#commit). | $`B_\text{imm} \in \textbf{ancestors}(c_{loc})`$ |
| $`\textbf{ancestors}(b)`$ | ancestors of $`b`$ | The block $`b`$ and every block of $`T`$ that $`b`$ descends from, down to the first block of $`T`$: the genesis block, or the checkpoint block of a node that started [from a checkpoint](cryptarchia-bootstr-sync.md#bootstrapping-from-checkpoint). |  |
| $`\textbf{common\_ancestor}(a, b)`$ | common ancestor | The block with the highest slot in both $`\textbf{ancestors}(a)`$ and $`\textbf{ancestors}(b)`$. |  |
| $`\textbf{w}(B)`$ | widest uncle window | The largest $`\lfloor W\cdot f^{-1} \rfloor`$ among the era of $`sl_B`$ and the eras after it in the [Era Schedule](bedrock-eras.md#era-schedule), each with its own $`W`$ and $`f`$. |  |
| $`sl`$ | slot number | Index of slot. $`sl=0`$ denotes the genesis slot. | $`sl=0,1,2,3,\dots`$ |
| $`ep`$ | epoch number | Index of epoch. $`ep=0`$ denotes the genesis epoch. | $`ep=0,1,2,3,\dots`$ |

## Latest Immutable Block

The latest immutable block $`B_\text{imm}`$ is the most recent block considered permanently finalized. The blocks deeper than $`B_\text{imm}`$ in the local chain $`c_{loc}`$ are never to be reorganized. A block is final at a node once it is $`B_\text{imm}`$ or an ancestor of it. $`B_\text{imm}`$ depends on the order in which a node received its blocks, so two nodes on the same chain can hold different $`B_\text{imm}`$.

[Commit](#commit) moves it along $`c_{loc}`$ while the [Online fork choice rule](fork-choice.md) is in use. It does not move while the [Bootstrap](fork-choice.md) rule is in use, so it may lie further behind the tip of $`c_{loc}`$ if the fork choice rule has been switched from Online to Bootstrap.

The details of fork choice rule transitions are defined in the bootstrap spec: [Cryptarchia Bootstrapping & Synchronization](cryptarchia-bootstr-sync.md)

## Slot

Time is divided up into slots of equal length, where one instance of the leadership lottery is held in each slot. A slot is said to be occupied if some validator has won the leadership lottery and proposed a block for that slot, otherwise the slot is said to be unoccupied.

## Epoch

Cryptarchia has a few global variables that are adjusted periodically in order for consensus to function. Namely, we need:

- Dynamic participation, thus the eligible notes must be refreshed regularly.
- An unpredictable source of randomness for the leadership lottery. This source of randomness is derived from in-protocol activity and thus must be selected carefully to avoid giving adversaries an advantage.
- Approximately constant block production rate achieved by dynamically adjusting the lottery difficulty based on observed participation levels.

The order in which these variables are calculated is important and is done w.r.t. the epoch schedule.

Epochs are numbered consecutively from `0`, the epoch the Genesis block belongs to. That number is an `EpochNumber`, a 32-bit unsigned integer, encoded little-endian over 4 bytes wherever it is serialized or hashed.

### Epoch Schedule

An epoch is divided into 3 phases. A phase lasts its entry of `epoch_config` ([Era Parameters](bedrock-eras.md#era-parameters)) times $`K`$ slots. The table gives the lengths at the reference `epoch_config` of $`(3, 0, 3)`$.

| Epoch Phase | Phase Length | Description |
| --- | --- | --- |
| Stake Distribution Snapshot | $`3K`$ slots | A snapshot of note commitments are taken at the beginning of the epoch. We wait for this value to finalize before entering the next phase. |
| Buffer phase | 0 slots | A further wait before the next phase. |
| Lottery Constants Finalization | $`3K`$ slots | At the start of this phase, the epoch nonce $`\eta`$ and the inferred total stake $`D`$ can be computed. We wait for the rest of this phase for these values to finalize. |

The Stake Distribution Snapshot and Buffer phases together must meet two conditions. Each must hold except with the chance $`\varepsilon`$, under the coalition and the states of [Finality Window](#finality-window):

- The chain on which these phases become final holds a block of an honest leader in them. Otherwise a coalition that predicts the epoch nonce can grind its notes.
- The snapshot is final at every honest node, by [Commit](#commit), before the slot of the last block of an honest leader in these phases. Otherwise a coalition can keep two branches with different snapshots and choose between their epoch nonces.

Both conditions hold once these phases last at least $`\ell`$ slots. $`\ell`$ is derived below over the states of [Finality Window](#finality-window). Each state gives the delay $`d`$ ($`\Delta`$ or $`T_M`$) and the shares $`s_h`$ and $`s_a`$ of $`D`$ held by the honest stake online and by the coalition. A slot has an honest leader with chance $`p_h = 1 - (1 - f)^{s_h}`$ and is won by the coalition with chance $`p_a = 1 - (1 - f)^{s_a}`$, independently of the other slots. The variables below are independent. Each use of $`\text{Geo}(r)`$ and of $`M`$ below is an independent copy. $`\text{Geo}(r)`$ takes the value $`j \ge 0`$ with chance $`(1 - r) r^j`$.

- $`N(m)`$ counts the slots with an honest leader among $`m`$ consecutive slots as $`h`$ of [Finality Window](#finality-window) counts them, starting at the first such slot. $`P(N(m) \le n) = P(\text{Bin}(m - nd, p_h) \le n)`$, and 1 if $`m - nd \le n`$.
- $`M`$ is the supremum over $`j \ge 0`$ of the sum of $`j`$ independent steps $`\text{Bin}(d + 1, p_a) + \text{Geo}(r) - 1`$, with $`r = p_a(1 - p_h) / (p_a(1 - p_h) + p_h)`$.
- $`M_\text{pre} = \text{Bin}(d, p_a) + \text{Geo}(r) + M`$ bounds the coalition's lead at the first slot $`s_0`$ of the epoch.
- $`M_\text{post} = \text{Bin}(2d + 1, p_a) + \text{Geo}(r) + M`$ bounds the coalition's lead at a later slot.

The two chances are:

- (i) that an honest node holds no immutable block of the epoch at slot $`s_0 + g`$. It is at most $`P(N(g - 2d) - M_\text{pre} \le \phi) + P(M_\text{pre} + M_\text{post} + 1 \ge N(y - d)) + P(M_\text{pre} \ge N(z - 2d))`$, for any whole numbers $`y`$ and $`z`$ with $`y + z = g - K + 1`$. The first term covers the floor $`\phi`$ of [Commit](#commit). The other two cover its window $`K`$: the node's chain holds no block in the first $`y`$ slots after $`s_0`$, or none in the last $`z`$ slots before $`s_0 + g`$.
- (ii) that the chain on which these phases become final holds no block of an honest leader in their last $`w`$ slots. It is at most $`P(M_\text{pre} + M_\text{post} + 1 + \text{Bin}(w, p_a) \ge N(w - d))`$.

$`\ell`$ is the least length for which, in each state, some $`g`$, $`y`$ and $`z`$ keep the bound on (i) at $`g`$ plus the bound on (ii) at $`w = \ell - g`$ at most $`\varepsilon`$. With $`K = 36000`$, $`\phi = 1001`$, $`f = 1/30`$ and $`T_M = 17`$, $`\ell`$ is at most 86,500 slots.

The Lottery Constants Finalization phase must last at least $`2K - 1`$ slots, or the argument that the [Bootstrap](fork-choice.md) rule keeps a joining node on the honest chain no longer holds (see [What 60 hours hold](https://github.com/logos-co/logos-lips/blob/master/docs/blockchain/raw/rfc/RFC-559-cryptarchia-shorten-the-epoch-to-60-hours.md#what-60-hours-hold) for the source of the argument).

The **epoch length** is the sum of the individual phases, which at the reference `epoch_config` is $`3K + 0 + 3K = 6K`$ slots. With $`K = 36000`$, an epoch lasts $`216000`$ slots.

The **observation period** `PERIOD` is the sum of the first two phases, which at the reference `epoch_config` is $`3K + 0 = 3K`$ slots.

### Epoch State

The epoch state holds the variables derived over the course of the epoch schedule. It is the 3-tuple $`(\mathit{eligible\_aged}, \eta, D)`$ described below.

| Symbol | Name | Description | Value |
| --- | --- | --- | --- |
| $`\mathit{eligible\_aged}`$ | Eligible Leader Notes Commitment | The eligible root, committing to the note sets of the notes eligible for leadership. | See [Eligible Leader Notes](#eligible-leader-notes) |
| $`\eta`$ | Epoch Nonce | Randomness used in the leadership lottery (selected once per epoch) | See [Epoch Nonce](#epoch-nonce) |
| $`D`$ | Inferred Total Stake (Lottery Difficulty) | Total stake inferred from watching the results of the lottery during the course of the epoch. $`D`$ is used as the stake relativization constant for the following epoch. | See [Total Stake Inference](#total-stake-inference) |

### Eligible Leader Notes

A note is eligible to participate in the leadership lottery if it has not been spent and was a member of a note set of the ledger at the beginning of the previous epoch, i.e. they are members of $`\mathit{eligible\_aged}`$. The eligible root is defined in [Eligible Sets](cryptarchia-proof-of-leadership.md#eligible-sets).

**Note Ageing**

If an adversary knows the epoch nonce $`\eta`$, they may grind a note that wins the lottery more frequently than should be statistically expected. Thus, it’s critical that notes participating in the lottery are sufficiently old to ensure that they have no predictive power over $`\eta`$.

### Epoch Nonce

The epoch nonce $`\eta`$ is evolved after each block.

Given block $`B = (parent,sl, \rho_\text{LEAD},\dots)`$ where

- $`parent`$ is the parent of block $`B`$
- $`sl`$ is the slot that $`B`$ is occupying.
- $`\rho_\text{LEAD}`$ is the epoch nonce entropy contribution from the block’s leadership proof

Then, $`\eta_B`$ is derived as

```python
eta_B = zkhash(FiniteField(b"EPOCH_NONCE_V1", byte_order="little", modulus= p),
               eta_parent, rho_LEAD, FiniteField(sl, byte_order="little", modulus= p))
```

where `zkhash` is Poseidon2 in hash mode, as specified in [Common Cryptographic Components](common-cryptographic-components.md#poseidon2-zk-friendly-hash-function), over these four field elements in this order: the domain separator `EPOCH_NONCE_V1`, the nonce $`\eta_{\mathrm{parent}}`$ of the parent, the entropy contribution $`\rho_\text{LEAD}`$ and the slot number $`sl`$ taken as the corresponding scalar in Poseidon’s scalar field.

The nonce of the Genesis block is $`\eta_\text{GENESIS}`$, the `epoch_nonce` field element the Genesis block carries in its [Genesis Parameters](bedrock-genesis-block.md#genesis-parameters), and the derivation above starts with the first block after Genesis, whose $`\eta_{\mathrm{parent}}`$ is $`\eta_\text{GENESIS}`$. The Genesis block has no parent, and its header is not processed ([Initializing Bedrock](bedrock-genesis-block.md#initializing-bedrock)), so its `entropy_contribution` of `0` is not hashed into any nonce.

The epoch nonce used in the next epoch is $`\eta_{B'}`$ where $`B'`$ is the last block, the Genesis block included, before the start of the “Lottery Constants Finalization” phase in the epoch schedule.

### Total Stake Inference

Given that stake is private in Cryptarchia, and that we want to maintain an approximately constant block rate, we must therefore adjust the difficulty of the slot lottery somehow based on the level of participation. The inference counts the number of **occupied slots** of the honest chain — the slots holding a canonical block or one of the [uncle](#uncle-references) blocks it references. Therefore, lottery wins lost to forks still contribute to the estimate, and each slot is counted once however many blocks fall in it. The details can be found in the following document:

[Total Stake Inference](cryptarchia-total-stake-inference.md)

### Epoch State Pseudocode

At the start of each epoch, each validator must derive the new epoch state variables. This is done through the following protocol:

$`\text{define } \textbf{compute\_epoch\_state}(ep, tip \in T)\to(\mathit{eligible\_aged}^{ep},\eta^{ep},D^{ep})`$ :

  $`\textbf{case}\space ep = 0:`$

> The genesis epoch state is hardcoded upon chain initialization.

&nbsp;&nbsp;&nbsp;&nbsp;$`\textbf{return}\space (\mathit{eligible\_aged}_\text{GENESIS}, \eta_\text{GENESIS}, D_\text{GENESIS})`$

  $`\textbf{otherwise}:`$

> The epoch state is derived w.r.t. observations in the previous epoch. Here we compute the slot at the start of the previous epoch, as defined in [Era Boundaries](bedrock-eras.md#era-boundaries) of Bedrock Eras. We will query observations relative to this slot.

&nbsp;&nbsp;&nbsp;&nbsp;$`sl_{ep-1} \coloneqq \textbf{first\_slot}(ep-1)`$

> Notes eligible for leadership lottery are those present in a note set of the ledger at the start of the previous epoch.

&nbsp;&nbsp;&nbsp;&nbsp;$`\mathit{eligible\_aged}^{ep} \coloneqq \textbf{eligible\_root\_at\_slot}(sl_{ep-1}, tip)`$

> $`\textbf{eligible\_root\_at\_slot}(sl, tip)`$ is the eligible root after the last block of the chain of $`tip`$ with a slot below $`sl`$, and the eligible root of the Genesis state for $`sl = 0`$.

> The epoch nonce for epoch $`ep`$ is the value of $`\eta`$ at the beginning of the lottery constants finalization phase in the epoch schedule

&nbsp;&nbsp;&nbsp;&nbsp;$`\eta^{ep} \coloneqq \textbf{epoch\_nonce\_at\_slot}(sl_{ep-1} + \text{PERIOD}, tip)`$

> $`\textbf{epoch\_nonce\_at\_slot}(sl, tip)`$ is the nonce $`\eta_B`$ of the last block $`B`$ of the chain of $`tip`$ with a slot below $`sl`$, the Genesis block included ([Epoch Nonce](#epoch-nonce)).

> Total active stake is inferred from the number of blocks produced in the previous epoch during the observation period. It is also derived from the previous estimate of total stake, thus we recurse here to retrieve the previous epochs estimate $`D^{ep-1}`$

&nbsp;&nbsp;&nbsp;&nbsp;$`(\_,\_,D^{ep-1}) \coloneqq \textbf{compute\_epoch\_state}(ep-1,tip)`$

> The number of distinct occupied slots during the first `PERIOD` slots of the previous epoch: a slot counts if it holds a block of the chain of $`tip`$ and/or is the slot of one or more entries ([Uncle References](#uncle-references)) of the blocks of that chain **that themselves lie in the window**, and each slot is counted at most once.

&nbsp;&nbsp;&nbsp;&nbsp;$`\textbf{in\_window}(sl) \coloneqq sl_{ep - 1} \le sl \lt sl_{ep-1}+\text{PERIOD}`$

&nbsp;&nbsp;&nbsp;&nbsp;$`\textbf{chain} \coloneqq \textbf{ancestors}(tip)`$

&nbsp;&nbsp;&nbsp;&nbsp;$`\textbf{uncle\_slots} \coloneqq \{\, u.\text{slot} : A \in \textbf{chain},\ \textbf{in\_window}(sl_A),\ u \in A.\text{uncles} \,\}`$

&nbsp;&nbsp;&nbsp;&nbsp;$`N_\text{BLOCKS}^{ep-1} \coloneqq \left|\ \{sl_B : B \in \textbf{chain},\ \textbf{in\_window}(sl_B)\}\ \cup\ \{sl \in \textbf{uncle\_slots} : \textbf{in\_window}(sl)\}\ \right|`$

&nbsp;&nbsp;&nbsp;&nbsp;$`D^{ep} \coloneqq \textbf{infer\_total\_active\_stake}(D^{ep-1}, N_\text{BLOCKS}^{ep-1})`$

&nbsp;&nbsp;&nbsp;&nbsp;$`\textbf{return}\space (\mathit{eligible\_aged}^{ep}, \eta^{ep}, D^{ep})`$

## Leadership Lottery

A lottery is run for every slot to decide who is eligible to propose a block. For each slot, we can have 0 or more winners. In fact, it’s desirable to have short slots and many empty slots to allow for the network to propagate blocks and to reduce the chances of two leaders winning the same slot which are guaranteed forks.

### Proof of Leadership

The specifications of how a leader can prove that they have won the lottery are specified in the following document:

[Proof of Leadership](cryptarchia-proof-of-leadership.md)

### Leader Rewards

As an incentive for producing blocks, leaders are rewarded with every block proposal. The reward is paid in the block itself, as specified in [Block Execution](bedrock-block-construction.md#block-execution).

## Block Chain

### Fork Choice Rule

We use two fork choice rules, one during bootstrapping and a second once a node completes bootstrapping.

During bootstrapping, we must be resilient to malicious peers feeding us false chains, this calls for a more expensive fork choice rule that can differentiate between malicious long-range attacks and honest chains.

After bootstrapping we switch to a fork choice rule that takes the longest chain among those that descend from $`B_\text{imm}`$, and commit to the most honest looking chain we found.

[Cryptarchia Fork Choice Rule](fork-choice.md)

### Block ID

Block ID is defined by the hash of the block header [Block Header](#block-header), where `hash` is Blake2b as specified in [Common Cryptographic Components](common-cryptographic-components.md). The header commits to the whole block body through $`body\_root`$ (see [Block Construction, Validation and Execution](bedrock-block-construction.md#header)), so the block ID transitively commits to the uncles the block references as well as to its transactions.

```python
def block_id(header: Header) -> hash
    return hash(
        b"BLOCK_ID_V1",
        header.parent_block,
        header.slot.to_bytes(8, byteorder='little'),
        header.schedule_fingerprint,
        header.body_root,
        # PoL fields
        header.proof_of_leadership.reward_commitment,
        header.proof_of_leadership.reward_value.to_bytes(8, byteorder='little'),
        header.proof_of_leadership.entropy_contribution,
    )
```

The proof of leadership is not part of the block ID. A Groth16 proof is not unique: anyone can re-randomize a valid proof into another valid proof of the same statement. Including it would give the same block as many IDs as there are proofs of it. Without it, two blocks with the same ID have the same content, the same reward commitment and value and the same entropy contribution, and differ at most in their proofs: the proof of leadership, which is valid for both since it is bound to that content ([Linking the Proof of Leadership to a Block](cryptarchia-proof-of-leadership.md#linking-the-proof-of-leadership-to-a-block)), and the Operation proofs of their transactions, which the transaction hashes do not cover and which can be re-randomized as well.

### Block Header

```python
class Header:                                # 274 bytes
    slot: int                                # 8 bytes
    schedule_fingerprint: bytes              # 2 bytes
    parent_block: hash                       # 32 bytes
    body_root: hash                          # 32 bytes
    proof_of_leadership: ProofOfLeadership   # 200 bytes

class ProofOfLeadership:                     # 200 bytes
    proof: Groth16Proof                      # 128 bytes
    entropy_contribution: zkhash             # 32 bytes
    reward_commitment: NoteCommitment        # 32 bytes
    reward_value: TokenValue                 # 8 bytes
```

The proof is bound to the header by its public input `msg`, the block ID of the header (see [Linking the Proof of Leadership to a Block](cryptarchia-proof-of-leadership.md#linking-the-proof-of-leadership-to-a-block)).

The field order above is the wire order defined in [Canonical Encoding](bedrock-block-construction.md#canonical-encoding). The [Block ID](#block-id) preimage above absorbs the `ProofOfLeadership` fields other than the proof in a different order; that is deliberate, since the preimage is a domain-separated enumeration of header fields rather than a re-serialization of the header.

`schedule_fingerprint` is the schedule fingerprint the proposer reports ([Readiness](bedrock-eras.md#readiness)). The [Block ID](#block-id) absorbs it right after `slot`, as the header carries it.

### Block

[Block Construction, Validation and Execution](bedrock-block-construction.md)

### Uncle References

A lottery win whose block is lost to a fork leaves no trace on the chain, so the [Total Stake Inference](#total-stake-inference) cannot count its slot. A block references such blocks as uncles, and the chain then holds their slots.

Each entry of the `uncles` field of a block $`A`$ names an **uncle** of $`A`$ by its block ID and slot ([Block](bedrock-block-construction.md#block)). Entries need not be unique.

Let $`X`$ be the block that an entry $`u`$ of $`A`$ names. The entry is **valid**, written $`\textbf{valid\_uncle}(u, A)`$, if and only if all of the following hold:

- $`X`$ is in the block tree: $`X \in T`$. Its **fork point** is $`G = \textbf{common\_ancestor}(X, A)`$.
- $`X`$ is not on the chain of $`A`$: $`X \neq G`$.
- The entry holds the slot of $`X`$, and that slot precedes the slot of $`A`$: $`u.\text{slot} = sl_X \lt sl_A`$.
- The fork point lies within the uncle reference window: $`sl_A - sl_G \le W\cdot f^{-1}`$.

A referenced uncle earns no reward.

#### Adoptable Chains

The chain of a block $`b`$ is **adoptable**, written $`\textbf{adoptable}(b)`$, if and only if both of the following hold:

- The chain contains $`B_\text{imm}`$.
- Every entry is valid in each block of the chain after $`\textbf{common\_ancestor}(b, c_{loc})`$, except a block that [Commit](#commit) would make immutable if a descendant of that block in $`T`$ were $`c_{loc}`$, whatever the fork choice rule.

A node downloads missing uncles as [Downloading Uncles](cryptarchia-bootstr-sync.md#downloading-uncles) defines.

#### Uncle Selection

When constructing a block $`B`$, the proposer selects its uncles from the following candidates:

```python
def uncle_candidates(B) -> Set[Block]:
    # Slots occupied on the chain B extends: its blocks and the uncles they reference.
    occupied = {A.slot for A in ancestors(parent(B))} | {u.slot for A in ancestors(parent(B)) for u in A.uncles}
    referenced = {u.block_id for A in ancestors(parent(B)) for u in A.uncles}

    return {X for X in T if
              valid_uncle(UncleReference(block_id(X), X.slot), B)
              and X.slot not in occupied
              and X.slot + T_M <= B.slot
              and all(broadcast(Y) or block_id(Y) in referenced for Y in branch(X, B))}
```

`branch(X, B)` is the blocks after the fork point of $`X`$ up to $`X`$, and `fork_point(X, B)` is its fork point. `T_M` is the message traversal time ([Global Parameters](blend-protocol.md#global-parameters)) in slots. `broadcast(Y)` holds once the node has received a proposal with the header of $`Y`$ on the broadcasting channel ([Broadcasting](blend-protocol.md#broadcasting-2)), or has sent one there.

The proposer then takes at most `MAX_UNCLES` of these candidates, oldest fork point first:

```python
def select_uncles(B) -> list[UncleReference]:   # at most MAX_UNCLES entries, in selection order
    ordered = sorted(uncle_candidates(B), key=lambda X: (fork_point(X, B).slot, X.slot, block_id(X)))
    selected, slots = [], set()
    for X in ordered:
        if len(selected) == MAX_UNCLES:
            break
        if X.slot in slots:              # at most one uncle per slot
            continue
        slots.add(X.slot)
        selected.append(UncleReference(block_id(X), X.slot))
    return selected
```

A proposer must set `uncles` to `select_uncles(B)`. [Block Header Validation](#block-header-validation) does not check this rule.

### Block Header Validation

Given block $`B=(header, uncles, transactions)`$ and the block tree $`T`$ where:

- $`header`$ is the header defined in [Header](bedrock-block-construction.md#header)
- $`uncles`$ is the list of entries that reference the uncles of the block, defined in [Block](bedrock-block-construction.md#block)
- $`transactions`$ is the sequence of transactions in the block

We say $`\textbf{valid\_header}(B)`$ returns True if all of the following constraints hold, otherwise it returns False.

1. $`\textbf{bytes}(transactions) \le \text{MAX\_BLOCK\_SIZE}`$
  Ensure the transactions of the block body do not exceed the maximum allowed size. Their size is $`\textbf{bytes}(transactions) = \sum_{tx \in transactions} \textbf{bytes}(tx)`$, where $`\textbf{bytes}(tx)`$ is the length in bytes of the `SignedMantleTx` encoding of $`tx`$ ([Mantle Transaction Encoding](bedrock-mantle-encoding.md#signed-mantle-tx)). The header and the uncle entries do not count towards this limit; the uncle entries are bounded by `MAX_UNCLES`.

2. $`\textbf{length}(transactions) \le \text{MAX\_BLOCK\_TXS}`$
  Ensure the number of transactions in the block does not exceed the limit.

3. $`\textbf{body\_root}(uncles, transactions) = header.\text{body\_root}`$
  Ensure the body root commits to both parts of the block body. It is computed as

  ```python
  def body_root(uncles: list[UncleReference], transactions: list[SignedMantleTx]) -> hash:
      return hash(
          b"BODY_ROOT_V1",
          serialize(uncles),  # 1-byte count, then the fixed 40-byte entries
          merkle_root(transactions),
      )
  ```

  where $`\textbf{merkle\_root}`$ is the root of the Merkle tree whose leaves are the transaction hashes ([Mantle Transaction Hash](bedrock-mantle.md#mantle-transaction-hash)) in the order of the block, padded to the next power of two with all-zero 32-byte leaves. A node of the tree is BLAKE2b-256(left || right), the hash of the concatenation of its two children with no tag, since every leaf is a tagged `mantle_txhash` ([Why `body_root` alone binds the reference list](bedrock-block-construction.md#why-body_root-alone-binds-the-reference-list)). A single leaf is its own root, and the root of an empty list is 32 zero bytes. $`\textbf{serialize}`$ is the list encoding of [Canonical Encoding](bedrock-block-construction.md#canonical-encoding): a 1-byte little-endian element count followed by that many entries, so an empty list encodes as a single zero byte. The serialized list is committed directly, with no inner hash: the element count and the fixed 40-byte entries keep the flat preimage unambiguous, and the single `BODY_ROOT_V1` tag versions the whole construction. The uncle entries are committed here and hence in the [Block ID](#block-id); a copy of a block that differs in any of those bytes fails this rule under the same block ID, and is a bad copy.

4. $`header.\text{slot} \gt \textbf{fetch\_header}(header.\text{parent\_block}).\text{slot}`$
  Ensure the block’s slot comes after the parent block’s slot.

5. $`\textbf{wallclock\_time}().\textbf{to\_slot}() \ge header\text{.slot}`$
  Ensure this block’s slot time has elapsed. Local time is used in this validation. See [Clocks](#clocks) for discussion around clock synchronization.

6. $`header.\text{parent} \in T`$
  Ensure we have already accepted the block’s parent into the block tree.

7. $`sl_{\textbf{common\_ancestor}(B, B_\text{imm})} + \textbf{w}(B_\text{imm}) \gt sl_{B_\text{imm}}`$
  Ensure the common ancestor of the block and the latest immutable block lies less than $`\textbf{w}(B_\text{imm})`$ slots before the latest immutable block.

8. Verify the leader’s right to propose this block:
  Given the slot lottery win proof $`\pi_\text{PoL}`$ of the header $`H`$, as defined in [Proof of Leadership](cryptarchia-proof-of-leadership.md), the proposal is valid if

  - $`\textbf{verify\_PoL}(T, parent, sl, \textbf{block\_id}(H), \pi_\text{PoL})=True`$
    The proof is bound to $`\textbf{block\_id}(H)`$, reduced modulo $`p`$ (see [Linking the Proof of Leadership to a Block](cryptarchia-proof-of-leadership.md#linking-the-proof-of-leadership-to-a-block)), so the leader who won the lottery is the one proposing this block. Its public signals `entropy_contribution`, `reward_commitment` and `reward_value` are those of $`H`$, so it verifies from the header alone.

The block ID commits neither to the proof of leadership of a block nor to its Operation proofs, and a copy of a block can differ in them or in its body. Rule 3 is therefore checked before the transactions are validated, on every path, synchronization included. A block failing rule 3, rule 8 or an Operation proof, or failing rule 1 or rule 2 before rule 3 has confirmed its body, is a bad copy: the node discards it without recording a verdict against its block ID. The block ID does commit to `reward_value` and, through $`body\_root`$, to the uncle entries and the transactions, so once rule 3 has confirmed its body, a block failing rule 1 or rule 2, carrying a transaction invalid for a reason other than its proofs, or whose `reward_value` differs from its computed leader reward is condemned ([Block Proposal Validation](bedrock-block-construction.md#block-proposal-validation)).

No rule reads the `schedule_fingerprint` of $`header`$ ([Readiness](bedrock-eras.md#readiness)). The [Block ID](#block-id) covers it, and so does the proof of leadership of rule 8, which is bound to the Block ID. A block is valid whatever value it carries.

### Chain Maintenance

We define the chain maintenance procedure $`\textbf{on\_block}(state,B)`$ that governs how the block tree $`T`$ is updated.

**Note:** It’s assumed that block contents have already been validated by the execution layer, by applying the transactions of the block in the order they appear starting from the parent block’s execution state with steps 1 and 2 of [Block Execution](bedrock-block-construction.md#block-execution) applied, as defined in [Block Proposal Validation](bedrock-block-construction.md#block-proposal-validation).

$`\text{define } \textbf{on\_block}(state, B)\to state'`$:

  $`(c_{loc}, B_\text{imm}, T) \coloneqq state`$

  **if** $`B \in T \lor \lnot \textbf{valid\_header}(B)`$:

> Either we’ve already seen $`B`$ or it’s invalid, in both cases we ignore this block

&nbsp;&nbsp;&nbsp;&nbsp;$`\textbf{return} \space state`$

  $`T' \coloneqq T \cup \{B\}`$

> The two fork choice rules are defined in [Cryptarchia Fork Choice Rule](fork-choice.md). Each rule runs on every block, including one that extends $`c_{loc}`$. $`C_{T'}`$ reads $`c_{loc}`$ from $`state`$.

  $`c \coloneqq \begin{cases} B &\text{if } \textbf{parent}(B) = c_{loc} \land B \in C_{T'}\\ c_{loc} &\text{otherwise} \end{cases}`$

  $`c_{loc}' \coloneqq \begin{cases} \textbf{bootstrap\_fork\_choice}(c, C_{T'}) &\text{if } \text{fork\_choice\_rule} = \text{BOOTSTRAP}\\ \textbf{online\_fork\_choice}(c, C_{T'}) &\text{if } \text{fork\_choice\_rule} = \text{ONLINE} \end{cases}`$

  $`\text{if } \text{fork\_choice\_rule} = \text{ONLINE}:`$

> Explicitly move $`B_\text{imm}`$ if the [Online Fork Choice Rule](fork-choice.md) is being used, unless [Initial Block Download](cryptarchia-bootstr-sync.md#initial-block-download) defers it.

&nbsp;&nbsp;&nbsp;&nbsp;$`(T', B_\text{imm}) \coloneqq \textbf{commit}(T', c_{loc}', B_\text{imm})`$

  $`\textbf{return} \space (c_{loc}', B_\text{imm}, T')`$

### Commit

We define the procedure that moves the latest immutable block $`B_\text{imm}`$ along $`c_{loc}`$. After startup, $`B_\text{imm}`$ moves only through this procedure, which runs in [Chain Maintenance](#chain-maintenance) and in [Switching to the Online Rule](cryptarchia-bootstr-sync.md#switching-to-the-online-rule). After a start under the Online rule, [Initial Block Download](cryptarchia-bootstr-sync.md#initial-block-download) states when it first runs. The count of occupied slots is $`\textbf{floor\_count}(c, s, p)`$. It is $`\textbf{density\_over\_slots}(c, s, p)`$, defined in [Functions](cryptarchia-total-stake-inference.md#functions) of the Total Stake Inference, with only the entries $`u`$ of each block $`A`$ for which $`\textbf{valid\_uncle}(u, A)`$ holds ([Uncle References](#uncle-references)).

$`\text{define } \textbf{commit}(T,c_{loc},B_\text{imm})\to (T', B_\text{imm}'):`$

  $`\textbf{assert } \text{fork\_choice\_rule} = \text{ONLINE}`$

> Advance $`B`$ along the chain of $`c_{loc}`$, one block at a time. The condition below reads the $`K`$ and $`\phi`$ of the era of the slot of $`B`$ ([Era Boundaries](bedrock-eras.md#era-boundaries)). Otherwise a smaller $`K`$ in a later era makes blocks of an earlier era immutable while the fork choice rule, which compares two chains under the era of the slot of their common ancestor ([Era of Chain Data](bedrock-eras.md#era-of-chain-data)), can still replace them.

  $`B \coloneqq B_\text{imm}`$

  $`\text{while } B \ne c_{loc}:`$

> $`C`$ is the child of $`B`$ on the chain of $`c_{loc}`$. The count covers the slots after $`C`$, up to and including the slot of $`c_{loc}`$.

&nbsp;&nbsp;&nbsp;&nbsp;$`C \coloneqq \textbf{child\_on\_chain}(B, c_{loc})`$

&nbsp;&nbsp;&nbsp;&nbsp;$`\text{if } sl_C + K_{\textbf{era}(sl_B)} \gt sl_{c_{loc}} \lor \textbf{floor\_count}(c_{loc}, sl_C + 1, sl_{c_{loc}} - sl_C) \lt \phi_{\textbf{era}(sl_B)}:`$

&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;$`\textbf{break}`$

&nbsp;&nbsp;&nbsp;&nbsp;$`B \coloneqq C`$

> Prune all forks that step 7 of [Block Header Validation](#block-header-validation) admits no further block on.

  $`T' \coloneqq \textbf{prune\_forks}(T, B)`$

  $`\textbf{return} \space (T', B)`$

#### Finality Window

$`K`$ meets two conditions.

- It meets the bounds stated for $`T_\text{offline}`$ in [Constants](cryptarchia-bootstr-sync.md#constants) and for $`s_{gen}`$ in [Definitions](fork-choice.md#definitions).
- A block is displaced with a chance of at most $`\varepsilon`$, in each state of the table below.

The value of $`K`$ in [Constants](#constants) is the least whole number of hours that meets them.

A block of slot $`s`$ is displaced if two honest nodes, each at slot $`s + K`$ or later, hold chains of which one holds the block and the other does not. Two honest nodes make conflicting blocks immutable only if a block is displaced. The chance is the bound of Theorem 2 of Gaži, Ren and Russell ("Practical Settlement Bounds for Longest-Chain Consensus", ePrint 2022/1571), evaluated on the slot lottery of [Leadership Lottery](#leadership-lottery) with the rules below.

The bound follows two quantities of Theorem 2 over the slots after $`s`$: the reach $`\rho`$ and the margin $`\mu`$. It takes the slots in steps:

- A phase is a step. It starts at a slot with an honest leader and ends after as many slots in a row without one as the delay of the state. In a phase, $`a`$ is the number of slots the coalition wins, $`a^+`$ the number of those after its first slot, and $`a_b`$ the number of those before its last slot with an honest leader. $`h`$ is the number of slots of the phase with an honest leader that each lie more than the delay of the state after the last slot counted. The first slot of the phase counts.
- A slot outside a phase is a step. Its $`a`$ is 1 if the coalition wins it and 0 otherwise. It adds $`a`$ to $`\rho`$ and to $`\mu`$.

Before the step that contains slot $`s`$, $`\rho`$ follows the stationary distribution of its updates. That step is taken whole and it is exposed. It updates $`\rho`$ as a later step of its kind does, and it sets $`\mu' = \rho'`$. Each later phase updates $`\rho`$ and $`\mu`$ as follows:

1. $`\rho' = \max(a^+, \rho + a - h)`$.
2. If $`\mu \lt -a_b`$, then $`\mu' = \mu + a - h`$.
3. If $`\mu \ge 0`$ and the phase has exactly one honest leader, then $`\mu' = \min(\rho', \max(\mu + a - 1, \min(a^+, \rho + a - 1)))`$.
4. Otherwise, $`\mu' = \rho'`$.

A later step is exposed if $`\mu + a \ge 0`$, with $`\mu`$ taken at the start of the step. The chance is that of an exposed step ending after slot $`s + K`$. The number of honest leaders of a slot is taken as Poisson, with mean $`-\ln(1 - f)`$ times the honest stake online as a share of $`D`$.

The bound is taken against a coalition that holds a share $`\alpha_\text{max}`$ of the total active stake, counted while all of the honest stake is online. The coalition leads the slots its stake wins, delays each honest block up to the delay of the state, and wins every tie. A block of slot $`s`$ that is $`d`$ slots late may be missing at the leaders of slots $`s + 1`$ to $`s + d`$.

| State | Honest blocks are at most this late | Honest stake online | The inferred total stake $`D`$ ([Epoch State](#epoch-state)) equals |
| --- | --- | --- | --- |
| No disturbance | $`\Delta`$ | all | the total active stake |
| Late blocks | $`T_M`$ ([Global Parameters](blend-protocol.md#global-parameters)) | all | the total active stake |
| Stake offline | $`\Delta`$ | nine tenths | the stake that is online |
| Coalition not inferred | $`\Delta`$ | all | the honest stake that is online |

The targets are $`\alpha_\text{max} = 3/10`$, $`\Delta = 10`$ slots and $`\varepsilon = 10^{-9}`$. The conditions take the [epoch nonce](#epoch-nonce) as unbiased. A coalition can bias it, and the conditions are not shown for a biased nonce.

The **stake limit** $`L`$ is the largest ratio of the total active stake to $`D`$, a multiple of $`1/1000`$, at which the bound above keeps the chance that a block is displaced at most $`\varepsilon`$, while honest blocks are at most $`\Delta`$ late and all of the honest stake is online. With $`K = 36000`$, $`L = 2.697`$. With honest blocks at most $`T_M`$ late in place of $`\Delta`$, the limit is 1.144.

A change of $`k`$, $`f`$, the slot length, $`T_M`$, the epoch nonce or one of these targets requires $`K`$ to be sized again, and $`\phi`$, $`L`$ and $`\ell`$ to be derived again. [What the finality window holds](https://github.com/logos-co/logos-lips/blob/master/docs/blockchain/raw/rfc/RFC-533-cryptarchia-shorten-the-finality-window-to-10-hours.md#what-the-finality-window-holds) gives the analysis behind the value.

#### Finality Floor

$`\phi`$ is the largest $`n`$ such that the chance of the chain holding fewer than $`n`$ occupied slots in $`K`$ slots is at most $`\varepsilon`$. The chance is taken while the stake that builds blocks equals the inferred total stake $`D`$ ([Epoch State](#epoch-state)), so each slot is won with chance $`f`$. The derivation counts every slot won as occupied, through a block of the chain or an [uncle](#uncle-references). It assumes that every honest proposer sets its uncles as [Uncle Selection](#uncle-selection) requires. The last $`T_M`$ slots ([Global Parameters](blend-protocol.md#global-parameters)) do not count, because their blocks may not have arrived. A round of $`T_M`$ is one slot long ([Time](blend-protocol.md#time)).

```python
from math import exp, lgamma, log

EPSILON = 1e-9      # ε of Finality Window, here the chance allowed that the chain misses the floor

def slots_short(n: int) -> float:
    slots = K - T_M
    return sum(
        exp(lgamma(slots + 1) - lgamma(i + 1) - lgamma(slots - i + 1)
            + i * log(f) + (slots - i) * log(1 - f))
        for i in range(n)
    )

def finality_floor() -> int:
    n = 0
    while slots_short(n + 1) <= EPSILON:
        n += 1
    return n
```

With $`K = 36000`$, $`f = 1/30`$ and $`T_M = 17`$, `finality_floor()` returns $`1001`$.

### Fork Pruning

We define the fork pruning procedure.

$`\text{define } \textbf{prune\_forks}(T, B)\to T':`$

  $`T' \coloneqq T`$

  $`\text{for each } B_\text{tip} \in F_T:`$

> If the fork of $`B_\text{tip}`$ diverged $`\textbf{w}(B)`$ or more slots before $`B`$, prune the fork.

&nbsp;&nbsp;&nbsp;&nbsp;$`B_{\text{div}} \coloneqq \textbf{common\_ancestor}(B_\text{tip}, B)`$

&nbsp;&nbsp;&nbsp;&nbsp;$`\text{if } sl_{B_\text{div}} + \textbf{w}(B) \le sl_B:`$

&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;$`T' \coloneqq \textbf{prune\_blocks}(B_\text{tip}, B_\text{div}, T')`$

  $`\textbf{return } T'`$

$`\text{define } \textbf{prune\_blocks}(B_\text{new}, B_\text{old}, T)\to T':`$

> Remove all blocks in the chain within range $`(B_\text{old}, B_\text{new}]`$ from $`T`$.

  $`(B, T') \coloneqq (B_\text{new}, T)`$

  $`\text{while } B \ne B_\text{old}:`$

&nbsp;&nbsp;&nbsp;&nbsp;$`T' \coloneqq T' \setminus \{B\}`$

&nbsp;&nbsp;&nbsp;&nbsp;$`B \coloneqq \textbf{parent}(B)`$

  $`\textbf{return } T'`$

### Versioning and Protocol Upgrades

Protocol versioning and upgrade activation are defined by eras ([Bedrock Eras](bedrock-eras.md)). Each block header carries its proposer's schedule fingerprint, which shows how much of the stake runs a release that schedules an era before the era begins ([Readiness](bedrock-eras.md#readiness)).

# Annexes

## Proof of Stake vs. Proof of Work

From a privacy and resiliency point of view, Proof of Work is highly attractive. The amount of hashing power of a node is private, they can provide a new public key for each block he mines ensuring that his blocks cannot be connected by this identity, and PoW is not susceptible to long range attacks as is PoS. Unfortunately, it is wasteful and demands that leaders have powerful machines. We want to ensure strong decentralization by having a low barrier to entry and we believe we can achieve a good enough level of security given by having participants have an economic stake in the protocol.

## Clocks

Cryptarchia depends on honest nodes having relatively in-sync clocks. We are currently rely on NTP to synchronize clocks, this may be improved upon in the future, borrowing ideas from Ouroboros Chronos: Permissionless Clock Synchronization via Proof-of-Stake  [eprint.iacr.org](https://eprint.iacr.org/2019/838.pdf)

## References

1. Ouroboros Crypsinous: Privacy-Preserving Proof-of-Stake [eprint.iacr.org](https://eprint.iacr.org/2018/1132.pdf)
2. Ouroboros Chronos: Permissionless Clock Synchronization via Proof-of-Stake  [eprint.iacr.org](https://eprint.iacr.org/2019/838.pdf)

## Test Vectors

The transactions used to derive the transaction Merkle root are the single-Operation transactions of the [Mantle Test Vectors](bedrock-mantle.md#test-vectors), one per Operation, each carrying the `fork_digest` of the transaction with one of each operation, 32 bytes of 0x11, and each leaf is the hash of one of them. That root is one of the two inputs to the `body_root` defined in step 3 of [Block Header Validation](#block-header-validation), alongside the serialized `uncles`. The vectors below are derived from this specification, with BLAKE2b-256 as `hash`, and a Merkle node hashing the concatenation of its two children.

| Input | Output |
|-|-|
| empty block (no transaction) | `merkle_root(transactions)`: 0x0000000000000000000000000000000000000000000000000000000000000000 |
| one transaction per operation kind: <br />- `leaf[0]`: 0x36ce055ae0d91575f18c7f35f061a6fd839702478f96fc247a3c83c50faa3813 (Transfer)<br />- `leaf[1]`: 0xa44520e1a56c2d8a9e93a3c2ddbc39b4c5c36e699d909330a2faf59f24834bd7 (ChannelConfig)<br />- `leaf[2]`: 0xd569973b7959089b96cb0a632bc5481b67a72e9eddcebf982298dd3f52f4e6f9 (ChannelInscribe)<br />- `leaf[3]`: 0xf8c8967627542e133d25f382d2ae0a24a7b57a235064df5e49b7807a98e9a589 (ChannelDeposit)<br />- `leaf[4]`: 0x7534412a583e309a1f4e91f6050e4c5b6b6711f3ed835d6c3a9318499a19499b (ChannelWithdraw)<br />- `leaf[5]`: 0xb00b7cd71b6fd2052340288ec411eddde96bb8b2b14a4e284bf992a95ca7e100 (SDPDeclare)<br />- `leaf[6]`: 0xf9f54199046c1cea768da390dea5d7cb609b9b79f3807b16e5b46855f42b5a08 (SDPWithdraw)<br />- `leaf[7]`: 0x6c92ea8b434c2be4c6d4de85f1d846207600c2ee067c4e07a769902e61e37e88 (SDPActive)<br />- `leaf[8]`: 0x29ceacfb451e4b4fb7971e57508751e9f7f0ab624e40ab5feb710f54cf67f8ec (ClaimPowReward)<br />- `leaf[9]`: 0x2c6cc09407399e6d78d5ca2b5ea6e3a1cb76b4b5edd7441caef28986adc3f11b (ZkChannelCreate)<br />- `leaf[10]`: 0x3a6113661ef6084375376599d1c56fa81be273d4c3a82fd43eba8ebed9ca624b (ZkChannelInscribe)<br />- `leaf[11]`: 0x3baa307a56c7be039c83843e4ddf70cd8e9ab9c1259bf982d2dec9e29c881e6e (ZkChannelDeposit)<br />- `leaf[12]`: 0xdecfa2ccf3441f0fea77a42e2af47a49045261bd4b3d0c89eda8017e9cbb04a0 (ZkChannelProve) | `merkle_root(transactions)`: 0x8725387724b3777c48ee176f774a14e6e73c95059c53dbf37cff174f654262a4 |
| `uncles`: empty list (encoded as the single byte 0x00)<br />- `merkle_root(transactions)`: 0x8725387724b3777c48ee176f774a14e6e73c95059c53dbf37cff174f654262a4 | `body_root`: 0x4287950a06e4729b6e312124f9843dd3799a47fa0ddd6e37434d4a340b715b48 |
| `uncles`: 2 entries (encoded as the count byte 0x02 followed by the two 40-byte entries below, each a 32-byte block ID and an 8-byte slot)<br />- `uncles[0]`: 0x62146e1c23813799d7922496b9291ed7371a7993a52b93e2cfd5df2ba2a753d16600000000000000<br />- `uncles[1]`: 0x3da8c63599fec7727069f38987a889156792cb36c0c44ea09bcd009208ab764c7700000000000000<br />- `merkle_root(transactions)`: 0x8725387724b3777c48ee176f774a14e6e73c95059c53dbf37cff174f654262a4 | `body_root`: 0xad63af1969f78874e6a080e97d17c68285ec5879b46079d896ba1b57bdcd7ac2 |
| `Header`, the proof aside since the block ID does not cover it:<br />- `slot`: 42 (0x2a; encoded little-endian)<br />- `schedule_fingerprint`: 0x8899<br />- `parent_block`: 0x1111111111111111111111111111111111111111111111111111111111111111<br />- `body_root`: 0x4287950a06e4729b6e312124f9843dd3799a47fa0ddd6e37434d4a340b715b48 (the empty-`uncles` value above)<br />- `reward_commitment`: 0x4444000000000000000000000000000000000000000000000000000000000000<br />- `reward_value`: 26214 (0x6666; encoded little-endian)<br />- `entropy_contribution`: 0x5555000000000000000000000000000000000000000000000000000000000000 | `block_id`: 0x1208934877ba3a3d4af618a651b58ace851560d1482fcd6375595a25d954df1f |
