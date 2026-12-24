# [RFC] Cryptarchia: Shorten the epoch to 60 hours

**Motivation and proposal:** [PR #559](https://github.com/logos-co/logos-lips/pull/559)

## Change log

| **Revision** | **Description** | **Date** |
| --- | --- | --- |
| v1 | Initial RFC | 2026-11-27 |
| v2 | Splits the epoch into `3K` + `3K`; describes θ = 0, the Storage Markets rates and the Eras record; the figures follow `ℓ`, the stake limit `L`, the exact inference rule and the Epoch Schedule's bound at 17 s; the analysis of the gap between blocks is restated for 216,000 slots; states how a node checks `ℓ` and `L` | 2026-12-17 |
| v3 | Master merged: the rows become Proof of Work 1.6.0, Blend Protocol 1.14.0, Block Rewards 1.5.1 and Bedrock Eras 1.10.0. | 2026-12-24 |

## Reviewer Orientation

Read the PR's Motivation first. The finality window `K` stays at 36,000 slots, 10 hours, sized as before. The epoch empties its Buffer phase and keeps 60 hours in two phases of `3K`. The first is the stake snapshot's phase and the stake inference's window. The second lets the epoch nonce and the inferred total stake become final. The inference learns at 1/2, and each estimate keeps at least 3/4 of the previous one, so that even two windows without blocks cannot take the inferred total stake below what `K` holds.

| # | Priority | Document / Change | What to look for |
| --- | --- | --- | --- |
| 1 | Critical | **Start here** — [Cryptarchia Protocol](#affected-specifications): [the Epoch Schedule](#1-the-epoch-schedules-phases-last-3k-0-and-3k-slots) | why the Buffer phase can go, what each phase still needs, and why the phases are equal ([What 60 hours hold](#what-60-hours-hold), [The split of 60 hours](#the-split-of-60-hours)) |
| 2 | Critical | **Start here** — [Total Stake Inference](#affected-specifications): [the window, the learning rate and the retained share](#2-the-stake-inference-reads-3k-learns-at-12-and-keeps-34) | the bound on the retained share, the choice of the learning rate, and how slowly the estimate then follows a change ([The stake inference](#the-stake-inference)) |
| 3 | High | [Proof of Work](#affected-specifications): [the reward per claim](#3-proof-of-work-keeps-its-reward-per-claim) | the distribution rate that keeps the reward of a claim |
| 4 | Medium | [Blend Protocol](#affected-specifications): [the epoch's length](#4-blend-reads-the-epochs-length) | the values derived from the rounds per epoch, and the sensitivity `θ` |
| 5 | Medium | [Storage Markets](#affected-specifications): [the price per epoch](#6-storage-markets-adjust-the-price-per-60-hour-epoch) | the adjustment and smoothing rates per 60-hour epoch |
| 6 | Low | [Bedrock Eras](#affected-specifications): [the record](#5-eras-record-the-phases-in-multiples-of-k-and-the-retained-share) | the new field and the conditions on every record, and how a node checks them ([Checking the snapshot length and the stake limit](#checking-the-snapshot-length-and-the-stake-limit)) |
| 7 | Low | [Block Rewards](#affected-specifications) | skim: the Supply Projection reads the inferred total stake once per epoch ([Chores](#chores)) |

# Discussion

## What 60 hours hold

The epoch has two phases. The first lasts `3K`, 30 hours, for the stake snapshot to become final. It ends at the **cut-off**, the slot at which the epoch nonce and the inferred total stake `D` of the next epoch are read. The second phase lasts `3K`, 30 hours, for those values to become final. Today the epoch has three phases of 54, 54 and 72 hours.

A phase keeps its value **final in time** when [Commit](../cryptarchia-protocol.md#commit) makes the value final before its first use, except with chance `1e-9`. This depends on the share of `D` that builds blocks and on the delay of each block. The figures of this section and of the split bound that chance by (i) of the [Epoch Schedule](../cryptarchia-protocol.md#epoch-schedule). The table takes every block `T_M` late, 17 s, and no coalition. The specification states no such standard. This RFC does not add one.

| Phase | Today | 60 hours |
| --- | --- | --- |
| Snapshot of the stake: final in time while this share of `D` builds | 20.08 % | 39.25 % |
| Nonce and inferred total stake: final in time while this share of `D` builds | 14.69 % | 39.25 % |

- A coalition can also build a private chain before a phase starts and release it during the phase. The honest blocks that the released chain overtakes then do not count. Counting such a lead, a phase of 68,383 slots, 19.0 hours, keeps its value final in time in every state of the `K` row. 30 hours is 1.58 times that.
- A phase of exactly `K` makes its value final only if two given slots hold blocks, a chance of at most `f²`, about 0.11 %.
- The argument that the Bootstrap rule keeps a joining node on the honest chain asks the Lottery Constants Finalization phase for at least `2K − 1` slots. The Epoch Schedule states that minimum, and a phase of `3K` meets it. A closer reading of the argument, not yet reviewed, needs only `K − 1` slots.
- The bound of Theorem 2 of Ouroboros Genesis on the epoch, `6·s_gen` = 27 hours, is met. The theorem itself does not cover delays above two slots.
- At launch `D` starts from its genesis value. If only 30 % of it builds, the first epoch's nonce and inferred total stake become final about 37.8 hours after the cut-off, at 17 s. That is 7.8 hours after their first use. A fork from before that cut-off, made by a coalition of 30 % of the stake that builds, is then still alive at the first use with chance `2.6·10^-22`.

The specification does not say what a node does when a value is not final at the end of its phase. This RFC does not change that.

### Why the Buffer phase can go

The Buffer phase was there so that an honest leader contributes to the epoch nonce after the stake snapshot is final. That order rules out two attacks.

- **Grinding.** A coalition that could predict the nonce while it still chose its notes could grind them. An honest block of the chain between the snapshot slot and the cut-off is enough to stop this. The coalition fixed every note of the snapshot before that block existed. The block's contribution to the nonce cannot be predicted without its leader's key. Its parent is signed, so the contribution cannot be carried onto another fork. The block need not follow the snapshot's finality. A fork that changes the snapshot diverges before the snapshot slot, so it holds none of the abandoned branch's honest contributions.
- **A choice between snapshots.** A coalition can keep two branches alive from before the snapshot slot, each with its own notes. Once the last honest block before the cut-off is public, the coalition knows both nonces. It can then pick one. The choice ends when a block of the epoch becomes immutable at an honest node. So the snapshot must be final at every honest node before the last honest block of the phase.

The snapshot phase holds an honest block with chance `1 − 1e-9` in every state of the `K` row once it lasts 17,709 slots. At least 971 slots are necessary.

The Epoch Schedule states both conditions for the Stake Distribution Snapshot and Buffer phases together. Each must hold except with chance `ε`, under the coalition and the states of [Finality Window](../cryptarchia-protocol.md#finality-window). The Epoch Schedule derives from them a least length `ℓ` of these phases, at most 86,500 slots. The least length that its bound gives is 86,404 slots, 24 hours. The snapshot phase lasts 108,000.

What the Buffer phase gave instead was length for the stake inference's window. The window ends at the cut-off and lies in one epoch, so without a Buffer phase it is at most the snapshot phase. This RFC gives it the whole phase.

### The split of 60 hours

Two phases that are whole multiples of `K` and at least `2K` each fill 60 hours in three ways. A phase of `K` is too short for either role, which rules out `K` + `5K` and `5K` + `K`. `2K` + `4K` fails the snapshot condition: its snapshot phase, 72,000 slots, is shorter than `ℓ`. The other two splits keep every rule above. The split moves length between the inference's window and the last phase.

| | `2K` + `4K` | **`3K` + `3K`** | `4K` + `2K` |
| --- | --- | --- | --- |
| A halt of all blocks within one window takes the active stake past 1.144 times `D`, `K`'s limit with every block `T_M` late, from (`beta` = 1/2, `gamma` = 3/4) | 5.0 h | **7.6 h** | 10.1 h |
| Income a coalition of 30 % gives up to keep `D` on the honest stake, by withholding in every window | 5.0 % | **28.7 %** | 52.5 % |
| A change of the active stake just after a cut-off is first corrected | 100 h later | **90 h later** | 80 h later |
| The next epoch's nonce is known before the epoch by | 40 h | **30 h** | 20 h |
| The last phase is final in time while this share of `D` builds | 28.08 % | **39.25 %** | 65.21 % |
| A halt within the last phase that it absorbs in every state of the `K` row | 21.0 h | **11.0 h** | 1.0 h |
| A halt within the snapshot phase that it absorbs and still lasts `ℓ` | fails | **6.0 h** | 16.0 h |

- A split's margin is the shorter of the halts in the last two rows. This RFC takes the split with the longest margin: `3K` + `3K`, at 6.0 h, against 1.0 h for `4K` + `2K`.
- The targets that meet two nonces, the gain from choosing among nonces, the wait of new stake, and the per-epoch values of proof of work and Blend depend only on the epoch's length. They are the same in all three splits.

## The stake inference

The window, the observation period of the Total Stake Inference, is the first `3K` slots of an epoch: 30 hours in place of 108.

The rule moves `D` by the share `beta` of the error it measures: `D' = D · ((1 − beta) + beta · N / (PERIOD · f))`, for `N` occupied slots in the window. The new estimate keeps at least the share `gamma` of the old one: `D' ≥ gamma · D`. A window can lose a share `y` of its blocks to a halt, to stake that goes offline, or to a coalition that withholds its blocks. If `D` was right before, the total active stake is then `1 / max(1 − beta · y, gamma)` times `D` in the next epoch.

`K` holds a coalition of 30 % only while the total active stake is at most 2.697 times `D` with every block 10 s late. With every block `T_M` late, the limit is 1.144 times `D`. With `gamma` = 3/4, one window without blocks takes the total active stake to 4/3 of `D`, and two windows in a row to 16/9, 1.78. This keeps the limit at 10 s if `D` was at most 34 % below the total active stake before, and the noise of `D` does not come near that. A halt longer than 90 hours can touch three windows, with the first and the last partly empty. Every halt of up to 179 hours keeps the limit, whenever it starts: three windows without blocks take the total active stake to 2.37 times `D`. From about 180 hours some starts pass it. The specification bounds the share that a window without blocks keeps, `max(1 − beta, gamma)`, by the two-window target: its square must be at least 1/2.697. With `beta` = 1/2, `gamma` must therefore be at least 0.6089, and 3/4 meets it.

A coalition that withholds its blocks before a halt keeps `D` on the honest stake. One window without blocks then takes the total active stake to 1.90 times `D`, and two windows to 2.54, both within the limit. Three windows take it to 3.39, past it. That combines two disturbances, and the `K` row covers one at a time.

`beta` sets how fast `D` follows a change: by half of the measured error each window. With `gamma` in place, `beta` no longer bounds a halt. Its choice trades two speeds:

- A coalition of 30 % that withholds every block deflates `D` more slowly with a lower `beta`. At 1/2 the total active stake reaches 1.17, 1.29, 1.35 and 1.39 times `D` after one to four windows. At 1 it reaches 1.33 after one window and the honest stake after two.
- A higher `beta` follows new stake faster. `K` holds a daily growth of the active stake of 2.77 % with every block `T_M` late and `beta` = 1/2, and 5.43 % with `beta` = 1.

This RFC takes 1/2: it keeps deliberate deflation slow, and pays with about half of the growth that `beta` = 1 would hold.

What one window of lost blocks does:

| | Today: 108-hour window, `beta` = 1 | `3K` + `3K`, `beta` = 3/4 | `3K` + `3K`, `beta` = 1 | **`3K` + `3K`, `beta` = 1/2, `gamma` = 3/4** |
| --- | --- | --- | --- | --- |
| Total active stake over `D` after a window without blocks | unbounded | 4 | unbounded | **1.33** |
| The same after two windows in a row without blocks | unbounded | 16 | unbounded | **1.78** |
| A halt within one window takes it past 2.697, the limit at 10 s, from | 68.0 h | 25.2 h | 18.9 h | **never** |
| A halt within one window takes it past 1.144, the limit with every block `T_M` late, from | 13.6 h | 5.0 h | 3.8 h | **7.6 h** |
| Largest total active stake over `D` after a halt of 24 h, at any time of the epoch | 1.29 | 2.50 | 5.00 | **1.33** |
| Total active stake over `D` after a coalition of 30 % withholds one window | 1.42 | 1.29 | 1.42 | **1.17** |

- The halt rows take `D` right before the halt.
- Today `beta` is 1, and the long window is what keeps a halt of up to 68 hours within the limit at 10 s. With `beta` = 1 and no retained share, a window without blocks takes `D` to one unit, the least the rule returns.
- After a halt of 48 hours the total active stake reaches at most 1.39 times `D`, against 2.00 with `beta` = 1/2 alone. Over the epochs after such a halt, a coalition of 30 % is expected to displace at most about 0.0008 blocks at 17 s, against about 41 with `beta` = 1/2 alone.
- The halt rows take the coalition to halt too. A coalition that keeps building through a halt of the honest stake gains a private lead, which `K` is not sized for, under any split and any `beta`.

The noise of a 30-hour window does not limit `beta`. With `beta` = 1/2, `D` has a standard deviation of 0.95 %, against 0.86 % today. The chance per epoch that the noise alone takes the total active stake past 1.144 times `D` is about `5·10^-45`. Averaged over the noise, the chance per block that a coalition of 30 % displaces a block after 10 hours at 17 s is `1.29·10^-10`, as today, against `1.28·10^-10` with `D` exact.

`D` counts the wins of its chain and of the uncles the chain names, at any depth. A win that no block names goes uncounted, and `D` settles low by the share of such wins. That share is the same for every split and every `beta`.

What a learning rate of 1/2 and a retained share of 3/4 cost. The figures follow the mean path of `D`, without its noise.

| | Today | 60 hours, `beta` = 1/2 |
| --- | --- | --- |
| A change of the active stake just after a cut-off is first corrected | 252 h later, in one step | 90 h later, by half of the error each epoch |
| After the stake that builds halves, `D` is still off by | 0.8 % at 252 h | 50 % at 90 h, 25 % at 150 h, 13 % at 210 h |
| After the stake that builds falls by a tenth, `D` is still off by | 0.2 % at 252 h | 5.6 % at 90 h, 2.9 % at 150 h, 1.5 % at 210 h |
| After the stake that builds falls to 30 %, `D` is still off by | 1.2 % at 252 h | 150 % at 90 h, 88 % at 150 h, 44 % at 210 h |
| After the active stake doubles, `D` is low enough to break the limit of 1.144 until | the correction at 252 h | the third correction, at 210 h |
| A coalition of 30 % that withholds every block brings `D` to where it settles on the honest stake | in one window, withholding 3,934 wins | to within 22 %, 11 %, 6 % and 3 % after one to four windows, withholding 1,093, 1,282, 1,405 and 1,476 wins in turn |
| Daily growth of the active stake that `K` holds with every block `T_M` late, with new stake joining at epoch boundaries | 1.78 % | 2.77 % |
| Noise of `D`, one standard deviation | 0.86 % | 0.95 % |
| Chance that a chain misses the floor of 1,001 occupied slots in `K` | `3.9·10^-9` | `5.2·10^-9` |

- After the stake halves, `D` is too high, so slots are occupied more slowly than `f`. At mean rates with blocks 10 s late, finality then takes about 16.5 hours until the first correction under any `beta`. It takes 12.5 hours for the next 60 hours with `beta` = 1/2. A chain that misses the floor delays finality past `K`. It never makes a block immutable early.
- At launch, if only 30 % of the genesis `D` builds, the stake that builds is 0.40, 0.53, 0.69 and 0.82 times `D` after one to four windows. Without the retained share it would be 0.46, 0.63, 0.77 and 0.87. With `beta` = 1 and no retained share it is 0.99 after one window.
- The retained share binds only when a window counts less than half of the blocks it expects. A halving of the stake is therefore followed as with `beta` = 1/2 alone. A fall to 30 % is followed more slowly: without the retained share `D` would be 117 % off at 90 h and 59 % at 150 h.
- The floor is sized while the stake that builds equals `D`. The noise of `D` puts the chance of missing it above `1e-9`, today and with 60-hour epochs.

## The epoch nonce

The epoch nonce stays as it is.

| | Today | 60 hours |
| --- | --- | --- |
| Cut-offs a year | 48.7 | 146 |
| Targets whose race of `K` slots meets two nonces | 5.6 % | 16.7 % |
| Blocks a coalition of 30 % gains by choosing among at most `2^16` nonces, at 10 s and 15 s | 0.70 %, 0.82 % | 1.21 %, 1.43 % |
| The same, in blocks a year at 10 s | 2,230 | 3,870 |

- The share of targets that meet two nonces is `K` divided by the epoch's length. Against an attack that meets two ground nonces, a 10-hour `K` proves 24.7 to 27.9 % of the total active stake with today's nonce, by the state of the `K` row. That case now covers 16.7 % of targets.
- The gain takes the number of nonces a coalition holds at a cut-off as independent of the epoch's length. The bound behind the shares that a 10-hour `K` holds with today's nonce is taken as independent of the gap from the cut-off to the next epoch, as long as the cut-off is final in time. Neither is derived for epochs other than 180 hours.

## New stake and the other readers of the epoch

A note may lead once it was in the note set at the beginning of the previous epoch. New stake therefore waits one to two epochs before it can lead: 60 to 120 hours in place of 180 to 360.

Every other specification that reads the epoch keeps its rules per epoch:

- **Proof of work.** `EXPECTED_BLOCKS_PER_EPOCH` is the epoch's length times `f`, 7,200. The distribution rate `ρ` is 1/600 per epoch. The reward of a claim divides the pool by `EPOCH_POW_DISTRIBUTION_RATE_DEN · TARGET_CLAIMS_PER_BLOCK · EXPECTED_BLOCKS_PER_EPOCH`, 43,200,000 as today. So the reward of a claim does not change, and at the target rate the pool pays out 21.6 % of itself a year before refills, as today. `difficulty_blend` may move by a factor of 2 every 60 hours, and reads the transactions of 7,200 expected blocks.
- **Blend.** An epoch lasts 216,000 rounds. The core quota is derived from the rounds per epoch, so a core node gets 1/3 of today's quota per epoch and the same number of cover messages per hour. The nullifier cache needs about 111 MB. A node rebuilds its connections and sends its active message once per epoch, 3 times as often per hour. The activity threshold of the reward lottery reads the cover messages of an epoch, and Blend's sensitivity `θ` goes from 1 to 0. Counting only the tokens of cover traffic, a core node at 10,000 core nodes then wins a base reward with chance 0.52 per epoch, or 0.89 over 180 hours, against 0.89 per epoch today. The chance falls below a half from 10,800 core nodes, against 16,384, and the threshold is 0 for every count from 648,000 core nodes, against 972,000. The times to infer a stake and to link a proposer, which Blend states in epochs, are 3 times as many epochs.
- **Blend admission by proof of work.** A solution's ticket hashes the epoch nonce, so a solution serves one epoch, 60 hours in place of 180. It can be searched only once the nonce is read at the cut-off, 30 hours before the epoch in place of 72.
- **Leader rewards.** The vouchers of an epoch enter the voucher tree together in the first block of the next epoch. An epoch holds 7,200 blocks on average in place of 21,600, and that is the smallest set a voucher hides in.
- **Service declarations.** A message takes effect at the start of the second epoch after its block, so it waits one to two epochs: 60 to 120 hours in place of 180 to 360.
- **Storage markets.** The price may change by up to 4 % per epoch in place of 12.5 %, so by at most 12.5 % up or 11.5 % down over 180 hours. The usage average gives the latest epoch a weight of 1/5 in place of 1/2, and spans about 9 epochs. The price floor is 24 LEPTA in place of 7.
- **Block rewards.** Its time step is one block. Its [Supply Projection](../block-rewards.md#supply-projection) reads the inferred total stake once per epoch, every 7,200 blocks in place of 21,600. In a rebuild of the projection, with the same seeds at both lengths, the mean net circulating growth after 10 years is 3.03 %, against 3.04 % at 21,600 blocks. The reserve releases at its maximum rate for the first eight months, against the first year.
- **Analyses.** [\[Analysis\] Total Stake Inference](../analysis-total-stake-inference.md) studies a window of `6k/f` slots with `beta` = 1. This RFC does not change it.

## Alternatives

| Schedule | Epoch | Better than this RFC | Worse than this RFC |
| --- | --- | --- | --- |
| Today | 180 h | keeps every margin; a halt of up to 68 h within one window keeps `D` within what `K` holds at 10 s | new stake waits up to 360 h, and `D` stays uncorrected for up to 252 h |
| `3K`, `3K`, `4K`, `beta` = 1 | 100 h | keeps the Buffer phase and the inference's rule, with a 60-hour window; the last phase is final in time down to 28.08 % | 40 hours longer; a halt of 37.8 h within one window takes the total active stake past 2.697 times `D` |
| `3K` + `3K`, `beta` = 3/4 | 60 h | one rule fewer; holds a daily growth of 4.11 % with every block `T_M` late | a window without blocks takes the total active stake to 4 times `D`; a halt of 25.2 h within one window takes it past 2.697 times `D` |
| `3K` + `3K`, `beta` = 1 | 60 h | keeps the inference's rule; corrects a change in one step, 90 h after it; holds a daily growth of 5.43 % with every block `T_M` late | a window without blocks takes `D` to one unit; a halt of 18.9 h within one window takes the total active stake past 2.697 times `D` |
| `3K` + `3K`, `beta` = 1/2, no retained share | 60 h | one rule fewer; at launch the stake that builds reaches 0.87 of `D` after four windows, against 0.82; after a fall to 30 %, `D` is 59 % off at 150 h, against 88 % | a window without blocks takes the total active stake to 2 times `D`, and two windows to 4; after a 48-hour halt a coalition of 30 % is expected to displace at most about 41 blocks at 17 s, against 0.0008 |
| `3K` + `3K`, `beta` = 1, `gamma` = 3/4 | 60 h | corrects a rise in one step; holds a daily growth of 5.43 % with every block `T_M` late; after a halving `D` is 12 % off at 150 h, against 25 % | a coalition that withholds its blocks takes the total active stake to 1.33 times `D` in one window, and to the honest stake in two |
| No Buffer phase, `2K` + `2K` | 40 h | 20 hours shorter: new stake waits 40 to 80 h | the snapshot phase is final in time only down to 65.21 %, and at 72,000 slots is shorter than `ℓ`; 25 % of targets meet two nonces, a grinding gain of 1.48 %; an epoch holds 4,800 blocks |
| No Buffer phase, `1.5K` + `2K` | 35 h | 25 hours shorter | the snapshot phase, 54,000 slots, is shorter than `ℓ` |
| No Buffer phase, `1.5K` + `1.5K` | 30 h | 30 hours shorter | the snapshot phase is too short, as for `1.5K` + `2K` |
| `K`, `K`, `K` | 30 h | 30 hours shorter, and keeps the Buffer phase | phases of exactly `K` make their values final with chance at most 0.11 % |

- **Keep `ρ` at 1/200 per epoch.** The reward of a claim then rises 3 times, and the pool pays out 51.9 % of itself a year in place of 21.6 %.
- **Keep 180 hours and take the snapshot later.** New stake would wait less, but nothing else shortens, and the rule on eligible notes changes.
- **Give the lottery its own cycle, apart from the epoch other protocols read.** It adds a second clock that every reader must name.

## Checking the snapshot length and the stake limit

[Bedrock Eras](../bedrock-eras.md) sets two conditions on every record that rest on `ℓ` and on the stake limit `L`:

- The Stake Distribution Snapshot and Buffer phases together last at least `ℓ` slots.
- `max(1 − beta, gamma)` is at least `1/√L`.

`ℓ` and `L` come from the bounds of [Finality Window](../cryptarchia-protocol.md#finality-window) and of the [Epoch Schedule](../cryptarchia-protocol.md#epoch-schedule), the same computation that sizes `K`. A node computes neither of them, and it does not size `K` either. When a node loads a record, it checks the other conditions that this RFC sets: the third entry of `epoch_config`, the epoch length within 64 bits, and the ranges of `beta` and `gamma`. It also derives `φ` and compares it with the record.

The node checks the two conditions in tests instead. For each record that the node ships, a test first checks that the record keeps the values at which `ℓ` and `L` were derived for it: `K` = 28,800, `φ` = 783, `f` = 1/30 and `T_M` = 5. A change to any of them fails the test until `ℓ` and `L` are derived again. The test then checks the record against `ℓ` = 66,764 slots and `L` = 2.425. The record's Snapshot and Buffer phases last 86,400 slots, and its retained share of 3/4 is above `1/√2.425` = 0.642.

A record that the node does not ship, such as one that an operator writes for another network or one that a test deployment builds, is not checked against `ℓ` and `L`. With phases shorter than `ℓ` or a smaller retained share, such a network still runs. A condition of the Epoch Schedule or of Total Stake Inference can then fail with a chance above `ε`. The node's test deployments do this on purpose, with `K` of a few dozen slots.

Checking the two conditions at load would mean computing `ℓ` and `L` in the node, as it computes `φ`. That would bring the computation that sizes `K` into the node.

## Compatibility

This is a consensus change. Nodes with a different epoch compute different epoch states, so a network runs one schedule. Every epoch boundary, the cut-off slot, `PERIOD`, the learning rate and the retained share change, and so do the per-epoch values of proof of work and Blend. No header or wire format changes. Bedrock has no mainnet. A testnet running the old schedule restarts at the release that carries this change.

## Reproducing the figures

The figures come from [`slot-finality/epoch`](https://github.com/logos-blockchain/research/tree/ef553ccf2e7925c0f7245608802ab42a31cf3aea/tools/simulators/finality/slot-finality/epoch) of the research repository at commit `ef553cc`. The README of `slot-finality` lists the scripts with their stored outputs.

- `split/SPLIT.md` gives the split of 60 hours, the bound on the retained share, the choice of the learning rate, what a window of lost blocks does, the noise of `D`, the costs of `beta` = 1/2, and the condition for dropping the Buffer phase. It lists where each figure of this RFC comes from, and corrects sections 3 and 4 of `schedule/SCHEDULE.md`.
- `REVIEW.md` proves the honest block a span needs, and the bounds behind the condition on the Lottery Constants Finalization phase. `proofs/survival/SURVIVAL.md` proves the survival law, and `proofs/genesis/GENESIS.md` the argument for the Bootstrap rule that asks for that condition. `proofs/genesis-step2/` gives the closer reading, not yet reviewed, that needs only `K − 1` slots.
- The limits of 2.697 and 1.144 are the stake limit `L` of [Finality Window](../cryptarchia-protocol.md#finality-window).

The shares at which a phase is final in time and the phases that count a coalition's lead follow from bound (i) of the [Epoch Schedule](../cryptarchia-protocol.md#epoch-schedule), over the states of [Finality Window](../cryptarchia-protocol.md#finality-window).

# Details

## 1. The Epoch Schedule's phases last 3K, 0 and 3K slots

In the [Epoch Schedule](../cryptarchia-protocol.md#epoch-schedule), the phases are multiples of `K` given by `epoch_config`, and the Buffer phase is empty at the reference:

```diff
-An epoch is divided into 3 phases, as outlined below.
+An epoch is divided into 3 phases. A phase lasts its entry of `epoch_config` (Era Parameters) times `K` slots. The table gives the lengths at the reference `epoch_config` of (3, 0, 3).
-| Stake Distribution Snapshot | 3⌊k/f⌋ slots | ...
-| Buffer phase | 3⌊k/f⌋ slots | ...
-| Lottery Constants Finalization | 4⌊k/f⌋ slots | ...
+| Stake Distribution Snapshot | 3K slots | ...
+| Buffer phase | 0 slots | ...
+| Lottery Constants Finalization | 3K slots | ...
```

- The epoch length is `3K + 0 + 3K = 6K` slots. With `K = 36000`, an epoch lasts 216,000 slots.
- In [Epoch State Pseudocode](../cryptarchia-protocol.md#epoch-state-pseudocode), the slot at which the epoch nonce is read and the end of the inference's window read `3K`.
- The sentence "Each phase that waits for a value to finalize must last longer than the finality window `K` …" is removed from the Epoch Schedule.
- The Epoch Schedule adds two conditions on the Stake Distribution Snapshot and Buffer phases together. Each must hold except with the chance `ε`, under the coalition and the states of [Finality Window](../cryptarchia-protocol.md#finality-window):
  - the chain on which these phases become final holds a block of an honest leader in them, or a coalition that predicts the epoch nonce can grind its notes;
  - the snapshot is final at every honest node, by Commit, before the slot of the last such block, or a coalition can keep two branches with different snapshots and choose between their epoch nonces.
- The Epoch Schedule derives, over the states of Finality Window, the least length `ℓ` of these phases at which both conditions hold: at most 86,500 slots with `K` = 36,000, `φ` = 1,001, `f` = 1/30 and `T_M` = 17.
- The Epoch Schedule adds: the Lottery Constants Finalization phase must last at least `2K − 1` slots, or the argument that the Bootstrap rule keeps a joining node on the honest chain no longer holds.
- The `K` row of [Constants](../cryptarchia-protocol.md#constants) says that `K` also sets the Epoch Schedule. [Finality Window](../cryptarchia-protocol.md#finality-window) no longer requires `K` to meet a bound from the phases of the Epoch Schedule.

## 2. The stake inference reads 3K, learns at 1/2 and keeps 3/4

In [Parameters and variables](../cryptarchia-total-stake-inference.md#parameters-and-variables) of the Total Stake Inference:

- `PERIOD`, inherited from the Epoch Schedule, is `3K` in place of `6⌊k/f⌋`.
- `beta` is 1/2 in place of 1/1. Its row states that `beta` must be above 0, or the estimate never changes, and at most 2, or the estimate can fail the Stability Condition of the analysis.
- `gamma`, the retained share, is new: 3/4. The next estimate keeps at least `gamma` of the current one, rounded down to a whole unit. Its row states:
  - `gamma` must be below 1, or the estimate cannot fall;
  - the share that an observation period without an occupied slot keeps, `max(1 − beta, gamma)`, must be at least `1/√L`, with `L` the stake limit of Finality Window, or two such periods in a row let the total active stake exceed `L` times the estimate;
  - the Late blocks state of Finality Window is assumed not to coincide with a total active stake above the estimate times the limit that Finality Window gives with honest blocks at most `T_M` late.

In the [Algorithm](../cryptarchia-total-stake-inference.md#algorithm):

```diff
     denominator = beta.den * f.num * PERIOD
-    return min(max(numerator // denominator, 1), 2**64 - 1)
+    retained = gamma.num * total_stake_estimate // gamma.den
+    return min(max(numerator // denominator, retained, 1), 2**64 - 1)
```

- The bound on the intermediate values also takes the parts of `gamma` below $`2^{32}`$.

## 3. Proof of work keeps its reward per claim

In [Parameters](../proof-of-work.md#parameters):

```diff
-EPOCH_POW_DISTRIBUTION_RATE_DEN: uint64 = 200
+EPOCH_POW_DISTRIBUTION_RATE_DEN: uint64 = 600
 TARGET_CLAIMS_PER_BLOCK: uint64 = 10            # T
-EXPECTED_BLOCKS_PER_EPOCH: uint64 = 21_600      # N_b, 10 k at the reference phases
+EXPECTED_BLOCKS_PER_EPOCH: uint64 = 7_200       # N_b
```

- [Notation](../proof-of-work.md#notation) drops `k`.
- The Parameters add: "$`\rho / N_b`$ is 1/4,320,000, so that at the target rate the pool pays out 1/4,320,000 of itself per expected block. When $`N_b`$ changes, $`\rho`$ must change in the same proportion, or the reward of a claim changes."

## 4. Blend reads the epoch's length

- [Time](../blend-protocol.md#time): an epoch lasts the epoch length of the Epoch Schedule.
- [Global Parameters](../blend-protocol.md#global-parameters): `E` is the epoch length of the Epoch Schedule.
- [Leadership Quota](../blend-protocol.md#leadership-quota): `L_Avg = E · F_D = 216000/30 = 7200`.
- [Relaying](../blend-protocol.md#relaying-2): the nullifier cache needs at least `(216000 + 30) · (1 + 130/30) · 3 · 32 = 110607360` bytes, about 111 MB.
- [Activity Threshold](../blend-protocol.md#activity-threshold): `θ` is 0 in place of 1, and the sentence that assumed 1 is removed.
- [Impact of the Blend Protocol on the Time to Link and Time to Infer the Stake](../blend-protocol.md#impact-of-the-blend-protocol-on-the-time-to-link-and-time-to-infer-the-stake): the times are stated in epochs of 216,000 slots, 3 times as many epochs, and the cap of 10 years is 1,460 epochs in place of 487.

## 5. Eras record the phases in multiples of K and the retained share

In [Era Parameters](../bedrock-eras.md#era-parameters):

- `epoch_config` counts the phases in multiples of `K`, and `epoch_length(n)` multiplies its sum by `K`.
- The new field `retained_share` holds `gamma` of Total Stake Inference.
- Every record keeps the third entry of `epoch_config` at least 2, and the first two phases together at least `ℓ` long. Its `learning_rate` and `retained_share` meet the bounds that Total Stake Inference sets for `beta` and `gamma`.

## 6. Storage Markets adjust the price per 60-hour epoch

In [Protocol Constants](../storage-markets.md#protocol-constants) and [Implementation](../storage-markets.md#implementation):

- `α` is 1/25 in place of 1/8: the price changes by at most 4 % per epoch.
- `β` is 1/5 in place of 1/2: the usage average gives the latest epoch a weight of 1/5.
- The price floor `⌈1/α⌉ − 1` is 24 LEPTA in place of 7.

## Chores

- [Block Rewards](../block-rewards.md): the [Supply Projection](../block-rewards.md#supply-projection) reads the inferred total stake once per epoch, and its figures and plot are rerun.
- [\[Overview\] Cryptoeconomics](../overview-cryptoeconomics.md): the price floors link to the markets that derive them, in place of 7 LEPTA per gas unit.
- [\[Analysis\] Resilience and Anonymity](../analysis-resilience-and-anonymity.md): the number of slots between two consecutive blocks is computed for an epoch of 216,000 slots, and its two figures are redrawn.

# Implementation

- [ ] Set `epoch_config` to (3, 0, 3) in every record that uses the reference: phases of `3K` and `3K` slots with an empty Buffer phase, the cut-off and `PERIOD` at `3K`, and the epoch at 216,000 slots
- [ ] Set the learning rate `beta` to 1/2
- [ ] Keep at least 3/4 of the estimate in each update: `max(numerator // denominator, gamma.num * total_stake_estimate // gamma.den, 1)`
- [ ] Set `EXPECTED_BLOCKS_PER_EPOCH` to 7,200 and `EPOCH_POW_DISTRIBUTION_RATE_DEN` to 600
- [ ] Derive Blend's core quota and nullifier cache from 216,000 rounds
- [ ] Set Blend's sensitivity `θ` to 0
- [ ] Set the Storage Markets' `α` to 1/25 and `β` to 1/5, which makes the price floor 24 LEPTA
- [ ] Add `retained_share` to the era record, and check in every record that the third entry of `epoch_config` is at least 2 and that `learning_rate` and `retained_share` lie in their ranges
- [ ] Test that every shipped record keeps the values at which `ℓ` and `L` were derived, that its first two phases together last at least `ℓ`, and that its `learning_rate` and `retained_share` keep at least `1/√L` of the estimate ([Checking the snapshot length and the stake limit](#checking-the-snapshot-length-and-the-stake-limit))
- [ ] Add tests: the epoch boundaries, the cut-off slot and the inference's window at `K = 36,000`; the inference's correction at `beta` = 1/2; a window with no occupied slot, which keeps 3/4 of the estimate; and the reward of a claim before and after the change
- [ ] Verify the implementation matches this specification

# Affected Specifications

| Specification | Status | Note |
| --- | --- | --- |
| [Cryptarchia Protocol](../cryptarchia-protocol.md) | Modified | 1.10.0 |
| [Total Stake Inference](../cryptarchia-total-stake-inference.md) | Modified | 1.5.0 |
| [Proof of Work](../proof-of-work.md) | Modified | 1.6.0 |
| [Blend Protocol](../blend-protocol.md) | Modified | 1.14.0 |
| [Block Rewards](../block-rewards.md) | Modified | 1.5.1 |
| [Bedrock Eras](../bedrock-eras.md) | Modified | 1.10.0 |
| [Storage Markets](../storage-markets.md) | Modified | 1.4.0 |
| [\[Overview\] Cryptoeconomics](../overview-cryptoeconomics.md) | Modified | 1.5.2 |
| [\[Analysis\] Resilience and Anonymity](../analysis-resilience-and-anonymity.md) | Modified | 1.1.0 |
