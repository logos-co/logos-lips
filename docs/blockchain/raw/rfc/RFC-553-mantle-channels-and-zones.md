# [RFC] Mantle: Channels and zones

**Motivation and proposal:** [PR #553](https://github.com/logos-co/logos-lips/pull/553)

## Change log

| **Revision** | **Description** | **Date** |
| --- | --- | --- |
| v1 | Initial RFC | 2026-11-25 |
| v2 | A channel state holds its kind, its note set and, for a rollup channel, its rollup state, and the null channel has a note set and is rejected by every channel Operation outside Genesis. The next configuration of a step is optional, the effects of a step are hashed with BLAKE2b, the rollup state and its `Groth16VerificationKey`, which stores the pairing `alpha_beta`, have a section of their own in Mantle Rollups, and each element is described by what it is | 2026-11-26 |
| v3 | The Discussion gives the reason for the note set index `2` of the null channel and defines `PK0` and `NF_SK0` before their first use, and leaves the names of the two kinds out | 2026-11-26 |
| v4 | The two kinds are channels and rollups, of kinds `CHANNEL` and `ROLLUP`, and the RFC is published as `RFC-553-mantle-channels-and-rollups.md` | 2026-11-26 |
| v5 | Rollups are zones; a zone is created with its parent and keeps a config root, derived from its configuration, that its steps advance; the STF proof takes the config roots, the STF slot and the transaction hash, with no effects hash, and a step names the inscription it proves | 2026-11-30 |

## Reviewer Orientation

Read [Mantle Zones](../bedrock-mantle-zones.md) first, from `# Overview` to the end: it is new, and every other change serves it or follows the note of four fields. The PR sits on [PR #552](https://github.com/logos-co/logos-lips/pull/552), which places the channel Operations in Mantle Channels, and on [PR #480](https://github.com/logos-co/logos-lips/pull/480), the private note ledger.

| # | Priority | Document / Change | What to look for |
| --- | --- | --- | --- |
| 1 | Critical | **Start here**: [Mantle Zones](#mantle-zones), `ZONE_PROVE` | value conserved by every step; no note spent twice within a step or across steps; the live root; the eight public inputs of the STF proof; the config root the ledger derives from a next configuration; the STF slot check; the STF proof bound to its transaction, and the step naming its inscription |
| 2 | Critical | **Start here**: [Mantle](#mantle), Notes and Keys | the commitment over four fields; `nf_sk` between the spending secret key and the public key; `PK0` and `NF_SK0`; a staking key `0` never leads |
| 3 | Critical | [Proof of Leadership](#proof-of-leadership) and [Proof of Quota](#proof-of-quota) | the witness takes `nf_sk` and `staking_sk`, never `spending_sk`; ticket and entropy from `staking_sk` |
| 4 | High | [Mantle Zones](#mantle-zones), `ZONE_CREATE`, `ZONE_INSCRIBE`, `ZONE_DEPOSIT` | the kind checks; the parent and the config root at creation; the FIFO of unproven inscriptions with their slots; pending deposits under their `op_id` |
| 5 | High | [Mantle Channels](#mantle-channels) | the channel kind; creation by `CHANNEL_CONFIG` only; the null channel before Genesis; `Step` and `STEP_V1` |
| 6 | High | [Mantle Transaction Encoding](#mantle-transaction-encoding) | the zone payloads, `ZoneConfig` with its key, `InscriptionId` and `StfSlot`; compressed points with a single encoding; `Step` without a kind byte; `NoteStakePk` |
| 7 | High | [Bedrock Genesis Block](#bedrock-genesis-block) and [Block Construction](#block-construction-validation-and-execution) | initial notes and declarations with a staking key; the null channel; the batch of ZkTransfers and the STF proofs |
| 8 | Medium | [SDP](#service-declaration-protocol), [Service Reward Distribution](#service-reward-distribution-protocol), [Proof of Work](#proof-of-work), [Common Cryptographic Components](#common-cryptographic-components), [Wallet](#wallet-technical-standard) | `note_stake_pk`; the keys of reward notes; the compression mode of `NF_KDF_V1`; the Staking Keys recommendations |
| 9 | Low | [Cryptarchia Protocol](#cryptarchia-protocol), [Message Encapsulation](#message-encapsulation), [Chores](#chores) | skim: vectors and wording |

# Discussion

## Channels and zones in one map

Channels and zones live in one `channels` map and one id space, and `ChannelState` holds the sequencing fields they share next to its `kind`, `CHANNEL` or `ZONE`, fixed at creation, the index of its `note_set`, and `zone`, a `ZoneState` for a zone and `None` for a channel. The round-robin and the parent and signer checks of an inscription are the same for both kinds, and every channel and zone has a note set, so the Operations of both kinds read it the same way.

Three alternatives lost:

- **A separate zone structure, with its own map and Operations.** It gives fully independent documents, but duplicates the sequencing rules and opens two id spaces to keep apart.
- **The zone fields directly on every entry.** It needs no new type, but every channel carries fields it never uses.
- **One type per kind, each holding the fields of its kind.** Each kind holds only its own fields, but the note set, which every channel has, sits in both types, and every check tests a type where an enum comparison reads plainly.

Each kind has its own Operations: `CHANNEL_CONFIG`, `CHANNEL_INSCRIBE`, `CHANNEL_DEPOSIT` and `CHANNEL_WITHDRAW` for channels, and `ZONE_CREATE`, `ZONE_INSCRIBE`, `ZONE_DEPOSIT` and `ZONE_PROVE`, at opcodes `0x40` to `0x43`, for zones. Each Operation asserts the kind it expects. Shared Operations that branch on the kind would give one payload two meanings, and some of them would be invalid for one kind, such as a withdrawal from a zone. One Operation per kind keeps each payload and each validation for one kind. The range `0x44` to `0x4F` is reserved for later zone Operations.

## Creation by configuration, and the null channel before Genesis

A channel is created only by its first `CHANNEL_CONFIG`, whose `parent` is `ZERO`, and a zone only by `ZONE_CREATE`, which carries its configuration. No inscription creates a channel or a zone. An inscription that created its channel could not say which kind it creates, and the channel would start with its first signer as its only accredited key. With creation by configuration, every channel and zone starts with the kind, committee and parameters its creator chose, and every inscription lands on an entry whose kind is known.

The null channel is a channel that exists before Genesis, with the null key as its only accredited key, `ZERO` as its `tip_hash` and the note set of index `2`, empty before Genesis. Index `2` is the first one after the ledger note set `LEDGER_SET = 0` and the SDP note set `SDP_SET = 1` ([Note sets](../bedrock-mantle.md#ledger)), and the null channel is the first channel. The Cryptarchia inscription of the Genesis block extends it as any inscription extends its channel. So `CHANNEL_INSCRIBE` needs no branch that creates a channel, and the Genesis block needs no configuration to create the null channel. The null channel has a note set like every channel and zone. Every channel and zone Operation rejects it, since its inscriptions are those of the Genesis block, and the Genesis block exempts its two inscriptions from that check.

## A zone is created with its parent

`ZONE_CREATE` carries `parent`, the first `tip_hash` of the zone, which the first `ZONE_INSCRIBE` of the zone names as its `parent`. The creator chooses it, so a zone can continue a lineage it already has, such as the one of a zone it migrates from: its first inscription extends the last message of that lineage as any inscription extends the tip of its zone. The ledger checks nothing else about the parent.

The alternative weighed is a parent of `ZERO` for every zone, as a channel has at creation. It takes no field in the payload, but a zone continuing a lineage would start a second chain of messages, unrelated to the one it continues.

## Notes with a staking key and a nullifier key, without program or data

A note has four fields: `value`, `nonce`, `public_key` and `stake_public_key`. The holder keeps three secrets: `spending_sk` derives `nf_sk` under `NF_KDF_V1`, `nf_sk` derives `public_key`, and `staking_sk` derives `stake_public_key`. The nullifier hashes `nf_sk`. A note has no program and no data field ([Programs governing notes](#programs-governing-notes)). `PK0` and `NF_SK0` are the public key and the nullifier key of the spending secret key `0`, which everyone knows.

- The staking key separates who leads with a note from who spends it. A wallet stakes with a hot key and keeps its spending key cold, and a zone can hold its notes by `PK0` while giving them the staking keys of their users.
- The nullifier key lets the Proof of Leadership prove the nullifier of the note unspent without the spending secret key. A node given `nf_sk` and `staking_sk` leads with a note it cannot spend.

No secret key is known whose public key is `0`, so a note whose staking key is `0` never leads. Since anyone can derive the keys of `PK0`, `PK0` is never a staking key.

## FIFO proving, open to anyone

Sequencers post the data of their state transitions with `ZONE_INSCRIBE`. Anyone posts the step of an inscription with `ZONE_PROVE`, and only for the oldest unproven one. Every input of a step is known once its inscription is in a block, apart from the STF slot and the transaction, which its prover chooses. A step whose STF reads the rest of its transaction only as far as its inscription names it depends on its inscription, the state before it, the slot of its inscription and its STF slot, so once the STF slot of each earlier step is fixed, provers compute the steps of consecutive inscriptions in parallel off chain, and post them in order. The mempool orders the steps by their inscriptions, and consecutive steps can share a block.

The alternatives weighed:

- **The sequencer proves its own inscription.** This ties the proposer to the prover: a sequencer must finish a proof before it posts, and a zone whose proofs take longer than a turn cannot run.
- **Steps accepted out of order and held until the earlier ones are proven.** Nodes would keep proofs waiting to be applied, which anyone can fill with proofs that never apply.
- **An accredited set of provers.** The liveness of the zone would depend on that set.

With FIFO proving, a node never holds a proof it has not applied, and posting a step applies it.

## The live root

The transfers of a step are verified against the live commitment MMR root of the zone note set, extended by the deposit note and by the outputs of the earlier transfers of the step. Ledger Operations name a root of one of the last `ROOT_WINDOW` blocks. With such a root, the step of inscription `k + 1` could only spend what the step of `k` creates once a block holds the step of `k`. Only `ZONE_PROVE` appends to a zone note set, and in the order of the inscriptions, so a prover knows the live root in advance. Consecutive steps then share a block, and even a Mantle Transaction, and a step can name no stale or forged root. A step never reads or writes the buffer of the zone note set.

## Transfers of a step are ZkTransfers

Each transfer of a step is a ZkTransfer, the circuit every other spend uses, with an `excess_value` of `0`. Whatever the STF, the ledger checks that a step keeps the value of the notes it moves and spends no note twice. A faulty STF can give the funds of its zone to the wrong users, but never creates value, so the notes of a zone take part in Proof of Stake as safely as ledger notes. The ZkTransfers of a step join the batch of the ZkTransfers of the block.

A zone holds its notes by `PK0`, the public key of the spending secret key `0`, so that any prover can spend them. The ledger recommends this and does not enforce it, apart from the deposit note, which it creates under `PK0`.

The alternative is a dedicated spend circuit for zone notes, which would check the balance and the fields of the zone notes. It needs a circuit, a trusted setup and a verification path of its own, and gives no guarantee a ZkTransfer does not. A ZkTransfer spends at most 4 notes and creates at most 8, so a step lists as many transfers as it needs, and pays the Execution Gas of each.

## One STF proof with eight public inputs

Each step carries one Groth16 proof of the STF of the zone, under its current key, with eight public inputs:

```python
[state_root,        # the state root of the zone
 next_state_root,   # its next state root
 config_root,       # the config root of the zone
 next_config_root,  # its next config root
 op_id_k,           # the op_id of the inscription k the step proves
 slot_k,            # the slot of the block that included inscription k
 stf_slot,          # the STF slot of the step
 mantle_txhash_fr]  # the hash of the Mantle Transaction that carries the step
```

A fixed number of public inputs fixes the size of every verification key at 9 `IC` points, so the ledger stores and verifies the key of every zone the same way. The pairing $`e(\alpha, \beta)`$ depends on the key alone and is the costliest part of a verification, so the ledger computes it once, when it stores the key, as its `alpha_beta`. Each input is one field element, whatever the size of the step: the two state roots and the two config roots carry the state of the zone across the step ([A config root next to the state root](#a-config-root-next-to-the-state-root)), `op_id_k` and `slot_k` name the inscription and when it landed, `stf_slot` bounds when the step lands ([The STF slot](#the-stf-slot)), and `mantle_txhash_fr` binds everything else the step carries ([The STF proof is bound to its transaction](#the-stf-proof-is-bound-to-its-transaction)).

`slot_k` lets a zone depend on time. It is the slot of the block that included the inscription, recorded with its `op_id` in the FIFO, and so known to every prover as soon as the inscription lands.

The ZkTransfers of a step are bound to `op_id_k`, the fifth public input of the STF proof and the `msg` of every ZkTransfer, and the STF proof to `mantle_txhash_fr`. The STF proof covers the whole step, so the transaction binds the step once, through its STF proof, and a step is valid only in the transaction its STF proof was made for.

## Deposits wait until the sequencers mint them

`ZONE_DEPOSIT` consumes ledger notes and records a pending deposit, its value and intent, under its `op_id`. A deposit waits until a step mints it, and the sequencers of the zone choose which deposits a step mints through the data they inscribe. The ledger never refunds a deposit.

A rule over deposits can give at most two of three properties: no stall of the zone, no censorship of a deposit, and no harm from spam. The rules weighed:

| Rule | What fails |
| --- | --- |
| Forced inclusion: an inscription is invalid while it leaves deposits pending | the circuit handles a fixed number of deposits per step, so a flood of deposits blocks the zone for good |
| A queue that refuses deposits once full | spam crowds out real deposits |
| An inscription takes the oldest deposits first | spam delays real deposits |
| The sequencer takes `min(max_deposits, queued)`, each deposit at least `min_deposit` | two ledger parameters per zone, a count the ledger checks, and a sequencer willing to pay can delay a deposit |

With no rule, a deposit never stalls the zone. A sequencer that ignores a deposit delays it until a sequencer of the rotation mints it, and the STF decides what a deposit means and when the zone takes it in. If every sequencer ignores a deposit, its value stays pending: users trust the sequencers of a zone with their deposits as they trust its STF with their notes.

A refund by the ledger after a delay would race the step that mints the deposit. That step lists the deposit, and its STF proof covers its value, so a refund that lands first invalidates a proven step, and every later inscription waits for a new proof of it. A refund made by the STF is a payout, and every payout costs the prover of the step a ZkTransfer output, so crediting each minted deposit in the state of the zone is the recommended practice.

## Sequencers can only delay

A step carries the next configuration of the zone, its accredited keys, rotation parameters and verification key, when its STF changes it, and its STF proof takes the config root of that configuration as its next config root, so the rules of the STF decide who sequences the zone. A channel reconfigures with a threshold of signatures of its accredited keys. For a zone, that threshold could replace the other sequencers and censor without limit, so the configuration of a zone changes only through its steps.

The round-robin hands the turn to the next accredited key when the timeframe or the timeout of a sequencer elapses. A sequencer that refuses an inscription therefore only delays it until a sequencer that accepts it takes its turn, provided the configuration sets a `posting_timeframe`. A `posting_timeout` alone replaces only a sequencer that inscribes nothing, so a sequencer that inscribes other data holds its turn. A zone that wants censorship to cost only a delay sets a timeframe.

A change of configuration applies from the block of its step, not of its inscription. The inscriptions after `k` that land before that step are signed under the current keys, and a sequencer the step removes stays accredited until the step is proven.

## A config root next to the state root

A zone holds a state root and a config root, and each step advances both: the STF proof takes the current config root and the next one as its third and fourth public inputs. The config root is `zone_config_root(config)`, a BLAKE2b-256 hash, under `ZONE_CONFIG_V1`, of the `ZoneConfig` encoding of the configuration, reduced modulo $`p`$ as `op_id` is. It covers the accredited keys, the rotation parameters and the verification key. With a root of its own, the configuration is something the STF reads and proves: the STF reads its current configuration through `config_root` and proves the next one through `next_config_root`.

A step carries `next_config`, a `ZoneConfig`, or `None`, which keeps the configuration. When it carries one, the ledger hashes it from the payload and passes that hash as `next_config_root`, so the ledger applies exactly the configuration the proof names. When it carries none, `next_config_root` is the current config root, and the proof attests that the step keeps the configuration. The ledger therefore hashes a configuration only when a step changes it, and most steps keep it, so their payload carries one byte for it. A `ZoneConfig` always carries its verification key, so the configuration of a payload is exactly the one its config root hashes, and a step that changes only the sequencers restates the key.

The alternatives weighed:

- **A configuration whose verification key is optional.** A step that changes only the sequencers would save the 512 bytes of the key, but the configuration the ledger hashes would differ from the one the payload carries, and the ledger would assemble it from the payload and the stored key.
- **A `zkhash` of the configuration.** A hand-written circuit recomputes it cheaply, but the configuration holds Ed25519 keys and BN254 points of 32 and 64 bytes, which a `zkhash` would have to split into field elements in a packing of its own. Most STF circuits are wrapped zkVMs, for which BLAKE2b is the natural hash.

A step that carries a configuration applies it and restarts the round-robin, as `CHANNEL_CONFIG` does, which sets the turn to `keys[0]`. A step with no configuration leaves the rotation as it stands: restarting on every step would hand the turn back to `keys[0]` at each step, and with steps landing within a timeframe, `keys[0]` would hold the turn for good.

## The STF proof is bound to its transaction

The STF proof takes `mantle_txhash_fr`, the `mantle_txhash` of the Mantle Transaction that carries the step, reduced modulo $`p`$, as its eighth public input, as Mantle requires of Operation proofs ([Mantle Transaction Hash](../bedrock-mantle.md#mantle-transaction-hash)). That hash covers the whole payload of the step, its inscription id, its minted deposit ids, its transfers, its next state root, its STF slot and its next configuration, together with every other Operation of the transaction. The STF proof is valid only in the transaction it names, so a step can take part in an atomic composition with other Operations of that transaction: it applies only together with them. A step names the inscription it proves in `inscription_id`, which the ledger checks is `op_id_k`. An STF reads what its step applies by opening the transaction, in which it finds its step as the `ZONE_PROVE` that names its inscription, the fifth public input, so the deposits, transfers, payouts and configuration the ledger applies are those the proof covers, even when several steps of one zone share a transaction. It reads the value and intent of each deposit the step mints from the payload of the `ZONE_DEPOSIT` whose `op_id` the step lists.

The cost is accepted: a change to the transaction, such as its fee Transfer or its gas price, needs a new STF proof, and an STF that reads what its step applies opens the encoding of the Mantle Transaction. A prover therefore fixes the whole transaction before it proves the step.

The alternatives weighed:

- **A hash of the effects of the step.** A BLAKE2b hash of the minted deposits, the transfers and the next configuration packs the step into one field element, which the STF opens without parsing a transaction, and a proven step fits any transaction, such as one paying a higher fee. The step is then bound to no other Operation of its transaction: a copy of it applies in any transaction, so it cannot take part in an atomic composition.
- **A Merkle root of the Operations of the transaction.** The STF would open only its own Operation, with a path, at a cost that does not grow with the rest of the transaction, and the proof would be bound to the transaction as with `mantle_txhash_fr`. Every node would compute that root, a second hash of each transaction carrying a step, next to the `mantle_txhash` it computes for every transaction.

## The STF slot

`ZONE_PROVE` carries `stf_slot`, the seventh public input of the STF proof, and the ledger checks only that the slot of the block of the step is at least `stf_slot`. The slot of the inscription bounds when the data was posted, and `stf_slot` is a lower bound on the slot of the block of the step, which its prover chooses. It serves rules that take effect once a slot has passed, such as timeouts and expiries: such a rule takes effect in a step whose prover sets `stf_slot` at or after that slot, and nothing bounds the slot of the block of the step from above. The ledger checks the bound with one comparison, at no proving cost, and checks no relation between `stf_slot` and the slot of the inscription. The prover chooses `stf_slot`, so it is known before the step is proven and consecutive steps are proven in parallel, and a step is valid only in a block at or after its STF slot.

The alternatives weighed:

- **No STF slot.** The STF reads only `slot_k`, the slot of the inscription, so a timeout or expiry that passes between the inscription and its step cannot take effect in that step.
- **The slot of the block of the step as a public input.** It gives the STF the exact slot, but no prover knows it in advance, which would rule out parallel proving.

## The STF reads its inscription through its op_id

The ledger does not read the data of a zone inscription. A zone that applies that data should have its STF circuit recompute `op_id_k` from the encoded `ZoneInscribe` it applies, so that its proof covers exactly the data, parent and signer its sequencer inscribed. Without it, a prover could apply data no sequencer inscribed, and the sequencers would lose their role.

The cost is BLAKE2b inside the circuit, over up to `MAX_OPERATION_DATA_SIZE`, 1,835,008 bytes, of data. BLAKE2b takes about 100 times the constraints of Poseidon2 ([Common Cryptographic Components](../common-cryptographic-components.md)), and the cost grows with the size of the inscription, which the zone chooses.

The alternative weighed is a `zkhash` commitment to the inscription, as a ninth public input. A circuit opens it cheaply, but every node would compute Poseidon2 over up to 1,835,008 bytes for each inscription, and the key of every zone would grow by one point. `op_id` exists for every Operation and costs nodes nothing more, so the cost of binding the data falls on the provers of the zones that need it.

## Deposits of zero value

A `ZONE_DEPOSIT` with a `value` of `0` is valid. It leaves a pending deposit that the STF may never mint, and that entry stays in the state of the zone. The depositor pays its gas, and its ZkTransfer consumes at least one ledger note, so a spammer pays for every entry it adds. A minimum deposit value would add a ledger parameter per zone and leave spam at that minimum. The spam is accepted.

## Programs governing notes

[PR #481](https://github.com/logos-co/logos-lips/pull/481) adds programs that govern notes inside channels: notes with `program` and `data` fields, `PROGRAM_REGISTER`, program deposits and program steps proven with a ZkProgramSpend, and the openings of the program notes. In those steps, the sequencer that inscribes a step also proves it.

This PR takes the staking key and the nullifier key from PR #481, and none of its programs. Through a zone, a Zone gets the same power, with the proposer separated from the prover:

- The STF of a zone governs every note of the zone, so a field naming a program and a field of program data in every note would repeat what the state of the zone holds.
- A ZkTransfer with an `excess_value` of `0` gives the balance and Proof of Stake guarantees the ZkProgramSpend gives, with no circuit of its own.
- The note commitment hashes four fields, and the ZkTransfer, the Proof of Leadership and the leader branch of the Proof of Quota open no program fields.
- Channels hold user notes, which their holders move with steps, and a mini-block holds one kind of step.

## Compatibility

A node that follows this PR and one that follows its base disagree on every note commitment and nullifier, on the encoding of a `ChannelInscribe` with steps and of an `SDPDeclare`, and on the opcodes `0x40` to `0x43`. The ZkTransfer, Proof of Leadership and Proof of Quota circuits change, so each takes a new trusted setup and new proving and verification keys.

# Details

## Mantle Zones

Version 1.0.0, a new document, published as `bedrock-mantle-zones.md`. It specifies zones and their four Operations, each with the sections Payload, Proof, Execution Gas, Validation and Execution. Its Overview, between the Introduction and the Operations as in Mantle and Mantle Channels, describes zones and states what the ledger checks, why the sequencers can only delay, what it recommends to a zone that wants any prover to prove it, and what it does not guarantee. The state of a zone, its configuration with its config root, and the verification key of its STF have a section of their own, before the Operations.

The state of a zone is the `zone` field of its `ChannelState`, whose `kind` is `ZONE`, and its key a `Groth16VerificationKey`, the points of a Groth16 verification key with `ic` of 9 points and `alpha_beta`, their pairing $`e(\alpha, \beta)`$, computed when the key is stored. Its configuration is a `ZoneConfig`, whose config root is a BLAKE2b-256 hash under the DST `ZONE_CONFIG_V1`, reduced modulo $`p`$:

```python
class ZoneState:
    key: Groth16VerificationKey           # the verification key of the STF proofs
    state_root: zkhash                    # the state root after the last proven inscription
    config_root: zkhash                   # the config root of the current configuration
    deposits: dict[Hash, PendingDeposit]  # the deposits waiting to be minted, by their op_id
    unproven: list[(Hash, Slot)]          # the op_id and block slot of each unproven inscription

class ZoneConfig:
    keys: list[Ed25519PublicKey]              # the accredited keys
    posting_timeframe: u32                    # number of slots (0 = infinity)
    posting_timeout: u32                      # number of slots (0 = no timeout)
    verification_key: Groth16VerificationKey  # the key of the STF proofs

def zone_config_root(config: ZoneConfig) -> zkhash:
    h = Hasher()
    h.update(b"ZONE_CONFIG_V1")
    h.update(encode(config))
    return FiniteField(h.digest(), byte_order="little", modulus= p)
```

- **`ZONE_CREATE`** (`0x40`) creates a zone under a `ChannelId` no channel or zone holds, with its parent, its `ZoneConfig` and its initial state root. The parent is the first `tip_hash` of the zone, which its first `ZONE_INSCRIBE` names, and the config root is `zone_config_root` of the configuration. Every point of the key is checked on its curve, in its prime-order subgroup and not at infinity. Its proof is empty.
- **`ZONE_INSCRIBE`** (`0x41`) writes the data of a state transition. The sequencer the round-robin designates signs it, it extends the tip of the zone, and its `op_id` and block slot join `unproven`.
- **`ZONE_DEPOSIT`** (`0x42`) consumes ledger notes with a ZkTransfer with no outputs, whose excess is `value + excess_value`, and records a `PendingDeposit(value, intent)` under its `op_id`. Its `excess_value` pays fees. Its `inscription` publishes data for the zone, which the ledger does not keep.
- **`ZONE_PROVE`** (`0x43`) applies the oldest unproven inscription `k`, whose `op_id` it names in `inscription_id`. It mints the deposits it lists into one deposit note, `Note(total, derive_note_nonce(op_id_k, 0, total, PK0), PK0, 0)`, applies its transfers to the zone note set and creates their payouts in the ledger note set, and sets the next state root and, when the step carries a `next_config`, the next configuration and its config root. It carries `stf_slot`, and the slot of its block is at least `stf_slot`. Its proof is a `ZoneProveOpProof`: one ZkTransfer per transfer, bound to `op_id_k`, then the STF proof, verified under the current key of the zone with eight public inputs: the state root and the config root before and after the step, `op_id_k`, `slot_k`, `stf_slot` and `mantle_txhash_fr`. The next config root is `zone_config_root(next_config)` when the step carries a configuration, and the current config root otherwise. The round-robin restarts only when the step carries a configuration.

`ZONE_CREATE` asserts that the channel does not exist, the other three that it is not the null channel and that its kind is `ZONE`, and only `ZONE_PROVE` spends from or adds to a zone note set. The Execution Gas of `ZONE_CREATE` is `EXECUTION_ZONE_KEY_GAS`; that of `ZONE_PROVE` is `EXECUTION_TRANSFER_GAS * len(transfers) + EXECUTION_ZONE_PROOF_GAS`, plus `EXECUTION_ZONE_KEY_GAS` with a next configuration. `ZONE_INSCRIBE` and `ZONE_DEPOSIT` cost what `CHANNEL_INSCRIBE` and `CHANNEL_DEPOSIT` cost.

## Mantle

Version 2.1.0.

- **Notes.** A note carries `stake_public_key`, and the commitment hashes it:

  ```diff
   class Note:
       value: TokenValue
       nonce: NoteNonce
       public_key: ZkPublicKey        # the holder, whose nullifier key derives the nullifier
  +    stake_public_key: ZkPublicKey  # the staking key, whose secret the Proof of Leadership takes
  ```

- **Keys.** A new `### Keys` section derives `nf_sk = zkhash(NF_KDF_V1, spending_sk)` and `public_key = zkhash(KDF, nf_sk)`, defines `PK0` and `NF_SK0`, and states that spending takes `spending_sk` alone and leading takes `nf_sk` and `staking_sk`. `derive_note_nullifier` hashes `nf_sk`.
- **ZkTransfer.** The witness holds the spending secret key and the staking key of each input and output. The circuit derives `nf_sk` and the public key from the spending secret key, and every commitment over four fields. It does not prove the staking key of an input.
- **Opcodes.** `ZONE_CREATE` to `ZONE_PROVE` at `0x40` to `0x43`, linked to Mantle Zones, with `0x44` to `0x4F` reserved. `ZONE_CREATE` creates a zone with its parent and its configuration.
- **Transaction and ledger.** The `excess_value` of `ZONE_DEPOSIT` pays fees. The ZkTransfers of `ZONE_PROVE` are bound to the `op_id` of the inscription the step proves and verified against the live MMR of the zone note set, and the STF proof of the step is bound to the `mantle_txhash`. The Ledger table gives every channel and every zone, the null channel first, a note set from index `2` on, in creation order. The deposit note of a step derives its nonce from the `op_id` of the inscription the step proves.
- **Test vectors.** They cover the zone Operations, a `ZONE_CREATE` with its parent and a `ZONE_PROVE` with the id of its inscription, its STF slot and a next configuration, and follow the encoding of `ChannelInscribe` and `SDPDeclare`. The verification key of `ZONE_CREATE`, which the configuration of `ZONE_PROVE` carries as well, holds real points, with nine `ic` points.

## Mantle Channels

Version 1.1.0.

- `ChannelState` gains `kind: ChannelKind`, `CHANNEL` or `ZONE`, and `zone: ZoneState | None` next to its `note_set`. `default_channel` takes the kind, the note set and the zone state.
- A channel is created only by its first `CHANNEL_CONFIG`, whose `parent` is `ZERO`. `CHANNEL_INSCRIBE` creates no channel. `CHANNEL_CONFIG`, `CHANNEL_INSCRIBE`, `CHANNEL_DEPOSIT` and `CHANNEL_WITHDRAW` assert `chan.kind == CHANNEL`.
- The null channel is a channel that exists before Genesis, with the null key, the note set of index `2` and the fields `default_channel` gives at slot `0`. Its `ChannelId` is `NULL_CHANNEL`, which every channel and zone Operation rejects.
- `UserStep` becomes `Step`, bound to `step_id`, a BLAKE2b-256 hash under the DST `STEP_V1`.
- The party table splits the roles: the spending secret key moves and withdraws a note, and the nullifier key with the staking secret key leads with it.

## Mantle Transaction Encoding

Version 2.1.0.

- `ZoneCreate`, `ZoneInscribe`, `ZoneDeposit` and `ZoneProve` under `### Zone Operations`, and `ZoneProveOpProof` among the proofs. `ZoneCreate = ChannelId Parent ZoneConfig StateRoot`. `ZoneProve = ChannelId InscriptionId DepositIds ZoneTransfers StateRoot StfSlot OptionalConfig`, with `InscriptionId` the `op_id` of the inscription the step proves, `StfSlot` a `UINT64` and `OptionalConfig` `%x00` to keep the current configuration, or `%x01` and a `ZoneConfig`.
- `ZoneConfig = KeyCount *Signer PostingTimeframe PostingTimeout Groth16VerificationKey`, the bytes its config root hashes, its verification key always included.
- `Groth16VerificationKey = Alpha Beta Gamma Delta IC`, with `IC` exactly 9 points, one per public input of an STF proof plus one. Its `alpha_beta` is derived, not encoded.
- `Groth16Proof` replaces the `Groth16` terminal and is made of compressed `G1Point` (32 bytes) and `G2Point` (64 bytes). A decoder rejects the infinity flag and any coordinate not less than $`q`$, so each point has a single encoding. A proof is decompressed only when verified.
- `Step = Inputs Outputs CommitmentRoot Inscription`, with no kind byte.
- `SDPDeclare` carries `NoteStakePk` after `NotePk`.

## Proof of Leadership

Version 1.3.0. The witness holds `nf_sk` and `staking_sk`. The circuit derives the public key from `nf_sk` and the staking key from `staking_sk`, hashes four fields into the commitment, and derives the nullifier from `nf_sk`, and the ticket and entropy contribution from `staking_sk`. The leader reward note has `reward_public_key` as both its public key and its staking key.

```diff
-  ticket = zkhash(LEAD_V1, epoch_nonce, slot, commitment, sk)
+  ticket = zkhash(LEAD_V1, epoch_nonce, slot, commitment, staking_sk)
```

## Proof of Quota

Two versions: 1.4.0 from [#526](#chores), and 1.5.0. In 1.5.0, the leader branch takes `pol_nullifier_key` and `pol_staking_secret_key`, follows the Proof of Leadership over the staking key of the note, and derives the selection randomness of a leader from the staking secret key. The proof is encoded as a `Groth16Proof`.

## Common Cryptographic Components

Version 1.4.0. The nullifier key derivation `zkhash(NF_KDF_V1, spending_sk)` uses the compression mode of Poseidon2, and the note nullifier hashes `nf_sk`.

## Block Construction, Validation and Execution

Version 1.5.0. The leader reward note has `reward_public_key` as both its keys. The ZkTransfers of a `ZONE_PROVE` join the batch of the block, and each STF proof is verified alone under the current key of its zone, since keys differ between zones and can change with each step. The proof of leadership is a `Groth16Proof`.

## Bedrock Genesis Block

Version 1.4.0. The public key of each initial note is also its staking key, and each initial declaration names `note_stake_pk`. The null channel exists before Genesis with the note set of index `2`, a third empty note set, and the Cryptarchia inscription extends it from its `tip_hash`, `ZERO`. A fourth Genesis Validation Exemption lifts the rejection of the null channel for the two Genesis inscriptions. The null proof of leadership is 128 zero bytes, which encode no point.

## Service Declaration Protocol

Version 1.10.0. `DeclarationMessage` and `DeclarationInfo` carry `note_stake_pk` next to `note_pk`, the keys of the service note and of the rewards of the validator. The `zk_id` is the key the validator proves in the Proof of Quota and holds no funds.

## Service Reward Distribution Protocol

Version 1.5.0. The reward note of a `zk_id` is created under the `note_pk` and `note_stake_pk` of its declaration, its nonce derived over `note_pk`.

## Proof of Work

Version 1.3.0. The note a reward claim creates has the public key of the claim as both its public key and its staking key.

## Wallet Technical Standard

Version 1.3.0. $`k_{\text{logos}}`$ is the spending secret key, which derives `nf_sk` and then the public key. A tracked note carries its staking key, and its nullifier hashes `nf_sk`. A new Staking Keys section recommends `staking_sk = nf_sk` by default, which gives cold staking, and cold keys for a service declaration. Every channel has a note set.

## Cryptarchia Protocol

Version 1.3.2. The transaction Merkle root, body root and block ID test vectors cover the zone Operations and follow the encoding of `ChannelInscribe` and `SDPDeclare`.

## Message Encapsulation

Version 1.3.0, from [#526](#chores). The Proof of Quota public values hold the first and last slots of the epoch, and `pol_sl` is a slot of the epoch in the core and proof of work cases.

## Chores

- [PR #526](https://github.com/logos-co/logos-lips/pull/526), which binds the slot of the Proof of Quota to its epoch, is carried in with its own revision rows and its RFC document, [RFC-526](RFC-526-blend-bind-the-proof-of-quota-slot-to-its-epoch.md). So Proof of Quota has two rows from this PR, 1.4.0 from #526 and 1.5.0, and Message Encapsulation has the 1.3.0 row of #526.
- RFC-526 names the public inputs `pol_window_first_slot` and `pol_window_last_slot`, as Proof of Quota and Message Encapsulation do, and states once that the window they bound is the epoch.
- `scripts/blockchain_structure.py` maps Mantle Zones under Mantle in the generated summary, next to Mantle Channels.
- [Gas Cost Determination](../analysis-gas-cost-determination.md), version 1.8.2: the execution of a channel inscription applies its steps to the note set of an existing channel and creates no channel record.
- The 2.0.0 row of Mantle Transaction Encoding, from PR #480, which is not on master, names steps by the name this PR gives them.

# Implementation

- [ ] ZkTransfer circuit: derive `nf_sk` from the spending secret key and the public key from `nf_sk`, and hash the four note fields in every input and output commitment.
- [ ] Proof of Leadership circuit: take `nf_sk` and `staking_sk`, hash the four note fields, derive the ticket and entropy contribution from `staking_sk`, and commit the reward note under `reward_public_key` twice.
- [ ] Proof of Quota circuit, leader branch: take `pol_nullifier_key` and `pol_staking_secret_key`, hash the four note fields, and derive the selection randomness from the staking secret key.
- [ ] Run the trusted setups of the three circuits and publish their keys.
- [ ] Re-run the ZkTransfer, Proof of Leadership and Proof of Quota proving benchmarks on the new circuits, and update their results.
- [ ] Measure `EXECUTION_ZONE_KEY_GAS` and `EXECUTION_ZONE_PROOF_GAS`, the key checks with the pairing $`e(\alpha, \beta)`$ and the config root of a configuration, and the verification of an STF proof with eight public inputs, and add their values to the Gas Determination table of Mantle in a later PR.
- [ ] Node, notes and keys: `stake_public_key` in notes, `nf_sk` and `NF_KDF_V1`, nullifiers over `nf_sk`, `PK0` and `NF_SK0`, `note_stake_pk` in SDP declarations and reward notes, and wallet key derivation.
- [ ] Node, channels: the channel kind, creation by `CHANNEL_CONFIG` only, the null channel before Genesis with the note set of index `2`, rejected by every channel Operation outside Genesis, the kind checks, and `Step` under `STEP_V1` with no kind byte.
- [ ] Node, zones: `ZONE_CREATE` with its parent, `ZONE_INSCRIBE`, `ZONE_DEPOSIT` and `ZONE_PROVE`, the zone state with its config root and `zone_config_root` under `ZONE_CONFIG_V1`, the live root, the check that a step names the oldest unproven inscription, the STF slot check, and the STF verification with eight public inputs, bound to the transaction hash.
- [ ] Node, encoding and blocks: compressed `G1Point` and `G2Point` with a single encoding, the zone payloads with `ZoneConfig`, `InscriptionId` and `StfSlot`, the ZkTransfers of `ZONE_PROVE` in the batch of the block, and each STF proof verified alone.
- [ ] Reproduce the test vectors of Mantle and of the Cryptarchia Protocol, and add a focused test for each zone Operation.
- [ ] Verify the implementation matches this specification.

# Affected Specifications

| Specification | Status | Note |
| --- | --- | --- |
| [Mantle Zones](../bedrock-mantle-zones.md) | Created | 1.0.0 |
| [Mantle](../bedrock-mantle.md) | Modified | 2.1.0 |
| [Mantle Channels](../bedrock-mantle-channels.md) | Modified | 1.1.0 |
| [Mantle Transaction Encoding](../bedrock-mantle-encoding.md) | Modified | 2.1.0 |
| [Proof of Leadership](../cryptarchia-proof-of-leadership.md) | Modified | 1.3.0 |
| [Proof of Quota](../proof-of-quota.md) | Modified | 1.4.0 (#526) and 1.5.0 |
| [Common Cryptographic Components](../common-cryptographic-components.md) | Modified | 1.4.0 |
| [Block Construction, Validation and Execution](../bedrock-block-construction.md) | Modified | 1.5.0 |
| [Bedrock Genesis Block](../bedrock-genesis-block.md) | Modified | 1.4.0 |
| [Service Declaration Protocol](../bedrock-service-declaration-protocol.md) | Modified | 1.10.0 |
| [Service Reward Distribution Protocol](../bedrock-service-reward-distribution.md) | Modified | 1.5.0 |
| [Proof of Work](../proof-of-work.md) | Modified | 1.3.0 |
| [Wallet Technical Standard](../wallet-technical-standard.md) | Modified | 1.3.0 |
| [Cryptarchia Protocol](../cryptarchia-protocol.md) | Modified | 1.3.2, test vectors only |
| [Message Encapsulation](../message-encapsulation.md) | Modified | 1.3.0 (#526) |
| [Gas Cost Determination](../analysis-gas-cost-determination.md) | Modified | 1.8.2, wording only |
