# [RFC] Mantle: Enforce unique note commitments

**Motivation and proposal:** [PR #588](https://github.com/logos-co/logos-lips/pull/588)

## Change log

| **Revision** | **Description** | **Date** |
| --- | --- | --- |
| v1 | Initial RFC | 2026-12-04 |

## Reviewer Orientation

Read the PR's Motivation first. The PR sits on [PR #553](https://github.com/logos-co/logos-lips/pull/553), whose notes carry a staking key and whose zones run ZkTransfers in their steps.

| # | Priority | Document / Change | What to look for |
| --- | --- | --- | --- |
| 1 | Critical | **Start here**: [Mantle](#zktransfer-output-nonces), ZkTransfer | the `seed` over the four `inputs` and `nonce_randomness`; `inputs_active[0] == 1`; output nonces in compression mode; no two ZkTransfers share a `seed` |
| 2 | Critical | **Start here**: [Proof of Leadership](#leader-reward-nonce), Leader Reward Note | `reward_nonce` from `slot` and `reward_randomness`; uniqueness on a chain, one block per slot |
| 3 | High | [Mantle](#mantle), Note Commitment and Nullifier | the three sources of nonces and why each is unique |
| 4 | High | [Wallet Technical Standard](#wallet-recommendations) | `reward_randomness` from `staking_sk` and the slot; the key the reward is paid to; seed recovery of reward notes; each receiver gets only its own nonce |
| 5 | Medium | [Block Construction](#leader-reward-nonce), [Mantle Zones](#mantle-zones) | the leader's witnesses; a zone fixes the `nonce_randomness` of its transfers |
| 6 | Low | [Common Cryptographic Components](#chores) | skim: one more compression-mode use |

# Discussion

## Uniqueness from the nullifiers

A ZkTransfer consumes at least one note, and a nullifier is consumed once across all note sets: it hashes a commitment, and a commitment lives in one note set. Hashing the four `inputs` into the `seed` therefore gives every ZkTransfer a distinct `seed`, and the output index gives every output of a ZkTransfer a distinct nonce. The rule holds whoever proves the transfer and whatever `nonce_randomness` it picks, so a receiver needs nothing from the sender beyond the opening of its own note to know that the note is spendable. This is the construction Zcash Orchard uses against the faerie gold attack, where the nullifier of the spent note feeds the nonce of the new one.

`inputs_active[0] == 1` makes the circuit carry the rule on its own. The ledger rejects an Operation with no inputs, and the constraint keeps a proof with no active input, whose `seed` would hash four zeros, from ever being valid.

The derivation costs one Poseidon2 hash over six elements and eight compressions per ZkTransfer, and replaces eight witnesses with one.

## Privacy of the output nonces

The nullifiers are public, so a `seed` over them alone would let anyone compute every output nonce, and then test a guessed value and key against each output commitment. The private `nonce_randomness` closes that. A receiver learns only the nonce of its own output: from one nonce, `zkhash(seed, i)`, no one recovers the `seed` or the nonces of the other outputs, so the receivers of one ZkTransfer learn nothing about each other's notes. The Wallet Technical Standard recommends drawing `nonce_randomness` at random and never sending the `seed`.

A zone draws no randomness: every prover of a step creates the same notes only if the randomness is fixed, so a zone derives the `nonce_randomness` of its transfers from data its STF fixes, such as the `op_id` of the inscription the step proves. The notes of a zone are known to every prover of the zone, so this costs no privacy.

## Uniqueness and privacy of the reward nonce

The leader reward note is created by no ZkTransfer, so its nonce derives from the one value a chain never repeats in its blocks, the slot: `reward_nonce = zkhash(REWARD_NONCE_V1, slot, reward_randomness)`. Two blocks of one chain have different slots, so their reward notes have different nonces whatever randomness the leaders pick. Two blocks of one slot on competing forks can share a reward commitment, but no chain holds both.

The nonce stays private through `reward_randomness`. A nonce computable from public data alone would let anyone holding a candidate key, such as the `note_pk` of a declaration or an address its holder published, test it against the `reward_commitment` of every block and link the blocks paying that key.

## Recovering reward notes from the seed

The Wallet Technical Standard recommends `reward_randomness = zkhash(REWARD_RANDOMNESS_V1, staking_sk, slot)` and paying the reward to the public key of the note the leader leads with, or to its staking key when that public key is `PK0`. The node holds `staking_sk` and the `nf_sk` of the note, so it can compute both, and the holder of the note spends the reward. A wallet recovered from its seed recomputes, for each block, the reward commitment from the public `reward_value`, the slot, and its own keys, and finds every reward it earned. Under the default `staking_sk = nf_sk`, one key gives both. A reward paid to `PK0` itself would be traceable: `NF_SK0` is public, so anyone could compute the nullifier of the reward from the header and link its spend to the block.

The randomness derivation is a recommendation: the circuit leaves `reward_randomness` free, and uniqueness comes from the slot alone.

Received ZkTransfer notes are not found from the seed alone: their value and nonce are known to the sender and the receiver only, and the receiver keeps them in the backup of its notes.

# Details

## ZkTransfer output nonces

In [Mantle](../bedrock-mantle.md#zero-knowledge-transfer-proof-zktransfer), the witness `outputs_nonce` is replaced by `nonce_randomness: zkhash`, and the circuit adds:

```python
assert inputs_active[0] == 1
seed = zkhash(FiniteField(b"NOTE_SEED_V1", byte_order="little", modulus= p), inputs[0], inputs[1], inputs[2], inputs[3], nonce_randomness)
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

[Note Commitment and Nullifier](../bedrock-mantle.md#note-commitment-and-nullifier) states that every note commitment is unique and gives the nonce of each kind of note: derived in the ZkTransfer, `derive_note_nonce` over an `op_id` and an output number for the notes the ledger creates, derived from the slot for the leader reward.

## Wallet recommendations

The [Wallet Technical Standard](../wallet-technical-standard.md#leader-reward-notes):

- derives `reward_randomness = zkhash(REWARD_RANDOMNESS_V1, staking_sk, slot)` in hash mode;
- pays the reward to the `pk` of the note the leader leads with, or to its `stake_pk` when that `pk` is `PK0`, as both keys of the reward note;
- recovers reward notes from the seed;
- in [Transfer Output Nonces](../wallet-technical-standard.md#transfer-output-nonces), draws `nonce_randomness` at random for each ZkTransfer and gives each receiver only its own nonce.

## Mantle Zones

The [Recommendations](../bedrock-mantle-zones.md#recommendations) of a zone derive the `nonce_randomness` of each transfer of a step from data its STF fixes, such as the `op_id` of the inscription the step proves.

## Chores

- [Common Cryptographic Components](../common-cryptographic-components.md) lists the output nonce derivation `zkhash(seed, i)` among the uses of the compression mode.
- The Note Tracking section of the Wallet Technical Standard states that every note the wallet receives can be spent.

# Implementation

- [ ] ZkTransfer circuit: replace the `outputs_nonce` witnesses with `nonce_randomness`, derive `seed` and the output nonces, and constrain `inputs_active[0] == 1`; new proving and verification keys
- [ ] Proof of Leadership circuit: replace the `reward_nonce` witness with `reward_randomness` and derive `reward_nonce` from `slot`; new proving and verification keys
- [ ] Node prover inputs: pass `nonce_randomness` to the ZkTransfer prover and `reward_randomness` to the Proof of Leadership prover, and compute output and reward nonces with the same derivations
- [ ] Wallet: draw `nonce_randomness` per ZkTransfer and send each receiver its own nonce; derive `reward_randomness` from `staking_sk` and the slot; pay the reward to the leading note's `pk`, or its `stake_pk` when the `pk` is `PK0`; scan blocks for reward notes on recovery
- [ ] Add or extend tests / test vectors that exercise the change
- [ ] Verify the implementation matches this specification

# Affected Specifications

| Specification | Status | Note |
| --- | --- | --- |
| [Mantle](../bedrock-mantle.md) | Modified | 2.2.0: ZkTransfer output nonces; unique commitments |
| [Proof of Leadership](../cryptarchia-proof-of-leadership.md) | Modified | 1.4.0: leader reward nonce |
| [Block Construction, Validation and Execution](../bedrock-block-construction.md) | Modified | 1.6.0: the leader's reward witnesses |
| [Wallet Technical Standard](../wallet-technical-standard.md) | Modified | 1.4.0: reward randomness, reward key, recovery, transfer output nonces |
| [Mantle Zones](../bedrock-mantle-zones.md) | Modified | 1.0.1: zone transfers fix their `nonce_randomness` |
| [Common Cryptographic Components](../common-cryptographic-components.md) | Modified | 1.4.2: compression-mode uses |
