# BLOCK-REWARDS

| Field | Value |
| --- | --- |
| Name | Block Rewards |
| Slug | 199 |
| Status | raw |
| Category | Standards Track |
| Editor | Frederico Teixeira <frederico@logos.co> |
| Contributors | Filip Dimitrijevic <filip@logos.co> |

<!-- timeline:start -->

## Timeline

- **2026-05-27** — [`b7602ed`](https://github.com/logos-co/logos-lips/blob/b7602ed8a225d41ca0bfaaa432524dc84d2ded7e/docs/blockchain/raw/block-rewards.md) — chore: move blockchain specs from notion to github

<!-- timeline:end -->

# Revisions History

| Version | Changes | Date |
| --- | --- | --- |
| 1.0.0 | Initial revision. | 2026-04-24 |
| 1.1.0 | Changing from burning/minting to pooling/distributing/releasing, removing $`S_{tge}`$ | 2026-08-25 |
| 1.2.0 | Count the proof of work reward pool as a fourth controlled stock, bound net circulating growth by the two stocks that drain, and state that the pooled fee is net of the share diverted to that pool | 2026-08-31 |
| 1.3.0 | Keep the reserve, the pool, the pending Blend share and the window of pooled fees as integer consensus state in LEPTA, the Blend rewards an epoch does not distribute returning to the pool, the release capped at the reserve balance, with the integer reference averaging the pooled fees over the 120-block window as the reward equation does. Redraw the system design and project the circulating supply over 10 years with a per-block simulation | 2026-10-07 |
| 1.4.0 | Computed the reward in exact integers and named the Blend share, the era and the stake it reads ([Bedrock Eras](bedrock-eras.md)) | 2026-11-05 |
| 1.4.1 | Links to Block Construction point to `bedrock-block-construction.md` and links to the Cryptarchia Protocol to `cryptarchia-protocol.md` | 2026-11-25 |
| 1.4.2 | Count every amount in LEPTA, which scales three constants of the integer rule by $`10^{9}`$ | 2026-12-02 |
| 1.5.0 | The window of pooled fees holds the $`T`$ of the era of the block: an era that shrinks $`T`$ drops the oldest blocks, and one that grows it starts the window over | 2026-12-18 |
| 1.6.0 | Block reward redefined as $`R_t = R^{\text{block}}_t + A_t c`$. Fee cap, fee split and excess capture removed; the reserve throttle removed and replaced by a solvency clamp. | 2026-12-28 |

> Disclaimer:
> This material, including any linked pages or documents, is provided for informational purposes only. It does not constitute investment advice, a solicitation, or an offer to buy or sell any securities, tokens, or other financial instruments, nor should it be construed as legal, financial, or tax advice.
>
> All information regarding project details, token design, distribution mechanisms, technical parameters, and any forward-looking statements is preliminary and subject to change without notice. No representations or warranties are made as to the completeness or accuracy of the information herein. 
>
> Nothing in this material should be relied upon for investment or business decisions. Recipients of this information assume all risks associated with its use and are responsible for seeking independent professional advice regarding any actions based on it.

# Introduction

This document specifies the block reward mechanism of Logos Blockchain: the amount of tokens paid at each block, the source of those tokens, and the state transitions the mechanism applies to the token stocks it controls.

The objective is a block reward that pays for consensus security while the network is establishing it, and that hands the job to transaction fees as the network grows into them. The mechanism must remain defined when the pre-allocated reserve is close to exhausted while the security target is still unmet.

The design holds the token supply fixed. Block rewards are not minted. The fee component is recycled from the fees the block itself collected, the released component is drawn from a reserve allocated at genesis out of the hard cap, and the stocks the mechanism moves tokens between sum to a constant at every block. Emission into circulation is bounded per block and per year, in every state and at any fee level.

The released component is anchored to one measured indicator, the inferred total stake, compared against a target. Fee revenue passes through the mechanism to the recipients without altering it, and the reserve balance enters only at the solvency boundary, where it bounds what can be released.

Fee computation and stake inference are out of scope. Refer to [Execution Market](execution-market.md) and [Storage Markets](storage-markets.md) for the fee amount, and to [Total Stake Inference](cryptarchia-total-stake-inference.md) for the stake estimate. Distribution to individual recipients is also out of scope. The leader of a block receives its share of the reward, with the tips of the block, in the block itself, as specified in [Block Execution](bedrock-block-construction.md#block-execution). The Blend service is paid its share of the rewards of an epoch at the first block of the epoch after next, as specified in [Blend Protocol](blend-protocol.md) and [Service Reward Distribution Protocol](bedrock-service-reward-distribution.md). This document defines the amount of the block reward, its split between the two recipient classes, and the stocks that hold it until it is paid. The Execution market tips are outside that amount. They are paid in full to the leader of the block, within its leader reward, as specified in [Blend Service and Consensus Leaders](overview-cryptoeconomics.md#blend-service-and-consensus-leaders).

The properties this mechanism satisfies, its behaviour across the range of its state variables, the incentives it creates, its failure modes, and the trade-offs taken are derived in [RFC-430](rfc/RFC-430-block-rewards-pay-fees-in-full-and-release-from-the-reserve.md#derivations). Results proved there are referenced from this document by the labels P for derived properties, S for scenarios, I for incentive results, and F for failure modes.

# Overview

## Terminology

The word "reward" denotes three distinct quantities in this document. Each is named explicitly wherever it appears to avoid misinterpretation.

The three quantities are the block reward $`R_t`$, the block fees $`R^{\text{block}}_t`$ and the released rewards $`\iota_t`$, defined in [Notation](#notation).

$$
R_t = R^{\text{block}}_t + \iota_t.
$$

The distinction is economic, and it is also a difference in provenance. Block fees move from circulation into the rewards pool directly, recycling tokens the block itself collected. Released rewards move from the reserve pool into the rewards pool, drawing down an allocation made at genesis and expanding the circulating supply. The two components arrive at the same destination along different edges, as Figure 1 shows.

Neither component creates tokens, which is why [Derived Property P1](rfc/RFC-430-block-rewards-pay-fees-in-full-and-release-from-the-reserve.md#p1-conservation) holds.

Two neighbouring terms are not rewards:

* The **reserve pool** $`B_t`$ is the account that funds released rewards. It is allocated at genesis and has exactly one outflow, $`\iota_t`$. Its only inflow is the Blend rewards an epoch does not distribute, which return to it. It receives no fee directly.
* The **rewards pool** $`P_t`$ is the account that receives both components of $`R_t`$. It pays them out in the same block, the leader share to the leader of the block and the Blend share to $`E_t`$, so its balance is zero between blocks.

## Key Principles

Four architectural constraints of Logos Blockchain determine the shape of the mechanism.

- **Unlinkability.** The leader reward of a block is paid in the block as a note under a public key the leader keeps private, and spending the note does not reveal it. A block reward therefore cannot be assigned to an identified proposer.
- **Fee pooling.** Execution base fees and Permanent Storage fees are routed to a protocol rewards pool, less the share diverted to the [Proof of Work Reward Pool](overview-cryptoeconomics.md#proof-of-work-reward-pool), rather than paid directly to a proposer. Each block pays the fees it pools back in full, within its block reward.
- **Global metrics.** The block reward is a function of network-wide state observable at block production time, not of proposer-local or single-transaction data.
- **Epoch settlement.** Block rewards are computed per block. The leader share is paid in the block itself and the Blend share per epoch. An epoch is a fixed interval of slots, so the number of blocks in it is not known in advance. The Blend share accrues over the blocks whose slot falls in the epoch and is paid at the first block of the epoch after next.

The Blend share is therefore an obligation accrued at block time and discharged at epoch time. The two schedules are distinct and the specification treats them separately.

## Requirements

The mechanism is specified to satisfy the following requirements. Each is discharged by a numbered result in [RFC-430](rfc/RFC-430-block-rewards-pay-fees-in-full-and-release-from-the-reserve.md#derivations). The requirement is normative here; the proof that the mechanism meets it is in that RFC.

| | Requirement | Discharged by |
| --- | --- | --- |
| R1 | The token supply is fixed. The mechanism never mints. The stocks it controls are conserved under every state transition. | [Derived Property P1](rfc/RFC-430-block-rewards-pay-fees-in-full-and-release-from-the-reserve.md#p1-conservation) |
| R2 | The released component responds to measured network state instead of elapsed time. A larger deviation of the key performance indicator from its target produces a larger draw on the pre-allocated reserve. | [Key Performance Indicator](#key-performance-indicator), [Security Controller](#security-controller) |
| R3 | Released rewards are strictly positive whenever the security shortfall is positive **and the reserve is non-empty**. | [Derived Property P3](rfc/RFC-430-block-rewards-pay-fees-in-full-and-release-from-the-reserve.md#p3-block-reward-bounds-and-monotonicity), scoped by [Derived Property P7](rfc/RFC-430-block-rewards-pay-fees-in-full-and-release-from-the-reserve.md#p7-the-reserve-reaches-zero-in-finite-time) |
| R4 | The block reward is a continuous function of the state. No threshold produces a jump in the amount paid. | [Derived Property P6](rfc/RFC-430-block-rewards-pay-fees-in-full-and-release-from-the-reserve.md#p6-the-reserve-pool-covers-every-released-reward) |
| R5 | Gross emission into circulation is bounded per block and per year, in every state, independently of fee revenue. | [Derived Property P3](rfc/RFC-430-block-rewards-pay-fees-in-full-and-release-from-the-reserve.md#p3-block-reward-bounds-and-monotonicity) |
| R6 | No stock accumulates without a release rule. The fees of a block are paid out in its block reward, and the Blend rewards an epoch does not distribute return to the reserve. | [Derived Property P2](rfc/RFC-430-block-rewards-pay-fees-in-full-and-release-from-the-reserve.md#p2-the-blend-share-accrues-within-an-epoch-and-closes-at-the-next) |
| R7 | No participant profits from inflating the fees in a block. | [Incentive Analysis I1](rfc/RFC-430-block-rewards-pay-fees-in-full-and-release-from-the-reserve.md#i1-inflating-fees-is-not-profitable-but-its-effect-is-unbounded) |
| R8 | The consensus rule is integer-valued and deterministic across nodes. | [Deterministic Implementation](#deterministic-implementation) |
| R9 | The leader share is paid in the block that accrues it. The Blend share accrued over an epoch is closed in full at the first block of the next epoch, and the pending Blend share retains no balance across epochs. | [Derived Property P2](rfc/RFC-430-block-rewards-pay-fees-in-full-and-release-from-the-reserve.md#p2-the-blend-share-accrues-within-an-epoch-and-closes-at-the-next) |

R3 holds only over a bounded horizon. The reserve receives nothing but the Blend rewards an epoch does not distribute, so a shortfall that persists long enough exhausts it, and the released component is from then on limited to those returns. R3 is therefore a statement about the reserve's lifetime, not about all future states.

R9 separates accrual from payment. Without it the pending Blend share would be a free variable and the conservation argument would not close at any single point in time.

## High-level System Design

The mechanism controls four token stocks:

* the circulating supply $`S_t`$,
* a reserve pool $`B_t`$ allocated at genesis,
* a rewards pool $`P_t`$ that receives the two components of the block reward and pays them out, and
* the Blend share $`E_t`$ of the rewards, which waits to be paid.

Every block, the block's Execution base fees and Permanent Storage fees, net of the proof of work share, move in full from circulation into the rewards pool. The reserve pool releases $`\iota_t`$ into the rewards pool. The sum of the two is the block reward. The leader share of it is paid in the same block, and the Blend share waits in $`E_t`$. At the first block of each epoch, the Blend reward of the epoch before the previous one is paid to the Blend nodes, and what it does not distribute returns to the reserve pool. These are the only flows this mechanism applies, so $`S_t + P_t + B_t + E_t`$ is invariant under them. The Execution market tips move along a separate edge, from the payer to the leader of the block.

The [Proof of Work Reward Pool](overview-cryptoeconomics.md#proof-of-work-reward-pool) $`W_t`$ is a further stock, fed by the share of the fees diverted before they reach the rewards pool and drained by claims. It takes no part in the computation of the block reward.

```mermaid
flowchart LR
    S["Circulating supply<br/>S_t"]
    B["Reserve pool<br/>B_t"]
    P["Rewards pool<br/>P_t"]
    E["Blend share<br/>E_t"]
    W["Proof of work<br/>reward pool W_t"]
    S -->|"1. block fees"| P
    B -->|"2. released rewards"| P
    P -->|"3. leader share"| S
    P -->|"4. Blend share"| E
    E -->|"5. Blend reward notes"| S
    E -->|"6. not distributed"| B
    S -.->|"diverted share of the fees"| W
    W -.->|"claims"| S
```

> <sub>Figure 1. Token flows. Every edge is a transfer between existing stocks. Flows 1 to 4 occur at every block; flows 5 and 6 occur only at the first block of an epoch, before the others. The dashed flows belong to the proof of work reward pool.</sub>

The amount accrued at block $`t`$ is

$$
R_t = R^{\text{block}}_t + A_t \cdot c ,
$$

the block's fees, net of the proof of work share and otherwise in full, plus a release from the reserve sized only by the security state:

- $`c = I_{max} S_{cap} \Delta_t / f`$ is the per-block release cap. It is the maximum draw on the reserve in one block, and it annualizes to $`I_{max} S_{cap}`$.
- $`A_t \in [0,1]`$ is the security controller. It responds to the shortfall of inferred total stake against target and to nothing else.

The two components are independent. Fees do not displace the release, and the release does not depend on fees. The mechanism is a fee pass-through plus a stake-driven subsidy.

# Protocol

## Notation

| Symbol | Definition |
| --- | --- |
| $`R_t`$ | The block reward: the total amount accrued at block $`t`$. The outcome of the mechanism, and the sum of $`R^{\text{block}}_t`$ and $`\iota_t`$. |
| $`R^{\text{block}}_t`$ | The block fees: the Execution base fees and Permanent Storage fees collected in block $`t`$, net of the share diverted to the [Proof of Work Reward Pool](overview-cryptoeconomics.md#proof-of-work-reward-pool), passed through in full. Execution market tips are excluded. |
| $`\iota_t`$ | The released rewards: the part drawn from the reserve pool, which is allocated at genesis out of the hard cap. |
| $`S_t`$ | The circulating supply. |
| $`B_t`$ | The reserve pool balance. It funds every released reward and receives only the Blend rewards an epoch does not distribute. |
| $`P_t`$ | The rewards pool balance. It receives both components of the block reward and pays them out in the same block. |
| $`E_t`$ | The Blend share of the rewards that waits to be paid: `blend_rewards_pending` for the current epoch and `blend_rewards_closed` for the last closed one, together. |
| $`W_t`$ | The balance of the proof of work reward pool. |
| $`D_t`$ | The inferred total stake $`D`$ of the epoch of the slot of block $`t`$ ([Epoch State](cryptarchia-protocol.md#epoch-state)), the key performance indicator. |
| $`S_{cap}`$ | The maximum allowable token supply (hard cap). |
| $`\Delta_t`$ | The fraction of a year in one time step. |
| $`f`$ | The average number of block proposals within $`\Delta_t`$. |
| $`\ell`$ | The number of slots in an epoch, fixed by consensus. |
| $`L`$ | The expected number of blocks in an epoch. |
| $`I_{max}`$ | The maximum annual release rate, expressed as a fraction of $`S_{cap}`$. |
| $`Y`$ | The lifetime, in years, of the reserve at release rate $`I_{max}`$. |
| $`D_{target}`$ | The target inferred total stake. |
| $`\Lambda`$ | The stake shortfall at which the security controller saturates, in tokens. Equivalently $`\delta^\ast = \Lambda / D_{target}`$, the same threshold as a normalized deviation. |
| $`B_0`$ | The initial reserve $`I_{max} \cdot S_{cap} \cdot Y`$, allocated at genesis from $`S_{cap}`$. |
| $`c`$ | The per-block release cap, in tokens. The maximum draw on the reserve in one block. |
| $`e`$ | The epoch index. The blocks of epoch $`e`$ are those with $`\varepsilon_t = e`$. |
| $`\sigma_t`$, $`\varepsilon_t`$ | The slot of block $`t`$ and its epoch, $`\varepsilon_t = \lfloor \sigma_t / \ell \rfloor`$ while no era changes $`\ell`$, and `epoch_of_slot` of [Era Boundaries](bedrock-eras.md#era-boundaries) in general. Epochs are numbered as in [Cryptarchia](cryptarchia-protocol.md#epoch), from $`0`$ at genesis. |
| $`\theta_t`$, $`\theta_{target}`$ | The security level $`D_t / S_{cap}`$ and its target $`D_{target} / S_{cap}`$. |
| $`\delta_t`$ | The normalized deviation of the key performance indicator from its target. |
| $`A_t \in [0,1]`$ | The security controller. |
| $`\Pi_e`$ | The epoch settlement amount: the Blend share of the rewards of epoch $`e`$, closed at the first block after epoch $`e`$ ends. |
| $`a_t`$ | The security controller scaled by $`M`$ in the integer rule. |
| $`c^{\ast}`$, $`\Lambda^{\ast}`$, $`M`$, $`d`$ | The integer counterparts of $`c`$ and $`\Lambda`$, the fixed-point scale, and the decimal places of the LOGOS, whose base unit is the [LEPTON](overview-cryptoeconomics.md#token-units-and-precision). Values are in [Parameters](#parameters). |

Consensus state read by this mechanism is $`(B_{t-1}, D_t, R^{\text{block}}_t)`$ to compute the block reward, and $`E_{t-1}`$ and the slots of the block and its parent to accrue and settle it. No window or fee history is required, so an era change has no window to resize.

## Parameters

| Symbol | Definition | Value | Basis |
| --- | --- | --- | --- |
| $`S_{cap}`$ | Maximum token supply | $`10^{10}`$ LOGOS | Hard cap. Bounded above by [Token Units and Precision](overview-cryptoeconomics.md#token-units-and-precision). |
| $`I_{max}`$ | Maximum annual release rate | $`1\%`$ | Sets the release-funded yield floor over the saturated region at $`I_{max} S_{cap} / (D_{target} - \Lambda) = 4.0\%`$, and the reserve at $`B_0 = I_{max} S_{cap} Y`$. See [Parameter rationale](rfc/RFC-430-block-rewards-pay-fees-in-full-and-release-from-the-reserve.md#parameter-rationale). |
| $`Y`$ | Reserve lifetime at $`I_{max}`$ | $`10`$ years | Sets $`B_0 = 10^9`$ LOGOS, $`10\%`$ of $`S_{cap}`$. A lower bound: under a saturated controller the reserve lasts $`Y`$ calendar years regardless of fee revenue, and longer by the Blend rewards that return to it. |
| $`\Delta_t`$ | Time step | $`1/(365 \cdot 2880)`$ | One block every 30 seconds. |
| $`f`$ | Block proposals per time step | $`1`$ | $`\Delta_t`$ chosen so $`f = 1`$. |
| $`c`$ | Per-block release cap | $`62500/657 \approx 95.129`$ LOGOS | Derived from the four rows above. |
| $`D_{target}`$ | Target inferred total stake | $`3 \cdot 10^9`$ LOGOS | $`\theta_{target} = 30\%`$. See [Parameter rationale](rfc/RFC-430-block-rewards-pay-fees-in-full-and-release-from-the-reserve.md#parameter-rationale). |
| $`\Lambda`$ | Stake shortfall at controller saturation | $`5 \cdot 10^8`$ LOGOS | Equivalently $`\delta^\ast = \Lambda / D_{target} = I_{max} / \alpha_d = 1/6`$, so $`A_t = 1`$ below $`\theta = 25\%`$ and the proportional band runs from there to $`30\%`$. Jointly with $`I_{max}`$ it fixes the release-funded yield floor, since the base at saturation is $`D_{target} - \Lambda`$. |
| $`\alpha_d`$ | Control responsiveness to the stake deviation | $`3/50`$ | $`I_{max} / \delta^\ast`$, the form in which an era record carries $`\Lambda = D_{target} \cdot I_{max} / \alpha_d`$. See [Deterministic Implementation](#deterministic-implementation). |
| $`\ell`$ | Slots per epoch | $`648000`$ | The Cryptarchia epoch length, $`7.5`$ days at one slot per second. See [Epoch Schedule](cryptarchia-protocol.md#epoch-schedule). Epochs are counted in slots because the number of blocks in an epoch is random. |
| $`L`$ | Expected blocks per epoch | $`21600`$ | $`\ell`$ divided by $`30`$, one block per $`30`$ slots in expectation. It is not a protocol input. Sets the expected reserve-funded part of the Blend share of an epoch at $`\frac{3}{5} L c = 1.233 \cdot 10^6`$ LOGOS, $`0.012\%`$ of $`S_{cap}`$. A chain holds at most one block per slot, so this part cannot exceed $`\frac{3}{5} \ell c = 3.699 \cdot 10^7`$ LOGOS, $`0.37\%`$ of $`S_{cap}`$. $`E_t`$ holds the Blend share of at most two epochs. Its fee-funded part is unbounded by the protocol. |
| $`d`$ | Decimal places of the LOGOS | $`9`$ | $`1`$ LOGOS $`= 10^{d}`$ LEPTA, as defined in [Token Units and Precision](overview-cryptoeconomics.md#token-units-and-precision). |
| $`M`$ | Fixed-point scale of the controller | $`2^{32}`$ | Scale of $`a_t`$ in the integer rule. |
| $`c^{\ast}`$ | Per-block release cap in LEPTA | $`\lfloor 62500 \cdot 10^{d} / 657 \rfloor`$ | Replaces the exact rational $`c`$. The truncation is below one LEPTON, that is $`10^{-9}`$ LOGOS. |
| $`\Lambda^{\ast}`$ | Stake shortfall at controller saturation in LEPTA | $`5 \cdot 10^{8} \cdot 10^{d}`$ | Replaces $`\Lambda`$. |
| $`3/5`$ | Blend share of the block reward | $`6/10`$ | `BLEND_SHARE_NUMERATOR` over `BLEND_SHARE_DENOMINATOR`. The leader receives the other $`40\%`$. See [Blend Service and Consensus Leaders](overview-cryptoeconomics.md#blend-service-and-consensus-leaders). |

Under a leader lottery each slot is occupied with probability $`1/30`$, so the realized block count in an epoch is a random variable with expected value $`L`$. The epoch is fixed at $`\ell`$ slots and does not stretch or shrink with the count. The Blend share accrues per block, so the amount settled for an epoch scales with the realized count. The annualized figures in this document assume the expected rate.

## Key Performance Indicator

The mechanism uses the inferred total stake as a key performance indicator. It is measured at block production time, compared against a target, and the deviation drives the reserve release.

### Definition

$`D_t`$ denotes the inferred total stake, and $`D_{target}`$ the level considered secure. Refer to [Total Stake Inference](cryptarchia-total-stake-inference.md) for how $`D_t`$ is estimated from the observed rate of occupied slots.

Given the privacy properties of Logos Blockchain, individual stake is not observable, and given a known maximum supply, the inferred total stake is the available indicator of the system's security. The security level is

$$
\theta_t = \frac{D_t}{S_{cap}}, \qquad \theta_{target} = \frac{D_{target}}{S_{cap}} .
$$

### Deviation from Target

The mechanism responds to the deviation of the indicator from its target, normalized by the target:

$$
\delta_t = \frac{D_{target} - D_t}{D_{target}} = 1 - \frac{\theta_t}{\theta_{target}} \;\in\; (-\infty, \, 1] .
$$

- $`\delta_t > 0`$: stake below target. Released rewards are positive, in proportion to $`\delta_t`$.
- $`\delta_t = 0`$: stake at target. Nothing is released.
- $`\delta_t < 0`$: stake above target. Nothing is released.

At genesis $`D_t`$ is small against the target, so $`\delta_t \rightarrow 1`$ and the response is maximal. As participation grows, $`\delta_t`$ falls toward zero and the block reward converges on the block's fees.

The loop is closed: a larger deviation raises the block reward, a higher block reward raises the staking yield, and a higher yield attracts stake, which reduces the deviation. Fee revenue reinforces the same loop from the other side, since it adds to the yield without displacing the release.

## Security Controller

The controller is the normalized deviation of the key performance indicator, saturated at a threshold $`\delta^\ast`$ and clamped below at zero:

$$
A_t = \min \left\lbrace 1, \; \max \left\lbrace 0, \; \frac{\delta_t}{\delta^\ast} \right\rbrace \right\rbrace , \qquad \delta^\ast = \frac{\Lambda}{D_{target}} .
$$

$`\delta^\ast`$ is the deviation at which the response saturates and $`\Lambda`$ is the same threshold expressed in tokens. The two are one parameter in two units. Substituting $`\delta_t`$ gives the form used by the consensus rule, in which no division by $`D_{target}`$ appears:

$$
A_t = \min \lbrace \Lambda, \; \max \lbrace 0, \; \frac{D_{target} - D_t}{\Lambda} \rbrace \rbrace.
$$

Both forms are equivalent. The second is normative for implementation because $`\Lambda`$ is measured in tokens and can be compared directly against the stake shortfall.

The controller is piecewise linear in the indicator:

- $`\delta_t \le 0`$, that is $`D_t \ge D_{target}`$, implies $`A_t = 0`$. Stake is at or above target and no release is warranted.
- $`\delta_t \ge \delta^\ast`$, that is $`D_t \le D_{target} - \Lambda`$, implies $`A_t = 1`$. The deviation is at or beyond saturation and the release is maximal.
- Between the two, $`A_t`$ interpolates linearly, so the response is proportional to the measured deviation over the interval $`(0, \delta^\ast)`$.

$`\delta^\ast`$ therefore fixes the width of the proportional band. At $`\delta^\ast = 1/6`$ the band runs from $`\theta = 25\%`$ to $`\theta = 30\%`$, and $`A_t`$ is saturated below it.

## Block Rewards

The block reward is the block's fees plus a release from the reserve:

$$
\begin{equation}
R_t = R^{\text{block}}_t + A_t \cdot c .
\end{equation}
$$

The two terms are independent. The first is a pass-through of value the block already collected; the second is a subsidy sized only by how far the inferred total stake sits below target. Neither scales the other.

$$
\begin{equation}
\iota_t = \min \lbrace A_t \cdot c, \; B_{t-1} \rbrace , \qquad R_t = R^{\text{block}}_t + \iota_t .
\end{equation}
$$

The clamp against $`B_{t-1}`$ is the solvency boundary: a release cannot exceed what the reserve holds. At a block that opens an epoch, $`B_{t-1}`$ includes the Blend rewards that return to the reserve in that block, since that flow is applied first.

The clamp preserves R4. $`\min`$ of two continuous functions is continuous, so $`R_t`$ is continuous in $`D_t`$, in $`R^{\text{block}}_t`$ and in $`B_{t-1}`$, and no threshold produces a jump in the amount paid. Exhaustion is not asymptotic under the clamp: the reserve can reach zero exactly, in finite time, and the release stops there.

Bounds follow directly:

$$
R^{\text{block}}_t \;\le\; R_t \;\le\; R^{\text{block}}_t + c .
$$

Once the reserve is depleted, $`\iota_t = 0`$ and the reward reduces to the block's fees. The cap on $`\iota_t`$ makes the reserve last at least $`Y`$ years, and longer whenever $`A_t \lt 1`$.

## Accounting

### Stock accounting

Two flows enter the rewards pool at every block. They are independent, and the order in which a node applies them does not matter.

$$
\text{1. Block fees:} \quad R^{\text{block}}_t: \; S_t \rightarrow P_t , \qquad
\text{2. Released rewards:} \quad \iota_t: \; B_t \rightarrow P_t .
$$

The pool pays their sum, the block reward $`R_t`$, out in the same block. The leader share is $`40\%`$ of it, rounded down, and is paid in the block itself. The Blend share is the remainder, about $`60\%`$, and waits in $`E_t`$, so the two shares add up to the block reward.

With $`S_t`$ the circulating supply, counting the Blend share of the rewards as paid at once (its delay is covered below), the stocks evolve as

$$
S_t = S_{t-1} - R^{\text{block}}_t + R_t , \qquad
P_t = P_{t-1} + R^{\text{block}}_t + \iota_t - R_t , \qquad
B_t = B_{t-1} - \iota_t .
$$

The first reduces to $`S_t = S_{t-1} + \iota_t`$ and the second to $`P_t = P_{t-1} = 0`$. The reserve falls with each release and rises only by the Blend rewards an epoch does not distribute.

The controlled total $`S_t + P_t + B_t`$ is constant. A reserve release moves tokens from $`B_t`$ into circulation, and a fee leaves circulation and returns to it within the block reward. Circulating supply $`S_t`$ rises as the reserve drains, and no fee level contracts it.

The [Proof of Work Reward Pool](overview-cryptoeconomics.md#proof-of-work-reward-pool) is a stock of the same kind, holding tokens allocated at genesis and topped up by the share of the fees diverted before they reach $`P_t`$, and paying them into circulation as claims are made. It joins the controlled total, which is $`S_t + P_t + B_t + W_t`$, writing $`W_t`$ for this pool, and is constant for the same reason: every movement is between stocks. Its flows, and the Execution market tips, which leave circulation and return to it in the same block, are left out of the equations above. Net circulating growth over the reserve's life is bounded by $`B_0 + W_0`$, the two stocks that begin full and drain into circulation. The Blend share of a block reward waits in a stock of the same kind, `blend_rewards_pending` and then `blend_rewards_closed`, together written $`E_t`$, until the epoch it is paid in: at a block, circulation gains only the leader share of $`R_t`$ and $`E_t`$ the rest, and the Blend reward notes later move it into circulation, what they do not use returning to $`B_t`$. The controlled total is therefore $`S_t + P_t + B_t + W_t + E_t`$, constant since every movement is between stocks. $`S_t`$ counts the outputs of an `SDP_WITHDRAW` from the withdrawal on, although they reach the ledger note set when the declaration is removed.

Each account has one role. The reserve pool funds released rewards and nothing else; no fee is routed to it. The rewards pool receives both components of the block reward and pays them out in the same block. $`E_t`$ holds the Blend share of the rewards until the Blend nodes are paid.

The only debit from the reserve pool is $`\iota_t`$, and the clamp in equation (2) bounds it by $`B_{t-1}`$ unconditionally, so $`B_t \ge 0`$ holds at every block. The release does not depend on the order of the flows of the block.

R6 is satisfied trivially. The rewards pool is emptied by every block. $`E_t`$ is paid out epoch by epoch, and what an epoch does not distribute returns to the reserve pool, from which the release rule draws. There is no stock in which value can build up without a release rule.

### Epoch settlement

The epoch of a block is fixed by its slot, $`\varepsilon_t = \lfloor \sigma_t / \ell \rfloor`$. Membership is therefore known from the block header alone and does not depend on how many blocks the epoch holds.

The leader share takes no part in the settlement. The leader of a block receives it in the block itself, together with the Execution market tips of the block, as a single note ([Block Execution](bedrock-block-construction.md#block-execution)). Only the Blend share is settled per epoch.

The last block of an epoch cannot be recognized when it is produced, because whether another block follows depends on slots not yet elapsed. Settlement runs instead at the first block of the next epoch. Before that block's reward accrues, it applies in this order:

1. The Blend reward of the epoch before the previous one is paid from `blend_rewards_closed` ([Service Reward Distribution Protocol](bedrock-service-reward-distribution.md)). What it does not distribute, when no reward is calculated or as the remainder of the division among the nodes, returns to `rewards_reserve`.
2. `blend_rewards_pending` moves into `blend_rewards_closed` and is reset to `0`.

The amount that moves in the second step is the Blend share accrued over the epoch that ended,

$$
\Pi_e = \sum_{t \,:\, \varepsilon_t = e} \left( R_t - \left\lfloor \frac{2 \, R_t}{5} \right\rfloor \right) .
$$

An epoch with no block accrues nothing. The epoch before it settles at the next block, in whichever epoch that block falls.

## Deterministic Implementation

Block rewards affect consensus state, so the normative rule is defined in integer arithmetic. Every amount in this section is a count of LEPTA, $`1`$ LOGOS $`= 10^{d}`$ LEPTA with $`d = 9`$, as defined in [Token Units and Precision](overview-cryptoeconomics.md#token-units-and-precision). No floating point, no machine-epsilon comparison, and no rounding-mode dependence appears in the rule. This discharges R8.

### State

The reserve balance `rewards_reserve`, the pool balance `rewards_pool`, the Blend share of the last closed epoch `blend_rewards_closed` and the Blend share of the current epoch `blend_rewards_pending` are consensus state, set at Genesis to $`B_0 = 10^{18}`$, $`0`$, $`0`$ and $`0`$. They hold $`B_t`$, $`P_t`$ and, together, $`E_t`$. The proof of work reward pool $`W_t`$ is `pow_reward_pool`, specified in [Proof of Work](proof-of-work.md#reward-pool).

No history of the pooled fees is kept: every block pays its pooled fees out in full, so `rewards_pool` is `0` between blocks.

### Rule

$$
a_t = \left\lfloor \frac{\min \lbrace \Lambda^{\ast}, \; \max \lbrace 0, \; D_{target} - D_t \rbrace \rbrace \cdot M}{\Lambda^{\ast}} \right\rfloor ,
$$

$$
\iota_t = \min \left\lbrace \left\lfloor \frac{a_t \cdot c^{\ast}}{M} \right\rfloor, \; B_{t-1} \right\rbrace , \qquad
R_t = R^{\text{block}}_t + \iota_t .
$$

The leader share is $`\left\lfloor \frac{2 R_t}{5} \right\rfloor`$ and the Blend share is the rest of $`R_t`$.

The clamp against $`B_{t-1}`$ is applied after the multiplication and floor, on a quantity already bounded by $`c^{\ast}`$, so it cannot overflow.

### Bit width

Any change to $`\Lambda`$ or $`M`$ must preserve

$$
\max \lbrace \Lambda^{\ast} M, \; M c^{\ast} \rbrace < 2^{127} ,
$$

so that every intermediate fits in an `int128`. At the adopted parameters the largest is $`\Lambda^{\ast} M = 2.15 \cdot 10^{27}`$.

The stocks are sized against the conservation bound $`P_t \le S_{cap}^{\ast} = 10^{19}`$ LEPTA, not against the reserve-funded part. $`10^{19} < 2^{64}`$, so each stock fits in a `TokenValue`. [Derived Property P10](rfc/RFC-430-block-rewards-pay-fees-in-full-and-release-from-the-reserve.md#p10-integer-arithmetic-bounds) discusses the widths.

### Reference

```python
LEPTA_PER_LOGOS: int128 = 10**9

CAP: int128 = 62_500 * LEPTA_PER_LOGOS // 657            # c*
LAMBDA: int128 = 500_000_000 * LEPTA_PER_LOGOS           # Lambda*
STAKE_TARGET: int128 = 3_000_000_000 * LEPTA_PER_LOGOS   # D_target
M: int128 = 1 << 32                      # fixed-point scale of the controller
BLEND_SHARE_NUMERATOR: int128 = 6        # numerator of the Blend nodes' share of a reward
BLEND_SHARE_DENOMINATOR: int128 = 10     # denominator of the Blend nodes' share of a reward


def released(total_stake: TokenValue, reserve: TokenValue) -> TokenValue:
    # A_t * c, clamped by the reserve balance. a is the security controller, scaled by M.
    shortfall: int128 = min(max(STAKE_TARGET - total_stake, 0), LAMBDA)
    a: int128 = shortfall * M // LAMBDA

    # the release cannot exceed what the reserve still holds
    return TokenValue(min(a * CAP // M, reserve))


def block_reward(total_stake: TokenValue, pooled_fees: TokenValue,
                 reserve: TokenValue) -> tuple[TokenValue, TokenValue]:
    # pooled_fees is the pooled fees of the block. Returns the reserve release and the
    # pool payout of the block, whose sum is the block reward. The fees are paid in full.
    return released(total_stake, reserve), pooled_fees
```

When the leader reward of a block is computed ([Block Execution](bedrock-block-construction.md#block-execution)), the reserve pays $`\iota_t`$ into the pool, the pool receives the pooled fees of the block and pays the block reward, the Blend share of the reward waits to be paid, and the proof of work share of the fees of the block is credited to the [Proof of Work Reward Pool](proof-of-work.md#reward-pool):

```python
# pooled_fees is R^block_t, the pooled fees of the block, and total_stake is D_t
pow_share: int128 = get_pow_pool_refill(block)
pooled_fees = get_collected_fees(block) - pow_share
release, payout = block_reward(total_stake, pooled_fees, rewards_reserve)
rewards_reserve -= release
rewards_pool += pooled_fees + release
rewards_pool -= payout + release
blend_rewards_pending += release + payout - leader_share(block)
pow_reward_pool += pow_share
```

`leader_share`, `get_collected_fees` and `get_pow_pool_refill` are defined in [Blend Service and Consensus Leaders](overview-cryptoeconomics.md#blend-service-and-consensus-leaders) and [Proof of Work Reward Pool](overview-cryptoeconomics.md#proof-of-work-reward-pool). `get_block_rewards(b)` is `release + payout`, the sum of the two values `block_reward` returns in the update of the block `b` above. The leader reward is `leader_share(b)` plus the Execution market tips of the block. At the first block of an epoch, the steps of [Epoch settlement](#epoch-settlement) run before this update.

### Era constants

The rule uses the constants of the era of the block's slot. `total_stake` is the inferred total stake $`D`$ of the epoch of that slot ([Epoch State](cryptarchia-protocol.md#epoch-state)). The constants derive from $`S_{cap}`$ and the `block_rewards` parameters of the era ([Era Parameters](bedrock-eras.md#era-parameters)), with $`\Delta_t`$ the `slot_duration_in_seconds` of the era over its `slot_activation_coeff`, in years of 365 days, and $`f = 1`$. Each is rounded down:

- `STAKE_TARGET` is $`D_{target}`$, that is `stake_target` times $`S_{cap}`$.
- `LAMBDA` is $`D_{target} \cdot I_{max} / \alpha_d`$, with $`I_{max}`$ the `max_emission_rate` and $`\alpha_d`$ the `stake_deviation_weight`.
- `CAP` is $`I_{max} \cdot S_{cap} \cdot \Delta_t`$.
- `BLEND_SHARE_NUMERATOR` over `BLEND_SHARE_DENOMINATOR` is `blend_share`.

`M` is the same in every era. The rule does not read `min_emission_rate`, `pooled_fees_target`, `pooled_fees_weight` or `pooled_fees_window`, since the fees do not enter the controller and are not averaged.

# Details

## Lifecycle Phases

Let $`\theta_t`$ denote the security level. The regimes are keyed on $`\theta_t`$ and on the reserve balance. Fee revenue no longer selects a regime; it scales the reward within one. Each is evaluated in full in [Scenario Analysis](rfc/RFC-430-block-rewards-pay-fees-in-full-and-release-from-the-reserve.md#scenario-analysis).

- **Bootstrap.** $`\theta_t \le 25\%`$, so $`A_t = 1`$. The release is at $`c`$ every block, the reserve drains at its maximum rate, and the staking yield against a small base is high. [Scenario S1](rfc/RFC-430-block-rewards-pay-fees-in-full-and-release-from-the-reserve.md#s1-bootstrap)
- **Stabilization.** $`\theta_t \in (25\%, 30\%)`$. $`A_t`$ falls linearly with the shortfall, the release shrinks, and a growing share of the block reward is fees. [Scenario S3](rfc/RFC-430-block-rewards-pay-fees-in-full-and-release-from-the-reserve.md#s3-proportional-band)
- **Self-sustaining.** $`\theta_t \ge 30\%`$, so $`A_t = 0`$. Nothing is released, the reward is fees alone, and the reserve is frozen at its current balance rather than drained. The mechanism spends the reserve only in the states that call for it. [Scenario S2](rfc/RFC-430-block-rewards-pay-fees-in-full-and-release-from-the-reserve.md#s2-target-reached-no-usage), [Scenario S4](rfc/RFC-430-block-rewards-pay-fees-in-full-and-release-from-the-reserve.md#s4-high-adoption)
- **Terminal.** $`B_{t-1} = 0`$. The reserve is spent and the reward is fees alone from that block onward, whatever the security state. This state is absorbing up to the Blend rewards an epoch does not distribute, the only inflow of the reserve, which are released as they return. [Scenario S5](rfc/RFC-430-block-rewards-pay-fees-in-full-and-release-from-the-reserve.md#s5-depleted-reserve-security-below-target), [Failure Mode F1](rfc/RFC-430-block-rewards-pay-fees-in-full-and-release-from-the-reserve.md#f1-terminal-reserve-exhaustion-and-the-yield-cliff)

The self-sustaining regime is reversible and the terminal regime is not. The difference between them is the subject of [Reserve Horizon and Terminal State](#reserve-horizon-and-terminal-state).

## Properties

Each claim below is a result proved in RFC-430.

- **Conservation.** $`S_t + P_t + B_t`$ is invariant, with the Blend share counted as paid at once, at every block. The mechanism never mints. [Derived Property P1](rfc/RFC-430-block-rewards-pay-fees-in-full-and-release-from-the-reserve.md#p1-conservation)
- **Epoch discharge.** The pending Blend share accrues within an epoch and returns to zero when the next epoch opens. The leader share is paid in the block. [Derived Property P2](rfc/RFC-430-block-rewards-pay-fees-in-full-and-release-from-the-reserve.md#p2-the-blend-share-accrues-within-an-epoch-and-closes-at-the-next)
- **Bounded emission.** Released rewards are at most $`c`$ per block, that is $`I_{max} S_{cap}`$ per year, in every state and at any fee level. The bound is unconditional on fees rather than mediated by the fee gap. [Derived Property P3](rfc/RFC-430-block-rewards-pay-fees-in-full-and-release-from-the-reserve.md#p3-block-reward-bounds-and-monotonicity)
- **Unbounded block reward.** $`R_t`$ has no upper bound, since it contains the block's fees uncapped. No ceiling on $`R_t`$ may be assumed by downstream protocols. [Derived Property P3](rfc/RFC-430-block-rewards-pay-fees-in-full-and-release-from-the-reserve.md#p3-block-reward-bounds-and-monotonicity), [Failure Mode F5](rfc/RFC-430-block-rewards-pay-fees-in-full-and-release-from-the-reserve.md#f5-the-settled-reward-is-not-a-bounded-signal)
- **Separability.** The fee component and the released component are additively separable, with zero cross-partial. Fee revenue neither displaces nor triggers a release. [Derived Property P4](rfc/RFC-430-block-rewards-pay-fees-in-full-and-release-from-the-reserve.md#p4-the-two-components-are-additively-separable)
- **Monotone supply.** Circulating supply, counting the Blend share as paid at once, rises by every release and falls only by the Blend rewards that return to the reserve. No fee level contracts it. The flows of the proof of work reward pool are set aside. [Derived Property P5](rfc/RFC-430-block-rewards-pay-fees-in-full-and-release-from-the-reserve.md#p5-closed-form-for-the-stock-dynamics)
- **Reserve solvency.** Released rewards never exceed the reserve pool balance, by the clamp in equation (2). [Derived Property P6](rfc/RFC-430-block-rewards-pay-fees-in-full-and-release-from-the-reserve.md#p6-the-reserve-pool-covers-every-released-reward)
- **Finite reserve horizon.** The reserve reaches zero in finite time under a persistent shortfall, and the terminal state is absorbing up to the Blend rewards that return to the reserve. [Derived Property P7](rfc/RFC-430-block-rewards-pay-fees-in-full-and-release-from-the-reserve.md#p7-the-reserve-reaches-zero-in-finite-time), [Derived Property P8](rfc/RFC-430-block-rewards-pay-fees-in-full-and-release-from-the-reserve.md#p8-reserve-horizon)
- **Manipulation resistance.** Inflating the fees in a block is never profitable for a participant whose combined share of the block reward is below one. The leader of a block gets back, in that block, the $`40\%`$ leader share of the fees it pays into the pool. The rest goes to the Blend service. The recovered fraction is constant in the fee paid. [Incentive Analysis I1](rfc/RFC-430-block-rewards-pay-fees-in-full-and-release-from-the-reserve.md#i1-inflating-fees-is-not-profitable-but-its-effect-is-unbounded)
- **Minimal consensus state.** The rule reads the reserve pool balance, the stake estimate, the block's fees, the Blend share waiting to be paid and the slots of the block and its parent. No fee window or history is maintained.

## Calibration of the Release Cap

The per-block release cap $`c`$ is derived as:

$$
c = \frac{I_{max} \cdot S_{cap} \cdot \Delta_t}{f} .
$$

$`c`$ has a single role: it is the maximum draw on the reserve in one block. It is not applied to fees.

Its calibration is a yield statement, but the reference base is the saturation boundary and not the target. The release is at $`c`$ only while $`A_t = 1`$, that is while $`D_t \le D_{target} - \Lambda`$. At $`D_t = D_{target}`$ the controller is zero, nothing is released, and the block reward is pure fee recycling, so no release-funded yield can be quoted there at all. The largest staked base still receiving the full release is therefore $`D_{target} - \Lambda`$, and over the saturated region the release-funded annual yield is

$$
r^{\iota}(D_t) = \frac{I_{max} S_{cap}}{D_t} \;\ge\; \frac{I_{max} S_{cap}}{D_{target} - \Lambda} ,
$$

which at the adopted parameters is at least $`4.0\%`$, on a base of $`2.5 \cdot 10^9`$ LOGOS, and rises without bound as the staked base falls. Across the proportional band the release-funded yield is $`A_t I_{max} S_{cap} / D_t`$, which falls monotonically from $`4.0\%`$ at $`\theta = 25\%`$ to zero at $`\theta = 30\%`$. [Failure Mode F1](rfc/RFC-430-block-rewards-pay-fees-in-full-and-release-from-the-reserve.md#f1-terminal-reserve-exhaustion-and-the-yield-cliff) tabulates $`r^{\iota}`$ across the range.

## Reserve Horizon and Terminal State

The reserve is spent at $`\iota_t`$ per block and replenished only by the Blend rewards an epoch does not distribute, so its horizon is determined by the path of the controller and by those returns:

$$
B_t = B_0 - \sum_{s \le t} \iota_s + \text{(Blend rewards returned up to block } t \text{)} , \qquad B_0 = I_{max} S_{cap} Y .
$$

Setting the returns aside, which only lengthen it, the horizon under a saturated controller, $`A_t = 1`$ at every block, is $`B_0 / c = 1.0512 \cdot 10^7`$ blocks, that is $`Y = 10`$ years. Under a mean controller value $`\bar{A}`$ over the interval, the horizon is $`Y / \bar{A}`$ years, tabulated in [Derived Property P8](rfc/RFC-430-block-rewards-pay-fees-in-full-and-release-from-the-reserve.md#p8-reserve-horizon). The reserve is spent only in the states that call for it, so a chain that reaches its stake target early conserves the balance indefinitely; a chain that never reaches it spends the reserve in ten years.

Once $`B_t = 0`$ the state is absorbing up to the Blend rewards that return to the reserve, per [Derived Property P7](rfc/RFC-430-block-rewards-pay-fees-in-full-and-release-from-the-reserve.md#p7-the-reserve-reaches-zero-in-finite-time). Released rewards are limited to those returns from that block onward, the block reward is otherwise fees alone, and the mechanism has no instrument left if the stake subsequently falls below target. The release also stops abruptly rather than tapering: it falls from $`A_t c`$ to zero across two consecutive blocks, removing up to $`I_{max} S_{cap} / D_t`$ of annual staking yield at that instant. [Failure Mode F1](rfc/RFC-430-block-rewards-pay-fees-in-full-and-release-from-the-reserve.md#f1-terminal-reserve-exhaustion-and-the-yield-cliff) quantifies the cliff and evaluates the available mitigations.

## Supply Dynamics

With $`S_t`$ counting the Blend share of the rewards as paid at once, the fees cancel and the supply moves at each block by the release alone,

$$
\Delta S_t = R_t - R^{\text{block}}_t = \iota_t \;\ge\; 0 .
$$

$`S_t`$ is non-decreasing at every block that does not return Blend rewards to the reserve, and those returns lower it by the same amount.

The Blend share reaches the Blend nodes one to two epochs after it accrues. Until then it is held in $`E_t`$ and is not spendable. The supply that can be spent, $`S_t - E_t`$, therefore contracts while fees grow and recovers as the Blend share is paid.

Net emission over the life of the chain is at most $`B_0 - B_t`$, bounded by $`B_0 = 10^9`$ LOGOS, that is $`10\%`$ of $`S_{cap}`$. The bound is reached only if the shortfall persists for the full horizon. The proof of work reward pool adds at most $`W_0`$ to it.

# Annex

## Supply Projection

The projection applies the integer rule of [Deterministic Implementation](#deterministic-implementation) to every block over $`10`$ years, with the [Parameters](#parameters) above. It assumes the following behavior of the network:

- Blocks: $`2880`$ per day, for $`10`$ years.
- Inferred total stake: it is read once per epoch, that is every $`21{,}600`$ blocks. Its deviation $`\delta_t`$ starts at $`1`$, no stake, and converges to $`0`$, entering $`(-1\%, 1\%)`$ after $`2`$ years: $`\delta_t = e^{-t/\tau}`$ with $`\tau = 2 / \ln(100)`$ years. It carries a Gaussian noise, drawn per epoch.
- Fees: none are modeled. They pass through in full and do not enter the release, so they have no effect on the result.
- The Blend rewards that return to the reserve and the proof of work reward pool are not modeled.

Net circulating growth, counting the Blend share as paid at once, is then the release from the reserve. In percent of the maximum supply:

| Standard deviation of the noise of $`\delta_t`$ | Net circulating growth after 10 years, mean of 20 runs | Lowest run | Highest run |
| --- | --- | --- | --- |
| $`0`$ | $`1.22\%`$ | $`1.22\%`$ | $`1.22\%`$ |
| $`0.05`$ | $`2.22\%`$ | $`2.07\%`$ | $`2.32\%`$ |
| $`0.1`$ | $`3.13\%`$ | $`2.90\%`$ | $`3.30\%`$ |
| $`0.2`$ | $`4.06\%`$ | $`3.80\%`$ | $`4.38\%`$ |

About $`1.2\%`$ of the maximum supply is released during the first $`2`$ years, while the stake is far below its target. Once the stake has settled, the release would vanish without noise. The controller responds to a shortfall and not to an excess, so a noise centered on the target still releases on average: about $`0.24\%`$ of the maximum supply per year at a standard deviation of $`0.1`$.
