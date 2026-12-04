# WALLET-TECHNICAL-STANDARD

| Field | Value |
| --- | --- |
| Name | Wallet Technical Standard |
| Slug | 154 |
| Status | raw |
| Category | Standards Track |
| Tags | wallet, key derivation, HD wallet, mnemonic, BIP-32, BIP-39, Poseidon2 |
| Editor | Giacomo Pasini <giacomo@logos.co> |
| Contributors | Thomas Lavaur <thomas@logos.co>, Mehmet Gonen <mehmet@logos.co>, Daniel Sanchez Quiros <daniel@logos.co>, Alvaro Castro-Castilla <alvaro@logos.co>, Filip Dimitrijevic <filip@logos.co> |

<!-- timeline:start -->

## Timeline

- **2026-05-27** — [`b7602ed`](https://github.com/logos-co/logos-lips/blob/b7602ed8a225d41ca0bfaaa432524dc84d2ded7e/docs/blockchain/raw/wallet-technical-standard.md) — chore: move blockchain specs from notion to github
- **2026-05-18** — [`58b5698`](https://github.com/logos-co/logos-lips/blob/58b56988429f4d69a9e10a9fc118725e229e37c5/docs/blockchain/raw/wallet-technical-standard.md) — chore(blockchain): migrate contributor emails to @logos.co (#338)
- **2026-02-13** — [`b7813dc`](https://github.com/logos-co/logos-lips/blob/b7813dce5a7413f7d7c430d9f2c2bbee367fbeef/docs/blockchain/raw/wallet-technical-standard.md) — feat: add Logos Blockchain Wallet Technical Standard specification (#292)

<!-- timeline:end -->

# Revision History

| **Version** | **Changes** | **Date** |
| --- | --- | --- |
| 1.0.0 | Initial revision. | 2026-02-05 |
| 1.0.1 | Updated project references to Logos Blockchain | 2026-04-17 |
| 1.1.0 | Fixed the master key generation personalization string to a valid 16-byte value; aligned the public key derivation with the [Mantle specification](bedrock-v1.1-mantle-specification.md#zero-knowledge-signature-scheme-zksignature) (`KDF` DST, compression mode, applied to the Logos key); specified the final Poseidon2 step as hash mode with the `WALLET_ZK_SK_V1` DST; clarified that extended public keys derive no children | 2026-09-03 |
| 1.2.0 | Added the note tracking a wallet keeps to spend its notes and to participate in the leadership lottery, over the note sets of depth 40, the root a wallet proves against, a fixed number of blocks below its tip, and the leader reward notes, which it keeps with their private nonce, recovery from the seed alone not finding them | 2026-10-07 |
| 1.2.1 | Links to Mantle point to `bedrock-mantle.md` and links to Block Construction to `bedrock-block-construction.md` | 2026-11-25 |
| 1.3.0 | $`k_{\text{logos}}`$ is the spending secret key of the notes of the wallet, which derives the nullifier key `nf_sk` and, from it, the public key. A tracked note carries its staking key and its nullifier hashes `nf_sk`. The Staking Keys section recommends `staking_sk = nf_sk` by default, which gives cold staking, and cold keys for a service declaration. Every channel has a note set | 2026-11-25 |
| 1.4.0 | The Leader Reward Notes section recommends deriving the `reward_randomness` of a leader reward note from the staking secret key and the slot, under the DST `REWARD_RANDOMNESS_V1`, and paying the reward to the public key of the note the leader leads with, or to a public key of the staker when that public key is `PK0`, as both the public key and the staking key of the reward note, so a wallet recovered from its seed finds its reward notes. The Transfer Output Nonces section recommends drawing the `nonce_randomness` of each ZkTransfer at random and giving each receiver only the nonce of its output. Every note a wallet receives can be spent | 2026-12-04 |

# Introduction

The main motivation behind this spec is avoiding being locked into a wallet software. By specifying the algorithms used to derive keys, we allow users to easily migrate from one implementation to the other.

# Overview

This document mostly follows pre-existing standards in Bitcoin and adapts it to Logos’ needs when necessary. This is also the choice of other Bitcoin-inspired projects like Cardano or Zcash. For this reason, this document will not go over the entire spec itself, and just highlight differences with existing standards.

## Mnemonic codes for key generation

Mnemonic codes are far easier to interact with as humans than raw binary or hex strings and are the standard for wallets. In this regard we can reuse [BIP-39](https://github.com/bitcoin/bips/blob/master/bip-0039.mediawiki) entirely, as it’s just operations on strings and bytes.

## Hierarchical Deterministic wallet

Hierarchical Deterministic (HD) wallets are nowadays the standard. Using a single source of entropy (usually obtained through the process above), it’s possible to generate many different addresses and share all or part of it.

The industry standard is [BIP32](https://github.com/bitcoin/bips/blob/master/bip-0032.mediawiki). However, we can’t use it as it is, as we use different keys and cryptographic components. In addition, some of the BIP32 features are only possible thanks to homomorphic properties of ECC, which we don’t have in the Logos Blockchain since we use hash-based sk/pk.

![Diagram](wallet-technical-standard/assets/216261aa-09df-808f-bbc0-f402be5e66f8.png)

BIP-32 specifies two kinds of child keys:

- Normal: you can derive a child public key from the parent public key
- Hardened: you need the parent private key to derive a child private and public key

Unfortunately, ‘normal’ children are possible thanks to specific properties of the keys used in Bitcoin that we don’t have in the Logos Blockchain (namely, homomorphism).

To maintain compatibility, we will still use the same structure but non-hardened children will not be available.

  **Extended Keys (from BIP32)**

  In what follows, we will define a function that derives a number of child keys from a parent key. In order to prevent these from depending solely on the key itself, we extend both private and public keys first with an extra 256 bits of entropy. This extension, called the chain code, is identical for corresponding private and public keys, and consists of 32 bytes.

  We represent an extended private key as $`(k, c)`$, with $`k`$ the normal private key, and $`c`$ the chain code. An extended public key is represented as $`(K, c)`$, with $`K`$ the public key derived from $`k`$ as described in [ZK-Compatible Secret Key Derivation in the Logos Blockchain](#zk-compatible-secret-key-derivation-in-the-logos-blockchain) and $`c`$ the chain code. Since only hardened children exist, an extended public key cannot derive any child key: it is an identifier and export format, not a derivation input.

  Each extended key has $`2^{31}`$ hardened children keys. Each of these child key has an index. The hardened child keys use indices from $`2^{31}`$ through $`2^{32} -1`$.

# Details

The main novelty with respect to the aforementioned protocols is one last additional step before obtaining a secret key that can be used in the Logos Blockchain network, described in [ZK-Compatible Secret Key Derivation in the Logos Blockchain](#zk-compatible-secret-key-derivation-in-the-logos-blockchain).

For the remaining procedures, we only highlight the differences instead of going over all the details again as they’re already covered extensively elsewhere.

## **Notation:**

- $`(k_{par}, c_{par})`$: the parent extended key, composed of the private key $`k_{par}`$ and the chain code $`c_{par}`$.
- $`ser_{32}(i)`$: serialize a 32-bit unsigned integer i as a 4-byte sequence, most significant byte first.
- $`Blake2b\_512(p, x)`$: refers to unkeyed BLAKE2b-512 in sequential mode, with an output digest length of 64 bytes, 16-byte personalization string *p*, and input *x.*
- $`PRF^{expand}(x, y): Blake2b\_512("Logos\_ExpandSeed", x || y)`$, a pseudo-random function.

## Child Key Derivation

$`CDKpriv((k_{par}, c_{par}), i) \rightarrow (k_i, c_i):`$

  - Check whether $`i \geq 2^{31}`$ (whether the child is a hardened key).
    - If so (hardened child): let $`I = PRF^{expand}(c_{par}, 0x00 ||k_{par} || ser_{32}(i))`$.
    - If not (normal child): failure.

  - Split $`I`$ into two 32-byte sequences, $`I_L, I_R`$.
  - The returned child key $`k_i`$ is $`I_L`$.
  - The returned chain code $`c_i`$ is $`I_R`$.

## Master Key Generation

- Generate a seed byte sequence $`S`$ of a chosen length (e.g. with BIP0039)
- Calculate $`I = Blake2b\_512("Logos\_MasterKGen", S)`$ (the personalization string is exactly 16 bytes, the maximum BLAKE2b allows)
- Split $`I`$ into two 32-byte sequences, $`I_L`$ and $`I_R`$.
- Use $`I_L`$ as master secret key, and $`I_R`$ as master chain code.

## ZK-Compatible Secret Key Derivation in the Logos Blockchain

Since we make extensive use of ZK proofs, we need our secret → public derivation to be efficient. For this purpose, we use a ZK-optimized hash function: Poseidon2.

However, Poseidon2 operates on field elements rather than raw bytes, so we cannot simply input $`k_i`$ as specified above. Instead, we must encode these bytes into field elements. Using the parameters described in [**Use in the Logos Blockchain:**](common-cryptographic-components.md), we need two field elements to encode 32 bytes (the size of $`k_i`$). This creates inefficiency because although a single field element provides adequate security, we must use twice as many, increasing computation costs to accommodate the entire key.

To reduce this additional cost inside the proof, we apply one final hash function that compresses these two field elements into a single one, which becomes the actual key used in the Logos Blockchain network:

Let $`k_L, k_R`$ be 16-byte sequences such that $`k_i = k_L || k_R`$ and $`n_L, n_R`$ be their values when interpreted as little-endian unsigned integers. Let $`e_L, e_R`$ be scalar field elements in BN254 such that $`e_L := n_L \in \mathbb F_r, e_R := n_R \in \mathbb F_r`$. The Logos key is obtained with Poseidon2 in hash mode, domain separated from every other use of Poseidon2 in the protocol:

```python
k_logos = zkhash(
    FiniteField(b"WALLET_ZK_SK_V1", byte_order="little", modulus=p),
    e_L,
    e_R,
)  # Poseidon2 hash mode, a single field element
```

$`k_{\text{logos}}`$ is the `ZkSecretKey` used on the network, the spending secret key `spending_sk` of the notes under its public key. The nullifier key and the public key are derived exactly as the [Mantle specification](bedrock-mantle.md#keys) prescribes, with Poseidon2 in compression mode and the `NF_KDF_V1` and `KDF` DSTs:

```python
nf_sk = zkhash(FiniteField(b"NF_KDF_V1", byte_order="little", modulus=p), k_logos)  # compression mode
public_key = zkhash(FiniteField(b"KDF", byte_order="little", modulus=p), nf_sk)   # compression mode
```

This wallet-side step is not part of any circuit, so the DST costs nothing in proving time while preventing $`k_{\text{logos}}`$ from colliding with any other Poseidon2 output computed over the same field elements. Only the `NF_KDF_V1` and `KDF` derivations are evaluated inside proofs, each hashing a single field element thanks to this compression.

  **Why not use Poseidon2 for the full derivation?** While Poseidon2 is optimized for ZK circuits, its long-term stability and parameterization are still evolving. General-purpose hash functions like Blake2b offer a more stable and audited base layer. By introducing Poseidon2 only at the last compression step we isolate ZK-dependencies from the rest of the key derivation path. This ensures the wallet hierarchy remains valid even if Poseidon2 parameters are updated.

## Note Tracking

The [Mantle Ledger](bedrock-mantle.md#ledger) only holds note commitments and nullifiers, in note sets: the ledger note set, the SDP note set and one note set per channel, each with its own commitment [Merkle Mountain Range](bedrock-mantle.md#commitment-merkle-mountain-range) (MMR) and [nullifier Indexed Merkle Tree](bedrock-mantle.md#nullifier-indexed-merkle-tree) (IMT). To spend its notes and to participate in the leadership lottery, a wallet keeps the data its proofs need for every note it owns, in the note set the note belongs to.

To spend a note with a [ZkTransfer](bedrock-mantle.md#zero-knowledge-transfer-proof-zktransfer), the wallet keeps:

- The note `(value, nonce, public_key, stake_public_key)`, its note set, and its `commitment = derive_note_commitment(note)`, derived as in [Note Commitment and Nullifier](bedrock-mantle.md#note-commitment-and-nullifier).
- The Merkle path of `commitment` to the root of the MMR peak holding it. With the other peaks of the MMR, which are public and served by any node, this path proves `commitment` in the MMR root. A ZkTransfer is proven against the commitment root of the note set at one of the last [`ROOT_WINDOW`](bedrock-mantle.md#ledger) blocks, so the wallet keeps the path up to date with the commitments appended to the MMR of the set. The root a proof names is public, and every block makes the root at its height specific to its fork, so a proof against the tip root is lost with that block. A wallet should prove against the root a fixed number of blocks below its tip, the same number for every wallet, for example 4, or the root of the latest immutable block if that is shallower, so that the root points at none of its notes and the proof survives a fork up to that depth. A note of a block younger than that one is not under this root, and the wallet should not spend it until it is, since a root younger than the fixed depth would reveal when the note was created. The cost is that a note waits, change included. A note created earlier in the same Mantle Transaction does not wait, since it reaches the proof through the commitment buffer on that same root: when an earlier Operation of the transaction adds commitments to the set, such as a proof of work claim followed by the Transfer spending its note, the proof is against that root extended with the commitment buffer of the set ([Validation](bedrock-mantle.md#validation)), and the wallet appends the buffered commitments with `append_commitment`, defined below, to copies of its peaks and of the paths of its notes in that set before proving, and keeps its own peaks and paths unchanged. A proof in a mini-block of an inscription is against that root extended with the buffer before the mini-block, whose commitments the sequencer provides.
- The `nullifier = derive_note_nullifier(commitment, nf_sk)`, where `nf_sk` is the nullifier key of the note. The note is spent once `nullifier` is in the nullifier set of its note set, whichever wallet instance spent it. No two notes share a commitment ([Note Commitment and Nullifier](bedrock-mantle.md#note-commitment-and-nullifier)), so every note the wallet receives can be spent.

To prove its leadership with a note ([Proof of Leadership](cryptarchia-proof-of-leadership.md#eligible-sets)), the wallet, or the node it stakes through, needs the nullifier key and the staking secret key of the note, and also keeps:

- The Merkle path of `commitment` to the commitment root of its note set at the epoch snapshot, fixed for the epoch, and the path of the leaf of the set in the eligible tree of the snapshot. For the [Proof of Quota](proof-of-quota.md), it also keeps the leaf of the nullifier IMT of its note set at the snapshot holding the greatest nullifier lower than `nullifier`, and its Merkle path, fixed for the epoch.
- The leaf of the [Nullifier Indexed Merkle Tree](bedrock-mantle.md#nullifier-indexed-merkle-tree) of its note set holding the greatest nullifier lower than `nullifier`, and its Merkle path to the latest root of that IMT, with the path of the leaf of the set in the latest eligible tree. This leaf and its path change whenever a nullifier is inserted in the set. A wallet should update them at every block, whether or not one of its notes wins: the data must be fresh at the winning slot, so requests made only when a note wins tell the serving node when the wallet wins.

Requesting these paths from a third party reveals which commitments and nullifiers the wallet owns. A wallet that follows every commitment appended to the MMR and every nullifier inserted in the IMT of the note sets it holds notes in computes its paths locally. Following only some note sets still reveals, to the node serving them, which sets the wallet holds notes in and since when; a wallet that follows every set reveals nothing. The roots of the other note sets, which the paths in the eligible tree need, are public. A service provider could also serve the paths through private information retrieval, without learning which ones the wallet requests, once the wallet knows the index to request. The first low leaf of a note is the predecessor of `nullifier` among all the nullifiers of its set, and its index depends on `nullifier`, so a wallet finds it locally only if it holds all the nullifiers of the set.

The wallet should keep its peaks, the paths of its notes and their low leaves as of every block that is not yet immutable. On a reorganization, it restores those of the fork block, then applies the new branch.

A peak of the MMR is a perfect Merkle tree, which never changes once built: appending a commitment only adds a peak of height 0, and merges the last two peaks while they have the same height. The path of `commitment` inside its peak therefore only grows, by one node each time its peak is merged, which happens at most [`NOTE_SET_DEPTH`](bedrock-mantle.md#ledger) times. The wallet keeps a copy of the peaks, with their heights given by the binary decomposition of the number of commitments, and updates the paths of its notes while appending the commitments of each block:

```python
class OwnedNote:
    note: Note
    commitment: NoteCommitment
    nullifier: NoteNullifier
    peak: int                   # index of the peak holding commitment
    path: list[zkhash]          # Merkle path of commitment to the root of its peak, from the leaf up
    selectors: list[bool]       # at each level, 1 when the path node is on the left, as in Mantle

def append_commitment(peaks: list[(zkhash, int)], notes: list[OwnedNote], commitment: NoteCommitment,
                      owned: OwnedNote | None = None):
    # peaks holds the (root, height) of every peak, from left to right
    # owned is the note of commitment, with an empty path, when the wallet owns it
    peaks.append((commitment, 0))
    if owned is not None:
        owned.peak = len(peaks) - 1
        notes.append(owned)
    while len(peaks) > 1 and peaks[-1][1] == peaks[-2][1]:
        (left, height), (right, _) = peaks[-2], peaks[-1]
        for note in notes:
            if note.peak == len(peaks) - 2:
                # commitment is in the left peak, its new complementary node is the right peak
                note.path.append(right)
                note.selectors.append(0)
            elif note.peak == len(peaks) - 1:
                # commitment is in the right peak, its new complementary node is the left peak
                note.path.append(left)
                note.selectors.append(1)
                note.peak -= 1
        peaks[-2:] = [(zkhash(left, right), height + 1)]
```

A note the wallet owns is passed as `owned` with an empty path, and joins `notes` right after `peaks.append((commitment, 0))`, before the merges of its own append. Only the notes whose peak is merged are updated, so following a block costs one hash per merge. The path of a note to the commitment root of its note set at the epoch snapshot is the path it holds at the snapshot, completed with the peaks of the snapshot.

Inserting a nullifier changes exactly two leaves of the [Nullifier Indexed Merkle Tree](bedrock-mantle.md#nullifier-indexed-merkle-tree): the appended leaf and the leaf of the greatest nullifier lower than the inserted one. Every insertion is public, so a wallet fetching the leaves and Merkle paths of these two positions, as they stand after each insertion, reveals nothing about the notes it owns when it fetches them at every block. From them, it updates the low leaf of each of its notes in that set and its path with at most `NOTE_SET_DEPTH` hashes per changed leaf:

```python
class TrackedLowLeaf:
    nullifier: NoteNullifier    # nullifier of the owned note
    index: int                  # index of the IMT leaf holding the greatest nullifier lower than nullifier
    leaf: NullifierLeaf         # that leaf, as Mantle defines it
    path: list[zkhash]          # Merkle path of the leaf to the IMT root (len = NOTE_SET_DEPTH)

def branch_nodes(leaf_hash: zkhash, index: int, path: list[zkhash]) -> list[zkhash]:
    # nodes of the branch of index, from the leaf up to the root
    nodes = [leaf_hash]
    for height in range(NOTE_SET_DEPTH):
        if (index >> height) & 1:
            nodes.append(zkhash(path[height], nodes[-1]))
        else:
            nodes.append(zkhash(nodes[-1], path[height]))
    return nodes

def update_path(tracked: TrackedLowLeaf, index: int, leaf: NullifierLeaf, path: list[zkhash]):
    # replace the nodes of tracked.path that lie on the branch of the changed leaf
    nodes = branch_nodes(nullifier_leaf_hash(leaf), index, path)
    for height in range(NOTE_SET_DEPTH):
        if (index >> height) == ((tracked.index >> height) ^ 1):
            tracked.path[height] = nodes[height]

def on_nullifier_inserted(tracked: TrackedLowLeaf, inserted_nullifier: NoteNullifier,
                          low_index: int, low_leaf: NullifierLeaf, low_path: list[zkhash],
                          new_index: int, new_leaf: NullifierLeaf, new_path: list[zkhash]):
    # low_ is the leaf of the greatest nullifier lower than the inserted one and new_ the appended
    # leaf, each with its index and its path after the insertion
    if low_index == tracked.index and inserted_nullifier < tracked.nullifier:
        # the inserted nullifier is now the greatest one lower than tracked.nullifier
        tracked.index, tracked.leaf, tracked.path = new_index, new_leaf, new_path
    elif low_index == tracked.index:
        # only the pointer of the tracked leaf moved to the inserted nullifier
        tracked.leaf, tracked.path = low_leaf, low_path
    else:
        update_path(tracked, low_index, low_leaf, low_path)
        update_path(tracked, new_index, new_leaf, new_path)
```

### Staking Keys

Every [note](bedrock-mantle.md#keys) has a public key `pk` and a staking key `stake_pk`. The ZkTransfer enforces `nf_sk = zkhash(NF_KDF_V1, spending_sk)` and `pk = zkhash(KDF, nf_sk)`, and leading with the note takes `nf_sk` and the staking secret key `staking_sk`. The recommended default, which the ledger does not enforce, is that a wallet uses `staking_sk = nf_sk`, so that `stake_pk = pk` and its notes keep one key, and creates transfer outputs with the `pk` of the recipient as staking key unless the recipient asks for another. With this default, giving a node `nf_sk` lets it lead with the notes of the wallet without being able to spend them, the spending secret key staying offline, and the node learns when they are spent: this is cold staking.

A service declaration is made cold the same way. Its `note_pk` and `note_stake_pk` ([Declaration Storage](bedrock-service-declaration-protocol.md#declaration-storage)) should be keys of a cold wallet, which alone spends the service note at withdrawal and the service rewards, paid to the same two keys. The node keeps online only what it needs: the secret key of its `zk_id` for the Proof of Quota, its `provider_id` key, and, to lead with the service note and its rewards, the `nf_sk` of `note_pk` and the `staking_sk` of `note_stake_pk`, none of which spends them.

### Transfer Output Nonces

A [ZkTransfer](bedrock-mantle.md#zero-knowledge-transfer-proof-zktransfer) derives the nonces of its outputs from the nullifiers it consumes and the private witness `nonce_randomness`, through a `seed` from which every output nonce follows. A wallet should draw `nonce_randomness` at random for each ZkTransfer, so that the nonces stay private while the nullifiers are public. It should give each receiver only the nonce of its own output, never the `seed`, which derives the nonces of every output of the transfer. The receiver learns the value and the nonce of its note from the sender, and keeps them in the backup of its notes.

### Leader Reward Notes

The leader of a block chooses the public key and the randomness `reward_randomness` of its reward note ([Block Execution](bedrock-block-construction.md#block-execution)), the public key being also the staking key of the note, and the [Proof of Leadership](cryptarchia-proof-of-leadership.md#leader-reward-note) derives the nonce of the note from the slot of the block and `reward_randomness`. The commitment hides the key as long as the randomness stays private, since given the public value of a reward and its nonce, anyone holding a key can test it against the commitment. A wallet should derive the randomness from the staking secret key `staking_sk` the leader proves with and the slot:

```python
reward_randomness = zkhash(FiniteField(b"REWARD_RANDOMNESS_V1", byte_order="little", modulus=p), staking_sk, slot)  # hash mode
```

It should pay the reward to the public key `pk` of the note it leads with, as both the public key and the staking key of the reward note. The node knows this `pk`, since leading takes the `nf_sk` of the note: the holder of the note spends the reward, and the node leads with the reward, taking that same `nf_sk` as staking secret key, so a node staking cold ([Staking Keys](#staking-keys)) pays its rewards to the cold wallet. When that `pk` is [`PK0`](bedrock-mantle.md#keys), as for the notes of a [zone](bedrock-mantle-zones.md#recommendations), it should pay the reward to a public key of the staker, which under the default is the staking key `stake_pk` of the note: `NF_SK0` is public, so anyone could derive the nullifier of a reward paid to `PK0` from its public `reward_commitment` and link its spend to the block. A note held by a staking key is spendable only when its `staking_sk` is the `nf_sk` of a key the staker holds, as under the default. The randomness stays private as long as `staking_sk` does, so the same key can be reused for any number of blocks without linking them. A wallet recovered from its seed finds its reward notes by recomputing, for each block, the reward commitment from the public `reward_value`, the slot, the `staking_sk` it leads with and the `pk` of its keys, and comparing it with the `reward_commitment` of the header. Under the default `staking_sk = nf_sk`, the staking secret key and the `pk` derive from one key. Off the default, a wallet leads with a reward note taking the `nf_sk` of the note as staking secret key, so recovery also tries each `nf_sk` as `staking_sk`.

The wallet keeps the note it created, with its nonce, and tracks it in the ledger note set, as it keeps any note. A reward note of value `0` can pay nothing, so a wallet has no need to keep it.

# References

[ZIP 32: Shielded Hierarchical Deterministic Wallets](https://zips.z.cash/zip-0032)

[CIP-0003](https://github.com/cardano-foundation/CIPs/blob/master/CIP-0003/README.md)

[slip-0023](https://github.com/satoshilabs/slips/blob/master/slip-0023.md)

[bip-0039](https://github.com/bitcoin/bips/blob/master/bip-0039.mediawiki)

[bip-0032](https://github.com/bitcoin/bips/blob/master/bip-0032.mediawiki)
