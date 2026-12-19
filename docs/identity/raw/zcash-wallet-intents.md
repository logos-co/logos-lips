# ZCASH-WALLET-INTENTS

| Field | Value |
| --- | --- |
| Name | Zcash Wallet Intents |
| Status | raw |
| Type | RFC |
| Category | Standards Track |
| Tags | wallet, intents, provider sdk, zcash, basecamp |
| Editor | Corey Petty <corey@logos.co> |
| Contributors | |

## Abstract

This document is the Zcash wallet profile of [ACTION-INTENTS](action-intents.md). It defines the
intents through which an app asks the person's Zcash wallet to share a fresh address, send a
payment, or shield transparent funds. For each it fixes the effect schemas, what the wallet fills
in, the materialization, the disclosure by pool, and the receipt.

## Motivation

Logos Basecamp ships a Zcash wallet whose intents move nothing: one opens the wallet, one opens
account management. Sending is a module call any named module may make to the wallet's backend,
after which the person approves in the wallet. No intent lets an app ask for an address with the
person's consent, and no intent lets a requester bind the wallet to a payment it agreed.

Zcash is also where the choice of pool decides almost everything a payment discloses, so this
profile's disclosure is given per pool.

## Scope

In scope: the intents below.

Out of scope:

- **Reads** (balances, history, a send's status): module calls.
- **Threshold signing** (FROST for Orchard, [ZIP-312][zip-312]): a threshold profile.
- **Viewing keys** shared on purpose: open question 3.
- **Intents outside the envelope:** `zcash.wallet.unlock`, `zcash.accounts.manage`,
  `zcash.node.configure`, `tor.manage`. They move nothing; a requirement may name one as its remedy.
- **Messages:** no provider signs one today.

## Encoding

As [ACTION-INTENTS](action-intents.md), with these values:

| Value | Encoding |
| --- | --- |
| Chain | [CAIP-2][caip-2] `bip122:<first 32 hex characters of the genesis block hash>`; mainnet is `bip122:00040fe8ec8471911baa1db1266ea15d` (open question 1). |
| Address | A plain `address` string, as Zcash writes it: a unified address ([ZIP-316][zip-316]), a Sapling address or a transparent address. A unified address can exceed CAIP-10's 128 characters, so addresses are not CAIP-10 here. |
| Amount | Decimal digits, in zatoshis. |
| Memo | Hex, at most 512 bytes ([ZIP-302][zip-302]). |
| Transaction id | Hex, as [ZIP-244][zip-244] defines it. |

## The intents

| Intent | Effect schemas | Materialization | Requester can know it beforehand |
| --- | --- | --- | --- |
| `zcash.addresses.share` | `zcash.address.v1` | none | — |
| `zcash.transactions.send` | `zcash.payment.v1`, `zcash.shield.v1` | the transaction ids | no |

### `zcash.addresses.share`

The person's wallet gives an address to be paid at.

```cddl
zcash-address = { schema: "zcash.address.v1", chain: tstr,
                  receivers: "shielded" / "transparent", ? amount: tstr, ? memo: tstr }
```

- For `shielded`, the provider SHOULD give a fresh diversified unified address per request: two
  diversified addresses of one wallet cannot be linked without its viewing key. It MUST say when it
  gives one it gave before.
- A transparent address is public on chain once paid, and links every payment to it.
- The receipt adds `address`, `kind` (`unified`, `sapling` or `transparent`), its receivers, `fresh`,
  and `uri` (a [ZIP-321][zip-321] payment request with the amount and memo when given).

Disclosure: none until the address is paid.

### `zcash.transactions.send`

The wallet builds, proves, shows, signs and broadcasts a payment, or shields transparent funds.

```cddl
zcash-payment = { schema: "zcash.payment.v1", chain: tstr,
                  payments: [+ { address: tstr, amount: tstr, ? memo: tstr }],
                  ? mixedPools: bool, ? feeCap: tstr }
zcash-shield  = { schema: "zcash.shield.v1", chain: tstr, from: tstr, ? feeCap: tstr }
```

- A requester holding a ZIP-321 URI converts it: the URI's amounts are decimal ZEC, and the effect's
  are zatoshis.
- `mixedPools: true` lets the wallet spend from more than one shielded pool, which publishes the
  value crossing between pools (below). Absent, it refuses a payment that would need it.
- **Provider-filled:** the notes and coins spent, the change, the fee ([ZIP-317][zip-317]) within
  `feeCap`, the anchor, the expiry height, the randomness of every note and value commitment, the
  proofs and the signatures.
- **Materialization:** the transaction ids. A ZIP-244 id commits to value commitments, note
  commitments, nullifiers and ephemeral keys, which the wallet randomizes, so a requester cannot
  know it beforehand; it sends `expect.effect`. A transparent output can be checked on chain; a
  shielded one only by the payee's wallet, or by whoever holds the sender's outgoing viewing key.
- **Receipt:** adds `txids`, `fee` and `expiryHeight`. A transaction not mined by its expiry height
  (plus a reorganization's depth) can never be mined, which is how a requester resolves an
  `indeterminate` send.

**Disclosure**, to `chain-observer` (checkable on the ledger), by sender and recipient:

| Sender → recipient | `amount` | `payer` | `payee` |
| --- | --- | --- | --- |
| transparent → transparent | published | published (the spent outputs' addresses) | published |
| transparent → shielded (shielding) | published | published | not published |
| shielded → transparent | published | not published | published |
| shielded → shielded, one pool | not published | not published | not published |
| shielded → shielded, across pools | the value crossing between pools is published | not published | not published |

On every transaction, `chain-observer` also sees `timing`, the expiry height, the fee, and the
number of spends, outputs and actions; the anchor and nullifiers are published but cannot be linked
to the notes they spend. A memo is encrypted to the payee, and the sender can recover it with its
outgoing viewing key.

Infrastructure rows the provider adds:

| Observer | Field | Note |
| --- | --- | --- |
| `service` (the broadcast server) | `transaction` | in the shipped wallet's default, reached over Tor, and resent through a second operator |
| `service` (lookup servers) | the transaction ids and transparent addresses it looks up | over Tor in the default |
| `service` (sync servers) | the network address, and which ranges of blocks it fetches | fixed ranges, not per payment |
| `p2p-peer` | `transaction`, and the network address that sent it | when the wallet sends through the person's own node |

Each infrastructure row can be checked by watching the wallet's traffic during a test payment.

## What ships today

- **No intent moves value.** `zcash_wallet_ui` provides `zcash.wallet.unlock` and
  `zcash.accounts.manage` (a hand-off).
- **Sending is a module call.** Any named module may call the backend's `prepare_send`
  (`{ recipients: [{ address, amount, memo? }] }` or `{ uri }`, `allowMixedPools?`); the person
  approves in the wallet, which names the requester. That backend could provide
  `zcash.transactions.send`, with `prepare_send`'s parameters as its legacy form. Its preview names
  no transaction id, since the wallet signs at approval, so the preparation cannot carry
  `expect.materialization`.
- **Addresses.** A requester cannot mint a fresh address today: the backend gives a new
  diversified address only to the wallet's own roles.
- **Failure.** The backend reports `failed` unless every transaction was accepted, which includes a
  broadcast that may already be in a mempool. Until it adopts the envelope's failure rule,
  requesters MUST treat its `failed` as indeterminate, and resolve it by the expiry height.
- **Reads answer any module.** Balances, history, the receiving addresses and other requesters'
  pending sends answer any module without asking the person, which undoes rule 8 of ACTION-INTENTS
  for every module beside the wallet.

## Rules for Zcash wallet providers

Beyond the [provider rules](action-intents.md#rules-for-providers):

1. A provider MAY declare only some of these intents.
2. The prompt names the network, every recipient, amount and memo, the fee, the pool each payment
   comes from and goes to, and any value it makes public.
3. A provider asks the person for every payment.

## Coverage

Muster has no Zcash code today. These are the needs a coordinating app would have, by analogy with
what Muster does on Monero.

| Need | Intent |
| --- | --- |
| A fresh address for each payment request | `zcash.addresses.share` |
| Pay a share of a bill | `zcash.transactions.send` with `zcash.payment.v1` |
| Confirm a payment received | a read of the payee's own wallet (open question 2) |
| Open the wallet when it is locked | `zcash.wallet.unlock`, as a remedy |
| A FROST group on Orchard | a threshold profile |

## Open questions

1. **The chain id.** The `bip122` namespace defines how to name a chain by its genesis block but
   does not list Zcash. Should Zcash use it, or a namespace of its own?
2. **Matching a payment to a request.** The shipped history does not say which diversified address
   received a payment, so a payee cannot tell which request it settles. A memo naming the request,
   or a history that reports the receiving address, would.
3. **Viewing keys.** Giving a counterparty an incoming or full viewing key discloses everything the
   account receives, or sends, from then on. Should sharing one be an intent, with that row?
4. **External signers.** Partially created Zcash transactions ([ZIP-374][zip-374], draft) would let
   a requester build a payment and a wallet sign it, as `bitcoin.spends.sign` does. Should the
   profile reserve that?
5. **Pools in flux.** A new pool (Ironwood, [ZIP-318][zip-318], draft) and fee changes are pending.
   The disclosure table will need a version per network upgrade.

## References

- [ACTION-INTENTS](action-intents.md), [LEZ-WALLET-INTENTS](lez-wallet-intents.md)
- [Logos Basecamp: app-to-app intents][intents]
- [logos-zcash-wallet-backend][zec-backend], [logos-zcash-wallet-ui][zec-ui]
- [CAIP-2][caip-2]
- [ZIP-244][zip-244], [ZIP-302][zip-302], [ZIP-312][zip-312], [ZIP-316][zip-316],
  [ZIP-317][zip-317], [ZIP-318][zip-318], [ZIP-321][zip-321], [ZIP-374][zip-374]

## Copyright

Copyright and related rights waived via [CC0](https://creativecommons.org/publicdomain/zero/1.0/).

[intents]: https://github.com/logos-co/logos-basecamp/blob/1bee480ba7a0bd30e7539f4e49df1d7efc69fc17/docs/app-to-app-intents.md
[zec-backend]: https://github.com/logos-co/logos-zcash-wallet-backend/tree/786b1238
[zec-ui]: https://github.com/logos-co/logos-zcash-wallet-ui/tree/09ac46bf
[caip-2]: https://github.com/ChainAgnostic/CAIPs/blob/main/CAIPs/caip-2.md
[zip-244]: https://zips.z.cash/zip-0244
[zip-302]: https://zips.z.cash/zip-0302
[zip-312]: https://zips.z.cash/zip-0312
[zip-316]: https://zips.z.cash/zip-0316
[zip-317]: https://zips.z.cash/zip-0317
[zip-318]: https://zips.z.cash/zip-0318
[zip-321]: https://zips.z.cash/zip-0321
[zip-374]: https://zips.z.cash/zip-0374
