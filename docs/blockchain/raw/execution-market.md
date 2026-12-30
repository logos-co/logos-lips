# EXECUTION-MARKET

| Field | Value |
| --- | --- |
| Name | Execution Market |
| Slug | 201 |
| Status | raw |
| Category | Standards Track |
| Editor | Juan Pablo Madrigal-Cianci <jp@logos.co> |
| Contributors | Filip Dimitrijevic <filip@logos.co> |

<!-- timeline:start -->

## Timeline

- **2026-05-27** — [`b7602ed`](https://github.com/logos-co/logos-lips/blob/b7602ed8a225d41ca0bfaaa432524dc84d2ded7e/docs/blockchain/raw/execution-market.md) — chore: move blockchain specs from notion to github

<!-- timeline:end -->

# Revisions History

| Version | Changes | Date |
| --- | --- | --- |
| 1.0.0 | Initial revision | 2026-04-24 |
| 1.0.1 | Fix base fee constants in pseudocode based on the correct $`G_{\mathrm{target}}`$ | 2026-07-27 |
| 1.1.0 | Round the base fee update upwards | 2026-07-28 |
| 1.1.1 | Precise that greedy inclusion selects a candidate only if it is valid in the state the already selected transactions leave | 2026-08-24 |
| 1.1.2 | Changing from burning/minting to pooling/distributing | 2026-08-26 |
| 1.2.0 | The base fee is routed to the rewards pool less the share diverted to the proof of work reward pool | 2026-08-31 |
| 1.3.0 | The priority fees of a block are paid to its builder in the block, within its leader reward. $`G_\text{max}`$ and $`G_\text{target}`$ follow the Execution Gas limit derived from the measured batch verification of the ZkTransfer. The lifecycle figure follows | 2026-10-07 |
| 1.4.0 | The base fee update uses the $`q`$, $`\phi`$ and $`G_{\max}`$ of the era of the block ([Bedrock Eras](bedrock-eras.md)) | 2026-11-05 |
| 1.4.1 | Links to Block Construction point to `bedrock-block-construction.md` | 2026-11-25 |
| 1.4.2 | Correct the reachable floor of the base fee from 1 to $`\lceil 1/\phi \rceil - 1`$, which is 7 | 2026-12-02 |
| 1.4.3 | Align every block-reward reference with [Block Rewards](block-rewards.md) 1.6.0: the pooled base fees are paid back in full within the block reward of their block. No change to the price mechanism. | 2026-12-28 |

> Disclaimer:
> This material, including any linked pages or documents, is provided for informational purposes only. It does not constitute investment advice, a solicitation, or an offer to buy or sell any securities, tokens, or other financial instruments, nor should it be construed as legal, financial, or tax advice.
>
> All information regarding project details, token design, distribution mechanisms, technical parameters, and any forward-looking statements is preliminary and subject to change without notice. No representations or warranties are made as to the completeness or accuracy of the information herein. 
>
> Nothing in this material should be relied upon for investment or business decisions. Recipients of this information assume all risks associated with its use and are responsible for seeking independent professional advice regarding any actions based on it.

# Introduction

## Objectives

This specification details the transaction fee mechanism (TFM) for the Logos Blockchain Execution Market, which encompasses the finite resources of on-chain computation. The design is engineered to achieve four primary, interconnected objectives:

1. To implement a market that allocates execution resources to transactions that derive the highest economic value from it, ensuring the network's limited capacity is used to maximize total utility.
2. To create an environment where the process of bidding for execution is intuitive and the transaction costs are predictable. This is paramount for fostering a healthy developer ecosystem and serving the professional entities that are the intended primary users of the Logos Blockchain network.
3. To design a system of rules where the dominant, profit-maximizing strategy for all participants (users and block builders) is to behave honestly and in accordance with the protocol's intended function. This minimizes the potential for manipulative behaviors like transaction censorship or mempool gaming.
4. To ensure that network usage contributes directly to the economic value of the native Logos Blockchain token, creating a positive feedback loop between network adoption and the health of its underlying asset.

## Design Rationale

The design is founded on a target-based mechanism, philosophically aligned with Ethereum's EIP-1559. This model is crucial for long-term network health and security, as it actively steers execution utilization around a predefined target. This ensures the network remains performant and accessible for nodes with minimal hardware specifications, thereby promoting decentralization.

To further enhance security, this specification addresses a known vulnerability in the classic EIP-1559 design. As demonstrated by recent research ([Cachin et al., 2023](https://arxiv.org/pdf/2304.11478)), EIP-1559 is susceptible to base fee manipulation by rational, non-myopic block builders. Our design incorporates a direct mitigation for this threat, as proposed in [Cachin et al., 2023](https://arxiv.org/pdf/2304.11478): an Exponential Moving Average (EMA) based update rule for the base fee. Given the EMA nature of this update, these enhancements smooth fluctuations in execution gas consumption, making the protocol significantly more resilient to strategic manipulation without compromising its core benefits of responsiveness and predictability

Furthermore, as opposed to the standard EIP-1559 mechanism, where the base fee is burned and tips are immediately given to miners, in our setting we route the base fees into a rewards pool, and the block builder receives the tips in the block itself, within its leader reward, paid as a note whose spending does not reveal it, to preserve its privacy ([Block Execution](bedrock-block-construction.md#block-execution)). The pooled base fees are paid back in full within the reward of the block that collects them, 40% to its builder and 60% to the Blend service ([Block Rewards](block-rewards.md)). The protocol fixes the base fees, so a builder receiving all the base fees of its own block could fill it with its own transactions at no cost, and push the base fee up for every user, the manipulation that burning the base fee prevents in EIP-1559. Here the builder gets back at most 40% of the base fees it pays that way, plus what it earns of the Blend share, and loses the rest ([Incentive Analysis I1](rfc/RFC-430-block-rewards-pay-fees-in-full-and-release-from-the-reserve.md#i1-inflating-fees-is-not-profitable-but-its-effect-is-unbounded)).

# Overview

Our fee mechanism adapts Ethereum's EIP-1559 to the specific economic and security goals of the Logos Blockchain network. It provides predictable execution gas costs for users while creating a robust incentive structure for block builders and Blend nodes that minimizes harmful emergent strategies.

The mechanism operates on three core principles:

- Dynamic Base Fee: A protocol-defined base_fee for Execution Gas must be paid for a transaction to be included in a block. This fee adjusts automatically based on a smoothed average of recent network demand relative to a predefined capacity target, ensuring sustainable network load. This base fee is the minimal threshold to be paid for the transaction to be accepted by the block builder.
- Priority Fee (Tip): To incentivize faster inclusion by block builders, users add a priority_fee on top of the base fee. This creates a simple and transparent auction for block space during periods of high demand. The proceeds of this goes to the block builder.
- Fee Splitting and Pooling: The two fee components are treated differently. The base_fee, less the share diverted to the [Proof of Work Reward Pool](overview-cryptoeconomics.md#proof-of-work-reward-pool), is routed to the rewards pool and paid back in full within the reward of the block, which creates a direct link between network activity and the rewards of block builders and Blend nodes. The priority_fee is paid to the block builder in the block, together with 40% of the block reward, the remaining 60% going to Blend nodes. Spending the block builder reward note does not reveal it, which preserves the privacy of the builder ([Block Execution](bedrock-block-construction.md#block-execution)).

The entire lifecycle can be visualized in the following flow:

![Execution market lifecycle flow](execution-market/assets/execution-market-lifecycle.svg)

## Incentive Analysis

- User Strategy: The mechanism promotes a straightforward bidding strategy. A rational user should set their execution_gas_price ($`c_t`$) to their true maximum willingness to pay. Setting it higher provides no advantage and risks overpayment, while setting it lower risks the transaction being delayed if the base_fee rises. The priority_fee acts as a simple tip to gauge the market rate for priority inclusion during congestion.
- Block Builder Strategy: The dominant strategy for a rational, profit-maximizing block builder is to follow the prescribed block construction algorithm honestly. The block builder's revenue is derived from (a) the priority fees of its block, in full, and (b) the leader share, 40%, of the block reward, as described in [Block Rewards](block-rewards.md). Both are paid in the block itself, as a single note whose spending does not reveal it. The pooled base fees enter the block reward in full, so including the transactions that maximize the block's fee revenue raises both. Because the base fee is determined algorithmically based on historical data, a block builder cannot manipulate it for their own immediate gain.

## Economic Properties

- Sustainable Resource Management: The TFM automatically steers network usage toward the target ($`G_\text{target}`$). By increasing the cost of Execution Gas during high demand, the protocol prevents network overload. This protects the ability of nodes with modest hardware to participate, safeguarding decentralization.
- Fee Recycling and Yield: Routing the base fee to the rewards pool recycles it rather than destroying it. The pooled base fees are returned in full within the block reward, so usage applies no permanent downward pressure on the circulating supply and none on total supply (cf [Block Rewards](block-rewards.md)). The leader share returns to circulation in the block itself. The Blend share is a float on circulation until it is paid, at the first block of the epoch after next. The link between network activity and the token therefore runs through yield rather than through supply: higher usage raises the block rewards, which raises the return to block builders and Blend nodes.

## Security Properties: Mitigation of Base Fee Manipulation

A critical feature of this design is its resilience to the base fee manipulation attack identified in classic EIP-1559. Our EMA-based update rule directly mitigates this vulnerability in two ways:

1. Impact Dampening: The influence of any single block's Execution Gas consumption (e.g., an empty block) on the fee update is dampened by a factor of $`(1-q)`$, preventing sharp, manipulative drops in the base_fee.
2. Exponential Decay: The effect of a manipulative block on subsequent base_fee calculations decays exponentially, making it economically infeasible for an attacker to sustain the attack.

# Construction

## Notation

| Symbol | Name | Value | Description |
| --- | --- | --- | --- |
| $s$ | Block Height | - | The height of a block in the chain. |
| $t$ | Transaction | - | A single transaction submitted by a user. |
| $`g_t`$ | Execution Gas Consumed | - | The actual amount of Execution Gas consumed by transaction $t$ upon execution. |
| $`c_t`$ | Execution Gas Price | - | The user-specified price per unit of execution gas they will pay. |
| $`b_{\mathrm{exec}}[s]`$ | Base Fee | - | The protocol-defined Execution Gas price for inclusion in block $s$. This is initialized at 1 for the first block. |
| $`p_t`$ | Priority Fee | - | The portion of the Execution Gas price that serves as a tip to the block builder ($`p_t = c_t - b_{\mathrm{exec}}[s]`$). |
| $G[s]$ | Total Execution Gas Used | - | The sum of Execution Gas consumed by all transactions in block $s$. |
| $`G_{\mathrm{avg}}[s]`$ | Smoothed Average Execution Gas | - | The Exponential Moving Average (EMA) of Execution Gas used up to block $s$. |
| $`G_{\max}`$ | Max Execution Gas Per Block | 3,196,459 | A protocol constant defining the hard limit on $G[s]$. |
| $`G_{\mathrm{target}}`$ | Target Execution Gas Per Block | 1,598,229 | A protocol constant for the ideal Execution Gas usage. The TFM steers usage towards this target. This is set to half of $`G_{max}`$ execution gas units, rounded down. |
| $\phi$ | Fee Adjustment Rate | 1/8 | A protocol constant controlling how quickly the base fee adjusts to demand. |
| $q$ | EMA Smoothing Factor | 9/10 | A protocol constant defining the weight of historical average in the EMA update rule. |
| $`F_t`$ | Total fee | - | $`F_t = g_t \,\cdot\bigl(b_{\mathrm{exec}}[s] + p_t\bigr)= g_t\cdot c_t`$ |
| $`\hat{R}_{\mathrm{pooled}}[s]`$ | Amount of base fees pooled | - | The Execution-market component of the block's fee inflow $`R^{\text{block}}_s`$, less the share diverted to the proof of work reward pool, passed through in full to the block reward. |
| $`\hat{R}_{\mathrm{priority}}[s]`$ | Amount of priority fees paid to the block builder | - | Paid in full within the leader reward of the block, outside $`R^{\text{block}}_s`$. |

### Parameter Justification

We set $\phi=1/8$, which results in up to about a $\pm$12.5% increase or decrease in the fee at every block. This choice of parameter is made following empirical evidence on other protocols where it has worked sufficiently well, such as Ethereum (cf. [EIP 1559: A transaction fee market proposal](https://ethereum.github.io/abm1559/notebooks/eip1559.html)).

We set a value of $q=0.9$ as it robustly achieves the primary security goal of mitigating base fee manipulation while retaining sufficient market responsiveness. This setting heavily dampens the influence of any single block's gas usage on the new smoothed average to a mere 10%, making manipulation attacks prohibitively expensive for their limited impact. This is economically equivalent to a lookback period of approximately 19 blocks.

Furthermore, we set $`G_\text{max} = 3,196,459`$ Execution Gas units (cf as explained in [\[Overview\] Cryptoeconomics](overview-cryptoeconomics.md)), and $`G_\text{target} = 1,598,229`$ Execution Gas units. The 50% target creates a perfectly symmetrical buffer, giving the network equal capacity to elastically expand block sizes to absorb demand spikes or contract them during lulls. Any other value would create an asymmetric system, making it either too volatile and over-reactive to demand increases (e.g., a 75% target) or too sluggish to respond to periods of low activity. This rationale is also borrowed from Ethereums EIP-1559 (cf [EIP 1559: A transaction fee market proposal](https://ethereum.github.io/abm1559/notebooks/eip1559.html)) and is also used in ([Base Fee Manipulation In Ethereums EIP-1559 Transaction Fee Mechanism](https://arxiv.org/pdf/2304.11478)).

## Block Builder Mechanism: Block Construction

A rational, profit-maximizing block builder must follow this algorithm to construct a valid and optimal block $s$.

Algorithm Steps:

1. Fetch State: Retrieve the current base fee for the block to be built, $`b_{\mathrm{exec}}[s]`$.
2. Filter Mempool: From the set of all available transactions $`\mathcal{M}`$, create a candidate set $`\mathcal{M}'`$ containing only valid transactions where the user's Execution Gas price cap is sufficient to pay the base fee.

$$
\mathcal{M}' = \{\,t \in \mathcal{M} \mid c_t \ge b_{\mathrm{exec}}[s] \,\}
$$

3. Sort Candidates: Sort the valid transactions in $`\mathcal{M}'`$ in descending order of revenue
4. Greedy Inclusion: Initialize an empty block and a running total for Execution Gas used, current_block_gas = 0. Iterate through the sorted transactions and add them to the block one by one, as long as the block's total Execution Gas does not exceed the $`G_{\max}`$ limit and the transaction is valid in the state left by the previously selected transactions.

Pseudocode for Block Construction:

```python
def construct_block(mempool, base_fee, gt, G_max):
    # Step 2: Filter Mempool
    valid_txs = [tx for tx in mempool if tx.execution_gas_price >= base_fee]
    # Step 3: Sort Candidates by priority fee (descending)
    valid_txs.sort(key=lambda tx: tx.revenue, reverse=True)
    # Step 4: Greedy Inclusion
    block_txs = []
    current_block_gas = 0
    for tx in valid_txs:
        if current_block_gas + tx.gas_limit <= G_max and applies(tx, block_txs):
            block_txs.append(tx)
            current_block_gas += tx.gas_limit # Using gas_limit for packing
    return block_txs
```

`applies(tx, block_txs)` holds when `tx` is valid in the state left by the previously selected transactions, per [Block Proposal Validation](bedrock-block-construction.md#block-proposal-validation).

## On-Chain Rules: Fee Update and Revenue

After a block $s$ is executed and its total Execution Gas usage $G[s]$ is known, the protocol deterministically applies the following rules.

### Base Fee Update Rule

The base fee for the next block, $s+1$, is calculated based on the state of block $s$, with the $`q`$, $`\phi`$ and $`G_{\max}`$ of the era of the slot of block $s$ ([Era Parameters](bedrock-eras.md#era-parameters)).

1. Total Execution Gas Used: First, sum the actual Execution Gas consumed, $`g_t`$, for all transactions $t$ in the block $`\mathcal{B}_s`$: $`G[s] = \sum_{t \in \mathcal{B}_s} g_t`$.
2. Smoothed Average Update: Update the EMA of Execution Gas usage: $`G_{\mathrm{avg}}[s] = (1 - q) \cdot G[s] + q \cdot G_{\mathrm{avg}}[s-1]`$.
3. Next Base Fee Calculation: Update the base fee for block $s+1$: $`b_{\mathrm{exec}}[s+1] = b_{\mathrm{exec}}[s] \cdot \left(1 + \phi \cdot \frac{G_{\mathrm{avg}}[s] - G_{\mathrm{target}}}{G_{\mathrm{target}}}\right)`$.

Pseudocode for Base Fee Update:

Because base fee computation affects consensus state, the implementation must be fully deterministic across all nodes. For that reason, the normative implementation of the reward function should not rely on floating-point arithmetic, machine-dependent rounding behavior, or comparisons against machine epsilon. Earlier sections use real-valued formulas to explain the mechanism and its economic meaning, but the consensus rule itself should be defined only in terms of integer arithmetic.

The goal of this section is not to change the execution mechanism. It is only to restate the already-specified mechanism in a canonical deterministic form with explicit named constants. Therefore we provide here a reference implementation that uses unsigned integers to have a common reference.

First we rewrite, with $`q = q_n / q_d`$ and $`\phi = \phi_n / \phi_d`$ in whole numbers,

$$
\begin{align*}
G_{\mathrm{avg}}[s] &= (1 - q) \cdot G[s] + q \cdot G_{\mathrm{avg}}[s-1]= \frac{(q_d - q_n) \cdot G[s] + q_n \cdot G_\text{avg}[s-1]}{q_d}
\end{align*}
$$

$$
\begin{align*} b_\text{exec}[s+1] &= b_\text{exec}[s]\cdot \left( 1 + \phi \cdot \frac{G_\text{avg}[s] - G_\text{target}}{G_\text{target}} \right)\\
&=b_\text{exec}[s] \cdot \frac{(\phi_d - \phi_n) \cdot G_\text{target} + \phi_n \cdot G_\text{avg}[s]}{\phi_d \cdot G_\text{target}}
\end{align*}
$$

The integer base fee is obtained by rounding this quantity upwards, while the smoothed average $`G_\text{avg}[s]`$ is rounded downwards:

$$
b_\text{exec}[s+1] = \left\lceil b_\text{exec}[s] \cdot \frac{(\phi_d - \phi_n) \cdot G_\text{target} + \phi_n \cdot G_\text{avg}[s]}{\phi_d \cdot G_\text{target}} \right\rceil,\qquad G_\text{avg}[s] = \left\lfloor \frac{(q_d - q_n) \cdot G[s] + q_n \cdot G_\text{avg}[s-1]}{q_d} \right\rfloor
$$

And so we propose the following code reference:

```python
EMA_DENOMINATOR = 10  # denominator of q = 9/10
EMA_PREV_WEIGHT = 9  # numerator of q = 9/10
FEE_RATE_DENOMINATOR = 8  # denominator of phi = 1/8
FEE_RATE_NUMERATOR = 1  # numerator of phi = 1/8
G_MAX = 3_196_459
G_TARGET = G_MAX // 2

def ceil_div(numerator: int, denominator: int) -> int:
    return (numerator + denominator - 1) // denominator

def update_g_avg(prev_g_avg: int, block_gas_used: int) -> int:
    numerator = (EMA_DENOMINATOR - EMA_PREV_WEIGHT) * block_gas_used + EMA_PREV_WEIGHT * prev_g_avg
    return numerator // EMA_DENOMINATOR

def update_base_fee(base_fee: int, g_avg: int) -> int:
    numerator = base_fee * ((FEE_RATE_DENOMINATOR - FEE_RATE_NUMERATOR) * G_TARGET + FEE_RATE_NUMERATOR * g_avg)
    return ceil_div(numerator, FEE_RATE_DENOMINATOR * G_TARGET)
```

The two rounding directions are not interchangeable. The base fee is multiplied by a factor smaller than one whenever the smoothed average is below the target, so rounding it downwards would make 0 an absorbing state: a base fee of 1 would be mapped to 0 by the first downward update, and every subsequent update would keep it at 0, making execution permanently free. With upward rounding, an update lowers the base fee $`b_{\mathrm{exec}}[s]`$ by at most $`\lfloor \phi \cdot b_{\mathrm{exec}}[s] \rfloor`$. A base fee of $`\lceil 1/\phi \rceil - 1`$ or less is therefore never lowered, and a higher base fee never falls below $`\lceil 1/\phi \rceil - 1`$. At $`\phi = 1/8`$ this floor is 7. The smoothed average is a measurement rather than a price and is not subject to this failure mode, as it is additive and recovers from 0 as soon as demand resumes. Rounding it upwards would instead pin it at 1 once it has been positive, reporting residual demand on an idle network.

### Fee Distribution

For every transaction t, the effective priority fee is

$$
p_t = c_t - b_{\mathrm{exec}}[s].
$$

The final fee $`F_t`$ paid by the transaction $t$ is:

$$
F_t = g_t \,\cdot\bigl(b_{\mathrm{exec}}[s] + p_t\bigr)= g_t\cdot c_t
$$

Let the amount of Execution fee routed to the rewards pool in a block be:

$$
\hat{R}_{\mathrm{pooled}}(s)
= \sum_{t \in \mathcal{B}_s} \bigl(g_t \cdot b_{\mathrm{exec}}[s]\bigr).
$$

This pooled quantity, less the share diverted to the [Proof of Work Reward Pool](overview-cryptoeconomics.md#proof-of-work-reward-pool), is the Execution-market component of the fee inflow $`R^{\text{block}}_s`$ defined in [Block Rewards](block-rewards.md); Permanent Storage fees are the other component. It enters the block reward additively and in full, with no cap, no split and no excess capture, and it does not enter the computation of the released component $`\iota_s`$.

The priority fees of the block aggregate separately to

$$
\hat{R}_{\mathrm{priority}}(s)
= \sum_{t \in \mathcal{B}_s} \bigl(g_t \cdot p_t\bigr).
$$

This quantity is paid in full to the block builder within its leader reward ([Blend Service and Consensus Leaders](overview-cryptoeconomics.md#blend-service-and-consensus-leaders)) rather than routed to the rewards pool. It takes no Blend share and is not part of $`R^{\text{block}}_s`$. The two aggregates account for the block's total fees,

$$
\sum_{t \in \mathcal{B}_s} F_t = \hat{R}_{\mathrm{pooled}}(s) + \hat{R}_{\mathrm{priority}}(s).
$$
