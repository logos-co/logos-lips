# MONERO-WALLET-INTENTS

| Field | Value |
| --- | --- |
| Name | Monero Wallet Intents |
| Status | raw |
| Type | RFC |
| Category | Standards Track |
| Tags | wallet, intents, provider sdk, monero, basecamp |
| Editor | Corey Petty <corey@logos.co> |
| Contributors | |

## Abstract

This document is the Monero wallet profile of [ACTION-INTENTS](action-intents.md). It defines the
intents through which an app asks the person's Monero wallet to share a fresh subaddress or send a
payment, and how the Monero intents that ship in Logos Basecamp today adopt the envelope: a hand-off
that fills the send form, and a review of a send the requester prepared.

## Motivation

Logos Basecamp ships a Monero wallet with two value intents. `monero.wallet.send` fills the wallet's
Send form and leaves the person there, so it answers before anything is sent and cannot be bound to
an agreed payment. `monero.wallet.review_send` shows a send the requester prepared through the
wallet's backend, and answers once it is broadcast. Neither says what its result means in the terms
other wallets use, and `review_send`'s `failed` can follow a broadcast.

This profile gives Monero the same two things the other profiles have: an address share, and a send
the requester can bind to an agreed payment.

## Scope

In scope: the intents below; how `monero.wallet.send` and `monero.wallet.review_send` adopt the
envelope.

Out of scope:

- **Reads** (history, balances, a send's status): module calls.
- **Multisig wallets** (key exchange rounds, then describe, sign and submit): a threshold profile.
- **Intents outside the envelope:** `monero.wallet.unlock`, `monero.accounts.manage`,
  `monero.node.configure`, `tor.manage`. They move nothing; a requirement may name one as its
  remedy.
- **Message signing and payment proofs**: no provider exposes them today (open question 3).

## Encoding

As [ACTION-INTENTS](action-intents.md), with these values:

| Value | Encoding |
| --- | --- |
| Chain | [CAIP-2][caip-2] `monero:<first 32 hex characters of the genesis block hash>`, per the [`monero` namespace][caip-monero] (draft). |
| Address | [CAIP-10][caip-10] `<chain>:<address>`: a standard address or a subaddress. Integrated addresses are not used. |
| Amount | Decimal digits, in piconero (atomic units, 10⁻¹² XMR). |
| Transaction id | Hex. |

The shipped intents take `amount` as decimal XMR with at most 12 places (`"0.0005"`). The atomic
amount is that decimal times 10¹², exactly; a request whose `amount` and effect disagree under that
conversion is a `bad_request`.

## The intents

| Intent | Effect schema | Materialization | Requester can know it beforehand |
| --- | --- | --- | --- |
| `monero.addresses.share` | `monero.address.v1` | none | — |
| `monero.transactions.send` | `monero.transfer.v1` | the transaction ids | no |
| `monero.wallet.review_send` (adopted) | `monero.transfer.v1` | the transaction ids | yes, through the preparation |
| `monero.wallet.send` (adopted, a hand-off) | `monero.transfer.v1` | none | — |

### `monero.addresses.share`

The person's wallet gives a subaddress to be paid at.

```cddl
monero-address = { schema: "monero.address.v1", chain: tstr, ? account: uint,
                   ? label: tstr .size (0..64), ? amount: tstr, ? reuse: "never" / "ask" }
```

- `account` is the wallet's account index; absent, the person chooses.
- A payee's wallet confirms a payment by the amount that arrives at a subaddress, so a subaddress
  must back one payment. With `reuse: "never"` (the default) the provider MUST mint a new
  subaddress. With `"ask"` it may offer one the person used before, and MUST say so.
- The receipt adds `address`, `fresh` and `uri` (a `monero:` URI with the amount when given).

Disclosure: no observer outside the request. Minting a subaddress is local to the wallet.

### `monero.transactions.send`

The wallet builds, shows, signs and broadcasts one payment.

```cddl
monero-transfer = { schema: "monero.transfer.v1", chain: tstr, ? from: { account: uint },
                    to: tstr, amount: tstr, ? feeCap: tstr, ? priority: 0..4, ? single: bool }
```

- **Provider-filled:** the inputs, the decoys in each input's ring, the transaction keys, the change,
  the output order, the fee within `feeCap`, and an encrypted dummy payment id.
- `single: true` asks for exactly one transaction; a wallet that would need more refuses.
- **Materialization:** the transaction ids, committed as
  `SHA-256(dCBOR(["logos.action.monero.txids.v1", { "txids": [<bstr>…] }]))`. Decoys and keys are
  the wallet's random choices, so a requester cannot know them from the effect; it sends
  `expect.effect`, or prepares first (below).
- **Receipt:** adds `txids` and `fee`. A Monero wallet marks an outgoing transaction failed if its
  node has not seen it after a while, so `submitted` is not final.

**Disclosure.** Every Monero transfer is private; there is one variant.

| Observer | Field | Note |
| --- | --- | --- |
| `chain-observer` | `timing`, the fee, the number of inputs and outputs, each input's ring (its members' output indices) and key image, the transaction public keys, view tags | published; checkable by decoding the transaction |
| `chain-observer` | `payer` | hidden among the 15 decoys of each ring: a probabilistic hiding, which statistical analysis of rings can weaken |
| `counterparty` | `amount`, the arrival | the payer only if told, or through a payment proof |
| `rpc-provider` | the decoy request, which includes the real output's index among the decoys; the network address unless through Tor | at preparation |
| `rpc-provider` or `p2p-peer` | `transaction`, and the network address that sent it | at broadcast: a remote node over Tor, or the person's node, which relays it by Dandelion++ |

