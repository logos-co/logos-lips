# [RFC] Cryptarchia: Count finality in slots

**Motivation and proposal:** [PR #532](https://github.com/logos-co/logos-lips/pull/532)

## Change log

| **Revision** | **Description** | **Date** |
| --- | --- | --- |
| v1 | Initial RFC | 2026-11-10 |
| v2 | Merged master, and applied the wording again to its rewritten oracle zone document | 2026-11-17 |
| | The last round before the switch takes each tip from the peer that returned it, repeats its steps for each peer, names in its requests blocks that an honest peer is likely to hold, and waits at most `T_offline` for a peer that is not an IBD peer. Qualified the claim that one honest answer closes the case | |
| | A node restarts with the Bootstrap rule if it stopped under it, or if it cannot tell how long it was offline. It stores `c_loc`, `B_imm` and its fork choice rule together, where v1 recorded the switch with the result of its `commit` | |
| | `2·s_gen ≤ K` replaces `s_gen < K`. The `K` row states what `K` must hold. The Online rule visits forks by block ID | |
| | [The epoch nonce](#the-epoch-nonce) states what each nonce design gives, that 18 hours takes a nonce with a delay, what the nonce's RFC is to propose, and when it should be adopted | |
| | Corrected the floor's count by one honest uncle, "does not worsen", the restart path against the 15 s case, and two figures: 6.5 hours for 30 % after a deflated inference, and the limit of 2.628 on joining stake. Added honest stake offline, a split in halves, and the participation the epoch's waits need | |
| | Removed the statement that the node does not wait `s_gen` slots after Initial Block Download | |
| v3 | [The finality floor](#the-finality-floor) is sized with all of the stake building and every block `T_M` late. It is 1,291 occupied slots, where v2 had 1,019 from a third withholding at 10 s. Stake that does not build can now delay finality. Every figure that reads the floor follows | 2026-11-18 |
| | The figures on the specification's Blend take a delay per block in place of a scaled block rate ([Reproducing the figures](#reproducing-the-figures)) | |
| | The `K` row names a coalition of 30 % of the total active stake as its target `α_max`, where v2 named a third of the stake. It names a third disturbance, an inferred stake that is only the honest stake online, and requires 30 % to be held while at most two of the three hold together, where v2 required two cases, each alone. [What the finality window holds](#what-the-finality-window-holds) gives the waits | |
| | The epoch nonce stays as it is, where v2 required a nonce that resists grinding before genesis. The `K` row says that a coalition can bias the nonce. [The epoch nonce](#the-epoch-nonce) gives what the bound proves with it in every state of the row, what can be played, what grinding gives besides, and a sequential delay as an alternative | |
| | Corrected four figures against the study: the waits with two ground nonces, the depth rule's share at 15 s with today's nonce, the honest blocks a fork replaces, and the case of an undisturbed factor | |
| | [Reproducing the figures](#reproducing-the-figures) links the published study and the folder that holds every script behind the figures | |
| v4 | A restart that loads the Online rule and a tip at most `K` behind its clock skips the Prolonged Bootstrap Period, where v3 silenced every node for 24 hours after a common stop ([A restart after a short absence](#a-restart-after-a-short-absence)) | 2026-11-27 |
| | A node that starts from Genesis before slot `K` uses the Online rule, where v3 left the chain without an honest block for its first 24 hours ([A start from Genesis](#a-start-from-genesis)) | |
| v5 | Blend's message traversal time counts the last blend node's broadcast, 17 rounds, and a sender broadcasts directly at `T_M − η`, so a payload reaches every node within `T_M` on either path ([§7](#7-blend-counts-the-broadcast-of-the-payload)). `φ` is 1,238 | 2026-11-30 |
| | The conditions on `K` move to a Finality Window subsection that names the event, the bound, the coalition's powers, the slot convention of lateness and `D` in each disturbance | |
| | On equal density the Bootstrap rule takes the longer chain. Corrected how other rules read finality: SDP's snapshot, Blend's provider set at genesis, the oracle zone's waits, the record stored after the switch's `commit`, and the proposing rule | |
| v6 | `K` is 21 hours and `φ` is 1,457, with `T_M` at 17 s. [What the finality window holds](#what-the-finality-window-holds) names the bound its figures read, and every figure follows. `T_offline` gains a lower bound, and a node does not start outside its two bounds | 2026-12-17 |
| | A node that restarts under the Online rule runs `commit` only when Initial Block Download completes or is skipped ([The restart path](#the-restart-path)) | |
| | Merged master: the text follows its zero Prolonged Bootstrap Period and its completion of Initial Block Download | |
| v7 | Merged master and the uncle references branch: the specifications' versions follow master's revisions | 2026-12-24 |

## Reviewer Orientation

Read the PR's Motivation first.

| # | Priority | Document / Change | What to look for |
| --- | --- | --- | --- |
| 1 | Critical | **Start here** — [Cryptarchia Protocol](#affected-specifications): [the rule](#1-the-latest-immutable-block-is-counted-in-slots) | the `commit` loop, its first slot and its last slot; `K`, what it must hold, and `φ` ([What the finality window holds](#what-the-finality-window-holds), [The finality floor](#the-finality-floor)) |
| 2 | Critical | [Fork Choice Rule](#affected-specifications), [Cryptarchia Protocol](#affected-specifications): [both rules](#2-the-fork-choice-rules-read-the-age-of-a-fork-in-slots) | the Bootstrap test runs on every block; both rules visit forks by block ID; the Online rule loses its depth bound ([Comparing forks](#comparing-forks)) |
| 3 | Critical | **Start here** — [Bootstrapping & Synchronization](#affected-specifications): [the switch](#3-the-switch-to-online-runs-a-last-round-and-commit) | the last round takes each tip from the peer that returned it, and waits at most `T_offline` for a peer that is not an IBD peer; a fork whose common ancestor `commit` passes must not win after the switch, even across a restart; the rule a restart takes, what it loads, and when it skips the Prolonged Bootstrap Period; the rule of a start from Genesis before slot `K` ([The switch to Online](#the-switch-to-online)); a node that starts under the Online rule runs `commit` only when Initial Block Download completes or is skipped ([The restart path](#the-restart-path)) |
| 4 | High | [Cryptarchia Protocol](#affected-specifications): [the epoch schedule](#4-each-waiting-phase-lasts-longer-than-the-finality-window) | every epoch value stays as it is |
| 5 | Medium | [Cryptarchia Protocol, Fork Choice Rule, Bootstrapping & Synchronization](#affected-specifications): [two periods](#5-two-periods-stay-within-the-finality-window) | two density windows within `K`, and `T_offline` |
| 6 | Medium | [Total Stake Inference](#affected-specifications): [the count](#6-the-count-of-occupied-slots-takes-a-chain) | the inference's own count does not change |
| 7 | High | [Blend Protocol](#affected-specifications): [the traversal time](#7-blend-counts-the-broadcast-of-the-payload) | `T_M` counts the last broadcast; the sender's deadline stays at 15 rounds and is now `T_M − η` |
| 8 | Low | [Chores](#chores) | skim |

# Discussion

## What the finality window holds

`K` is 75,600 slots, 21 hours. This section gives the share of stake it holds at a chance of `1e-9` per block that a block made immutable is displaced. Under the worst case, every chance and wait of this section is the finality study's evaluation of the bound of Theorem 2 of Gaži, Ren and Russell ("Practical Settlement Bounds for Longest-Chain Consensus", ePrint 2022/1571): the function `wait_curve` of [`tools/simulators/finality`](https://github.com/logos-blockchain/research/tree/0df6f2bb239a8eee6f2ab9267bad3abb7d894b57/tools/simulators/finality) at commit `0df6f2bb` ([Reproducing the figures](#reproducing-the-figures)). Where this document gives a coalition's share, such as 30 % or a third, it is a share of the total active stake, the stake that takes part in the lottery, counted while all of the honest stake is online. It is not a share of the supply.

The figures use two delay models.

- **Worst case.** An adversary delivers every honest block as late as a bound `Δ` allows, taken at `Δ = 10` s, about the 99th percentile of delivery on the specification's Blend. The bound is read for a wait on the 1 s slot lottery. `K` binds every node, so it must hold under this model.
- **Random delay.** Blocks take Blend's mixing delays, measured in a simulation of 1,000 nodes. Only the private attack is played, with honest relays.

The figures take the epoch nonce as unbiased, a nonce that **cannot be ground**: it gives an adversary no choice among nonces. That is the premise of the `K` row. The nonce of the specification can be ground. The two rows on today's nonce, and [The epoch nonce](#the-epoch-nonce), give what that costs.

The wait that holds that chance, in hours, with an unbiased nonce unless the row names today's:

| Case | 30 % | a third |
| --- | --- | --- |
| Worst case at 10 s | 5.9 | 10.1 |
| Worst case at 10 s, today's nonce, one ground nonce | 13.6–14.1 | 25.9–26.7 |
| Worst case at 10 s, today's nonce, two ground nonces | 16.1–18.7 | 38.3–42.0 |
| Worst case at 10 s, after a deflated inference | 6.4 | 12.4 |
| Worst case at 10 s, 90 % of the honest stake online | 8.4 | 16.2 |
| Worst case at 10 s, 90 % of the honest stake online, after a deflated inference | 9.8 | 23.5 |
| Worst case at 17 s | 11.5 | 22.2 |
| Worst case at 17 s, after a deflated inference | 20.7 | 60.3 |
| Worst case at 17 s, 90 % of the honest stake online | 17.6 | 41.6 |
| Worst case at 17 s, 90 % of the honest stake online, after a deflated inference | 40.2 | > 166 |
| Worst case at 20 s | 16.1 | 33.5 |
| Random delay | 3.1 | 5.1 |

- The ranges span two bounds on the grinding factor. The proof holds at the upper one. Neither end is an attack.
- A share that a window holds is rounded down to a tenth of a percent.
- The `K` row of the specification names three disturbances, and requires a coalition of 30 % of the total active stake to be held while at most two of them hold together. It takes the epoch nonce as unbiased, which is a nonce that cannot be ground. The disturbances are a delay of `T_M`, 17 s, in place of 10 s, a tenth of the honest stake offline, and a deflated inference, where the inferred stake is only the honest stake that is online.
- Against 30 %, each disturbance alone needs 11.5, 8.4 and 6.4 hours. Two together need more. A delay of 17 s needs 17.6 hours with a tenth of the honest stake offline, and 20.7 after a deflated inference. A tenth of the honest stake offline after a deflated inference needs 9.8 hours at 10 s. So the row asks for 20.7 hours, and 21 hours leaves 0.3.
- All three together need 40.2 hours against 30 %, and after 21 hours the chance of displacement is then `2.1·10^-5` per block. Through all three, 21 hours holds 27.8 % of the stake.
- 21 hours holds a third through a tenth of the honest stake offline alone and through a deflated inference alone, where it needs 16.2 and 12.4 hours. It does not hold a third at 17 s, where it needs 22.2 hours, nor through two disturbances together. Against a third, a tenth of the honest stake offline after a deflated inference needs 23.5 hours at 10 s. A delay of 17 s needs 41.6 hours with a tenth of the honest stake offline, and 60.3 after a deflated inference. All three together need more than 166. After 21 hours the chance of displacement is then `3.1·10^-9` at 17 s alone, and `8.8·10^-9`, `2.7·10^-5`, `7.7·10^-4` and `0.12` per block. Through any two of the three, 21 hours holds 30.0 % of the stake.
- The rows on honest stake offline read the lottery once the inference has corrected to the stake that is online. With a tenth of the honest stake offline, a coalition of 30 % of the total active stake holds 32.3 % of the stake that is still active. At 10 s, 21 hours holds 30 % down to 74 % of the honest stake online, and not at 73 %.
- A deflated inference is what an adversary gets by withholding every block for one observation period, 4.5 days. The inferred stake falls by its share `α` of the total active stake, and every lottery threshold rises by `1/(1 − α)` for the next epoch. With the honest stake alone filling slots at `f`, the fixed delay weighs more.
- Stake that joins faster than the inference corrects has the same effect: blocks come faster than `f` until the next correction, and under the worst case faster blocks need a longer wait. Against 30 %, 21 hours holds while the true active stake stays within 2.743 times the inferred at 10 s, and within 1.436 times at 17 s. Against a third the limit is 2.057 at 10 s, and at 17 s 21 hours does not hold a third. A deflation, or a coalition of 30 % entering, makes 1.43. A rise of the active stake from 15 % to 30 % of the supply before the inference corrects makes 2, which is within the limit at 10 s and beyond it at 17 s.
- After 21 hours against 30 %, the chance of displacement through any two disturbances is at most `7.1·10^-10` per block. Against a third at 10 s it is below `1e-13`, with or without a deflated inference.
- Against 30 %, 21 hours holds a delay of up to 22 s with no other disturbance, and not 23 s, where the wait is 23.4 hours. It holds up to 18 s with a tenth of the honest stake offline, and up to 17 s after a deflated inference. Against a third it holds up to 16 s alone, and up to 12 s after a deflation.
- The bound is the chain of Gaži, Ren and Russell frozen at the phase in which the wait passes, with each phase's span charged at its longest. The paper's attack, played against a wait on the slot lottery at 1 s and 10 s and at waits up to 2 hours, succeeds 0.26 to 0.82 times as often as the bound allows against a third.
- Delivery later than `Δ` lies outside the bound. Under honest mixing on the specification's Blend, that is about one block in a hundred.

### The epoch nonce

This RFC does not change the epoch nonce, and the nonce stays as it is. It is a hash chain over the leaders' contributions, read at the cut-off, the slot at which the Lottery Constants Finalization phase starts. A coalition that leads slots just before the cut-off holds several nonces, one for each way of withholding or forking its own blocks there, and keeps the one that suits it. The `K` row takes the nonce as unbiased, and says that a coalition can bias it and that a biased nonce lowers the share `K` holds. This section gives the size of that effect.

**What the bound proves.** The study bounds from two sides the factor by which the choice among nonces raises an attack's chance, for a coalition that evaluates up to `2^64` nonces at each cut-off. Under the worst case, against 30 %, for an attack that meets two nonces, with the row's disturbances in force at both cut-offs:

| Disturbances | Wait with an unbiased nonce (hours) | Wait with today's nonce (hours) | Share 21 hours proves with today's nonce |
| --- | --- | --- | --- |
| None | 5.9 | 16.0–18.8 | 30.5–31.1 % |
| 17 s | 11.5 | 38.5–44.1 | 27.0–27.7 % |
| A tenth of the honest stake offline | 8.4 | 28.5–32.5 | 28.3–28.9 % |
| Deflated inference | 6.4 | 19.6–23.0 | 29.7–30.2 % |
| 17 s, a tenth of the honest stake offline | 17.6 | 74.4–77.4 | 25.0–25.6 % |
| 17 s, deflated inference | 20.7 | 86.8–90.3 | 25.0–25.6 % |
| A tenth of the honest stake offline, deflated inference | 9.8 | 38.5–41.9 | 27.5–28.1 % |

- The ranges span the two bounds on the factor. The proof holds at the upper bound, which gives the longer wait and the smaller share. Neither end is an attack.
- The table evaluates the factor on a coarser grid than the study's notes. For its first row the notes give 16.1–18.7 hours.
- With an unbiased nonce, 21 hours holds 30 % in every row, as the `K` row requires. With today's nonce the bound proves 30 % only in the row with no disturbance. Through any two disturbances it proves 25.0 %.
- If a disturbance does not raise the factor at all, and the factor of an undisturbed lottery at 10 s is taken at both cut-offs, the deflated inference at 10 s needs 20.2 hours at the upper bound. Every other row that has a disturbance needs more than 21 hours: 26.6 hours at the least.
- The bound takes `2^64` nonces. With at most `2^8`, `2^16` and `2^24` nonces at each cut-off, the factor is at most the number of pairs of nonces, and 30 % then needs at most 17.7, 23.9 and 30.1 hours at 17 s, and 9.2, 12.4 and 15.6 at 10 s.
- The choice can sustain itself. A ground nonce gives the coalition more slots before the next cut-off. From 30 % of the stake and about `2^16` nonces, it holds `2^8` nonces or more at 4 to 7 % of cut-offs at first, and at 90 % or more after 40 epochs. Such a coalition is visible: at every cut-off its published fork replaces 11 to 68 honest blocks at 10 s, for months.
- In the rows with a deflated inference the factor is taken for the faster lottery of that state, as the wait bound takes it. The study's own runs derive the factor at `f` only.

**What can be played.** The strongest attack on today's nonce that the study can run keeps, of the nonces the coalition holds at a cut-off, the one that gives it the most slots during the wait, and then builds in private. Against 30 %, its chance falls to `1e-9` after 4.75 hours at 10 s and 8.25 at 17 s. Without a choice of nonce it does so after 3.25 and 4.75 hours. No attack known to the study comes near 21 hours, so the table shows a loss of proof, not a known attack.

**What grinding gives besides.** A coalition that grinds also wins more slots. 30 % has a choice of nonces at 48 % of cut-offs at 10 s and at 54 % at 17 s. With at most `2^16` nonces its blocks rise by 0.70 % and 0.88 % on average, 46 and 58 blocks an epoch, before the rewards of the blocks it withholds are taken off. If every staker restakes, its share moves from 30 % to 30.02 % in ten years at this gain, and to 30.15 % at most, if it held the best of `2^16` nonces in every epoch.

**The share each rule holds with today's nonce**, with two ground nonces at the upper end of the factor and no other disturbance:

| Delay model | `k` = 2,160 blocks | `K` = 21 h |
| --- | --- | --- |
| Worst case at 10 s | 0.288 | 0.305 |
| Worst case at 17 s | 0.258 | 0.270 |
| Random delay on the specification's Blend | 0.358 | 0.329 |

- Under random delay the depth rule holds more with today's nonce, because 2,160 blocks take 30 to 32 hours on that model's clock while 30 % to a third withholds, and `K` stays at 21. With no one withholding they take 21 hours.
- Under the worst case the two figures of a row come from different bounds: 0.288 and 0.258 from a depth bound, 0.305 and 0.270 from the wait bound. So the second column against the first does not show a gain. The 0.288 reads the depth bound at the count of its authors' code, which stops at `k`. The paper's text counts `2k` for proof of stake, and at that count 2,160 blocks hold 0.317 to 0.323. The rule of this RFC reads neither count.
- Two ground nonces reach only targets past the cut-off and within `K` slots of the epoch's end: 12 % of targets at 21 hours. On a chain that meets the floor, a race lasts about `K`, far below the 72 hours from a cut-off to the next epoch, so the grinding bounds cover every target.
- A race that outlasts the 72 hours from a cut-off to the next epoch runs on a nonce that its own private chain set, and no bound here covers it. So the block at the cut-off must be final before the epoch starts. At mean rates the floor gives that while at least 16.6 % of the inferred stake builds ([What else reads `K`](#what-else-reads-k)).

**Alternative: a nonce with a sequential delay.** The nonce would be a hash of the output of a sequential delay function on today's value at the cut-off. Its steps cannot be run in parallel, so a coalition sees the nonce that a choice gives only after it had to make the choice. With a delay of 9 hours on the fastest hardware, the factor stays at 1.00 in each disturbance of the row alone, while the coalition runs at most a million delay machines at the speed the design assumes. That restores the first column of the table.

- An honest node computes for 27 to 45 hours once an epoch, at the speed ratios of 3 to 5 that published chips and designs give.
- The delay function has no measured prototype at this length.
- Two cases are unspecified: no block carries the output by the first slot of the epoch, and the block at the cut-off is not final by then.

It is not proposed. The attacks known to the study stay far below 21 hours without it, and it adds to consensus a function that has not been measured.

### Alternatives

- **A window sized on today's nonce.** With today's nonce the bound needs up to 44.1 hours against 30 % for each disturbance alone, and up to 90.3 hours for two together. A window of 45 hours would hold the first. No window within the epoch's 54-hour phase holds the second. Every block would wait at least twice as long, for a proof against a coalition that evaluates `2^64` nonces.
- **A third as the target.** 21 hours does not hold a third at 17 s, where it needs 22.2 hours. Two disturbances together need up to 60.3 hours, with a delay of 17 s and a deflated inference. A window of 61 hours makes every block wait about three times as long, with a floor of 4,414 occupied slots.
- **Each disturbance alone.** The row then asks for 11.5 hours against 30 %, and 12 hours meets it. 12 hours holds 27.5 % of the stake through any two together.
- **18 hours, `⌊k/f⌋`.** It misses the row: a delay of 17 s after a deflated inference needs 20.7 hours, and after 18 hours its chance of displacement is `1.4·10^-8` per block.

### A change of parameters

A faster block rate needs a longer wait, because a fixed delay costs more block intervals. Under the worst case at 10 s, with no other disturbance and an unbiased nonce:

| Mean block interval | Wait that holds 30 % (hours) | Wait that holds a third (hours) |
| --- | --- | --- |
| 30 s | 5.9 | 10.1 |
| 20 s | 6.6 | 12.5 |
| 15 s | 9.5 | 20.4 |

This is why the `K` row asks for its conditions to be checked again, and for `φ` to be derived again, when `k`, `f`, the slot length, `T_M`, the epoch nonce or one of its targets changes. The first disturbance and the floor read `T_M` itself, 17 rounds of one slot each. `T_M` and `Δ` are counted in slots, but the analysis sizes them in seconds at 1-second slots. Against 30 %, 21 hours holds a delay of up to 22 s, or up to 17 s after a deflated inference.

## The finality floor

Without a floor, a node fixes its chain once a block the rest of the network lacks is `K` slots behind its tip, whatever stake made it. An eclipsed node fixes the chain it is shown, or the chain it makes itself, 21 hours after that chain's first block, for every share from a tenth up. `φ` delays this: `B_imm` passes a block only once `φ` occupied slots follow it.

`φ` is the lower tail of the blocks the chain makes in `K` slots while all of the stake builds, with every block delivered `T_M` late, 17 s. The tail's chance is `1e-9`. The gap between blocks is `T_M` plus a geometric wait at `f`, so the chance is a negative binomial tail:

| Stake that does not build | Delay | Mean blocks in `K` | Floor | `P(N < floor)` |
| --- | --- | --- | --- | --- |
| none | 17 s | 1,608.5 | **1,457** | 9.0e-10 |
| none | 10 s | 1,890.0 | 1,699 | 9.9e-10 |
| a third | 10 s | 1,380.9 | 1,203 | 9.5e-10 |

The first row is the specification's. The second shows that its floor holds at 10 s too. The third is the floor sized while a third withholds ([Alternatives](#alternatives-1)).

Missing the floor costs time, not safety, because finality waits for the next blocks. The floor is what the whole stake makes, so stake that does not build makes a chain miss it, whether that stake withholds or is offline. The chance that a chain misses the floor at `K`, and the median time to finality, counting only blocks of the chain:

| Stake that does not build | 10 s | 17 s | 20 s |
| --- | --- | --- | --- |
| none | 4.6e-43, 21.0 h | 9.0e-10, 21.0 h | 8.2e-3, 21.0 h |
| a tenth | 9.1e-21, 21.0 h | 0.032, 21.0 h | 0.95, 21.6 h |
| a fifth | 3.3e-6, 21.0 h | 1, 22.0 h | 1, 23.2 h |
| a third | 0.99, 22.2 h | 1, 25.0 h | 1, 26.2 h |

- The floor counts occupied slots, and a block lost to delay can return as an uncle, so these rows are the worst case. With every lottery win counted, finality is late with chance `1e-9` only when more than 33.1 % of the stake does not build, and a third's withholding gives a median of 21.0 hours and 21.1 at the latest.
- A coalition can therefore delay finality by withholding. While a third withholds, the latest finality is 25.1 hours at 10 s and 28.0 at 17 s, where 2,160 blocks take 32.8 and 37.0 hours at the median. On the specification's Blend it is 21.0 hours at the median and 23.3 at the latest. The delay costs the coalition its rewards.
- The delay lasts until the inference corrects to the stake that builds. A coalition that starts to withhold at the end of an observation period keeps finality late for 10.6 days, and one that tunes how much it withholds for up to 18 days. Stake that leaves for good has the same effect: a fifth to a half of the stake delays finality for 5 to 13 days at 17 s.
- At 17 s there is no margin. With 7.1 % of the stake absent, finality is late with chance `1e-3`, and with 14.2 % half of the time. At 10 s the margin is 17.0 % of the stake at `1e-9`.
- The derivation takes slots as occupied at `f` while all of the stake builds. The inference's estimate varies by about 0.9 % an epoch, and an estimate that is 2 % high for an epoch gives `8.9·10^-8` at 17 s.

The floor reads the delay of the `K` row's first disturbance, `T_M`. It is also the deadline after which a proposer broadcasts its block directly when Blend has not delivered it ([Direct Broadcast](../blend-protocol.md#direct-broadcast)). The gossip that follows is not counted, and a delay above `T_M` raises the chance quickly: with all of the stake building, the floor is missed with chance `6.7e-7` at 18 s and `1.4e-4` at 19 s. The floor and `K` read the stake differently: `K` must hold against 30 %, and the floor is what the chain makes when all of the stake builds.

The count covers the slots after the block, up to and including the slot of the tip, as `density_over_slots` counts them. Every canonical block occupies its own slot, so the count of occupied slots is at least the count of blocks, and a floor sized on blocks is met whenever the blocks are there. Under the worst case no larger lower bound is derived, because an adversary that orphans a run of honest blocks leaves one countable uncle. An uncle counts only a genuine lottery win, and a slot counts once. So a side cut off from the rest counts the slots it won, and the slots of the honest blocks that hang from its chain, which its blocks can reference as uncles for `⌊W·f⁻¹⌋` = 7,200 slots. In practice that is the first honest block after the common ancestor.

The floor holds back a side cut off from the rest until it has made `φ + 1` blocks, or `φ` with that uncle. The table takes `φ + 1`. With `φ`, each figure is lower by 0.1 %:

| The side's share of the stake | Days to fix its fork, mean | Earliest at `1e-9` |
| --- | --- | --- |
| 0.1 | 4.99 | 4.24 |
| 0.2 | 2.50 | 2.13 |
| 0.25 | 2.00 | 1.70 |
| 0.3 | 1.67 | 1.42 |
| a third | 1.50 | 1.28 |

- This is about two thirds of the 2.2 and 7.4 days that 2,160 blocks give a third and a tenth.
- The floor holds back past `K`, with chance `1 − 1e-9`, a side of at most 0.489 of the stake. A side of 0.6 makes its `φ + 1` blocks after 0.84 days on average.
- The protection ends when a sparse chain's inferred stake corrects. A side keeps its thresholds for at least 3 days, and has corrected in full 7.5 to 15 days after the split.

### What the floor leaves open

- **Partitions.** The adversary signs on both sides of a partition, so no floor separates one at 30 %. At 21 hours a side the floor holds back has at most 0.189 of honest stake when 30 % signs on it. A split the adversary signs on waits for operators. A network split in halves fixes the chain of each half once `φ + 1` of its own blocks follow the split, on average after 24.1 hours with no delay and 26.3 on the specification's Blend, where 2,160 blocks take a half 35.7 hours. After that the split does not heal by itself.
- **An eclipse.** A fork started at the eclipse takes a third 1.50 days. A fork prepared in advance needs the eclipse only for the last part of that. At mean rates with no delivery delay, against a node that received the honest chain until the eclipse began, a third's fork needs an eclipse of about 17.9 hours, where 2,160 blocks need about 27. With the delay of the specification's Blend, they need about 15.7 and 23. These are means for one attempt. A coalition can prepare many forks and start with a lucky one: in one attempt of 1,000 the eclipse is about 2.8 hours shorter. How long an adversary can hold an eclipse is open.

### Alternatives

- **A floor that a third cannot miss on purpose.** A floor sized while a third withholds at 10 s is 1,203 at 21 hours. A third then cannot delay finality by withholding at 10 s. That floor holds back a side of at most 0.396, a split in halves fixes each half after 21 hours, and a third's prepared fork needs an eclipse of about 14.8 hours. The floor used here gives up that timeliness for the larger side, the longer split and the longer eclipse.
- **A floor sized at 10 s only.** With all of the stake building and every block 10 s late, the floor is 1,699. At 17 s, the delay of the `K` row's first disturbance, the whole stake then misses it almost always.
- **A floor on the density of the `K` slots after the block.** It stalls finality when the active stake falls. The floor used here does not: a block made as the active stake halves is fixed after 1.10 days on average on the specification's Blend.
- **A cap on the inference's correction.** The inference reads a side cut off as stake that left, so a cap lengthens the protection and the stall after a genuine fall alike. A side of 0.17 or more makes its `φ + 1` blocks within 3 days on average, before any correction. A side of a tenth takes 5.0 days, and a correction that comes sooner reads at most 44 % of its observation period after the split. What a cap would add for such a side is not computed. The inference's correction stays uncapped.

## Counting from the tip's slot

`K` counts back from the slot of the tip of `c_loc`, not from the clock. `commit` therefore reads no clock and needs no tick per slot. On a chain that meets the floor, a block is final `K` slots after its slot, plus the gap to the next block.

| | From the clock | From the tip's slot |
| --- | --- | --- |
| New machinery | A tick per slot, since `B_imm` moves with no block | None. `commit` stays in `on_block` |
| `commit` reads the wall clock | Yes, for the first time | No. Only step 6 of Block Header Validation does, as today |
| Forged clock step of +21 h, alone | `B_imm` goes from 21 h old to about 12.1 h old at once, about 1,457 occupied slots deep | No move until the chain gains a block in the shifted range: still 21 h old, about 2,520 occupied slots deep |
| The same step plus one block in the last 43,680 slots of the shifted range | As above | About the same outcome as the clock rule |
| Node keeps running and receives nothing for `K` slots | `B_imm` climbs to 1,457 occupied slots below its stale tip, which limits how far it can still heal | No move until the next block, about 2,520 occupied slots below the tip. That block moves `B_imm` to the floor, as the clock rule does |
| Lag behind the clock rule (simulated, delivery aside) | None | About 29 slots on average, about 44 while a third withholds |
| The bounds of [What the finality window holds](#what-the-finality-window-holds) | Hold as computed | Hold on an honest clock: step 6 gives tip slot ≤ clock, so this rule fixes a subset of what the clock rule fixes |
| Bootstrap test | Reads the clock, so nodes can differ at the boundary | Reads the later of the two tips: a function of the two chains alone |

**Residual risk: clock faults.** Neither rule makes a shifted clock safe, and the study has no analysis of clock faults. A time service that applies any forward step at once lets one forged reply move a node's clock.

- The floor bounds the damage under both rules: `B_imm` stays about 1,457 occupied slots deep, about 1,231 blocks on the specification's Blend. Against a third at 10 s the study's depth bound proves 1,510 blocks at the count of its code and 755 at the count of the paper's text ([The epoch nonce](#the-epoch-nonce)). So a shifted node loses that guarantee at the first count and keeps it at the second.
- Under the tip rule the attacker needs a forged reply plus one block in the shifted range. That block may be the node's own: a staking node on a shifted clock proposes at the shifted slot. With 1 % of stake its first win takes 49 minutes on average, and that win reaches the floor. An attacker with 1 % of stake has about 15 wins in the part of the range that reaches the floor.
- This RFC adds no clock rule. The [Clocks](../cryptarchia-protocol.md#clocks) annex already assumes in-sync clocks.

## The switch to Online

A node under the Bootstrap rule keeps `B_imm` frozen, and the forks it rejected stay in its block tree. The Online rule has no depth bound to refuse them. So the node runs `commit` on `c_loc` before it processes any further block. Without this step, the first block processed after the switch that does not extend `c_loc`, which an attacker can send, makes a longer rejected fork win by length, and `B_imm` then passes the common ancestor. A model of the rules shows this: a fork sparse in the density window but longer overall loses under Bootstrap, and wins at the next such block when `commit` is left out.

### Alternative: hold `B_imm` until the node has been online for `K`

This RFC has no hold. `B_imm` stays frozen under Bootstrap, moves at the switch, and moves when Initial Block Download completes after a restart within `T_offline`.

- **At the switch, a hold is unsafe or pointless.** Without `commit`, nothing is pruned, and a rejected fork wins by length for the whole hold. `B_imm` then lands on it when the hold ends. With `commit`, `B_imm` has already moved, so the hold no longer delays the step it was meant to delay.
- **After a restart, a hold is safe and costs 21 hours per restart.** A node that restarts more often than every 21 hours never finalizes. A network-wide upgrade stalls `B_imm` on every node for 21 hours, and everything that waits for finality on those nodes waits with it.

### The restart path

After a restart within `T_offline`, the fork runs over `K` slots and the node's chain stopped up to 20 minutes earlier. The margin `K/T_offline` is 63. The node runs `commit` only when Initial Block Download completes, or at once if it has no IBD peer ([§3](#3-the-switch-to-online-runs-a-last-round-and-commit)). IBD completes in the first round in which every tip fetched from an IBD peer, a peer configured for Initial Block Download, is in the local block tree or given up on, and at least one is in the tree. A peer that does not answer in that round is ignored. If the tip of an honest IBD peer is in the tree then, the node holds the honest chain before `B_imm` moves, and `K` holds as [What the finality window holds](#what-the-finality-window-holds) states. A node with no IBD peer, or with no honest IBD peer whose tip is in the tree then, can make the fork immutable. A tip that Initial Block Download gives up on after `N_tip` rounds is not in the tree. A node that gives up on the tip of every honest IBD peer that answers is therefore in this case.

### What a restart loads

A start decides the rule from what the node stored. Today's text lets a restart reach the Online rule on a chain that the Bootstrap rule has not finished with, in two ways.

- **A node that stopped under the Bootstrap rule.** Today's cases read `B_imm`, the operator's flag and the time offline. None reads the rule the node used when it stopped. A node that is started with the flag, and restarted without it within `T_offline` of its last use of the Online rule, starts with the Online rule. It has run no Prolonged Bootstrap Period, no last round and no `commit`, while Initial Block Download may have moved its chain by days. Such a node now restarts with the Bootstrap rule.
- **A node that cannot tell how long it was offline.** Today the Bootstrap rule is selected only if it is certain that the node was offline for longer than `T_offline`. A lost record of that time therefore selects the Online rule after any outage. Now the Online rule needs the certainty.

The first case reads the rule the node stored. So the node stores `c_loc`, `B_imm` and the rule it uses together: after it sets the rule at startup, after each block it processes, and after it switches to the Online rule. A restart loads the three as last stored. Stored apart, a restart can find the Online rule with the `B_imm` from before the switch, or a tip that does not descend from `B_imm`. Stored only after a block, the Online rule would still be the stored one after a start with the flag. The node software already keeps the three in one record, and restarts with the recorded rule within the grace period.

**What is left.** The rule does not cover the block tree. A node that stored a block, and not the three values after it, restarts on the earlier tip. Under the Bootstrap rule it compares the stored block when the next block arrives. If none arrives before the switch, `commit` runs on the earlier tip.

### The last round

After Initial Block Download a node receives new blocks only from its connected peers. An adversary that fills those can withhold the honest chain even when the IBD peers are honest, and a fork the Bootstrap rule rejected then wins after the switch ([Comparing forks](#comparing-forks)). So the node fetches the tip of every IBD peer and of every other connected peer once more before the switch.

- **Each tip comes from the peer that returned it.** Initial Block Download asks a tip's blocks from up to 16 connected and 16 discovered peers and uses the first usable answer, which spares the IBD peers. In this round that would defeat the purpose. The adversary that fills the connections answers first, one invalid block ends the download, and the node switches without the honest chain.
- **Each peer is handled on its own, in parallel.** A peer that holds back its tip, returns a tip on a long fork, or streams slowly then delays only its own download.
- **The steps repeat for each peer, as the rounds of Initial Block Download do.** The node asks the peer's tip, downloads up to it, waits `T_round` and asks again, until the tip it gets is in its block tree. So one failed tip request or one broken download does not cost the node the honest chain. The node also gets the blocks the peer added while it was downloading. As in Initial Block Download, the handling of an IBD peer does not end while each tip it returns is new to the node and each pass brings a block that counts. A node whose clock lags behind the newest block is such a case.
- **Requests name blocks the peer is likely to hold.** A peer starts its stream at the latest block it shares with the blocks a request names: the local tip, `B_imm` and the last block downloaded. One private block on the node's tip makes that tip unknown to an honest peer, whose stream then starts at `B_imm`, which the Bootstrap rule never moves. So the round's requests also name the latest blocks of `c_loc` that lie at least `T_offline`, `s_gen` and `K` behind its tip. An adversary whose fork has been the node's chain for more than `K` slots made all three. So the requests also name a block the node recorded when its Prolonged Bootstrap Period started: the block that lay `K` behind its tip then. If the node was on the honest chain at that time, every honest peer holds that block, and a stream starts there at the latest. When the round starts, that is 45 hours of blocks, `K` and `T_boot`, or 21 hours after a restart that skips the period. That also keeps the load on the IBD peers small.
- **A peer that has delivered a block is asked to go on from it.** A download that follows an earlier one names the last valid block the peer delivered, beside the recorded block and in place of the three blocks behind the tip. A peer that still holds that block goes on from it. Without it, a download that is started again brings blocks the peer has delivered before, which make no progress below, and an honest IBD peer is given up while it sends them. The recorded block stays for a peer that no longer holds the block it delivered. With the three blocks as well, the list would pass the limit of 5 on `additional_blocks` once `download_blocks` adds its own latest block.
- **The round waits at most `T_offline` for a peer that is not an IBD peer.** Without a limit, one such peer that streams slowly, or that returns a tip on a long valid fork, holds the node on the Bootstrap rule, where it must not propose.
- **An IBD peer is given up only when it stops delivering.** Its handling ends when `T_offline` passes without a block that counts. A block counts if it is valid and this peer has not delivered it earlier in the round, even when the node holds it. So a stream that starts below what the node holds counts as progress. A peer that sends the same blocks again, or a new invalid block on every request, makes none. With one limit for every peer, a node that is far behind would switch, and make its chain immutable, while a peer its operator chose is still delivering another. The cost is that an IBD peer holds the node on the Bootstrap rule for as long as it delivers, in each `T_offline`, one valid block it has not delivered before. It needs no fork for that, because blocks the node holds count. Today an IBD peer holds Initial Block Download with less: a tip that cannot be downloaded.
- **What is left.** A node whose every peer is the adversary's stays exposed, and this is accepted. So does a node whose honest peers return no tip within `T_offline`. A restart during the Prolonged Bootstrap Period records the block again. With IBD peers, Initial Block Download runs first. A node with no IBD peers records from the chain it holds at the restart, which an adversary may have made.

In the reference code of the rules, one IBD peer that returns the honest tip and serves its blocks closes the case, whatever the other peers return: an invalid block, a tip on a long fork, or nothing. A peer that is not an IBD peer closes it if it serves the blocks within `T_offline`. The reference code has a case in which a fork has been the local chain for more than `K` slots: the download from an honest peer fits the limit when the requests name the recorded block, and starts at `B_imm` and does not fit without it. The round asks for no tip of a given age, and does not terminate the node when no peer answers. So a network in which every node bootstraps at once still switches.

**Alternative: one limit for every peer.** The round would end `T_offline` after it started at the latest, whatever its peers do. A node still downloading the honest chain from an IBD peer at that time would switch without the rest. This RFC waits for the IBD peer.

### A restart after a short absence

A node that restarts more than `T_offline` after it stopped takes the Bootstrap rule, and it proposes nothing until it switches to the Online rule. Today every such node first waits `T_boot`, 24 hours, unless its operator sets the period to zero as a node that restarts the network after an outage. If every honest node stops at once for more than 20 minutes, after a crash bug or a common upgrade, the honest chain then makes no block for the stop, the 24 hours and the last round. `K` counts those slots, and only the floor stands against a fork. A restart now skips the period when it loads the Online rule, the operator did not set the Bootstrap rule, and the tip it loads lies at most `K` slots behind its clock. It runs Initial Block Download and the last round under the Bootstrap rule, and then switches. A start from a checkpoint, or from Genesis at slot `K` or later, keeps the period ([A start from Genesis](#a-start-from-genesis)).

**The race after a silence.** Let `C` be an honest block of the chain made before the stop, and `D` its parent. The coalition keeps a fork from `D` in private. A node fixes `C` once its tip lies `K` slots past `C`. The figures take the floor as met by then, which helps the coalition most. If the fork then holds at least as many blocks as the honest chain after `D`, the coalition shows it first to some nodes, which keep it because a tie keeps the chain a node holds. The other nodes fix `C`. Each group then extends its own chain, and the split is permanent.

With `S` silent slots inside the `K` slots after `C`, honest nodes propose during `K − S` slots and the coalition during all `K`. The coalition succeeds at `C` with chance `P(A ≥ H)`:

- `A` is the coalition's wins from the slot after `D` to `Δ` slots after the honest block that fixes `C`. Each slot is won with chance `1 − (1 − f)^a`, where `a` is the coalition's share of the inferred stake.
- `H` is the honest blocks after `D` within the `K − S` slots. Each block takes `Δ` slots and then a geometric wait, whose chance per slot is `1 − (1 − f)^h`, where `h` is the share of the inferred stake that is honest and online. So `P(H < n)` is the tail of [Finality Floor](../cryptarchia-protocol.md#finality-floor) with `K − S` slots in place of `K`, `Δ` in place of `T_M` and that chance in place of `f`.

Every honest block before the stop is a fork point. For one more than `K − S` slots before the stop, the fix waits for the first honest block after the silence, so the honest chain holds only the blocks made before the stop. The sum of the chance over all fork points bounds the chance that the coalition succeeds at any one of them. The longest silence that keeps this sum at `1e-9` against 30 %, in the states of the `K` row, taking the worse of the two readings of honest stake offline ([What the finality window holds](#what-the-finality-window-holds)):

| State | Longest silence |
| --- | --- |
| 10 s | 5 h 51 |
| 17 s | 4 h 03 |
| A tenth of the honest stake offline, 10 s | 4 h 26 |
| After a deflated inference, 10 s | 5 h 26 |
| 17 s, a tenth of the honest stake offline | 2 h 30 |
| 17 s, after a deflated inference | 2 h 55 |
| A tenth of the honest stake offline after a deflated inference, 10 s | 3 h 55 |

- Today, unless the operators of most of the stake set the period to zero, a common stop silences the chain for at least 24 h 20 min, and the chance of a split is 1 in every state.
- With the rule, a stop of 21 minutes and a last round of 20 minutes leave a silence of 41 minutes. The sum is then at most `3·10^-19` through any two disturbances.
- By the race, a common stop may last 2 h 10 through any two disturbances, since the last round can add 20 minutes, and 3 h 43 through any one.

**The bound.** This paragraph uses Theorem 2 of Gaži, Ren and Russell under the theorem's own rules, evaluated slot by slot on the slot lottery, and not the study's evaluation that sizes `K`. It bounds every attack in the delay model of the `K` row, of which the race is one. A silence costs most in the middle of the `K` slots after the block. With the silence there, 21 hours holds a silence of 2 h 12 through any one disturbance and 47 minutes through any two. After a stop of 21 minutes and a last round of 20 minutes, the bound gives at most `4.4·10^-10` through any two. So it holds a common stop of 1 h 52 through any one disturbance, and of 27 minutes through any two.

**Why `K`.** The rule reads the tip the node stored itself, which no peer can forge, and the node's clock. A node whose loaded tip is at most `K` old was on the chain at most `K` slots ago. A fork that diverges after that tip can be fixed at the switch only if the coalition alone fills the floor since then: `φ` blocks of its own, beside one honest uncle, within the `K` slots and the time until the switch, about 20 minutes. For 30 % after a deflated inference the chance is `3.6·10^-24`, and the coalition fills the floor with chance `1e-9` only after 23.9 hours. A fork that diverged before the loaded tip is compared as it was during the period: by length while it is younger than `K`, and by density once it is older.

**What it costs.** A node that restarts with every peer the adversary's is now exposed as a running node is. A fork prepared in advance wins once the time since the last honest block the node received reaches the eclipse of [What the floor leaves open](#what-the-floor-leaves-open), and that time includes the time offline. During the period no block was fixed before the switch, so an honest peer found within 24 hours brought such a node back. The last round still closes the case when one IBD peer is honest ([The last round](#the-last-round)).

**Alternatives.**

- **A shorter `T_boot` for every start.** With one hour, a stop of 21 minutes leaves a silence of 1 h 41, and the sum is at most `1·10^-13` through any two disturbances. It also leaves a hole of 101 minutes in the chain, and a node that joins with every peer the adversary's has one hour to find an honest peer, where it has 24.
- **Proposing under the Bootstrap rule.** The nodes that restarted would compare by density for 24 hours, and the density window after the last block before the stop would hold the silence. After a stop of 21 minutes, 30 % is at least as dense over that window with chance `3·10^-11` to `1.2·10^-7`, and after a stop of an hour with chance `2·10^-5` to `9·10^-4`. The restarted nodes then take the fork while the nodes that stayed online keep the honest chain, so the split is permanent.
- **An operator's flag for an Online start after a declared common stop.** It protects only when every operator uses it.

**What is left.**

- A common stop longer than these silences allow is not covered by any choice of `T_boot`.
- A silence leaves a hole in the chain. A node that bootstraps later compares density over the `s_gen` slots after a common ancestor, and the hole stays there. Over a window that holds a hole of 41 minutes, 30 % is at least as dense with chance `8·10^-8` to `2·10^-5`. Over a hole of 101 minutes the chance is 5 to 24 %, and a hole longer than `s_gen` lets one block win. This predates the revision.
- An IBD peer that goes on delivering blocks holds a node on the Bootstrap rule ([The last round](#the-last-round)). After a common stop, an IBD peer that many nodes share can thereby lengthen the silence of all of them.
- A node that stops during the last round loads the Bootstrap rule, and runs the whole period at its next start.

### A start from Genesis

At the launch every node starts with `B_imm` set to the Genesis block. Today such a node takes the Bootstrap rule. Unless its operator sets the period to zero, it proposes nothing for `T_boot` and the last round, and a launch at which no operator does so holds no honest block for its first 24 h 20 min, while `K` counts from slot 0. A node that starts from Genesis before slot `K` now uses the Online rule.

**Why it changes nothing else.** Before slot `K` the two rules hold the same chain and the same `B_imm`:

- The Bootstrap rule compares two chains by density only when their common ancestor lies at least `K` slots before the later tip. Before slot `K` no tip lies `K` slots past any block, so both rules compare by length, keep a tie, and visit the forks by block ID.
- `commit` moves `B_imm` past a block `C` only when `sl_C + K` is at most the slot of the tip, and before slot `K` no tip has such a slot.

So the node differs only in that it proposes. From slot `K` on it is a running node.

**What the period did at the launch.**

- The first honest block came after the silence, and nodes fixed it `K` slots later. The coalition's fork from Genesis holds its wins of the silence and of those `K` slots. If it is then at least as long as the honest chain, the coalition splits the network as in [A restart after a short absence](#a-restart-after-a-short-absence). For 30 % the chance is 1. The largest share held at `1e-9` is 22.9 % at 10 s and 20.5 % at 17 s.
- The first `s_gen` slots held no honest block. A node that starts from Genesis later compares density over the `s_gen` slots after a common ancestor, so a fork with one block in them is denser than the honest chain for every such node.
- The inference for epoch 1 reads the first 388,800 slots of epoch 0, of which 87,600 held no honest block. Its stake came out as low as 0.78 of the stake, so the lottery of epoch 1 ran up to 1.29 times `f`. 21 hours holds that at 17 s, where the limit is 1.436 ([What the finality window holds](#what-the-finality-window-holds)).

**What it costs.** A node that starts from Genesis before slot `K` with every peer the adversary's is exposed from its start as a running node is ([What the floor leaves open](#what-the-floor-leaves-open)). The period gave it until its switch to find an honest peer. It also proposes from its first slot, so its clock must be right from the start.

**Alternatives.**

- **The first nodes start `T_boot` and `T_offline` before `genesis_time`.** Every operator must do so, and a node that starts later is silent for 24 hours.
- **The nodes that start the chain set the period to zero.** Every genesis operator must do so, and the stake of those who do not is silent for 24 hours. A start before slot `K` needs no setting.
- **A start from Genesis before slot `K` skips the period**, as a restart after a short absence does. Since the two rules agree before slot `K`, this adds only the last round, up to 20 minutes of silence at the launch.
- **A checkpoint published after the launch.** It serves the nodes that start later, and leaves the split and the inference of epoch 1 as they were.

**What is left.** A node that starts from Genesis at slot `K` or later runs the period, as before.

## Comparing forks

**On every block.** The Bootstrap rule now runs on every block. `on_block` used to skip it when a block extends `c_loc`, so a chain chosen by length while a fork is young could keep `c_loc` past `K` with no density comparison, and `commit` then fixes it at the switch. Two nodes with the same blocks could end on different chains by delivery order alone. Trees with no strict winner can still split, as the order of comparison below states. A later block of the other fork re-runs the comparison, so the node must also stop receiving that fork. A block that extends `c_loc` can also move the node to a shorter fork, when it makes that fork old enough for the density test and the fork is denser in the window. The Online rule keeps the skip.

**Where the two rules differ.** The Online and Bootstrap rules compare a fork differently in one case: its common ancestor `D` is at least `K` slots before the later tip, but `B_imm` has not passed it. That happens for three reasons:

- `D`'s child is younger than `K`, for about one block interval.
- The floor holds `B_imm` back on a sparse chain.
- The local tip lags the later tip, as after a restart, or while the rest of the chain has not arrived.

Online then compares by length and Bootstrap by density, so a fork the Bootstrap rule rejected can survive the switch. If it is longer it wins, `B_imm` passes `D` at that block, and the honest chain is pruned. In the model, at mean rates, a third's fork of 1,458 blocks, `φ + 1`, that reaches the node before the rest of the honest chain does this with a lag of 17.9 hours with no delivery delay, and about 15.7 on the specification's Blend.

The lag needs every peer that relays to the node to withhold the honest chain until the switch, which is the eclipse of [What the floor leaves open](#what-the-floor-leaves-open). With the honest chain up to the switch, the local tip is recent, and a fork must outgrow the honest chain over `K` slots to win. [The last round](#the-last-round) brings the honest chain up to the switch when one peer returns the honest tip and serves it.

Two other changes were run in the model and rejected. Pruning the fork at the switch does not hold, because `D` lies above `B_imm` and the fork can be delivered again. Using the Bootstrap test under the Online rule as well does close the case, but a fork that is denser in the window and then dies holds the node for good: with 3,333 live blocks the node stayed on the dead fork, and `B_imm` never passed `D`.

**The order of comparison.** The Bootstrap test compares two chains at a time, and it is not transitive. With three forks, the result can depend on the order in which a node visits them. At the switch, `commit` then fixes whichever chain the order produced, so two nodes with the same blocks that visit them in different orders can hold conflicting `B_imm`. A model shows this with three forks, one of them denser in the window than the longest chain, which the Genesis assumption excludes. In random trees at a small scale (`K` = 40, `s_gen` = 10, and `k` = 6 for the depth test), 953 of 3,497 cases depend on the order when the forks are visited as listed, against 781 with the depth test. These counts show that the class exists today, not a rate on a real chain. Between two chains, at the same scale, the test gave no disagreement beyond exact ties in 236,941 pairs, where the depth test gave 6,848. The rule therefore visits the forks in increasing order of block ID, and none of the 3,497 cases then depends on how they are listed. Its result is a function of the block tree and the local tip, and the order in which an implementation stores its tips cannot change it. An adversary that grinds block IDs can choose where its fork falls in that order, but every node with the same tree and local tip then picks the same chain.

The Online rule visits the forks in the same order. There the order decides only between forks of equal length that are both longer than the local chain, which can stand in the block tree at the first block after the switch.

**Open question.** Two nodes that hold the same blocks on different local tips can still differ. And while three forks compare in a cycle, a node's own tip can change from one block to the next.

## What else reads `K`

- **The epoch.** Every epoch value stays as it is: phases of 194,400, 194,400 and 259,200 slots, an epoch of 648,000 and a `PERIOD` of 388,800.
- **The epoch's waits.** A value is final when its phase ends only if `φ` occupied slots follow it by then, where it needed 2,160 blocks. At mean rates, the 54-hour phase that waits for the stake snapshot needs 22.2 % of the inferred stake to produce blocks, against 33.0 %. The 72-hour phase that waits for the nonce and the inferred stake needs 16.6 %, against 24.7 %. What a node does when a value is not final at the end of its phase is specified under neither rule.
- **The density window.** `s_gen` stays at `⌊k/4f⌋`, 4.5 hours. Over one window at 10 s, a fork of 30 % is at least as dense as the honest chain with chance `6.0·10^-14`. A third's fork is with chance `3.9·10^-9`, and would need a window of 4.8 to 4.9 hours for `1e-9`. These are single-window estimates, not the study's bound. The chance of winning the window does not change. What a win buys does: a fork that wins the window is fixed at the switch after 1,458 blocks, where it needed 2,161.
- **Two windows within `K`.** `s_gen` comes from Theorem 2 of Ouroboros Genesis. Its proof reads two windows of `s_gen` slots after the common ancestor: one for the growth of the honest chain, and one for an honest block that follows it. Both must lie within the age of the fork when densities are compared. Under the depth rule that follows from `k` blocks. Here the comparison starts at `K` slots, so the bound becomes `2·s_gen ≤ K`, 9 hours against 21.
- **Blocks above `B_imm`.** Their number is no longer bounded by `k`, which changes how a node sizes the ledger states it keeps. On the specification's Blend, `K` slots hold about 2,130 blocks.
- **The last round.** Its requests name the block that lies `K` behind the local tip, and the block that lay `K` behind it when the Prolonged Bootstrap Period started.
- **A restart.** A restart skips the Prolonged Bootstrap Period only if the tip it loads lies at most `K` behind its clock ([A restart after a short absence](#a-restart-after-a-short-absence)).
- **A start from Genesis.** It takes the Online rule before slot `K`, and the Bootstrap rule from slot `K` on ([A start from Genesis](#a-start-from-genesis)).

## Compatibility

This is a consensus change. Nodes on the old rule and on this one can fix different blocks in a deep reorganization, so a network runs one rule or the other. No header, wire format or epoch value changes. Bedrock has no mainnet. A testnet running the old rule restarts at the release that carries this change.

Two properties of the depth rule do not carry over. `B_imm` is no longer the `k`-th block below the tip of `c_loc`: it depends on the order in which blocks arrived, so two nodes on the same chain can hold different `B_imm`, though never conflicting ones. And it no longer moves one block per block: after a silence longer than `K`, the next block moves it to the floor at once.

## Reproducing the figures

The figures come from the finality study, [`tools/simulators/finality`](https://github.com/logos-blockchain/research/tree/0df6f2bb239a8eee6f2ab9267bad3abb7d894b57/tools/simulators/finality) of the research repository at commit `0df6f2bb`. Its notes carry each result with its check: `SLOTS.md` phase K, `SETTLEMENT.md` B6 and B7, `DESIGNS.md` H.2, `FURTHER.md` G7, `RATE.md` and `SIGNERS.md` M.7. `make k7`, `k2`, `k3`, `k5`, `k9`, `k8` and `m7` give the waits, the shares, the splits and eclipses, the targets within reach of grinding, the floor sized while a third withholds and its alternatives, the cap and the limit on joining stake. The study reads `B_imm` against the clock. Its figures carry over as [Counting from the tip's slot](#counting-from-the-tips-slot) states.

Beyond the study's notes, the figures come from six sources:

- The study's bound, the function `wait_curve` of `src/finality_sim/waitbound.py`, run for this RFC: the waits after a deflated inference and with honest stake offline, the delays and the stake offline that 21 hours holds, the waits, chances and shares with two or three of the `K` row's disturbances together, and the limits on joining stake.
- The study's grinding bound and its attack on today's nonce, run for this RFC: the waits and shares of [The epoch nonce](#the-epoch-nonce) in every state of the `K` row, the waits with a capped number of nonces, the attack that can be played, the cut-offs with a choice, and the gain in blocks and in stake.
- A model that runs the rules as the specifications print them: the counts of [Comparing forks](#comparing-forks) and the two changes rejected there. The `φ` code is run as printed too.
- Reference code of the rules with its tests: the switch, the last round, the order of visits, and the first and last slot of the floor's count. In it a peer starts its stream at the highest block it shares with the blocks a request names, a step delivers one block, and `T_offline` is a number of steps.
- Small models at mean rates: the rows marked simulated, the eclipse and lag figures of [What the floor leaves open](#what-the-floor-leaves-open) and [Comparing forks](#comparing-forks), the days a side needs, the split in halves, the participation the epoch's waits need, and the blocks above `B_imm`.
- The formula of Finality Floor, a delay per block and a geometric wait: the two tables of [The finality floor](#the-finality-floor) and the times to finality while stake does not build. For the specification's Blend, this formula and the small models take a delay of 5.5 slots per block, fitted so that 64,800 slots hold 1,825 blocks with all of the stake building.

The figures of [A restart after a short absence](#a-restart-after-a-short-absence) follow from the formulas stated there, evaluated exactly: its table, its sums, the time the coalition needs to fill the floor, and the density over a window that holds a hole. Two programs written apart agree on the table to within three minutes. Its bound with a silence evaluates Theorem 2 slot by slot, by splitting, checked against generating functions at five points.

# Details

Snippets leave out the specifications' comments and markup, and a `...` line stands for unchanged logic.

## 1. The latest immutable block is counted in slots

In [Constants](../cryptarchia-protocol.md#constants), `k` stops being a depth, and `K` and `φ` are added. The Notation row of `s` is deleted.

```diff
-| k | security parameter | Block depth finality. Blocks deeper than k on any given chain are considered immutable. | 2160 blocks |
+| k | security parameter | A number of blocks from which other constants are derived, each at its definition. | 2160 blocks |
+| K | finality window | The number of slots a block must lie behind the tip of the local chain before Commit can make it immutable. Each era sets it in its parameter record. It must meet the conditions of Finality Window. | 75,600 slots (21 hours) |
+| φ | finality floor | The number of occupied slots that must follow a block before Commit can make it immutable, derived in Finality Floor. ... | 1,457 occupied slots |
```

A new subsection, [Finality Window](../cryptarchia-protocol.md#finality-window), states the conditions on `K`:

- the bounds that `T_offline`, `s_gen` and the phases of the Epoch Schedule state ([§5](#5-two-periods-stay-within-the-finality-window)), by pointing to each;
- a chance of at most `ε` that a block is displaced, in each state of a table and in each pair of its three disturbances. A block of slot `s` is displaced if two honest nodes, each at slot `s + K` or later, hold chains of which one holds the block and the other does not. Two honest nodes make conflicting blocks immutable only if a block is displaced;
- the bound: Theorem 2 of Gaži, Ren and Russell, evaluated on the slot lottery;
- the coalition: a share `α_max` of the total active stake, counted while all of the honest stake is online. It leads the slots its stake wins, delays each honest block up to the delay of the state, and wins every tie. A block of slot `s` that is `d` slots late may be missing at the leaders of slots `s + 1` to `s + d`;
- the states:

  | State | Honest blocks are at most this late | Honest stake online | `D` equals |
  | --- | --- | --- | --- |
  | No disturbance | `Δ` | all | the total active stake |
  | Late blocks | `T_M` | all | the total active stake |
  | Stake offline | `Δ` | nine tenths | the stake that is online |
  | Coalition not inferred | `Δ` | all | the honest stake that is online |

  A pair takes the larger delay, the smaller honest stake online and the smaller `D` of its two rows;
- the targets `α_max = 3/10`, `Δ = 10` slots and `ε = 10⁻⁹`, which Finality Floor also reads;
- that the conditions take the epoch nonce as unbiased, that a coalition can bias it, and that the conditions are not shown for a biased nonce;
- that a change of `k`, `f`, the slot length, `T_M`, the epoch nonce or a target requires the conditions to be checked again and `φ` to be derived again.

[Latest Immutable Block](../cryptarchia-protocol.md#latest-immutable-block) says that a block is final at a node once it is `B_imm` or an ancestor of it, and that two nodes on the same chain can hold different `B_imm`, since `B_imm` depends on the order in which a node received its blocks.

`commit` moves `B_imm` along `c_loc` instead of reading the block at a depth. It runs in `on_block` under the Online rule, and at the switch.

```python
def commit(T, c_loc, B_imm):
    assert fork_choice_rule == ONLINE
    B = B_imm
    while B != c_loc:
        C = child_on_chain(B, c_loc)
        n = era(sl(B))
        if sl(C) + K[n] > sl(c_loc) or floor_count(c_loc, sl(C) + 1, sl(c_loc) - sl(C)) < phi[n]:
            break
        B = C
    return prune_forks(T, B), B
```

`K` and `φ` are those of the era of the slot of `B`. `floor_count` is defined in [§6](#6-the-count-of-occupied-slots-takes-a-chain).

[Finality Floor](../cryptarchia-protocol.md#finality-floor) derives `φ` from `K`, `f`, `T_M` and `ε`: it is the number of blocks the chain holds in `K` slots, but for a chance of `ε`, while all of the stake builds and every block is `T_M` slots late. With `K = 75,600` and `T_M = 17` it is 1,457.

In [Bedrock Eras](../bedrock-eras.md), the `cryptarchia` section of the parameter record gains `finality_window_in_slots` and `finality_floor_in_slots`. In every record the first meets the conditions of Finality Window, and the second is the value Finality Floor derives, under the record's values. An era must not change the comparison of chains whose common ancestor lies less than `K` slots before the later of their tips, with `K` the smaller of its own and the previous era's, where it read `k` blocks.

## 2. The fork choice rules read the age of a fork in slots

Both rules also visit the forks in increasing order of block ID, the lexicographic order of its bytes.

```diff
-def bootstrap_fork_choice(c_local, forks, k, s_gen):
+def bootstrap_fork_choice(c_local, forks):
     c_max = c_local
-    for c_fork in forks:
+    for c_fork in sorted(forks, key=block_id):
-        depth_max, depth_fork = common_prefix_depth(c_max, c_fork):
-        if depth_max <= k:
+        depth_max, depth_fork = common_prefix_depth(c_max, c_fork)
+        sl_div = grandparent(c_max, depth_max).slot
+        sl_top = max(c_max.slot, c_fork.slot)
+        if sl_div + K[era(sl_div)] > sl_top:
             ...  # longest chain
         else:
             ...  # density over s_gen[era(sl_div)]
+    return c_max
```

Both rules read `K` and `s_gen` of the era of the slot of the common ancestor ([Definitions](../fork-choice.md#definitions)).

On equal density the Bootstrap rule takes the longer chain, and a tie of both keeps `c_max`. It kept `c_max` on equal density whatever the lengths, so after a silence longer than `s_gen`, where both windows are empty, one block could hold a node against a thousand.

```diff
-            if density(c_max, depth_max, s_gen) < density(c_fork, depth_fork, s_gen):
+            d_max = density(c_max, depth_max, s_gen[era(sl_div)])
+            d_fork = density(c_fork, depth_fork, s_gen[era(sl_div)])
+            if d_max < d_fork or (d_max == d_fork and depth_max < depth_fork):
                 c_max = c_fork
```

```diff
-def online_fork_choice(c_local, forks, k):
+def online_fork_choice(c_local, forks):
     c_max = c_local
-    for c_fork in forks:
+    for c_fork in sorted(forks, key=block_id):
-        depth_max, depth_fork = common_prefix_depth(c_max, c_fork):
-        if depth_max <= k:
-            if depth_max < depth_fork
-                c_max = c_fork
-        else:
-            continue
+        depth_max, depth_fork = common_prefix_depth(c_max, c_fork)
+        if depth_max < depth_fork:
+            c_max = c_fork
+    return c_max
```

[Chain Maintenance](../cryptarchia-protocol.md#chain-maintenance) runs the rule in use on every block, including one that extends `c_loc`. Both rules take the adoptable tips `C_T'`:

```diff
-c_loc' = fork_choice(c_loc, C_T', k, s_gen)
+c = B if parent(B) == c_loc and B in C_T' else c_loc
+if fork_choice_rule == BOOTSTRAP:
+    c_loc' = bootstrap_fork_choice(c, C_T')
+else:
+    c_loc' = online_fork_choice(c, C_T')
```

## 3. The switch to Online runs a last round and `commit`

[Switching to the Online Rule](../cryptarchia-bootstr-sync.md#switching-to-the-online-rule) is a new section. When the timer of the Prolonged Bootstrap Period completes, the node runs a last round under the Bootstrap rule, and keeps listening for new blocks during it:

```python
def last_round(ibd_peers, local_tree, recorded):
    def catch_up(peer):
        while True:
            tip = get_tip(peer)
            if tip is not None:
                if local_tree.has(tip):
                    return
                last = last_delivered(peer)
                known = [recorded] + ([last] if last is not None else
                                      local_tree.blocks_behind_tip([T_offline, s_gen, K]))
                download_blocks(local_tree, target_block=tip, peers=[peer], known=known)
            sleep(T_round)

    parallel(catch_up(peer) for peer in set(ibd_peers) | connected_peers())
```

- For each peer the node asks the tip, downloads up to it from that peer, and waits `T_round`, until the tip it gets is in the local block tree. A tip request that fails is followed by the same wait, and the node is not terminated if no tip arrives.
- When the Prolonged Bootstrap Period starts, the node records the latest block of `c_loc` whose slot lies at least `K` behind the slot of its tip, or `B_imm` if there is none. Each request names that block in `KnownBlocks.additional_blocks`.
- The requests of a download also name the last valid block that the peer delivered in an earlier download of the round. If it has delivered none, they name the latest blocks of `c_loc` whose slots lie at least `T_offline`, `s_gen` and `K` behind the slot of its tip, where each exists.
- In [Downloading Blocks](../cryptarchia-bootstr-sync.md#downloading-blocks), a responder ignores a known block that it does not hold, rejects the request if it holds none of the known blocks, and starts its stream at the block after the highest LCA on the chain of `target_block`. The round relies on this.
- In [Downloading Blocks](../cryptarchia-bootstr-sync.md#downloading-blocks), a `DownloadBlocksResponse` stream that stops before `"NoMoreBlock"` is a failed request.
- In [Downloading Blocks](../cryptarchia-bootstr-sync.md#downloading-blocks), a `GetTipRequest` dropped at the end of an [Era Transition Period](../bedrock-eras.md#era-transition-period) is sent again over the identifiers of the era in force.
- The handling of an IBD peer ends when `T_offline` has passed since the round started, or since the peer last delivered a block that counts, whichever is later. A block counts if it is valid and no download from the peer delivered it earlier in the round. The handling of any other peer ends `T_offline` after the round started. What is running then is cancelled, and the blocks it delivered stay.
- The requests name each block once, since a block can be both the recorded block and one of the three behind the tip.
- `download_blocks` gains the arguments `peers` and `known`. Without them it behaves as before.
- The rows of `T_offline` and `T_round` state these second uses.

The node then switches to the Online rule and runs `commit` on `c_loc` before it processes any further block.

[Initial Block Download](../cryptarchia-bootstr-sync.md#initial-block-download) gains a rule ([The restart path](#the-restart-path)): a node that set the Online rule at startup runs no `commit` until it completes or skips IBD. A node still under the Online rule then runs `commit` on `c_loc` before it processes any further block. [Commit](../cryptarchia-protocol.md#commit) and [Chain Maintenance](../cryptarchia-protocol.md#chain-maintenance) point to it. The example of [Offline Grace Period](../cryptarchia-bootstr-sync.md#offline-grace-period) then needs a node with no IBD peer, or with no honest IBD peer whose tip is in the local block tree when IBD completes.

The sentence that the node does not wait `s_gen` slots after Initial Block Download is removed. [Proposing New Blocks](../cryptarchia-bootstr-sync.md#proposing-new-blocks) lets a node propose once it has switched to the Online rule, where it said after the Prolonged Bootstrap Period, before the last round. The orphan check of [Listening for New Blocks](../cryptarchia-bootstr-sync.md#listening-for-new-blocks) compares the block's slot with the slot of `B_imm`, since a header has no height.

[Setting the Fork Choice Rule](../cryptarchia-bootstr-sync.md#setting-the-fork-choice-rule) changes in four places ([What a restart loads](#what-a-restart-loads), [A start from Genesis](#a-start-from-genesis)):

- The first case selects the Bootstrap rule for a start from Genesis only while the slot of the clock is at least `K`, so a start from Genesis before slot `K` takes the Online rule. A start from a checkpoint keeps the Bootstrap rule. The first condition of the Overview's diagram says so.
- A new case selects the Bootstrap rule: the node is restarting after it stopped under the Bootstrap rule.
- The offline case also covers a node that cannot tell how long it was offline. It selects the Bootstrap rule unless it is certain that the node has been offline for at most `T_offline` since it last used the Online rule. It selected that rule only if it was certain that the node had been offline for longer.
- The node stores `c_loc`, `B_imm` and the fork choice rule it uses together: after it sets the rule at startup, after each block it processes, and after it switches to the Online rule and has run `commit`. A restart loads the three as last stored. Stored before the switch's `commit`, a crash between the two would load the Online rule with the `B_imm` from before the switch.

[Prolonged Bootstrap Period](../cryptarchia-bootstr-sync.md#prolonged-bootstrap-period) gains the case in which a node skips the period ([A restart after a short absence](#a-restart-after-a-short-absence)):

```text
A restarting node skips the period if all of the following hold:
- the fork choice rule it loaded is the Online rule;
- the operator did not set the Bootstrap rule;
- the tip of the c_loc it loaded lies at most K slots behind the slot of its clock at startup.
```

- Such a node records the block `K` behind its tip as before, and switches at once.
- The row of `T_boot` and the Overview say that a restart after a short absence skips the period. The Overview's diagram says so in its timer.
- [Offline Grace Period](../cryptarchia-bootstr-sync.md#offline-grace-period) no longer says that a short absence costs the whole period, and drops its paragraph on replacing the period.

## 4. Each waiting phase lasts longer than the finality window

The phases stay their entries of `epoch_config` times `⌊k/f⌋` slots. `s` is deleted. Each phase that waits for a value to finalize must last longer than `K` slots, or `commit` cannot make the value final within the phase. A phase of exactly `K` slots does not suffice, because a value at its first slot is final only at a tip `K` slots later.

## 5. Two periods stay within the finality window

- `2·s_gen ≤ K`, in [Definitions](../fork-choice.md#definitions) of the Fork Choice Rule.
- `T_offline < K`, in [Constants](../cryptarchia-bootstr-sync.md#constants) of Bootstrapping & Synchronization. The same row bounds `T_offline` from below by `2·T_M + n` slots, where `n` is the least whole number with `(1 − f)^n ≤ ε`. That is 646 slots at `f = 1/30`, `T_M = 17` and `ε = 10^-9`. Below it, a running node can switch to the Bootstrap rule in an ordinary gap between blocks. A node does not start if either bound fails in any era.

## 6. The count of occupied slots takes a chain

`density_over_slots` read "the honest chain". `commit` counts over `c_loc`, so it gains an argument:

```diff
-density_over_slots(s, p)
+density_over_slots(c, s, p)
```

The range stays `[s, s + p)`. `commit` counts through `floor_count(c, s, p)`, which is `density_over_slots(c, s, p)` with only the entries `u` of each block `A` for which `valid_uncle(u, A)` holds. It passes `s = sl_C + 1` and `p = sl_tip − sl_C`, so `C` itself does not count and the tip does. The inference's function takes the tip of the chain the estimate is derived on as its first argument, `total_stake_inference(tip, total_stake_estimate, epoch_slot)`, and passes it on.

## 7. Blend counts the broadcast of the payload

`K` and `φ` read the message traversal time `T_M` as the delivery delay of a block. [Transition Period](../blend-protocol.md#transition-period) now counts in it the sending by the sender and the last blend node's broadcast of the payload to every node:

```diff
-T_M = β_max · (Δ_max + η) = 3 · (3 + 2) = 15 rounds
+T_M = β_max · (η + Δ_max) + η = 3 · (2 + 3) + 2 = 17 rounds
```

- [Detection](../blend-protocol.md#detection): a sender treats its message as lost when it has not observed the payload `T_M − η` rounds after the round of its release, where it waited `T_M`. The deadline stays at 15 rounds.
- [Direct Broadcast](../blend-protocol.md#direct-broadcast): the deadline leaves `η` rounds for the direct broadcast, so a payload reaches every node within `T_M` rounds of its release on either path, and a directly broadcast payload still never reaches the network earlier than a delivered one.
- The `T_M` row of [Global Parameters](../blend-protocol.md#global-parameters) reads 17, and says that a change of `T_M` requires the finality window to be checked again and the finality floor to be derived again.

## Chores

- Removed `s`, the name "slot security parameter", `block_at_depth`, "slot finality period" and the second name for `k`, "safety parameter".
- Made both fork choice functions valid Python, defined `grandparent`, and corrected their tie-break comments.
- In the [Cryptarchia Fork Choice Rule](../fork-choice.md), named both headings of the long range attack after the rules, Bootstrap and Online, and reworded its Introduction, its Overview and the Online section around `B_imm`.
- In the [Cryptarchia Protocol](../cryptarchia-protocol.md), named `commit` as what moves `B_imm`. Its Introduction said that longest-chain protocols tolerate half of the participants, and called that a large threshold. It now says that this holds when blocks are delivered at once, and points to the share the document sizes immutability against.
- In [Setting the Fork Choice Rule](../cryptarchia-bootstr-sync.md#setting-the-fork-choice-rule) and [Offline Grace Period](../cryptarchia-bootstr-sync.md#offline-grace-period), reworded the lines that read `k`, restated the example's attack in slots, and replaced two images with one diagram.
- In [\[Overview\] Bedrock Architecture](../bedrock-architecture-overview.md) and the [Bedrock Genesis Block](../bedrock-genesis-block.md), reworded the lines that read finality as a depth. In [\[Analysis\] Total Stake Inference](../analysis-total-stake-inference.md), stated the effect of participation on finality through the floor.
- In the [Logos Oracle Network (LON) Oracle Zone](../../../anoncomms/raw/logos-oracle-zone.md), stated the finality of the Logos Blockchain as the finality window `K`, with a link to `commit`, in its parameter list, its two parameter rows and its paragraph on the cooldown. The cooldown and the window's row also count the time the floor can add.
- In the [Cryptarchia Protocol](../cryptarchia-protocol.md), its Introduction no longer says that finality stalls when a chain prioritizes liveness. A side of a partition that makes too few blocks waits, and one that makes enough finalizes its own chain. The Fork Choice Rule section names the switch before `commit`, as the switch runs them.
- In the [Cryptarchia Fork Choice Rule](../fork-choice.md), the Introduction names the switch before `commit`. The long range attack needs a chain that does not hold a block of the honest chain and is at least as long, `K` slots after that block or later, where it said a longer chain.
- In [Offline Grace Period](../cryptarchia-bootstr-sync.md#offline-grace-period), the last line of the example says that the Bootstrap rule rejects the fork unless the fork is denser over the `s_gen` slots after the common ancestor.
- In the [Bedrock Genesis Block](../bedrock-genesis-block.md), expanded `LIB`, and stated that Blend takes its provider set from the snapshot two epochs earlier, where it said that Blend waits until a block is finalized.
- In [\[Analysis\] Total Stake Inference](../analysis-total-stake-inference.md), a sparse chain delays finality when it misses the floor. The claim that this makes the epoch schedule hard to keep is removed. At the 62 % participation of its example, the chain still meets the floor.
- In the [Service Declaration Protocol](../bedrock-service-declaration-protocol.md), the protocol is tracked from a block that is final at every honest node, not from a node's own latest immutable block. Epochs 0 and 1 read the snapshot at the Genesis block because no epoch lies two before them. Queries read the registry of the current snapshot.

# Implementation

- [ ] Replace the update of `B_imm` with the `commit` loop, reading `K` and `φ`, with no slot tick. The loop's test is monotone along the chain, so one walk down from the tip with a running count finds the new `B_imm`
- [ ] Compute the floor with `floor_count` over the local chain: its blocks and the slots of their valid uncle entries
- [ ] Remove the depth bound from the Online fork choice
- [ ] Replace the depth test of the Bootstrap fork choice with the test on the common ancestor's slot, and run it on every block, including one that extends the local chain
- [ ] Visit the tips in increasing order of block ID in both fork choice rules
- [ ] In the Bootstrap fork choice, take the longer chain when the densities are equal
- [ ] Set `T_M` to 17 rounds, and broadcast a payload directly when it is not observed `T_M − η` rounds after its release
- [ ] Before the switch to Online, run the last round: for every IBD peer and every other connected peer in parallel, ask its tip, download the blocks up to it from that peer, wait `T_round` and repeat until the tip is in the local block tree, without terminating if no peer answers
- [ ] Record, when the Prolonged Bootstrap Period starts, the block `K` behind the local tip, and name it in every request of the last round. Name with it the last valid block the peer delivered in an earlier download, or the three blocks behind the local tip if it delivered none. Name each block once
- [ ] As a responder, ignore a known block that is not held
- [ ] As a requester, treat a `DownloadBlocksResponse` stream that stops before `"NoMoreBlock"` as a failed request
- [ ] As a requester, send a `GetTipRequest` dropped at the end of an Era Transition Period again over the identifiers of the era in force
- [ ] In the last round, end the handling of an IBD peer when `T_offline` passes without a valid block it has not delivered before, and the handling of any other peer `T_offline` after the round started
- [ ] At the switch, run `commit` before any further block
- [ ] Refuse to start when `T_offline` is not shorter than `K`, or is below `2·T_M + n` slots, at the slot length and `f` of any era, with `n` computed exactly as the least whole number for which `(1 − f)^n ≤ ε`
- [ ] After a start under the Online rule, run no `commit` until Initial Block Download completes or is skipped, then, if still under the Online rule, run it on the local chain before any further block
- [ ] Store the tip, `B_imm` and the fork choice rule as one record: after the rule is set at startup, after each block, and after the switch's `commit`. Restart with the Bootstrap rule when the record holds it
- [ ] In the orphan check of listening, compare the block's slot with the slot of `B_imm`
- [ ] Propose only after the switch to the Online rule, not when the Prolonged Bootstrap Period ends
- [ ] Restart with the Bootstrap rule when the time offline cannot be read, or when no record of it exists
- [ ] At a start from Genesis before slot `K`, use the Online rule and propose from the first slot
- [ ] At a restart, skip the Prolonged Bootstrap Period when the record holds the Online rule, the operator did not set the Bootstrap rule, and the record's tip lies at most `K` slots behind the slot of the clock: record the block `K` behind the tip, and run the last round at once
- [ ] Prune all forks below `B_imm` in one call, at every move of `B_imm` and at the switch to Online
- [ ] Size the kept ledger states for blocks above `B_imm`, which `k` no longer bounds
- [ ] Update the fork monitor of the test framework
- [ ] Review the forward step of the time service against [the clock faults](#counting-from-the-tips-slot)
- [ ] Prove the rule in the formal model, floor included, for one node and any `K` and `φ`. Such a proof says nothing on the chance of an attack or on whether two nodes agree
- [ ] Add tests: a fork rejected by the Bootstrap rule against the switch, a restart within `T_offline` after a stop under the Bootstrap rule, starts refused with `T_offline` at `K` or one slot below its lower bound and accepted one slot below `K` and at the lower bound, a restart within `T_offline` that receives a longer fork before an honest IBD peer's tip, a restart with no IBD peer from a record stored during Initial Block Download that runs `commit` before any block, a restart with no record of the time offline, a start from Genesis at slot `K − 1` that takes the Online rule and one at slot `K` that takes the Bootstrap rule, a restart after 21 minutes that skips the Prolonged Bootstrap Period, and restarts that do not skip it because the loaded tip lies `K + 1` slots behind the clock, the flag is set, or the record holds the Bootstrap rule, a last round in which the other peers return an invalid block, a tip on a long fork, or nothing, a last round that reaches its limit with a download running from an IBD peer and from another peer, an IBD peer that sends only blocks it sent before, an IBD peer that sends a new invalid block on every request, an IBD peer whose stream starts below what the node holds, a tip request that fails once, a tip that moves during the download, a download that breaks once while the local chain is a fork, a peer that no longer holds the block it delivered, a fork that has been the local chain for more than `K` slots, one private block on the local tip, the limit of 5 on `additional_blocks`, pruning of several forks at once, the floor's first and last slot, the Bootstrap test from either branch, in any delivery order, and for tips listed in any order, two equally dense forks of different lengths under the Bootstrap rule, two equally long forks under the Online rule listed in either order, a crash between the switch and its `commit`, and a direct broadcast of a payload not observed 15 rounds after its release
- [ ] Verify the implementation matches this specification

# Affected Specifications

| Specification | Status | Note |
| --- | --- | --- |
| [Cryptarchia Protocol](../cryptarchia-protocol.md) | Modified | 1.8.0 |
| [Cryptarchia Fork Choice Rule](../fork-choice.md) | Modified | 1.2.0 |
| [Cryptarchia Bootstrapping & Synchronization](../cryptarchia-bootstr-sync.md) | Modified | 1.6.0 |
| [Total Stake Inference](../cryptarchia-total-stake-inference.md) | Modified | 1.4.0 |
| [Bedrock Eras](../bedrock-eras.md) | Modified | 1.9.0 |
| [Blend Protocol](../blend-protocol.md) | Modified | 1.13.3 |
| [Service Declaration Protocol](../bedrock-service-declaration-protocol.md) | Modified | 1.12.2 |
| [\[Overview\] Bedrock Architecture](../bedrock-architecture-overview.md) | Modified | 1.2.2 |
| [Bedrock Genesis Block](../bedrock-genesis-block.md) | Modified | 1.6.3 |
| [\[Analysis\] Total Stake Inference](../analysis-total-stake-inference.md) | Modified | 1.0.2 |
| [Logos Oracle Network (LON) Oracle Zone](../../../anoncomms/raw/logos-oracle-zone.md) | Modified |  |
