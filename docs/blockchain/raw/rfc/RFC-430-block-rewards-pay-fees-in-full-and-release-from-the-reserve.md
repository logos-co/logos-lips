# [RFC] Block Rewards: Pay fees in full and release from the reserve

**Motivation and proposal:** [PR #430](https://github.com/logos-co/logos-lips/pull/430)

## Change log

| **Revision** | **Description** | **Date** |
| --- | --- | --- |
| v1 | Initial RFC | 2026-12-30 |
| v2 | Moved the analysis and the parameter rationale into [Derivations](#derivations). Retired both analysis documents. | 2026-12-30 |

## Reviewer Orientation

The proofs are in [Derivations](#derivations), at the end. P, S, I and F labels point there.

| # | Priority | Document / Change | What to look for |
| --- | --- | --- | --- |
| 1 | Critical | **Start here**: [Block Rewards](#1-reward-rule) | new reward rule, integer arithmetic, clamp |
| 2 | Critical | **Start here**: [Bedrock Eras](#2-era-parameter-record) | record encoding, and so the fork digest, changes |
| 3 | Critical | [Parameters](#3-parameters) | `alpha_d` moves from 1/4 to 3/50 |
| 4 | High | [Block Construction and Genesis](#4-consensus-state) | fee window removed from state |
| 5 | High | [Derivations](#derivations) | proofs and yield assumption |
| 6 | High | [Anonymous Leaders Reward (deprecated)](#open-items) | text conflicts with in-block payment |
| 7 | Medium | [Execution Market, Storage Markets, Overview](#5-dependent-descriptions) | fee routing matches the new rule |
| 8 | Low | [Parameter rationale](#parameter-rationale) | rationale for the new parameters |

# Discussion

## Changes against 1.5.0

- **No value accrual.** Under 1.5.0 the pool could keep fees and remove them from circulation ([F4](#f4-no-fee-capture-and-a-monotone-supply-path)).
- **Weaker fee manipulation bound.** The 120-block window returned a small share of a leader's own fees. A leader now recovers 40% in its own block ([I1](#i1-inflating-fees-is-not-profitable-but-its-effect-is-unbounded)).

The other costs are in [Trade-offs](#trade-offs). [F1](#f1-terminal-reserve-exhaustion-and-the-yield-cliff) lists four mitigations for reserve exhaustion, and this change adopts none.

## Compatibility and migration

This is a consensus change. Nodes on 1.5.0 and nodes on this rule compute different rewards from the same block.

Removing two record fields changes `encode`, hence every era digest and fork digest. [Bedrock Eras](../bedrock-eras.md) still names these rules `version` 1.

> **TODO (author):** State the rollout: a new era with a new `version`, or a change before any network fixes its schedule.

## Open items

1. The [deprecated Anonymous Leaders Reward](../../deprecated/bedrock-anonymous-leaders-reward.md) gains text on epoch settlement and pooled priority fees. Both contradict in-block payment. Revert that edit.
2. [Bedrock Eras](../bedrock-eras.md#era-parameters) keeps `min_emission_rate` and `pooled_fees_target`. The rule reads neither, and Parameters no longer defines their symbols.
3. The 1.6.0 revision row in Block Rewards omits the change to `alpha_d`.
4. The derivations claim to discharge R1 to R9, but Block Rewards discharges R2 and R8 itself.

# Details

## 1. Reward rule

[Block Rewards](../block-rewards.md#deterministic-implementation) replaces the 1.5.0 rule. Amounts are in LEPTA.

```diff
- R_t = A_t * I_max * S_cap * dt + (1 - A_t) * mean(fees of last T blocks)
- A_t = clamp((alpha_d * delta_t + alpha_a * gamma_t + I_min) / I_max, 0, 1)
+ R_t = R_block_t + iota_t
+ iota_t = min(floor(a_t * c / M), B_{t-1})
+ a_t = floor(min(Lambda, max(0, D_target - D_t)) * M / Lambda)
```

- `R_block_t` is the block's base and storage fees, net of the proof of work share. Tips stay outside it.
- The leader receives `floor(2 * R_t / 5)` in the block. The Blend service receives the rest, settled per epoch.
- `Lambda = D_target * I_max / alpha_d`, and `M = 2^32`.
- Every intermediate fits in `int128`.

The block update changes as follows:

```diff
-release, payout = block_reward(total_stake, pooled_fees_window, rewards_reserve)
+release, payout = block_reward(total_stake, pooled_fees, rewards_reserve)
 rewards_reserve -= release
-rewards_pool += pooled_fees
-rewards_pool -= payout
+rewards_pool += pooled_fees + release
+rewards_pool -= payout + release
```

## 2. Era parameter record

[Bedrock Eras](../bedrock-eras.md#era-parameters):

```diff
 block_rewards.stake_deviation_weight
-block_rewards.pooled_fees_weight
-block_rewards.pooled_fees_window
 block_rewards.blend_share
```

The validity rules now require `stake_deviation_weight > 0` and `LAMBDA >= 1`. They drop the conditions on `pooled_fees_window` and `A_SCALE`.

## 3. Parameters

| Parameter | 1.5.0 | This change |
| --- | --- | --- |
| `alpha_d` | 1/4 | 3/50 |
| Saturation shortfall `delta*` | 4% of target | 1/6 of target |
| Full release up to this staked share | 28.8% with no fees | 25% |
| `alpha_a` | 1 | removed |
| `T` | 120 blocks | removed |
| `D_1,target` | `S_cap` | removed |

`I_max` (1%), `Y` (10 years) and `D_target` (30% of `S_cap`) do not change.

## 4. Consensus state

- [Block Construction](../bedrock-block-construction.md#block-execution): block execution no longer updates `pooled_fees_window`.
- [Genesis Block](../bedrock-genesis-block.md): Genesis no longer sets `pooled_fees_window`.
- `rewards_pool` is `0` between blocks.

## 5. Dependent descriptions

- [Execution Market](../execution-market.md): pooled base fees return in full within the block reward. It adds the priority fee aggregate, paid to the leader.
- [Storage Markets](../storage-markets.md): storage fees enter `R_block` net of the proof of work share.
- [Cryptoeconomics Overview](../overview-cryptoeconomics.md): the KPI takes the inferred total stake alone. The proof of work diversion now lowers the fee term of each block directly.

## Chores

- Re-derive the parameter rationale for the new rule, with a new figure.
- Repoint links from the retired documents to this RFC, and remove them from `scripts/blockchain_structure.py`.
- Replace the old figures of Block Rewards with a token flow diagram.
- Update the execution market lifecycle diagram.
- Fix list numbering, inline math and spacing in the Overview and Execution Market.

# Implementation

- [ ] Replace the reward computation with the integer rule of section 1.
- [ ] Remove `pooled_fees_window` from ledger state and Genesis.
- [ ] Remove the two fields from the era record and its encoder.
- [ ] Set `stake_deviation_weight` to 3/50 in each era schedule.
- [ ] Regenerate era digests and fork digests.
- [ ] Add test vectors at the saturation boundary, at the target and at reserve exhaustion.
- [ ] Verify the implementation matches this specification.

# Affected Specifications

| Specification | Status | Note |
| --- | --- | --- |
| [Block Rewards](../block-rewards.md) | Modified | 1.6.0, new reward rule |
| `analysis-block-rewards.md` | Retired | content moved to [Derivations](#derivations) |
| `analysis-block-reward-parameter-calibration.md` | Retired | content moved to [Parameter rationale](#parameter-rationale) |
| [Bedrock Eras](../bedrock-eras.md) | Modified | two record fields removed |
| [Block Construction](../bedrock-block-construction.md) | Modified | fee window removed |
| [Genesis Block](../bedrock-genesis-block.md) | Modified | fee window removed |
| [Execution Market](../execution-market.md) | Modified | fee routing |
| [Storage Markets](../storage-markets.md) | Modified | fee routing |
| [Cryptoeconomics Overview](../overview-cryptoeconomics.md) | Modified | reward description |
| [Anonymous Leaders Reward](../../deprecated/bedrock-anonymous-leaders-reward.md) | Modified | deprecated document, see open item 1 |

---

# Derivations

This part derives the properties of the mechanism in [Block Rewards](../block-rewards.md), which defines every symbol used here. R1 to R9 are its [Requirements](../block-rewards.md#requirements). P labels derived properties, S scenarios, I incentive results and F failure modes.

**Yield assumption.** Every Blend node also leads, so the whole block reward reaches stakers. Yield figures are averages over that stake. A staker who runs no Blend node earns only the 40% leader share. The [Cryptoeconomics Overview](../overview-cryptoeconomics.md#blend-service-and-consensus-leaders) describes the incentive for Blend nodes to lead.

## Requirements & Rationale

The architecture of Logos Blockchain fixes four constraints that shape the mechanism and this analysis:

- The leader reward of a block is a note whose spending does not reveal it, so a block reward cannot be assigned to an identified proposer.
- Execution base fees and Permanent Storage fees are routed to a rewards pool and not paid directly to a proposer.
- The reward is a function of network-wide state, not of proposer-local or single-transaction data.
- Rewards are computed per block. The leader share is paid in the block and the Blend share per epoch.

The mechanism must meet requirements R1 to R9, stated in [Requirements](../block-rewards.md#requirements). Each is discharged by a result in this RFC.

The subsections below record why the mechanism has the form specified. The results that follow do not depend on them.

#### Choice of indicator

The release is anchored to the inferred total stake rather than to a block height or a transaction count. A block height tracks time but says nothing about the state of the chain. A per-transaction count is manipulable by the proposer.

#### The staking loop

The loop is closed. A larger deviation raises the block reward, a higher block reward raises the staking yield, and a higher yield attracts stake, which reduces the deviation. Fee revenue reinforces the same loop from the other side, since it adds to the yield without displacing the release.

#### Response above target

When $`\delta_t < 0`$ the response is clamped at zero rather than reversed, since the mechanism has no instrument for reducing stake.

#### Parameter values

See [Parameter rationale](#parameter-rationale).

## Key Findings

Under the adopted parameters, the analysis shows:

- The mechanism never mints. Net emission over the life of the chain is at most $`B_0 = 10^9`$ LOGOS, that is $`10\%`$ of $`S_{cap}`$ (P1, P5).
- The released component is at most $`c`$ per block, that is $`1\%`$ of $`S_{cap}`$ per year, at any fee level. The block reward itself has no upper bound (P3).
- Fees and releases are additively separable. The reserve drains at $`A_t c`$ whether the chain is empty or busy, so adoption does not extend the horizon (P4, P8, I2).
- The reserve lasts $`Y / \bar{A}`$ years. That is $`10`$ years at a saturated controller, and indefinitely once the stake target is met (P8).
- Reserve exhaustion is absorbing, up to the Blend rewards that return to the reserve. It removes $`4\%`$ to $`20\%`$ of annual staking yield in one block, for security levels from $`25\%`$ down to $`5\%`$. The loss is largest where the chain is weakest (F1).
- Inflating fees is a loss for any participant that does not earn the whole Blend share. A leader paying fees in its own block recovers $`40\%`$ of what reaches the rewards pool, and loses the rest unless it earns part of the Blend share. The effect on the block reward is still unbounded (I1, F5).
- With an empty reserve, the equilibrium security level is proportional to fee coverage and is not capped at the target (F2).
- The mechanism has no value accrual, and circulating supply, counting the Blend share as paid at once, falls only by the Blend rewards that return to the reserve (F4).

## Analysis

Refer to [Notation](../block-rewards.md#notation) and [Parameters](../block-rewards.md#parameters) for the definition of the parameters.

### P1. Conservation

Let $`S_t`$ be the circulating supply, counting the Blend share of the rewards as paid at once, and $`S^{tot}_t = S_t + P_t + B_t`$. At every block the fees and the release enter the rewards pool, and the pool pays their sum $`R_t = R^{\text{block}}_t + \iota_t`$ out,

$$
\Delta S_t + \Delta P_t + \Delta B_t = \underbrace{(R_t - R^{\text{block}}_t)}_{\text{circulation}} + \underbrace{(R^{\text{block}}_t + \iota_t - R_t)}_{\text{rewards pool}} + \underbrace{(- \iota_t)}_{\text{reserve pool}} = 0 .
$$

Every term cancels against another, and no flow appears in only one stock. The rewards pool term is zero by itself, so $`P_t = 0`$ between blocks.

At the first block of an epoch, the part $`\rho`$ of the Blend reward that is not distributed adds $`+ \rho`$ to $`\Delta B_t`$ and $`- \rho`$ to $`\Delta S_t`$, which cancel. So

$$
S^{tot}_t = S^{tot}_0 \qquad \text{for every } t .
$$

The Blend share is not paid at once. It waits in $`E_t`$, which holds `blend_rewards_pending` and `blend_rewards_closed`. Taking it out of $`S_t`$ splits one term in two and leaves the sum unchanged.

Every flow is a transfer between stocks:
* the block's fees move tokens out of circulation to the rewards pool,
* a release moves them from the reserve pool to the rewards pool,
* the block reward moves them from the rewards pool, the leader share into circulation and the Blend share into $`E_t`$, and
* the payment of a Blend reward moves them from $`E_t`$ into circulation, and what it does not distribute into the reserve pool.

The mechanism never mints. This discharges R1.

The [Proof of Work Reward Pool](../overview-cryptoeconomics.md#proof-of-work-reward-pool) is a stock of the same kind, holding tokens allocated at genesis and topped up by the share of the fees diverted before they reach $`P_t`$, and paying them into circulation as claims are made. It joins the controlled total, which is $`S_t + P_t + B_t + W_t`$, writing $`W_t`$ for this pool, or $`S_t + P_t + B_t + W_t + E_t`$ with the Blend share taken out of $`S_t`$, and is constant for the same reason: every movement is between stocks. Net circulating growth over the reserve's life is bounded by $`B_0 + W_0`$, the two stocks that begin full and drain into circulation.

Conservation holds at every block, whether or not it opens an epoch.

### P2. The Blend share accrues within an epoch and closes at the next

The leader share $`\lfloor 2 R_t / 5 \rfloor`$ is paid in the block that accrues it and creates no obligation. The Blend share is the rest. Within epoch $`e`$ the pending Blend share is the running sum

$$
E^{pend}_t = \sum_{\tau \le t \,:\, \varepsilon_\tau = e} \left( R_\tau - \left\lfloor \frac{2 R_\tau}{5} \right\rfloor \right) ,
$$

which is non-decreasing in $`t`$ and reaches $`\Pi_e`$ at the last block of the epoch. The first block of the next epoch moves $`\Pi_e`$ into the closed Blend share and resets the pending one to zero before its own reward accrues. The pending Blend share therefore holds no balance across epochs, which discharges R9.

The closed Blend share is paid at the first block of the epoch after that. Its only outflows are the Blend reward notes and what they do not use, $`\rho`$, which returns to the reserve pool. $`\rho`$ is the whole of $`\Pi_e`$ when no reward is calculated. Otherwise it is the remainder of the division of $`\Pi_e`$ by the number of base and premium rewards of [Reward Calculation](../blend-protocol.md#reward-calculation), hence below twice the number of declared nodes, in LEPTA.

R9 separates accrual from payment. Without it the pending Blend share would be a free variable and the conservation argument would not close at any single point in time.

The settled amount decomposes into a fee-funded and a reserve-funded part. Up to one LEPTON per block,

$$
\Pi_e \;=\; \underbrace{\frac{3}{5} \sum_{t \,:\, \varepsilon_t = e} R^{\text{block}}_t}_{\text{unbounded by the protocol}} \; + \; \underbrace{\frac{3}{5} \sum_{t \,:\, \varepsilon_t = e} \iota_t}_{\le \, \frac{3}{5} c \text{ per block}} ,
$$

where the second term is at most $`\frac{3}{5} L c = 1.233 \cdot 10^6`$ LOGOS, or $`0.012\%`$ of $`S_{cap}`$, over an epoch of $`L`$ blocks, by [P3](#p3-block-reward-bounds-and-monotonicity). The first is bounded only by conservation, $`E_t \le S^{tot}_0`$. Implementations must size the accumulators against the conservation bound, not against the reserve-funded part, per [P10](#p10-integer-arithmetic-bounds).

R6 is discharged by the accounts together. The rewards pool is emptied by every block, the Blend share is paid out epoch by epoch, and what is not distributed returns to the reserve pool, from which the release rule draws. No stock accumulates a balance without a release rule.

### P3. Block reward bounds and monotonicity

$$
R^{\text{block}}_t \;\le\; R_t \;\le\; R^{\text{block}}_t + c , \qquad 0 \;\le\; \iota_t \;\le\; c , \qquad \frac{\partial R_t}{\partial A_t} = \begin{cases} c, & A_t c < B_{t-1} \\ 0, & A_t c > B_{t-1} . \end{cases}
$$

The lower bound follows from $`\iota_t \ge 0`$, the upper from $`A_t \le 1`$ and the clamp. The block reward is non-decreasing in the controller, so raising the release never reduces the amount paid.

The sensitivity to the controller is the constant $`c`$. Monotonicity therefore needs no condition on the fee level: because the two components are additively separable, per [P4](#p4-the-two-components-are-additively-separable), no fee flow can drive the derivative to change sign, and no cap on the fee term is required to keep it non-negative.

The block reward has no upper bound. $`R_t`$ grows without limit with the fee flow, and downstream protocols must not assume any ceiling on it. What is bounded is the released component: $`\iota_t \le c`$ holds unconditionally, in every state and at any fee level, as a direct consequence of $`A_t \le 1`$, so gross emission into circulation is at most $`c`$ per block, that is $`I_{max} S_{cap}`$ per year. This discharges R5.

R3 follows for the released component: $`\iota_t > 0`$ whenever $`A_t > 0`$ and $`B_{t-1} > 0`$. The second condition is not automatic, and [P7](#p7-the-reserve-reaches-zero-in-finite-time) is what scopes it.

#### Corollary: the release-funded yield profile

Annualizing $`\iota_t`$ against the staked base gives the yield the release alone delivers, before fees:

$$
r^{\iota}(D_t) = \frac{A_t \, I_{max} S_{cap}}{D_t} = \begin{cases}
\dfrac{I_{max} S_{cap}}{D_t} , & D_t \le D_{target} - \Lambda \\[2ex]
\dfrac{I_{max} S_{cap}}{\Lambda} \cdot \dfrac{D_{target} - D_t}{D_t} , & D_{target} - \Lambda < D_t < D_{target} \\[2ex]
0 , & D_t \ge D_{target} .
\end{cases}
$$

$`r^{\iota}`$ is strictly decreasing in $`D_t`$ on $`(0, D_{target})`$ and continuous at both breakpoints. Three readings follow, and the middle one is the calibration statement for $`c`$.

- As $`D_t \rightarrow 0`$ the yield diverges. This is the bootstrap incentive, and it is bounded only by the reserve, not by the rule.
- The reference base for a full release is the saturation boundary $`D_{target} - \Lambda`$, not the target. There the release is still at $`c`$ and the yield takes its minimum over the saturated region, $`I_{max} S_{cap} / (D_{target} - \Lambda)`$, which is $`4.0\%`$ on a base of $`2.5 \cdot 10^9`$ LOGOS at the adopted parameters. Quoting the release yield at $`D_{target}`$ instead is misleading: at the target $`A_t = 0`$, the release is zero, and the block reward is pure fee recycling. Quoting it against $`\Lambda`$ is also wrong, since $`\Lambda`$ is a shortfall rather than a staked base, and $`I_{max} S_{cap} / \Lambda = 20\%`$ is the yield on a base of a $`5\%`$ security level, which is not a distinguished point of the mechanism.
- Across the proportional band the yield falls from $`4.0\%`$ to zero, so the band is where the subsidy is withdrawn rather than where it is delivered.

![Release-funded yield against the security level](RFC-430-block-rewards-pay-fees-in-full-and-release-from-the-reserve/assets/release-yield.png)

> <sub>Figure 2. The release-funded yield $`r^{\iota}`$ against the security level $`\theta = D_t / S_{cap}`$. The left panel covers the full range, the right panel resolves the proportional band. Fee revenue is not included.</sub>

$`r^{\iota}`$ is also the quantity that vanishes at reserve exhaustion. The cliff is the whole of $`r^{\iota}(D_t)`$ lost in one block, and the $`4.00\%`$ row of that table is this corollary evaluated at the saturation boundary.

### P4. The two components are additively separable

$$
R_t = \underbrace{R^{\text{block}}_t}_{\text{fee pass-through}} \; + \; \underbrace{\min \lbrace A_t c, \, B_{t-1} \rbrace}_{\text{function of } (D_t, B_{t-1}) \text{ alone}} , \qquad \frac{\partial^2 R_t}{\partial R^{\text{block}}_t \, \partial A_t} = 0 .
$$

The block reward is a sum of one term in the fee flow and one term in the security and reserve state, with no interaction. Fees and released rewards are independent.

Four consequences run through the rest of this RFC.

- **Emission does not fall with adoption.** The reserve drains at $`A_t c`$ whether the chain is empty or saturated. See [I2](#i2-staking-response-to-fee-revenue) for the magnitude and [P8](#p8-reserve-horizon) for the effect on the horizon.
- **The controller does not damp fee variance.** See [P9](#p9-block-reward-variance-equals-fee-variance).
- **Fee manipulation cannot move the release.** An attacker who inflates $`R^{\text{block}}_t`$ changes $`\iota_t`$ by nothing. See [I1](#i1-inflating-fees-is-not-profitable-but-its-effect-is-unbounded).
- **The reward is linear in the fee.** The amount reaching recipients depends on the mean of the fee distribution and not on its dispersion, so the calibration needs no dispersion input.

### P5. Closed form for the stock dynamics

The reserve pool has one outflow, $`\iota_t`$, and one inflow, the Blend rewards that return to it. Write $`\mathcal{A}_t = \sum_{s \le t} A_s`$ for the cumulative controller and $`\mathcal{R}_t`$ for the Blend rewards returned up to block $`t`$. While the clamp does not bind,

$$
B_t = B_0 + \mathcal{R}_t - c \, \mathcal{A}_t .
$$

While the Blend service runs, $`\mathcal{R}_t`$ is a division remainder below twice the number of declared nodes, in LEPTA, per epoch, against a release of up to $`L c = 2.055 \cdot 10^{15}`$ LEPTA, and $`B_t = \max \lbrace 0, \; B_0 - c \, \mathcal{A}_t \rbrace`$ holds to that precision. The results below set $`\mathcal{R}_t = 0`$ unless they say otherwise. An epoch in which no Blend reward is calculated is the exception: it returns its whole Blend share, $`60\%`$ of its fees and releases.

The recursion is additive, which is what [P7](#p7-the-reserve-reaches-zero-in-finite-time) turns on.

Circulating supply is the mirror image. Counting the Blend share as paid at once, the fee term cancels within each block:

$$
S_t - S_{t-1} = R_t - R^{\text{block}}_t = \iota_t \;\ge\; 0 ,
$$

and the Blend rewards returned to the reserve lower it by the same amount. Circulating supply is therefore non-decreasing at every block that returns nothing, and strictly increasing at every such block with a positive release. Total net emission over the life of the chain is

$$
B_0 - B_t \;\le\; B_0 \;=\; I_{max} S_{cap} Y \;=\; 10^9 \text{ LOGOS} ,
$$

that is $`10\%`$ of $`S_{cap}`$, reached exactly when the shortfall persists for the full horizon. The supply that can be spent is $`S_t - E_t`$. It lags by the Blend share of one to two epochs, which is fee-dependent and unbounded by the protocol, per [P2](#p2-the-blend-share-accrues-within-an-epoch-and-closes-at-the-next).

### P6. The reserve pool covers every released reward

Released rewards are the only debit from the reserve pool, since the fees never enter it. The clamp gives the bound directly:

$$
\iota_t = \min \lbrace A_t c, \; B_{t-1} \rbrace \;\le\; B_{t-1} \qquad \Longrightarrow \qquad B_t \ge 0 \ \text{ for every } t .
$$

Three consequences follow.
* The clamp is load-bearing and cannot be dropped. Nothing else bounds $`A_t c`$ against $`B_{t-1}`$: the unclamped release would exceed the balance for every block with $`B_{t-1} < A_t c`$, which is reached with certainty under a persistent shortfall. Without the clamp the mechanism would debit tokens it does not hold and R1 would fail. The consensus rule therefore contains a branch on the reserve balance.
* R4 holds. $`\min`$ of two continuous functions is continuous, so $`R_t`$ is continuous in $`D_t`$, in $`R^{\text{block}}_t`$ and in $`B_{t-1}`$, and no threshold produces a jump in the amount paid as a function of the state. What is not continuous is the realized time path, treated in [P7](#p7-the-reserve-reaches-zero-in-finite-time).
* Flow order remains free. The fee flow does not touch $`B_t`$, and $`\iota_t`$ is computed from $`B_{t-1}`$, so the two block flows commute and a node may apply them in any order. The Blend rewards returned at the first block of an epoch are credited before the release of that block is computed, so $`B_{t-1}`$ includes them there.

### P7. The reserve reaches zero in finite time

Assume the controller is bounded away from zero, $`A_t \ge \underline{A} > 0`$ for all $`t`$, and set the returned Blend rewards aside. Then $`\mathcal{A}_t \ge \underline{A} \, t`$, and by [P5](#p5-closed-form-for-the-stock-dynamics)

$$
B_t = 0 \qquad \text{for every } t \ge \frac{B_0}{c \, \underline{A}} ,
$$

a finite block height. Finite-time exhaustion is a direct consequence of the additive recursion: each block subtracts at least $`\underline{A} c`$ from a fixed balance, and no sequence of such subtractions is asymptotic.

The state $`B_t = 0`$ is absorbing up to the returned Blend rewards. The release is zero, so $`\Delta B_t = 0`$, and no other inflow can restore the reserve. R3 therefore holds only for $`t < T_{ex}`$, where $`T_{ex} = \min \lbrace t : \mathcal{A}_t \ge B_0 / c \rbrace`$.

Returned Blend rewards postpone $`T_{ex}`$ and, after it, are released again by the next blocks at up to $`A_t c`$ each. While the Blend service runs they are division remainders, and change nothing at the scale of a block reward. If no Blend reward is calculated for many epochs, $`60\%`$ of the fees and of the releases returns to the reserve, which then drains more slowly or not at all. That is a state in which the Blend service has failed, not a mode of funding the reserve.

The realized path terminates abruptly even though the rule is continuous in the state. Let $`t^\dagger`$ be the last block at which $`B_{t-1} > 0`$. The release sequence is

$$
\ldots, \; A c, \; A c, \; \underbrace{B_{t^\dagger - 1}}_{< \, A c}, \; 0, \; 0, \; \ldots
$$

so the per-block release falls from $`Ac`$ to zero across two consecutive blocks, a drop of up to $`c`$. The consequence for the staking yield is [F1](#f1-terminal-reserve-exhaustion-and-the-yield-cliff).

### P8. Reserve horizon

Under a time-averaged controller $`\bar{A}`$, and with the returned Blend rewards set aside, the exhaustion time of [P7](#p7-the-reserve-reaches-zero-in-finite-time) is

$$
T_{ex}(\bar{A}) = \frac{Y}{\bar{A}} \ \text{ years} .
$$

| $`\bar{A}`$ | annual drain | horizon | blocks |
| --- | --- | --- | --- |
| $`1.00`$ | $`1.0 \cdot 10^8`$ LOGOS | $`10.0`$ yr | $`1.05 \cdot 10^7`$ |
| $`0.75`$ | $`7.5 \cdot 10^7`$ LOGOS | $`13.3`$ yr | $`1.40 \cdot 10^7`$ |
| $`0.50`$ | $`5.0 \cdot 10^7`$ LOGOS | $`20.0`$ yr | $`2.10 \cdot 10^7`$ |
| $`0.25`$ | $`2.5 \cdot 10^7`$ LOGOS | $`40.0`$ yr | $`4.20 \cdot 10^7`$ |
| $`0.10`$ | $`1.0 \cdot 10^7`$ LOGOS | $`100.0`$ yr | $`1.05 \cdot 10^8`$ |

![Reserve horizon and release path](RFC-430-block-rewards-pay-fees-in-full-and-release-from-the-reserve/assets/reserve-horizon.png)

> <sub>Figure 3. Reserve balance and released rewards for several values of the time-averaged controller. Fee revenue does not enter either panel.</sub>

Fee revenue does not move the horizon. Only the security state does, through $`\bar{A}`$.

One conservation property is worth stating. Because $`A_t = 0`$ whenever $`D_t \ge D_{target}`$, the reserve is frozen rather than drained in every state where the security target is met. The mechanism spends the reserve only in the states that call for it, so a chain that reaches its target early conserves the balance indefinitely.

### P9. Block reward variance equals fee variance

Conditional on the state, the release is deterministic, so

$$
\operatorname{Var} \left( R_t \mid D_t, B_{t-1} \right) = \operatorname{Var} \left( R^{\text{block}}_t \right) ,
$$

in every regime. The block reward carries the full variance of the fee flow, including during bootstrap.

The leader share is paid in the block, so the leader of a block bears its variance directly. The Blend share is summed over an epoch before it is paid, which averages it over the blocks of the epoch.

The absolute magnitude of that variance is small where the release dominates. Fee revenue is small in absolute terms in the deep-shortfall state, which is the state in which $`A_t`$ sits at one, so the variance the reward inherits there is small even though it is undamped.

The reserve drawdown path remains fully predictable, since $`\iota_t`$ is a deterministic function of $`D_t`$ and $`B_{t-1}`$. It is the amount paid, not the amount emitted, that inherits the fee variance.

### P10. Integer arithmetic bounds

The fee term enters the integer rule exactly, with no scaling and no floor. All approximation error in $`R_t`$ is therefore confined to the released component.

The largest intermediate of the rule is

$$
\max \lbrace \Lambda^{\ast} M, \; M c^{\ast} \rbrace = \Lambda^{\ast} M = 2.15 \cdot 10^{27} ,
$$

which fits in `int128` with a factor of $`7.9 \cdot 10^{10}`$ of headroom. `uint64` is insufficient by eight orders of magnitude.

The Blend share of an epoch has a reserve-funded part of about $`\frac{3}{5} L c^{\ast} \approx 1.23 \cdot 10^{15}`$ LEPTA. The only bound on the total is conservation, $`E_t \le S_{cap}^{\ast} = 10^{19}`$ LEPTA. The same bound holds for every stock. A `TokenValue`, a `uint64`, accommodates it with a factor of $`1.84`$ of headroom.

## Scenario Analysis

The state space is $`(\theta, B)`$. Fee coverage $`u = R^{\text{block}}_t / c`$ is used only as a convenient unit for the fee flow; by [P4](#p4-the-two-components-are-additively-separable) it selects no regime and enters every reward additively.

### S1. Bootstrap

State: $`\theta_t \rightarrow 0`$, $`B \approx B_0`$, $`u`$ small.

$`A_t = 1`$, so $`\iota_t = c`$ and $`R_t = R^{\text{block}}_t + c`$. The release is at its maximum, against a small staked base, so the yield is high and the incentive to stake is maximal. The reserve drains at the full rate and the horizon is $`Y = 10`$ years if the state persists.

The reward is not deterministic since it carries the block's fees, per [P9](#p9-block-reward-variance-equals-fee-variance).

### S2. Target reached, no usage

State: $`\theta_t \ge 30\%`$, $`u = 0`$.

$`A_t = 0`$, so $`\iota_t = 0`$ and $`R_t = 0`$. The mechanism pays nothing: there are no fees to recycle and no security shortfall to justify a release. The reserve is stationary.

Stake then falls, $`A_t`$ rises, and the release resumes. The loop is self-correcting for as long as the reserve lasts. Its equilibrium is treated in [F2](#f2-persistent-under-funding-is-a-solvency-constraint-not-a-mechanism-defect).

### S3. Proportional band

State: $`\theta_t = 27.5\%`$.

$`\delta_t = 1/12`$ and $`\delta^\ast = 1/6`$, so $`A_t = 0.5`$ and $`R_t = R^{\text{block}}_t + 0.5 c`$. The annualized release is $`5 \cdot 10^7`$ LOGOS and the horizon is $`20`$ years, per [P8](#p8-reserve-horizon). This is the regime the mechanism is designed to spend most of its life in, and it is the only one in which the controller is doing proportional work.

### S4. High adoption

State: $`u = 3`$, $`\theta_t \ge 30\%`$.

$`A_t = 0`$, so $`\iota_t = 0`$ and $`R_t = 3c`$. The whole fee flow reaches recipients, the reserve is untouched, and circulating supply, counting the Blend share as paid at once, is unchanged.

| Over 40 years at $`u = 3`$ | Amount |
| --- | --- |
| Paid to recipients | $`1.2 \cdot 10^{10}`$ LOGOS |
| Net removed from circulation | $`0`$ |
| Reserve at the end | $`B_0`$ |

Fee revenue above the security budget is income to be distributed.

Assume the security level later falls. Then $`A_t > 0`$ and the release resumes, against a balance of at most $`B_0`$. There is no counter-cyclical buffer: while the Blend service runs, the reserve does not grow during high usage, so no value accumulated in the good states is available when security has to be repurchased.

### S5. Depleted reserve, security below target

State: $`B = 0`$, $`\theta_t < 25\%`$, $`u = 0.5`$.

$`A_t = 1`$ but $`\iota_t = 0`$, so $`R_t = R^{\text{block}}_t`$. The controller is saturated and the mechanism is inert: it is calling for the maximum release and has nothing to release.

The path into this state and the date of arrival are the subject of [F1](#f1-terminal-reserve-exhaustion-and-the-yield-cliff). The security level it settles at, as a function of fee coverage, is [F2](#f2-persistent-under-funding-is-a-solvency-constraint-not-a-mechanism-defect).

### S6. Fee volatility

By [P9](#p9-block-reward-variance-equals-fee-variance) the block reward inherits the fee variance in full, in every regime, and the band $`[R^{\text{block}}_t, R^{\text{block}}_t + c]`$ has constant width $`c`$ in the controller rather than a width that closes as the network matures.

Dispersion does not matter. Because the reward is linear in the fee, the mean reward over $`N`$ blocks depends only on the mean fee, so no Jensen gap arises and the calibration takes no dispersion input.

## Incentive Analysis

### I1. Inflating fees is not profitable, but its effect is unbounded

Assume a participant submits transactions solely to raise $`R^{\text{block}}_t`$ and pays base and storage fees $`F`$. The share $`\beta`$ diverted to the [Proof of Work Reward Pool](../overview-cryptoeconomics.md#proof-of-work-reward-pool), `POW_SHARE / SHARE_DEN`, does not reach the rewards pool. By [P4](#p4-the-two-components-are-additively-separable) the block reward rises by exactly $`(1 - \beta) F`$ and the release is unchanged. Let $`\kappa \in [0,1]`$ be the participant's combined share of the leader and Blend shares of that reward. The net position is

$$
\kappa (1 - \beta) F - F \;\le\; -(1 - \kappa) F \;\le\; 0 .
$$

The strategy is a strict loss for every participant with $`\kappa < 1`$, which discharges R7.

The value of $`\kappa`$ depends on whose block carries the transactions. The leader share is paid to the leader of the block, so with $`s_{blend}`$ the participant's share of the Blend reward and $`s_{leader}`$ its probability of leading a block,

| Transactions included in | $`\kappa`$ | $`s_{blend} = 0`$ | $`s_{blend} = 20\%`$ |
| --- | --- | --- | --- |
| The participant's own block | $`0.4 + 0.6 \, s_{blend}`$ | $`0.40`$ | $`0.52`$ |
| Any block, in expectation | $`0.4 \, s_{leader} + 0.6 \, s_{blend}`$ | $`0.4 \, s_{leader}`$ | $`0.4 \, s_{leader} + 0.12`$ |

The first row is the relevant one for a leader, which chooses the content of its block. A leader with no Blend share loses at least $`0.6 F`$, whatever its stake.

Three qualifications bound the strength of the result:
* The favourable-case bound is $`-\beta F`$, reached at $`\kappa = 1`$, and it is zero if an era sets $`\beta = 0`$. $`\kappa = 1`$ requires the whole Blend reward, so the guarantee rests on $`s_{blend} < 1`$. The protection is structural rather than mechanical: it comes from the distribution architecture, not from the reward rule.
* The loss is the price of an attack, not a bar to it. A leader can fill its block with its own transactions to raise the base fee for every user, and pays at least $`(1 - \kappa) F`$ for it. The base fee responds to the smoothed usage of [Execution Market](../execution-market.md), which limits the effect of one block.
* Magnitude is not bounded. Recovery is $`\kappa (1 - \beta) F`$, linear in the spend and unbounded, and so is the reward it inflates. Profitability is excluded; effect is not. See [F5](#f5-the-settled-reward-is-not-a-bounded-signal).

The attack triggers no emission, since $`\iota_t`$ is independent of fees. Fee concentration is therefore not available as a griefing strategy against the rewards of others.

### I2. Staking response to fee revenue

$`\partial R_t / \partial R^{\text{block}}_t = 1`$. A portion of the base fees and all the priority fees passes to stakers, so it raises the yield, attracts stake, and reduces the shortfall. This indirect channel is the only route by which fee revenue conserves the reserve.

There is no direct channel. Fee revenue does not displace the release within the block, so at $`A_t = 1`$ the reserve drains at $`c`$ per block at every fee level, from $`u = 0`$ upward.

Whether this is the right behaviour depends on a judgement the mechanism does not encode. The case for it is that fee revenue does not itself buy security; stake does, and the reward must be large enough to attract stake regardless of where the reward comes from. The case against is visible at $`u = 1`$ and $`\theta = 25\%`$: the annual fee flow is $`10^8`$ LOGOS against a staked base of $`2.5 \cdot 10^9`$, a fee yield of $`4.0\%`$, already above the $`3.33\%`$ reservation yield. Stake is rising on fees alone, and the mechanism nonetheless releases at the full rate and doubles the yield to $`8\%`$.

The waste is transient, because the stake it attracts drives $`A_t`$ to zero and stops the release. It is bounded by the length of the transition rather than by any parameter, and it is drawn from a reserve that [P7](#p7-the-reserve-reaches-zero-in-finite-time) shows to be finite.

### I3. Under-reporting the stake KPI

Assume $`D_t`$ can be biased downward. This implies a higher $`A_t`$ and a larger release. The gain per block is $`c \, \Delta A_t \le c`$, flat and independent of the fee level, so the attack pays as much on a mature fee-rich chain as on a young one.

The cumulative magnitude is still bounded by $`B_0`$, and the attack cannot create tokens: it transfers reserve value forward in time.

The attack carries no marginal cost signal. The release stays at $`A_t c`$ until the reserve is empty, at which point it stops entirely, so the only feedback is terminal. What the attack brings forward is the cliff of [F1](#f1-terminal-reserve-exhaustion-and-the-yield-cliff).

## Failure Modes

### F1. Terminal reserve exhaustion and the yield cliff

Assume the shortfall persists to $`T_{ex}`$. By [P7](#p7-the-reserve-reaches-zero-in-finite-time) the reserve reaches zero at a finite block, the state is absorbing up to the returned Blend rewards, and the release drops from $`A_t c`$ to zero across two consecutive blocks. Annualized, the staking yield loses $`I_{max} S_{cap} A_t / D_t`$ at that instant.

| $`\theta`$ at exhaustion | $`D`$ | released APY lost in one block, $`A = 1`$ |
| --- | --- | --- |
| $`25\%`$ | $`2.5 \cdot 10^9`$ LOGOS | $`4.00\%`$ |
| $`20\%`$ | $`2.0 \cdot 10^9`$ LOGOS | $`5.00\%`$ |
| $`15\%`$ | $`1.5 \cdot 10^9`$ LOGOS | $`6.67\%`$ |
| $`10\%`$ | $`1.0 \cdot 10^9`$ LOGOS | $`10.00\%`$ |
| $`5\%`$ | $`5.0 \cdot 10^8`$ LOGOS | $`20.00\%`$ |

The cliff is largest exactly where the chain is weakest, because the lost yield is $`I_{max} S_{cap} / D`$ and $`D`$ is small in the states where exhaustion is reached. This is the destabilizing configuration: exhaustion removes a double-digit yield, stake leaves in response, $`D`$ falls further, $`A_t`$ pins at one, and the controller is left calling for a maximum release against an empty account. The mechanism has no instrument in that state and no path back.

There are four possible mitigations: 
* A refill edge into $`B_t`$ sized to the fees would let the reserve recover, and is the only one that addresses the absorbing character of the state. The return of undistributed Blend rewards is such an edge in form but not in size, per [P7](#p7-the-reserve-reaches-zero-in-finite-time).
* A throttle scaling the release by the reserve balance converts exhaustion into an asymptote and is the only one that removes the cliff rather than moving it. 
* A hard floor $`B_{min}`$ below which the release stops does not help: it converts one cliff into an earlier and smaller cliff plus a permanently stranded balance. 
* A governance top-up moves the problem outside the mechanism.

### F2. Persistent under-funding is a solvency constraint, not a mechanism defect

Assume the reserve is empty and the annual fee flow is $`\Phi_{fee} = u \cdot I_{max} S_{cap}`$. The block reward is $`R^{\text{block}}_t`$. Let $`r_{req}`$ be the reservation yield of a marginal staker. The equilibrium stake solves $`\Phi_{fee} / D^\ast = r_{req}`$, hence

$$
\frac{D^\ast}{S_{cap}} = \frac{u \cdot I_{max}}{r_{req}} .
$$

| $`u`$ | $`D^\ast/S_{cap}`$ |
| --- | --- |
| $`0.01`$ | $`0.3\%`$ |
| $`0.05`$ | $`1.5\%`$ |
| $`0.10`$ | $`3.0\%`$ |
| $`0.25`$ | $`7.5\%`$ |
| $`0.50`$ | $`15.0\%`$ |
| $`1.00`$ | $`30.0\%`$ |
| $`1.50`$ | $`45.0\%`$ |
| $`2.00`$ | $`60.0\%`$ |

at $`r_{req} = 3.33\%`$.

The reachable equilibrium security level is proportional to fee coverage, and no reallocation of payout weights changes this, because the mechanism cannot distribute tokens it does not hold.

The equilibrium is not capped at the target. Since the fee term enters the reward uncapped, a chain with fee revenue at twice the security budget sustains a $`60\%`$ security level rather than stalling at $`\theta_{target}`$.

The unsaturated form should not be read far past $`u \approx 1.5`$. The [rationale for $`D_{target}`$](#parameter-rationale) notes that chains with utility exhibit a negative relation between usage and staking ratio, so a high-$`u`$ chain is unlikely to sustain a high $`D^\ast/S_{cap}`$ in practice, and the table's upper rows are an upper bound.

### F3. Sensitivity to the saturation shortfall

$`\Lambda`$ sets the width of the proportional band and is the only parameter shaping the emission path.

| $`\Lambda / S_{cap}`$ | $`\delta^\ast`$ | taper begins at $`\theta`$ |
| --- | --- | --- |
| $`1.2\%`$ | $`0.040`$ | $`28.8\%`$ |
| $`3.0\%`$ | $`0.100`$ | $`27.0\%`$ |
| $`5.0\%`$ | $`0.167`$ | $`25.0\%`$ |
| $`9.0\%`$ | $`0.300`$ | $`21.0\%`$ |

The band runs from the taper point to $`\theta_{target} = 30\%`$, so its width in $`\theta`$ is exactly $`\Lambda / S_{cap}`$, the first column.

A small $`\Lambda`$ holds $`A_t = 1`$ across nearly the whole approach to target, which maximizes both the bootstrap incentive and $`\bar{A}`$, and therefore minimizes the horizon of [P8](#p8-reserve-horizon). A large $`\Lambda`$ starts the taper early, lowers $`\bar{A}`$ and lengthens the horizon, at the cost of a weaker bootstrap incentive.

The calibration is not about sensitivity. Through $`\bar{A}`$ and $`T_{ex} = Y / \bar{A}`$, $`\Lambda`$ sets the date of an absorbing failure.

### F4. No fee capture, and a monotone supply path

The reserve has no inflow from fees, so circulating supply, counting the Blend share as paid at once, falls only by the Blend rewards that return to the reserve, per [P5](#p5-closed-form-for-the-stock-dynamics). Value accrual through fee capture is not a property of this mechanism.

Total net emission over the chain's life is bounded by $`B_0`$, that is $`10\%`$ of $`S_{cap}`$, and reaches that bound exactly when the shortfall persists for the full horizon. A chain that meets its security target early emits less and strands the remainder in the reserve permanently, since no rule releases a balance under a satisfied target and no rule returns it to circulation.

F4 and [F1](#f1-terminal-reserve-exhaustion-and-the-yield-cliff) are the supply-side and security-side consequences of the same decision. Whether the absence of capture is acceptable is a question about the value of a contracting supply against the value of paying the whole fee flow to stakers, and the answer is not derivable from the mechanism.

### F5. The settled reward is not a bounded signal

The block reward $`R_t`$ and the settlement amount $`\Pi_e`$ are bounded only by conservation, per [P2](#p2-the-blend-share-accrues-within-an-epoch-and-closes-at-the-next). No protocol constant bounds them, and they scale with fee revenue without limit.

By [I1](#i1-inflating-fees-is-not-profitable-but-its-effect-is-unbounded) a participant can raise both without limit, at a cost of at least $`(1 - \kappa)`$ per unit of fees paid. Any downstream protocol that reads the block reward or the settled amount, or a staking yield derived from it, as evidence of organic demand can therefore be driven arbitrarily by an agent willing to burn value at a known rate. This is not an attack on the block reward mechanism, which remains solvent and unmanipulated in its emission, but it is an obligation on anything that consumes its output.

## Trade-offs

| Element | Buys | Costs |
| --- | --- | --- |
| Release decoupled from the fee flow, $`\iota_t = A_t c`$ | Additive separability [P4](#p4-the-two-components-are-additively-separable); monotonicity in the controller with no cap required [P3](#p3-block-reward-bounds-and-monotonicity); no dispersion or Jensen effect; fee manipulation cannot suppress the release [I1](#i1-inflating-fees-is-not-profitable-but-its-effect-is-unbounded) | The reserve drains at the full rate regardless of fee revenue [I2](#i2-staking-response-to-fee-revenue); adoption does not extend the horizon [P8](#p8-reserve-horizon) |
| No fee cap and no excess capture | The reward responds to demand without a ceiling; the equilibrium security level is not capped at $`\theta_{target}`$ [F2](#f2-persistent-under-funding-is-a-solvency-constraint-not-a-mechanism-defect); the whole fee flow reaches recipients [S4](#s4-high-adoption) | No value accrual, and supply is monotone non-decreasing [F4](#f4-no-fee-capture-and-a-monotone-supply-path); no fee refills the reserve, which is what makes [F1](#f1-terminal-reserve-exhaustion-and-the-yield-cliff) absorbing; the settled amount is unbounded as a signal [F5](#f5-the-settled-reward-is-not-a-bounded-signal); the manipulation bound is proportional to $`(1-\kappa)`$ and bounds profitability without bounding magnitude [I1](#i1-inflating-fees-is-not-profitable-but-its-effect-is-unbounded) |
| Solvency clamp on the release | One floor division and one $`\min`$ in the consensus rule; the closed form for the reserve is exact and additive [P5](#p5-closed-form-for-the-stock-dynamics) | The reserve reaches zero in finite time [P7](#p7-the-reserve-reaches-zero-in-finite-time); a yield cliff of up to $`20\%`$ APY at exhaustion [F1](#f1-terminal-reserve-exhaustion-and-the-yield-cliff); the consensus rule carries a branch on the reserve balance [P6](#p6-the-reserve-pool-covers-every-released-reward); under-reporting the KPI carries no marginal cost signal [I3](#i3-under-reporting-the-stake-kpi) |
| Controller driven by the security indicator alone | One interpretation per term, no double counting of the fee signal | Fee revenue affects the release only through the stake response [I2](#i2-staking-response-to-fee-revenue) |
| Per-block fee pass-through | No window in consensus state; the manipulation bound holds block by block | The block reward carries the full fee variance in every regime, including bootstrap [P9](#p9-block-reward-variance-equals-fee-variance) |
| Leader share paid in the block | No obligation toward the leaders is carried, and no claim is needed; unlinkability rests on the leader reward note, whose spending does not reveal it | A leader recovers $`40\%`$ of the pooled fees it pays in its own block with certainty, where a share of an epoch settlement would return it only in proportion to its stake [I1](#i1-inflating-fees-is-not-profitable-but-its-effect-is-unbounded); one truncation per block instead of per epoch |
| Epoch settlement of the Blend share $`\Pi_e`$ | The Blend reward of an epoch is divided once, by the activity of the epoch, and what is not distributed returns to the reserve | A settlement float is owed but unpaid for one to two epochs, fee-dependent and unbounded by the protocol [P2](#p2-the-blend-share-accrues-within-an-epoch-and-closes-at-the-next); the supply that can be spent lags the circulating supply by it |

## Parameter rationale

Here $`\delta_t = (D_{target} - D_t) / D_{target}`$ is the shortfall of inferred total stake, and $`\delta^\ast = \Lambda / D_{target}`$.

The calibrated parameters set four things: the target ($`D_{target}`$), the width of the proportional band ($`\Lambda`$), the maximum release rate ($`I_{max}`$) and the reserve lifetime ($`Y`$). The goal is to pay for security while stake is below target and to release nothing at or above it.

| Parameter | Value | Sets |
| --- | --- | --- |
| $`D_{target}`$ | $`3 \cdot 10^9`$ LOGOS | Stake at which the release stops |
| $`\Lambda`$ | $`5 \cdot 10^8`$ LOGOS | Shortfall at which the release is maximal |
| $`\alpha_d`$ | $`3/50`$ | The era record form of $`\Lambda`$ |
| $`I_{max}`$ | $`1\%`$ | Maximum annual release, as a fraction of $`S_{cap}`$ |
| $`Y`$ | $`10`$ years | Initial reserve, $`B_0 = 10^9`$ LOGOS |

The values of $`S_{cap}`$, $`\Delta_t`$, $`f`$ and the integer constants are listed in [Parameters](../block-rewards.md#parameters).

### The Saturation Shortfall ($`\Lambda`$)

$`\Lambda`$ is the stake shortfall, in LOGOS, at which the security controller reaches $`1`$. Expressed as a normalized deviation, it is $`\delta^\ast = \Lambda / D_{target}`$. At the adopted values $`\delta^\ast = 1/6`$, so $`A_t = 1`$ for a security level $`\theta \le 25\%`$ and falls linearly to $`0`$ at $`\theta = 30\%`$.

#### Width of the band against stake noise

$`\Lambda`$ should be chosen against the expected noise of the inferred total stake around its target. A narrow band turns that noise into swings between no release and full release. A wide band keeps the release small near the target.

Figure 1 applies both cases to the same path of $`\delta_t`$. The path starts at $`1`$, decays to within $`1\%`$ after $`2`$ years, and carries Gaussian noise with a standard deviation of $`0.01`$. With $`\delta^\ast = 1\%`$ the release keeps reaching the maximum. With $`\delta^\ast = 1/6`$ it stays close to zero once stake is at target.

![Release rate for a narrow and for the adopted proportional band](RFC-430-block-rewards-pay-fees-in-full-and-release-from-the-reserve/assets/release-rate.png)

> <sub>Figure 1. Annualized release $`I_{max} A_t`$ for two band widths, generated by [release-rate.py](RFC-430-block-rewards-pay-fees-in-full-and-release-from-the-reserve/assets/release-rate.py).</sub>

The controller responds to a shortfall and not to an excess. Noise centered on the target therefore still releases on average. For Gaussian noise of standard deviation $`\sigma \ll \delta^\ast`$, the mean annual release is about $`I_{max} \, \sigma / (\delta^\ast \sqrt{2 \pi})`$ of $`S_{cap}`$.

At $`\sigma = 0.1`$ the clamp at $`A_t = 1`$ already matters, and the mean release is $`0.23\%`$ of $`S_{cap}`$ per year.

#### Width of the band against yield

The release-funded yield over the saturated region is at least $`I_{max} S_{cap} / (D_{target} - \Lambda)`$. A wider band lowers the security level at which the full release starts and raises this floor.

| $`\Lambda`$ (LOGOS) | $`\delta^\ast`$ | Full release at or below $`\theta`$ | Yield floor at saturation |
| --- | --- | --- | --- |
| $`2.5 \cdot 10^8`$ | $`1/12`$ | $`27.5\%`$ | $`3.64\%`$ |
| $`5 \cdot 10^8`$ (adopted) | $`1/6`$ | $`25\%`$ | $`4.00\%`$ |
| $`10^9`$ | $`1/3`$ | $`20\%`$ | $`5.00\%`$ |
| $`1.5 \cdot 10^9`$ | $`1/2`$ | $`15\%`$ | $`6.67\%`$ |

The adopted band starts to withdraw the subsidy $`5`$ points of security level below the target.

#### The era record form ($`\alpha_d`$)

An era record does not carry $`\Lambda`$. It carries $`\alpha_d`$, and the node derives $`\Lambda = D_{target} \cdot I_{max} / \alpha_d`$ ([Era constants](../block-rewards.md#era-constants)). With $`I_{max} = 1\%`$ and $`\delta^\ast = 1/6`$ this gives $`\alpha_d = I_{max} / \delta^\ast = 3/50`$.

$`\Lambda`$ therefore depends on three record fields. An era that changes $`I_{max}`$ and keeps $`\alpha_d`$ also changes the band: at $`I_{max} = 2\%`$, $`\Lambda`$ doubles to $`10^9`$ LOGOS. To keep the band, such an era must scale $`\alpha_d`$ by the same factor as $`I_{max}`$.

### The Target Inferred Total Stake ($`D_{target}`$)

The target is a security level of $`\theta_{target} = D_{target} / S_{cap} = 30\%`$. The token supply has to cover three uses:

- Allocations to team, investors, ecosystem and others, subject to different vesting schemes.
- The security of the blockchain.
- Access to the blockchain utility.

The first allocation is fixed. The other two must be balanced, so that security is sufficient and access to utility stays easy.

Assume a constant growth rate of the inferred total stake:

- A higher target takes longer to reach, so the reserve releases more before the release stops.
- A lower target is reached sooner, so the reserve releases less.

There is no closed formula for the target. The rationale rests on observations of existing blockchains, using the [Staking Rewards](https://www.stakingrewards.com/assets/proof-of-stake?sort=real_reward_rate&timeframe=7d&order=asc&byChange=false&columns=staking_ratio%2Creal_reward_rate%2Ctotal_roi_365d%2Cinflation_rate) data on participation ratios.

Among chains that did not define a target upfront, utility and staked amount were negatively correlated at the time of writing. Logos Blockchain aims to be a chain with utility, so a very high target, above $`50\%`$, is not recommended. Many chains sit between $`30\%`$ and $`50\%`$, and the lower end of that range stops the release sooner.

### Maximum Release Rate ($`I_{max}`$)

$`I_{max}`$ caps the tokens released from the reserve into circulation per year. Nothing is minted. It sets the release cap $`c`$, the size of the reserve $`B_0`$ and, with $`\Lambda`$, the yield floor at saturation.

| $`I_{max}`$ | $`c`$ (LOGOS per block) | $`B_0`$ as a share of $`S_{cap}`$, $`Y = 10`$ | Yield floor at saturation, $`\Lambda = 5 \cdot 10^8`$ |
| --- | --- | --- | --- |
| $`1\%`$ (adopted) | $`95.13`$ | $`10\%`$ | $`4\%`$ |
| $`2\%`$ | $`190.26`$ | $`20\%`$ | $`8\%`$ |
| $`3\%`$ | $`285.39`$ | $`30\%`$ | $`12\%`$ |
| $`5\%`$ | $`475.65`$ | $`50\%`$ | $`20\%`$ |

The following information is available:

- Gold's supply grows by $`1\%`$ to $`2\%`$ per year.
- $`I_{max}`$ is the main variable behind node APY from releases while stake is below target.
- Analysis of other blockchain networks indicates that an $`8\%`$ emission rate is excessively high.

From this:

- $`I_{max} \lt 1\%`$ is too conservative. There is insufficient evidence to support it.
- $`I_{max}`$ between $`1\%`$ and $`3\%`$ is moderate.
- $`I_{max}`$ between $`3\%`$ and $`5\%`$ risks overpaying for security, and needs $`30\%`$ to $`50\%`$ of the supply in reserve.
- $`I_{max} \gt 5\%`$ is aggressive, and needs more than half of the supply in reserve.

The adopted value is $`I_{max} = 1\%`$, the low end of the moderate range and comparable to gold. It keeps the reserve at $`10\%`$ of $`S_{cap}`$ and the yield floor at saturation at $`4\%`$.

### Reserve Lifetime ($`Y`$)

$`Y`$ is the number of years the reserve lasts at a controller saturated at $`1`$. It sets $`B_0 = I_{max} S_{cap} Y`$, which is $`10^9`$ LOGOS at $`Y = 10`$.

Under a mean controller value $`\bar{A}`$, the reserve lasts $`Y / \bar{A}`$ years, longer with the Blend rewards that return to it. A larger $`Y`$ delays exhaustion and allocates more of the supply to the reserve at genesis. [Failure Mode F1](#f1-terminal-reserve-exhaustion-and-the-yield-cliff) describes what happens at exhaustion.
