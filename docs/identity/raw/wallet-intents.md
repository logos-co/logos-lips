# WALLET-INTENTS

| Field | Value |
| --- | --- |
| Name | Wallet Intents |
| Status | raw |
| Type | RFC |
| Category | Standards Track |
| Tags | wallet, signer, intents, provider sdk, lez, evm, bitcoin, monero, basecamp |
| Editor | Corey Petty <corey@logos.co> |
| Contributors | |

## Abstract

This document is the wallet profile of [ACTION-INTENTS](action-intents.md). It defines the intents
through which an app asks the person's wallet to share an account or an address, send a
transaction, or sign something, on LEZ, EVM chains, Bitcoin and Monero, and the identity keys an
app may use under the person's control. For each it fixes the effect schemas, the
materialization a provider re-derives, what the provider fills in, the minimum disclosure, and the
receipt.

Its purpose is interchangeability. An app written against any wallet SDK that raises these intents
works with any wallet that provides them, and the person, not the app, chooses the wallet.

## Motivation

Several teams are building LEZ wallets and Wallet Provider SDKs ([LP-0021][lp-0021]), and each
defines its own request surface: `connect` and `propose_*` methods on one wallet's module,
EIP-1193-style `lez_*` methods, or a closed set of typed intents. An app built on one of them works
with that wallet only. The Basecamp documentation asks for the missing piece: "`wallet.sign`
currently means whatever two developers independently decided", and a "published, versioned
registry: name, parameter schema, result schema, semantics, compatibility policy"
([Basecamp, app-to-app intents §7][intents]). RFP-030 says the same standard "may suit a LIP
written with the teams building wallet UIs" ([RFP-030][rfp-030]).

Built on ACTION-INTENTS, every wallet request also carries what the action needs, touches and
discloses, and can bind the wallet to an action decided elsewhere. A single-user dApp loses
nothing by that, and a coordinating app such as [Muster][muster], which hands each member's part
of a group decision to that member's own wallet, gets the guarantees it needs.

## Scope

In scope: the intents below, their effects, materializations, minimum disclosure and receipts.

Out of scope:

- **Reads.** Balances, state, history and transaction status are module calls, not intents:
  public chain state from the node API ([RFP-027][rfp-027]), the wallet's own data through the
  wallet module's API under Logos Core grants ([RFP-028][rfp-028]). A private account's balance
  MUST NOT be readable by an app the person has not granted that account ([LP-0021][lp-0021]).
- **The wallet module's API** ([RFP-028][rfp-028]) and the **signer contract**
  ([`logos.signer/1`][signer]). A provider will usually be built on both.
- **Key derivation and address encoding** (the
  [Wallet Technical Standard](../../blockchain/raw/wallet-technical-standard.md) and its successors).
