# PROOF-OF-LEADERSHIP

| Field | Value |
| --- | --- |
| Name | Proof of Leadership |
| Slug | 83 |
| Status | raw |
| Category | Standards Track |
| Editor | Thomas Lavaur <thomas@logos.co> |
| Contributors | Mehmet <mehmet@logos.co>, Giacomo Pasini <giacomo@logos.co>, Daniel Sanchez Quiros <daniel@logos.co>, Álvaro Castro-Castilla <alvaro@logos.co>, David Rusu <david@logos.co>, Filip Dimitrijevic <filip@logos.co> |

<!-- timeline:start -->

## Timeline

- **2026-05-27** — [`b7602ed`](https://github.com/logos-co/logos-lips/blob/b7602ed8a225d41ca0bfaaa432524dc84d2ded7e/docs/blockchain/raw/cryptarchia-proof-of-leadership.md) — chore: move blockchain specs from notion to github
- **2026-05-18** — [`58b5698`](https://github.com/logos-co/logos-lips/blob/58b56988429f4d69a9e10a9fc118725e229e37c5/docs/blockchain/raw/cryptarchia-proof-of-leadership.md) — chore(blockchain): migrate contributor emails to @logos.co (#338)
- **2026-01-19** — [`f24e567`](https://github.com/logos-co/logos-lips/blob/f24e567d0b1e10c178bfa0c133495fe83b969b76/docs/blockchain/raw/cryptarchia-proof-of-leadership.md) — Chore/updates mdbook (#262)
- **2026-01-16** — [`89f2ea8`](https://github.com/logos-co/logos-lips/blob/89f2ea89fc1d69ab238b63c7e6fb9e4203fd8529/docs/blockchain/raw/cryptarchia-proof-of-leadership.md) — Chore/mdbook updates (#258)

<!-- timeline:end -->

# Revision History

| **Version** | **Changes** | **Date** |
| --- | --- | --- |
| 1.0.0 | Initial revision. | 2026-12-09 |
| 1.1.0 | Remove the protection against adaptive adversary from PoL removing a non-enforced feature, simplifying work for engineers, improving UX and performances of PoL and PoQ. Update the performance according to the new circuit. Remove the notion of NOMOS in DSTs | 2026-01-29 |
| 1.1.1 | Introduced a discussion for when the value of a participating note is way higher than the total estimated stake | 2026-06-24 |
| 1.2.0 | Support the private ledger of Mantle: a note is eligible from any note set of the ledger, committed together in the eligible root, and proven unspent by the non-membership of its nullifier. The proof is bound to its block by `msg`, its block ID, replacing the leader key, and derives the commitment of the leader reward note from the public reward value and a private key and nonce. The commitment, nullifier and eligible tree paths have depth 40 | 2026-11-06 |
| 1.2.1 | Links to Mantle point to `bedrock-mantle.md`, links to Block Construction to `bedrock-block-construction.md` and links to the Cryptarchia Protocol to `cryptarchia-protocol.md` | 2026-11-25 |
| 1.3.0 | The witness holds the nullifier key `nf_sk`, which derives the public key and the nullifier of the note, and the staking secret key `staking_sk`, which derives its staking key, the lottery ticket and the entropy contribution. The note commitment hashes the staking key, so a note whose staking key is `0` never leads. The leader reward note has `reward_public_key` as both its public key and its staking key. The threshold of the Taylor expansion of order 2 is written once, $`t := v(t_0 + t_1 \cdot v)`$ | 2026-11-25 |
| 1.4.0 | The corner case of a note value exceeding the inferred total stake states that past the zero crossing of the threshold the win probability of a note is a pseudo-random function of its value, and that the floor `MIN_TOTAL_STAKE_ESTIMATE` of the [Total Stake Inference](cryptarchia-total-stake-inference.md) keeps every note below that crossing | 2026-12-01 |

# Introduction

The Proof of Leadership enables a leader to produce a zero-knowledge proof attesting to the fact that they have an eligible note that has won the leadership lottery. This proof must be as lightweight as possible to generate and verify, due to the following reasons:

- Impose minimal restrictions on access to the role of leader and thus maximize the decentralization of that role.
- Similarly, the proof and its context must be efficiently verifiable for validators

This document extends the work presented in the [Ouroboros Crypsinous paper](https://eprint.iacr.org/2018/1132.pdf) with recent cryptographic developments.

## References

- [Cryptarchia Protocol](cryptarchia-protocol.md).

# Overview

## Overview of the Protocol

The PoL mechanism ensures that a note has legitimately won the leadership election while protecting the leader’s privacy. The protocol is:

- Setup: The note becomes eligible for PoS when it has aged sufficiently.
- PoL generation:
  1. First, check if the note is winning by simulating the lottery
  2. Prove the membership of the note commitment in an old snapshot of its note set, proving its age and its existence.
  3. Prove the non-membership of its nullifier in the most recent nullifier set of the same note set, proving it's unspent.
  4. Prove that the note won the PoS lottery.
  5. The proof is bound to the header of the proposed block through `msg`.
  6. Derive the commitment of the leader reward note of the block from its public value and from a public key and a nonce that stay private.

## Comparison with Original Crypsinous PoL

Our description differs from the original paper proposition, proving that a note is unspent directly instead of delegating the verification to validators. Moreover, we don't include the protection against adaptive adversaries that cannot be enforced by the chain or incentivized. This design choice brings the following tradeoffs:

### Advantages

1. The nullifier of the winning note is never revealed.
	- Leaders keep their privacy unlinking their stake, block and PoL.

2. There is no leader note evolution mechanism anymore ([see the paper](https://eprint.iacr.org/2018/1132.pdf) for details)
	- There are no orphan proofs anymore, removing the need to include valid PoL proofs from abandoned forks.
	- Crypsinous forced us to maintain a parallel note commitment set integrating evolving notes over time. This requirement is removed now

### Disadvantages

1. We cannot compute the PoL far in advance because the leader must know the latest ledger state of Mantle.

# Protocol

## Eligible Sets

In order to prove that the winning note exists and existed at the start of the previous epoch, and that it is unspent, every node must compute the eligible root.

Every [note set](bedrock-mantle.md#ledger) of the Mantle Ledger is eligible: the ledger note set, the SDP note set and the note set of every channel. The eligible root commits to all of them. It is the root of a Merkle tree of depth `ELIGIBLE_DEPTH` whose leaf at position $`i`$ hashes the root of the commitment [Merkle Mountain Range](bedrock-mantle.md#commitment-merkle-mountain-range) (MMR) and the root of the [nullifier Indexed Merkle Tree](bedrock-mantle.md#nullifier-indexed-merkle-tree) (IMT) of the note set of index $`i`$, every position past the last note set holding the value $`0`$, a capacity that blocks full of channel creations take about 55 years to fill:

```python
ELIGIBLE_DEPTH = 40  # depth of the eligible tree, which holds one leaf per note set

def eligible_leaf(commitment_root: MerkleRoot, nullifier_root: MerkleRoot) -> zkhash:
    return zkhash(
        FiniteField(b"ELIGIBLE_SET_LEAF_V1", byte_order="little", modulus= p),
        commitment_root,
        nullifier_root
    )

def eligible_root(sets: list[NoteSet]) -> MerkleRoot:
    peaks = []
    for note_set in sets:
        # the root of the commitment MMR and the root of the nullifier IMT of the set
        mmr_append(peaks, eligible_leaf(note_set.commitment_root(), note_set.nullifier_root()))
    # Merkle root of depth ELIGIBLE_DEPTH over the leaves, every position past the last note set holding 0
    return mmr_root(peaks)
```

`mmr_append` and `mmr_root` are those of the [commitment MMR](bedrock-mantle.md#commitment-merkle-mountain-range), which compute the same tree, with `ELIGIBLE_DEPTH` in place of [`NOTE_SET_DEPTH`](bedrock-mantle.md#ledger), and `commitment_root()` and `nullifier_root()` are the [methods of a note set](bedrock-mantle.md#nullifier-indexed-merkle-tree) giving these two roots. `zkhash` is the [Poseidon2 hash](common-cryptographic-components.md), and a `MerkleRoot` is the root of a Merkle tree.

The first leaf is the ledger note set, the second the SDP note set, and the next ones the channels in the order they were created. Its root when the stake distribution was frozen is `eligible_aged`, and its latest root is `eligible_latest`.

A note is proven aged by the membership of its commitment in the commitment MMR of its note set under `eligible_aged`, and unspent by the non-membership of its nullifier in the nullifier IMT of the same note set under `eligible_latest`.

## Zero-knowledge Proof Statement

A proof attesting that for the following public values:

```python
class ProofOfLeadershipPublic:
    slot: int                       # sl
    epoch_nonce: zkhash             # eta
    t0: zkhash                      # lottery constants
    t1: zkhash
    eligible_aged: MerkleRoot       # eligible root when the stake distribution was frozen
    eligible_latest: MerkleRoot     # latest eligible root
    msg: zkhash                     # block ID of the proposed block, reduced modulo p
    reward_value: TokenValue        # value of the leader reward note of the proposed block
    entropy_contribution: zkhash    # rho_LEAD
    reward_commitment: NoteCommitment  # commitment of the leader reward note
```

The epoch nonce is defined in [Epoch Nonce](cryptarchia-protocol.md#epoch-nonce) and the aged root in [Epoch State Pseudocode](cryptarchia-protocol.md#epoch-state-pseudocode). The lottery constants are computed with high precision outside the proof (see [Lottery Approximation](#lottery-approximation)), `msg` binds the proof to the proposed block (see [Linking the Proof of Leadership to a Block](#linking-the-proof-of-leadership-to-a-block)), and `reward_value` and `reward_commitment` name the note paying the leader (see [Leader Reward Note](#leader-reward-note)).

The circuit fixes the order of the public signals of the proof: the outputs `entropy_contribution` and `reward_commitment` first, then `slot`, `epoch_nonce`, `t0`, `t1`, `eligible_aged`, `eligible_latest`, `msg` and `reward_value`.

The prover knows a witness:

```python
class ProofOfLeadershipWitness:
    nf_sk: ZkSecretKey                        # nullifier key of the note
    staking_sk: ZkSecretKey                   # staking secret key of the note
    value: TokenValue                         # value of the note
    nonce: NoteNonce                          # nonce of the note
    set_selectors: list[boolean]              # position of the note set in the eligible tree (len = ELIGIBLE_DEPTH)
    commitment_aged_path: list[zkhash]        # path of the note commitment in the commitment MMR of its set (len = NOTE_SET_DEPTH)
    commitment_aged_selectors: list[boolean]  # selectors of commitment_aged_path
    nullifier_root_aged: MerkleRoot           # nullifier IMT root of the set when the stake distribution was frozen
    set_aged_path: list[zkhash]               # path of the leaf of the set to eligible_aged (len = ELIGIBLE_DEPTH)
    low_leaf_nullifier: NoteNullifier         # greatest nullifier of the set lower than the note nullifier
    low_leaf_next_nullifier: NoteNullifier    # next greater nullifier of the set, 0 if none
    low_leaf_path: list[zkhash]               # path of the IMT leaf of low_leaf_nullifier (len = NOTE_SET_DEPTH)
    low_leaf_selectors: list[boolean]         # selectors of low_leaf_path
    commitment_root_latest: MerkleRoot        # latest commitment MMR root of the set
    set_latest_path: list[zkhash]             # path of the leaf of the set to eligible_latest (len = ELIGIBLE_DEPTH)
    reward_public_key: ZkPublicKey            # public key of the leader reward note
    reward_nonce: NoteNonce                   # nonce of the leader reward note
```

`ZkSecretKey`, `ZkPublicKey`, `TokenValue`, `NoteNonce`, `NoteCommitment` and `NoteNullifier` are the types of [Notes](bedrock-mantle.md#notes) in Mantle.

Every path and its selectors follow the Merkle path convention of [Mantle](bedrock-mantle.md#commitment-merkle-mountain-range): from the leaf level up, a selector being the bit of the leaf index at its level. `path_root`, defined there, computes the root of a path, and the proof checks that every selector is a bit, `s * (1 - s) == 0`.

Every `<` between field elements compares their canonical integer representatives in $`[0, p)`$: the circuit decomposes each operand into 254 bits and checks that the decomposition is below $`p`$.

Such that the following constraints hold:

- The public key is derived from the nullifier key, and the staking key from the staking secret key ([Keys](bedrock-mantle.md#keys)).
  ```python
  pk = zkhash(FiniteField(b"KDF", byte_order="little", modulus= p), nf_sk)
  stake_pk = zkhash(FiniteField(b"KDF", byte_order="little", modulus= p), staking_sk)
  ```

- The note commitment is derived from the value, the nonce, the public key and the staking key of the note.
  ```python
  commitment = zkhash(FiniteField(b"NOTE_CM_V1", byte_order="little", modulus= p), value, nonce, pk, stake_pk)
  ```

  Deriving the public key from the nullifier key binds the nullifier proven unspent below to the note, without the spending secret key, so a node given the nullifier key alone, a wallet's staking secret key by default, leads with the note but cannot spend it. The staking secret key derives the lottery ticket and the entropy contribution, which stay private even when the nullifier key is public. No secret key is known whose public key is `0`, so a note whose staking key is `0` never leads.

- The note commitment was in the commitment MMR of its note set when the stake distribution was frozen.
  ```python
  commitment_root_aged = path_root(leaf=commitment,
      path=commitment_aged_path,
      selectors=commitment_aged_selectors)
  assert eligible_aged == path_root(leaf=eligible_leaf(commitment_root_aged, nullifier_root_aged),
      path=set_aged_path,
      selectors=set_selectors)
  ```

- The note is unspent: its nullifier is not in the latest [Nullifier Indexed Merkle Tree](bedrock-mantle.md#nullifier-indexed-merkle-tree) of the same note set, the same `set_selectors` placing both leaves at the position of that set.
  ```python
  nullifier = zkhash(FiniteField(b"NOTE_NF_V1", byte_order="little", modulus= p), commitment, nf_sk)
  low_leaf = zkhash(FiniteField(b"NULLIFIER_IMT_LEAF_V1", byte_order="little", modulus= p),
      low_leaf_nullifier,
      low_leaf_next_nullifier)
  nullifier_root_latest = path_root(leaf=low_leaf,
      path=low_leaf_path,
      selectors=low_leaf_selectors)
  assert eligible_latest == path_root(leaf=eligible_leaf(commitment_root_latest, nullifier_root_latest),
      path=set_latest_path,
      selectors=set_selectors)
  assert low_leaf_nullifier < nullifier
  assert nullifier < low_leaf_next_nullifier or low_leaf_next_nullifier == 0
  ```

- The note wins the lottery.
  ```python
  ticket = zkhash(FiniteField(b"LEAD_V1", byte_order="little", modulus= p), epoch_nonce, slot, commitment, staking_sk)
  threshold = value * (t0 + t1 * value)
  assert ticket < threshold
  ```

- The entropy contribution is derived from the slot and the note.
  ```python
  assert entropy_contribution == zkhash(FiniteField(b"NONCE_CONTRIB_V1", byte_order="little", modulus= p), slot, commitment, staking_sk)
  ```

- The commitment of the leader reward note is derived from the reward value, the reward nonce and the reward public key, as both the public key and the staking key of the note.
  ```python
  assert reward_commitment == zkhash(FiniteField(b"NOTE_CM_V1", byte_order="little", modulus= p), reward_value, reward_nonce, reward_public_key, reward_public_key)
  ```

- The proof is bound to `msg`.

# Linking the Proof of Leadership to a Block

The PoL is bound to the block it proposes through its public input `msg`, the 32-byte [block ID](cryptarchia-protocol.md#block-id) of that block reduced modulo $`p`$:

```python
msg = FiniteField(block_id(header), byte_order="little", modulus= p)
```

- `msg` covers every field of the [header](cryptarchia-protocol.md#block-header) but the proof. `entropy_contribution` and `reward_commitment` are outputs of the proof, but the leader computes them from values it holds before proving. Through `body_root`, `msg` covers the transactions and the uncle headers of the block.
- A PoL is therefore valid for a single block: it cannot be attached to other content, and the leader reward cannot be redirected to another `reward_commitment`.
- The leader proves the PoL once the content of its block is fixed, which also fixes the reward value.

# Leader Reward Note

The leader reward of a block is paid as a note the proof derives the commitment of ([Block Execution](bedrock-block-construction.md#block-execution)), so that the block names the note without revealing who holds it.

- `reward_value` and `reward_commitment` are public, in the header. The value says nothing of the leader, since every node computes the reward of a block.
- `reward_public_key` and `reward_nonce` are not revealed. As long as the nonce is private and unpredictable, the commitment hides the key, so the chain shows neither the key a reward is paid to nor whether two blocks pay the same key. Given the public value and a nonce they can guess, anyone holding a public key can test it against the commitment.
- `reward_value` is in the header so that the proof verifies from the header alone, before the block is reconstructed and in a batch with other proofs of leadership. It is compared with the computed reward once the transactions have run ([Block Proposal Validation](bedrock-block-construction.md#block-proposal-validation)), and a block whose value differs from its reward is invalid whatever its proof says.
- `reward_value` needs no range check in the circuit. It is read from 8 bytes of the header, so it is below $`2^{64}`$, and a note enters the ledger only with the value of the computed reward.
- The circuit does not constrain `reward_public_key` and `reward_nonce`, which the leader chooses freely. `reward_public_key` is both the public key and the staking key of the reward note. A key can be reused for any number of blocks. Two rewards of the same value under the same key and nonce are identical notes, of which only one can be spent, which is the risk of the leader alone. The [Wallet Technical Standard](wallet-technical-standard.md#leader-reward-notes) recommends a nonce that avoids it.

# Appendix

## Lottery Approximation

- The $`\phi_f(\alpha)=1 - (1-f)^\alpha`$ function of [Ouroboros Crypsinous](https://eprint.iacr.org/2018/1132.pdf) cannot be computed in a hand-written circuit as it can only operates on elements of $`\mathbb{F}_p`$ for a certain prime number $`p`$.
- Managing floating point numbers and mathematical functions involving floating points like exponentiations or logarithms in circuits is very inefficient.
- We compared the Taylor expansion of order 1 and 2 and used the Taylor expansion of order 2 method to approximate the Ouroboros Genesis (and Crypsinous) function by the following linear function
  - $`\underset{0}{\sim}`$ means nearly equal in the neighborhood of 0
  - $`f`$ is the probability that at least one leader wins the lottery on each slot
  - $`x`$ is the stake of the proven note

$$
\begin{align*}1-(1-f)^x &= 1-e^{x\ln(1-f)} \\ 1-e^{x\ln(1-f)} &\underset{0}{\sim}x(-\ln(1-f)-0.5\ln²(1-f)x)\end{align*}
$$

Then the threshold is $`stake(t_0+t_1\cdot stake)`$ with $`t_0 := -\frac{\text{VRF}\_order \ln(1-f)}{\text{inferred\_total\_stake}}`$ and

$`t_1:=- \frac{\text{VRF}\_order\ln^2(1-f)}{2\cdot \text{inferred\_total\_stake}^2}`$. Since everything is known by every node except the value of the staked note, we pre-compute $`t_0`$ and $`t_1`$ outside of the circuit.

- The Hash functions used to derive the lottery ticket is Poseidon2 so the $`\text{VRF}\_order`$ is $`p`$ the order of the scalar field of the BN254 elliptic curve.
- To compute $`t_0`$ and $`t_1`$, we precomputed the constant parts using sagemath and real number of 512 bits precision. In the implementation, $`t_0`$ and $`t_1`$ should then be derived using 256-bit precision integers following:

| Variable | Formula |
| --- | --- |
| $`p`$ | 0x30644e72e131a029b85045b68181585d2833e84879b9709143e1f593f0000001 |
| $`t_0\_constant`$ | 0x1a3fb997fd5838f2a1585ee090a95c88129ab25cc4d2e2d28f1a95f81d85465 |
| $`t_1\_constant`$ | 0x71e790b4199113a9a00298d823c5716ddac764a110a45fe3b770bbb3e8a57 |
| $`t_0`$ | $`\frac{t_0\_constant}{inferred\_total\_stake}`$ |
| $`t_1`$ | $`p-\left\lfloor\frac{t_1\_constant}{inferred\_total\_stake^2}\right\rfloor`$ |

<details><summary>**Python code to derive constants**</summary>

```python
from sage.all import RealField


FIELD_ORDER = 0x30644E72E131A029B85045B68181585D2833E84879B9709143E1F593F0000001
R = RealField(512)
F = R(1) / R(30)

t_0_constant = int(-R(FIELD_ORDER) * (R(1) - F).log())
t_1_constant = int(R(FIELD_ORDER) * (R(1) - F).log() ** 2 / R(2))


def lottery_constants(inferred_total_stake: int) -> tuple[int, int]:
    t_0 = t_0_constant // inferred_total_stake
    t_1 = FIELD_ORDER - (t_1_constant // inferred_total_stake**2)
    return t_0, t_1


print(f"p = {FIELD_ORDER:#x}")
print(f"t_0_constant = {t_0_constant:#x}")
print(f"t_1_constant = {t_1_constant:#x}")
```

</details>

### Error Analysis

- For $`f = \frac{1}{30}`$. The error percentage is computed with $`100 \cdot \frac{estimation - real\_value}{real\_value}`$
- We will consider that $`inferred\_total\_stake`$ is 23.5B as in Cardano
- Original function: $`1-(1-f)^\frac{stake}{inferred\_total\_stake}`$
- Taylor expansion of order 1: $`- \frac{stake}{inferred\_total\_stake}\ln(1-f) := stake \cdot t_0`$
- Taylor expansion of order 2: $`\frac{stake}{inferred\_total\_stake}(-\ln(1-f)-0.5\ln^2(1-f)(\frac{stake}{inferred\_total\_stake})) := stake(t_0+stake \cdot t_1)`$

| stake (%) | order 1 error | order 2 error |
| --- | --- | --- |
| 5% | 0.08% | -0.00005% |
| 10% | 0.17% | -0.0002% |
| 15% | 0.25% | -0.0004% |
| 20% | 0.34% | -0.0008% |
| 25% | 0.42% | -0.0012% |
| 30% | 0.51% | -0.0017% |
| 35% | 0.59% | -0.0024% |
| 40% | 0.68% | -0.0031% |
| 45% | 0.76% | -0.0039% |
| 50% | 0.85% | -0.0048% |
| 55% | 0.94% | -0.0058% |
| 60% | 1.02% | -0.0069% |
| 65% | 1.11% | -0.0081% |
| 70% | 1.19% | -0.0094% |
| 75% | 1.28% | -0.0108% |
| 80% | 1.36% | -0.0123% |
| 85% | 1.45% | -0.0139% |
| 90% | 1.53% | -0.0156% |
| 95% | 1.62% | -0.0174% |
| 100% | 1.70% | -0.0193% |

Unlike $`\phi_f`$, the order 2 expansion slightly rewards splitting stake: with $`c = -\ln(1-f) \approx 0.034`$ and stakes relative to $`inferred\_total\_stake`$, two notes of stakes $`a`$ and $`b`$ win with a probability higher than one note of stake $`a + b`$ by $`c^3ab(a+b)/2 - c^4a^2b^2/4`$, a third order term that is negligible in practice.

### Corner Case: Note Value Exceeding Inferred Total Stake
The lottery threshold approximation relies on a second-order Taylor expansion of $`\phi_f(α)=1−(1−f)^\alpha`$, 
which is only accurate when $`\alpha=v/\text{inferred\_total\_stake}≪1`$.
Under normal operation this holds trivially, since no single note can hold a significant fraction of the total stake.
However, a pathological regime exists where this assumption breaks down.

#### Scenario

The `inferred_total_stake` parameter, which is derived from recent epoch snapshots, may lag far behind the actual participating stake. 
A note with value $v$ could then satisfy $`v≫\text{inferred\_total\_stake}`$, placing it well outside the valid domain of the approximation.
Several scenarios can produce this regime:
- Chain halt and partial restart: only a fraction of original stakers come back online, so `inferred_total_stake` lags the actual participating stake by a large factor. An observation period with no occupied slot multiplies it by $`1 - \beta`$, with $`\beta`$ the learning rate `beta` of the [Total Stake Inference](cryptarchia-total-stake-inference.md#parameters-and-variables), down to its floor, which it reaches in one epoch when $`\beta \ge 1`$.
- Mass unstaking: a large coordinated withdrawal in a short period (confidence crisis, protocol migration) deflates `inferred_total_stake` while large notes remain in circulation.
- Early bootstrap: in the first epochs, total stake has not built up yet but individual notes may already carry significant value.
- Estimation failure: a bug or manipulation in the `inferred_total_stake` derivation mechanism produces a value far below reality.

#### What happens

With $`c = -\ln(1-f)`$ and $`\alpha = v/\text{inferred\_total\_stake}`$, the threshold $`t := v(t_0 + t_1 \cdot v)`$ is $`p \cdot \alpha(c - \frac{c^2}{2}\alpha)`$ in the reals, a downward-opening parabola.
It peaks at $`p/2`$ for $`\alpha = 1/c \approx 29.5`$ and crosses zero again at $`\alpha = 2/c \approx 59`$.
Past the second zero crossing, the real-valued threshold becomes negative and $`\mathbb{F}_p`$ wraps it modulo $`p`$.
Just past the crossing it lands close to $`p`$ and the note wins nearly every slot.
Further out it wraps again each time $`\alpha(\frac{c^2}{2}\alpha - c)`$ passes an integer, so the win probability of a note is a pseudo-random function of its exact value, unrelated to its stake.
Since $`t_0`$ and $`t_1`$ are public for the epoch, a holder could choose note values whose threshold is close to $`p`$ and win nearly every slot with little stake.

#### Bound

The [Total Stake Inference](cryptarchia-total-stake-inference.md#algorithm) never sets `inferred_total_stake` below `MIN_TOTAL_STAKE_ESTIMATE`, a fiftieth of the maximum token supply $`S_{cap}`$, and no note holds more than $`S_{cap}`$, so $`\alpha \le 50`$ for every note and the threshold never crosses zero.
The integer divisions that give $`t_0`$ and $`t_1`$ move the threshold by less than $`3v^2`$, far below its value at every $`\alpha \le 50`$, so the field computation never wraps.
Below the crossing, the threshold of a note never exceeds its first order term $`p \cdot c\alpha`$, so the notes of a holder win together with a probability at most $`c`$ times its relative stake, whatever their values: leadership stays bounded by stake.
The threshold falls further below $`\phi_f`$ as $`\alpha`$ grows (by 9% at $`\alpha = 20`$), and past the peak a larger note wins less often than a smaller one, so a note holding tens of percent of the supply leads less than its stake while `inferred_total_stake` is depressed.
This lasts until the estimate recovers, which it does by up to a factor $`1 - \beta + \beta/f`$ per epoch, since the measured density is at most one occupied slot per slot. At $`\beta = 1`$ that factor is $`1/f`$.

## Benchmarks

The material used for the benchmarks is the following:

- CPU       : 13th Gen Intel(R) Core(TM) i9-13980HX (24 cores / 32 threads)
- RAM       : 32GB - Speed: 5600 MT/s
- Motherboard: Micro-Star International Co., Ltd. MS-17S1
- OS        : Ubuntu 22.04.5 LTS
- Kernel    : 6.8.0-59-generic

![Diagram](cryptarchia-proof-of-leadership/assets/2e9261aa-09df-80b0-b368-d153e4199f56.png)
