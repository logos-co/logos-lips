# PROOF-OF-WORK

| Field | Value |
| --- | --- |
| Name | Proof of Work |
| Slug | 245 |
| Status | raw |
| Category | Standards Track |
| Editor | Marcin Pawlowski <marcin@logos.co> |
| Contributors |  |

<!-- timeline:start -->

## Timeline

<!-- timeline:end -->

# Revision History

| **Version** | **Changes** | **Date** |
| --- | --- | --- |
| 1.0.0 | Initial revision. | 2026-09-09 |
| 1.1.0 | Set the reference load of the Blend difficulty to the transaction rate the Blend network carries, `F_T / F_D = 130` transactions per block | 2026-09-11 |
| 1.2.0 | The acceptance window is the parameter `WINDOW`, in slots, of the era of the referenced block, in place of `EXPECTED_BLOCKS_PER_WINDOW` ([Bedrock Eras](bedrock-eras.md)), and the pool seed is one of the Genesis Parameters. `N_b` rounds down, the refill uses the era of the epoch that ended, and `difficulty_blend` carries over a gap in the chain. | 2026-11-05 |
| 1.3.0 | A reward claim searches a nonce for the public key to be paid, carries no signature and hashes no epoch nonce. Each block credits its fee share to the pool, and the reward per claim stays fixed for the epoch | 2026-11-06 |
| 1.3.1 | The claim of proof of work rewards, `CLAIM_POW_REWARD`, is specified in this document. Links to Mantle point to `bedrock-mantle.md` and links to the Cryptarchia Protocol to `cryptarchia-protocol.md` | 2026-11-25 |
| 1.4.0 | The note a reward claim creates has the public key of the claim as both its public key and its staking key | 2026-11-25 |
| 1.4.1 | The block a reward claim references must be on the chain the block including the claim extends | 2026-12-01 |
| 1.4.2 | The key a reward claim pays its note to is named `spend_pk`, as in Mantle 2.1.2. The encoding and the ticket do not change | 2026-12-16 |
| 1.5.0 | Bound `EMA_SMOOTHING_FACTOR`, the damping exponent and `BLEND_DIFFICULTY_BASE`, and compute the difficulty updates in unbounded integers. | 2026-12-22 |
| 1.6.0 | A spent ticket is kept with the slot of its referenced block, `REWARD_TARGET_FLOOR` derives from the smoothing parameters, and `EMA_SMOOTHING_PRECISION` is at least 2 | 2026-12-25 |

# Introduction

Posting a transaction to the chain or sending a message through the Blend network requires tokens. A participant who arrives with nothing therefore cannot use the protocol.

Proof of work removes this obstacle. A participant who has computed a puzzle solution may use it to post transactions and to send messages through Blend. Neither use has a prerequisite beyond the computation itself. The cost is the hardware and the electricity it burns, and it cannot be faked, since a valid ticket proves the work, and a validator checks it cheaply.

The puzzles are measured against separate thresholds that follow separate objectives:

- the reward threshold keeps the number of paid claims per block near a target,
- and the Blend threshold keeps admission to the network affordable when the network is quiet and dearer when it is busy.

