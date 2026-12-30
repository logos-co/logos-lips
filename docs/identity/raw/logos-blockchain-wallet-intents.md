# LOGOS-BLOCKCHAIN-WALLET-INTENTS

| Field | Value |
| --- | --- |
| Name | Logos Blockchain Wallet Intents |
| Status | raw |
| Type | RFC |
| Category | Standards Track |
| Tags | wallet, intents, provider sdk, logos blockchain, mantle, channels, basecamp |
| Editor | Corey Petty <corey@logos.co> |
| Contributors | |

## Abstract

This document is the Logos blockchain wallet profile of [ACTION-INTENTS](action-intents.md). It
defines the intents through which an app asks the person's Logos blockchain wallet to share an
address, send a payment, or deposit into a zone's channel (funding an account on a Logos Execution
Zone), and how the blockchain intents that ship in Logos Basecamp adopt the envelope.

The chain is changing under it. Released nodes run a ledger whose notes name their values and
owners; the current [Mantle specification][mantle] defines a private ledger that hides them, and no
release implements it yet. This profile specifies the intents once, and gives the disclosure for
both ledgers, the first marked transitional.

## Motivation

Logos Basecamp's blockchain app provides two intents: one shares a receive address, and one opens
the app's Bridge page to deposit into a zone. A payment is a module call to the node. A wallet for
a zone that needs to fund an account from the chain, or an app that pays on the chain, has no
binding request to make, and the deposit's hand-off answers before anything is sent.

## Scope

In scope: the intents below.

Out of scope:

