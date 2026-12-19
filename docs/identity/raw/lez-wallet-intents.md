# LEZ-WALLET-INTENTS

| Field | Value |
| --- | --- |
| Name | LEZ Wallet Intents |
| Status | raw |
| Type | RFC |
| Category | Standards Track |
| Tags | wallet, intents, provider sdk, lez, basecamp |
| Editor | Corey Petty <corey@logos.co> |
| Contributors | |

## Abstract

This document is the Logos Execution Zone (LEZ) wallet profile of
[ACTION-INTENTS](action-intents.md). It defines the intents through which an app asks the
person's LEZ wallet to let it name an account, give an address to be paid at, give a key for
approvals, send a transaction, or sign a message. For each it fixes the effect schemas, what the
wallet fills in, the materialization, the disclosure, and the receipt.

Its purpose is interchangeability. An app written against any wallet SDK that raises these intents
works with any LEZ wallet that provides them, and the person, not the app, chooses the wallet.
Other chain families get their own profiles.

## Motivation

Several teams are building LEZ wallets and Wallet Provider SDKs ([LP-0021][lp-0021]), and each
defines its own request surface. An app built on one of them works with that wallet only. The
Basecamp documentation asks for a "published, versioned registry: name, parameter schema, result
schema, semantics, compatibility policy" ([Basecamp, app-to-app intents §7][intents]), and RFP-030
says such a standard "may suit a LIP written with the teams building wallet UIs"
([RFP-030][rfp-030]).

Built on ACTION-INTENTS, every request can also bind the wallet to an action decided elsewhere,
which a coordinating app such as [Muster][muster] needs when it hands each member's part of a group
decision to that member's own wallet. A single-user dApp loses nothing by it.

## Scope

In scope: the intents below, their effects, materializations, disclosure and receipts.

Out of scope:

- **Reads.** Balances, state, history and transaction status are module calls: public state from
  the node API ([RFP-027][rfp-027]), the wallet's own data through the wallet module's API under
  Logos Core grants ([RFP-028][rfp-028]). A private account's balance MUST NOT be readable by an
  app the person has not granted that account ([LP-0021][lp-0021]).