- **Threshold and multi-round signing** (FROST, Monero multisig) and **keys shared by a group**,
  reserved for a later profile ([Coverage](#coverage)).

## Terminology and encoding

As [ACTION-INTENTS](action-intents.md), with these values:

| Value | Encoding |
| --- | --- |
| Chain | [CAIP-2][caip-2]. A zone is `lez:<reference>`, the reference being the zone's chain id as its node reports it. EVM is `eip155:<chainId>`, Bitcoin `bip122:<genesis hash prefix>`, Monero `monero:<genesis hash prefix>`. |
| Account | [CAIP-10][caip-10]: `<chain>:<account id>`, the id in the chain's own text form (base58 for LEZ). |
| Private receiving keys (LEZ) | `{ "npk": <hex>, "vpk": <hex> }`, with an OPTIONAL `"identifier": <hex>`. |
| Amount | A string of decimal digits in the asset's base units. |
| Asset | `native`, or the token's definition account (an Account). |

A provider MUST refuse a value it cannot parse with `bad_request`, and MUST NOT guess. A provider
that does not serve the effect's chain answers `failed` without prompting. Every prompt names the
chain ([LP-0022][lp-0022]).

## The intents

Every intent takes the [envelope](action-intents.md#the-envelope) and declares the `provides`
entry of [ACTION-INTENTS Appendix A](action-intents.md#appendix-a-cddl). None is a hand-off: `ok`
means done or submitted.

| Intent | Effect schemas | Materialization | Requester can compute it | Grantable |
| --- | --- | --- | --- | --- |
| `lez.accounts.request` | `lez.accounts.v1` | none | — | no |
| `lez.addresses.share` | `lez.address.v1` | none | — | no |
| `lez.transactions.send` | `lez.transfer.v1`, `lez.call.v1` | the transaction hash | only where the zone's message format allows (below) | no |
| `lez.messages.sign` | `lez.message.v1` | the message digest | yes | no |
| `evm.typed_data.sign` | `evm.typed-data.v1` | the EIP-712 digest | yes | no |
| `evm.messages.sign` | `evm.message.v1` | the EIP-191 digest | yes | no |
| `evm.transactions.send` | `evm.calls.v1` | the transaction hashes | no | no |
| `bitcoin.psbt.sign` | `bitcoin.psbt.v1` | the inputs' sighashes | yes | no |
| `monero.addresses.share` | `monero.address.v1` | none | — | no |
| `identity.keys.request` | `identity.key.v1` | none | — | no |
| `identity.records.sign` | `identity.record.v1` | the record digest | yes | yes |

No intent here that moves value or approves a payment is grantable.

### LEZ

#### `lez.accounts.request`

The person chooses which of their accounts on a zone to share.

```cddl
lez-accounts = { schema: "lez.accounts.v1", chain: tstr,
                 ? kinds: [+ ("public" / "private")], ? count: "one" / "many" }
```

The provider MUST NOT return an account the person did not pick, and MUST NOT reveal how many they
hold. A **private** account's id is not otherwise public; the prompt MUST say that sharing it is a
disclosure. The receipt adds `accounts: [{ account, kind, ? label }]`. Sharing an account MUST NOT
by itself authorize a later transaction or signature.

Minimum disclosure: `account` to `requester` (`exposed`).

#### `lez.addresses.share`

The person gives an address to be paid at.

```cddl
lez-address = { schema: "lez.address.v1", chain: tstr, ? kind: "public" / "private",
                ? asset: tstr, ? amount: tstr }
```

The receipt adds `kind` and `address`: an Account for `public`, private receiving keys for
`private`. A provider SHOULD give a fresh private receiving key unless the person chooses to reuse
one, MUST say when an address it offers has been shared before, and MUST be able to recognize a
payment to it (for a private address, by its own scan).

Minimum disclosure: `payee` to `requester` (`exposed`); for a public address, `payee` to
`chain-observer` once paid (`exposed`).

#### `lez.transactions.send`

The wallet builds, simulates, shows, signs and submits one transaction.

```cddl
lez-transfer = { schema: "lez.transfer.v1", chain: tstr, ? from: tstr,
                 asset: tstr, to: tstr / private-keys, amount: tstr,
                 ? nonce: uint, ? fee: tstr, ? feeCap: tstr }
lez-call     = { schema: "lez.call.v1", chain: tstr, ? from: tstr,
                 program: tstr,
                 accounts: [* { account: tstr, signer: bool, writable: bool }],
                 instruction: hex, ? private: bool,
                 ? nonce: uint, ? fee: tstr, ? feeCap: tstr }
```

- For a transfer the wallet chooses the rail from its two ends: public to an Account is
  public; to private receiving keys is a shield or a private transfer; private to an Account is a
  deshield. The prompt names the rail.
- For a call, the prompt shows the program, its source-verification status where a registry
  gives one ([LP-0023][lp-0023]), and the call's effects (assets moved, approvals granted, and to
  whom) decoded from the program's interface, or marked undecoded where the wallet cannot decode
  it ([LP-0021][lp-0021]).
- The provider SHOULD simulate before prompting, and MUST NOT submit a transaction whose
  simulation fails ([RFP-028][rfp-028]).
- **Provider-filled:** the nonce and the fee unless the effect fixes them (a fee never above
  `feeCap`), signatures, and for a private execution every note, nullifier and proof.
- **Materialization:** the transaction hash. `expect.materialization` applies only when every
  input to the transaction's message is in the effect: a public transaction whose effect fixes
  `nonce` and `fee`, on a zone whose message names nothing only the wallet knows. On LEZ v0.4.1 a
  public signature is bound to the account's next key, which only the wallet holds, so there the
  requester sends `expect.effect` and checks the transaction it reads back by `txHash` against
  the effect instead.
- The receipt adds `txHash` when `state` is `submitted`, `from`, and `fee`. A provider still
  proving when the host's deadline nears answers `accepted` with a `job`, and submits without
  asking again.

Minimum disclosure by rail, to `chain-observer`:

| Rail | `amount` | `payer` | `payee` |
| --- | --- | --- | --- |
| public | exposed | exposed | exposed |
| shield | exposed | exposed | hidden |
| deshield | exposed | hidden | exposed |
| private | hidden | hidden | hidden |

An exposed field is a row with `binding: "exposed"`. A hidden field has no row; the prompt SHOULD
still say what the rail keeps from a chain observer, so the person sees what it protects as well
as what it exposes. A public call adds `program`, `accounts` and `args` to
`chain-observer` (`exposed`). Every transaction adds `transaction` and `timing` to `rpc-provider`
(`exposed`).

#### `lez.messages.sign`

A signature by a public account over a message: an approval a program verifies, a proof of holding
an account.

```cddl
lez-message = { schema: "lez.message.v1", chain: tstr, account: tstr,
                domain: tstr .size (1..128), message: hex .size (0..32768),
                ? display: tstr .size (0..1000) }
```

The provider signs with BIP-340 Schnorr, by the account's key:

```text
digest = tagged_hash("LEZ/signed-message/v1", borsh(chain, domain, message))
```

`tagged_hash(tag, m) = SHA256(SHA256(tag) ‖ SHA256(tag) ‖ m)` as [BIP-340][bip-340] defines it;
`chain` and `domain` are borsh strings and `message` a borsh byte vector. The tag differs from
every LEZ transaction-hash prefix, so a message signature never authorizes a transaction, and the
chain is inside the digest, so a verifier MUST check it. A provider MUST NOT sign a bare digest,
and a private account's keys MUST NOT sign this. The prompt shows the `domain` and the message,
decoded where the provider knows the domain, otherwise `display` labelled as the requester's words
beside the hex. The receipt adds `signature` and `publicKey` (x-only).

Minimum disclosure: `signature` and `account` to `requester` (`exposed`).

### EVM

#### `evm.typed_data.sign`

An [EIP-712][eip-712] signature: a Safe transaction approval, a typed attestation.

```cddl
evm-typed-data = { schema: "evm.typed-data.v1", chain: tstr, account: tstr, typedData: { * any } }
```

The provider computes the EIP-712 digest from `typedData` itself, shows the document field by
field with its domain (verifying contract and chain), and MUST refuse a document whose domain
`chainId` differs from `chain`. An approval and the attestation that records it are two legs of one
decision. The receipt adds `signature` (65 bytes, with `v`).

#### `evm.messages.sign`

An [EIP-191][eip-191] `personal_sign` signature over `message` (hex), shown decoded as text where it
is UTF-8.

```cddl
evm-message = { schema: "evm.message.v1", chain: tstr, account: tstr, message: hex }
```

#### `evm.transactions.send`

This intent ships today in a first-party wallet with its own parameters: `calls`, `purpose`,
`chainId`, `from`, `tier`. It adopts the envelope additively ([below](#adopting-the-envelope)):
`effect` carries the same calls under `evm.calls.v1`, and a provider that accepts the envelope
treats `effect` as canonical when both are present.

```cddl
evm-calls = { schema: "evm.calls.v1", chain: tstr, ? from: tstr,
              calls: [+ { to: tstr, ? value: tstr, ? data: hex, ? gasLimit: tstr }] }
```

Provider-filled: nonce, gas and fees. Minimum disclosure: `payer`, `payee`, `amount` and `args` to
`chain-observer`, and `transaction` to `rpc-provider` (`exposed`).

### Bitcoin

#### `bitcoin.psbt.sign`

Signatures for the inputs of a [PSBT][bip-174] the person's keys can sign, without broadcasting.

```cddl
bitcoin-psbt = { schema: "bitcoin.psbt.v1", chain: tstr, psbt: tstr, ? inputs: [* uint] }
```

`psbt` is base64, version 0; `inputs` restricts signing to those indices. The provider computes
every input's sighash from the PSBT itself (BIP-143 for segwit v0, BIP-341/342 for taproot), shows
the inputs, outputs, fee and change, and signs only inputs whose keys it holds, including multisig
and tapscript inputs. The materialization is the list of sighashes it signs, committed as
`SHA-256(dCBOR(["logos.action.bitcoin.sighashes.v1", { "sighashes": [<32-byte bstr>…] }]))`, so a
group can fix it in `expect`. The receipt adds `psbt` with the partial signatures added and
`signed`, the indices signed.

Minimum disclosure: `signature` to `requester` (`exposed`). Broadcasting is the requester's.

### Monero

#### `monero.addresses.share`

The person's wallet mints a subaddress to be paid at, for a payment request.

```cddl
monero-address = { schema: "monero.address.v1", chain: tstr, ? amount: tstr, ? label: tstr }
```

The receipt adds `address` (a subaddress) and MUST be a subaddress never handed out before, since
the payee's wallet confirms a payment by amount at that address. Minimum disclosure: `payee` to
`requester` (`exposed`). Monero keeps the subaddress from a chain observer, so there is no
`chain-observer` row.

`monero.wallet.send` (a hand-off) and `monero.wallet.review_send` ship today and adopt the envelope
additively.

### Identity keys

A person's keys for an app's own purposes: authorship in a conversation, a key per context that
cannot be linked to their others.

#### `identity.keys.request`

```cddl
identity-key = { schema: "identity.key.v1", purpose: tstr, context: hex .size (0..128),
                 scheme: "ed25519" / "bip340" / "secp256k1" }
```

The provider derives a key deterministically from the person's recovery secret, the attested
requester, `purpose` and `context`, so the same inputs give the same key on any device restored
from that secret, and different contexts give unlinkable keys. The receipt adds `publicKey` and an
opaque `keyRef`, never the derivation path. Minimum disclosure: `publicKey` to `requester`.

#### `identity.records.sign`

```cddl
identity-record = { schema: "identity.record.v1", keyRef: tstr, domain: tstr .size (1..128),
                    record: hex .size (0..32768), ? display: tstr }
```

The provider signs `SHA-256(dCBOR(["logos.action.identity.record.v1",
{ "domain": domain, "record": <record bstr> }]))` with the key, by the key's scheme. It is
**grantable**: one approval may cover the requester's signatures under one `keyRef` and `domain`
until the grant ends, because a conversation signs every message. Each later signature goes
through the provider's module API under the grant. The receipt adds `signature`.

## Adopting the envelope

An intent that predates ACTION-INTENTS keeps its parameters and adds the envelope's as optional
ones. When a request carries `effect`, the provider treats it as canonical and refuses a request
whose legacy parameters disagree with it (`bad_request`). The receipt fields are added to its
result. Nothing breaks: an older requester sends no `effect`, and an older provider ignores it.

## Rules for wallet providers

Beyond the [provider rules](action-intents.md#rules-for-providers):

1. A provider MAY declare only some intents. A wallet that cannot sign messages does not declare
   `lez.messages.sign`.
2. The prompt for anything that moves value names the asset, amount, destination, fee and the
   account it acts from ([LP-0021][lp-0021]), and its source-verification status for a program
   call ([LP-0023][lp-0023]).
3. A provider asks for every transaction and every signature. "Always allow" applies only to
   grantable intents, and a standing policy the person sets in the wallet itself is the only other
   way past the prompt ([RFP-028][rfp-028]).
4. Remote services the wallet uses beyond the person's own node or RPC are disclosed, optional and
   off by default ([LP-0021][lp-0021]), and appear as observers in the disclosure it shows.

An app MAY provide these intents itself, for example a built-in wallet it falls back to. It is then
a provider like any other, and the person still chooses.

## Coverage

What a coordinating app needs from a person's wallet and signer, and where this profile stands.
The list is Muster's (each row is something it does today), so a wallet that provides this profile
can carry a Muster member's part of any action.

| Need | Intent | Status |
| --- | --- | --- |
| Share an account, or an address to be paid at, on LEZ | `lez.accounts.request`, `lez.addresses.share` | specified here |
| Pay, vote, or call a program on LEZ, public or private | `lez.transactions.send` | specified here |
| An approval a LEZ program verifies (a multisig's) | `lez.messages.sign` | specified here |
| A Safe approval and its attestation as one decision | `evm.typed_data.sign` with two legs | specified here |
| An EVM payment or contract call | `evm.transactions.send` | ships; envelope adoption specified here |
| A Bitcoin multisig or single-key input | `bitcoin.psbt.sign` | specified here |
| A Monero payment request, and sending XMR | `monero.addresses.share`; `monero.wallet.send` | specified here; ships |
| Authorship signatures in a conversation, without a prompt per message | `identity.records.sign` under a grant | specified here |
| A fresh key per context | `identity.keys.request` | specified here |
| Opening a sealed box addressed to the identity (a group key grant) | — | reserved: where decryption lives is open |
| FROST: key ceremony and signing rounds | — | reserved for a threshold profile |
| Monero multisig: key exchange rounds, then describe, sign, submit | — | reserved for a threshold profile |
| A secret a group shares (a private multisig's keys) | — | reserved for a threshold profile |

## Open questions

1. **The LEZ chain id.** CAIP-2 needs a registered `lez` namespace and a stable reference per
   zone. What does the node API report, and should the reference be a genesis hash?
2. **The private receiving key as a string.** Wallets encode `{npk, vpk}` differently. A single
   text form with a checksum belongs beside [LIP #538][lip-538].
3. **Names.** This profile names intents by chain family (`lez.*`, `evm.*`), as every wallet intent
   shipped so far does, because the host routes by name and one family-neutral name would put every
   wallet in every chooser. RFP-030 suggests `wallet.*`. Which should the registry use?
4. **EVM signatures through the signer manager.** Basecamp's EVM signer approves requests a module
   prepared through `signer_manager_module` (`evm.signing.approve`, by handle). Should
   `evm.typed_data.sign` and `evm.messages.sign` be provided over it, or replace the handle flow?
5. **Decryption by the identity key.** Opening a sealed box hands plaintext to the requester. Is
   that an intent at all, or a module call under a grant?

## Appendix A: CDDL

The effects above, collected, with the shared types.

```cddl
hex          = tstr .regexp "([0-9a-f]{2})*"
private-keys = { npk: hex, vpk: hex, ? identifier: hex }

wallet-effect = lez-accounts / lez-address / lez-transfer / lez-call / lez-message /
                evm-typed-data / evm-message / evm-calls / bitcoin-psbt /
                monero-address / identity-key / identity-record
```

Each effect's definition is in its section.

## References

- [ACTION-INTENTS](action-intents.md)
- [Logos Basecamp: app-to-app intents][intents]
- [λPrize LP-0021][lp-0021], [LP-0022][lp-0022], [LP-0023][lp-0023]
- [RFP-027: LEZ Node API][rfp-027], [RFP-028: LEZ Wallet API][rfp-028],
  [RFP-030: Core Module Standard API][rfp-030]
- [logos-signer-interface (`logos.signer/1`)][signer]
- [Wallet Technical Standard](../../blockchain/raw/wallet-technical-standard.md), [LIP #538][lip-538]
- [CAIP-2][caip-2], [CAIP-10][caip-10], [BIP-174][bip-174], [BIP-340][bip-340],
  [EIP-191][eip-191], [EIP-712][eip-712]
- [Muster][muster]

## Copyright

Copyright and related rights waived via [CC0](https://creativecommons.org/publicdomain/zero/1.0/).

[intents]: https://github.com/logos-co/logos-basecamp/blob/1bee480ba7a0bd30e7539f4e49df1d7efc69fc17/docs/app-to-app-intents.md
[lp-0021]: https://github.com/logos-co/lambda-prize/blob/master/prizes/LP-0021.md
[lp-0022]: https://github.com/logos-co/lambda-prize/blob/master/prizes/LP-0022.md
[lp-0023]: https://github.com/logos-co/lambda-prize/blob/master/prizes/LP-0023.md
[rfp-027]: https://github.com/logos-co/rfp/pull/205
[rfp-028]: https://github.com/logos-co/rfp/pull/307
[rfp-030]: https://github.com/logos-co/rfp/pull/310
[signer]: https://github.com/logos-co/logos-signer-interface
[lip-538]: https://github.com/logos-co/logos-lips/pull/538
[caip-2]: https://github.com/ChainAgnostic/CAIPs/blob/main/CAIPs/caip-2.md
[caip-10]: https://github.com/ChainAgnostic/CAIPs/blob/main/CAIPs/caip-10.md
[bip-174]: https://github.com/bitcoin/bips/blob/master/bip-0174.mediawiki
[bip-340]: https://github.com/bitcoin/bips/blob/master/bip-0340.mediawiki
[eip-191]: https://eips.ethereum.org/EIPS/eip-191
[eip-712]: https://eips.ethereum.org/EIPS/eip-712
[muster]: https://github.com/corpetty/muster
