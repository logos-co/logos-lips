# [RFC] Cryptarchia: Shorten the finality window to 10 hours

**Motivation and proposal:** [PR #533](https://github.com/logos-co/logos-lips/pull/533)

## Change log

| **Revision** | **Description** | **Date** |
| --- | --- | --- |
| v1 | Initial RFC | 2026-11-10 |
| v2 | The `K` row states the rule that gives 10 hours. [The epoch nonce](#the-epoch-nonce) gives the share 10 hours holds with today's nonce and the wait each nonce design needs, and says what the nonce's RFC is to propose and that this RFC waits for it | 2026-11-14 |
| | Added: two density windows within `K`, honest stake offline, a split in halves, the participation the epoch's waits need, and the block-times analysis | |
| | Corrected: the cost of the restart path (1.2 hours, not 1.5), the path against the 15 s case, the edges 2.097 and 1.50 and the cases they belong to, the blocks above `B_imm`, the factor `6.9·10^6`, the delay of a shorter Blend, and 6.5 and 7.1 hours in the table | |
| v3 | [The finality floor](#the-finality-floor) is sized with all of the stake building and every block `T_M` late. It is 689 occupied slots, where v2 had 560 from 30 % withholding at 10 s. Stake that does not build can now delay finality. Every figure that reads the floor follows | 2026-11-18 |
| | The figures on the specification's Blend take a delay per block in place of a scaled block rate ([Reproducing the figures](#reproducing-the-figures)) | |
| | The row at 64,800 slots now names 30 % as well, and three disturbances of which two must be held together. This RFC's row requires one at a time, because 10 hours holds 28 % through any two. [What the finality window holds](#what-the-finality-window-holds) gives the waits | |
| | The epoch nonce stays as it is, where v2 waited for a nonce that resists grinding. [The epoch nonce](#the-epoch-nonce) gives what the bound proves with it at 10 hours in every state of the row, and what can be played | |
| | Corrected three figures against the study: the waits with two ground nonces, the days for which finality stays late, and the wait after a deflated inference at 8 s | |
| | [Reproducing the figures](#reproducing-the-figures) links the published study and the folder that holds every script behind the figures | |
| v4 | Merged the restart that skips the Prolonged Bootstrap Period. [The restart path](#the-restart-path) gives the silence 10 hours holds after a common stop of every honest node | 2026-11-27 |
| | Merged the start from Genesis with the Online rule before slot `K`. [The restart path](#the-restart-path) gives what the launch held at 10 hours before it | |
| v5 | `K` is sized through each state alone under the bound of Finality Window, `φ` counts every win in `K − T_M` slots, and a proposer references the uncles `select_uncles` gives. Every figure follows, and compares with 21 hours. [The restart path](#the-restart-path) reads the rule that a restart under the Online rule runs `commit` only when Initial Block Download completes | 2026-12-17 |

## Reviewer Orientation

Read the PR's Motivation first. The rules that count finality in slots stay as they are. Only the finality window, the bound and the conditions that size it, the floor, and uncle selection change.

| # | Priority | Document / Change | What to look for |
| --- | --- | --- | --- |
| 1 | Critical | **Start here** — [Cryptarchia Protocol](#affected-specifications): [the window and the floor](#1-the-finality-window-is-10-hours) | the rule that gives 10 hours, what 10 hours holds against 30 %, what a third of the stake keeps, and what the window takes of the epoch nonce ([What the finality window holds](#what-the-finality-window-holds), [What a third keeps](#what-a-third-keeps), [The epoch nonce](#the-epoch-nonce)) |

# Discussion

## What the finality window holds

`K` is 36,000 slots, 10 hours. This section gives the share of stake it holds at a chance of `1e-9` per block that a block made immutable is displaced. Where this document gives a coalition's share, such as 30 % or a third, it is a share of the total active stake, the stake that takes part in the lottery, counted while all of the honest stake is online. It is not a share of the supply.

Every figure takes the delay model of [Finality Window](../cryptarchia-protocol.md#finality-window). An adversary delivers every honest block as late as the state allows: 10 slots, about the 99th percentile of delivery on the specification's Blend, or `T_M`, 17 slots, when blocks are late. The chance is the bound of Finality Window ([The bound of Finality Window](#the-bound-of-finality-window)). `K` binds every node, so it must hold under this model.

The figures take the epoch nonce as unbiased, a nonce that **cannot be ground**: it gives an adversary no choice among nonces. That is the premise of Finality Window. The nonce of the specification can be ground, and [The epoch nonce](#the-epoch-nonce) gives what that costs.

The wait that holds that chance in each state of Finality Window, and the largest share 10 hours holds:

| State | Wait against 30 % (hours) | Wait against a third (hours) | Largest share 10 hours holds |
| --- | --- | --- | --- |
| No disturbance | 5.2 | 8.7 | 34.1 % |
| Late blocks | 9.1 | 17.3 | 30.6 % |
| Stake offline | 7.3 | 13.8 | 31.8 % |
| Coalition not inferred | 5.1 | 9.4 | more than a third |

- Finality Window requires 30 % to be held in each state alone. After 10 hours the chance of displacement is `1.3·10^-10` per block with late blocks, `4.8·10^-13` with stake offline, and below `10^-17` in the other two states.
- With late blocks, 10 hours holds 30 % with at most 2.6 % of the honest stake offline, where blocks 10 slots late allow 17.2 %. With no other disturbance it holds a delay of up to 18 slots, where the wait is 9.95 hours, and not 19 slots, where it is 10.9. With stake offline it holds up to 13 slots. With the coalition not inferred it holds up to 15 slots, where the wait is 9.8 hours, and not 16 slots, where it is 11.4.
- Through pairs of disturbances, against 30 %: late blocks with stake offline need 13.7 hours, late blocks with the coalition not inferred 13.3, and stake offline with the coalition not inferred 7.5. 10 hours holds the third pair. Through the two pairs with late blocks it holds 28.4 % and 28.7 % of the stake. Against 30 %, the chance of displacement after 10 hours is `2.6·10^-7` and `1.7·10^-7` per block.
- Stake offline reads the lottery once the inference has corrected to the stake that is online. With a tenth of the honest stake offline, a coalition of 30 % of the total active stake holds 32.3 % of the stake that is still active.
- The coalition is not inferred after it withholds every block for one observation period, 4.5 days. The inferred stake falls by its share `α` of the total active stake, and every lottery threshold rises by `1/(1 − α)` for the next epoch. With the honest stake alone filling slots at `f`, the fixed delay weighs more.
- Stake that joins faster than the inference corrects also makes blocks come faster than `f`. Against 30 %, 10 hours holds while the true active stake stays within 2.70 times the inferred when blocks are 10 slots late, and within 1.14 times with late blocks. A coalition of 30 % that is not inferred, or that enters, makes 1.43. With late blocks 10 hours does not hold it, and 21 hours does.
- Delivery later than the state's delay lies outside the bound. Under honest mixing on the specification's Blend, about one block in a hundred arrives later than 10 slots, and Blend delivers a payload within `T_M` on either of its paths.

### How 10 hours is chosen

`K` is the least whole number of hours that meets the conditions of [Finality Window](../cryptarchia-protocol.md#finality-window). The state that binds is late blocks: against 30 % its wait is 9.09 hours. That gives 10 hours. The other states need 7.3 hours with stake offline, 5.2 with no disturbance and 5.1 with the coalition not inferred. Two windows of `s_gen` ([Comparing forks and the switch](#comparing-forks-and-the-switch)) need 9.

Without this RFC, Finality Window requires each pair of disturbances as well, under the bound of the finality study, and late blocks with the coalition not inferred need 20.7 hours. That gives 21 hours. Under the bound of Finality Window every pair needs at most 13.7 hours.

### The bound of Finality Window

[Finality Window](../cryptarchia-protocol.md#finality-window) evaluates Theorem 2 of Gaži, Ren and Russell slot by slot, through the theorem's reach `ρ` and margin `μ`. It keeps the theorem's steps, and bounds a phase more closely than the theorem's own rules.

- **Proofs.** Each rule follows from the theorem's definitions. A search of every string of up to 8 slots, with a delay of 1 to 3 slots and up to two honest leaders a slot, found no case that breaks a rule within its conditions.
- **Leaders.** The bound is largest when the honest stake is spread over many small stakeholders, so it takes the honest leaders of a slot as Poisson.
- **Evaluation.** The chance is computed slot by slot by an exact dynamic program. Two programs written apart agree to 0.07 %. A rerun without the programs' truncations moved `P(K)` by at most `5·10^-7` of its value.
- **Against Theorem 2's own rules.** With late blocks and against 30 %, the rules of Finality Window need 9.09 hours, and give `1.28·10^-10` after 10 hours when the block is any block and `1.43·10^-10` when it is a coalition's block. Theorem 2's own rules need 10.28 hours and give `1.76·10^-9`.

### What a third keeps

10 hours holds a third of the stake with no disturbance and with the coalition not inferred. It does not hold a third with late blocks, which need 17.3 hours, or with stake offline, which need 13.8. 21 hours holds a third in each state alone. The chance that a third displaces a block made immutable:

| State | 10 hours | 21 hours |
| --- | --- | --- |
| No disturbance | 4.9e-11 | 3.4e-22 |
| Late blocks | 5.5e-6 | 1.2e-11 |
| Stake offline | 2.7e-7 | 2.4e-14 |
| Coalition not inferred | 2.5e-10 | 9.1e-21 |

- With the active stake at 30 % of the supply, a coalition between 30 % and a third of it holds 9.0 to 10.0 % of the supply.

### The epoch nonce

The epoch nonce stays as it is. A coalition can bias it by withholding or forking its own blocks before the cut-off, the slot at which the next epoch's nonce is read. [Finality Window](../cryptarchia-protocol.md#finality-window) takes the nonce as unbiased, and says that a coalition can bias it.

With today's nonce the bound proves less than 30 % at 10 hours in every state of Finality Window. The study bounds from two sides the factor by which the choice among nonces raises an attack's chance. The chance with today's nonce is the bound of Finality Window times that factor. For a coalition that evaluates up to `2^64` nonces at each cut-off and an attack that meets two nonces, against 30 %, with the state's disturbance in force at both cut-offs:

| State | Wait with an unbiased nonce (hours) | Wait with today's nonce (hours) | Share 10 hours proves with today's nonce |
| --- | --- | --- | --- |
| No disturbance | 5.2 | 14.0–16.5 | 27.8–28.5 % |
| Late blocks | 9.1 | 30.5–35.0 | 24.7–25.4 % |
| Stake offline | 7.3 | 24.7–28.2 | 25.7–26.4 % |
| Coalition not inferred | 5.1 | 15.6–18.3 | 27.6–28.3 % |

- The ranges span the two bounds on the factor. The proof holds at the upper bound, which gives the longer wait and the smaller share. Neither end is an attack.
- The bound takes `2^64` nonces. With at most `2^8`, `2^16` and `2^24` nonces at each cut-off, 30 % needs at most 8.0, 10.8 and 13.7 hours with no disturbance, and 14.0, 18.9 and 23.9 with late blocks.
- An attack on today's nonce is known that reaches past 10 hours. The coalition keeps the best of the nonces it holds, and builds two chains for two groups of honest nodes that it keeps apart, until each chain holds the floor ([The finality floor](#the-finality-floor)) and `K` has passed. Against 30 % with late blocks, its chance is at most `3.5·10^-11` with the best of `2^16` nonces, `5.7·10^-10` with `2^20`, `9.1·10^-9` with `2^24` and `2.3·10^-6` with `2^32`. It reaches `1e-9` at about `2^21` nonces. 10 hours holds 29.7 % of the stake against `2^24` nonces, and 28.8 % against `2^32`. With an unbiased nonce the chance is `5.4·10^-16`.
- These are upper bounds in a count model, in which the coalition spreads the honest blocks evenly over its two chains. A second model, in which honest blocks cannot help the coalition, gives 2.4 times less. A coalition coded block by block reached 0.5 to 0.7 of the bound at small floors, and the count model is not proven to bound it.
- With late blocks and stake offline together, which Finality Window does not require, 13 to 23 nonces reach `1e-9`.
- In the row with the coalition not inferred the factor is taken for the faster lottery of that state, as the bound takes it. The study's own runs derive the factor at `f` only.
- Two ground nonces reach only targets past the cut-off and within a race's length of the epoch's end. While 30 % withholds, the honest blocks alone meet the floor after a median of 11.9 hours, so a race lasts that long: 6.6 % of targets.
- What grinding gives besides does not depend on `K`: with at most `2^16` nonces, 30 % wins 0.70 % more blocks on average with no disturbance, and 0.88 % with late blocks.
- A nonce with a sequential delay of 9 hours would restore the first column. An honest node would compute for 27 to 45 hours once an epoch, and the function has no measured prototype at this length. It is not proposed.

### Alternatives

- **21 hours, without this RFC.** It holds 30 % through any two disturbances together, with 7.3 hours to spare under the bound of Finality Window, and a third in each state alone. Every block waits 11 hours longer, and the floor is 1,457 occupied slots.
- **18 hours.** It is the least whole number of hours that holds a third in each state alone: late blocks need 17.3 hours. It holds 30 % through any two disturbances together. Every block waits 8 hours longer, and the floor is 1,891 occupied slots.
- **14 hours.** It is the least whole number of hours that holds 30 % through any two disturbances together: late blocks with stake offline need 13.7 hours. Every block waits 4 hours longer, and the floor is 1,443 occupied slots.
- **A settled level beside `B_imm`.** A client rule that reads its own chain gives 8.7 hours against a third with no disturbance, and waits longer when it sees a deflation, 9.4 hours. It cannot see late blocks. It changes nothing in consensus. But only a client that runs it gains, and `B_imm` and every rule that waits for it keep 21 hours.

## The finality floor

`φ` is the lower tail of the slots the stake wins in `K` slots while all of the stake builds, leaving out the last `T_M` slots, whose blocks may not have arrived. Each slot won counts as occupied, through a block of the chain or an uncle. The tail's chance is `1e-9`. The floor reads `K` and `T_M`, and not `α_max`.

| Count | Mean in `K` | Floor | `P(N < floor)` |
| --- | --- | --- | --- |
| Slots won in `K − T_M`, the specification's | 1,199.4 | **1,001** | 9.5e-10 |
| Chain blocks, each 17 slots late | 766.0 | 661 | 7.8e-10 |

The second row is the count of `blocks_short`, which this RFC replaces, at 36,000 slots.

Missing the floor costs time, not safety, because finality waits for the next blocks. The floor is what the whole stake wins, so stake that does not build makes the chain miss it, whether that stake withholds or is offline. The chance that the chain misses the floor at `K`, and the median time to finality:

| Stake that does not build | Every win counted | Chain blocks only, 10 slots late | Chain blocks only, 17 slots late |
| --- | --- | --- | --- |
| none | 9.5e-10, 10.0 h | 1, 11.1 h | 1, 13.1 h |
| a tenth | 5.8e-3, 10.0 h | 1, 12.0 h | 1, 14.0 h |
| a fifth | 0.89, 10.4 h | 1, 13.2 h | 1, 15.1 h |
| 30 % | 1, 11.9 h | 1, 14.6 h | 1, 16.6 h |

- Every win counts when each block lost to delay returns as an uncle. Counting chain blocks only is the worst case, in which finality is late even while all of the stake builds.
- The floor leaves no room for stake that does not build. With every win counted, finality is late with chance `1e-3` once 8.4 % of the stake does not build, and half of the time at 16.8 %. While 30 % withholds, finality comes after 11.9 hours at the median and 14.2 at the latest. With chain blocks only, the latest is 17.0 hours at 10 slots and 18.9 at 17, and 15.8 on the specification's Blend.
- The delay lasts until the inference corrects to the stake that builds. A coalition that starts to withhold at the end of an observation period keeps finality late for 10.5 days. Stake that leaves for good keeps it late for up to 13 days. A coalition that withholds only where the inference does not observe it keeps finality late without end at mean rates: 39 % of the time if it withholds in the Lottery Constants Finalization phase of every epoch, and 48 % if it withholds in every second epoch. While late, finality comes after 11.7 hours on average. The withholding costs the coalition its rewards.
- A delay above `T_M` changes little while every win counts: with all of the stake building, the floor is missed with chance `9.6e-10` at 18 slots, `1.2e-9` at 60 and `1.7e-9` at 120. At a fixed delay to every node, the rules of [Uncle Selection](../cryptarchia-protocol.md#uncle-selection) count every win up to 90 slots. At 120 slots a chain block holds about 5 wins and references at most 4 uncles, so the rules count about 99.6 % of the wins, and the chance is about `4e-9`. At 150 slots they count 83 %, and the chain misses the floor with chance 0.61.
- The derivation takes slots as won at `f` while all of the stake builds. The inference's estimate varies by about 0.9 % an epoch, and an estimate that is 2 % high for an epoch gives `4.6·10^-8`.

The floor holds back a side cut off from the rest until it has won 1,002 slots, or 1,001 when its blocks reference the first honest block after the common ancestor as an uncle. The table takes 1,002. With 1,001, each figure is lower by 0.1 %:

| The side's share of the stake | Days to fix its fork, mean | Earliest at `1e-9` |
| --- | --- | --- |
| 0.1 | 3.43 | 2.82 |
| 0.2 | 1.72 | 1.41 |
| 0.25 | 1.37 | 1.13 |
| 0.3 | 1.15 | 0.94 |
| a third | 1.03 | 0.85 |

- This is 69 % of what the floor gives at 21 hours: 4.99 days for a tenth and 1.50 for a third.
- The floor holds back past `K`, with chance `1 − 1e-9`, a side of at most 0.684 of the stake. With 30 % of the stake signing on both sides of a partition, that side's honest part is at most 0.384. At 21 hours these are 0.489 and 0.189.
- **A split in halves.** Each half fixes its own chain once it has won 1,002 slots after the split, on average after 16.6 hours, with or without the delay of the specification's Blend, since lost blocks return as uncles. That is against 24.1 hours at 21 hours. After that the split does not heal by itself.
- **An eclipse.** At mean rates, against a node that received the honest chain until the eclipse began, a fork of 30 % prepared in advance needs an eclipse of about 15.7 hours with no delivery delay, and 14.1 with the delay of the specification's Blend. A third's fork needs 12.3 and 10.8 hours, against 17.9 and 15.7 at 21 hours. These are means for one attempt. A coalition can prepare many forks and start with a lucky one: in one attempt of 1,000 the eclipse is about 2.6 hours shorter for 30 %, and 2.3 for a third.

### Alternatives

- **661 occupied slots.** The count of `blocks_short` at 36,000 slots, read on occupied slots. The whole stake misses it with chance `4.8·10^-67`, so a coalition of 30 % cannot delay finality by withholding. It holds back a side of at most 0.429, a split in halves fixes each half after 10.9 hours, and a prepared fork of 30 % needs an eclipse of about 10.3 hours. Two chains on today's nonce reach `1e-9` with fewer than `2^16` nonces ([The epoch nonce](#the-epoch-nonce)).
- **661 chain blocks.** The same value, read on the chain's own blocks. The whole stake misses it with chance `7.8·10^-10` when every block is 17 slots late. While 30 % withholds, finality comes after 11.0 hours at the median and 12.9 at the latest. Sides and eclipses are as with 661 occupied slots, and a split in halves fixes after 12.0 hours on the specification's Blend. Two chains on today's nonce need about `2^23` nonces.
- The floor used here gives up timeliness while stake does not build, for the larger side held back, the longer split and the longer eclipse, and holds the two-chain attack between the two.

## The restart path

`T_offline` stays at 20 minutes, so `K/T_offline` falls from 63 to 30. A node that restarts under the Online rule and performs [Initial Block Download](../cryptarchia-bootstr-sync.md#initial-block-download) (IBD) runs `commit` only when IBD completes. If an honest IBD peer, a peer configured for IBD, returns its tip in the round in which IBD completes, this path covers 30 % in every state of [What the finality window holds](#what-the-finality-window-holds), late blocks included. A node with no IBD peer, or with no honest IBD peer that answers in that round, can make the fork immutable.

A restart that loads the Online rule and a tip at most `K` behind its clock skips the [Prolonged Bootstrap Period](../cryptarchia-bootstr-sync.md#prolonged-bootstrap-period). After a common stop of every honest node, the chain is then silent for the stop and the last round, where it was silent for 24 hours more. The race after such a silence reads `K`. The honest chain grows over the `K − S` slots after a block that are not silent, and a fork from the block's parent over all `K`. Summed over fork points, the longest silence that keeps the chance of a split at `1e-9` against 30 % is:

| State | 10 hours | 21 hours |
| --- | --- | --- |
| No disturbance | 1 h 52 | 5 h 51 |
| Late blocks | 0 h 56 | 4 h 03 |
| Stake offline | 1 h 08 | 4 h 26 |
| Coalition not inferred | 1 h 48 | 5 h 26 |

- With a Prolonged Bootstrap Period of 24 hours after every common stop, the chance of a split is 1, at 10 hours as at 21.
- A stop of 21 minutes and a last round of 20 minutes leave a silence of 41 minutes. The sum is then at most `1.7·10^-11` in any one state.
- By the race, a common stop may last 36 minutes in any one state, where 21 hours allows 3 h 43.
- Through two disturbances together, which Finality Window does not require, the race allows a silence of 8 minutes with late blocks and stake offline. The last round alone can last 20.
- The race is one attack. The bound of Finality Window bounds every attack in its delay model, and a silence costs most in the middle of the `K` slots after the block. There 10 hours holds a silence of 1 h 07 with no disturbance, 11 minutes with late blocks, 33 minutes with stake offline and 1 h 02 with the coalition not inferred. A stop that takes the Bootstrap rule lasts more than 20 minutes, so with late blocks the bound holds no common stop. After a stop of 21 minutes and a last round of 20 minutes, it gives `2.8·10^-7` with late blocks and `6.1·10^-9` with stake offline.
- A fork built while a node was away can be fixed at its switch only if the coalition alone fills the floor. For 30 % with the coalition not inferred that happens within `K` slots and 20 minutes with chance `6·10^-73`, and with chance `1e-9` only after 15.9 hours. At 21 hours it takes 23.9 hours.
- A node that restarts with every peer the adversary's is exposed as a running node is. A prepared fork of 30 % needs the eclipse of [The finality floor](#the-finality-floor), about 15.7 hours at mean rates and 14.1 on the specification's Blend, counted from the last honest block the node received, so the time offline counts. The Prolonged Bootstrap Period protected such a node until the switch.

A node that starts from Genesis before slot `K` uses the Online rule ([Setting the Fork Choice Rule](../cryptarchia-bootstr-sync.md#setting-the-fork-choice-rule)). With the Prolonged Bootstrap Period, the chain held no honest block for its first 24 h 20 min, and the window counted them:

- The coalition's fork from Genesis splits the network once nodes fix the first honest block, for 30 % with chance 1. The largest share held at `1e-9` is 14.4 % with no disturbance and 12.6 % with late blocks, against 22.9 % and 20.5 % at 21 hours.
- The inference for epoch 1 came out as low as 0.78 of the stake, so the lottery of epoch 1 ran up to 1.29 times `f`. That is above the 1.14 that 10 hours holds with late blocks ([What the finality window holds](#what-the-finality-window-holds)), and below the 1.43 that 21 hours holds.

## Comparing forks and the switch

- `s_gen` stays at 16,200 slots. `2·s_gen` is 32,400 slots, 9 hours, within `K`. The proof behind `s_gen` reads two windows after the common ancestor, and 10 hours holds 2.2 of them, where 21 hours holds 4.7.
- The density test now decides forks from 10 to 21 hours old, which the length test decided before. Over one window of `s_gen` at 10 slots, a fork of 30 % is at least as dense as the honest chain with chance `6.0·10^-14`. Against a third the same estimate is `3.9·10^-9`, the shortfall of a 4.5-hour window that counting in slots already accepts. These are single-window estimates, not the bound. A fork that wins the window is fixed at the switch after it has won 1,002 slots, against 1,458 at 21 hours.
- A fork the Bootstrap rule rejected by density needs a lag to survive the switch. Against 30 % at mean rates the lag is about 15.7 hours with no delivery delay, and 12.9 with blocks 10 slots late. The last round before the switch closes this when an IBD peer returns the honest tip and serves its blocks, or a peer that is not an IBD peer does so within `T_offline`.

## What else reads `K`

- **The epoch.** Every epoch value stays as it is: phases of 194,400, 194,400 and 259,200 slots, an epoch of 648,000 and a `PERIOD` of 388,800. Each phase that waits for a value to finalize lasts at least 5.4 times `K`.
- **The epoch's waits.** A value is final when its phase ends only if `φ` occupied slots follow it by then. At mean rates the 54-hour phase that waits for the stake snapshot needs 15.2 % of the inferred stake to produce blocks, and the 72-hour phase that waits for the nonce and the inferred stake needs 11.4 %, against 22.2 % and 16.6 % at 21 hours.
- **The uncle window.** It is 7,200 slots against 36,000.
- **Blocks above `B_imm`.** About 1,014 on the specification's Blend, against about 2,130 at 21 hours. A node keeps the ledger states of these blocks.
- **Who waits for `B_imm`.** A Zone that credits a deposit only once the deposit is final ([CHANNEL_DEPOSIT](../bedrock-mantle-channels.md#channel_deposit)), and a client that waits for a Zone's inscription to be final ([Sovereign Zones](../bedrock-architecture-overview.md#sovereign-zones)). On a chain that meets the floor each waits `K`, 10 hours in place of 21.
- **The last round.** Its requests name the block that lies `K` behind the local tip, and the block that lay `K` behind it when the Prolonged Bootstrap Period started. Each lies 10 hours behind in place of 21, so a stream starts at most 34 hours of blocks back when the round starts, against 45, and 10 hours back after a restart that skips the period.
- **The block time.** [\[Analysis\] Block Times & Blend Network](../analysis-block-times-blend-network.md) says that Cryptarchia wants shorter block times for faster finality. With `K` sized by the rule above, a shorter block time does not shorten the wait. Against 30 % with late blocks it is 9.1 hours with a block every 30 s, 14.9 with a block every 20 s and 38.6 with a block every 15 s. This RFC does not change that document.

## Compatibility

This is a consensus change. Nodes with a different `K` or `φ` can fix different blocks, so a network runs one value of each. No header, wire format or epoch value changes. Bedrock has no mainnet. A testnet running the old values restarts at the release that carries this change.

## Reproducing the figures

The figures come from the finality study, [`tools/simulators/finality`](https://github.com/logos-blockchain/research/tree/0df6f2bb239a8eee6f2ab9267bad3abb7d894b57/tools/simulators/finality) of the research repository at commit `0df6f2bb`, run at `T_M = 17` slots and `φ = 1,001`. Where a figure compares with 21 hours, it is run at `K = 75,600` and `φ = 1,457`. They come from seven sources:

- An exact evaluation of the bound slot by slot, with the rules of Finality Window and with Theorem 2's own: every wait, chance and share of [What the finality window holds](#what-the-finality-window-holds) and [What a third keeps](#what-a-third-keeps), the delays, the stake offline and the joining stake that 10 hours holds, the waits of the alternatives and of other block times, and the bound with a silence of [The restart path](#the-restart-path). Past the wait at `1e-9` its chance falls at a constant rate, which gives the waits at smaller chances.
- The proofs of the rules of Finality Window, and an exhaustive search over short histories that finds no exception ([The bound of Finality Window](#the-bound-of-finality-window)).
- The study's grinding bound and its attack on today's nonce, run at 17 slots: the factor in every state, which [The epoch nonce](#the-epoch-nonce) multiplies by the bound of Finality Window, the cut-offs with a choice, the gain in blocks, and the sequential delay.
- Two models of the attack with two chains and a floor of occupied slots, each an exact recursion over cycles with a union bound for the best of many nonces: the chances of [The epoch nonce](#the-epoch-nonce) and of the alternatives of [The finality floor](#the-finality-floor).
- A simulation of the rules of [Uncle Selection](../cryptarchia-protocol.md#uncle-selection) at a fixed delay to every node: the share of the wins they count.
- Small models at mean rates: the eclipse, the switch lag, the days a side needs, the split in halves, and the participation the epoch's waits need.
- The floor's own formula and binomials over the wins: the tables of [The finality floor](#the-finality-floor) and the times to finality while stake does not build. For the specification's Blend, the times and the small models take a delay of 5.5 slots per block, fitted so that 64,800 slots hold 1,825 blocks with all of the stake building.

The figures of [The restart path](#the-restart-path) evaluate the race after a silence exactly, with the floor's formula for the honest chain and a binomial for the coalition's wins. The bound with a silence is the exact evaluation with a silent stretch, within 0.6 % of an estimate by splitting.

# Details

## 1. The finality window is 10 hours

In [Constants](../cryptarchia-protocol.md#constants):

- `K` is 36,000 slots, 10 hours, in place of 75,600 slots.
- [Finality Window](../cryptarchia-protocol.md#finality-window) requires the chance in each state of its table alone, in place of each pair of its three disturbances as well.
- Finality Window states the rule that gives `K`: the least whole number of hours that meets its conditions.
- Finality Window takes the bound of Theorem 2 slot by slot, through its reach `ρ` and margin `μ`, with the honest leaders of a slot taken as Poisson.
- A change that required the conditions to be checked again now requires `K` to be sized again.
- `φ` is 1,001 occupied slots, in place of 1,457.

[Finality Floor](../cryptarchia-protocol.md#finality-floor) counts every slot the stake wins, through a block of the chain or an uncle. `slots_short` replaces `blocks_short`: it takes the wins in the `K − T_M` slots that precede the last `T_M`, in place of a delay of `T_M` slots per block. With `K = 36000`, `f = 1/30` and `T_M = 17`, `finality_floor()` returns 1001.

In [Uncle Selection](../cryptarchia-protocol.md#uncle-selection), a proposer must set `uncles` to `select_uncles(B)`, in place of only not referencing a block that fails the `T_M` or the `broadcast` condition. [Block Header Validation](../cryptarchia-protocol.md#block-header-validation) does not check this rule.

# Implementation

- [ ] Set the finality window to 36,000 slots
- [ ] Derive the floor from the wins in the `K − T_M` slots (`slots_short`), in place of `blocks_short`
- [ ] Set the floor to 1,001 occupied slots
- [ ] Set `uncles` to `select_uncles(B)` in every proposal
- [ ] Add tests: the floor's first and last slot at `K = 36,000` and `φ = 1,001`
- [ ] Verify the implementation matches this specification

# Affected Specifications

| Specification | Status | Note |
| --- | --- | --- |
| [Cryptarchia Protocol](../cryptarchia-protocol.md) | Modified | 1.9.0 |
