# BEDROCK-GENESIS-BLOCK

| Field | Value |
| --- | --- |
| Name | Bedrock Genesis Block |
| Slug | 90 |
| Status | raw |
| Category | Standards Track |
| Editor | David Rusu <davidrusu@logos.co> |
| Contributors | Hong-Sheng Zhou, Thomas Lavaur <thomaslavaur@logos.co>, Marcin Pawlowski <marcin@logos.co>, Mehmet Gonen <mehmet@logos.co>, Álvaro Castro-Castilla <alvaro@logos.co>, Daniel Sanchez Quiros <danielsq@logos.co>, Filip Dimitrijevic <filip@logos.co> |

<!-- timeline:start -->

## Timeline

- **2026-05-27** — [`b7602ed`](https://github.com/logos-co/logos-lips/blob/b7602ed8a225d41ca0bfaaa432524dc84d2ded7e/docs/blockchain/raw/bedrock-genesis-block.md) — chore: move blockchain specs from notion to github
- **2026-05-18** — [`58b5698`](https://github.com/logos-co/logos-lips/blob/58b56988429f4d69a9e10a9fc118725e229e37c5/docs/blockchain/raw/bedrock-genesis-block.md) — chore(blockchain): migrate contributor emails to @logos.co (#338)
- **2026-01-19** — [`f24e567`](https://github.com/logos-co/logos-lips/blob/f24e567d0b1e10c178bfa0c133495fe83b969b76/docs/blockchain/raw/bedrock-genesis-block.md) — Chore/updates mdbook (#262)
- **2026-01-16** — [`89f2ea8`](https://github.com/logos-co/logos-lips/blob/89f2ea89fc1d69ab238b63c7e6fb9e4203fd8529/docs/blockchain/raw/bedrock-genesis-block.md) — Chore/mdbook updates (#258)

<!-- timeline:end -->

# Revisions History

| **Version** | **Changes** | **Date** |
| --- | --- | --- |
| 1.0.0 | Initial revision. | 2026-02-12 |
| 1.1.0 | [[RFC] Make Ledger Transaction an Operation](mantle-transaction-encoding/appendices/rfc-make-ledger-transaction-an-operation.md) Renamed Nomos to Logos Blockchain Remove notions of DA Minor fix in gas price | 2026-03-27 |
| 1.1.1 | [[RFC] Simplify Mantle Transaction and Refactor Ledger Operations](mantle-transaction-encoding/appendices/rfc-simplify-mantle-transaction-and-refactor-ledger-operations.md) | 2026-05-06 |
| 1.1.2 | Encode `genesis_time` as a u32 unix timestamp instead of an ISO 8601 datetime. Encode the `chain_id` length prefix as a u8 instead of a u64. | 2026-07-06 |
| 1.1.3 | Replaced the `block_root` header field with `body_root`, taken over an empty uncle header list and the initial transaction, due to updated [Block Construction, Validation and Execution](bedrock-v1.1-block-construction.md). | 2026-08-06 |
| 1.1.4 | Stated which validations apply when the Genesis Mantle Transaction is processed: the ordinary Mantle rules apply to every Operation, minus a closed list of exemptions that the absence of any state before Genesis makes impossible to satisfy. | 2026-08-25 |
| 1.1.5 | Renamed locked notes into service notes: the Blend declarations of the Genesis Mantle Transaction name a `service_note_id` | 2026-08-27 |
| 1.2.0 | Seed the pow reward pool at genesis from the initial token distribution | 2026-09-08 |
| 1.2.1 | Align the initial service declarations with the Service Declaration Protocol: the `BN` service type, the full `DeclarationMessage` shape, and multiaddr locators | 2026-10-01 |
| 1.3.0 | Removed the `bedrock_version` header field and moved `slot` first, and set the `fork_digest` of the Genesis Mantle Transaction to zero, parsing it under era 0 ([Bedrock Eras](bedrock-eras.md)); the inscription, renamed Genesis Parameters with field names that drop the genesis prefix, also carries the pow reward pool seed and the consensus-excluded keys; the Genesis block is counted neither as an occupied slot nor as a block of epoch 0. | 2026-11-05 |
| 1.4.0 | Support the private ledger of Mantle: the initial notes are created, with nonces derived from its `op_id`, from the distribution published in an inscription to the null channel, which replaces the Transfer Operation, and the declarations consume no note, their amounts counting in the maximum supply. Genesis initializes the block reward stocks and records the commitment roots of the note sets | 2026-11-06 |
| 1.4.1 | Links to Mantle point to `bedrock-mantle.md`, links to `SDP_DECLARE` to `bedrock-service-declaration-protocol.md`, links to Block Construction to `bedrock-block-construction.md`, links to the Cryptarchia Protocol to `cryptarchia-protocol.md` and links to Mantle Transaction Encoding to `bedrock-mantle-encoding.md` | 2026-11-25 |
| 1.5.0 | The public key of each initial note is also its staking key, and each initial declaration names the staking key `note_stake_pk` of its service note. The genesis channel, a channel whose only accredited key is the null key, exists before Genesis with the note set of index `2`, a third empty note set of the Ledger, and the inscription of the Genesis Parameters extends it from its `tip_hash`, `ZERO`. The Genesis inscriptions are exempt from the rejection of the genesis channel by every channel Operation. The null proof of leadership is 128 zero bytes. The distribution inscription names the `op_id` of the inscription of the Genesis Parameters as its parent | 2026-11-25 |
| 1.5.1 | Renamed the token LGO to LOGOS | 2026-12-02 |
| 1.5.2 | The `epoch_nonce` of the Genesis Parameters is also the nonce of the Genesis block, from which the first block after Genesis derives its nonce | 2026-12-01 |
| 1.5.3 | Genesis initializes the state of the Permanent Storage market: the initial price, a usage EMA of `0` and a usage of `0` for epoch 0 | 2026-12-01 |
| 1.6.0 | The Genesis block header carries a `schedule_fingerprint` of two zero bytes ([Bedrock Eras](bedrock-eras.md#schedule-fingerprint)). | 2026-12-15 |
| 1.6.1 | The initial notes are created under `spend_pk` and the Genesis declarations name `note_spend_pk`, as in Mantle 2.1.2. Genesis does not change | 2026-12-16 |
| 1.6.2 | Renamed the `uncle_headers` list that `body_root` covers to `uncles`, due to updated [Block Construction, Validation and Execution](bedrock-block-construction.md). | 2026-12-24 |
| 1.6.3 | Removed the reading of finality as a block depth, and stated the snapshot from which Blend takes its provider set. | 2026-12-24 |

# Introduction

The Genesis Block defines the starting state for the Bedrock chain, including the initial bedrock service providers, LOGOS token distribution and protocol parameters. Its design draws from best practices in the Ouroboros family of protocols (notably Praos and Genesis), as well as privacy and resilience advances from Cryptarchia and related research. The Genesis Block is the **root of trust** for all subsequent protocol operations and must be constructed in a way that is deterministic, verifiable, and robust against long-range or bootstrap attacks.

# Overview

The Genesis Block establishes the initializing values for the various protocols and services. This includes the initial token distribution, initial nodes participating in Blend Network and the result of running the epoch nonce ceremony.

The block body is a single Mantle Transaction (see [Mantle](bedrock-mantle.md)). The bedrock services are initialized through `SDP_DECLARE` Operations embedded in the Mantle Transaction’s Operations list and protocol initializing constants are encoded through a `CHANNEL_INSCRIBE` Operation also embedded in the Operations list, followed by a second `CHANNEL_INSCRIBE` Operation publishing the initial distribution, from which the notes of the initial token holders are created.

Not all protocol constants are encoded in the Genesis block. The principle we use to decide whether a value should be in the Genesis block or not is whether it is a value that is derived from blockchain activity or whether it is updated through an era change ([Bedrock Eras](bedrock-eras.md)). For example, the epoch nonce is updated through normal blockchain Operations and therefore it should be specified in the Genesis block. Gas constants are only changed through an era change and therefore they are not encoded in the Genesis block.

# Genesis Block Data Structure

The Genesis Block is composed of the Genesis Block Header and the Genesis Mantle Transaction (there is a single transaction in the genesis block). The Mantle Transaction contains all information necessary for initializing Bedrock Services and Cryptarchia state, as well as distributing the initial tokens to stakeholders.

## Initial Token Distribution

Initial tokens will be distributed through one note for each initial stakeholder, created from the distribution published in an inscription sent to the genesis channel right after the inscription of the [Genesis Parameters](#genesis-parameters). The public key of each note is also its staking key. The initial stake allocation is public: everyone can recompute the commitments of the notes and audit the initial supply. Those wishing to hide their initial stake may opt to subdivide their note into a few different notes of equal value.

The distribution inscription is the number of notes as one byte, followed by the value (`UINT64`) and the public key (`ZkPublicKey`) of each note, in order, encoded as in [Mantle Transaction Encoding](bedrock-mantle-encoding.md#common-structures).

The note at index `i` takes the nonce `derive_note_nonce(op_id, i, value, spend_pk)`, as every note the ledger creates ([Note Commitment and Nullifier](bedrock-mantle.md#note-commitment-and-nullifier)), `op_id` being the `op_id` of the distribution inscription. That inscription names the inscription of the Genesis Parameters as its parent, so no other Operation shares its `op_id`, and no two initial notes share a nonce.

In order to participate in the Cryptarchia lottery, stakeholders must generate their note keys in accordance with the Proof of Leadership protocol specified at [Protocol](cryptarchia-proof-of-leadership.md#protocol).

The initial state of the Ledger will be derived when the distribution inscription is executed, that is, the commitment of each initial note will be appended to the commitment MMR of the ledger note set ([Mantle Ledger Initialization](#mantle-ledger-initialization)). `EMPTY_MMR_ROOT` is `mmr_root([])`, the root of the empty [commitment MMR](bedrock-mantle.md#commitment-merkle-mountain-range), and `derive_note_commitment` gives the commitment of a note ([Note Commitment and Nullifier](bedrock-mantle.md#note-commitment-and-nullifier)).

**Example**

```python
STAKE_DISTRIBUTION = [
    (1000, STAKE_HOLDER_0_PK),  # (value, public key) of each note
    (2000, STAKE_HOLDER_1_PK),
    (1500, STAKE_HOLDER_2_PK),
    # ...
]

distribution = len(STAKE_DISTRIBUTION).to_bytes(1, "little")
for (value, spend_pk) in STAKE_DISTRIBUTION:
    distribution += value.to_bytes(8, "little") + spend_pk.to_bytes(32, "little")

DISTRIBUTION_INSCRIPTION = Inscribe(
    channel=bytes(32),
    inscription=distribution,
    parent=derive_op_id(GENESIS_INSCRIPTION),
    signer=Ed25519PublicKey_ZERO,
    mini_blocks=[],
)

distribution_op_id = derive_op_id(DISTRIBUTION_INSCRIPTION)
STAKE_DISTRIBUTION_NOTES = [
    Note(value=value,
         nonce=derive_note_nonce(distribution_op_id, i, value, spend_pk),
         spend_pk=spend_pk,
         stake_pk=spend_pk)
    for i, (value, spend_pk) in enumerate(STAKE_DISTRIBUTION)
]
```

## Initial Proof of Work Reward Pool

The pow reward pool is seeded once, at genesis, with the `pow_reward_pool` of the [Genesis Parameters](#genesis-parameters).

This allocation is drawn from the initial token distribution, not created in addition to it: the tokens exist from genesis, and the seed determines how many of them are held in the pool rather than distributed to stakeholders directly.

The pool holds a balance rather than notes, so unlike the stakeholder allocations above it does not appear in the published distribution. It is consensus state maintained as specified in [Reward Pool](proof-of-work.md#reward-pool), and after genesis it changes through the fee share each block credits and through claims.

The pool is established during [Mantle Ledger Initialization](#mantle-ledger-initialization).

## Initial Service Declarations

Blend Network MUST initialize its set of providers. This is done through a set of `SDP_DECLARE` Operations in the Genesis Mantle Transaction.

Blend enforces a minimal network size for the service to be active. Thus, in order to have an active Blend service at Genesis, we MUST have at least as many declarations in the Genesis block to meet Blend service’s minimal network size [Minimal Network Size](blend-protocol.md#minimal-network-size).

Each declaration names in `note_spend_pk` and `note_stake_pk` the keys its service note is created under, as any [`SDP_DECLARE`](bedrock-service-declaration-protocol.md#sdp_declare) does.

**Example**

```python
BLEND_DECLARATIONS = [
    Op(opcode=SDP_DECLARE, payload=encode(DeclarationMessage(
        service_type=ServiceType.BN,
        locators=["/ip4/1.1.1.1/tcp/3000"],
        provider_id=PROVIDER_ID_0,
        zk_id=ZK_ID_0,
        note_spend_pk=NOTE_SPEND_PK_0,
        note_stake_pk=NOTE_STAKE_PK_0,
        inputs=[],
        commitment_root=EMPTY_MMR_ROOT,
        amount=1000,
    ))),
    # ... 32 total declarations
]

SERVICE_DECLARATIONS = BLEND_DECLARATIONS
```

## Genesis Parameters

The Genesis block sets the following parameters:

- `start_time`: u32 unix timestamp (seconds since the Unix epoch).
  A unix timestamp is conventionally an `i64`; `start_time` is restricted to the `u32` range (0 to 2^32 - 1), which covers all plausible genesis dates (through February 2106).
  Cryptarchia uses slots as a measure of time offset from some start time. This timestamp must be agreed upon by all nodes in order to have a common clock.

- `chain_id`: UTF-8 string, encoded with a u8 length prefix (at most 255 bytes).
  It is useful to differentiate testnets from mainnet. To avoid confusion, we place the chain ID in the Genesis block to guarantee that the networks are disjoint.

- `epoch_nonce`: a `FieldElement`, 32 bytes little-endian and less than $`p`$, hex encoded.
  The initial source of randomness for the Cryptarchia lottery. The process for selecting this value is described in detail at [Epoch Nonce Ceremony](#epoch-nonce-ceremony).

- `pow_reward_pool`: u64, little-endian.
  The initial balance of the pow reward pool, five thousandths of the maximum supply $`S_{cap}`$ ([Initial Proof of Work Reward Pool](#initial-proof-of-work-reward-pool)).

- `consensus_excluded_keys`: a u32 little-endian count, then that many distinct `ZkPublicKey`s ([Mantle Transaction Encoding](bedrock-mantle-encoding.md)) in increasing numeric order.
  A node must not prove leadership with a note of one of these keys ([Proof of Leadership](cryptarchia-proof-of-leadership.md)).

These parameters are encoded in the Genesis block as an inscription sent to the genesis channel, signed by the null key. The genesis channel is the channel whose `ChannelId` is 32 zero bytes and the null key is the Ed25519 public key made of 32 zero bytes, written `Ed25519PublicKey_ZERO` in the examples below. No one holds the secret key behind it, so the genesis channel receives the Genesis inscriptions and no other inscription ever after.

**Example**

```python
CHAIN_ID = "logos-blockchain-mainnet"
START_TIME = 1767640835  # 2026-01-05T19:20:35Z
EPOCH_NONCE = "abcdef1234567890abcdef1234567890abcdef1234567890abcdef1234567800"
POW_REWARD_POOL = 300_000_000_000
CONSENSUS_EXCLUDED_KEYS = []  # ZkPublicKey values

chain_id_enc = CHAIN_ID.encode("utf-8")
chain_id_len = len(chain_id_enc).to_bytes(1, "little")
start_time = START_TIME.to_bytes(4, "little")
epoch_nonce = bytes.fromhex(EPOCH_NONCE)
pow_reward_pool = POW_REWARD_POOL.to_bytes(8, "little")
consensus_excluded_keys = len(CONSENSUS_EXCLUDED_KEYS).to_bytes(4, "little") + b"".join(
    key.to_bytes(32, "little") for key in sorted(CONSENSUS_EXCLUDED_KEYS)
)

inscription = (chain_id_len + chain_id_enc + start_time + epoch_nonce
               + pow_reward_pool + consensus_excluded_keys)

# >>> inscription.hex()
# '186c6f676f732d626c6f636b636861696e2d6d61696e6e6574030f5c69abcdef1234567890abcdef1234567890abcdef1234567890abcdef123456780000b864d94500000000000000'

GENESIS_INSCRIPTION = Inscribe(
    channel=bytes(32),
    inscription=inscription,
    parent=bytes(32),
    signer=Ed25519PublicKey_ZERO,
    mini_blocks=[],
)
```

### Epoch Nonce Ceremony

The initial epoch nonce value governs the Cryptarchia lottery randomness for the first epoch. It must be revealed AFTER the initial stake distribution has been frozen. This is done to prevent any stakeholders from gaining an unfair advantage from prior knowledge of the lottery randomness.

The protocol for generating the initial randomness nonce can be found below.

1. **Schedule Epoch Nonce Ceremony Event:**
  We must fix well in advance when this epoch nonce ceremony will take place, let `t` denote the time of the Epoch Nonce Ceremony, broadcast `t` widely.

  The Genesis Mantle Transaction, all but `epoch_nonce`, must be finalized before `t` to ensure a fair Cryptarchia slot lottery: the tickets of the first epoch take the commitments of the initial notes and service notes, whose nonces derive from the Operations of that transaction, the `chain_id` and `start_time` of the inscription of the Genesis Parameters included.

2. **Randomness Collection:**
  We collect the entropy from multiple randomness sources:

| Entropy Source | Details |
| --- | --- |
| Bitcoin block hash immediately after time `t`, denoted as $`r_1`$. | Block hash can be found on [`blockchain.com`](http://blockchain.com) ’s bitcoin block explorer, e.g. [https://www.blockchain.com/explorer/blocks/btc/905030](https://www.blockchain.com/explorer/blocks/btc/905030) |
| Ethereum block hash immediately after time `t`, denoted as $`r_2`$. | Block hash can be found in the `more details` section of when viewing a block on etherscan, e.g. [https://etherscan.io/block/22894116](https://etherscan.io/block/22894116) |
| DRAND beacon value for the round immediately after `t`, denoted as $`r_3`$. | Use the `default` beacon, and find the round number corresponding to `t`. [https://api.drand.sh/v2/beacons/default/rounds/1234](https://api.drand.sh/v2/beacons/default/rounds/1234) |

3. **Randomness Derivation:**
  Once all above entropy contributions, i.e., $`r_1,r_2,r_3`$ are collected, then we can compute the initial epoch randomness $`\eta_{\text{GENESIS}}`$ as:

$$
\eta_\text{GENESIS}={H}(r_1,r_2,r_3)
$$

  where $`H`$ is a collision-resistant zkhash function.

## Genesis Mantle Transaction

The inscription of the Genesis Parameters, the distribution inscription and the service declarations are components of the Genesis Mantle Transaction. This is the single transaction that forms the body of the Genesis block.

```python
GENESIS_MANTLE_TX = MantleTx(
    fork_digest=bytes(32),
    ops=[GENESIS_INSCRIPTION, DISTRIBUTION_INSCRIPTION] + SERVICE_DECLARATIONS,
)
```

## Block Header Fields

The Genesis Block header fields are set to the following values:

- `slot`: 0 (the Genesis slot).
- `schedule_fingerprint`: two zero bytes (see [Schedule Fingerprint](bedrock-eras.md#schedule-fingerprint)).
- `parent_block`: 0 (as this is the first block).
- `body_root`: the body commitment over an empty `uncles` list (as the Genesis Block references no uncle, it encodes as a zero element count) and the Merkle root over the (single) initial transaction.
- `proof_of_leadership`: Stubbed leadership proof.
  - `reward_commitment` and `reward_value`: 0 (as there is no leader block reward for the initial block).
  - `entropy_contribution`: 0 (no entropy is provided through the initial PoL).
  - `proof`: the null `Groth16Proof`, 128 zero bytes, which encode no point and are never decompressed.

**Example**

```python
GENESIS_HEADER = Header(
    slot=0,
    schedule_fingerprint=bytes(2),
    parent_block=0,
    body_root=body_root([], [GENESIS_MANTLE_TX]),
    proof_of_leadership=ProofOfLeadership(
        reward_commitment=bytes(32),
        reward_value=0,
        entropy_contribution=bytes(32),
        proof=bytes(128),
    )
)
```

```python
# the initial distribution: (value, public key) of each note
STAKE_DISTRIBUTION = [
    (1000, STAKE_HOLDER_0_PK),
    (2000, STAKE_HOLDER_1_PK),
    (1500, STAKE_HOLDER_2_PK),
    # ...
]

# set the Genesis Parameters
CHAIN_ID = "logos-blockchain-mainnet"
START_TIME = 1767640835  # 2026-01-05T19:20:35Z
EPOCH_NONCE = "abcdef1234567890abcdef1234567890abcdef1234567890abcdef1234567800"
POW_REWARD_POOL = 300_000_000_000
CONSENSUS_EXCLUDED_KEYS = []  # ZkPublicKey values

chain_id_enc = CHAIN_ID.encode("utf-8")
inscription = (
    len(chain_id_enc).to_bytes(1, "little")
    + chain_id_enc
    + START_TIME.to_bytes(4, "little")
    + bytes.fromhex(EPOCH_NONCE)
    + POW_REWARD_POOL.to_bytes(8, "little")
    + len(CONSENSUS_EXCLUDED_KEYS).to_bytes(4, "little")
    + b"".join(key.to_bytes(32, "little") for key in sorted(CONSENSUS_EXCLUDED_KEYS))
)

GENESIS_INSCRIPTION = Inscribe(
    channel=bytes(32),
    inscription=inscription,
    parent=bytes(32),
    signer=Ed25519PublicKey_ZERO,
    mini_blocks=[],
)

# publish the initial distribution, from which the initial notes are created
distribution = len(STAKE_DISTRIBUTION).to_bytes(1, "little")
for (value, spend_pk) in STAKE_DISTRIBUTION:
    distribution += value.to_bytes(8, "little") + spend_pk.to_bytes(32, "little")

DISTRIBUTION_INSCRIPTION = Inscribe(
    channel=bytes(32),
    inscription=distribution,
    parent=derive_op_id(GENESIS_INSCRIPTION),
    signer=Ed25519PublicKey_ZERO,
    mini_blocks=[],
)

# service declarations
BLEND_DECLARATIONS = [
    Op(opcode=SDP_DECLARE, payload=encode(DeclarationMessage(
        service_type=ServiceType.BN,
        locators=["/ip4/1.1.1.1/tcp/3000"],
        provider_id=PROVIDER_ID_0,
        zk_id=ZK_ID_0,
        note_spend_pk=NOTE_SPEND_PK_0,
        note_stake_pk=NOTE_STAKE_PK_0,
        inputs=[],
        commitment_root=EMPTY_MMR_ROOT,
        amount=1000,
    ))),
    # ... more declarations
]
SERVICE_DECLARATIONS = BLEND_DECLARATIONS

# build the genesis Mantle Transaction
GENESIS_MANTLE_TX = MantleTx(
    fork_digest=bytes(32),
    ops=[GENESIS_INSCRIPTION, DISTRIBUTION_INSCRIPTION] + SERVICE_DECLARATIONS,
)

GENESIS_HEADER = Header(
    slot=0,
    schedule_fingerprint=bytes(2),
    parent_block=bytes(32),
    body_root=body_root([], [GENESIS_MANTLE_TX]),
    proof_of_leadership=ProofOfLeadership(
        reward_commitment=bytes(32),
        reward_value=0,
        entropy_contribution=bytes(32),
        proof=bytes(128),
    )
)

GENESIS_BLOCK = (GENESIS_HEADER, [], [GENESIS_MANTLE_TX])
```

# Sample Genesis Block

# Initializing Bedrock

Bedrock is initialized by validating and executing the Genesis Mantle Transaction under the ordinary Mantle rules, [Validation](bedrock-mantle.md#validation) and [Execution](bedrock-mantle.md#execution), with the exemptions listed in [Genesis Validation Exemptions](#genesis-validation-exemptions) and no others. Its Operations are validated and executed one after the other in the order they appear, each against the state the preceding ones left.

The Genesis block is not a block proposal and is not validated as one: none of the checks of [Block Proposal Validation](bedrock-block-construction.md#block-proposal-validation) apply, and no validation or execution is done for the Genesis block header, in particular processing of `proof_of_leadership` is skipped.

Validating the Genesis Mantle Transaction is not what makes the Genesis block trustworthy. The block is agreed upon out of band, every node starts from the same one, and a node that rejected it would have no chain to join. The checks are kept for two reasons: a malformed or inconsistent Genesis block is then reported when a node is set up rather than surfacing later as unexplained runtime behaviour, and Genesis stays on the ordinary Operation processing path instead of needing an unvalidated path of its own. This is why the exemptions below are a closed list rather than a general licence to skip validation.

The Genesis Mantle Transaction holds, in this order, the `CHANNEL_INSCRIBE` Operation carrying the Genesis Parameters, the `CHANNEL_INSCRIBE` Operation publishing the initial distribution, and one `SDP_DECLARE` Operation per initial service provider. A Genesis Mantle Transaction whose Operations do not follow that shape, or that holds an Operation of any other opcode, is invalid.

## Genesis Validation Exemptions

The checks below, and only these, are skipped when the Genesis Mantle Transaction is processed. Each one is skipped because the Genesis block, coming before any note exists and signed by keys that are either fixed out of band or held by no one, cannot satisfy it.

1. **Every proof and signature.** No Operation proof is verified at Genesis: neither the `Ed25519Signature` of the inscriptions, nor the `provider_sig` and the `zk_proof` of the `SDP_DECLARE` Operations. The inscriptions are signed by the null key whose secret key nobody holds, and the keys a declaration would prove are already fixed by the out of band agreement on the Genesis block, so verifying them would establish nothing a node does not already have to trust. The `op_proofs` list still holds one entry per Operation, of the type that Operation requires, and those entries are placeholders.

2. **The transaction balance covering the mandatory fees.** The Genesis Mantle Transaction consumes no note, so it has no excess to pay any fee from. Step 3 of [Validation](bedrock-mantle.md#validation) is skipped, no mandatory fee is charged and no `tx_priority_tip` is derived. The Genesis Mantle Transaction is accounted as costing no gas.

3. **The inputs of the `SDP_DECLARE` Operations.** The Genesis `SDP_DECLARE` Operations must have no inputs, so the requirement that inputs be non-empty ([Input Notes Spendability Validation](bedrock-mantle.md#input-notes-spendability-validation)) does not apply and there is no spendability to check. They are the only Operations of the chain allowed to consume nothing. No proof being verified at Genesis, a nullifier given there could not be tied to a note: only the holder of a note can compute its nullifier, so a declaration naming an arbitrary one would create a service note on top of a distributed note that stays spendable, and a nullifier of `0` would be the one of the sentinel leaf of the [Nullifier Indexed Merkle Tree](bedrock-mantle.md#nullifier-indexed-merkle-tree).

4. **The rejection of the genesis channel.** The two `CHANNEL_INSCRIBE` Operations of Genesis are addressed to the genesis channel, which every channel Operation rejects ([Mantle Channels](bedrock-mantle-channels.md#message-ordering)). The genesis channel exists for these inscriptions only, so the check that the channel of an inscription is not the genesis channel does not apply to them.

5. **The fork digest.** Every fork digest hashes the Genesis block ([Fork Digest](bedrock-eras.md#fork-digest)), so the Genesis Mantle Transaction cannot carry one. Its `fork_digest` is 32 zero bytes. It is parsed under era 0, and step 4 of [Validation](bedrock-mantle.md#validation) is skipped.

Everything else is validated as it would be in any other block, against the state the Operations preceding it left, the transaction level check that there is one `op_proofs` entry per Operation included.

The Genesis block is not an occupied slot in [Total Stake Inference](cryptarchia-total-stake-inference.md), and not one of the blocks of epoch 0 in [Blend Difficulty](proof-of-work.md#blend-difficulty). No leader won a lottery for it.

## Mantle Ledger Initialization

Before Genesis, the Ledger holds three [note sets](bedrock-mantle.md#ledger), the ledger note set, the SDP note set and the note set of the genesis channel, of index `2`. Each is empty: its commitment MMR is empty and its root is the only commitment root of a recent block, and its [Nullifier Indexed Merkle Tree](bedrock-mantle.md#nullifier-indexed-merkle-tree) has a single leaf, the sentinel `NullifierLeaf(0, 0)`. The list of pending withdrawals is empty. The state also holds the [genesis channel](bedrock-mantle-channels.md#message-ordering), a channel whose only accredited key is the null key, whose `tip_hash` is `ZERO` and whose note set is the note set of index `2`, and no other channel.

When the distribution inscription is executed, the commitment of each initial note, `derive_note_commitment(Note(value, derive_note_nonce(op_id, i, value, spend_pk), spend_pk, spend_pk))` for the value and public key published at index `i`, as both the public key and the staking key of the note, and the `op_id` of that inscription, is appended in order to the commitment MMR of the ledger note set, as `execute_adding` does ([Creating Output Notes Execution](bedrock-mantle.md#creating-output-notes-execution)). This step creates the initial notes, which no Operation could create without consuming notes.

The pow reward pool is initialized at the same time:

1. `pow_reward_pool` is set to the `pow_reward_pool` of the [Genesis Parameters](#genesis-parameters).
2. `epoch_pow_reward` is derived from it by the computation given in [Reward Pool](proof-of-work.md#reward-pool), so that claiming is productive from the first epoch.
3. `difficulty_blend` is set to `BLEND_DIFFICULTY_BASE` for **epochs 0 and 1**, as given in [Blend Difficulty](proof-of-work.md#blend-difficulty): the value for an epoch is fixed at the preceding epoch's nonce snapshot from the load of the epoch before that, and no complete input epoch exists before epoch 2. The schedule begins with epoch 2's value, computed during epoch 1 from epoch 0's load.
4. `difficulty_reward` is set to the genesis value given in [Reward Difficulty](proof-of-work.md#reward-difficulty), and `pow_nullifiers` is empty.

The block reward stocks are initialized with them: `rewards_reserve` is set to its initial balance $`B_0`$, `rewards_pool`, `blend_rewards_closed` and `blend_rewards_pending` to `0`, and `pooled_fees_window` to $`120`$ zeros, as defined in [Block Rewards](block-rewards.md#deterministic-implementation). The values of the published distribution, the amounts of the `SDP_DECLARE` Operations, the pow reward pool and the rewards reserve must sum to the maximum supply $`S_{cap}`$, and a node for which they do not must reject the Genesis block.

The state of the Permanent Storage market is initialized from its constants: the price per Logos Blockchain Storage Gas is set to $`P_{\text{storage}}(0)`$, the usage EMA to $`T_{\text{RA}}(-1) = 0`$ and the usage of epoch 0 to `0`, as defined in [Storage Markets](storage-markets.md#state-variables).

Once the Genesis Mantle Transaction is executed, every note set whose commitment MMR it changed records its commitment MMR root, as at the end of any block ([Block Execution](bedrock-block-construction.md#block-execution)), so that the transactions of the next blocks can spend the notes created at Genesis.

## Cryptarchia Initialization

The Mantle Transaction contains an inscription sent to the genesis channel containing the [Genesis Parameters](#genesis-parameters). Its `parent` is `ZERO`, the `tip_hash` of the genesis channel ([Mantle Ledger Initialization](#mantle-ledger-initialization)), and it is validated as an ordinary `CHANNEL_INSCRIBE` Operation minus its signature and the rejection of the genesis channel.

Two conditions are specific to Genesis. The inscription must be addressed to the genesis channel and signed by the null key, an inscription anywhere else not being a set of Genesis Parameters. It must also decode to exactly the five parameters, encoded as [Genesis Parameters](#genesis-parameters) specifies and with no trailing bytes. A node that cannot decode them has no clock, no chain identifier and no lottery randomness, and must reject the Genesis block.

The distribution inscription that follows is validated as an ordinary `CHANNEL_INSCRIBE` Operation minus its signature and the rejection of the genesis channel, its `parent` being the `op_id` of the inscription of the Genesis Parameters, the `tip_hash` that inscription leaves to the genesis channel. It must decode, as [Initial Token Distribution](#initial-token-distribution) specifies and with no trailing bytes, to one value and public key per initial note, and a node that cannot decode it must reject the Genesis block.

The Cryptarchia slot clock is initialized to the `start_time` of the [Genesis Parameters](#genesis-parameters), the [latest immutable block](cryptarchia-protocol.md#latest-immutable-block) (`LIB`) is set to the Genesis block and the epoch state is then initialized:

### Initial Epoch State

Cryptarchia progresses in epochs where the variables governing the lottery are fixed for the duration of an epoch and the activity during that epoch is used to derive the values of those variables for the next epoch. These variables taken together are called the Epoch State. (see [Epoch State](cryptarchia-protocol.md#epoch-state)).

To initialize the Epoch State, we derive the epoch variables from the genesis block.

1. $`\eta`$ : the epoch nonce is taken directly from the `epoch_nonce` of the [Genesis Parameters](#genesis-parameters). The same value is the nonce of the Genesis block, from which the first block after Genesis derives its own nonce, as [Epoch Nonce](cryptarchia-protocol.md#epoch-nonce) specifies.
2. `eligible_aged`: Eligible leader commitment is set to the eligible root after the execution of the Genesis Mantle Transaction. The derivation of this root is specified in [Eligible Sets](cryptarchia-proof-of-leadership.md#eligible-sets).
3. $`D`$: The initial estimate of total stake is the total of the tokens distributed at genesis, the amounts of the `SDP_DECLARE` Operations included, leaving out the notes of the keys in [`consensus_excluded_keys`](#genesis-parameters).

## Bedrock Services Initialization

Blend network is initialized through normal Mantle Transaction execution. The `SDP_DECLARE` Operations in the Genesis Mantle Transaction will create the initial set of providers in each service.

Beyond their proofs and their inputs, the declarations carry no exemption: each is validated as [SDP_DECLARE](bedrock-service-declaration-protocol.md#sdp_declare) requires, against the state the Operations preceding it left, and executed with `created` set to epoch 0, the epoch the Genesis block belongs to. The minimum stake the declared amount is measured against is that of the era of the Genesis slot ([Era Parameters](bedrock-eras.md#era-parameters)), the Genesis block encoding no service parameter. The `commitment_root` of a Genesis declaration is `EMPTY_MMR_ROOT`; since no proof is verified at Genesis, nothing reads it.

The number of declarations is a property of the Genesis block rather than of any single Operation, and is the one [Initial Service Declarations](#initial-service-declarations) requires.

During normal operations, Blend services use the provider set of the snapshot taken two epochs earlier ([Snapshots](bedrock-service-declaration-protocol.md#snapshots)). Epochs 0 and 1 use the snapshot at the Genesis block, so Blend uses the provider set of the Genesis block at once.

# References

- Ouroboros Praos: [https://eprint.iacr.org/2017/573.pdf](https://eprint.iacr.org/2017/573.pdf)
- Ouroboros Genesis: [https://eprint.iacr.org/2018/378.pdf](https://eprint.iacr.org/2018/378.pdf)
- Ouroboros Crypsinous: [https://eprint.iacr.org/2018/1132.pdf](https://eprint.iacr.org/2018/1132.pdf)
- Cardano Shelley Genesis File Format: [https://cardano-course.gitbook.io/cardano-course/handbook/protocol-parameters-and-configuration-files/shelley-genesis-file](https://cardano-course.gitbook.io/cardano-course/handbook/protocol-parameters-and-configuration-files/shelley-genesis-file)
- Cardano CIP-16 Key Serialisation: [https://cips.cardano.org/cip/CIP-16](https://cips.cardano.org/cip/CIP-16)
