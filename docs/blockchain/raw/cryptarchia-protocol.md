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
| 1.7.0 | Counted finality in slots: [Commit](#commit) uses the finality window `K` and the finality floor `φ` of occupied slots in place of the depth `k`. `K` and `φ` are fields of the parameter record of each era. | 2026-12-11 |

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
| $`K`$ | finality window | The number of slots a block must lie behind the tip of the local chain before [Commit](#commit) can make it immutable. Each era sets it in its parameter record ([Era Parameters](bedrock-eras.md#era-parameters)). It must meet the conditions of [Finality Window](#finality-window). | 64,800 slots (18 hours) |
| $`\phi`$ | finality floor | The number of occupied slots that must follow a block before [Commit](#commit) can make it immutable, derived in [Finality Floor](#finality-floor). Each era sets it in its parameter record ([Era Parameters](bedrock-eras.md#era-parameters)). A floor above what the chain holds in $`K`$ slots delays finality. | 1,238 occupied slots |
| *none* | slot length | The duration of a single slot. | 1 second |
| MAX_BLOCK_SIZE | max block size | The maximum size of the block body (not including the header) | 2 MiB (2,097,152 bytes) |
| MAX_BLOCK_TXS | max block transactions | The maximum number of transactions in a block | 1024 |
| $`W`$ | uncle reference window | The window width in expected block-intervals (each of $`f^{-1}`$ slots): the slot of the **parent** of a referenced [uncle](#uncle-references) must precede the slot of the referencing block by at most $`W\cdot f^{-1}`$ slots (360 at $`W=12`$). Anchoring the window to the parent bounds how far back the referencing chain must be retained to verify the uncle. $`W\cdot f^{-1} \le K`$ must hold, or a valid candidate can be pruned from the proposer's block tree while its parent is still within the window (see the note in [Uncle Selection](#uncle-selection)). | 12 |
| MAX_UNCLES | max uncle references | The maximum number of [uncles](#uncle-references) a block may reference. | 4 |

## Notation

| Symbol | Name | Description | Value |
| --- | --- | --- | --- |
| $`T`$ | the block tree | This is the block tree observed by a node. |  |
| $`F_T`$ | tips of block tree $`T`$ | The set of concurrent forks of some block tree $`T`$. | $`F_T=\{b\in T:\forall c \in T\space \textbf{parent}(c) \neq b \}`$ |
| $`c_{loc}`$ | tip of local chain | The chain that a node considers to be the honest chain. | $`c_{loc} \in F_{T}`$ |
| $`B_\text{imm}`$ | the latest immutable block | The latest block considered immutable, moved by [Commit](#commit). | $`B_\text{imm} \in \textbf{ancestors}(c_{loc})`$ |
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

An epoch is divided into 3 phases. A phase lasts its entry of `epoch_config` ([Era Parameters](bedrock-eras.md#era-parameters)) times $`\lfloor \frac{k}{f} \rfloor`$ slots. The table gives the lengths at the reference `epoch_config` of $`(3, 3, 4)`$.

| Epoch Phase | Phase Length | Description |
| --- | --- | --- |
| Stake Distribution Snapshot | $`3\lfloor \frac{k}{f}\rfloor`$ slots | A snapshot of note commitments are taken at the beginning of the epoch. We wait for this value to finalize before entering the next phase. |
| Buffer phase | $`3\lfloor \frac{k}{f}\rfloor`$ slots | After the stake distribution is finalized, we wait another $`3\lfloor \frac{k}{f}\rfloor`$ slots before entering the next phase. This is to further ensure that there is at least one honest leader contributing to the epoch nonce randomness. If an adversary can predict the nonce, they can grind their coin secret keys to gain an advantage. |
| Lottery Constants Finalization | $`4\lfloor \frac{k}{f}\rfloor`$ slots | At the start of this phase, the epoch nonce $`\eta`$ and the inferred total stake $`D`$ can be computed. We wait for the rest of this phase for these values to finalize. |

Each phase that waits for a value to finalize must last longer than the finality window $`K`$, or [Commit](#commit) cannot make the value final within the phase.

The **epoch length** is the sum of the individual phases, which at the reference `epoch_config` is $`3\lfloor \frac{k}{f}\rfloor + 3\lfloor \frac{k}{f}\rfloor + 4\lfloor \frac{k}{f}\rfloor = 10\lfloor \frac{k}{f}\rfloor`$ slots.

The **observation period** `PERIOD` is the sum of the first two phases, which at the reference `epoch_config` is $`3\lfloor \frac{k}{f}\rfloor + 3\lfloor \frac{k}{f}\rfloor = 6\lfloor \frac{k}{f}\rfloor`$ slots.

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

The epoch nonce used in the next epoch is $`\eta_{B'}`$ where $`B'`$ is the last block before the start of the “Lottery Constants Finalization” phase in the epoch schedule.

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

> Total active stake is inferred from the number of blocks produced in the previous epoch during the observation period. It is also derived from the previous estimate of total stake, thus we recurse here to retrieve the previous epochs estimate $`D^{ep-1}`$

&nbsp;&nbsp;&nbsp;&nbsp;$`(\_,\_,D^{ep-1}) \coloneqq \textbf{compute\_epoch\_state}(ep-1,tip)`$

> The number of distinct occupied slots during the first `PERIOD` slots of the previous epoch: a slot counts if it holds a block of the chain of $`tip`$ and/or one or more [uncles](#uncle-references) referenced by the blocks of that chain **that themselves lie in the window**, and each slot is counted at most once. Referenced uncles are genuine lottery wins that were lost to forks; counting them gives a more accurate estimate of consensus participation. No filtering is needed here: an uncle carried by a block of the chain was validated as a condition of that block's acceptance (see [Uncle References](#uncle-references)), so every node holding the chain counts exactly the same uncles.

&nbsp;&nbsp;&nbsp;&nbsp;$`\textbf{in\_window}(sl) \coloneqq sl_{ep - 1} \le sl \lt sl_{ep-1}+\text{PERIOD}`$

&nbsp;&nbsp;&nbsp;&nbsp;$`\textbf{chain} \coloneqq \textbf{ancestors}(tip)`$

> The referenced uncles are the headers carried in the `uncle_headers` field of the blocks of the chain that fall inside the window. A block outside the window contributes nothing — neither its own slot nor the slots of the uncles it carries — so the count of a window is closed the moment that window ends: no block proposed afterwards can alter the estimate of a past epoch, however far back an uncle it carries may reach. Each entry was checked against the rules of [Uncle References](#uncle-references) when its referencing block was validated — the parent of the uncle lies on the chain while the uncle itself does not, the uncle follows its parent and precedes its referencer, and its parent does so by at most $`W\cdot f^{-1}`$ slots, and its Proof of Leadership verifies against inputs derived from the chain and its header — so no entry needs to be re-examined or skipped here.

&nbsp;&nbsp;&nbsp;&nbsp;$`\textbf{referenced\_uncles} \coloneqq \{\, U : A \in \textbf{chain},\ \textbf{in\_window}(sl_A),\ U \in A.\text{uncle\_headers} \,\}`$

&nbsp;&nbsp;&nbsp;&nbsp;$`N_\text{BLOCKS}^{ep-1} \coloneqq \left|\ \{sl_B : B \in \textbf{chain},\ \textbf{in\_window}(sl_B)\}\ \cup\ \{sl_U : U \in \textbf{referenced\_uncles},\ \textbf{in\_window}(sl_U)\}\ \right|`$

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

Block ID is defined by the hash of the block header [Block Header](#block-header), where `hash` is Blake2b as specified in [Common Cryptographic Components](common-cryptographic-components.md). The header commits to the whole block body through $`body\_root`$ (see [Block Construction, Validation and Execution](bedrock-block-construction.md#header)), so the block ID transitively commits to the uncle headers the block carries as well as to its transactions.

```python
def block_id(header: Header) -> hash
    return hash(
        b"BLOCK_ID_V1",
        header.parent_block,
        header.slot.to_bytes(8, byteorder='little'),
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
class Header:                                # 272 bytes
    slot: int                                # 8 bytes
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

### Block

[Block Construction, Validation and Execution](bedrock-block-construction.md)

### Uncle References

A block may reference up to `MAX_UNCLES` **uncles** (see [Constants](#constants)). An uncle is a valid fork block that is not part of the chain of the referencing block but shares a common ancestor with it. A block references an uncle by carrying its full header in the `uncle_headers` field of both the block proposal and the reconstructed block ([Block Construction, Validation and Execution](bedrock-block-construction.md#block)); the block ID of an uncle is derived from the carried header as $`\textbf{block\_id}(U)`$ and is not recorded separately. Following the list convention of the [Mantle Transaction Encoding](bedrock-mantle-encoding.md) — *"Any lists are length-prefixed with fixed width uints"* — the list is serialized as a 1-byte little-endian element count followed by that many fixed-size entries (one byte suffices for the `MAX_UNCLES` bound), so it carries its own length. The header holds no uncle data of its own and is fixed-size; it commits to the carried entries through $`body\_root`$, and hence so does the [Block ID](#block-id). Any node holding a block therefore also holds the headers of the uncles it references, however it obtained that block, and cannot hold a variant of them. The size of a proposal varies with the number of referenced uncles; the indistinguishability of proposals required by the [Blend Protocol](blend-protocol.md) is preserved at the message layer instead: [Payload Formatting](payload-formatting.md) fixes every dispersed payload body to the maximum payload size `Max_Body_Length` — set from the maximum proposal size — padding shorter proposals with random data.

An uncle reference feeds the [Total Stake Inference](#total-stake-inference), which infers the total active stake from the number of **occupied slots** — the slots in which at least one leader won the lottery. [Commit](#commit) reads the same count for the finality floor $`\phi`$. A referenced uncle is a genuine lottery win, backed by a valid Proof of Leadership, that was lost to a fork (predominantly caused by network delays); its slot was occupied, but without the reference the canonical chain would not observe it. Counting the slots of the referenced uncles alongside those of the canonical blocks recovers those occupied slots and gives a more accurate estimate of the total active stake.

At the moment a block is produced it is not yet known which branch of a fork will become canonical: some nodes build on one branch and some on the other. By referencing the blocks of the competing branches as uncles, whichever branch ultimately becomes canonical still counts the lottery wins of the branches that lost. This is the intent of uncle references — to let each branch count its counterpart branches — and it is what improves the total stake estimate.

**A block is valid only if every uncle it carries is valid.** The rules below are validity conditions, checked as step 9 of [Block Header Validation](#block-header-validation): a block carrying an entry that fails any of them is rejected, exactly as one carrying an invalid Proof of Leadership is. Gating validity this way is safe because every rule is a function of the chain being extended and of the carried entry alone — never of the block tree $`T`$, the node's pruning state, or the node's network history. All nodes therefore reach the same verdict on the same block; no node can be starved of the inputs needed to decide, since the entry travels inside the very block whose validity depends on it; and an adversary manipulating which fork blocks are visible can neither make a block valid for some nodes and invalid for others nor thereby influence block inclusion. Requiring validity also keeps fabricated uncles out of the chain permanently, instead of leaving every node that ever synchronizes to detect and discard the same entries again.

An entry $`U`$ of the `uncle_headers` list of a block $`A`$ is **valid** — we say $`\textbf{valid\_uncle}(U, A)`$ holds — only if all of the following hold:

- The parent of the uncle is part of the chain of the referencing block: $`U.\text{parent\_block} \in \textbf{ancestors}(A)`$. Hence the uncle is the **first block of its fork**, and its chain is a prefix of the chain of $`A`$. Blocks deeper in a fork branch cannot be referenced: verifying their Proof of Leadership requires the ledger state of the fork branch, which cannot be reconstructed from the chain of $`A`$ (see the verification rule below).
- The uncle itself is not part of the chain of the referencing block: $`\lnot\,\textbf{is\_ancestor}(U, A)`$ — equivalently, $`U`$ is not the block of the chain of $`A`$ at slot $`sl_U`$.
- The uncle follows its parent and precedes the referencing block, and the **parent** of the uncle lies within the uncle reference window (see [Constants](#constants)): $`sl_{\textbf{parent}(U)} \lt sl_U \lt sl_A`$ and $`sl_A - sl_{\textbf{parent}(U)} \le W\cdot f^{-1}`$. The window is anchored to the parent rather than to the uncle itself because the parent is the block whose historical state the remaining checks need: `eligible_latest` as of $`U.\text{parent\_block}`$ is required to verify the Proof of Leadership below, and anchoring here bounds how far back the chain of $`A`$ must be retained to supply it. Anchoring to $`sl_U`$ would not bound it: a leader may build on a stale tip, so $`sl_U - sl_{\textbf{parent}(U)}`$ is unbounded and a block could demand roots arbitrarily deep in the chain. The anchor also matches [Fork Pruning](#fork-pruning), which prunes by [divergence block](fork-choice.md#definitions), and the parent of a first-fork block is that divergence block. Since $`sl_U \gt sl_{\textbf{parent}(U)}`$ by step 4 of [Block Header Validation](#block-header-validation), this rule implies $`0 \lt sl_A - sl_U \lt W\cdot f^{-1}`$: the uncle's own slot falls inside the window as a consequence, not as a separate condition.
- The uncle lies in the same era as the referencing block: $`\textbf{era}(sl_U) = \textbf{era}(sl_A)`$ ([Era Boundaries](bedrock-eras.md#era-boundaries)).
- The [Proof of Leadership](cryptarchia-proof-of-leadership.md) of $`U`$ verifies against public inputs derived from the chain of $`A`$: the slot, $`\rho_\text{LEAD}`$, `reward_commitment`, `reward_value` and the block ID $`\textbf{block\_id}(U)`$ of the header taken from $`U`$; the epoch state $`(\mathit{eligible\_aged}, \eta, D)`$ of the epoch of $`sl_U`$ as derived on the chain of $`A`$; and `eligible_latest` as of $`U.\text{parent\_block}`$, which is a historical root of the chain of $`A`$ because the parent lies on that chain. Since the chain of the uncle is a prefix of the chain of $`A`$, a genuine fork win was proven against exactly these values and verifies; a fabricated header does not. These are the same inputs a node derives to validate the Proofs of Leadership of the canonical blocks themselves; in particular `eligible_latest` is a function of the **executed** chain, so this check requires a full node's possession of the chain — headers alone do not suffice, exactly as they do not suffice to validate canonical blocks. Because the proof is bound to $`\textbf{block\_id}(U)`$, the uncle is the header proven by the leader who won the lottery, not a fabricated header wrapped around a replayed proof. The `reward_value` of $`U`$ is compared with no computed reward: an uncle is not executed, so its reward note never enters the ledger.

A proposer can always determine in advance whether an entry will be accepted: the chain of $`A`$ is fixed the moment it selects the parent of $`A`$, and every rule reads only that chain and the entry itself, so proposer and validators evaluate identically and a well-implemented proposer never builds a block that others reject. For the same reason all nodes — including a node bootstrapping from genesis — accept exactly the same blocks and, having accepted them, count exactly the same uncles and derive exactly the same estimate. A carried uncle is checked exactly as a received proposal is — the Proof of Leadership bound to its header — minus the chain-context steps that do not apply to a fork block. One caveat is recorded for honesty: the Proof of Leadership proves that the winning leader produced this header, not that the block was published in its slot — the owner of a winning note can produce and prove such a header later. This is benign: the Proof of Leadership still attests a genuine lottery win at that slot, which is precisely the signal the [Total Stake Inference](#total-stake-inference) measures, and the count is taken per distinct slot, so neither replay nor self-wrapping can add occupied slots beyond genuine wins.

Uncle references are **not** required to be unique, and duplicates are permitted — the same uncle may be referenced by more than one block on the canonical chain, and a single block may carry the same entry twice. Each occurrence is validated on its own and a duplicate passes the rules above exactly as the first occurrence does; it merely wastes one of the `MAX_UNCLES` entries. Duplication is harmless because the [Total Stake Inference](#total-stake-inference) counts **occupied slots**, not references: it forms the set of slots occupied by the canonical chain together with the slots of the uncles that chain references, and counts each slot once. A slot therefore contributes at most once to the estimate no matter how many blocks fall in it — the same uncle referenced several times, two distinct uncles that share a slot, and an uncle that shares its slot with a canonical block each add a single occupied slot, or none if that slot is already counted. This matches the slot lottery, which activates a slot with probability $`f`$ regardless of how many leaders win it.

#### Uncle Selection

When constructing a block $`B`$ at slot $`sl_B`$, the proposer fills the `uncle_headers` field by selecting from the accepted fork blocks in its block tree $`T`$ that are valid uncles for $`B`$ — the first blocks of the competing branches that $`B`$'s own chain does not contain. Only a block whose parent is on $`B`$'s chain qualifies (see the validity rules above), so only such blocks are candidates; carrying anything else would make $`B`$ itself invalid. Because the [Total Stake Inference](#total-stake-inference) counts occupied slots, the proposer further narrows the candidate set to only the uncles that would add a **new** occupied slot: it excludes any uncle whose slot is already occupied on the **chain that $`B`$ extends** (the ancestors of $`B`$) — whether that slot holds a canonical block or an uncle the chain already references — since referencing it would waste one of the $`\texttt{MAX\_UNCLES}`$ entries without changing the count. This last narrowing is a best-effort optimization and is **not** a validity rule: a proposer that references an already-occupied slot produces a block that is still valid, merely one entry poorer. The preceding conditions are not optional — validation enforces every one of them.

An uncle is **not** excluded because some *other* branch referenced it, nor because its slot is occupied on some other branch. The Total Stake Inference counts only the slots occupied by the canonical chain and its uncles, and at production time it is unknown which branch will become canonical. If a competing branch referenced an uncle but that branch is later discarded, its reference does not count; $`B`$ must therefore remain free to reference the same uncle, so that its lottery win is still counted should $`B`$'s branch win.

```python
def uncle_candidates(B) -> Set[Block]:
    # Slots already occupied on the chain B extends: the slots of B's ancestors (canonical
    # blocks) and the slots of the uncles those ancestors already reference. The Total Stake
    # Inference counts occupied slots, so an uncle whose slot is already occupied adds nothing —
    # referencing it would waste an entry. Slots occupied on *other* branches are deliberately
    # not excluded: they do not count unless that branch becomes canonical.
    referenced_uncles = { U for A in ancestors(B) for U in A.uncle_headers }
    occupied = { sl_A for A in ancestors(B) } | { sl_U for U in referenced_uncles }

    # Accepted fork blocks that are valid uncles for B and would add a new occupied slot
    # (see the validity rules in Uncle References).
    return { U for U in T if
               parent(U) in ancestors(B)          # first block of its fork: the only referenceable kind
               and not is_ancestor(U, B)          # a fork, not on B's chain
               and sl_B > sl_U                    # the uncle precedes B
               and sl_B - sl_parent(U) <= W / f   # its parent is within the uncle window
               and era(sl_U) == era(sl_B)         # same era as the referencing block
               and sl_U not in occupied           # its slot is not already occupied on B's chain
           }
```

The proposer then selects at most $`\texttt{MAX\_UNCLES}`$ of these candidates by deterministically taking those with the oldest parent first. A candidate leaves the window when its **parent** ages out of it, so ordering by parent slot is ordering by time to expiry:

```python
def select_uncles_oldest(B) -> array[Header]:   # at most MAX_UNCLES entries, in selection order
    ordered = sorted(uncle_candidates(B), key=lambda U: (sl_parent(U), sl_U, block_id(U)))
    selected, slots = [], set()
    for U in ordered:
        if len(selected) == MAX_UNCLES:
            break
        if sl_U in slots:              # at most one uncle per slot: a second adds no occupied slot
            continue
        slots.add(sl_U)
        selected.append(header(U))
    return selected                    # the list carries its own length; no padding entries
```

This deterministic rule is simple and, without communication between proposers, robust. Two non-communicating proposers with the same candidate set produce the same selection, but they also tend to produce **competing blocks** that extend the same tip, of which only one becomes part of the canonical chain — the [Fork Choice Rule](fork-choice.md) discards the rest. The identical uncle references on the discarded competitors therefore cost nothing, and along a single canonical chain, excluding the slots already occupied on a block's own chain keeps successive blocks from re-counting a slot.

*Which* candidates a proposer selects is proposer-local: it may reference fewer uncles than it could, or pass over a candidate for another, and its block remains valid. *What* it may reference is not — every carried entry must satisfy the validity rules above, and a block carrying one that does not is rejected (see [Block Header Validation](#block-header-validation)). The procedure given here is therefore a recommendation for filling the entries well, not a consensus rule. Deviating within the rules only affects the count of occupied slots that the [Total Stake Inference](#total-stake-inference) and [Commit](#commit) read.

A referenced uncle never becomes part of the chain:

- The transactions of the uncle are not executed and have no effect on the ledger state (see [Block Execution](bedrock-block-construction.md#block-execution)).
- The uncle carries no weight in the [Fork Choice Rule](fork-choice.md).
- The uncle grants no block reward.

The only effect of a referenced uncle is that its slot counts as occupied in the [Total Stake Inference](#total-stake-inference) and in the finality floor of [Commit](#commit). Nothing further gates it: an uncle carried by a block of the chain has already been verified as a condition of that block's validity, so each count includes its slot — whenever that slot and its referencing block both fall in the range counted — without re-examining the entry.

> **Note:** The uncle reference window spans $`W`$ expected block-intervals — $`W\cdot f^{-1}`$ slots, 360 at the default $`W=12`$ and $`f=1/30`$ — and `MAX_UNCLES` is 4. Forks are predominantly caused by network delays and resolve within a few slots, so this window comfortably captures the forks worth referencing. No validation rule evaluates the bound $`W\cdot f^{-1} \le K`$ of [Constants](#constants). It constrains the choice of the constant, and with it how far back the chain of a referencing block must be kept to verify an uncle. The bound keeps every candidate in the proposer's block tree. Only forks that diverged before the latest immutable block are pruned (see [Fork Pruning](#fork-pruning)), and that block lies at least $`K`$ slots behind the slot of the block being constructed, unless it is still the block the node started from. The window and the pruning both read the parent of the uncle, which is the divergence block of its fork. The [Total Stake Inference](#total-stake-inference) needs no such bound: it counts only the blocks of its observation period and the uncles those blocks carry, so the count of a past period is closed once the period ends whatever the value of $`W`$, and recomputing $`N_\text{BLOCKS}`$ for a past epoch always yields the same value.
>
> **Note:** The validity rules are functions only of the referencing chain and the carried entry, and the headers are carried inside the blocks themselves (the `uncle_headers` field of [Block Construction, Validation and Execution](bedrock-block-construction.md#block)) — availability is structural, and referencing an uncle is inseparable from publishing its header. Every node therefore accepts exactly the same blocks and, from them, computes the same $`N_\text{BLOCKS}`$ and the same $`D`$, at any time; a bootstrapping node reproduces the estimate of every past epoch from the chain data alone. An adversary manipulating the visibility of fork blocks can thus affect neither block inclusion nor the agreement of the estimate — only which fork blocks are referenced at all, its own and, through what its blocks reference and when it delivers honest blocks, some honest ones. Because a block carrying an unverifiable entry is rejected outright, no such entry ever becomes chain data, and the cost of checking one is paid once by the receiving node rather than by every node that later synchronizes. The carried headers are retained as part of the chain data, bounded by `MAX_UNCLES` entries per block.

### Block Header Validation

Given block $`B=(header, uncle\_headers, transactions)`$ and the block tree $`T`$ where:

- $`header`$ is the header defined in [Header](bedrock-block-construction.md#header)
- $`uncle\_headers`$ is the list of headers of the uncles the block references, defined in [Block](bedrock-block-construction.md#block)
- $`transactions`$ is the sequence of transactions in the block

We say $`\textbf{valid\_header}(B)`$ returns True if all of the following constraints hold, otherwise it returns False.

1. $`\textbf{bytes}(transactions) \le \text{MAX\_BLOCK\_SIZE}`$
  Ensure the block body, i.e. the serialized sequence of transactions, does not exceed the maximum allowed size. The header is not part of the body and does not count towards this limit.

2. $`\textbf{length}(transactions) \le \text{MAX\_BLOCK\_TXS}`$
  Ensure the number of transactions in the block does not exceed the limit.

3. $`\textbf{body\_root}(uncle\_headers, transactions) = header.\text{body\_root}`$
  Ensure the body root commits to both parts of the block body. It is computed as

  ```python
  def body_root(uncle_headers: list[Header], transactions: list[SignedMantleTx]) -> hash:
      return hash(
          b"BODY_ROOT_V1",
          serialize(uncle_headers),  # 1-byte count, then the fixed 272-byte entries
          merkle_root(transactions),
      )
  ```

  where $`\textbf{merkle\_root}`$ is the root of the Merkle tree whose leaves are the transaction hashes ([Mantle Transaction Hash](bedrock-mantle.md#mantle-transaction-hash)) in the order of the block, padded to the next power of two with all-zero 32-byte leaves. A node of the tree is BLAKE2b-256(left || right), the hash of the concatenation of its two children with no tag, since every leaf is a tagged `mantle_txhash` ([Why `body_root` alone binds the reference list](bedrock-block-construction.md#why-body_root-alone-binds-the-reference-list)). A single leaf is its own root, and the root of an empty list is 32 zero bytes. $`\textbf{serialize}`$ is the list encoding of [Block Proposal](bedrock-block-construction.md#block-proposal): a 1-byte little-endian element count followed by that many entries, so an empty list encodes as a single zero byte. The serialized list is committed directly, with no inner hash: the element count and the fixed 272-byte entries keep the flat preimage unambiguous, and the single `BODY_ROOT_V1` tag versions the whole construction. The carried uncle headers are committed here and hence in the [Block ID](#block-id); a copy of a block that differs in any of those bytes fails this rule under the same block ID, and is a bad copy.

4. $`header.\text{slot} \gt \textbf{fetch\_header}(header.\text{parent\_block}).\text{slot}`$
  Ensure the block’s slot comes after the parent block’s slot.

5. $`\textbf{wallclock\_time}().\textbf{to\_slot}() \ge header\text{.slot}`$
  Ensure this block’s slot time has elapsed. Local time is used in this validation. See [Clocks](#clocks) for discussion around clock synchronization.

6. $`header.\text{parent} \in T`$
  Ensure we have already accepted the block’s parent into the block tree.

7. $`\textbf{height}(B) \gt \textbf{height}(B_{imm})`$
  Ensure the block comes after the latest immutable block. Assuming that $`T`$ prunes all forks diverged deeper than $`B_\text{imm}`$, this step, along with step 6, ensures that $`B`$ is descendant from $`B_\text{imm}`$. If all forks cannot be pruned completely in the implementation, this step must be replaced with $`\textbf{is\_ancestor}(B_\text{imm}, B)`$, which checks whether $`B_\text{imm}`$ is an ancestor of $`B`$.

8. Verify the leader’s right to propose this block:
  Given the slot lottery win proof $`\pi_\text{PoL}`$ of the header $`H`$, as defined in [Proof of Leadership](cryptarchia-proof-of-leadership.md), the proposal is valid if

  - $`\textbf{verify\_PoL}(T, parent, sl, \textbf{block\_id}(H), \pi_\text{PoL})=True`$
    The proof is bound to $`\textbf{block\_id}(H)`$, reduced modulo $`p`$ (see [Linking the Proof of Leadership to a Block](cryptarchia-proof-of-leadership.md#linking-the-proof-of-leadership-to-a-block)), so the leader who won the lottery is the one proposing this block. Its public signals `entropy_contribution`, `reward_commitment` and `reward_value` are those of $`H`$, so it verifies from the header alone.

9. $`\forall\,U \in uncle\_headers:\ \textbf{valid\_uncle}(U, B) = True`$
  Ensure every carried uncle is valid, as defined by the rules of [Uncle References](#uncle-references).

  The list bound `len(uncle_headers) <= MAX_UNCLES` is a constraint of the serialization schema, rejected at decode time (a block that does not parse is no block), and so is not restated here. Duplicate entries are permitted: each is validated independently and a repeat passes exactly as the first occurrence does.

  Every input to these checks comes from the chain of $`B`$ or from the carried entry itself, both of which any node validating $`B`$ necessarily has — the entries travel inside $`B`$ and are committed by its $`body\_root`$. Validity is therefore a function of the block and the chain it extends alone, so all nodes agree on it and an adversary influencing what nodes know of forks cannot influence block inclusion.

The block ID commits neither to the proof of leadership of a block nor to its Operation proofs, and a copy of a block can differ in them or in its body. Rule 3 is therefore checked before rule 9 and before the transactions are validated, on every path, synchronization included. A block failing rule 3, rule 8 or an Operation proof, or failing rule 1 or rule 2 before rule 3 has confirmed its body, is a bad copy: the node discards it without recording a verdict against its block ID. The block ID does commit to `reward_value` and, through $`body\_root`$, to the uncle entries and the transactions, so once rule 3 has confirmed its body, a block failing rule 1, rule 2 or rule 9, carrying a transaction invalid for a reason other than its proofs, or whose `reward_value` differs from its computed leader reward is condemned ([Block Proposal Validation](bedrock-block-construction.md#block-proposal-validation)).

### Chain Maintenance

We define the chain maintenance procedure $`\textbf{on\_block}(state,B)`$ that governs how the block tree $`T`$ is updated.

**Note:** It’s assumed that block contents have already been validated by the execution layer, by applying the transactions of the block in the order they appear starting from the parent block’s execution state with steps 1 and 2 of [Block Execution](bedrock-block-construction.md#block-execution) applied, as defined in [Block Proposal Validation](bedrock-block-construction.md#block-proposal-validation).

$`\text{define } \textbf{on\_block}(state, B)\to state'`$:

  $`(c_{loc}, B_\text{imm}, T) \coloneqq state`$

  **if** $`B \in T \lor \lnot \textbf{valid\_header}(B)`$:

> Either we’ve already seen $`B`$ or it’s invalid, in both cases we ignore this block

&nbsp;&nbsp;&nbsp;&nbsp;$`\textbf{return} \space state`$

  $`T' \coloneqq T \cup \{B\}`$

> The two fork choice rules are defined in [Cryptarchia Fork Choice Rule](fork-choice.md). The Bootstrap rule runs on every block, including one that extends $`c_{loc}`$.

  $`c \coloneqq \begin{cases} B &\text{if } \textbf{parent}(B) = c_{loc}\\ c_{loc} &\text{if } \textbf{parent}(B) \neq c_{loc} \end{cases}`$

  $`c_{loc}' \coloneqq \begin{cases} \textbf{bootstrap\_fork\_choice}(c, F_{T'}, B_\text{imm}) &\text{if } \text{fork\_choice\_rule} = \text{BOOTSTRAP}\\ c &\text{if } \text{fork\_choice\_rule} = \text{ONLINE} \land \textbf{parent}(B) = c_{loc}\\ \textbf{online\_fork\_choice}(c_{loc}, F_{T'}, B_\text{imm}) &\text{if } \text{fork\_choice\_rule} = \text{ONLINE} \land \textbf{parent}(B) \neq c_{loc} \end{cases}`$

  $`\text{if } \text{fork\_choice\_rule} = \text{ONLINE}:`$

> Explicitly move $`B_\text{imm}`$ if the [Online Fork Choice Rule](fork-choice.md) is being used.

&nbsp;&nbsp;&nbsp;&nbsp;$`(T', B_\text{imm}) \coloneqq \textbf{commit}(T', c_{loc}', B_\text{imm})`$

  $`\textbf{return} \space (c_{loc}', B_\text{imm}, T')`$

### Commit

We define the procedure that moves the latest immutable block $`B_\text{imm}`$ along $`c_{loc}`$. After startup, $`B_\text{imm}`$ moves only through this procedure, which runs in [Chain Maintenance](#chain-maintenance) and in [Switching to the Online Rule](cryptarchia-bootstr-sync.md#switching-to-the-online-rule). The count of occupied slots is $`\textbf{density\_over\_slots}`$, defined in [Functions](cryptarchia-total-stake-inference.md#functions) of the Total Stake Inference.

$`\text{define } \textbf{commit}(T,c_{loc},B_\text{imm})\to (T', B_\text{imm}'):`$

  $`\textbf{assert } \text{fork\_choice\_rule} = \text{ONLINE}`$

> Advance $`B`$ along the chain of $`c_{loc}`$, one block at a time. The condition below reads the $`K`$ and $`\phi`$ of the era of the slot of $`B`$ ([Era Boundaries](bedrock-eras.md#era-boundaries)). Otherwise a smaller $`K`$ in a later era makes blocks of an earlier era immutable while the fork choice rule, which compares two chains under the era of their divergence block ([Era of Chain Data](bedrock-eras.md#era-of-chain-data)), can still replace them.

  $`B \coloneqq B_\text{imm}`$

  $`\text{while } B \ne c_{loc}:`$

> $`C`$ is the child of $`B`$ on the chain of $`c_{loc}`$. The count covers the slots after $`C`$, up to and including the slot of $`c_{loc}`$.

&nbsp;&nbsp;&nbsp;&nbsp;$`C \coloneqq \textbf{child\_on\_chain}(B, c_{loc})`$

&nbsp;&nbsp;&nbsp;&nbsp;$`\text{if } sl_C + K_{\textbf{era}(sl_B)} \gt sl_{c_{loc}} \lor \textbf{density\_over\_slots}(c_{loc}, sl_C + 1, sl_{c_{loc}} - sl_C) \lt \phi_{\textbf{era}(sl_B)}:`$

&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;$`\textbf{break}`$

&nbsp;&nbsp;&nbsp;&nbsp;$`B \coloneqq C`$

> Prune all forks diverged deeper than $`B`$, so that future blocks on those forks can be rejected by [Block Header Validation](#block-header-validation).

  $`T' \coloneqq \textbf{prune\_forks}(T, B)`$

  $`\textbf{return} \space (T', B)`$

#### Finality Window

$`K`$ must meet two conditions.

- It meets the bounds stated for $`W`$ in [Constants](#constants), for $`T_\text{offline}`$ in [Constants](cryptarchia-bootstr-sync.md#constants), for $`s_{gen}`$ in [Definitions](fork-choice.md#definitions), and for the phases of the [Epoch Schedule](#epoch-schedule).
- A block is displaced with a chance of at most $`\varepsilon`$, in each state of the table below and in each pair of its three disturbances.

A block of slot $`s`$ is displaced if two honest nodes, each at slot $`s + K`$ or later, hold chains of which one holds the block and the other does not. Two honest nodes make conflicting blocks immutable only if a block is displaced. The chance is the bound of Theorem 2 of Gaži, Ren and Russell ("Practical Settlement Bounds for Longest-Chain Consensus", ePrint 2022/1571), evaluated on the slot lottery of [Leadership Lottery](#leadership-lottery).

The bound is taken against a coalition that holds a share $`\alpha_\text{max}`$ of the total active stake, counted while all of the honest stake is online. The coalition leads the slots its stake wins, delays each honest block up to the delay of the state, and wins every tie. A block of slot $`s`$ that is $`d`$ slots late may be missing at the leaders of slots $`s + 1`$ to $`s + d`$.

| State | Honest blocks are at most this late | Honest stake online | The inferred total stake $`D`$ ([Epoch State](#epoch-state)) equals |
| --- | --- | --- | --- |
| No disturbance | $`\Delta`$ | all | the total active stake |
| Late blocks | $`T_M`$ ([Global Parameters](blend-protocol.md#global-parameters)) | all | the total active stake |
| Stake offline | $`\Delta`$ | nine tenths | the stake that is online |
| Coalition not inferred | $`\Delta`$ | all | the honest stake that is online |

A pair of disturbances takes the larger delay, the smaller honest stake online and the smaller $`D`$ of its two rows.

The targets are $`\alpha_\text{max} = 3/10`$, $`\Delta = 10`$ slots and $`\varepsilon = 10^{-9}`$. The conditions take the [epoch nonce](#epoch-nonce) as unbiased. A coalition can bias it, and the conditions are not shown for a biased nonce.

A change of $`k`$, $`f`$, the slot length, $`T_M`$, the epoch nonce or one of these targets requires the conditions to be checked again and $`\phi`$ to be derived again. [What the finality window holds](https://github.com/logos-co/logos-lips/blob/master/docs/blockchain/raw/rfc/RFC-532-cryptarchia-count-finality-in-slots.md#what-the-finality-window-holds) gives the analysis behind the value.

#### Finality Floor

$`\phi`$ is the largest $`n`$ such that the chance of the chain holding fewer than $`n`$ blocks in $`K`$ slots is at most $`\varepsilon`$. The chance is taken while the stake that builds blocks equals the inferred total stake $`D`$ ([Epoch State](#epoch-state)) and every block is delivered $`T_M`$ rounds late ([Global Parameters](blend-protocol.md#global-parameters)), each round one slot long ([Time](blend-protocol.md#time)). A block of the chain occupies its own slot, so the chain holds at least as many occupied slots as blocks.

```python
from math import exp, lgamma, log

EPSILON = 1e-9      # ε of Finality Window, here the chance allowed that the chain misses the floor

def blocks_short(n: int) -> float:
    # The chance that fewer than n blocks fit in K slots. A gap between blocks is T_M
    # slots plus the wait for the next win, whose chance per slot is f. So n blocks fit
    # only if the slots left after n delays hold at least n wins.
    slots = K - n * T_M
    if slots < n:
        return 1.0
    return sum(
        exp(lgamma(slots + 1) - lgamma(i + 1) - lgamma(slots - i + 1)
            + i * log(f) + (slots - i) * log(1 - f))
        for i in range(n)
    )

def finality_floor() -> int:
    n = 0
    while blocks_short(n + 1) <= EPSILON:
        n += 1
    return n
```

With $`K = 64800`$, $`f = 1/30`$ and $`T_M = 17`$, `finality_floor()` returns $`1238`$.

### Fork Pruning

We define the fork pruning procedure that removes all blocks which are part of forks diverged deeper than a certain block.

$`\text{define } \textbf{prune\_forks}(T, B)\to T':`$

  $`T' \coloneqq T`$

  $`\text{for each } B_\text{tip} \in F_T:`$

> If $`B_\text{tip}`$ is a fork diverged deeper than $`B`$, prune the fork.

&nbsp;&nbsp;&nbsp;&nbsp;$`B_{\text{div}} \coloneqq \textbf{common\_ancestor}(B_\text{tip}, B)`$

&nbsp;&nbsp;&nbsp;&nbsp;$`\text{if } B_\text{div} \neq B:`$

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

Protocol versioning and upgrade activation are defined by eras ([Bedrock Eras](bedrock-eras.md)).

# Annexes

## Proof of Stake vs. Proof of Work

From a privacy and resiliency point of view, Proof of Work is highly attractive. The amount of hashing power of a node is private, they can provide a new public key for each block he mines ensuring that his blocks cannot be connected by this identity, and PoW is not susceptible to long range attacks as is PoS. Unfortunately, it is wasteful and demands that leaders have powerful machines. We want to ensure strong decentralization by having a low barrier to entry and we believe we can achieve a good enough level of security given by having participants have an economic stake in the protocol.

## Clocks

Cryptarchia depends on honest nodes having relatively in-sync clocks. We are currently rely on NTP to synchronize clocks, this may be improved upon in the future, borrowing ideas from Ouroboros Chronos: Permissionless Clock Synchronization via Proof-of-Stake  [eprint.iacr.org](https://eprint.iacr.org/2019/838.pdf)

## References

1. Ouroboros Crypsinous: Privacy-Preserving Proof-of-Stake [eprint.iacr.org](https://eprint.iacr.org/2018/1132.pdf)
2. Ouroboros Chronos: Permissionless Clock Synchronization via Proof-of-Stake  [eprint.iacr.org](https://eprint.iacr.org/2019/838.pdf)

## Test Vectors

The transactions used to derive the transaction Merkle root are the single-Operation transactions of the [Mantle Test Vectors](bedrock-mantle.md#test-vectors), one per Operation, each carrying the `fork_digest` of the transaction with one of each operation, 32 bytes of 0x11, and each leaf is the hash of one of them. That root is one of the two inputs to the `body_root` defined in step 3 of [Block Header Validation](#block-header-validation), alongside the serialized carried `uncle_headers`. The vectors below are derived from this specification, with BLAKE2b-256 as `hash`, and a Merkle node hashing the concatenation of its two children.

| Input | Output |
|-|-|
| empty block (no transaction) | `merkle_root(transactions)`: 0x0000000000000000000000000000000000000000000000000000000000000000 |
| one transaction per operation kind: <br />- `leaf[0]`: 0x36ce055ae0d91575f18c7f35f061a6fd839702478f96fc247a3c83c50faa3813 (Transfer)<br />- `leaf[1]`: 0xa44520e1a56c2d8a9e93a3c2ddbc39b4c5c36e699d909330a2faf59f24834bd7 (ChannelConfig)<br />- `leaf[2]`: 0xd569973b7959089b96cb0a632bc5481b67a72e9eddcebf982298dd3f52f4e6f9 (ChannelInscribe)<br />- `leaf[3]`: 0xf8c8967627542e133d25f382d2ae0a24a7b57a235064df5e49b7807a98e9a589 (ChannelDeposit)<br />- `leaf[4]`: 0x7534412a583e309a1f4e91f6050e4c5b6b6711f3ed835d6c3a9318499a19499b (ChannelWithdraw)<br />- `leaf[5]`: 0xb00b7cd71b6fd2052340288ec411eddde96bb8b2b14a4e284bf992a95ca7e100 (SDPDeclare)<br />- `leaf[6]`: 0xf9f54199046c1cea768da390dea5d7cb609b9b79f3807b16e5b46855f42b5a08 (SDPWithdraw)<br />- `leaf[7]`: 0x6c92ea8b434c2be4c6d4de85f1d846207600c2ee067c4e07a769902e61e37e88 (SDPActive)<br />- `leaf[8]`: 0x29ceacfb451e4b4fb7971e57508751e9f7f0ab624e40ab5feb710f54cf67f8ec (ClaimPowReward)<br />- `leaf[9]`: 0x2c6cc09407399e6d78d5ca2b5ea6e3a1cb76b4b5edd7441caef28986adc3f11b (ZkChannelCreate)<br />- `leaf[10]`: 0x3a6113661ef6084375376599d1c56fa81be273d4c3a82fd43eba8ebed9ca624b (ZkChannelInscribe)<br />- `leaf[11]`: 0x3baa307a56c7be039c83843e4ddf70cd8e9ab9c1259bf982d2dec9e29c881e6e (ZkChannelDeposit)<br />- `leaf[12]`: 0xdecfa2ccf3441f0fea77a42e2af47a49045261bd4b3d0c89eda8017e9cbb04a0 (ZkChannelProve) | `merkle_root(transactions)`: 0x8725387724b3777c48ee176f774a14e6e73c95059c53dbf37cff174f654262a4 |
| `uncle_headers`: empty list (encoded as the single byte 0x00)<br />- `merkle_root(transactions)`: 0x8725387724b3777c48ee176f774a14e6e73c95059c53dbf37cff174f654262a4 | `body_root`: 0x4287950a06e4729b6e312124f9843dd3799a47fa0ddd6e37434d4a340b715b48 |
| `uncle_headers`: 2 entries (encoded as the count byte 0x02 followed by the two 272-byte headers below)<br />- `uncle_headers[0]`: 0x6600000000000000666666666666666666666666666666666666666666666666666666666666666666666666666666666666666666666666666666666666666666666666666666660100000000000000000000000000000000000000000000000000000000000000edf692d95cbdde46ddda5ef7d422436779445c5e66006a42761e1f12efde0018c212f3aeb785e49712e7a9353349aaf1255dfb31b7bf60723a480d9293938e190100000000000000000000000000000000000000000000000000000000000000660000000000000000000000000000000000000000000000000000000000000066000000000000000000000000000000000000000000000000000000000000006600000000000000<br />- `uncle_headers[1]`: 0x7700000000000000777777777777777777777777777777777777777777777777777777777777777777777777777777777777777777777777777777777777777777777777777777770100000000000000000000000000000000000000000000000000000000000000edf692d95cbdde46ddda5ef7d422436779445c5e66006a42761e1f12efde0018c212f3aeb785e49712e7a9353349aaf1255dfb31b7bf60723a480d9293938e190100000000000000000000000000000000000000000000000000000000000000770000000000000000000000000000000000000000000000000000000000000077000000000000000000000000000000000000000000000000000000000000007700000000000000<br />- `merkle_root(transactions)`: 0x8725387724b3777c48ee176f774a14e6e73c95059c53dbf37cff174f654262a4 | `body_root`: 0x9480c2ac065a82f4e395e6f0b986f075d5c56d1fa8390e9e710edc04266dd1e8 |
| `Header`, the proof aside since the block ID does not cover it:<br />- `slot`: 42 (0x2a; encoded little-endian)<br />- `parent_block`: 0x1111111111111111111111111111111111111111111111111111111111111111<br />- `body_root`: 0x4287950a06e4729b6e312124f9843dd3799a47fa0ddd6e37434d4a340b715b48 (the empty-`uncle_headers` value above)<br />- `reward_commitment`: 0x4444000000000000000000000000000000000000000000000000000000000000<br />- `reward_value`: 26214 (0x6666; encoded little-endian)<br />- `entropy_contribution`: 0x5555000000000000000000000000000000000000000000000000000000000000 | `block_id`: 0x7d7f2d7c9bdd8b3b2ccd16dd61b5810d1c3d42e9368d7cc994be92ad76c03461 |