- **Reads** (balances, notes, a transaction's state): module calls.
- **Staking and service declarations**, which move notes into collateral, and **reward claims**:
  reserved; staking belongs with [LP-0022][lp-0022]'s wallet.
- **A channel's multisig** and other keys a group shares: a threshold profile.
- **Withdrawals from a zone**, which the zone defines and LEZ v0.4.1 has not enabled.
- **Intents outside the envelope:** starting, stopping or configuring the node, key management, and
  mining or Blend settings. They move nothing.
- **Messages:** the node signs only a transaction hash, which no provider may sign in place of an
  effect it can show (rule 1 of ACTION-INTENTS), so there is no message intent.

## Encoding

As [ACTION-INTENTS](action-intents.md), with these values:

| Value | Encoding |
| --- | --- |
| Chain | Provisionally `logos-bc:<first 32 hex characters of the genesis block id>`. No CAIP-2 namespace is registered, and the node's own chain id (`"0.4.2"`, `"standalone/0.4.2"`) contains characters CAIP-2 does not allow (open question 1). |
| Address | A plain `address` string. Released nodes use a public key, 64 hex characters. The proposed address encoding ([LIP #538][lip-538]: Bech32m, `logos` and `tlogos`) has a short key-only form and a full form of about 2,000 characters, longer than CAIP-10 allows. |
| Amount | Decimal digits, in the chain's base unit. |
| Channel | 64 hex characters. |
| Transaction hash | Hex of the Mantle transaction hash. |

## The intents

| Intent | Effect schemas | Materialization | Requester can know it beforehand |
| --- | --- | --- | --- |
| `blockchain.addresses.share` | `blockchain.address.v1` | none | — |
| `blockchain.transactions.send` | `blockchain.transfer.v1`, `blockchain.deposit.v1` | the transaction hash | no |
| `blockchain.bridge` (adopted, a hand-off) | `blockchain.deposit.v1` | none | — |

### `blockchain.addresses.share`

The person's wallet gives an address to be paid at.

```cddl
blockchain-address = { schema: "blockchain.address.v1", chain: tstr,
                       ? form: "key-only" / "full", ? amount: tstr }
```

The receipt adds `address`. Under the private ledger, the full form carries the key a payer needs
to encrypt the note's delivery to the payee; the key-only form does not. The provider SHOULD give a
fresh address per request and MUST say when it reuses one.

Disclosure: none until the address is paid. Under the private ledger, an address's key never
appears in a transaction.

### `blockchain.transactions.send`

The wallet selects notes, builds, proves, shows, signs and submits a payment or a channel deposit.

```cddl
blockchain-transfer = { schema: "blockchain.transfer.v1", chain: tstr, ? from: tstr,
                        to: tstr, amount: tstr, ? feeCap: tstr }
blockchain-deposit  = { schema: "blockchain.deposit.v1", chain: tstr, ? from: tstr,
                        channel: tstr, amount: tstr, data: tstr, ? feeCap: tstr }
```

- A deposit's `data` is the zone's to define: what names the account the zone credits. For a LEZ
  v0.4.1 zone it is LEZ's deposit metadata, which carries the account's initial key. A deposit whose
  `data` the zone cannot decode is never credited, so the provider SHOULD check `data` against the
  zone's format where it knows it, and the prompt MUST say when it cannot.
- **Provider-filled:** the notes spent, the change, the fee within `feeCap`, the fork digest, the
  proofs and signatures, and under the private ledger the note nonces, the commitment root and the
  delivery message to the payee.
- **Materialization:** the Mantle transaction hash. It commits to the fork digest, which hashes the
  genesis block id, so a signature is bound to its network. The wallet chooses the notes and change,
  and under the private ledger the nonces are random, so a requester cannot know the hash
  beforehand; it sends `expect.effect`.
- **Receipt:** adds `txHash` and `fee`. A wallet that splits a note first (to deposit an exact
  amount) sends two transactions, and reports both as ACTION-INTENTS says for an effect of several
  transactions.

**Disclosure, released nodes (transitional).** A note names its value and its owner's key.

| Observer | Field | Note |
| --- | --- | --- |
| `chain-observer` | `payer` (the spent notes' keys), `amount`, `payee` (the new note's key), the change key, `timing` | a transfer |
| `chain-observer` | `payer`, `amount`, the channel, `data` | a deposit; for LEZ, `data` names the LEZ account, so the deposit links the payer's key to that account, whose credit is public on the zone |
| `p2p-peer` | `transaction` | gossiped by the person's own node |

**Disclosure, the private ledger.** A transfer publishes nullifiers, the new notes' commitments, the
commitment root and the fee, and hides values and keys. A deposit publishes the channel, nullifiers,
commitments, the fee and its inscription. The payee learns of its note from a delivery message sent
off chain, through whatever carries it (a `relay` or `service` row naming it), or from an optional
delivery inscription on chain.

Each `chain-observer` row can be checked by reading the transaction back from a node.

### `blockchain.bridge`

The shipped intent opens the blockchain app's Bridge page with a deposit filled in, and leaves the
person there. It adopts the envelope as a hand-off: it may take an effect
(`blockchain.deposit.v1`), whose channel, amount and `data` it fills in, and it answers `ok` with
`state: "handed-off"`. It cannot honour `expect`; a requester that needs the wallet bound to the
deposit uses `blockchain.transactions.send`.

## What ships today

- **Intents.** `blockchain_ui` 0.4.2 provides `blockchain.receive_address` (no parameters; the person
  picks an account; the answer is a 64-hex key) and `blockchain.bridge` (a hand-off taking the LEZ
  account, its key commitment and a deposit code). It uses `lez.choose_deposit_account`, provided by
  the LEZ wallet app. `blockchain.receive_address` answers what `blockchain.addresses.share` asks
  for and can adopt it additively.
- **Sending is a module call** to the node module (`wallet_transfer_funds`, `channel_deposit`,
  `channel_deposit_with_notes`), with keys held by the node itself.
- **Failure.** The node returns an error only before it gossips a transaction. But an app's call can
  time out after that, a deposit sent as two transactions can half-succeed, and a deposit that
  spends by amount can be accepted and never included (logos-blockchain#4337). Requesters MUST treat
  a shipped provider's `failed` as indeterminate.

## Rules for Logos blockchain wallet providers

Beyond the [provider rules](action-intents.md#rules-for-providers):

1. A provider MAY declare only some of these intents.
2. The prompt names the network, the recipient or channel, the amount, the fee, and for a deposit
   the zone account `data` names, when the provider can decode it.
3. A provider asks the person for every payment and deposit.
4. A provider says which ledger its network runs, since the disclosure differs.

## Coverage

What a coordinating app needs on the Logos blockchain. Muster has no code on it today; these are
its needs and plans.

| Need | Intent |
| --- | --- |
| Fund a member's new LEZ account from the chain | `blockchain.transactions.send` with `blockchain.deposit.v1`, or `blockchain.bridge` as a hand-off |
| Where a member is paid on the chain | `blockchain.addresses.share` |
| Pay a share on the chain | `blockchain.transactions.send` with `blockchain.transfer.v1` |
| A channel or treasury multisig | a threshold profile, once the chain's design for it exists |

## Open questions

1. **The chain id.** Which CAIP-2 namespace, and what reference: a prefix of the genesis block id,
   as `bip122` does?
2. **Which ledger to specify.** Should this profile wait for a release with the private ledger, or
   keep the transitional rows until then?
3. **Deposits under the private ledger.** A deposit there carries an inscription instead of
   metadata, and the notes stay the depositor's. How a zone names the account it credits is the
   zone's design, not yet published for LEZ.
4. **Note delivery.** The private ledger delivers a note to its payee off chain. Which carrier, and
   which observer row does it get?
5. **Keys held by the node.** The node holds the wallet's keys. A wallet separate from the node,
   and a message-signing primitive that does not sign a bare hash, would let this profile add a key
   and a message intent like the other profiles'.

## References

- [ACTION-INTENTS](action-intents.md), [LEZ-WALLET-INTENTS](lez-wallet-intents.md)
- [Logos Basecamp: app-to-app intents][intents]
- [Mantle specification][mantle], [Wallet Technical Standard][wts], [LIP #538][lip-538]
- [λPrize LP-0022][lp-0022]
- [logos-blockchain-ui][bc-ui], [logos-blockchain-module][bc-module]

## Copyright

Copyright and related rights waived via [CC0](https://creativecommons.org/publicdomain/zero/1.0/).

[intents]: https://github.com/logos-co/logos-basecamp/blob/1bee480ba7a0bd30e7539f4e49df1d7efc69fc17/docs/app-to-app-intents.md
[mantle]: https://github.com/logos-co/logos-lips/blob/master/docs/blockchain/raw/bedrock-mantle.md
[wts]: ../../blockchain/raw/wallet-technical-standard.md
[lip-538]: https://github.com/logos-co/logos-lips/pull/538
[lp-0022]: https://github.com/logos-co/lambda-prize/blob/master/prizes/LP-0022.md
[bc-ui]: https://github.com/logos-blockchain/logos-blockchain-ui/tree/c09ab821
[bc-module]: https://github.com/logos-blockchain/logos-blockchain-module/tree/b8bb3f94
