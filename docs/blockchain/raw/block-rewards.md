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
| 1.6.0 | Added the minimum emission rate to the integer rule, made the first block of an epoch pay the Blend reward of the epoch before its parent's epoch, and counted 0 in the window for the blocks before it last started over | 2026-12-25 |

> Disclaimer:
> This material, including any linked pages or documents, is provided for informational purposes only. It does not constitute investment advice, a solicitation, or an offer to buy or sell any securities, tokens, or other financial instruments, nor should it be construed as legal, financial, or tax advice.
>
> All information regarding project details, token design, distribution mechanisms, technical parameters, and any forward-looking statements is preliminary and subject to change without notice. No representations or warranties are made as to the completeness or accuracy of the information herein. 
>
> Nothing in this material should be relied upon for investment or business decisions. Recipients of this information assume all risks associated with its use and are responsible for seeking independent professional advice regarding any actions based on it.

# Introduction

This document specifies how many tokens each block of the Logos Blockchain distributes as rewards. The reward of a block combines two sources: a release from the LOGOS rewards reserve allocated at genesis, and the average of the transaction fees pooled over the last blocks, paid back out. An emission rate factor, driven by network Key Performance Indicators (KPIs), sets the balance between the two. The leader of a block receives its share of the reward, with the tips of the block, in the block itself; the Blend service is paid its share of the rewards of an epoch in the block that follows the last block of the next epoch.

The two KPIs are the inferred total stake, as a security indicator, and the average fee pooling rate, to keep the supply in equilibrium. The resulting model has the following properties:

- The release from the reserve is higher while the stake is below its target, to bootstrap network participation, and is capped at $`1\%`$ of the maximum supply per year.
- The release from the reserve rises with the pooled fees, complementing the share of them that the reward does not pay back.
- No token is ever minted: the maximum supply is fixed at genesis as the initial distribution, the rewards reserve and the proof of work reward pool, and the reward moves tokens between the reserve, the rewards pool and the circulating supply.