This document specifies the puzzle, the two thresholds, the pow reward pool and the reward it pays per claim, the window within which a reward may be claimed, and the claim Operation, [CLAIM_POW_REWARD](#claim_pow_reward). The Blend side of the mechanism is specified in [Proof of Quota](proof-of-quota.md); this document holds what it depends on.

# Overview

A miner finds a solution only by trying values until one of them hashes below a [threshold](#puzzle-target), so a solution costs electricity and nothing else: no tokens, no stake, no permission. Checking a solution costs a single [`zkhash`](common-cryptographic-components.md#poseidon2-zk-friendly-hash-function).

A solution is spent on one of two things, and this is how a participant that holds nothing starts using the protocol.

```mermaid
graph LR
    p["a participant with<br/>no tokens and no stake"] --> s["mines a puzzle solution"]
    s --> b["sends Blend messages"]
    s --> c["claims tokens from the<br/>pow reward pool"]
    c --> t["pays for transactions"]
```

The tokens come from the [pow reward pool](#reward-pool), set aside at [genesis](bedrock-genesis-block.md) and refilled by every block from a share of the [transaction fees](bedrock-mantle.md#mantle-transaction-fee). Nothing is minted for it, so mining does not inflate the supply. Each [epoch](cryptarchia-protocol.md#epoch) pays out a fraction of what the pool still holds, so the reward is the same for every [claim](#claim_pow_reward) of that epoch, for as long as the pool can pay it.

Each use has its own threshold, and a threshold sets how much work a solution costs. Every node computes both from what blocks carry, so no node trusts another for them.

The [reward threshold](#reward-difficulty) reads the claims in a block, the only sign of mining the chain has.

```mermaid
graph LR
    m["amount of mining"] -- "rises" --> mh["puzzle harder"]
    m -- "falls" --> me["puzzle easier"]
    mh --> mt["about ten paid claims<br/>per block"]
    me --> mt
```

The two branches end in the same place. About ten claims are paid per block once mining is heavy enough to find that many, so more mining changes the work behind a claim and not the number of claims paid.

A claim must name a [recent block](#acceptance-window), so a solution cannot be spent long after it was found.

The [Blend threshold](#blend-difficulty) reads the transactions in a block.

```mermaid
graph LR
    l["transactions per block"] -- "rises" --> lh["puzzle harder"]
    l -- "falls" --> le["puzzle easier"]
    lh --> lm["admission costs more"]
    le --> ll["admission costs less"]
```

Here the branches end apart. Nothing absorbs the load, so a [Blend message](blend-protocol.md#proof-of-work-quota) costs more work when blocks are full and less when they are quiet.

# Protocol

```mermaid
graph TB
    sv["searched value"] --> tk["ticket<br/>zkhash(searched value,<br/>epoch nonce or block)"]
    tk -- "does not satisfy<br/>the threshold" --> sv

    tk -- "satisfies<br/>difficulty_blend" --> pq["Proof of Quota"]
    pq --> bm["Blend messages"]

    tk -- "satisfies<br/>difficulty_reward" --> cl["CLAIM_POW_REWARD"]
    cl --> vc["checked in<br/>a block"]
    vc -- "a check fails" --> iv["transaction<br/>invalid"]
    vc -- "accepted" --> ac["epoch_pow_reward<br/>paid to the key<br/>ticket spent<br/>pow_reward_pool falls"]
```

A miner picks a value and hashes it into a **ticket**. The hash is `zkhash` over the value and the [Epoch Nonce](cryptarchia-protocol.md#epoch-nonce). For a claim, the hash covers instead the tag `POW_CLAIM_V1`, the public key to be paid, the value and the [Block ID](cryptarchia-protocol.md#block-id) of the referenced block: that block is at most the [acceptance window](#acceptance-window) old, so its Block ID binds the claim to the chain and makes the ticket unpredictable before the block exists, as the epoch nonce does. Tickets and **thresholds** are numbers in $`\mathbb{F}_p`$, the BN254 scalar field of [Poseidon2](common-cryptographic-components.md#poseidon2-zk-friendly-hash-function). A ticket satisfies a threshold when the ticket is below it, as [Puzzle Target](#puzzle-target) specifies. The miner keeps picking values, each sampled with full entropy, until one ticket satisfies the threshold.

Each use searches its own value against its own threshold, so a solution works for one use only. For Blend admission the miner searches a private nonce against `difficulty_blend`. The nonce stays secret. [Proof of Quota](proof-of-quota.md) proves the miner holds one, and that buys the quota of blending operations given in [Proof of Work Quota](blend-protocol.md#proof-of-work-quota). Nothing about it reaches the chain. For a reward the miner picks the public key to be paid and searches a nonce against `difficulty_reward`. The miner should pick a public key it has not used in another claim, since the claims paid to one key are linked, and so are the Transfers spending them. The miner then publishes a `CLAIM_POW_REWARD` Operation in a transaction.

A validator checks a claim against the `difficulty_reward` the previous block produced. A block's own claims update `difficulty_reward` after the block is processed, and that new value governs the next block. The validator accepts a claim when all of these hold:

- the ticket is below `difficulty_reward`,
- the ticket has not been claimed before,
- the referenced block is on the chain the block including the claim extends, and inside the acceptance window,
- `epoch_pow_reward` is positive and `pow_reward_pool` still holds it.

[CLAIM_POW_REWARD](#claim_pow_reward) specifies these checks and the order they run in. A claim that fails any of them makes its transaction invalid. On acceptance the node pays `epoch_pow_reward` to the key, marks the ticket spent, and subtracts the same amount from `pow_reward_pool`.

A node computes five values from the chain. `pow_reward_pool` and the set of spent tickets change when a claim is accepted. `difficulty_reward` is recomputed after every block, from the number of claims in that block. Each block credits `pow_reward_pool` with a share of its fees, and `epoch_pow_reward` is recomputed from the pool at each epoch boundary. `difficulty_blend` is recomputed once per epoch, from the transactions of the epoch before last, at the snapshot that fixes the epoch nonce. [Reward Difficulty](#reward-difficulty), [Reward Pool](#reward-pool) and [Blend Difficulty](#blend-difficulty) specify the three computations.

A node keeps a spent ticket only while its referenced block is inside the window, so the set stays small. The window is `WINDOW` slots ([Acceptance Window](#acceptance-window)).

## Proof of Work Operations

Validators must maintain the following state to process proof of work Operations:

```python
pow_reward_pool: TokenValue      # Reserve the rewards are paid from
epoch_pow_reward: TokenValue     # Reward per claim, fixed for the epoch
difficulty_reward: PowTarget     # the reward threshold, retargeted every block
pow_nullifiers: dict[zkhash, SlotNumber]  # Spent solutions, each with the slot of its claim's referenced block
block_slots: dict[hash, SlotNumber]  # Slots of the recent blocks of the chain the validated block extends, for the window check
```

`PowTarget`, the acceptance window, and the maintenance of `pow_reward_pool`, `epoch_pow_reward` and `difficulty_reward` between blocks are specified in [Details](#details).

### CLAIM_POW_REWARD

This Operation claims a reward from the proof of work [reward pool](#reward-pool) by presenting a puzzle solution.

#### Payload

```python
class ClaimPowRewardOp:
    block_hash: hash           # Block ID of the recent block the solution is anchored to
    spend_pk: ZkPublicKey      # Key the reward note is paid to
    nonce: zkhash              # Value searched for a ticket satisfying the reward threshold
```

`block_hash` is the [Block ID](cryptarchia-protocol.md#block-id) of that block.

#### Proof

  The proof is empty.

#### Execution Gas

  Claim Operations have a fixed Execution Gas cost of `EXECUTION_CLAIM_POW_REWARD_GAS`. See [Gas Determination](bedrock-mantle.md#gas-determination) for the Execution Gas values.

#### Validation

  *Given*

```python
claim: ClaimPowRewardOp            # the CLAIM_POW_REWARD payload
ledger: Ledger

current_slot: SlotNumber           # slot of the block including this claim
WINDOW: SlotNumber                 # the acceptance window, in slots
difficulty_reward: PowTarget       # retargeted every block
pow_nullifiers: dict[zkhash, SlotNumber]  # spent solutions, each with the slot of its claim's referenced block
pow_reward_pool: TokenValue
epoch_pow_reward: TokenValue
```

  `WINDOW` is that of the era of the referenced block's slot ([Acceptance Window](#acceptance-window)). The ticket hashes no epoch nonce: the referenced block is at most `WINDOW` slots old, so its hash already binds the claim to the chain and makes the ticket unpredictable before that block exists.

  *Validate*

```python
# 1. Claiming must be enabled for this block: the pool must be able to cover a reward.
assert epoch_pow_reward > 0
assert pow_reward_pool >= epoch_pow_reward

# 2. The referenced block must be on the chain the block including this claim extends,
#    and within the acceptance window.
block = get_block_from_hash(claim.block_hash)   # None unless a block of that chain
assert block is not None
assert 0 <= current_slot - block.slot <= WINDOW

# 3. The ticket must satisfy the reward threshold.
puzzle_ticket = zkhash(FiniteField(b"POW_CLAIM_V1", byte_order="little", modulus=p),
                       claim.spend_pk,
                       claim.nonce,
                       FiniteField(claim.block_hash, byte_order="little", modulus=p))
assert puzzle_ticket < difficulty_reward

# 4. The solution must not have been claimed before. The nullifier is the ticket.
assert puzzle_ticket not in pow_nullifiers

# 5. Construct a single output note of value epoch_pow_reward under the public key
#    given in the payload, which is also its staking key, and add it to the buffer
#    of the ledger note set.
claim_id = derive_op_id(claim)
output_note = Note(
    value = epoch_pow_reward,
    nonce = derive_note_nonce(claim_id, 0, epoch_pow_reward, claim.spend_pk),
    spend_pk = claim.spend_pk,
    stake_pk = claim.spend_pk,
)
ledger.sets[LEDGER_SET].tx_commitment_buffer.append(derive_note_commitment(output_note))
```

#### Execution

  *Given*

```python
claim: ClaimPowRewardOp
puzzle_ticket: zkhash              # computed in validation step 3
referenced_slot: SlotNumber        # block.slot of validation step 2
output_note: Note                  # constructed in validation step 5

ledger: Ledger
pow_reward_pool: TokenValue
epoch_pow_reward: TokenValue       # fixed for the epoch
pow_nullifiers: dict[zkhash, SlotNumber]
```

  *Execute*

  1. Add `puzzle_ticket` to `pow_nullifiers`, with `referenced_slot`. The entry is retained until the claim's referenced block leaves the [acceptance window](#acceptance-window).
  2. Insert the output note into the ledger note set:
      ```python
      ledger.sets[LEDGER_SET].execute_adding([derive_note_commitment(output_note)])
      ```

  3. Reduce the `pow_reward_pool` by the same amount:
      ```python
      pow_reward_pool = checked_uint64(pow_reward_pool - epoch_pow_reward)
      ```

# Details

## Notation

| Symbol | Name | Description |
| --- | --- | --- |
| $`p`$ | field modulus | Modulus of the scalar field $`\mathbb{F}_p`$ of [Poseidon2](common-cryptographic-components.md#poseidon2-zk-friendly-hash-function); tickets and thresholds are its elements. |
| $`T`$ | target claims per block | `TARGET_CLAIMS_PER_BLOCK`, the accepted rate the reward threshold steers toward. |
| $`\rho`$ | distribution rate | `EPOCH_POW_DISTRIBUTION_RATE_NUM / EPOCH_POW_DISTRIBUTION_RATE_DEN`, the fraction of the pool an epoch distributes at the target rate. |
| $`N_b`$ | expected blocks per epoch | `EXPECTED_BLOCKS_PER_EPOCH`, the epoch length in slots of [Epoch Schedule](cryptarchia-protocol.md#epoch-schedule) times $`f`$, rounded down. |
| $`F`$, $`P`$ | smoothing factor and precision | `EMA_SMOOTHING_FACTOR` and `EMA_SMOOTHING_PRECISION`; the reward update weighs the previous estimate $`F`$ out of $`P`$. |
| $`\alpha = a / b`$ | damping exponent | `BLEND_DAMPING_NUM / BLEND_DAMPING_DEN`, the Blend update's response to the load ratio. |
| $`f`$ | slot activation coefficient | The probability that a slot has a leader, $`1/30`$, from [Constants](cryptarchia-protocol.md#constants). |
| $`k`$ | security parameter | $`2160`$, from [Constants](cryptarchia-protocol.md#constants). |

## Parameters

```python
EPOCH_POW_DISTRIBUTION_RATE_NUM: uint64 = 1     # rho, as a fraction NUM / DEN
EPOCH_POW_DISTRIBUTION_RATE_DEN: uint64 = 200
TARGET_CLAIMS_PER_BLOCK: uint64 = 10            # T
EXPECTED_BLOCKS_PER_EPOCH: uint64 = 21_600      # N_b, 10 k at the reference phases
WINDOW: uint64 = 300                            # acceptance window, in slots
POW_SHARE: uint64 = 10                          # beta, as the fraction POW_SHARE / SHARE_DEN
SHARE_DEN: uint64 = 100
EMA_SMOOTHING_FACTOR: uint64 = 9                # F, the weight given to the previous estimate
EMA_SMOOTHING_PRECISION: uint64 = 10            # P, the scale F is expressed against
REWARD_TARGET_FLOOR: uint64 = max(1, -(-EMA_SMOOTHING_FACTOR // (EMA_SMOOTHING_PRECISION - EMA_SMOOTHING_FACTOR)))  # smallest target the retarget returns; see Reward Difficulty
REWARD_TARGET_CAP: PowTarget = p // 2**26       # largest target the retarget returns, and its genesis value
BLEND_DIFFICULTY_BASE: PowTarget = p // 2**19   # difficulty_blend at the reference load
TARGET_TXS_PER_BLOCK: uint64 = 130              # Reference transactions per block
BLEND_DAMPING_NUM: uint64 = 1                   # a, where the exponent is alpha = a / b
BLEND_DAMPING_DEN: uint64 = 2                   # b
BLEND_MAX_STEP: uint64 = 2                      # Max factor difficulty_blend may move per epoch
```

The parameters must give an `epoch_pow_reward` above the fee of a claim transaction, which pays for the claim and the `TRANSFER` that spends its note, or a claim cannot pay its own fee.

`EMA_SMOOTHING_FACTOR` must be below `EMA_SMOOTHING_PRECISION`. Otherwise $`P - F`$, the divisor in `REWARD_TARGET_FLOOR`, is not positive, and the [retarget](#reward-difficulty) stops lowering the target as claims rise.

`EMA_SMOOTHING_PRECISION` must be at least 2. At 1, `EMA_SMOOTHING_FACTOR` is 0, and with a `TARGET_CLAIMS_PER_BLOCK` of 1 a block without claims leaves the target unchanged, so the target never rises.

`REWARD_TARGET_CAP` must be above `REWARD_TARGET_FLOOR` and at most $`p - 1`$, as [Puzzle Target](#puzzle-target) requires. At or below the floor, every retarget would return `REWARD_TARGET_CAP`, so the target could not move.

`TARGET_TXS_PER_BLOCK` is the number of transactions per block the Blend network carries, sized in [Expected Traffic](blend-protocol.md#expected-traffic).

`BLEND_DAMPING_NUM` must be at least 1, and `BLEND_DAMPING_DEN` at least `BLEND_DAMPING_NUM` and at most 4. With $`a = 0`$, `difficulty_blend` does not follow the load. With $`a \gt b`$, $`\alpha`$ exceeds 1, and the bound on `BLEND_DIFFICULTY_BASE` no longer keeps `difficulty_blend` above 0. Without an upper bound, $`b`$ can exceed $`2^{32}`$ in an era record, and `BLEND_DIFFICULTY_BASE ** b` cannot be computed.

`BLEND_DIFFICULTY_BASE` must be at least $`2^{16}`$ and at most $`p - 1`$. A block holds fewer than $`2^{16}`$ transactions, as `max_transactions` of [Era Parameters](bedrock-eras.md#era-parameters) is a `UINT16`. With `TARGET_TXS_PER_BLOCK` at least 1, the load ratio of [Blend Difficulty](#blend-difficulty) is below $`2^{16}`$, and with $`\alpha \le 1`$ the target before the clamp is at least 1. With a smaller base and $`\alpha = 1`$, a load ratio above the base gives a target of 0 before the clamp. A run of such epochs can drive `difficulty_blend` to 0, and the clamp of every later update keeps it there. Above $`p - 1`$, the base is not a field element.

## Puzzle Target

`PowTarget` is an element of $`\mathbb{F}_p`$, as every ticket is. A ticket satisfies a target when its canonical integer representative in $`[0, p-1]`$ is strictly below the target's; a smaller target is a harder puzzle. A representative is at most 254 bits, so a 256-bit unsigned integer holds any target.

The two updates below multiply and divide targets as unbounded integers rather than in the fixed-width types of [Arithmetic](bedrock-mantle.md#arithmetic), and cap their result at or below $`p - 1`$, so that it converts back to a field element without reduction. Each operation is integer addition, multiplication, floor division or comparison, and `integer_nth_root` returns the exact floor, so two implementations agree exactly.

## Reward Pool

The pool is seeded once, at genesis, with the `pow_reward_pool` of the [Genesis Parameters](bedrock-genesis-block.md#genesis-parameters). After that it changes through the fee share each block credits and through claims.

```python
def compute_epoch_pow_reward(pow_reward_pool: TokenValue) -> TokenValue:
    denominator = (EPOCH_POW_DISTRIBUTION_RATE_DEN
                   * TARGET_CLAIMS_PER_BLOCK
                   * EXPECTED_BLOCKS_PER_EPOCH)
    return (pow_reward_pool * EPOCH_POW_DISTRIBUTION_RATE_NUM) // denominator
```

Each block, once its transactions have run, credits the pool with its share `POW_SHARE / SHARE_DEN` of the fees it collected, with the `POW_SHARE` and `SHARE_DEN` of the era of its slot ([Block Rewards](block-rewards.md#deterministic-implementation)), so the claims of a block draw on what the blocks before it paid. At each epoch boundary, before any block of the new epoch is processed, `epoch_pow_reward` is set to `compute_epoch_pow_reward(pow_reward_pool)` and held for the epoch, so every claim of an epoch pays the same whatever the fees of its blocks. The division rounds down, and the remainder stays in the pow reward pool. All arithmetic here is checked, in accordance with [Arithmetic](bedrock-mantle.md#arithmetic).

### Exhaustion within an epoch

The reward is fixed for the epoch while every claim draws on the pool and every block credits it. The first condition of [CLAIM_POW_REWARD](#claim_pow_reward) validation, that the reward is positive and the pool covers it, is evaluated for every claim against the pool as it stands at that point in the block, and a claim it rejects invalidates its transaction. When the reward is positive, claiming resumes in the block after the fee shares of the blocks bring the pool back to the reward, or at the next epoch boundary at which the recomputed reward is positive and the pow reward pool covers it, whichever comes first. A reward of `0` holds for its epoch whatever the fees. Since the pool receives only the share `POW_SHARE / SHARE_DEN` of a fee, paying fees to resume claiming costs `SHARE_DEN / POW_SHARE` times what the pool lacks: a pool just short of the reward can make one claim cheap, and each further reward costs `SHARE_DEN / POW_SHARE` times its value in fees, less what the payer earns back through block rewards.

## Acceptance Window

A claim's referenced block must be on the chain the block including the claim extends (the ancestors of that block) and at most `WINDOW` slots older than the block including the claim; the check is step 2 of [CLAIM_POW_REWARD](#claim_pow_reward) validation. The check reads only the block and the chain it extends, so every node reaches the same verdict on the block whichever fork it follows, and a claim is valid only in the blocks that descend from the block it references. A nullifier may be discarded once the block its claim referenced has left the window. Both the check and the discarding use the `WINDOW` of the era of the referenced block's slot ([Era Boundaries](bedrock-eras.md#era-boundaries)). Otherwise an era that changes `WINDOW` lets a discarded nullifier be claimed again.

## Reward Difficulty

```python
def compute_new_reward_difficulty(claims_in_block: uint64,
                                  current_target: PowTarget) -> PowTarget:
    # Unbounded integers over canonical representatives; see Puzzle Target.
    # The demand implied by this block, reconstructed from the target that produced
    # it and smoothed against the target rate; floored at 1 so the division is defined.
    demand = max(1, (EMA_SMOOTHING_PRECISION - EMA_SMOOTHING_FACTOR) * claims_in_block
                    + EMA_SMOOTHING_FACTOR * TARGET_CLAIMS_PER_BLOCK)
    new_target = (TARGET_CLAIMS_PER_BLOCK * current_target
                  * EMA_SMOOTHING_PRECISION) // demand
    return min(max(new_target, REWARD_TARGET_FLOOR), REWARD_TARGET_CAP)
```

`claims_in_block` counts the `CLAIM_POW_REWARD` Operations the block includes. Every claim in a block is validated against the target produced by the previous block's update; the update from a block's own count is applied after the block is processed and governs the next block. At genesis `difficulty_reward` is `REWARD_TARGET_CAP`.

The update is multiplicative in the current target, so a target of zero never recovers. With $`F \gt 0`$, the update from a block without claims is $`\lfloor t \cdot P/F \rfloor`$, which equals $`t`$ for every $`t \lt F/(P-F)`$. `REWARD_TARGET_FLOOR` is the smallest target that a block without claims strictly raises.

## Blend Difficulty

`difficulty_blend` for epoch $`N`$ is computed at the lottery-constants snapshot of epoch $`N-1`$ specified in [Epoch](cryptarchia-protocol.md#epoch), the moment epoch $`N`$'s nonce is fixed, from the blocks of epoch $`N-2`$, and is the public input `pow_blend_difficulty` of [Proof of Quota](proof-of-quota.md) for the whole of epoch $`N`$. For epochs 0 and 1 it is `BLEND_DIFFICULTY_BASE`; the schedule begins with epoch 2, computed during epoch 1 from epoch 0's blocks. If no block of the chain lies in the first `PERIOD` slots of epoch $`N-1`$ ([Epoch Schedule](cryptarchia-protocol.md#epoch-schedule)), `difficulty_blend` of epoch $`N`$ is that of the latest earlier epoch that holds a block.

```python
def compute_epoch_blend_difficulty(epoch_blocks: list[Block],   # the blocks of epoch N-2
                                   previous: PowTarget) -> PowTarget:  # difficulty_blend of epoch N-1
    # Unbounded integers over canonical representatives; see Puzzle Target.
    # Observed load as an exact ratio: num == den at the reference load.
    num = sum(num_transactions(b) for b in epoch_blocks)
    den = TARGET_TXS_PER_BLOCK * len(epoch_blocks)

    lo = previous // BLEND_MAX_STEP
    hi = min(previous * BLEND_MAX_STEP, p - 1)

    if num == 0:
        return hi   # No load observed: as permissive as this epoch's clamp allows.

    # A smaller target is harder, so load divides the baseline:
    #     target = BASE / load ** alpha
    # Only the final root is floored, so the result is at most one unit from exact.
    a, b = BLEND_DAMPING_NUM, BLEND_DAMPING_DEN
    radicand = (BLEND_DIFFICULTY_BASE ** b * den ** a) // num ** a
    return clamp(integer_nth_root(radicand, b), lo, hi)

def integer_nth_root(x: int, n: int) -> int:
    # The floor of the real n-th root: the largest integer r with r**n <= x.
    # Any exact method serves; this reference is a binary search.
    lo, hi = 0, 1 << (x.bit_length() // n + 1)   # hi**n > x by construction
    while lo < hi - 1:
        mid = (lo + hi) // 2
        if mid ** n <= x:
            lo = mid
        else:
            hi = mid
    return lo
```

`previous` is the value computed one snapshot earlier. `BLEND_DIFFICULTY_BASE` is calibrated against a measurement of the work itself: about 38 seconds per solution in expectation on one core of the target machine, a Raspberry Pi 5, measured on that hardware.