- **The wallet module's API** ([RFP-028][rfp-028]). A provider will usually be built on it.
- **Accounts a group shares** (shared private accounts, a private multisig's keys), reserved for a
  threshold profile.
- **Intents outside the envelope**, such as unlocking the wallet or managing accounts.

## Encoding

As [ACTION-INTENTS](action-intents.md), with these values:

| Value | Encoding |
| --- | --- |
| Chain | [CAIP-2][caip-2]: `lez:<reference>`, the reference being the zone's chain id as its node reports it. |
| Account | [CAIP-10][caip-10]: `<chain>:<base58 account id>`. A blinded address is an account id and takes the same form. |
| Handle | `{ "handle": <hex> }`: a per-requester name for a private account ([below](#lezaccountsselect)). |
| Initial key | Hex of the 33-byte initial key a never-used public account is admitted by (a key-type byte, then the key commitment). |
| Receiving keys | `{ "npk": <hex>, "vpk": <hex> }`: a private account's public keys. |
| Amount | A string of decimal digits in the asset's base units. |
| Asset | `native`, or the token's definition account (an Account). |

A provider refuses a value it cannot parse with `bad_request`, and does not guess. A provider that
does not serve the effect's chain answers `failed` without prompting. Every prompt names the chain
([LP-0022][lp-0022]).

## The intents

Every intent takes the [envelope](action-intents.md#the-envelope) and declares the `provides` entry
of [ACTION-INTENTS Appendix A](action-intents.md#appendix-a-cddl). None is a hand-off.

| Intent | Effect schema | Materialization | Requester can compute it |
| --- | --- | --- | --- |
| `lez.accounts.select` | `lez.accounts.v1` | none | — |
| `lez.addresses.share` | `lez.address.v1` | none | — |
| `lez.keys.request` | `lez.key.v1` | none | — |
| `lez.transactions.send` | `lez.transfer.v1`, `lez.call.v1` | the transaction hash | no |
| `lez.messages.sign` | `lez.message.v1` | the message digest | yes |

Every prompt says what the requester will receive in the receipt, since that is what the request
discloses to the requester.

### `lez.accounts.select`

The person chooses which of their accounts the requester may name. The requester gets a name for
each account it can use in later requests; it does not by default get a private account's id.

```cddl
lez-accounts = { schema: "lez.accounts.v1", chain: tstr,
                 ? kinds: [+ ("public" / "private")], ? count: "one" / "many",
                 ? id: "handle" / "account" }
```

The receipt adds `accounts: [{ ref, kind, ? label }]`:

- For a **public** account, `ref` is the Account. Its id is public anyway.
- For a **private** account, `ref` is a handle by default. A handle is stable for one attested
  requester and one account, unlinkable across requesters, and resolvable only by the wallet when
  that same requester names it back, in `from` or `account` below. A provider SHOULD derive it from
  the wallet's seed, so that it survives a restore: for example HMAC-SHA-256 under a key derived
  from the seed, over the requester's name and the account id.
- With `id: "account"`, a private account's `ref` is its account id. The prompt MUST say that this
  gives the requester the account's id, which is otherwise not public.

The provider MUST NOT return an account the person did not pick, and MUST NOT reveal how many they
hold. A handle authorizes nothing: every later request that names it is decided on its own.

Disclosure: no observer outside the request.

### `lez.addresses.share`

The person gives an address at which the requester, or whoever the requester passes it to, can pay
them. How the payer will pay decides what the address must be, so the requester says which it
needs.

```cddl
lez-address = { schema: "lez.address.v1", chain: tstr,
                payment: "public" / "clear" / "sealed",
                ? account: tstr / handle, ? asset: tstr, ? amount: tstr }
```

`account` names the account to receive into, when the requester already has a name for it;
otherwise the person chooses. The receipt adds `payment` and, by form:

| `payment` | The payer | The receipt gives | The requester learns |
| --- | --- | --- | --- |
| `public` | any sender, paying a public account | `account`, and `initialKey` while the account has never been used | the public account |
| `clear` | a public sender, or a private one publishing in the clear | `address`, a fresh blinded address of a private account, and `bound` | a pseudonym only |
| `sealed` | a private sender sealing the payment | `keys` (receiving keys), and `factor` when the wallet wants the payment at a blinded address | the private account: the keys give its id |

- **Public.** A never-used public account can be paid only by its initial key, so the provider
  MUST include `initialKey` until the account's first transaction.
- **Clear.** A clear payment to a blinded address settles only once a recovery binding for it is on
  chain. The provider MUST publish one, a private transaction it pays for. It answers `bound: true`
  once the binding is on chain, or `bound: false` with a `job` while it is still proving, in which
  case the requester MUST NOT hand the address out until it reads the binding on chain. Every
  payment to one blinded address is linked to the others, so the provider SHOULD give a fresh
  address per request unless the person chooses to reuse one, and MUST say when it reuses one.
- **Sealed.** The receiving keys give the account id, so the requester, and anyone it passes them
  to, can link every address of this account it is given. The prompt MUST say so.

Disclosure, for the address itself (what a payment then discloses is in
[`lez.transactions.send`](#leztransactionssend)):

| `payment` | Rows |
| --- | --- |
| `public` | none until paid |
| `clear` | `address` to `chain-observer`: the binding publishes that the address was registered, and by which transaction |
| `sealed` | none: the keys never go on chain |

### `lez.keys.request`

A public key the wallet derives for the requester, for approvals a program verifies or for proving
who signed something.

```cddl
lez-key = { schema: "lez.key.v1", chain: tstr, domain: tstr .size (1..128),
            context: hex .size (0..256) }
```

The provider derives a BIP-340 key deterministically from the wallet's seed, the attested
requester, `chain`, `domain` and `context`, so the same inputs give the same key on any device
restored from that seed, and different contexts give keys no one can link. The receipt adds
`publicKey` (32 bytes, x-only). Disclosure: no observer outside the request.

These keys are not account keys. On LEZ v0.4 an account's signing key rotates with each nonce, so a
signature by it says nothing once the account has transacted again; a key derived for a purpose
stays the same.

### `lez.transactions.send`

The wallet builds, simulates, shows, signs and submits one transaction.

```cddl
lez-transfer = { schema: "lez.transfer.v1", chain: tstr, ? from: tstr / handle,
                 asset: tstr, to: recipient, amount: tstr,
                 ? seal: bool, ? feeCap: tstr }
lez-call     = { schema: "lez.call.v1", chain: tstr, ? from: tstr / handle,
                 program: tstr,
                 accounts: [* { account: tstr, signer: bool, writable: bool }],
                 instruction: hex, ? private: bool, ? feeCap: tstr }
recipient    = { account: tstr, ? initialKey: hex } /
               { address: tstr } /
               { keys: { npk: hex, vpk: hex }, ? factor: hex }
```

- `from` absent: the person chooses. A handle names the private account it stands for.
- `to` is any receipt of `lez.addresses.share`: a public account (with its initial key while it is
  unused), a bound blinded address, or receiving keys.
- `seal`, for a private sender paying an address in the clear or by keys, chooses a sealed message
  (the default where the recipient's keys are known) or a clear publication.
- For a call, `instruction` and `accounts` are the program's instruction and the accounts it names,
  as the zone's transaction format defines them. The prompt shows the program, its
  source-verification status where a registry gives one ([LP-0023][lp-0023]), and the call's effects
  (assets moved, approvals granted, and to whom) decoded from the program's interface, or marked
  undecoded where the wallet cannot decode it ([LP-0021][lp-0021]).
- The provider SHOULD simulate before prompting, and MUST NOT submit a transaction whose simulation
  fails ([RFP-028][rfp-028]). It refuses a clear payment to an unbound address rather than build
  one that fails on chain.
- **Provider-filled:** the nonce, the fee within `feeCap`, signatures, keys rotated to, and for a
  private execution every note, nullifier, proof and blinded alias.
- **Materialization:** the transaction hash. On LEZ v0.4 each public signature is bound to the key
  the account rotates to, which only the wallet holds, so a requester cannot compute the hash
  beforehand. It sends `expect.effect`, and checks the transaction it reads back by `txHash`
  against the effect.
- **Receipt:** adds `txHash` (when `submitted`), `from` (as the request named it, or as the person
  chose it: a handle for a private account), and `fee`. A provider still proving near the host's
  deadline answers `accepted` with a `job`, and submits without asking again.
- **Failure:** providers of this profile meet the failure rule of ACTION-INTENTS: `failed` means
  nothing was or will be submitted.

**Disclosure**, from what a transaction publishes ([LEZ, what a private transaction
reveals][lez-leaks]). To `chain-observer`, by sender and recipient:

| Sender → recipient | `amount` | `payer` | `payee` |
| --- | --- | --- | --- |
| public → public account | published | the account id | the account id |
| public → blinded address | published | the account id | the address, linked to every payment to it |
| public → receiving keys | published | the account id | the address the wallet pays at (the account id, unless a factor is given) |
| private → public account | published | a blinded alias | the account id |
| private → blinded address, clear | published | a fresh blinded alias | the address |
| private → receiving keys, sealed | not published | not published | not published |

And for every transaction:

- `chain-observer`: `timing` (when it lands), the validity window, and the fee: a public signer's
  account id and nonce, or a private fee's reserve and its payer's alias, which links the payer
  to the transaction when it is also the sender;
- `chain-observer`, for a private transaction: the number of private actions, padded, and for a
  sealed payment that a sealed message was sent and its padded size;
- `chain-observer`, for a call: the public actors it names and the messages that cross from
  private to public actors, in full;
- `rpc-provider`: `transaction` and the network address that submitted it, unless the wallet
  submits through a relay or Tor, which is then the row's `name`.

Each `chain-observer` row can be checked against the ledger after a test transaction.

### `lez.messages.sign`

A signature, by a key from `lez.keys.request`, over a message: an approval a program verifies, a
proof of holding a key.

```cddl
lez-message = { schema: "lez.message.v1", chain: tstr, domain: tstr .size (1..128),
                context: hex .size (0..256), message: hex .size (0..32768),
                ? display: tstr .size (0..1000) }
```

The provider derives the key for (`chain`, `domain`, `context`) as `lez.keys.request` does, and
signs with BIP-340 Schnorr:

```text
digest = tagged_hash("LEZ/signed-message/v1", borsh(chain, domain, message))
```

`tagged_hash(tag, m) = SHA256(SHA256(tag) ‖ SHA256(tag) ‖ m)` as [BIP-340][bip-340] defines it;
`chain` and `domain` are borsh strings and `message` a borsh byte vector. The tag differs from every
LEZ transaction-hash prefix, so a message signature never authorizes a transaction; the chain is
inside the digest, so a verifier MUST check it. A provider MUST NOT sign a bare digest. The prompt
shows the `domain` and the message, decoded where the provider knows the domain, otherwise
`display` labelled as the requester's words beside the hex. The receipt adds `signature` and
`publicKey`. Disclosure: no observer outside the request.

## Rules for LEZ wallet providers

Beyond the [provider rules](action-intents.md#rules-for-providers):

1. A provider MAY declare only some of these intents.
2. The prompt for a payment or call names the asset, amount, destination, fee and the account it
   acts from, and the program's source-verification status for a call ([LP-0021][lp-0021],
   [LP-0023][lp-0023]).
3. A provider asks the person for every transaction and every signature.
4. Remote services the wallet uses beyond the person's own node are disclosed, optional and off by
   default ([LP-0021][lp-0021]), and appear as `service` rows.

An app MAY provide these intents itself, for example a built-in wallet it falls back to. It is then
a provider like any other, and the person still chooses.

## Coverage

What a coordinating app needs from a person's LEZ wallet. Each row is something Muster does today
on LEZ, so a wallet that provides this profile can carry a Muster member's part.

| Need | Intent |
| --- | --- |
| Name an account to act from, without learning a private one's id | `lez.accounts.select` |
| Collect where each member is paid, publicly or privately | `lez.addresses.share` |
| Fund a member's new account | `lez.addresses.share` with `public` (the initial key), then `lez.transactions.send` |
| Pay a share of a bill, publicly or privately | `lez.transactions.send` with `lez.transfer.v1` |
| Vote on, propose or execute a multisig transaction; call a quest or circle program | `lez.transactions.send` with `lez.call.v1` |
| An approval key a multisig program verifies, and approvals by it | `lez.keys.request`, `lez.messages.sign` |
| A private multisig's group secret, proving its execution | reserved for a threshold profile |

## Open questions

1. **The chain id.** CAIP-2 needs a registered `lez` namespace and a stable reference per zone.
   What does the node API report, and should the reference be a genesis hash?
2. **Text forms.** A person often has to paste an address. A public account with its initial key,
   receiving keys, and keys with a factor each need one checksummed text form, beside the address
   encoding work in [LIP #538][lip-538].
3. **Calls on the actor model.** `lez.call.v1` names accounts with signer and writable flags. Should
   it carry the zone's own access list, or a program's IDL call (as SPEL writes it), so a wallet
   can decode it without the program's interface?
4. **Clear addresses cost a transaction.** Binding a blinded address is a private transaction the
   receiver pays for. Should a wallet keep a stock of bound addresses, and should a payer holding
   the keys bind it instead, as the reference wallet does?
5. **Names.** This profile names intents by chain family, as every wallet intent shipped so far
   does. RFP-030 suggests `wallet.*`. Which should the registry use?

## Appendix A: CDDL

```cddl
hex    = tstr .regexp "([0-9a-f]{2})*"
handle = { handle: hex }

lez-effect = lez-accounts / lez-address / lez-key / lez-transfer / lez-call / lez-message
```

Each effect's definition is in its section.

## References

- [ACTION-INTENTS](action-intents.md)
- [Logos Basecamp: app-to-app intents][intents]
- [LEZ: private accounts, addresses and the mailbox][lez-private], [LEZ: what a private transaction reveals][lez-leaks]
- [λPrize LP-0021][lp-0021], [LP-0022][lp-0022], [LP-0023][lp-0023]
- [RFP-027: LEZ Node API][rfp-027], [RFP-028: LEZ Wallet API][rfp-028],
  [RFP-030: Core Module Standard API][rfp-030]
- [LIP #538][lip-538]
- [CAIP-2][caip-2], [CAIP-10][caip-10], [BIP-340][bip-340]
- [Muster][muster]

## Copyright

Copyright and related rights waived via [CC0](https://creativecommons.org/publicdomain/zero/1.0/).

[intents]: https://github.com/logos-co/logos-basecamp/blob/1bee480ba7a0bd30e7539f4e49df1d7efc69fc17/docs/app-to-app-intents.md
[lez-private]: https://github.com/logos-blockchain/logos-execution-zone/blob/57112d177/docs/lez-guide/src/build/private-accounts.md
[lez-leaks]: https://github.com/logos-blockchain/logos-execution-zone/blob/57112d177/docs/lez-guide/src/privacy/what-leaks.md
[lp-0021]: https://github.com/logos-co/lambda-prize/blob/master/prizes/LP-0021.md
[lp-0022]: https://github.com/logos-co/lambda-prize/blob/master/prizes/LP-0022.md
[lp-0023]: https://github.com/logos-co/lambda-prize/blob/master/prizes/LP-0023.md
[rfp-027]: https://github.com/logos-co/rfp/pull/205
[rfp-028]: https://github.com/logos-co/rfp/pull/307
[rfp-030]: https://github.com/logos-co/rfp/pull/310
[lip-538]: https://github.com/logos-co/logos-lips/pull/538
[caip-2]: https://github.com/ChainAgnostic/CAIPs/blob/main/CAIPs/caip-2.md
[caip-10]: https://github.com/ChainAgnostic/CAIPs/blob/main/CAIPs/caip-10.md
[bip-340]: https://github.com/bitcoin/bips/blob/master/bip-0340.mediawiki
[muster]: https://github.com/corpetty/muster