The amount and the payee are not published: amounts are hidden by RingCT commitments, and each
output goes to a one-time key that cannot be linked to the payee's address. There are no
`chain-observer` rows for them.

A wallet's node setting decides its infrastructure rows. In the shipped wallet's default, a direct
node sees the network address and sync timing, and the decoys and the broadcast go over Tor to an
onion node run by another operator.

### `monero.wallet.review_send`

The shipped review intent adopts the envelope with a **preparation**:

1. The requester prepares the send through the backend's `prepare_send` (a module call) and reads
   its preview with `send_status`. The preview names the transaction ids before anyone approves.
2. It raises `monero.wallet.review_send` with its legacy `requestId`, the effect
   (`monero.transfer.v1`, the payment the requester agreed), and
   `expect = { effect: <digest>, materialization: <the preview's txids, committed as above> }`.
3. The provider re-reads the send itself and refuses, cancelling it, unless: the backend recorded
   the attested requester as the module that prepared it; the preview's destination equals `to`
   exactly; its amount equals `amount`; its transaction count agrees with `single`; its fee is
   within `feeCap`; the wallet's network is `chain`; and its transaction ids match
   `expect.materialization`.

The receipt adds `txids` and `fee`. Under the envelope the provider answers `ok` with
`state: "indeterminate"` when the backend cannot tell whether the broadcast went out, and `failed`
only for a send that expired, was refused before broadcast, or was cancelled.

### `monero.wallet.send`

The shipped send intent fills the wallet's Send form and leaves the person there. It adopts the
envelope as a hand-off: it may take an effect (`monero.transfer.v1`), whose `to` and `amount` it
fills in, and it answers `ok` with `state: "handed-off"`. It cannot honour `expect`, and a requester
that needs the wallet bound to the payment uses `monero.transactions.send` or a prepared
`review_send`.

## What ships today

- **Intents.** `monero_wallet_ui` 0.2.1 provides `monero.wallet.unlock`, `monero.accounts.manage`
  (a hand-off), `monero.wallet.send` (a hand-off) and `monero.wallet.review_send`. A fork adds an
  unmerged `monero.wallet.receive_address`, which is what `monero.addresses.share` asks for.
