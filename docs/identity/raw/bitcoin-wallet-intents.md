# BITCOIN-WALLET-INTENTS

| Field | Value |
| --- | --- |
| Name | Bitcoin Wallet Intents |
| Status | raw |
| Type | RFC |
| Category | Standards Track |
| Tags | wallet, intents, provider sdk, bitcoin, psbt, basecamp |
| Editor | Corey Petty <corey@logos.co> |
| Contributors | |

## Abstract

This document is the Bitcoin wallet profile of [ACTION-INTENTS](action-intents.md). It defines the
intents through which an app asks the person's Bitcoin wallet to share an address, send a payment
the wallet builds, give a public key for a multisig, or sign a spend the requester built. For each
it fixes the effect schemas, what the wallet fills in, the materialization, the disclosure and the
receipt.

## Motivation

Logos Basecamp ships a Bitcoin wallet: a watch-only engine, a backend that apps can ask to send,
and a node. No intent moves bitcoin today. An app asks the backend to send by module call and the
person approves the resulting PSBT through the Signer's `evm.signing.approve`. Nothing lets an app
ask for an address with the person's consent, and nothing signs a spend the wallet did not build,
which is what a multisig needs.

## Scope

In scope: the intents below.

Out of scope:

- **Reads** (balances, history, coins): module calls.
- **Threshold signing** (FROST, MuSig2) and keys a group shares: a threshold profile.
- **Intents outside the envelope:** `bitcoin.node.configure`, `tor.manage`, `wallets.unlock`. They
  move nothing; a requirement may name one as its remedy.
- **Message signing** ([BIP-322][bip-322]): no provider signs messages today (open question 4).

## Encoding

As [ACTION-INTENTS](action-intents.md), with these values:

| Value | Encoding |
| --- | --- |
| Chain | [CAIP-2][caip-2] `bip122:<first 32 hex characters of the genesis block hash>`. |
| Address | [CAIP-10][caip-10] `<chain>:<address>`, the address as its network writes it (bech32 or bech32m). |
| Amount | Decimal digits, in satoshis. |
| Transaction id | Hex, in the byte order Bitcoin Core displays. |
| PSBT | [BIP-174][bip-174] version 0, base64, as that BIP writes it. A PSBT is an exchange format and never part of an effect: the same spend can be written as many different PSBTs. |

## The intents

| Intent | Effect schema | Materialization | Requester can know it beforehand |
| --- | --- | --- | --- |
| `bitcoin.addresses.share` | `bitcoin.address.v1` | none | — |
| `bitcoin.transactions.send` | `bitcoin.payment.v1` | the transaction id | through a preparation, or not at all |
| `bitcoin.keys.request` | `bitcoin.key.v1` | none | — |
| `bitcoin.spends.sign` | `bitcoin.spend.v1` | the inputs' sighashes | yes, from the effect |

### `bitcoin.addresses.share`

The person gives an address to be paid at.

```cddl
bitcoin-address = { schema: "bitcoin.address.v1", chain: tstr, ? amount: tstr, ? label: tstr,
                    ? type: "p2wpkh" / "p2tr" }
```

The receipt adds `address`, `uri` (a [BIP-321][bip-321] URI carrying the amount and label when
given) and `fresh`. Every payment to one address is linked to the others, and BIP-321 treats an
on-chain URI as a one-time instruction, so the provider gives a fresh address per request and MUST
say when it reuses one (a wallet past its gap limit may have to).

