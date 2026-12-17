# [RFC] Mantle: Enforce unique note commitments

**Motivation and proposal:** [PR #588](https://github.com/logos-co/logos-lips/pull/588)

## Change log

| **Revision** | **Description** | **Date** |
| --- | --- | --- |
| v1 | Initial RFC | 2026-12-04 |
| v2 | The Discussion proves uniqueness by induction over every way a note enters a note set, across all note sets, delayed `CHANNEL_WITHDRAW` and `SDP_WITHDRAW` outputs included, and states the assumptions of seed recovery for reward notes and the key a leader staking a note held by `PK0` pays its reward to. The `seed` DST is `NONCE_SEED_V1`. The Wallet Technical Standard words its recommendations more plainly | 2026-12-04 |
| v3 | The Wallet Technical Standard finds reward notes from the seed alone when the seed derives `staking_sk`, and keeps their openings otherwise | 2026-12-09 |
| v4 | Uniqueness covers service reward notes, whose `op_id` names their distribution, and uncles, which grant no reward. Test vectors for `seed`, the output nonces and `reward_nonce`. Block Construction links the Leader Reward Note in one sentence. Implementation covers the ZkTransfers of ZK channel steps | 2026-12-15 |

## Reviewer Orientation

Read the PR's Motivation first.

| # | Priority | Document / Change | What to look for |
| --- | --- | --- | --- |
| 1 | Critical | **Start here**: [Mantle](#zktransfer-output-nonces), ZkTransfer | the `seed` over the four `inputs` and `nonce_randomness`; output nonces in compression mode; no two ZkTransfers share a `seed` |
| 2 | Critical | **Start here**: [Proof of Leadership](#leader-reward-nonce), Leader Reward Note | `reward_nonce` from `slot` and `reward_randomness`; uniqueness on a chain, one block per slot |
| 3 | High | [Mantle](#mantle), Note Commitment and Nullifier | the three sources of nonces and why each is unique |
| 4 | High | [Wallet Technical Standard](#wallet-recommendations) | `reward_randomness` from `staking_sk` and the slot; the key the reward is paid to; seed recovery of reward notes; each receiver gets only its own nonce |
| 5 | Medium | [Block Construction](#leader-reward-nonce) | the leader's witnesses |
| 6 | Low | [Common Cryptographic Components](#chores) | skim: one more compression-mode use |

# Discussion

## Uniqueness from the nullifiers

Every commitment on the ledger, in any note set, is unique. This holds by induction on the order in which notes are created.

- **Base.** The initial notes take `derive_note_nonce(op_id, i, ...)` over the `op_id` of the distribution inscription and distinct indices `i`, so their commitments are distinct.
- **Step.** Every way a note enters a note set gives it a nonce no earlier note has:
  - A ZkTransfer output takes `zkhash(seed, i)`. The ledger accepts a ZkTransfer only if it consumes at least one note, `assert_spendable` rejecting empty inputs. Since every earlier commitment is unique, so is every earlier nullifier `zkhash(NOTE_NF_V1, commitment, nf_sk)`, across all note sets, although each set checks only its own. A nullifier therefore appears in one accepted ZkTransfer at most, so no two ZkTransfers share a `seed`, and the index `i` separates the outputs of one ZkTransfer.
  - A note the ledger creates takes `derive_note_nonce` over an `(op_id, output_number)` no other note shares. A service reward note, which no Operation creates, takes as `op_id` the hash of its `ServiceType` and of the rewarded epoch, which names a single distribution ([Service Reward Distribution](../bedrock-service-reward-distribution.md#service-reward-distribution)).
  - A leader reward note takes a nonce from the slot of its block. An uncle grants no reward ([Uncle References](../cryptarchia-protocol.md#uncle-references)), so only the blocks of the chain create reward notes.
- **Separation.** The three sources use distinct DSTs or modes (`NOTE_NONCE_V1` and `REWARD_NONCE_V1` in hash mode, `zkhash(seed, i)` in compression mode over a `seed` under `NONCE_SEED_V1`), so a nonce of one source equals a nonce of another only through a Poseidon2 collision.

Delayed outputs follow the same rule. A delayed [`CHANNEL_WITHDRAW`](../bedrock-mantle-channels.md#channel_withdraw) is accepted while its inputs are unspent, and several pending withdrawals can name the same inputs. At its due slot, `release_withdrawals` applies a withdrawal only if its inputs are still unspent, consuming them and creating its outputs together, and drops it otherwise. Of the withdrawals sharing an input, one at most creates outputs. An `SDP_WITHDRAW` consumes its service note when it is included and releases its outputs later, so its nullifier is spent before its outputs exist.

The rule holds whoever proves the transfer and whatever `nonce_randomness` it picks, so a receiver needs nothing from the sender beyond the opening of its own note to know that the note is spendable. This is the construction Zcash Orchard uses against the faerie gold attack, where the nullifier of the spent note feeds the nonce of the new one.

The derivation costs one Poseidon2 hash over six elements and eight compressions per ZkTransfer, and replaces eight witnesses with one.

## Privacy of the output nonces

The nullifiers are public, so a `seed` over them alone would let anyone compute every output nonce, and then test a guessed value and key against each output commitment. The private `nonce_randomness` closes that. A receiver learns only the nonce of its own output: from one nonce, `zkhash(seed, i)`, no one recovers the `seed` or the nonces of the other outputs, so the receivers of one ZkTransfer learn nothing about each other's notes. The Wallet Technical Standard recommends drawing `nonce_randomness` at random and never sending the `seed`.

## Uniqueness and privacy of the reward nonce

The leader reward note is created by no ZkTransfer, so its nonce derives from the one value a chain never repeats in its blocks, the slot: `reward_nonce = zkhash(REWARD_NONCE_V1, slot, reward_randomness)`. Two blocks of one chain have different slots, so their reward notes have different nonces whatever randomness the leaders pick. Two blocks of one slot on competing forks can share a reward commitment, but no chain holds both: a chain can reference the other block as an uncle, and an uncle grants no reward.

The nonce stays private through `reward_randomness`. A nonce computable from public data alone would let anyone holding a candidate key, such as the `note_pk` of a declaration or an address its holder published, test it against the `reward_commitment` of every block and link the blocks paying that key.

## Recovering reward notes from the seed

The Wallet Technical Standard recommends `reward_randomness = zkhash(REWARD_RANDOMNESS_V1, staking_sk, slot)` and paying the reward to the public key of the note the leader leads with. The node holds `staking_sk` and the `nf_sk` of the note, so it can compute both, and the holder of the note spends the reward. A wallet recovered from its seed recomputes, for each block, the reward commitment from the public `reward_value`, the slot, and its own keys, and finds every reward it earned.

The circuit leaves `reward_public_key` and `reward_randomness` free, and uniqueness comes from the slot alone, so seed recovery rests on two assumptions:

- the leader follows the recommended policy, the randomness from `staking_sk` and the slot and the reward to the `pk` of the note it leads with;
- the recovered seed derives both that `staking_sk` and that `pk`, as under the default `staking_sk = nf_sk`.

A staker whose `staking_sk` is held apart from the spending wallet, as [PR #553](https://github.com/logos-co/logos-lips/pull/553) allows, or a leader following another policy, keeps the openings of its reward notes, or the `staking_sk` it leads with, in its backup, as a receiver keeps the openings of its transfer notes.

The recommendation pays the reward to the holder of the note that leads. A note held by `PK0`, such as a ZK channel note, has no such holder: anyone who learns the opening of a reward paid to `PK0` spends it, outside the STF of the ZK channel. A leader staking such a note chooses as `reward_public_key` a key whose spending secret key the intended recipient of the reward holds.

Received ZkTransfer notes are not found from the seed alone: their value and nonce are known to the sender and the receiver only, and the receiver keeps them in the backup of its notes.

# Details

## ZkTransfer output nonces

In [Mantle](../bedrock-mantle.md#zero-knowledge-transfer-proof-zktransfer), the witness `outputs_nonce` is replaced by `nonce_randomness: zkhash`, and the circuit adds:

```python
seed = zkhash(FiniteField(b"NONCE_SEED_V1", byte_order="little", modulus= p), inputs[0], inputs[1], inputs[2], inputs[3], nonce_randomness)
outputs_nonce = [zkhash(seed, FiniteField(i, byte_order="little", modulus= p)) for i in range(len(outputs_pk))]  # compression mode
```

The public signals of the circuit and their order stay as on the base branch.

## Leader reward nonce

In the [Proof of Leadership](../cryptarchia-proof-of-leadership.md#leader-reward-note), the witness `reward_nonce` is replaced by `reward_randomness: zkhash`, and the reward commitment is:

```python
reward_nonce = zkhash(FiniteField(b"REWARD_NONCE_V1", byte_order="little", modulus= p), slot, reward_randomness)
assert reward_commitment == zkhash(FiniteField(b"NOTE_CM_V1", byte_order="little", modulus= p), reward_value, reward_nonce, reward_public_key, reward_public_key)
```

`slot` is a public input of the proof. [Block Construction](../bedrock-block-construction.md#construction-procedure) passes `reward_randomness` as a private witness.

## Mantle

[Note Commitment and Nullifier](../bedrock-mantle.md#note-commitment-and-nullifier) states that every note commitment is unique and gives the nonce of each kind of note: derived in the ZkTransfer, `derive_note_nonce` over an `op_id` and an output number for the notes the ledger creates, service reward notes included, derived from the slot for the leader reward. The [Test Vectors](../bedrock-mantle.md#zktransfer-output-nonces) give `seed` and the output nonces of a ZkTransfer, and the [Proof of Leadership](../cryptarchia-proof-of-leadership.md#test-vector) gives a `reward_nonce`.

## Wallet recommendations

The [Wallet Technical Standard](../wallet-technical-standard.md#leader-reward-notes):

- derives `reward_randomness = zkhash(REWARD_RANDOMNESS_V1, staking_sk, slot)` in hash mode;
- takes as `reward_public_key` the `pk` of the note the leader leads with;
- recovers reward notes from the seed when the seed derives `staking_sk`, and keeps their openings otherwise;
- in [Transfer Output Nonces](../wallet-technical-standard.md#transfer-output-nonces), draws `nonce_randomness` at random for each ZkTransfer and gives each receiver only its own nonce.

## Chores

- [Common Cryptographic Components](../common-cryptographic-components.md) lists the output nonce derivation `zkhash(seed, i)` among the uses of the compression mode.
- The Note Tracking section of the Wallet Technical Standard states that every note the wallet receives can be spent.

# Implementation

- [ ] ZkTransfer circuit: replace the `outputs_nonce` witnesses with `nonce_randomness`, derive `seed` and the output nonces; new proving and verification keys
- [ ] Proof of Leadership circuit: replace the `reward_nonce` witness with `reward_randomness` and derive `reward_nonce` from `slot`; new proving and verification keys
- [ ] Node prover inputs: pass `nonce_randomness` to the ZkTransfer prover and `reward_randomness` to the Proof of Leadership prover, and compute output and reward nonces with the same derivations
- [ ] Wallet: draw `nonce_randomness` per ZkTransfer and send each receiver its own nonce; derive `reward_randomness` from `staking_sk` and the slot; pay the reward to the leading note's `pk`; scan blocks for reward notes on recovery, or keep their openings when `staking_sk` is not derived from the seed
- [ ] ZK channel steps: whoever builds the ZkTransfers of a step, the sequencer or a holder who signs it, draws `nonce_randomness` per ZkTransfer and gives each receiver only its own nonce
- [ ] Add or extend tests / test vectors that exercise the change, matching the test vectors of `seed`, the output nonces and `reward_nonce`
- [ ] Verify the implementation matches this specification

# Affected Specifications

| Specification | Status | Note |
| --- | --- | --- |
| [Mantle](../bedrock-mantle.md) | Modified | 2.2.0: ZkTransfer output nonces; unique commitments |
| [Proof of Leadership](../cryptarchia-proof-of-leadership.md) | Modified | 1.4.0: leader reward nonce |
| [Block Construction, Validation and Execution](../bedrock-block-construction.md) | Modified | 1.10.0: the leader's reward witnesses |
| [Wallet Technical Standard](../wallet-technical-standard.md) | Modified | 1.4.0: reward randomness, reward key, recovery, transfer output nonces |
| [Common Cryptographic Components](../common-cryptographic-components.md) | Modified | 1.4.3: compression-mode uses |