- **Failure.** `review_send`'s `failed` today includes a broadcast that may or may not have gone
  out, and its documentation says never to retry on `failed` alone. Until it adopts the envelope's
  failure rule, requesters MUST treat it as indeterminate. `monero.wallet.send` sends nothing, so it
  meets the rule.
- **Signing comes before review.** The backend builds and signs a transaction while preparing it;
  the review governs only the broadcast.
- **The preview's destination** is the address the requester passed in, not one decoded from the
  built transaction, so no party re-derives the payee from the transaction itself.
- **The backend's access rules.** It answers reads, address minting and other requesters' send
  previews to any module without asking the person, and its role configuration is ungated, a gap it
  documents ("Protecting it is deferred"). Those undo rule 8 of ACTION-INTENTS for any module beside
  it.

## Rules for Monero wallet providers

Beyond the [provider rules](action-intents.md#rules-for-providers):

1. A provider MAY declare only some of these intents.
2. The prompt names the network, the destination, the amount in XMR, the fee, the number of
   transactions, and the account paid from.
3. A provider asks the person for every payment.

## Coverage

What a coordinating app needs from a person's Monero wallet. Each row is something Muster does
today.

| Need | Intent | Today |
| --- | --- | --- |
| A fresh subaddress for each payment request, never one already backing a payment | `monero.addresses.share` | Muster asks the creditor's wallet backend to mint one, by module call |
| Pay a request or send to a member | `monero.transactions.send`, or a prepared `review_send` | `monero.wallet.send` as a hand-off, or a `monero:` link; nothing binds the wallet to the agreed payment |
| Confirm a payment received | a read of the payee's own wallet history | module call |
| Open the wallet when it is locked | `monero.wallet.unlock`, as a remedy | ships |
| A multisig spend | a threshold profile | the member's own `monero-wallet-rpc` |

## Open questions

1. **Names.** The shipped intents are `monero.wallet.<verb>`; the other profiles use
   `<family>.<noun>.<verb>`. Should `monero.wallet.receive_address` and a binding send take the
   profile's names, or the wallet's?
2. **FCMP++.** Monero's planned full-chain membership proofs replace rings. The `payer` row then
   changes from hidden among 15 decoys to hidden among every output; the profile's disclosure table
   will need a version for it.
3. **Payment proofs.** A transaction key or a `get_tx_proof` proof lets a payer show a third party
   that it paid. Should sharing one be an intent, and what does its row say?
4. **Unconfirmed incoming payments.** Whether a payee's history shows a payment before it confirms
   decides how early a requester can see it. It is not verified for the shipped backend.

## References

- [ACTION-INTENTS](action-intents.md), [LEZ-WALLET-INTENTS](lez-wallet-intents.md)
- [Logos Basecamp: app-to-app intents][intents]
- [logos-monero-wallet-ui][xmr-ui], [logos-monero-wallet-backend][xmr-backend]
- [CAIP-2][caip-2], [CAIP-10][caip-10], [CAIP `monero` namespace][caip-monero]
- [Muster][muster]

## Copyright

Copyright and related rights waived via [CC0](https://creativecommons.org/publicdomain/zero/1.0/).

[intents]: https://github.com/logos-co/logos-basecamp/blob/1bee480ba7a0bd30e7539f4e49df1d7efc69fc17/docs/app-to-app-intents.md
[xmr-ui]: https://github.com/logos-co/logos-monero-wallet-ui/tree/f7ed5dfb21
[xmr-backend]: https://github.com/logos-co/logos-monero-wallet-backend/tree/96916f1210
[caip-2]: https://github.com/ChainAgnostic/CAIPs/blob/main/CAIPs/caip-2.md
[caip-10]: https://github.com/ChainAgnostic/CAIPs/blob/main/CAIPs/caip-10.md
[caip-monero]: https://github.com/ChainAgnostic/namespaces/tree/main/monero
[muster]: https://github.com/corpetty/muster
