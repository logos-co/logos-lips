# MANTLE-ZONES

| Field | Value |
| --- | --- |
| Name | Mantle Zones |
| Slug | 247 |
| Status | raw |
| Category | Informational |
| Editor | Thomas Lavaur <thomas@logos.co> |
| Contributors | David Rusu <davidrusu@logos.co>, Filip Dimitrijevic <filip@logos.co>, Marcin Pawlowski <marcin@logos.co> |

<!-- timeline:start -->

## Timeline

<!-- timeline:end -->

# Revision History

| **Version** | **Changes** | **Date** |
| --- | --- | --- |
| 1.0.0 | Initial revision. | 2026-11-25 |
| 1.1.0 | `ZONE_CREATE` and a `ZONE_PROVE` carrying a next configuration check that the `posting_timeout` of the configuration is at most its `posting_timeframe` when both are non-zero | 2026-12-03 |

# Introduction

A zone lets a Zone compute its state off chain and settle it on chain with validity proofs of its state transitions. This document specifies the zone Operations; the Mantle Transaction that carries them and the ledger they act on are specified in [Mantle](bedrock-mantle.md), and the sequencing they share with channels in [Mantle Channels](bedrock-mantle-channels.md).

# Overview

## Zones

A [zone](#zone-operations) is an entry of the [`channels_and_zones` map](bedrock-mantle-channels.md#channel-operations), of kind `ZONE`, whose [state](#zone-state) follows a [state transition function (STF)](#stf-verification-key), a [Groth16](common-cryptographic-components.md#groth16-zk-snark) circuit its [creator](#zone_create) chooses. Its [sequencers](bedrock-mantle-channels.md#decentralized-sequencing) take turns, following the same [round-robin](bedrock-mantle-channels.md#decentralized-sequencing) as channels, to post the data of its state transitions with [`ZONE_INSCRIBE`](#zone_inscribe). Anyone then proves these inscriptions with [`ZONE_PROVE`](#zone_prove), one at a time and in the order they were inscribed. Each proof is a step of the zone, the application of one inscription by `ZONE_PROVE`: a proof of its STF takes the zone from its state root and its [config root](#zone-config) to the next ones, and the step mints pending [deposits](#zone_deposit), moves the [notes](bedrock-mantle.md#notes) of the zone and pays some of them out to the [ledger](bedrock-mantle.md#ledger). The steps of the proven prefix of the inscriptions give the state of the zone, and the inscriptions after it wait for their steps. A step reads the [slot](cryptarchia-protocol.md#slot) of the block that included its inscription and the [STF slot](#zone_prove) it carries, a slot its own block is no earlier than, so a zone can depend on time. The STF proof of a step is bound to the [Mantle Transaction](bedrock-mantle.md#mantle-transaction) that carries the step, so a step applies only together with the other Operations of its transaction.

## What the Ledger Checks

The [notes](bedrock-mantle.md#notes) of a zone live in a note set of their own, which only [`ZONE_PROVE`](#zone_prove) spends ([Ledger](bedrock-mantle.md#ledger)). Each transfer of a step is a [ZkTransfer](bedrock-mantle.md#zero-knowledge-transfer-proof-zktransfer) with an `excess_value` of `0`, so whatever the [STF](#stf-verification-key), the ledger checks that a step keeps the value of the notes it moves and spends no note twice. A faulty STF can give the funds of its zone to the wrong users but never create value, so the notes of a zone take part in [Proof of Stake](cryptarchia-proof-of-leadership.md#eligible-sets) as safely as ledger notes. A zone whose funds take part in Proof of Stake should give the notes its transfers create the staking keys of their users, and never `PK0` as their staking key ([Keys](bedrock-mantle.md#keys)), since the deposit note of a step has staking key `0`. The STF proof decides who gets what: which deposits a step mints, and which notes its transfers consume, create and pay out.

## Sequencers Can Only Delay

A [step](#zone_prove) can carry the next [configuration](#zone-config) of its [zone](#zone-operations), made of its [accredited keys](bedrock-mantle-channels.md#message-ordering), its [rotation parameters](bedrock-mantle-channels.md#decentralized-sequencing) and the verification key of its STF. The step then sets that configuration, and its STF proof takes the config root of that configuration as a public input, so the rules of the STF decide who sequences the zone. The [round-robin](bedrock-mantle-channels.md#decentralized-sequencing) hands the turn to the next accredited key when the timeframe or the timeout of a [sequencer](bedrock-mantle-channels.md#decentralized-sequencing) elapses, so a sequencer that refuses to [inscribe](#zone_inscribe) a transition only delays it until a sequencer that accepts it takes its turn, provided the configuration of the zone sets a timeframe; a timeout alone replaces only a sequencer that inscribes nothing. Anyone posts the steps, so no party can hold back the proof of an inscription, and a step applies exactly the data its sequencer inscribed when the STF circuit recomputes the [`op_id`](bedrock-mantle.md#note-commitment-and-nullifier) of that inscription, as [STF Verification Key](#stf-verification-key) recommends.

## Recommendations

The [ledger](bedrock-mantle.md#ledger) leaves the following choices to the zone, and they are recommended to a zone that wants any prover to be able to prove it:

- Hold the [notes](bedrock-mantle.md#notes) of the zone by `PK0` ([Keys](bedrock-mantle.md#keys)), the public key whose secret key everyone knows, so that no [step](#zone_prove) depends on a key one party holds.
- Make a step depend only on its [inscription](#zone_inscribe), which the STF circuit reads through its [`op_id`](bedrock-mantle.md#note-commitment-and-nullifier) ([STF Verification Key](#stf-verification-key)), the [state](#zone-state) before it, the slot of the block of its inscription and its [STF slot](#zone_prove), and on the rest of its [Mantle Transaction](bedrock-mantle.md#mantle-transaction) only as far as the inscription names it, so that every prover that chooses the same STF slot computes the same step.
- Credit every minted [deposit](#zone_deposit) in the state of the zone as its intent asks, since the ledger merges the deposits a step mints into one note and leaves their accounting to the STF.
- Pay the provers inside the zone, since the ledger pays nothing for a step and its prover pays the [fees](bedrock-mantle.md#mantle-transaction-fee) of its [Mantle Transaction](bedrock-mantle.md#mantle-transaction).
- Publish what lets a prover recompute the notes of the zone, such as their openings or the data they derive from, since a [ZkTransfer](bedrock-mantle.md#zero-knowledge-transfer-proof-zktransfer) consuming a note takes its opening.

## What the Ledger Does Not Guarantee

Funds leave a zone only through its [steps](#zone_prove): a user exits when a step pays it out. If no [sequencer](bedrock-mantle-channels.md#decentralized-sequencing) [inscribes](#zone_inscribe), no step can be proven and the funds of the zone stay frozen. Users trust the [STF](#stf-verification-key) circuit of the zone, the rule by which its steps change its verification key, and the [setup](common-cryptographic-components.md#groth16-zk-snark) of each key: a faulty circuit, or a key whose setup lets someone forge proofs, can pay the funds of the zone to anyone.

# State

## Zone State

Validators keep the state of a zone, of kind `ZONE`, in the `zone_state` field of its [`L2State`](bedrock-mantle-channels.md#channel-operations), next to the sequencing fields and the note set that channels and zones share:

```python
class ZoneState:
    key: Groth16VerificationKey           # the verification key of the STF proofs
    state_root: zkhash                    # the state root after the last proven inscription
    config_root: zkhash                   # the config root of the current configuration
    deposits: dict[Hash, PendingDeposit]  # the deposits waiting to be minted,
                                          # by the op_id of their ZONE_DEPOSIT
    unproven: list[(Hash, Slot)]          # the op_id and the block slot of each unproven
                                          # inscription, oldest first

class PendingDeposit:
    value: TokenValue  # the value deposited
    intent: zkhash     # the hash of what the depositor expects from the zone
```

A pending deposit waits in `deposits` until a step mints it. A step proves only the oldest entry of `unproven`, so every step starts from the state root the previous step left, and the proven state of the zone is always a prefix of its inscriptions.

## Zone Config

The configuration of a zone is its accredited keys, its rotation parameters and the verification key of its STF proofs. [`ZONE_CREATE`](#zone_create) sets it, and a [step](#zone_prove) that carries a next configuration replaces it whole.

```python
class ZoneConfig:
    keys: list[Ed25519PublicKey]              # the accredited keys, limited to 65 535 keys
    posting_timeframe: u32                    # number of slots (0 = infinity)
    posting_timeout: u32                      # number of slots (0 = no timeout)
    verification_key: Groth16VerificationKey  # the key of the STF proofs
```

The config root of a configuration is a BLAKE2b-256 hash, under the DST `ZONE_CONFIG_V1`, of its [`ZoneConfig`](bedrock-mantle-encoding.md#zone-operations) encoding, reduced modulo $`p`$ as `op_id` is, since the STF proof takes it as a public input. It is a classic hash because most STF circuits are wrapped zkVMs, for which BLAKE2b is the natural hash.

```python
def zone_config_root(config: ZoneConfig) -> zkhash:
    h = Hasher() # /!\ This is a classic hash not a zkhash /!\
    h.update(b"ZONE_CONFIG_V1")
    h.update(encode(config))  # ZoneConfig of the encoding
    return FiniteField(h.digest(), byte_order="little", modulus= p)
```

The `config_root` of a zone is the config root of the configuration it holds: the accredited keys and rotation parameters of its `L2State` and its `key`. The ledger derives it from the configuration a payload carries, so the STF reads the current configuration of the zone through its config root, and the STF proof of a step, through its next config root, covers exactly the configuration the step carries.

## STF Verification Key

```python
class Groth16VerificationKey:
    alpha: G1
    beta: G2
    gamma: G2
    delta: G2
    ic: list[G1]    # (len = 9) one point per public input of an STF proof, plus one
    alpha_beta: GT  # the pairing e(alpha, beta), computed by the ledger when it stores the key,
                    # not carried by the payload
```

`G1` and `G2` are points of the groups of BN254 of these names, `GT` is an element of its target group, and `alpha`, `beta`, `gamma`, `delta` and `ic` are the points of a [Groth16](common-cryptographic-components.md#groth16-zk-snark) verification key. The pairing $`e(\alpha, \beta)`$ depends on the key alone and is the costliest part of a verification, so it is computed once, when the key is stored.

An STF proof always has eight public inputs, in this order: the state root of the zone, its next state root, the config root of the zone, its next config root ([Zone Config](#zone-config)), the `op_id` of the inscription it proves, the slot of the block that included that inscription, the `stf_slot` of the step, and `mantle_txhash_fr`, the hash of the [Mantle Transaction](bedrock-mantle.md#mantle-transaction) that carries the step, reduced modulo $`p`$ ([`ZONE_PROVE`](#zone_prove)). Since the size of a Groth16 verification key depends only on its number of public inputs, every zone key has the same size, and the ledger stores and verifies the key of every zone the same way.

A zone that applies the data of its inscriptions should have its STF circuit recompute the `op_id` it takes as its fifth public input from the encoded [`ZoneInscribe`](#zone_inscribe) it applies, so that its proof covers exactly the data, parent and signer its sequencer inscribed. The circuit then hashes the inscription with BLAKE2b, over up to [`MAX_OPERATION_DATA_SIZE`](bedrock-mantle-encoding.md#channel-operations) bytes of data.

`Groth16_verify(key, public_inputs, proof)` verifies a proof against a verification key, with its `alpha_beta`, and its public inputs, as [Groth16](common-cryptographic-components.md#groth16-zk-snark) specifies.

# Operations

## Zone Operations

### ZONE_CREATE

Create a zone with its parent, its [configuration](#zone-config) and its initial state root. Anyone can create a zone, under an `L2Id` no channel or zone holds.

The creator chooses the parent of the zone, its first `tip_hash`, which the first [`ZONE_INSCRIBE`](#zone_inscribe) of the zone names as its `parent`, so a zone can continue a lineage it already has, such as the one of a zone it migrates from.

#### Payload

```python
class ZoneCreate:
    zone: L2Id          # 32 bytes, the zone to create
    parent: Hash        # the parent the first inscription of the zone names
    config: ZoneConfig  # the configuration of the zone
    state_root: zkhash  # the initial state root of the zone
```

#### Proof

  The proof is empty.

#### Execution Gas

  Zone Create Operations have a fixed Execution Gas cost of `EXECUTION_ZONE_KEY_GAS`. See [Gas Determination](bedrock-mantle.md#gas-determination) for the Execution Gas values.

#### Validation

  *Given*

```python
create: ZoneCreate

channels_and_zones: dict[L2Id, L2State]
```

  *Validate*

  1. Ensure no channel or zone exists under the id of the zone.
      ```python
      assert create.zone not in channels_and_zones
      ```

  2. Ensure the zone has accredited keys, each with an index the round-robin can hold in a `u16`, and a `posting_timeout` at most its `posting_timeframe` when both are non-zero, so that the round-robin only moves the turn forward ([Decentralized Sequencing](bedrock-mantle-channels.md#decentralized-sequencing)).
      ```python
      assert 0 < len(create.config.keys) < 2**16
      assert (create.config.posting_timeout <= create.config.posting_timeframe
              or create.config.posting_timeout == 0
              or create.config.posting_timeframe == 0)
      ```

  3. Ensure every point of the key is on its curve, in its prime-order subgroup and not the point at infinity, since an invalid point would make the STF proofs of the zone unsound. `is_valid_g1(point)` (resp. `is_valid_g2(point)`) holds when the point satisfies these three conditions in the group $`\mathbb{G}_1`$ (resp. $`\mathbb{G}_2`$) of BN254.
      ```python
      key = create.config.verification_key
      for point in [key.alpha] + key.ic:
          assert is_valid_g1(point)
      for point in [key.beta, key.gamma, key.delta]:
          assert is_valid_g2(point)
      ```

#### Execution

  *Given*

```python
create: ZoneCreate

channels_and_zones: dict[L2Id, L2State]
ledger: Ledger
block_slot: Slot
```

  *Execute*

Create the zone under the configuration of the payload, storing its key with its `alpha_beta` and the config root of the configuration, with the parent of the payload as its tip.

```python
config = create.config
key = config.verification_key
key.alpha_beta = pairing(key.alpha, key.beta)
ledger.sets.append(empty_note_set())
zone = default_l2_state(block_slot,
                        config.keys,
                        ZONE,
                        len(ledger.sets) - 1,
                        ZoneState(key = key,
                                  state_root = create.state_root,
                                  config_root = zone_config_root(config),
                                  deposits = {},
                                  unproven = []))
zone.tip_hash = create.parent
zone.posting_timeframe = config.posting_timeframe
zone.posting_timeout = config.posting_timeout
channels_and_zones[create.zone] = zone
```

### ZONE_INSCRIBE

Write the data of a state transition to a zone, extending the tip of the zone, and the inscription joins the unproven inscriptions of the zone, which its steps prove in that order.

The STF reads the data of the inscription through its `op_id` ([STF Verification Key](#stf-verification-key)). A zone should let its STF prove, for an inscription it cannot apply, a step that mints no deposit, makes no transfer and keeps its state root, so that the inscription does not block the ones after it.

#### Payload

```python
class ZoneInscribe:
    zone: L2Id                # 32 bytes, the zone being written to
    inscription: bytes        # the data of the state transition
    parent: hash              # Previous message in the zone
    signer: Ed25519PublicKey  # Identity of message sender
```

#### Proof

```python
Ed25519Signature  # by the signer, over the mantle_txhash
```

#### Execution Gas

  Zone Inscribe Operations have a fixed Execution Gas cost of `EXECUTION_CHANNEL_INSCRIBE_GAS`. See [Gas Determination](bedrock-mantle.md#gas-determination) for the Execution Gas values.

#### Validation

  *Given*

```python
txhash: hash
msg: ZoneInscribe
sig: Ed25519Signature

channels_and_zones: dict[L2Id, L2State]
block_slot: Slot
```

  *Validate*

  1. Ensure the inscription does not exceed [`MAX_OPERATION_DATA_SIZE`](bedrock-mantle-encoding.md#channel-operations).
      ```python
      assert len(msg.inscription) <= MAX_OPERATION_DATA_SIZE
      ```

  2. Ensure the zone exists, is not the null channel and is of kind `ZONE`.
      ```python
      assert msg.zone in channels_and_zones and msg.zone != NULL_CHANNEL
      zone = channels_and_zones[msg.zone]
      assert zone.kind == ZONE
      ```

  3. Ensure the signer is the sequencer the [round-robin](bedrock-mantle-channels.md#decentralized-sequencing) designates.
      ```python
      current_sequencer_index = round_robin(block_slot, zone)[0]
      assert msg.signer == zone.accredited_keys[current_sequencer_index]
      ```

  4. Ensure the inscription continues the zone sequence.
      ```python
      assert msg.parent == zone.tip_hash
      ```

  5. Verify the signature of the signer.
      ```python
      assert Ed25519_verify(txhash, msg.signer, sig)
      ```

#### Execution

  *Given*

```python
msg: ZoneInscribe

channels_and_zones: dict[L2Id, L2State]
block_slot: Slot
```

  *Execute*

  1. Update the zone sequencer.
      ```python
      zone = channels_and_zones[msg.zone]
      (new_sequencer_index, new_sequencer_starting_slot) = round_robin(block_slot, zone)

      zone.tip_sequencer_starting_slot = new_sequencer_starting_slot
      zone.tip_sequencer = new_sequencer_index
      ```

  2. Update the zone tip.
      ```python
      zone = channels_and_zones[msg.zone]
      zone.tip_hash = hash(encode(msg))
      zone.tip_slot = block_slot
      ```

  3. Queue the inscription for its step, with the slot of its block.
      ```python
      zone = channels_and_zones[msg.zone]
      zone.zone_state.unproven.append((derive_op_id(msg), block_slot))
      ```

The slot of the block is recorded with the [`op_id`](bedrock-mantle.md#note-commitment-and-nullifier) of the inscription because the STF proof of its step takes it as a public input: it is fixed once the inscription is in a block.

### ZONE_DEPOSIT

Deposit value into a zone. The deposit consumes notes of the ledger note set and creates no note: it records a [pending deposit](#zone-state) of its value and its intent in the `deposits` of the zone, under its [`op_id`](bedrock-mantle.md#note-commitment-and-nullifier), until a [`ZONE_PROVE`](#zone_prove) mints it into the note set of the zone.

A deposit waits until a step chosen by the sequencers of the zone mints it, and the ledger never refunds it, so the STF decides when the zone takes it in. The ledger keeps only the value and intent of a deposit: its inscription publishes data for the zone, which its `intent` can commit to.

#### Payload

```python
class ZoneDeposit:
    zone: L2Id
    inputs: list[NoteNullifier]  # nullifiers of the consumed notes of the ledger note set
    commitment_root: MerkleRoot  # the MMR root of the ledger note set at the end of one of the last ROOT_WINDOW blocks
    excess_value: TokenValue     # the excess to pay the fees
    value: TokenValue            # the value deposited
    intent: zkhash               # the hash of what the depositor expects from the zone
    inscription: bytes           # the zone message of the deposit
```

#### Proof

  A Zone Deposit proves the inputs, the deposited value and the excess value with a [Zero Knowledge Transfer Proof (ZkTransfer)](bedrock-mantle.md#zero-knowledge-transfer-proof-zktransfer).

```python
ZkTransfer
```

#### Execution Gas

  Zone Deposit Operations have a fixed Execution Gas cost of `EXECUTION_CHANNEL_DEPOSIT_GAS`. See [Gas Determination](bedrock-mantle.md#gas-determination) for the Execution Gas values.

#### Validation

  *Given*

```python
mantle_txhash_fr: zkhash # mantle_txhash of the tx containing this Operation, reduced modulo p
deposit: ZoneDeposit
deposit_proof: ZkTransfer

channels_and_zones: dict[L2Id, L2State]

ledger: Ledger
```

  *Validate*

  1. Ensure the inscription does not exceed [`MAX_OPERATION_DATA_SIZE`](bedrock-mantle-encoding.md#channel-operations).
      ```python
      assert len(deposit.inscription) <= MAX_OPERATION_DATA_SIZE
      ```

  2. Ensure the zone exists, is not the null channel and is of kind `ZONE`.
      ```python
      assert deposit.zone in channels_and_zones and deposit.zone != NULL_CHANNEL
      zone = channels_and_zones[deposit.zone]
      assert zone.kind == ZONE
      ```

  3. Ensure all inputs are spendable in the [ledger note set](bedrock-mantle.md#ledger), `LEDGER_SET`.
      ```python
      ledger.sets[LEDGER_SET].assert_spendable(deposit.inputs)
      ```

  4. Validate ownership over the consumed notes, and that their value covers the deposited value and the excess value.
      ```python
      assert ledger.sets[LEDGER_SET].verify_transfer(deposit.inputs,
                                                     [],
                                                     checked_uint64(deposit.excess_value + deposit.value),
                                                     deposit.commitment_root,
                                                     mantle_txhash_fr,
                                                     deposit_proof)
      ```

#### Execution

  *Given*

```python
deposit: ZoneDeposit

channels_and_zones: dict[L2Id, L2State]

ledger: Ledger
```

  *Execute*

  1. Consume the inputs in the ledger note set.
      ```python
      ledger.sets[LEDGER_SET].execute_spending(deposit.inputs)
      ```

  2. Record the deposit as pending under its `op_id`.
      ```python
      zone = channels_and_zones[deposit.zone]
      zone.zone_state.deposits[derive_op_id(deposit)] = PendingDeposit(value=deposit.value,
                                                                       intent=deposit.intent)
      ```

### ZONE_PROVE

Apply the oldest unproven inscription of a zone with a step of the zone. Anyone posts it: the step mints the pending deposits it lists into one note of the zone note set, applies its transfers to the notes of the zone and pays their payouts to the ledger note set, and sets the next state root of the zone and, when the step carries one, its next configuration, all of which its STF proof covers.

#### Payload

```python
class ZoneTransfer:
    inputs: list[NoteNullifier]    # nullifiers of the consumed notes of the zone note set
    outputs: list[NoteCommitment]  # commitments of the created notes of the zone note set
    payouts: list[NoteCommitment]  # commitments of the notes created in the ledger note set

class ZoneProve:
    zone: L2Id                          # 32 bytes, the zone
    inscription_id: Hash                # the op_id of the inscription the step proves
    deposits: list[Hash]                # the op_id of each pending deposit the step mints
    transfers: list[ZoneTransfer]       # the transfers of the step, in the order they apply
    state_root: zkhash                  # the next state root of the zone
    stf_slot: Slot                      # a slot the STF reads, no later than the block of the step
    next_config: ZoneConfig | None      # the next configuration of the zone, None to keep the current one
```

A step that carries a next configuration carries all of it, its verification key included, so the configuration of its payload is exactly the one its [config root](#zone-config) hashes.

The `stf_slot` of a step is a lower bound on the slot of its block, which its prover chooses. It serves rules that take effect once a slot has passed, such as timeouts and expiries: such a rule takes effect in a step whose prover sets `stf_slot` at or after that slot. The ledger checks only that the slot of the block of the step is at least `stf_slot`, so the bound costs the STF circuit nothing, and nothing bounds the slot of that block from above.

The deposits a step mints become one note of the zone note set, the deposit note, which holds their total value. It is held by `PK0`, so that any prover can spend it in a transfer of the step or of a later step, and its staking key is `0`, so that no one leads with it ([Keys](bedrock-mantle.md#keys)). Its nonce derives from the `op_id` of the inscription the step proves, and a step proves an inscription once, so no two deposit notes share a commitment.

Each `ZoneTransfer` is a [ZkTransfer](bedrock-mantle.md#zero-knowledge-transfer-proof-zktransfer) whose outputs are its `outputs` followed by its `payouts`, and it balances exactly, with an `excess_value` of `0`. A step therefore pays no fee: its prover pays the fees of its Mantle Transaction with another Operation of it, such as a Transfer.

The STF proof covers the step through `mantle_txhash_fr`, its eighth public input, the hash of the [Mantle Transaction](bedrock-mantle.md#mantle-transaction) that carries the step. That hash binds the whole payload of the step, its inscription id, its minted deposit ids, its transfers, its next state root, its STF slot and its next configuration, together with the rest of the transaction. The STF proof is therefore valid only in the transaction it was made for, as [Mantle](bedrock-mantle.md#mantle-transaction-hash) requires of Operation proofs, so a step applies only together with the other Operations of its transaction. An STF reads what its step applies by opening the transaction, in which it finds its step as the `ZONE_PROVE` whose `inscription_id` is its fifth public input, so the deposits, transfers, payouts and configuration the ledger applies are those the proof covers, even when several steps share a transaction. It reads the value and intent of each deposit the step mints from the payload of its [`ZONE_DEPOSIT`](#zone_deposit), whose `op_id` the step lists in `deposits`.

#### Proof

```python
class ZoneProveOpProof:
    transfer_proofs: list[ZkTransfer]  # one per transfer, in the order of the transfers
    stf_proof: Groth16Proof            # the proof of the STF, under the current key of the zone
```

The ZkTransfers of a step are bound to the inscription it proves, whose `op_id` is the `msg` of every ZkTransfer and the fifth public input of the STF proof, and the STF proof is bound to the transaction that carries the step, whose `mantle_txhash_fr` is its eighth public input.

#### Execution Gas

  Zone Prove Operations have an Execution Gas cost of `EXECUTION_TRANSFER_GAS * len(transfers) + EXECUTION_ZONE_PROOF_GAS`, plus `EXECUTION_ZONE_KEY_GAS` when it carries a next configuration. See [Gas Determination](bedrock-mantle.md#gas-determination) for the Execution Gas values.

#### Validation

  *Given*

```python
mantle_txhash_fr: zkhash # mantle_txhash of the tx containing this Operation, reduced modulo p
prove: ZoneProve
proof: ZoneProveOpProof

channels_and_zones: dict[L2Id, L2State]

ledger: Ledger
block_slot: Slot
```

  *Validate*

  1. Ensure the zone exists, is not the null channel, is of kind `ZONE` and has an unproven inscription, and that the step names the oldest one, `k`, whose `op_id` its proofs take.
      ```python
      assert prove.zone in channels_and_zones and prove.zone != NULL_CHANNEL
      zone = channels_and_zones[prove.zone]
      assert zone.kind == ZONE
      zone_state = zone.zone_state
      assert len(zone_state.unproven) > 0
      (k, slot_k) = zone_state.unproven[0]
      assert prove.inscription_id == k
      msg = FiniteField(k, byte_order="little", modulus= p)
      ```

  2. Ensure the minted deposits are distinct and pending, and sum their values.
      ```python
      assert len(prove.deposits) == len(set(prove.deposits))
      minted = []
      for deposit_id in prove.deposits:
          assert deposit_id in zone_state.deposits
          minted.append(zone_state.deposits[deposit_id])
      total = checked_uint64(sum(deposit.value for deposit in minted))
      ```

  3. Derive the deposit note, if the minted deposits hold any value.
      ```python
      deposit_outputs = []
      if total > 0:
          deposit_note = Note(value=total,
                              nonce=derive_note_nonce(k, 0, total, PK0),
                              public_key=PK0,
                              stake_public_key=0)
          deposit_outputs = [derive_note_commitment(deposit_note)]
      ```

  4. Start from the commitment MMR of the zone note set as it stands, extended with the deposit note.
      ```python
      note_set = ledger.sets[zone.note_set]
      peaks = list(note_set.commitments)
      for note_commitment in deposit_outputs:
          mmr_append(peaks, note_commitment)
      ```

  5. Ensure every transfer is spendable in the zone note set and balances exactly, in the order of the transfers.
      ```python
      assert len(proof.transfer_proofs) == len(prove.transfers)
      step_nullifiers = set()  # the nullifiers of the earlier transfers of the step
      for (transfer, transfer_proof) in zip(prove.transfers, proof.transfer_proofs):
          note_set.assert_spendable(transfer.inputs)
          for note_nullifier in transfer.inputs:
              assert note_nullifier not in step_nullifiers
              step_nullifiers.add(note_nullifier)
          assert ZkTransfer_verify(transfer.inputs,
                                   transfer.outputs + transfer.payouts,
                                   0,  # a transfer of a step balances exactly
                                   mmr_root(peaks),
                                   msg,
                                   transfer_proof)
          # the later transfers of the step cover the outputs of this transfer
          for note_commitment in transfer.outputs:
              mmr_append(peaks, note_commitment)
      ```

  6. Ensure the next configuration, when the step carries one, is valid as [`ZONE_CREATE`](#zone_create) requires, and derive the next config root: the config root of the next configuration when the step carries one, and the current config root of the zone otherwise.
      ```python
      config = prove.next_config
      if config is not None:
          assert 0 < len(config.keys) < 2**16
          assert (config.posting_timeout <= config.posting_timeframe
                  or config.posting_timeout == 0
                  or config.posting_timeframe == 0)
          key = config.verification_key
          for point in [key.alpha] + key.ic:
              assert is_valid_g1(point)
          for point in [key.beta, key.gamma, key.delta]:
              assert is_valid_g2(point)
          next_config_root = zone_config_root(config)
      else:
          next_config_root = zone_state.config_root
      ```

  7. Ensure the block of the step is no earlier than its STF slot.
      ```python
      assert block_slot >= prove.stf_slot
      ```

  8. Verify the STF proof under the current key of the zone, from its state root and config root to the next ones, for the inscription `k`, the slot of its block, the STF slot of the step and the transaction that carries the step.
      ```python
      assert Groth16_verify(zone_state.key,
                            [zone_state.state_root,
                             prove.state_root,
                             zone_state.config_root,
                             next_config_root,
                             msg,
                             FiniteField(slot_k, byte_order="little", modulus= p),
                             FiniteField(prove.stf_slot, byte_order="little", modulus= p),
                             mantle_txhash_fr],
                            proof.stf_proof)
      ```

  9. Add the payouts to the buffer of the ledger note set.
      ```python
      for transfer in prove.transfers:
          ledger.sets[LEDGER_SET].tx_commitment_buffer.extend(transfer.payouts)
      ```

#### Execution

  *Given*

```python
prove: ZoneProve

channels_and_zones: dict[L2Id, L2State]
ledger: Ledger
block_slot: Slot
```

  *Execute*

  1. Mint the deposits: remove them from the pending deposits, and add the deposit note to the zone note set.
      ```python
      zone = channels_and_zones[prove.zone]
      zone_state = zone.zone_state
      note_set = ledger.sets[zone.note_set]
      (k, _) = zone_state.unproven[0]
      total = sum(zone_state.deposits[deposit_id].value for deposit_id in prove.deposits)
      for deposit_id in prove.deposits:
          del zone_state.deposits[deposit_id]
      if total > 0:
          note_set.execute_adding([derive_note_commitment(Note(value=total,
                                                               nonce=derive_note_nonce(k, 0, total, PK0),
                                                               public_key=PK0,
                                                               stake_public_key=0))])
      ```

  2. Apply the transfers, in their order: consume their inputs and create their outputs in the zone note set, and create their payouts in the ledger note set.
      ```python
      for transfer in prove.transfers:
          note_set.execute_spending(transfer.inputs)
          note_set.execute_adding(transfer.outputs)
          ledger.sets[LEDGER_SET].execute_adding(transfer.payouts)
      ```

  3. Remove the proven inscription, and set the next state root.
      ```python
      zone_state.unproven.pop(0)
      zone_state.state_root = prove.state_root
      ```

  4. If the step carries a next configuration, set its accredited keys, its rotation parameters and its verification key, stored with its `alpha_beta`, and restart the round-robin. Set the config root of the zone to the config root of that configuration, which is the `next_config_root` the STF proof takes.
      ```python
      config = prove.next_config
      if config is not None:
          zone.accredited_keys = config.keys
          zone.tip_slot = block_slot
          zone.tip_sequencer = 0
          zone.tip_sequencer_starting_slot = block_slot
          zone.posting_timeframe = config.posting_timeframe
          zone.posting_timeout = config.posting_timeout
          key = config.verification_key
          key.alpha_beta = pairing(key.alpha, key.beta)
          zone_state.key = key
          zone_state.config_root = zone_config_root(config)
      ```

A step with no next configuration leaves the turn to the rotation of the sequencers, so the steps themselves never pin the turn to one sequencer. A change of configuration applies from the block of its step, not from the block of its inscription: the inscriptions after `k` that come before that step are signed under the current keys, and a sequencer a step removes stays accredited until that step is proven.