Disclosure: none until the address is paid; the payment's rows are in
[`bitcoin.transactions.send`](#bitcointransactionssend).

### `bitcoin.transactions.send`

The wallet chooses coins, builds, shows, signs and broadcasts one payment.

```cddl
bitcoin-payment = { schema: "bitcoin.payment.v1", chain: tstr, ? from: tstr,
                    recipients: [+ { address: tstr, amount: tstr }],
                    ? feeRate: tstr, ? feeCap: tstr, ? rbf: bool }
```

- `from` names a wallet or account by a handle the requester holds; absent, the person chooses.
- `feeRate` is in satoshis per virtual byte, as a decimal string; `feeCap` bounds the fee.
- **Provider-filled:** the inputs, the change output, the fee within the bounds, the sequence and
  lock time, and the signatures.
- **Materialization:** the transaction id. With only native segwit inputs, the id is fixed before
  signing, since it hashes the transaction without witnesses ([BIP-141][bip-141]). A requester that
  had the wallet build the payment first, through a preparation that reports the id (the wallet
  backend's preview does), sends it in `expect.materialization`; the provider refuses if what it
  would sign has another id. Otherwise the requester sends `expect.effect` and checks the
  transaction it reads back by id: every recipient's output, with its exact amount.
- **Receipt:** adds `txid`, `fee` and `via` (where it was broadcast).

**Disclosure**, to `chain-observer` (checkable on the ledger):

- every input's previous output, and so the earlier address and amount it came from;
- every output's address and exact amount, the payee's included;
- that all inputs belong to one payer (the common-input heuristic), and which output is likely
  change (script type, round amounts);
- the fee, the size, `timing`, and the RBF, sequence and lock-time values, which can identify the
  wallet software.

What each kind of input shows ([BIP-341][bip-341], [BIP-342][bip-342]):

| Input | What the chain sees |
| --- | --- |
| P2WPKH | the public key and the signature |
| P2TR key path | one 64-byte signature, the same for a single key and for a key a group made |
| P2WSH multisig | the whole policy (k, n and every key) and which keys signed |
| Tapscript `multi_a` | the leaf (k and its keys), which keys signed, and the control block's depth |

Infrastructure rows the provider adds:

| Observer | Field | Note |
| --- | --- | --- |
| `service` (Electrum server) | every address the wallet watches, and the network address unless through Tor | named |
| `p2p-peer` (BIP-157/158 peers) | which blocks matched the wallet's filters | over Tor in the wallet's identifying mode |
| `p2p-peer` or `rpc-provider` | `transaction`, first | whichever the wallet broadcast `via`; private broadcast over Tor sends it over fresh connections |

Each infrastructure row can be checked by watching the wallet's traffic during a test payment.

### `bitcoin.keys.request`

A public key the wallet derives for the requester, for a multisig the requester is setting up.

```cddl
bitcoin-key = { schema: "bitcoin.key.v1", chain: tstr, domain: tstr .size (1..128),
                context: tstr .size (0..256), form: "compressed" / "xonly" }
```

The provider derives the key deterministically from the wallet's seed, the attested requester,
`chain`, `domain` and `context` (hex), so a restore gives the same key, and different contexts give
keys no one can link. The receipt adds `publicKey`. These are not the wallet's BIP-84 or BIP-86
account keys, and signing with them is `bitcoin.spends.sign`.

Disclosure: no observer outside the request.

### `bitcoin.spends.sign`

Signatures for the inputs of a spend the requester built, such as a multisig spend a group agreed.
The provider signs only; the requester assembles and broadcasts.

```cddl
bitcoin-spend = { schema: "bitcoin.spend.v1", chain: tstr, version: uint, locktime: uint,
                  inputs: [+ { txid: tstr, vout: uint, amount: tstr, scriptPubKey: tstr,
                               ? witnessScript: tstr,
                               ? tapLeaf: { script: tstr, leafVersion: uint, controlBlock: tstr },
                               ? sequence: uint }],
                  outputs: [+ { ? address: tstr, ? scriptPubKey: tstr, amount: tstr }] }
```

- A request MAY carry a `psbt` parameter beside the effect, for fields the effect does not hold; the
  provider refuses one that disagrees with the effect.
- The provider computes every input's sighash from the effect itself ([BIP-143][bip-143] for segwit
  v0, [BIP-341][bip-341] and [BIP-342][bip-342] for taproot): every input amount and script it
  needs is there. It signs only inputs whose keys it holds, with `SIGHASH_ALL` (or the taproot
  default), and refuses any other sighash type.
- **Materialization:**
  `SHA-256(dCBOR(["logos.action.bitcoin.sighashes.v1", { "txid": <bstr>, "sighashes": [<bstr>…] }]))`,
  over the unsigned transaction's id and the sighashes of the inputs it signs, in input order. The
  requester computes it and sends it in `expect.materialization`.
- **The prompt** shows every input and output with its amount, the fee (inputs minus outputs), which
  outputs pay addresses the wallet holds, and the policy of each input it signs (its k and keys).
- **Receipt:** adds `signatures: [{ input, publicKey, signature }]` and the `psbt` with them added.

Disclosure: no observer outside the request. What the spend discloses once broadcast is in the table
above.

## What ships today

- **No intent moves bitcoin.** The wallet app (`bitcoin_wallet_ui` 0.2.1) provides no intents.
- **Sending is a module call.** Any named module may call the backend's `request_send`
  (`{ recipients, feeRate?, target?, sendMax? }`), and the person approves the PSBT the backend
  builds through `evm.signing.approve`. That backend could provide `bitcoin.transactions.send`,
  with `request_send`'s parameters as its legacy form and its preview as the preparation.
- **Failure:** the backend nearly meets the failure rule. It records a signed transaction before
  it leaves, never fails a job once a broadcast may have happened, and reports `unknown` (which is
  `indeterminate`) when it cannot tell. An abandoned send can still confirm.
- **Multisig signing is not possible through the platform yet.** The signer manager refuses a PSBT
  with a witness script or a taproot script path, and accepts only keys two unhardened steps below a
  BIP-84 or BIP-86 account. `bitcoin.spends.sign` needs both changed.
- **Reads answer any module.** `receive_address`, `history` and `balances` answer any module
  without asking the person, which undoes rule 8 of ACTION-INTENTS for every module beside the
  wallet.

## Rules for Bitcoin wallet providers

Beyond the [provider rules](action-intents.md#rules-for-providers):

1. A provider MAY declare only some of these intents.
2. The prompt for a payment names the network, every recipient and amount, the fee and fee rate,
   and whether the change goes back to the person's wallet.
3. A provider asks the person for every payment and every signature.

## Coverage

What a coordinating app needs from a person's Bitcoin wallet. Each row is something Muster does
today.

| Need | Intent | Today |
| --- | --- | --- |
| Where a member is paid | `bitcoin.addresses.share` | the creditor's address is written into the split, and their own node confirms the payment |
| Pay a share of a bill; settle up | `bitcoin.transactions.send` | Muster signs from a key in its own keystore and broadcasts through the person's node |
| A member key for a 2-of-3 (P2WSH or tapscript) | `bitcoin.keys.request` | Muster's keystore |
| Sign the group's multisig spend | `bitcoin.spends.sign` | Muster's keystore, or a signer outside Muster through an exported PSBT |
| Broadcast a fully signed spend | a module call to the person's node | the bundled node's RPC allows `sendrawtransaction` |
| A key a group made with FROST | a threshold profile | Muster's keystore |

## Open questions

1. **Selecting an account.** A Bitcoin wallet is not one address, and its extended public key would
   reveal its whole history. Should there be a `bitcoin.accounts.select` that returns only a handle?
2. **`sendMax` and exactness.** Sending everything leaves the amount to the wallet. Can an `exact`
   request carry it?
3. **Fee bumps.** Should replacing a payment by fee (`bump_fee`) be its own intent?
4. **Messages.** Should the profile define BIP-322 message signing, so a person can prove they hold
   an address?
5. **Broadcast.** Broadcasting a signed spend is an unprompted module call today. It discloses the
   transaction to the network first-hand. Should it be an intent?
6. **Silent payments and payjoin** change what an address share and a payment disclose. Should the
   profile reserve room for them?

## References

- [ACTION-INTENTS](action-intents.md), [LEZ-WALLET-INTENTS](lez-wallet-intents.md)
- [Logos Basecamp: app-to-app intents][intents]
- [logos-bitcoin-wallet-backend][btc-backend], [logos-signer-manager-module][signer-manager],
  [logos-signer-interface][signer]
- [CAIP-2][caip-2], [CAIP-10][caip-10]
- [BIP-141][bip-141], [BIP-143][bip-143], [BIP-174][bip-174], [BIP-321][bip-321],
  [BIP-322][bip-322], [BIP-341][bip-341], [BIP-342][bip-342]
- [Muster][muster]

## Copyright

Copyright and related rights waived via [CC0](https://creativecommons.org/publicdomain/zero/1.0/).

[intents]: https://github.com/logos-co/logos-basecamp/blob/1bee480ba7a0bd30e7539f4e49df1d7efc69fc17/docs/app-to-app-intents.md
[btc-backend]: https://github.com/logos-co/logos-bitcoin-wallet-backend/tree/7de31b9b
[signer-manager]: https://github.com/logos-co/logos-signer-manager-module/blob/8ed1bd95/docs/specs.md
[signer]: https://github.com/logos-co/logos-signer-interface
[caip-2]: https://github.com/ChainAgnostic/CAIPs/blob/main/CAIPs/caip-2.md
[caip-10]: https://github.com/ChainAgnostic/CAIPs/blob/main/CAIPs/caip-10.md
[bip-141]: https://github.com/bitcoin/bips/blob/master/bip-0141.mediawiki
[bip-143]: https://github.com/bitcoin/bips/blob/master/bip-0143.mediawiki
[bip-174]: https://github.com/bitcoin/bips/blob/master/bip-0174.mediawiki
[bip-321]: https://github.com/bitcoin/bips/blob/master/bip-0321.mediawiki
[bip-322]: https://github.com/bitcoin/bips/blob/master/bip-0322.mediawiki
[bip-341]: https://github.com/bitcoin/bips/blob/master/bip-0341.mediawiki
[bip-342]: https://github.com/bitcoin/bips/blob/master/bip-0342.mediawiki
[muster]: https://github.com/corpetty/muster
