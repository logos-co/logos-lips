# [RFC] Cryptarchia: Measure the bootstrap fork choice density over s_gen

**Motivation and proposal:** [PR #574](https://github.com/logos-co/logos-lips/pull/574)

## Change log

| **Revision** | **Description** | **Date** |
| --- | --- | --- |
| v1 | Initial RFC | 2026-12-01 |
| v2 | The `s_gen` Notation row of Cryptarchia points to its definition in the Fork Choice Rule, with no formula or rationale of its own; the 1.5.4 row loses its final period; Discussion states that `s` bounds how many slots back the latest immutable block lies and that the note under Chain Maintenance says which rule takes `s_gen`; the test task points at the existing `test_fork_choice` | 2026-12-01 |

## Reviewer Orientation

Read the PR's Motivation first.

| # | Priority | Document / Change | What to look for |
| --- | --- | --- | --- |
| 1 | Critical | **Start here**: [Chain Maintenance passes `s_gen`](#1-chain-maintenance-passes-s_gen-to-the-fork-choice-rule) in [Cryptarchia](#affected-specifications) | the window the fork choice receives, and the new `s_gen` row of the notation |
| 2 | Medium | [`density` counts over `s_gen`](#2-density-counts-the-blocks-of-the-s_gen-slots-after-the-divergence) in [Fork Choice Rule](#affected-specifications) | the window named in the definition matches its signature and `bootstrap_fork_choice` |

# Discussion

## One window, `s_gen`

The Bootstrap rule compares two forks that diverged more than `k` blocks deep by their density right after the divergence. That is the period where the honest chain is denser than a long range fork: the attacker starts with little stake and its lottery difficulty only falls at the epoch transitions of its own branch ([The Long Range Attack](../fork-choice.md#the-long-range-attack)). `s_gen = ⌊k/(4f)⌋`, 16200 slots at `k = 2160` and `f = 1/30` (4h30m), is the window of Theorem 2 of Ouroboros Genesis, which the [Fork Choice Rule](../fork-choice.md#definitions) cites. The slot security parameter `s = 3⌊k/f⌋`, 194400 slots, is the window in which `k` blocks are produced with high probability; it sets the epoch phases and bounds how many slots back the latest immutable block lies, and has no role in the density check.

The node settles the choice. `State::fork_choice` in `consensus/cryptarchia-engine/src/lib.rs` runs `maxvalid_bg` with `(k, s_gen)` while bootstrapping and `maxvalid_mc` with `k` alone once online. `maxvalid_bg` takes the slot of the lowest common ancestor plus `s_gen`, walks each branch back to its last block at or before that slot (`walk_back_before`), and compares the lengths of the two blocks it reaches, which is the number of blocks each branch has in the `s_gen` slots after the divergence. `Config::s_gen` in `consensus/cryptarchia-engine/src/config.rs` computes `⌊k/(4f)⌋` in integers (`genesis_density_window`), and the deployment configuration refuses a `k` and `f` for which it holds no slot.

The cost: the specification names two windows, `s` and `s_gen`, in the same table, and a reader must keep the slot security parameter out of the fork choice. The note under Chain Maintenance says which rule takes `s_gen`.

# Details

## 1. Chain Maintenance passes `s_gen` to the fork choice rule

In [Chain Maintenance](../cryptarchia-protocol.md#chain-maintenance) of Cryptarchia, `on_block` calls the fork choice rule with `s_gen`:

```diff
-c_loc' := fork_choice(c_loc, F_T', k, s)       if parent(B) != c_loc
+c_loc' := fork_choice(c_loc, F_T', k, s_gen)   if parent(B) != c_loc
```

A note under it says that `fork_choice` is the fork choice rule in use: the [Bootstrap Fork Choice Rule](../fork-choice.md#bootstrap-fork-choice-rule) takes `k` and `s_gen`, the [Online Fork Choice Rule](../fork-choice.md#online-fork-choice-rule) takes `k` alone. The note above it compares each fork with `c_loc` under the `k` and `s_gen` of the era of the slot of their common ancestor ([Era of Chain Data](../bedrock-eras.md#era-of-chain-data)).

[Notation](../cryptarchia-protocol.md#notation) gains a row after `s` that names `s_gen` and points to its one definition, in [Definitions](../fork-choice.md#definitions) of the Fork Choice Rule:

| Symbol | Name | Description | Value |
| --- | --- | --- | --- |
| `s_gen` | density check slot window | The density check slot window of the [Bootstrap Fork Choice Rule](../fork-choice.md#bootstrap-fork-choice-rule), defined in [Definitions](../fork-choice.md#definitions). | [Definitions](../fork-choice.md#definitions) |

The name follows the Density Check Slot Window of [Bootstrapping & Synchronization](../cryptarchia-bootstr-sync.md#constants). The Cryptarchia revision is 1.5.4.

## 2. `density` counts the blocks of the `s_gen` slots after the divergence

In [Definitions](../fork-choice.md#definitions) of the Fork Choice Rule, `density(b_i, d, s_gen)` returns the number of blocks produced in the `s_gen` slots following block `b_{i-d}`, and the footnote bounds the interval at the last block whose slot is at most `s_gen` slots after `sl_t`. On the base branch these two places name `s`, while the signature, the diagram caption and `bootstrap_fork_choice` name `s_gen`. The Fork Choice Rule revision is 1.1.2.

# Implementation

- [ ] No implementation change: `maxvalid_bg` in `consensus/cryptarchia-engine/src/lib.rs` measures density over `Config::s_gen`.
- [ ] Check that `test_fork_choice` in `consensus/cryptarchia-engine/src/lib.rs` keeps the fork denser over the `s_gen` slots after the divergence against a fork denser over a wider window.
- [ ] Verify the implementation matches this specification.

# Affected Specifications

| Specification | Status | Note |
| --- | --- | --- |
| [Cryptarchia](../cryptarchia-protocol.md) | Modified | Revision 1.5.4 |
| [Cryptarchia Fork Choice Rule](../fork-choice.md) | Modified | Revision 1.1.2 |