How the reward of a block is divided between the block leader and the Blend service is specified in [Blend Service and Consensus Leaders](overview-cryptoeconomics.md#blend-service-and-consensus-leaders).

# Overview

## Key Principles

- Fee pooling: The execution base fees and permanent storage fees of every block are collected into a rewards pool, less the share diverted to the proof of work reward pool. Each block pays out of the pool and the reserve a reward based on the average of the pooled fees over the look-back window $`T`$: 40% of it goes to the leader of the block, in the block itself, together with the tips of the block, and 60% to the Blend service, paid in the block that follows the last block of the next epoch. The fees thus reach the leaders directly, smoothed over $`T`$ blocks.
- Reserve release: The rewards are topped up by releasing tokens from a reserve pre-allocated from the fixed supply cap, not by minting.
- KPI driven: The balance between the reserve release and the pooled fees is computed at each block from the inferred total stake and the moving average of the pooled fees over the look-back window $`T`$.
- Global metrics over local signals: The reward follows network-wide KPIs and averages, rather than the fees of a single block, which its leader could steer.

## High-level System Design

The system adjusts the reserve release based on two KPIs:

- Inferred Total Stake: Measures network security by tracking the total amount staked against a target threshold ($`30\%`$ of the maximum supply).
- Average Pooling Rate: Tracks the transaction fees (both Execution base fees and Permanent Storage fees) routed to the rewards pool, averaged over the look-back window $`T`$.

A control function combines these KPIs into the emission rate factor, bounded between a minimum and a maximum annual reserve release. This ensures that:

- When security participation is below target, a higher reserve release attracts more validators.
- As usage increases and fees are pooled, the reserve release rises with them, complementing the share of the pooled fees the reward does not pay back, to stabilize the circulating supply.

![Block rewards high-level system design](block-rewards/assets/high-level-system-design.png)

The reward of the block at height $`t`$ is given by:

$$
R_t = A_t \cdot I_{max} \cdot S_{cap} \cdot \Delta_t + (1-A_t) \cdot \bar{R}_t
$$

where $`A_t`$ is the emission rate factor, $`I_{max} \cdot S_{cap} \cdot \Delta_t`$ the maximum reserve release of a block and $`\bar{R}_t`$ the average pooled reward, the moving average of the fees pooled over the look-back window $`T`$.

## Lifecycle Phases

The system is designed to evolve through different phases:

- Bootstrap Phase: Initially higher emission rates (up to $`1\%`$ annually) to incentivize network participation when stake is below target. This is viable even when Logos Blockchain experiences low activity because the level of activity only plays a role when the network participation gets close to the predefined target.
- Stabilization Phase: As Proof-of-Stake (PoS) participation approaches target levels, emission becomes primarily driven by the fee pooling rate.
- Equilibrium Phase: Circulating supply stabilizes as distribution from the pool matches pooled fees and the reserve release approaches zero.
- High-Adoption Phase: If the fee pooling rate exceeds the maximum reserve release rate, circulating supply contracts as the pool accumulates faster than tokens are released. Total supply is unchanged.

## Benefits

This KPI-based approach delivers several advantages:

- Self-regulating mechanism that automatically adjusts to network conditions.
- Built-in safeguards against manipulation through moving averages and bounded functions.
- Bounded supply growth: the reserve release never exceeds $`I_{max}`$ of the maximum supply per year, and net circulating growth is bounded by the reserve and the proof of work reward pool allocated at genesis.
- Long-term sustainability with a projected net circulating-supply growth of about $`3\%`$ of the maximum supply after $`10`$ years, in a scenario where the stake and the pooling rate of $`0.5\%`$ per year settle within $`2`$ years (see [Supply Projection](#supply-projection)).
- Predictable economic model that balances security incentives with controlled supply.

# Construction

## Parameters

| Symbol | Definition | Value | Explanation |
| --- | --- | --- | --- |
| $`S_{cap}`$ | Maximum token supply (hard cap) | 10 billion LOGOS | Bounded above by [Token Units and Precision](overview-cryptoeconomics.md#token-units-and-precision). |
| $`\Delta_t`$ | Fraction of a year in one block | $`1/(365 \times 2880)`$ | One block every $`30`$ seconds; there are 2880 blocks of 30 seconds in a day. |
| $`T`$ | The number of blocks in the look-back window for the moving average | $`120`$ | As the system is expected to produce 1 block every 30 seconds, this look-back window defines that the reward averages the fees pooled in the last hour. |
| $`I_{max}`$ | The maximum emission rate per year | $`1\%`$ | This value guarantees that, when the total inferred stake reaches $`D_{0,target}`$, then the APY for validation is ~3.33%. |
| $`I_{min}`$ | The minimum emission rate per year | $`0\%`$ | This avoids inflationary token emissions. |
| $`Y`$ | Lifetime of the rewards reserve at the maximum release rate ($`I_{max}`$ of $`S_{cap}`$ per year) | $`10`$ years | Sets the reserve size $`B_0 = I_{max} \cdot S_{cap} \cdot Y = 10^9`$ LOGOS ($10\%$ of $`S_{cap}`$). |
| $`D_{0,target}`$ | Target value of the inferred total stake | 3 billion LOGOS | $`30\%`$ of the maximum supply. |
| $`D_{1,target}`$ | Normalizer of the pooling rate | 10 billion LOGOS | The maximum supply. |
| $`\alpha_d`$ | Control responsiveness to the stake deviation | $`1/4`$ | See [\[Analysis\] Block Reward Parameter Calibration](analysis-block-reward-parameter-calibration.md), for details. |
| $`\alpha_a`$ | Control responsiveness to the pooling rate | $`1`$ | This parameter scales the reserve-release response to the pooling rate. It must be one-to-one. |

The calibration of these parameters can be found in [\[Analysis\] Block Reward Parameter Calibration](analysis-block-reward-parameter-calibration.md).

The following values are read at the block at height $`t`$:

- $`D_{0,t}`$ is the inferred total stake of the epoch of the block ([Total Stake Inference](cryptarchia-protocol.md#total-stake-inference)).
- $`D_{1,t} = R_\text{block}`$ is the amount of Execution base fees and Permanent Storage fees collected in the block and routed to the rewards pool, net of the share diverted to the [Proof of Work Reward Pool](overview-cryptoeconomics.md#proof-of-work-reward-pool). Refer to [Execution Market](execution-market.md) and [Storage Markets](storage-markets.md) for how the fees are computed.
- $`\bar{R}_t = \dfrac{1}{T} \sum_{\tau=t-T+1}^{t} D_{1,\tau}`$ is the average pooled reward: the moving average of $`R_\text{block}`$ over the look-back window $`T`$, the blocks before the first one, or before the window last started over ([Deterministic Implementation](#deterministic-implementation)), counting as pooling nothing.

## Emission Rate Factor Function

The emission rate factor $`A_t \in [0,1]`$ determines the portion of $`I_{max}`$ released from the reserve at the block at height $`t`$:

$$
A_t = \min \lbrace 1, \max \lbrace 0, \dfrac{ \alpha_d \cdot \delta_t + \alpha_a \cdot \gamma_t + I_{min}}{I_{max}} \rbrace \rbrace
$$

where $`\delta_t`$ is the deviation of the inferred total stake from its target and $`\gamma_t`$ is the annualized average pooling rate over the look-back window:

$$
\delta_t = \dfrac{D_{0,target} - D_{0,t}}{D_{0,target}}, \qquad
\gamma_t = \dfrac{1}{\Delta_t} \cdot \dfrac{1}{T} \sum_{\tau=t-T+1}^{t} \dfrac{D_{1,\tau}}{D_{1,target}}.
$$

All terms are expressed in annualized form to ease comparison. It implies that:

- $`\delta_t \gt 0`$ → stake below target → the release increases by $`\alpha_d \cdot \delta_t`$.
- $`\delta_t \lt 0`$ → stake above target → the release decreases by $`\alpha_d \cdot \delta_t`$.
- $`\gamma_t \gt 0`$ → fees are pooled → the release increases by $`\alpha_a \cdot \gamma_t`$, complementing the share of the pooled fees not paid back.

## Block Rewards

The reward of the block at height $`t`$ is:

$$
R_t = A_t \cdot I_{max} \cdot S_{cap} \cdot \Delta_t + (1-A_t) \cdot \bar{R}_t
$$

The following behavior is expected:

- When the KPIs are far from their targets, $`A_t \rightarrow 1`$, the reward is the maximum reserve release of a block $`I_{max} \cdot S_{cap} \cdot \Delta_t`$, and the pool keeps the fees.
- When the KPIs are close to their targets, $`A_t \rightarrow 0`$, the reserve release vanishes and the reward settles at the average pooled fees $`\bar{R}_t`$, paid back.

The recycled component distributes the average pooled reward $`\bar{R}_t`$, rather than the single-block fee $`R_\text{block}`$, which smooths it across the window $`T`$: the leader of a block is paid from the fees that the window holds, its own included, so a rise of the fees raises the reward of the leaders gradually, and a leader paying fees in its own block gets back only a small share of them. Rearranging the equation isolates the role of the reserve release:

$$
R_t = \bar{R}_t + A_t \cdot \left( I_{max} \cdot S_{cap} \cdot \Delta_t - \bar{R}_t \right).
$$

In the bootstrap regime, where activity is low and $`\bar{R}_t \lt I_{max} \cdot S_{cap} \cdot \Delta_t`$, the reserve release raises the reward above the average pooled fees. If the average pooled fees exceed the release cap, the second term is non-positive and the pool keeps part of the fees.

## Pool Accounting and Supply Dynamics

The reserve holds tokens pre-allocated from the fixed cap $`S_{cap}`$ at genesis. It is sized so that releasing at the maximum rate $`I_{max}`$ of $`S_{cap}`$ per year lasts $`Y`$ years, giving an initial balance $`B_0 = I_{max} \cdot S_{cap} \cdot Y`$.

The flows of the block at height $`t`$ are:

- Fee inflow to the pool: $`R_\text{block}`$.
- Reserve release: $`\iota_t = \min \lbrace A_t \cdot I_{max} \cdot S_{cap} \cdot \Delta_t, \; B_{t-1} \rbrace`$.
- Distribution, equal to the block reward: $`R_t = (1 - A_t) \cdot \bar{R}_t + \iota_t`$.

The reserve balance $`B_t`$ and the pool balance $`P_t`$ evolve as

$$
B_t = B_{t-1} - \iota_t, \qquad P_t = P_{t-1} + R_\text{block} - (1 - A_t) \cdot \bar{R}_t.
$$

The reserve falls with each release, rises only by the Blend rewards an epoch does not distribute ([Deterministic Implementation](#deterministic-implementation)), and is bounded below by zero. Once it is depleted, $`\iota_t = 0`$ and the reward reduces to $`(1 - A_t) \cdot \bar{R}_t`$, funded entirely by pooled fees. The increment of the pool can take either sign: near target ($`A_t \rightarrow 0`$) the pool pays the average and banks the difference $`R_\text{block} - \bar{R}_t`$, acting as a buffer that smooths fee fluctuations; far from target ($`A_t \rightarrow 1`$) it retains the full fee while the reserve release carries the reward. Every pooled fee is paid out at most once, a $`1/T`$ share in each of the $`T`$ blocks of the window, so the pool never goes below zero.

The mechanism conserves tokens. With $`S_t`$ the circulating supply, counting the Blend share of the rewards as paid at once (its delay is covered below), the controlled total $`S_t + P_t + B_t`$ is constant:

$$
\Delta S_t = R_t - R_\text{block}, \qquad \Delta P_t = R_\text{block} - (1 - A_t) \cdot \bar{R}_t, \qquad \Delta B_t = -\iota_t.
$$

A reserve release moves tokens from $`B_t`$ into circulation, routing a fee moves tokens from circulation into $`P_t`$, and the reward pays part of them back. Circulating supply $`S_t`$ rises as the reserve drains, and contracts whenever the fees of a block exceed its reward. This removes tokens from circulation, not from existence.

The [Proof of Work Reward Pool](overview-cryptoeconomics.md#proof-of-work-reward-pool) is a stock of the same kind, holding tokens allocated at genesis and topped up by the share of the fees diverted before they reach $`P_t`$, and paying them into circulation as claims are made. It joins the controlled total, which is $`S_t + P_t + B_t + W_t`$, writing $`W_t`$ for this pool, and is constant for the same reason: every movement is between stocks. Net circulating growth over the reserve's life is bounded by $`B_0 + W_0`$, the two stocks that begin full and drain into circulation. The Blend share of a block reward waits in a stock of the same kind, `blend_rewards_pending` and then `blend_rewards_closed`, together written $`E_t`$, until the epoch it is paid in: at a block, circulation gains only the leader share of $`R_t`$ and $`E_t`$ the rest, and the Blend reward notes later move it into circulation, what they do not use returning to $`B_t`$. The controlled total is therefore $`S_t + P_t + B_t + W_t + E_t`$, constant since every movement is between stocks. $`S_t`$ counts the outputs of an `SDP_WITHDRAW` from the withdrawal on, although they reach the ledger note set when the declaration is removed.

## Key Performance Indicators

### KPI 1 - The Inferred Total Stake

Given the privacy features of Logos Blockchain and the fact that the token's maximum supply is known, the inferred total stake is the most appropriate indicator of the system's security. $`D_{0,target}`$ is the total stake considered secure, $`30\%`$ of the maximum supply.

The inferred total stake affects the emission rate through $`\delta_t`$, characterized by the plot below.

![Diagram](block-rewards/assets/cc1261aa-09df-82f0-ace9-81b7dd81a13a.png)

> <sub>Figure 1</sub>

When the blockchain starts, $`D_{0,t}`$ is very likely small compared to the target, so $`\delta_t`$ is close to $`1`$ (or $`100\%`$). As more stake participates in the PoS, $`\delta_t`$ diminishes, and oscillates around $`0`$ when $`D_{0,t}`$ oscillates around $`D_{0,target}`$.

The security level of the Logos Blockchain is defined by:

$$
\text{Security Level} = \dfrac{D_{0,target}}{S_{cap}}.
$$

### KPI 2 - The Pooling Rate

In the long run, Logos Blockchain should release only enough tokens to complement the pooled transaction fees, so that block rewards are funded primarily by distribution from the pool.

$`D_{1,target} = S_{cap}`$ is a normalizer: $`\gamma_t`$ is the average pooling rate over the look-back window $`T`$, annualized and relative to the maximum supply, which makes it comparable with $`I_{max}`$. Averaging over the window keeps a single block, and its leader, from steering the release.

# Deterministic Implementation

Block rewards affect consensus state, so their computation must be deterministic across all nodes. It must not rely on floating-point arithmetic, and is defined below with integers only. Every amount in this section is a count of LEPTA, as defined in [Token Units and Precision](overview-cryptoeconomics.md#token-units-and-precision).

With the parameters above, the two terms of the emission rate factor are:

$$
\frac{\alpha_d}{I_{max}}\delta_t = \frac{1/4}{10^{-2}} \cdot \frac{3\cdot 10^{18} - D_{0,t}}{3\cdot 10^{18}} = \frac{3\cdot 10^{18} - D_{0,t}}{12\cdot 10^{16}},
$$

$$
\frac{\alpha_a}{I_{max}}\gamma_t = \frac{1}{10^{-2}} \cdot (365 \cdot 2880) \cdot \frac{1}{120} \cdot \frac{1}{10^{19}} \sum_{\tau=t-119}^{t} D_{1,\tau} = \frac{10512}{12\cdot 10^{16}} \sum_{\tau=t-119}^{t} D_{1,\tau}.
$$

So $`A_t = A_t' / (12\cdot 10^{16})`$ with

$$
A_t' = \min\!\lbrace12\cdot 10^{16},\max\!\lbrace0,\; 3\cdot 10^{18} - D_{0,t} + 10512 \sum_{\tau=t-119}^{t} D_{1,\tau}\rbrace\rbrace.
$$

The maximum reserve release of a block is

$$
I_{max} \cdot S_{cap} \cdot \Delta_t = \frac{10^{-2}\cdot 10^{19}}{365\cdot 2880} = \frac{62500\cdot 10^9}{657},
$$

so the reward of the block is the sum of the reserve release and the pool payout, each rounded down:

$$
\iota_t = \min \left\lbrace \left\lfloor \frac{62500\cdot 10^9\cdot A_t'}{657\cdot 12\cdot 10^{16}} \right\rfloor, \; B_{t-1} \right\rbrace, \qquad
\pi_t = \left\lfloor \frac{(12\cdot 10^{16}-A_t')\cdot \sum_{\tau=t-119}^{t} D_{1,\tau}}{120\cdot 12\cdot 10^{16}} \right\rfloor, \qquad
R_t = \iota_t + \pi_t.
$$

The reserve balance `rewards_reserve`, the pool balance `rewards_pool`, the Blend share of the last closed epoch `blend_rewards_closed` and the Blend share of the current epoch `blend_rewards_pending` are consensus state, set at Genesis to $`B_0 = 10^{18}`$, $`0`$, $`0`$ and $`0`$. The nodes also keep `pooled_fees_window`, the pooled fees of the last $`T`$ blocks, `0` for the blocks before the first one or before the window last started over. $`T`$ is that of the era of the block. When a block's era sets a smaller $`T`$ than the window holds, the window drops its oldest blocks. When it sets a larger $`T`$, the window starts over with `0` for every block. When the leader reward of a block is computed ([Block Execution](bedrock-block-construction.md#block-execution)), the pooled fees of the block enter the window, the reserve pays $`\iota_t`$, the pool receives the pooled fees of the block and pays $`\pi_t`$, the Blend share of the reward waits to be paid, and the proof of work share of the fees of the block is credited to the [Proof of Work Reward Pool](proof-of-work.md#reward-pool):

```python
# pooled_fees is D_1_t, the pooled fees of the block, and total_stake is D_0_t
pow_share: int128 = get_pow_pool_refill(block)
pooled_fees = get_collected_fees(block) - pow_share
if FEE_WINDOW > len(pooled_fees_window):
    pooled_fees_window = [0] * FEE_WINDOW
pooled_fees_window = pooled_fees_window[len(pooled_fees_window) - FEE_WINDOW + 1:] + [pooled_fees]
release, payout = block_reward(total_stake, pooled_fees_window, rewards_reserve)
rewards_reserve -= release
rewards_pool += pooled_fees
rewards_pool -= payout
blend_rewards_pending += release + payout - leader_share(block)
pow_reward_pool += pow_share
```

`leader_share`, `get_collected_fees` and `get_pow_pool_refill` are defined in [Blend Service and Consensus Leaders](overview-cryptoeconomics.md#blend-service-and-consensus-leaders) and [Proof of Work Reward Pool](overview-cryptoeconomics.md#proof-of-work-reward-pool).

At the first block of an epoch, the Blend reward of the epoch before the epoch of its parent is paid from `blend_rewards_closed` ([Service Reward Distribution Protocol](bedrock-service-reward-distribution.md)), and what it does not distribute, when no reward is calculated or as the remainder of the division among the nodes, returns to `rewards_reserve`: the pool pays only what the fee window sets, so a balance left in it would never circulate. `blend_rewards_pending` then moves into `blend_rewards_closed` and is reset to `0`.

Every pooled fee is paid out at most once across the $`T`$ blocks of its window, so the pool never goes below zero. The reference implementation is:

```python
LEPTA_PER_LOGOS: int128 = 10**9

A_SCALE: int128 = 120_000_000 * LEPTA_PER_LOGOS      # denominator of A_t
STAKE_TARGET: int128 = 3_000_000_000 * LEPTA_PER_LOGOS  # D_0_target
FEE_AVG_NUMERATOR: int128 = 10_512       # alpha_a / (I_max * D_1_target * Delta_t * T), over A_SCALE
MIN_EMISSION_OFFSET: int128 = 0          # I_min / I_max, over A_SCALE
FEE_WINDOW: int128 = 120                 # T, the blocks of the moving average
RELEASE_NUMERATOR: int128 = 62_500 * LEPTA_PER_LOGOS  # numerator of I_max * S_cap * Delta_t
RELEASE_DENOMINATOR: int128 = 657        # denominator of I_max * S_cap * Delta_t
BLEND_SHARE_NUMERATOR: int128 = 6        # numerator of the Blend nodes' share of a reward
BLEND_SHARE_DENOMINATOR: int128 = 10     # denominator of the Blend nodes' share of a reward


def block_reward(total_stake: TokenValue, pooled_fees_window: list[TokenValue],
                 reserve: TokenValue) -> tuple[TokenValue, TokenValue]:
    # pooled_fees_window holds the pooled fees of the last FEE_WINDOW blocks, this block last,
    # 0 for the blocks before the first one or before the window last started over.
    # Returns the reserve release and the pool payout of the block, whose sum is the
    # block reward. Intermediates are int128, within which the record rules of Era
    # Parameters (bedrock-eras.md) keep every step.
    stake: int128 = total_stake
    sum_fees: int128 = sum(pooled_fees_window)

    a_numerator: int128 = min(
        max(STAKE_TARGET - stake + MIN_EMISSION_OFFSET + FEE_AVG_NUMERATOR * sum_fees, 0),
        A_SCALE)

    # the release cannot exceed what the reserve still holds
    release: int128 = min(RELEASE_NUMERATOR * a_numerator // (RELEASE_DENOMINATOR * A_SCALE),
                          reserve)
    payout: int128 = (A_SCALE - a_numerator) * sum_fees // (FEE_WINDOW * A_SCALE)
    return TokenValue(release), TokenValue(payout)
```

`block_reward` uses the constants of the era of the block's slot. They derive from $`S_{cap}`$ and the `block_rewards` parameters of the era ([Era Parameters](bedrock-eras.md#era-parameters)), with $`\Delta_t`$ the `slot_duration_in_seconds` of the era over its `slot_activation_coeff` $`f`$, in years of 365 days. `STAKE_TARGET`, `A_SCALE`, `FEE_AVG_NUMERATOR` and `MIN_EMISSION_OFFSET` are each computed from the exact $`D_{0,target}`$ and rounded down once.

- `STAKE_TARGET` is $`D_{0,target}`$.
- `A_SCALE` is $`D_{0,target} \cdot I_{max} / \alpha_d`$.
- `FEE_AVG_NUMERATOR` is $`\alpha_a \cdot D_{0,target} / (\alpha_d \cdot D_{1,target} \cdot \Delta_t \cdot T)`$.
- `MIN_EMISSION_OFFSET` is $`D_{0,target} \cdot I_{min} / \alpha_d`$.
- `FEE_WINDOW` is $`T`$.
- `RELEASE_NUMERATOR` over `RELEASE_DENOMINATOR` is $`I_{max} \cdot S_{cap} \cdot \Delta_t`$ in lowest terms.
- `BLEND_SHARE_NUMERATOR` over `BLEND_SHARE_DENOMINATOR` is `blend_share`.

`total_stake` is the inferred total stake $`D`$ of the epoch of the block's slot ([Epoch State](cryptarchia-protocol.md#epoch-state)).

`get_block_rewards(b)` is `release + payout`, the sum of the two values `block_reward` returns in the update of the block `b` above, once the pooled fees of `b` have entered the window.

# Annex

## Supply Projection

The projection simulates the reward of every block over $`10`$ years with the [Parameters](#parameters) above, computing $`A_t`$ and $`R_t`$ as specified for each block, and the reserve and pool balances as in [Pool Accounting and Supply Dynamics](#pool-accounting-and-supply-dynamics). It assumes the following behavior of the network:

- Blocks: $`2880`$ per day, for $`10`$ years.
- Inferred total stake: it is read once per epoch of $`10 \lfloor k/f \rfloor`$ slots of [Cryptarchia](cryptarchia-protocol.md), that is every $`21,600`$ blocks. Its deviation $`\delta_t`$ starts at $`1`$, no stake, and converges to $`0`$, entering $`(-I_{max}, I_{max})`$ after $`2`$ years: $`\delta_t = e^{-t/\tau}`$ with $`\tau = 2 / \ln(100)`$ years. It carries a Gaussian noise of standard deviation $`0.1`$, drawn per epoch.
- Pooling rate: the fees pooled per year converge to $`0.5\%`$ of the maximum supply with the same time constant $`\tau`$, with a daily log-normal noise of volatility $`10\%`$. The fees of a block are drawn from a Poisson number of transactions, $`100`$ per block on average, so the fees vary from one block to the next around that rate. The fees are net of the share diverted to the proof of work reward pool, whose claims are not modeled.

Net circulating growth is the release from the reserve minus what the pool keeps of the fees, in percent of the maximum supply:

| Fees per block | Net circulating growth after 10 years, mean of 20 runs | Lowest run | Highest run |
| --- | --- | --- | --- |
| Poisson, 100 transactions on average | $`3.00\%`$ | $`2.81\%`$ | $`3.18\%`$ |
| Poisson, 10 transactions on average | $`3.00\%`$ | $`2.81\%`$ | $`3.18\%`$ |
| Equal for every block of a day | $`3.00\%`$ | $`2.81\%`$ | $`3.18\%`$ |

![Released, pooled and net circulating supply, and the emission rate factor, over 10 years](block-rewards/assets/supply_projection.png)

> <sub>One run of the first scenario: $`5.39\%`$ of the maximum supply is released from the reserve, $`2.49\%`$ is kept by the pool, and the net circulating growth is $`2.90\%`$.</sub>

During the first year the stake is far below its target, $`A_t = 1`$, and the reserve releases at its maximum rate of $`1\%`$ of the maximum supply per year while the pool keeps the fees. Once the stake has settled, $`A_t`$ averages about one half. The stake term dominates it: one unit of deviation weighs $`\alpha_d / I_{max} = 25`$, so the noise of the inferred stake pushes $`A_t`$ to $`0`$ or $`1`$ from one epoch to the next, while the pooled fees add $`\alpha_a \cdot 0.5\% / I_{max} = 0.5`$ on average. The release then runs at about $`0.5\%`$ per year and the pool keeps about half of the fees, about $`0.25\%`$ per year, for a net circulating growth of about $`0.25\%`$ per year.

How the fees vary from one block to the next does not change the result: the moving average over $`T = 120`$ blocks smooths them out of $`A_t`$ and of the payout, and the three scenarios agree to the second decimal. The noise of the inferred stake does change it, as it pulls $`A_t`$ toward one half while the stake settles: the net circulating growth after 10 years is $`3.25\%`$ without that noise, $`3.10\%`$ with half of it and $`2.94\%`$ with twice as much.
