# [RFC] Block-Construction: Revise block proposal compression with keyed 8-byte references

**Motivation and proposal:** [PR #408](https://github.com/logos-co/logos-lips/pull/408)

## Change log

| **Revision** | **Description** | **Date** |
| --- | --- | --- |
| v1 | Initial PR description | 2026-08-20 |
| v2 | Replaced SipHash-2-4 with a prefix-keyed, truncated Blake2b for the short IDs, on the grounds that it reuses the block layer's existing hash and so adds neither a dependency nor a second set of vectors. Records the measured cost of that choice (217 ms per 10⁶ on one Pi 5 core against SipHash's 34 ms), fixes prefix-keying and full-digest truncation as normative, changes the wire terminal from `UINT64` to `8BYTE`, and keeps SipHash-2-4 on record as a contained future optimisation. Adds Raspberry Pi 5 benchmark results alongside the workstation figures. | 2026-08-25 |
| v3 | Added an end-to-end reconstruction benchmark, replacing the last estimated component of the cost analysis with measurement: ~132 ms single-core and 13.5 ms across 14 for a complete reconstruction at the combination cap, of which the combination search is 0.2%. Swept the search to 8192 combinations, showing that the cap's affordable range is set by the search strategy: incremental absorbs 8192 at +11.7% single-core where naive rebuilding turns a 132 ms reconstruction into 840 ms. The incremental advantage is ~46× across the range. | 2026-08-25 |
| v4 | Added a Raspberry Pi 5 reconstruction run, the last figure that existed only for the workstation. It shows the index is 67% of the rehash on validator-class hardware (against 40% on the M4 Pro), which reprices the reserved SipHash optimisation from 6.4× on the hash to 1.39× on the phase, and corrects the mempool-flood figure from ~2 s to 6.6 s for a tenfold flood. | 2026-08-25 |
| v5 | Raised `MAX_RECONSTRUCTION_COMBINATIONS` from 64 to 8192, derived from a one-second reconstruction budget on validator-class hardware rather than left as a round number: exhausting the new bound costs 250 ms across a Pi 5's four cores. Records that meeting the budget there requires either the incremental Merkle strategy or threading, and that the budget constrains mempool size (≈4·10⁶) about 25× more tightly than it constrains the cap. | 2026-08-25 |
| v6 | Tabulated cap-breach probability and adversarial cost across caps 8, 128, 1024 and 8192. The adversary's cost is nearly flat across that range (2⁵⁶ to 2⁵⁷·⁸) while chance tolerance improves by hundreds of bits, because manufacturing collisions is linear in their number while the combinations they produce are exponential — so the cap is not a meaningful security dial, correcting the framing used in v3. | 2026-08-25 |
| v7 | Extended the post-broadcast grind table across collision counts (k = 1, 4, 8, 11, 14, the cap-breach thresholds), showing the grind is linear in k so a larger cap barely raises the attacker's cost — at 6 bytes a 1024× larger cap moves it only from 3 s to 35 s. Corrected the 7 B and 8 B rows, which had been quoted against the single-block hash rate while captioned as the multi-block range, understating the attacker's cost by 3–9×; and corrected "years of GPU time" for a single collision at 8 bytes to two to six months on one GPU. | 2026-08-25 |
| v8 | Review pass. Corrected the chance-scaling claim (≈37 bits per additional collision, not "per doubling of k"), replaced an unsupported two-second slot-duration constant with statements against the one-second budget, aligned the per-slot bound's description with its actual SHOULD status, fixed "(the cap)" labels left pointing at 64 after the change to 8192, corrected the reconstruction section's host attribution and bullet count, and repaired the benchmark README's sweep-range description. | 2026-08-25 |
| v9 | Restructured Discussion into parameter → attacks → function → cost → bound → reserve, so each choice follows the evidence for it. Added the propagation-window analysis: taking the adversary as first recipient, the window is the final gossip broadcast plus reconstruction — 1.4–1.7 s for 10³–10⁶ nodes, nearly independent of network size. It bounds the attack but is ratio-neutral, leaving the 2¹⁶ gap between 6 and 8 bytes intact: 6 bytes needs ~770 GPUs or ~8 Blake2b ASICs within that window, 8 bytes tens of millions of GPUs. 8 bytes retained. | 2026-08-25 |
| v10 | **Security fix from review (@megonen, @thomaslavaur).** The reference key absorbed the whole `proof_of_leadership`, and Groth16 proofs are re-randomisable, so a leader could mint unlimited distinct keys — and `block_id` values — for one slot at ~0.5 ms each, each forcing a 652 ms rehash at every validator. The key now takes `leader_key` and `entropy_contribution`, which are public inputs and so require a fresh proof to change. Side benefit: one key per (parent, slot, leader) means equivocation variants share a key and the index can be cached per key. Adds `MAX_RECONSTRUCTIONS_PER_SLOT = 3` as a backstop. | 2026-08-25 |
| v11 | Added Phase C to the reconstruction benchmark, measuring equivocation with and without a shared short-ID index: 16 variants cost 2415 ms rebuilt against 154 ms shared, linear against flat, with the reuse asserted correct. Corrected the claim that `MAX_RECONSTRUCTIONS_PER_SLOT = 3` fits the one-second budget without the cache — it does so only when threaded (720 ms across four cores, 1970 ms on one). | 2026-08-25 |
| v12 | Restored the benchmark and report links, which the v9 Discussion restructure dropped. | 2026-08-25 |
| v13 | Added the Raspberry Pi 5 equivocation run: 16 variants cost 13 s without a shared index against 0.82 s with one. Corrected the per-slot bound a second time — three uncached reconstructions exceed the one-second budget on *any* core count (1131 ms across four, not the 720 ms previously derived), so the shared index is required rather than preferable. The derivation was low because Phase A stops the clock before the index is dropped, which costs 24% of the phase on a Pi 5; Phase C at E = 1 is now the figure quoted for a complete reconstruction. | 2026-08-25 |
| v14 | Second independent Pi 5 run: agrees with the first to within 0.38% on every figure, so the 24% Phase A/Phase C teardown gap is ~64× the noise floor and confirmed structural. Retired the 657 ms Phase A figure, which came from a superseded run no longer in the repository, for the 652 ms median of the two archived ones. | 2026-08-25 |
| v15 | Merged master (Blend Protocol revision row renumbered 1.1.3 → 1.2.1, since master's 1.2.0 landed a day earlier). Removed a duplicated implementation item that still framed the per-slot bound as the defence against one rehash per `block_id` — after the key fix, variants share a key and the shared index is what prevents that, with the bound as backstop. | 2026-08-25 |
| v16 | Gave the 6-byte GPU threshold as a range rather than a point: ~680 GPUs fails under every modelled assumption, ~2,500 succeeds under all of them, with the span set by network size and transaction size. Records that the threshold is sharp — below 14 collisions the cap absorbs everything, so a sub-threshold adversary achieves nothing — and that the resulting margin between harmless and effective is about 3× in hardware at 6 bytes against ~2¹⁶ at 8. | 2026-08-25 |
| v17 | Merged master, which took the 16-byte compression, and renumbered the Blend Protocol revision row 1.2.2 → 1.3.1 behind master's 1.3.0. **Three correctness fixes from review.** The short ID and the reference key now name one digest length — the block layer's own 256-bit `hash` — where the text had said `hash` in one place and Blake2b-512 in another, which is an interoperability split. **Reference Resolution** now requires a mempool to hold at most one transaction per `mantle_txhash`: without it, re-randomised proofs pack a candidate set at no cryptographic cost and 8,193 copies of one referenced transaction make a validator reject a genuine proposal. And `MAX_RECONSTRUCTIONS_PER_SLOT = 3` is withdrawn for a bound of one mempool rehash per (`slot`, `entropy_contribution`) pair: a leader mints distinct keys within its slot by varying `parent_block` or `leader_key`, so the index cache does not reach them, and three uncached reconstructions miss the budget on any core count by this PR's own measurements. Also states that the combination product must not overflow, and corrects a reference to a short ID as a hash prefix. **Editorially**, the collision annex is reduced from ~2,540 words to ~580 — the derivation of `SHORT_ID_LENGTH` — with the benchmarks, GPU estimates, cap table and search-strategy advice kept here instead; the copy-versus-block rejection rule, restated in five places, is stated once; and the hash-choice argument, made in three tiers of the document, is made here only. Corrects the honest-collision rate to ≈0.6/year at 8 bytes (≈38,000 at 6), the earlier figure having assumed a proposal every few seconds against Cryptarchia's ~30 s block interval; and the claim that a 1.15 ms window is three orders of magnitude below a gossip hop. | 2026-09-02 |
| v18 | Reduced the spec text to rules. `short_id` takes the `SHORTID_V1` domain tag, `REFERENCE_KEY_LENGTH` names the key length, and `reference_key` encodes `parent_block`. The rehash bound gains its outcomes: a second key for a (`slot`, `entropy_contribution`) pair is a failure to reconstruct, a transaction admitted while an index is held joins that index, and an index is kept until a copy under its key is accepted. A spent rehash bound joins the local rejections that record no verdict on `block_id`. Failures of validation steps 5 and 6 are judged as for a block received through chain synchronisation. Removed from the spec and kept in this RFC only: the reasons for the key preimage, the one-second reconstruction budget, the flood and cap arguments of the annex, and the BIP-152 comparison. | 2026-09-04 |
| v19 | Split the submission in two, as the template now requires: Motivation, Proposal and the Status tracker stay in the PR description, and every other section moves to this document. Retitled to the `[RFC] <Subsystem>: <Title>` form. Rebuilt Details, Implementation and Affected Specifications from the current diff: the index cache and rehash bound get their own entry (§5), the annex entry describes the four paragraphs the annex now has, and the Blend Protocol row reads 1.3.2. Added Chores. Corrected four Discussion sentences: two cited a search-strategy description the spec no longer has, and two gave the hash input without the tag. | 2026-12-01 |
|  | Applied the review of 2026-12-01. One name, reference, replaces short transaction ID, short ID and short-ID in the spec and in this document: `short_id` becomes `reference`, `SHORT_ID_LENGTH` becomes `REFERENCE_LENGTH`, `short_id_index` becomes `reference_index`, the tag `SHORTID_V1` becomes `REFERENCE_V1`, and the annex is retitled **Why the reference is 8 bytes**. A slice replaces `prefix(...)`, and the sentences repeating that `hash` is Blake2b and that the digest is truncated are removed from the spec. The sentence on the derived key no longer says "wire". Removed the em-dashes from the spec lines this RFC changes. | 2026-12-01 |
|  | Merged master. Renumbered the revision rows behind master's: Blend Protocol 1.3.2 → 1.8.2, Payload Formatting 1.1.2 → 1.2.1. Tracked the two Blend traffic figures that master has since computed from the encapsulated message size, 19318 → 11126 bytes. Recorded that the bound on a transaction carried over Blend falls with `Max_Body_Length`, a rule master added after this RFC was written. | 2026-12-01 |

## Reviewer Orientation

Read the PR's Motivation and Proposal first.

| # | Priority | Document / Change | What to look for |
| --- | --- | --- | --- |
| 1 | Critical | **Start here** — [Block Construction](#affected-specifications): [keyed references and key derivation](#1-keyed-references-block-construction) | A reference becomes 8 bytes of a keyed, truncated Blake2b instead of a 16-byte hash prefix. Confirm the key is derived only from **signed** header fields, that excluding `body_root` breaks the selection↔key circularity and excluding the Groth16 `proof` prevents grinding by re-randomisation, and that the proposal carries no key material. |
| 2 | Critical | **Start here** — [Block Construction](#affected-specifications): [reconstruction under ambiguity](#3-bounded-ambiguity-reconstruction-block-construction) | Resolution may now branch. Verify the per-reference candidate sets are genuinely disjoint, that `MAX_RECONSTRUCTION_COMBINATIONS` is checked **before** the search, and that at most one assignment can reproduce `body_root` — all three of which rest on the new [mempool-uniqueness rule](#why-a-mempool-must-be-unique-by-transaction-hash). |
| 3 | High | [Block Construction](#affected-specifications): [security argument](#6-security-argument-block-construction-annex) | The whole case for 8 bytes rests on the key being unknowable before broadcast. Check the before/after-broadcast split, the claim that the birthday shortcut does not apply post-broadcast, and the leader-self-grinding argument. |
| 4 | High | [Block Construction](#affected-specifications): [the rehash bound](#5-index-cache-and-rehash-bound-block-construction) | A leader can mint distinct reference keys within its own slot. Check that `entropy_contribution` is the right invariant to bound the rehash on — that it cannot be varied without a fresh lottery win — and that bounding there costs an honest proposer nothing. Check also what a validator does with a second key for one pair, and when it may drop an index. |
| 5 | Medium | [Block Construction](#affected-specifications): [builder collision pre-check](#2-builder-side-collision-pre-check-block-construction) | A MUST (duplicate references in the selection) and a SHOULD (collisions against the builder's own mempool). Confirm the MUST is what licenses the decoder to treat a duplicate reference as tampering. |
| 6 | Medium | [Block Construction](#affected-specifications): [decode-time duplicate rejection](#4-decode-time-rejection-of-duplicate-references-block-construction) | New rejection rule. Confirm it is classified as condemning the *copy*, not the block. |
| 7 | High | [Payload Formatting](#affected-specifications): [transaction bound](#effect-on-transactions-carried-over-blend) | A transaction carried over the Blend network must fit `Max_Body_Length`, which falls from 18192 to 10000 bytes. Check that 10000 bytes is enough for the transactions Blend must carry. |
| 8 | Low | [Payload Formatting](#affected-specifications), [Message Formatting](#affected-specifications), [Blend Protocol](#affected-specifications) | [Derived sizes](#7-derived-sizes) only: 10000 / 10003 / ≈11.2%. Arithmetic check. |

# Discussion

The design has three parameters that could each have gone differently: the **length** of a reference, the **function** that produces it, and the **cap** on reconstruction work. They are discussed in that order, because each depends on the one before, and the headline is that only the first of them is a security parameter at all.

## Why 64 bits, and not BIP-152's 48

BIP-152 uses 48-bit short IDs. Adopting that here would save a further 2,048 bytes per proposal — ~18% of the wire message, on **every** proposal, since Blend pads all of them to `Max_Body_Length`. It was analysed and rejected. The sizes:

| reference | proposal max | `Max_Payload_Length` | wire message | Blend overhead | vs. full-hash |
| --- | ---: | ---: | ---: | ---: | ---: |
| **8 B (chosen)** | 10,000 | 10,003 | 11,126 | 11.2% | 3.46× |
| 7 B | 8,976 | 8,979 | 10,102 | 12.5% | 3.85× |
| 6 B | 7,952 | 7,955 | 9,078 | 14.1% | 4.35× |

**Before broadcast, both sizes are safe** — that is what keying buys, and it does not depend on the reference length. Nothing can be ground against an unknown key, and pre-planting transactions to meet a future key needs 2^b/N residents for one expected hit: 2³⁸ at 6 bytes, 2⁵⁴ at 8. Dead either way.

**After broadcast, the two diverge sharply.** Once the key is public an attacker grinds a transaction colliding with one of the N references — a *targeted* search at 2^b/N attempts, each costing one Blake2b over a candidate `MantleTx`. Grinding k collisions costs k·2^b/N, so the columns below scale linearly in k. The collision counts are the cap-breach thresholds from *Why the cap is 8192* below — a cap of 8 needs 4, of 128 needs 8, of 1024 needs 11, and the chosen 8192 needs 14:

| prefix | k = 1 | k = 4 (cap 8) | k = 8 (cap 128) | k = 11 (cap 1024) | **k = 14 (cap 8192)** |
| --- | ---: | ---: | ---: | ---: | ---: |
| **6 B** | 0.8–2.5 s | 3.3–9.9 s | 6.6–20 s | 9.1–27 s | **12–35 s** |
| 7 B | 4–11 min | 14–42 min | 28–84 min | 39 min–1.9 h | **49 min–2.5 h** |
| **8 B** (chosen) | 15–45 h | 3–8 d | 5–15 d | 7–21 d | **9–26 d** |

(100 GPUs at 10¹⁰ single-block Blake2b/s each; ranges span `MantleTx` sizes of 256 B to 1 KB, i.e. 3 to 9 compression blocks per attempt.)

**The attacker's window is bounded, and it is short.** A grind is only useful if the colliding transaction reaches a validator's mempool before that validator reconstructs. Taking the adversary to be the *first* recipient of the proposal — the most generous assumption available — the window is the time for the proposal to finish its final broadcast leg (ordinary gossip, once it leaves Blend) plus the reconstruction it must beat. At mesh degree 8 the broadcast takes ⌈log₈ N⌉ hops, and reconstruction is at most 1 s by the budget below:

| network | gossip hops | window @ 50 ms/hop | @ 100 ms | @ 150 ms |
| ---: | ---: | ---: | ---: | ---: |
| 1,000 | 4 | 1.20 s | 1.40 s | 1.60 s |
| 10,000 | 5 | 1.25 s | 1.50 s | 1.75 s |
| 100,000 | 6 | 1.30 s | 1.60 s | 1.90 s |
| 1,000,000 | 7 | 1.35 s | 1.70 s | 2.05 s |

Two things stand out. The window is **almost independent of network size** — a 1000× larger network moves it by 21%, because hop count grows logarithmically and the 1 s reconstruction bound dominates. And it moves in the *unhelpful* direction: a larger network means later-arriving validators, so scaling up slightly widens the attacker's opportunity rather than closing it.

Against a ~1.5 s window, the hardware needed to breach the cap:

| | 6 B | 8 B |
| --- | ---: | ---: |
| commodity GPUs (10¹⁰ H/s) | **770** | 50.4M |
| Blake2b ASICs (10¹² H/s) | **8** | 504k |

At 6 bytes that 770 is a point on a narrow range rather than a single figure, since the window widens with the network and each attempt costs more for a larger `MantleTx`. Breaching the cap needs 14 collisions, or 14·2⁴⁸/N ≈ 2⁴¹·⁸ ≈ 3.85 × 10¹² transaction hashes:

| network (window) | 256 B tx | 512 B tx | 1 KB tx |
| --- | ---: | ---: | ---: |
| 1,000 (1.40 s) | 825 | 1,374 | 2,474 |
| 10,000 (1.50 s) | 770 | 1,283 | 2,309 |
| 100,000 (1.60 s) | 722 | 1,203 | 2,165 |
| 1,000,000 (1.70 s) | **679** | 1,132 | 2,037 |

So **fewer than ~680 GPUs fails under every assumption above, and more than ~2,500 succeeds under all of them**; in between it turns on transaction size and network size. The attacker's best case — 679 — is the largest network paired with the smallest transactions, a long window and few compression blocks per attempt.

The threshold is also unusually **sharp**, which matters for how much comfort to take from being below it. A sub-threshold adversary does not get a proportionally smaller effect; they get nothing. At 500 GPUs, 10.3 collisions yield 1,024 combinations — under the cap, so `body_root` resolves the ambiguity and the validator reconstructs normally at a cost of ~5 ms. There is no partial-credit region between "absorbed entirely" and "reconstruction fails": the attack either reaches 14 collisions or achieves nothing measurable. That cuts both ways. It means a modest adversary is genuinely harmless at 6 bytes, and it means the margin between harmless and effective is a factor of about three in hardware — far too thin for a consensus parameter, where the equivalent margin at 8 bytes is roughly 2¹⁶.

**This is the argument that settles 6 bytes.** The window is real and it does bound the attack — but it is *ratio-neutral*: it shifts both prefix lengths by the same factor, leaving the 2¹⁶ = 65,536× gap between them untouched. What it decides is where the absolute threshold lands, and at 6 bytes that is roughly 770 rentable GPUs, or about eight Blake2b ASICs — and Blake2b ASICs exist, having been built for mining. At 8 bytes it is tens of millions of GPUs, past what is manufactured. For 6 bytes to require even a million GPUs the window would have to shrink to **1.15 ms** — nearly two orders of magnitude below a single gossip hop, and three below the window itself. No achievable dynamics rescue it.

Three qualifications, recorded so the margin is not overstated:

- **The attacker has a second race to win**, which the tables do not price. A ground transaction is useless unless it reaches a validator's mempool before that validator reconstructs, so the attacker races the tail of the proposal's own propagation from wherever they sit. This makes 6 bytes harder to attack than the raw grind cost suggests, without making it safe.
- **The damage is bounded at any size.** A won collision forces only a *local, provisional* reconstruction failure — recoverable through chain synchronisation, with no verdict recorded against `block_id` — and must hit many validators at once to affect liveness. This is a liveness nuisance, not a safety break.
- **But it is repeatable every slot.** Each proposal carries a fresh key and a fresh window, so an adversary who can win once can win continuously. At 6 bytes with ~1000 GPUs that is every slot; at 8 bytes it is never.

**7 bytes** is the honest middle if bandwidth later becomes the binding constraint: 2⁴⁶ grind, minutes at 100 GPUs — marginal against the window rather than trivially inside it — for 1,024 bytes saved. It still trades unconditional safety for window-conditional safety, and loses the native-width encoding, so it is not proposed here.

## Why an untargeted flood does no better

The intuitive objection is that an attacker need not aim at a particular reference: flood the mempool and hope *some* pair collides anywhere, as in a hash-flooding attack, and the birthday bound should apply. The arithmetic says otherwise. Among M mempool entries the expected colliding pairs is ≈ M²/2^(b+1) — quadratic, and the source of any birthday advantage — but a pair only matters if one member is *referenced*, which holds with probability ≈ 2N/M, and the product is (M²/2^(b+1))·(2N/M) = **N·M/2^b**: the quadratic term cancels exactly. Flooding buys a linear improvement, not a square-root one.

At M = 2³² the mempool holds a colliding pair with probability ≈ ½, yet the chance any such pair touches a reference is ≈ 2⁻²². One expected ambiguity needs M = 2⁶⁴/N = **2⁵⁴** resident transactions — the same 2⁵⁴ as the targeted grind, which is not a coincidence: both are cross-collisions between the attacker's set and the referenced set, and neither side can usefully be made to collide with itself.

**What a flood does cost is volume, not collisions** — and this is a genuine cost the keyed design introduces. Reconstruction rehashes the entire mempool once per proposal, so the work is linear in M whether or not a collision is found. Inflating a validator's mempool tenfold multiplies it tenfold: on validator-class hardware, a measured 0.66 s per proposal at M = 10⁶ becomes 6.6 s at 10⁷ single-core, or 2.4 s across four cores. No cryptographic work is required, and the full-hash layout this replaces had no rehash at all. Three things bound it, all outside this RFC: mempool admission control and fees limit M, the rehash parallelises near-perfectly across cores, and it runs only after signature and PoL verification so it sits behind a valid proposal.

**Honest-case cost, for completeness.** Chance ambiguity per validator per proposal is ≈ N·M/2^b: 2⁻³⁴ at 8 bytes against 2⁻¹⁸ at 6 bytes. Cryptarchia's slot length is 1 s and *f* = 1/30, so a proposal arrives every ~30 s; across a 10,000-validator network that is 1.05·10¹⁰ reconstructions a year, giving **≈0.6 occurrences per year at 8 bytes and ≈38,000 at 6**. (An earlier revision of this PR quoted 5 and 360,000, having assumed one proposal every few seconds.) Both are harmless — each is one reference with two candidates, settled by two `body_root` checks.

## Why a truncated Blake2b, and what it costs

The reference needs pseudorandomness under an unpredictable key (PRF security), not cryptographic collision resistance — the collision resistance of the *commitment* is carried entirely by `body_root` over full hashes. That is a weaker requirement than Blake2b supplies, and a keyed function specialised for short inputs would meet it several times faster. SipHash-2-4 is the obvious candidate: BIP-152 uses it for exactly this role, and it was designed against hash-flooding denial of service.

**This RFC uses Blake2b anyway, and accepts the difference.** Blake2b is already the block layer's hash. Reusing it keeps the construction to one primitive, adds no dependency, and lets an implementation use the hasher it already has instead of introducing a second one with its own vectors, review surface and supply chain.

All figures in this section come from the research repository, pinned to [`a49efb1`](https://github.com/logos-blockchain/research/commit/a49efb1c3987dbbcc2031d840ced8dfe2b26fbe8):

- **Report** — [SipHash-vs-Blake2b-Short-IDs.md](https://github.com/logos-blockchain/research/blob/a49efb1c3987dbbcc2031d840ced8dfe2b26fbe8/reports/block-proposal/SipHash-vs-Blake2b-Short-IDs.md)
- **Hash benchmark** — [tools/benchmarks/block-proposal/shortid](https://github.com/logos-blockchain/research/tree/a49efb1c3987dbbcc2031d840ced8dfe2b26fbe8/tools/benchmarks/block-proposal/shortid)
- **Reconstruction benchmark** — [tools/benchmarks/block-proposal/reconstruct](https://github.com/logos-blockchain/research/tree/a49efb1c3987dbbcc2031d840ced8dfe2b26fbe8/tools/benchmarks/block-proposal/reconstruct) (end to end; every phase executed, nothing estimated)

Both crates commit their `Cargo.lock`, so the figures reproduce against the exact `siphasher` 1.0.3 and `blake2` 0.10.6 that produced them.

The cost in question is the validator's per-proposal mempool rehash, which cannot be cached across blocks because the key changes every block. Benchmarked on 32-byte inputs with pure-Rust implementations, medians of 5 runs:

| Function | Pi 5, 1-core | Pi 5, 4-core | M4 Pro, 1-core | M4 Pro, 14-core |
| --- | ---: | ---: | ---: | ---: |
| **SipHash-2-4** | **33.8 ms** | **12.6 ms** | **11.5–11.8 ms** | **1.7 ms** |
| SipHash-1-3 | 21.9 ms | 7.3 ms | 6.4 ms | 1.0 ms |
| **Blake2b truncated to 8 B (chosen)** | **217 ms** | **54.5 ms** | **79–80 ms** | **9.7 ms** |
| Blake2bMac, 8-byte output | 426 ms | 106 ms | 158 ms | 20 ms |

Totals are for one pass over a real 10⁶-entry array (30 MB), **measured rather than extrapolated**. The ratio replicates across microarchitectures — SipHash beats the best Blake2b shape by **6.4× on Cortex-A76** and **6.8× on Apple M4** — which is the evidence that the gap is architectural (compression-block granularity) rather than an artifact of one CPU. The chosen row costs 217 ms on one Pi 5 core, 54 ms across four, which fits the budget below and is what makes the simplification affordable.

Two details of the Blake2b construction are normative rather than incidental, because getting either wrong changes the function:

- **The key is prefixed to the message, not passed to Blake2b's native keyed mode.** The prefix form fits the 12-byte tag, the 16-byte key and the 32-byte hash into a single 128-byte block; the native keyed mode spends an extra whole block on the padded key, which is why `Blake2bMac-8` costs almost exactly twice `trunc8` in the table. Prefixing is sound here because Blake2b is not length-extendable and both operands are fixed-length, so no two `(key, hash)` pairs share a preimage.
- **The digest is computed in full and truncated**, which is *not* the same function as a Blake2b configured to emit 8 bytes — the digest length is bound into Blake2b's parameter block. Interoperability requires saying which is meant.

- **The digest length is the one the block layer already fixes.** The spec writes `reference` and `reference_key` in terms of `hash`, which [Hash](https://github.com/logos-co/logos-lips/blob/master/docs/blockchain/raw/bedrock-v1.1-block-construction.md#hash) fixes at Blake2b with a 256-bit output, so no second parameterisation enters the construction. The benchmark above was run against Blake2b-512 truncated, over the 48 bytes of `key ‖ txhash` without the `REFERENCE_V1` tag. The spec's input is 60 bytes, still one compression block, so the timing is expected to carry over; it has not been measured again with the tag. The **test vectors do not** carry over: the benchmark crate and any implementation vectors must be regenerated with the tag at the 256-bit length.

The wire encoding follows: a reference is the leading 8 digest bytes carried verbatim (`8BYTE`), so no integer conversion or byte-order rule is needed.

## What reconstruction costs, end to end

The hash benchmark prices one primitive. A second benchmark measures the whole reconstruction step for real — genuine Blake2b Merkle roots over 1024 full transaction hashes, a real index build, a real combination search, nothing extrapolated. 10⁶ mempool, 1024 references; the M4 Pro figures are medians of 3 runs, the Pi 5 figures a contributed run.

**Phase A — rehash the mempool and index it by reference:**

| | 1-core | all cores |
| --- | ---: | ---: |
| **Raspberry Pi 5** (4 cores) | **652 ms** | **239 ms** (2.7×) |
| Apple M4 Pro (14 cores) | 132 ms | 13.3 ms (9.9×) |

**Phase B — the combination search**, swept to the cap so the cost of any alternative can be read off rather than argued:

| C | full, 1-core | full, 14-core | incremental, 1-core | incremental, 14-core | full, as % | incremental, same |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 0.08 ms | 0.08 ms | 0.08 ms | 0.08 ms | — | — |
| 8 | 0.67 ms | 0.19 ms | 0.09 ms | 0.18 ms | +1% | +0.1% |
| 32 | 2.66 ms | 0.53 ms | 0.14 ms | 0.25 ms | +2% | +0.1% |
| 64 | 5.50 ms | 0.87 ms | 0.19 ms | 0.27 ms | +4% | +0.1% |
| 128 | 11.0 ms | 1.54 ms | 0.31 ms | 0.30 ms | +8% | +0.2% |
| 256 | 22.1 ms | 2.79 ms | 0.56 ms | 0.32 ms | +17% | +0.4% |
| 512 | 43.7 ms | 5.33 ms | 1.02 ms | 0.40 ms | +33% | +0.8% |
| 1024 | 88.4 ms | 11.1 ms | 1.98 ms | 0.54 ms | +67% | +1.5% |
| 2048 | 178 ms | 20.2 ms | 3.95 ms | 0.71 ms | +135% | +3.0% |
| 4096 | 354 ms | 36.8 ms | 7.66 ms | 1.13 ms | +268% | +5.8% |
| **8192** (the cap) | **708 ms** | 74.3 ms | **15.4 ms** | **2.10 ms** | **+537%** | **+11.7%** |

The last two columns give the search as a share of a complete single-core reconstruction on the M4 Pro (~132 ms); on the Pi 5 the shares are roughly half these, its Phase A being proportionally larger. Both strategies are linear in C — the full one from 0.08 ms per assignment, the incremental one from ~1.9 µs — so the table is a straight lookup for any cap up to 8192.

Phase B is timed on the **exhaustive path** — the target is unmatchable, so all C assignments are evaluated under any enumeration order. Any search that matches is strictly cheaper. Correctness is asserted separately at every sweep point: the full, incremental and parallel strategies must each find the committed assignment and agree on which it is.

Four results follow:

- **The index, not the hash, is most of the rehash.** Phase A on a Pi 5 is 652 ms, of which the hash is 217 ms and building the index the remaining **435 ms — 67%**. On the M4 Pro the split is 52 ms of 132 ms, or 40%. The map degrades worse than the hash on a modest core: the Pi is **5.0×** slower than the M4 Pro at the combined step against **2.7×** at hashing alone. This is an upper bound — the fixture uses `HashMap<u64, Vec<u32>>`, which allocates per distinct reference, where a tuned implementation would not.
- **The incremental Merkle strategy is worth ~46×, holding across the whole range** (22× at 64, 45× at 1024, 46× at 8192) — so the divergence in the table is entirely in what the cap permits, not in the technique becoming more or less efficient. The benchmark enumerates in Gray code order so consecutive assignments differ in exactly one leaf, and each costs one leaf path recomputation.
- **Parallelising the search is counterproductive below C ≈ 8** — thread spawn costs more than the assignments — and only overtakes the serial incremental strategy past C ≈ 128. Implementations should thread Phase A, not Phase B.
- **Equivocation is the pressure point.** A complete reconstruction at the cap is 810 ms single-core on a Pi 5 (Phase C at E = 1; the 658 ms that Phase A + Phase B give omits the index teardown, see below) — four fifths of the one-second budget for a *single* proposal — so a handful of distinct reference keys exhausts it. Bounding the mempool rehash at one per (`slot`, `entropy_contribution`) pair is what caps it; see *What the key preimage excludes* below.

## Why the cap is 8192

`MAX_RECONSTRUCTION_COMBINATIONS = 8192` is chosen so a complete reconstruction stays under one second on validator-class hardware. On a Pi 5 with a 10⁶ mempool, exhausting it costs **250 ms across four cores**, 695 ms on one — Phase A + Phase B, which stop the clock before the index is dropped; the complete figure including teardown is 375 ms and 810 ms. An earlier revision used 64, a round number with no derivation; this one has one, and the extra headroom against ambiguity costs about 10 ms of the second.

That it can be set from a budget at all — rather than from a security argument — is itself the result. A cap of C survives ambiguity up to C combinations, so with two candidates per affected reference it takes k simultaneous collisions with 2^k > C. Chance gives k at once with probability ≈ λ^k/k! for λ ≈ N·M/2⁶⁴; an adversary manufacturing them pays the targeted 2⁶⁴/N once per collision:

| cap C | collisions to breach | chance, M = 10⁶ | chance, M = 10⁸ (100× flood) | adversary's cost |
| ---: | ---: | ---: | ---: | ---: |
| — (one ambiguity) | 1 | 2⁻³⁴ | 2⁻²⁷ | 2⁵⁴ |
| 8 | 4 | 2⁻¹⁴¹ | 2⁻¹¹⁴ | 2⁵⁶·⁰ |
| 128 | 8 | 2⁻²⁸⁸ | 2⁻²³⁵ | 2⁵⁷·⁰ |
| 1024 | 11 | 2⁻⁴⁰⁰ | 2⁻³²⁷ | 2⁵⁷·⁵ |
| **8192** (chosen) | **14** | **2⁻⁵¹³** | **2⁻⁴²⁰** | **2⁵⁷·⁸** |

The two rightmost columns move very differently, which is the useful result. Tolerance against chance improves by roughly 37 bits per additional collision demanded, while **the adversary's cost barely moves: 2⁵⁶ at a cap of 8 against 2⁵⁷·⁸ at 8192 — a factor of 3.5 across three orders of magnitude of C.** The asymmetry is structural: manufacturing collisions is *linear* in k, while the combinations they produce grow as 2^k.

So the cap is **not a meaningful security dial**, and an earlier revision of this PR was wrong to call it one. Every value in the range is out of reach — 2⁵⁶ transaction hashes inside a 1.5 s window is as infeasible as 2⁵⁸ — so no attainable choice makes an adversary's task harder in a way that matters. What the cap decides is how much honest ambiguity a validator tolerates and how much work it does before giving up: both performance questions, which is why it is set from the budget.

**Meeting the budget at that bound depends on the search strategy**, which the spec leaves to implementations ([Details §3](#3-bounded-ambiguity-reconstruction-block-construction)). Keeping the Merkle tree between assignments costs one leaf path per combination; rebuilding it each time costs **2.5 s single-core — two and a half budgets** — and fits only when threaded. Neither choice affects which proposals are accepted: every strategy reaches the same verdict against the same `body_root`, and a validator too slow to finish fails locally and provisionally, exactly as one missing a transaction does.

**The budget constrains mempool size far more tightly than it constrains the cap**, which is the more useful half of the result. Across four cores, exhausting the bound costs ~10 ms while rehashing the mempool costs 240 ms at M = 10⁶ and consumes the whole budget near **M = 4·10⁶**. Mempool size dominates by roughly 25:1, so a node under pressure recovers the budget by threading, by a faster reference function, or by bounding M — not by lowering the cap, which is not where the time goes.

## Why a mempool must be unique by transaction hash

The cap is only a bound on *work* if the candidate sets it multiplies are bounded by collisions. Review of the merged text found they are not, unless the mempool enforces a property nothing in the specifications states.

`mantle_txhash` covers the `MantleTx`, not the proofs or signatures attached to it, and Groth16 proofs are re-randomisable — the same property that forced `proof` out of the key preimage, established here by re-randomising the test vector at `zk/circuits/resources/tests/pol/`. So an attacker can take any transaction already in flight, re-randomise its op proofs, and produce unlimited *distinct, individually valid* `SignedMantleTx` values that all share one `mantle_txhash` and therefore one reference.

If a mempool admits them, the damage is not ambiguity — every such assignment reproduces the same `body_root`, because the Merkle leaves are transaction hashes — but the guard in front of the search:

```python
if product(len(c) for c in candidates) > MAX_RECONSTRUCTION_COMBINATIONS:
    return None
```

8,193 re-randomised copies of a single *referenced* transaction push the product past the cap, and the validator declines to reconstruct a perfectly genuine proposal before trying anything. The cost to the attacker is a few group operations per copy: no grinding, no 2⁵⁴, nothing the length of the reference defends against. Repeated across validators it is a censorship attack on whatever block references that transaction.

The fix is one sentence in **Reference Resolution**: a mempool holds at most one transaction per `mantle_txhash`. This is what any implementation would do anyway — it is the natural dedup key, and admitting the same transaction twice is pointless for the second submitter — but the reconstruction argument depends on it, so it is stated where it is needed rather than assumed. With it, a candidate set can only be enlarged by a genuine reference collision, which is what the rest of this section prices.

## Held in reserve: SipHash-2-4

SipHash-2-4 remains the faster choice by 6.4× on the hash itself and is recorded here as the known optimisation to take if the rehash becomes the constraint. Swapping to it later is deliberately contained: it changes only `reference`, a leaf of the construction, and alters **no size, no encoding, and no validation rule** — so it needs no re-analysis of the security argument, which depends on the key being unpredictable and on the reference being 64 bits, not on which function produces it.

The Pi 5 measurement tempers what it would buy, sharply. Two thirds of Phase A is the index rather than the hash on that hardware, so replacing the hash is worth about **1.39× on the phase**, not 6.4× (2.06× on the M4 Pro). Its real value is therefore not latency but headroom: it is the lever that raises the sustainable mempool ceiling if M ever needs to exceed ~4·10⁶ on validator-class hardware.

## What the key preimage excludes, and why

Two omissions from the preimage are load-bearing.

**`body_root`, because including it would be circular**: `body_root` commits to the transaction selection, the selection depends on the references, and the references depend on the key. Restricting the preimage to fields fixed before selection begins breaks the loop while keeping every input inside the signed header.

**The Groth16 `proof`, because including it would make the key grindable.** An earlier revision of this PR absorbed the whole `proof_of_leadership`. Review established — by re-randomising the test vector at `zk/circuits/resources/tests/pol/` and confirming `lb_groth16::groth16_verify` still accepts it, all nine public inputs unchanged — that Groth16 proofs are re-randomisable: from a valid (A, B, C) one derives another valid proof of the same statement with no witness and no re-proving. A leader could therefore mint unlimited distinct keys for one slot at roughly 0.5 ms each, and unlimited `block_id` values with them, each obliging every validator to repeat a rehash costing **652 ms on a Pi 5** (810 ms for a complete reconstruction) — an amplification of about 1300× per validator, across the whole network. The claim that "each distinct `block_id` triggers at most one rehash" was true but bounded nothing.

The key now takes **`leader_key` and `entropy_contribution`**, which are *public inputs* to the proof of leadership. Altering either changes the statement and so demands a genuinely fresh proof, where re-randomisation is by definition the operation that leaves the statement alone. All three properties the design needs survive: both fields sit in the signed header, both are unknowable before broadcast, and both are fixed before selection.

**The equivocation picture is better than before the fix, but not as good as an earlier revision of this PR claimed.** That revision said every variant a leader mints within its slot shares a key, so a validator could cache the reference index against the key and pay one rehash per leader. Review of the merged text found this false. The key is one per (`parent_block`, `slot`, `leader_key`), and a leader controls two of those three: it can build on any parent in its block tree, and it can prove leadership again under a fresh one-time `leader_key` — a public input, so a genuinely fresh Groth16 proof, but one it can precompute because it knows its winning slots in advance. Every such variant carries a distinct key and no cache reaches across them.

What the cache does cover is still worth having: **every field of the key preimage is signed**, so a third party tampering with a copy cannot change its key. All tampered copies of one proposal — the cheap attack, since `references` is unauthenticated — share an index between them. Phase C of the reconstruction benchmark measures the sharing rather than assuming it, with the reuse asserted *correct* (every variant must still resolve to its own committed assignment from the single index) and not merely faster:

| variants | Pi 5 rebuilt, 1-core | Pi 5 rebuilt, 4-core | Pi 5 **shared**, 1-core | Pi 5 **shared**, 4-core |
| ---: | ---: | ---: | ---: | ---: |
| 1 | 810 ms | 375 ms | 815 ms | 375 ms |
| 3 | 2431 ms | 1131 ms | **812 ms** | **376 ms** |
| 8 | 6505 ms | 3012 ms | **815 ms** | **375 ms** |
| 16 | **12,959 ms** | 6018 ms | **817 ms** | **376 ms** |

Linear against flat. Sixteen copies cost **13 seconds** rebuilt and 0.82 s shared, a factor of 15.9. (M4 Pro, for reference: 2415 ms against 154 ms at E = 16.)

**`MAX_RECONSTRUCTIONS_PER_SLOT = 3` is withdrawn, and a tighter bound replaces it.** It bounded the wrong thing — reconstructions rather than rehashes — at a value its own measurements do not support: three *differently keyed* variants cost 2431 ms single-core and 1131 ms across four cores, over the one-second budget on any core count, and no cache reduces them. The invariant a leader cannot vary is `entropy_contribution`: it is derived in-circuit as hash(`NONCE_CONTRIB_V1` ‖ *sl* ‖ *noteID* ‖ *sk*), so it is fixed by the winning note and the slot, identical in every proposal one lottery win can produce, and it sits in the signed header where a validator reads it before spending anything. The spec now requires a validator to **rehash its mempool at most once per (`slot`, `entropy_contribution`) pair**. A second reference key under one value can only come from that leader equivocating, so this costs an honest proposer nothing, and it makes the rehash work of a slot proportional to the lottery wins in it — which the difficulty already controls — rather than to the proposals received.

A leader can know its own winning slots in advance and therefore its own future keys, and could grind collisions under them at birthday cost. This is harmless: a key is used only by its own proposal, so the only block such a leader can make unreconstructible is its own, which achieves exactly what not proposing achieves. `MAX_RECONSTRUCTION_COMBINATIONS` is what keeps this a self-inflicted denial of service rather than a validator-CPU attack, by capping the search a malicious leader can impose.

## Effect on transactions carried over Blend

Payload Formatting 1.2.0 requires a transaction carried over the Blend network to fit `Max_Body_Length` once encoded, and the Blend Protocol does not send one that does not fit. This RFC lowers `Max_Body_Length` from 18192 to 10000 bytes, so the largest transaction a node can send over Blend shrinks by the same amount. Master added the rule after this RFC was written.

> **TODO (author):** state whether 10000 bytes is enough for the transactions Blend must carry, or decouple the transaction bound from the proposal size.

# Details

## 1. Keyed references (Block Construction)

**References** changes from a truncation of the transaction hash to a keyed function of it. `REFERENCE_PREFIX_LENGTH` and the `prefix` helper are removed. `REFERENCE_LENGTH`, `REFERENCE_KEY_LENGTH` and the key derivation replace them.

```diff
-REFERENCE_PREFIX_LENGTH = 16   # bytes
-
-def prefix(hash_input: bytes, length: int) -> bytes:
-    return hash_input[:length]
+REFERENCE_LENGTH = 8                  # bytes retained from the digest
+REFERENCE_KEY_LENGTH = 16             # bytes retained for the key
+
+def reference_key(header) -> bytes:                       # REFERENCE_KEY_LENGTH bytes
+    pol = header.proof_of_leadership
+    return hash(b"REFKEY_V1",
+                encode(header.parent_block),              # 32 bytes
+                encode(header.slot),                      # UINT64, little-endian
+                encode(pol.leader_key),                   # 32 bytes
+                encode(pol.entropy_contribution)          # 32 bytes
+                )[:REFERENCE_KEY_LENGTH]
+
+def reference(key: bytes, tx) -> bytes:                   # key is REFERENCE_KEY_LENGTH bytes
+    return hash(b"REFERENCE_V1", key, mantle_txhash(tx))[:REFERENCE_LENGTH]
```

Both functions slice the 32-byte digest of `hash`. The tag and the key are prefixed to the hash input. Blake2b's native keyed mode must not be used.

The key is not carried in the proposal. Every node computes it from the header, and `signature` and `block_id` cover every field of its preimage.

A reference is the leading `REFERENCE_LENGTH` digest bytes, carried as a byte string. Only the width of the terminal changes:

```diff
-Reference         = 16BYTE          ; REFERENCE_PREFIX_LENGTH bytes
+Reference         = 8BYTE           ; REFERENCE_LENGTH digest bytes
```

The **Hash** section gains one sentence: throughout the document, `hash` is Blake2b at the 256-bit output length.

## 2. Builder-side collision pre-check (Block Construction)

Construction step 3 now derives the key and the references. The note that no collision avoidance is needed at selection time is removed.

```diff
-references: list[bytes] = [prefix(mantle_txhash(tx), REFERENCE_PREFIX_LENGTH)
-                           for tx in mempool_transactions]
+key = reference_key(header)      # its preimage fields are all set by step 1
+references: list[bytes] = [reference(key, tx) for tx in mempool_transactions]
```

Two rules attach:

- **MUST**: the selection contains no two transactions with the same reference. On a duplicate, the builder drops or replaces one of the pair, restores the sequence validity that step 2 requires, and recomputes `references`. Under an honest key this fires with probability ≈ N²/2⁶⁵, which is 2⁻⁴⁵ at `MAX_BLOCK_TXS`. The rule is what lets the decoder in §4 treat a duplicate as tampering.
- **SHOULD**: the builder avoids selecting a transaction whose reference collides with that of any other transaction in its own mempool. §3 resolves the collisions that remain.

## 3. Bounded-ambiguity reconstruction (Block Construction)

**Reference Resolution** is rewritten. Resolution begins with the rehash: the validator computes the reference of every mempool transaction under the proposal's key and indexes the mempool by the result.

```python
MAX_RECONSTRUCTION_COMBINATIONS = 8192

def reference_index(key, mempool):               # cached per key; see Binding of the reference list
    index = {}                                   # reference -> local transactions
    for tx in mempool:
        index.setdefault(reference(key, tx), []).append(tx)
    return index

def resolve_candidates(proposal, mempool):
    index = reference_index(reference_key(proposal.header), mempool)
    return [index.get(r, []) for r in proposal.references]
```

Each entry of `references` then has one candidate, none (the transaction is absent locally), or several (two local transactions with the same reference). A bounded search resolves the last case:

```python
def reconstruct(proposal, candidates):
    if any(len(c) == 0 for c in candidates):
        return None            # missing transaction: not reconstructible here
    if product(len(c) for c in candidates) > MAX_RECONSTRUCTION_COMBINATIONS:
        return None            # ambiguity beyond the bound: not reconstructible here
    for assignment in cartesian_product(candidates):
        if body_root(proposal.uncle_headers, assignment) == proposal.header.body_root:
            return assignment  # the committed selection; unique, see below
    return None                # no assignment matches: corrupted or malformed
```

The spec states four properties:

- **A mempool must hold at most one transaction per `mantle_txhash`.** Which received encoding it keeps is not constrained. See [Why a mempool must be unique by transaction hash](#why-a-mempool-must-be-unique-by-transaction-hash).
- **Candidate sets are disjoint.** The entries of `references` are pairwise distinct (§4), and a transaction has exactly one reference under a key, so the search is an independent choice per entry.
- **At most one assignment can match.** Two assignments differ in at least one full transaction hash and `body_root` binds them all, so the order of enumeration does not matter.
- **The bound is checked before the search.** The product runs over up to `MAX_BLOCK_TXS` factors and must not overflow: stop multiplying as soon as the bound is exceeded.

The search strategy is left to implementations. It changes no verdict. The measurements are in [What reconstruction costs, end to end](#what-reconstruction-costs-end-to-end).

Three outcomes are properties of the validator and not of the block: a reference with no local candidate, a combination count above the bound, and a rehash bound already spent (§5). The validator rejects the proposal, does not build on it, and must not record the outcome as a verdict on `block_id`.

## 4. Decode-time rejection of duplicate references (Block Construction)

A decoder must reject a `references` list that contains the same entry twice, alongside the existing `MAX_BLOCK_TXS` bound. The MUST of §2 guarantees that an honest proposal carries no duplicate. Validation step 1 gains the rule: the entries must be pairwise distinct. Like every check on bytes outside the header, a failure discards the received copy and records nothing against `block_id`.

## 5. Index cache and rehash bound (Block Construction)

**Binding of the reference list** gains a third rule:

- A validator must cache the reference index against the reference key and reuse it for every copy that carries that key.
- A validator must not rehash its mempool more than once per (`slot`, `entropy_contribution`) pair.
- A proposal whose key differs from the one already indexed for its pair is treated as a failure to reconstruct.
- A transaction admitted to the mempool while an index is held is added to that index, at one `reference` evaluation.
- A validator may discard an index once it has accepted a copy that carries its key. A validator that discards it earlier treats later copies under that key as arriving with the rehash bound spent.

The second existing rule is strengthened: reconstruction **must** follow signature and proof-of-leadership verification, where the text said "should".

**Block Proposal Validation** follows. Step 4 names the reference key and the bounded search. The closing paragraph gains one rule: steps 5 and 6 run only after `header.body_root` has confirmed their operands, and their failures are judged as for a block received in full through chain synchronisation.

## 6. Security argument (Block Construction, Annex)

The annex **Prefix length and collision resistance** is replaced by **Why the reference is 8 bytes**. It derives `REFERENCE_LENGTH` in four paragraphs:

1. Before broadcast, nobody but the leader can evaluate the key, so collisions can be neither found nor planted in advance.
2. After broadcast, only collisions with the N references the proposal carries matter. That is a targeted search of 2⁶⁴/N attempts: 2⁵⁴ transaction hashes at `MAX_BLOCK_TXS`, and 2³⁸ at six bytes.
3. A leader that grinds collisions under its own key can only sabotage its own proposal, and the search it imposes is capped at `MAX_RECONSTRUCTION_COMBINATIONS`.
4. By chance a validator holding M transactions expects ≈ N·M/2⁶⁴ ambiguous references per proposal, so exceeding the cap takes fourteen collisions at once.

The benchmark figures, the propagation window, the flood argument, the cap analysis and the SipHash comparison are in [Discussion](#discussion).

## 7. Derived sizes

- **Block Construction**: `References` is `2 + 8n` bytes, at most 8,194. `Proposal` is 364 to 10,000 bytes.
- **Payload Formatting**: `Max_Body_Length` 18192 → 10000. A transaction carried over the Blend network must fit `Max_Body_Length`, so that bound falls with it. See [Effect on transactions carried over Blend](#effect-on-transactions-carried-over-blend).
- **Message Formatting**: no formula change. `Max_Payload_Length = Max_Body_Length + 3` gives 10003.
- **Blend Protocol**: encapsulation overhead recomputed against `Max_Payload_Length`: `1123 / 10003 ≈ 11.2%` (was ≈ 6.2% over 18195 bytes). Informational. The two receiver traffic figures computed from the encapsulated message follow: 124 messages of 11126 bytes are 1.4 MB/s (was 2.4 MB/s at 19318 bytes), and one message takes 0.09 s over a 1 Mbit/s link (was 0.15 s). `T_E` stays one round.

## Chores

- Message Formatting: removed the sentence that explains why `Max_Payload_Length` is stated as a derived value.
- Block Construction: the size comment of `Block.uncle_headers` uses the notation of `Proposal`, `1 + u * 361`.
- Block Construction, Payload Formatting: the lines this RFC changes no longer use em-dashes.

# Implementation

- [ ]  Add a keyed reference helper over the **existing** `Hasher`: `reference(key, tx) = hash("REFERENCE_V1" ‖ key ‖ mantle_txhash(tx))[..8]`, where `hash` is the block layer's Blake2b at its 256-bit output length, and `REFERENCE_LENGTH = 8`. Replaces `REFERENCE_PREFIX_BYTES` and the prefix helper. No new dependency; do **not** use Blake2b's keyed (MAC) mode, and truncate the full digest rather than configuring an 8-byte output — both are different functions.
- [ ]  Implement `reference_key`: `hash("REFKEY_V1", parent_block, slot, encode(leader_key), encode(entropy_contribution))`, first 16 bytes. Assert the preimage excludes both `body_root` **and** the Groth16 `proof` — including the proof would make the key grindable by re-randomisation.
- [ ]  Enforce that the mempool holds at most one entry per `mantle_txhash`, and add a test that a re-randomised duplicate of an admitted transaction is rejected at admission rather than reaching a candidate set.
- [ ]  Cache the reference index against the reference key, and bound the mempool rehash at **one per (`slot`, `entropy_contribution`) pair**. Tampered copies of one proposal share a key and must reuse the index; a second key under one `entropy_contribution` is equivocation and must not buy a second rehash. (Replaces `MAX_RECONSTRUCTIONS_PER_SLOT`, which bounded reconstructions rather than rehashes and did not fit the budget at its own value.)
- [ ]  Maintain a held index: add each transaction admitted to the mempool while the index is held, keep the index until a copy under its key is accepted, and treat copies under a key whose index was dropped earlier as arriving with the rehash bound spent.
- [ ]  Change the proposal reference type to an 8-byte array and update the canonical encoding to emit/parse it as `8BYTE` (verbatim digest bytes; an internal `u64` map key is an implementation choice, not a wire concern).
- [ ]  Proposal construction: derive the key before transaction selection, compute references during selection, enforce the duplicate-free MUST, and apply the own-mempool-collision SHOULD.
- [ ]  Reference resolution: build the per-proposal reference index over the mempool, form candidate sets, enforce `MAX_RECONSTRUCTION_COMBINATIONS = 8192` **before** enumerating — computing the product without overflow, over up to `MAX_BLOCK_TXS` factors — and verify assignments against `body_root`, with incremental Merkle recomputation if the budget requires it.
- [ ]  Classify cap-exceeded, missing-transaction and rehash-bound-spent failures as local and provisional — no verdict recorded against `block_id` — consistent with the existing reconstruction-failure handling.
- [ ]  Reject duplicate references at decode time, on every ingress path, before allocation or mempool lookup.
- [ ]  Update `Max_Body_Length` to 10000; confirm `Max_Payload_Length` derives to 10003 with no separate constant.
- [ ]  Regenerate the reference test vectors with the `REFERENCE_V1` tag at the 256-bit digest length; the benchmark crate was run against Blake2b-512 truncated over `key ‖ txhash`, and its outputs do not carry over.
- [ ]  Add or extend tests / test vectors: key-derivation vectors; reference vectors (including one pinning prefix-keying against MAC mode, and truncation against an 8-byte-configured digest); codec round-trip for `8BYTE` references; rejection of duplicate references and of over-large counts; **a proposal with a forced two-candidate reference**; **a proposal that breaches `MAX_RECONSTRUCTION_COMBINATIONS`**. The last two will not occur in production at 8 bytes (≈0.6 network-wide per year), so they must be constructed deliberately.
- [ ]  Verify the implementation matches this specification (proposal size = 364..10,000 bytes; key derived, never carried; reconstruction accepts iff some assignment reproduces `body_root` within the bound).

# Affected Specifications

| Specification | Status | Note |
| --- | --- | --- |
| [Block Construction, Validation and Execution](../bedrock-v1.1-block-construction.md) | Modified | Revision 1.4.0: keyed references, key derivation, builder pre-check, bounded reconstruction, index cache and rehash bound, duplicate rejection, annex |
| [Payload Formatting](../payload-formatting.md) | Modified | Revision 1.2.1: `Max_Body_Length` 18192 → 10000 |
| [Message Formatting](../message-formatting.md) | Modified | Revision 1.0.3: derived value 10003, no formula change |
| [Blend Protocol](../blend-protocol.md) | Modified | Revision 1.8.2: encapsulation overhead ≈ 11.2%, receiver traffic figures |
