# [RFC] Cryptarchia: Define the nonce of the Genesis block

**Motivation and proposal:** [PR #562](https://github.com/logos-co/logos-lips/pull/562)

## Change log

| **Revision** | **Description** | **Date** |
| --- | --- | --- |
| v1 | Initial RFC | 2026-12-01 |
| v2 | Removed the Compatibility subsection and the repeated Genesis nonce from the `epoch_nonce_at_slot` definition; stated the notation positively; Implementation holds a test pinning the Genesis root of the nonce chain and a verification task | 2026-12-01 |

## Reviewer Orientation

Read the PR's Motivation first. The rule lives in the Cryptarchia Protocol; the Genesis Block only points to it.

| # | Priority | Document / Change | What to look for |
| --- | --- | --- | --- |
| 1 | Critical | **Start here**: [Cryptarchia Protocol](#affected-specifications), [the nonce of the Genesis block](#1-the-nonce-of-the-genesis-block) | the first block after Genesis hashes $`\eta_\text{GENESIS}`$ as $`\eta_{\mathrm{parent}}`$; the Genesis header adds no entropy |
| 2 | Critical | [Cryptarchia Protocol](#affected-specifications), [`epoch_nonce_at_slot`](#2-epoch_nonce_at_slot-counts-the-genesis-block) | the Genesis block counts as the last block before the snapshot slot when no other block precedes it |
| 3 | Low | [Genesis Block](#affected-specifications), [Initial Epoch State](#3-the-genesis-block-points-to-the-rule) | skim: one sentence and a link |

# Discussion

## The nonce of the Genesis block is the ceremony value

The Genesis block takes `genesis_epoch_nonce` as its nonce, and the derivation $`\eta_B = \mathrm{zkHASH}(D_{\mathrm{epoch}} \| \eta_{\mathrm{parent}} \| \rho_{\mathrm{LEAD}} \| \mathrm{Fr}(sl))`$ applies from the first block after Genesis on. Three reasons settle it:

- The Genesis header is not processed ([Initializing Bedrock](../bedrock-genesis-block.md#initializing-bedrock)). Its `entropy_contribution` of `0` comes from a stubbed proof that no leader produced, so it carries no randomness to add.
- One value then serves both the lottery of epoch 0 and the root of the nonce chain, so a node needs nothing beyond the Genesis block to derive every later nonce.
- The reference node does exactly this. `CryptarchiaLedger` builds the Genesis state in `from_commitments` (`ledger/src/cryptarchia/mod.rs`), setting the running `nonce`, the `epoch_state` nonce of epoch 0 and the `next_epoch_state` nonce of epoch 1 all to `GenesisParameters::epoch_nonce`. The node builds that state from the Genesis transaction alone (`LedgerState::from_genesis_tx` in `ledger/src/lib.rs`, called from `genesis_ledger_state` in `nodes/node/binary/src/config/deployment/mod.rs`). It never passes the Genesis header through `try_apply_header`, so `update_nonce` first runs on the block after Genesis, hashing `EPOCH_NONCE_V1`, the Genesis nonce, the entropy of that block and its slot.

The Genesis block carries the value: it is the `genesis_epoch_nonce` of the Cryptarchia inscription, a field element encoded on 32 bytes, little-endian and below $`p`$ ([Cryptarchia Parameters](../bedrock-genesis-block.md#cryptarchia-parameters)). The node decodes it into `GenesisParameters::epoch_nonce` (`core/src/mantle/transactions/genesis_tx.rs`). The genesis tooling computes it by hashing the entropy sources of the [Epoch Nonce Ceremony](../bedrock-genesis-block.md#epoch-nonce-ceremony) with the zk hasher (`tools/blockchain-tools/src/genesis/inscription.rs`).

$`\eta_B`$ is the nonce of a block and $`\eta^{ep}`$ the epoch nonce of an epoch; $`\eta_\text{GENESIS}`$ is the value of both at Genesis.

## The Genesis block can be the snapshot block

If no block falls in the first $`6\lfloor k/f \rfloor`$ slots of epoch 0, the last block before the snapshot slot is the Genesis block, and epoch 1 takes $`\eta_\text{GENESIS}`$ as its nonce. The node behaves this way: `next_epoch_state` starts with the Genesis nonce, and `EpochState::update_from_ledger` copies the running nonce of the parent state while the slot of that state is below `nonce_snapshot`. The Genesis state has slot `0`, so it is always below the snapshot slot.

# Details

## 1. The nonce of the Genesis block

[Epoch Nonce](../cryptarchia-protocol.md#epoch-nonce) gains a paragraph after the derivation of $`\eta_B`$:

```diff
+The nonce of the Genesis block is η_GENESIS, the genesis_epoch_nonce field
+element the Genesis block carries in its Cryptarchia Parameters, and the
+derivation above starts with the first block after Genesis, whose η_parent is
+η_GENESIS. The Genesis block has no parent, and its header is not processed
+(Initializing Bedrock), so its entropy_contribution of 0 is not hashed into any
+nonce. The randomness of the nonces thus starts from the Epoch Nonce Ceremony,
+and every later block adds the entropy of its leader.
```

The sentence on the nonce used in the next epoch counts the Genesis block among the blocks:

```diff
-The epoch nonce used in the next epoch is η_B' where B' is the last block before
-the start of the "Lottery Constants Finalization" phase in the epoch schedule.
+The epoch nonce used in the next epoch is η_B' where B' is the last block, the
+Genesis block included, before the start of the "Lottery Constants
+Finalization" phase in the epoch schedule.
```

## 2. `epoch_nonce_at_slot` counts the Genesis block

The [Epoch State Pseudocode](../cryptarchia-protocol.md#epoch-state-pseudocode) defines the function it calls, next to the definition of `eligible_root_at_slot`:

```diff
 η^ep := epoch_nonce_at_slot(sl_{ep-1} + floor(6 k/f), tip)
+
+> epoch_nonce_at_slot(sl, tip) is the nonce η_B of the last block B of the chain
+> of tip with a slot below sl, the Genesis block included (Epoch Nonce).
```

The Cryptarchia Protocol revision is 1.3.3.

## 3. The Genesis Block points to the rule

[Initial Epoch State](../bedrock-genesis-block.md#initial-epoch-state), item 1, says the same value is the nonce of the Genesis block, from which the first block after Genesis derives its own, and links to [Epoch Nonce](../cryptarchia-protocol.md#epoch-nonce). The Genesis Block revision is 1.4.1.

# Implementation

- [ ] Add a ledger test: the nonce of the first block after Genesis is `zkHASH(EPOCH_NONCE_V1 || genesis_epoch_nonce || entropy || Fr(slot))`, and with no block in the first `6 floor(k/f)` slots of epoch 0 the nonce of epoch 1 is `genesis_epoch_nonce` (`ledger/src/cryptarchia/mod.rs`).
- [ ] Verify the implementation matches this specification.

# Affected Specifications

| Specification | Status | Note |
| --- | --- | --- |
| [Cryptarchia Protocol](../cryptarchia-protocol.md) | Modified | Revision 1.3.3 |
| [Genesis Block](../bedrock-genesis-block.md) | Modified | Revision 1.4.1 |
