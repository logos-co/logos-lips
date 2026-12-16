# EVM-WALLET-INTENTS

| Field | Value |
| --- | --- |
| Name | EVM Wallet Intents |
| Status | raw |
| Type | RFC |
| Category | Standards Track |
| Tags | wallet, intents, provider sdk, evm, ethereum, basecamp |
| Editor | Corey Petty <corey@logos.co> |
| Contributors | |

## Abstract

This document is the EVM wallet profile of [ACTION-INTENTS](action-intents.md). It defines the
intents through which an app asks the person's wallet, on Ethereum or another EVM chain, to share
an account, send transactions, or sign typed data or a message. For each it fixes the effect
schemas, what the wallet fills in, the materialization, the disclosure and the receipt. It also
records how the EVM intents that ship in Logos Basecamp today adopt the envelope.

## Motivation

Logos Basecamp already ships an EVM wallet stack: a wallet app that sends, a Signer that approves,
and platform modules for keys, sending and RPC. One send intent ships, `evm.transactions.send`, and
signatures reach the person through a request an app registers with the signer manager by module
call and then raises as `evm.signing.approve`. There is no shipped intent for sharing an account or
for signing typed data or a message as an action of its own, and the send intent cannot be bound to
an action decided elsewhere.

This profile fills those gaps on the envelope, and lets the shipped intents keep working.

## Scope

In scope: the intents below; how `evm.transactions.send` and `evm.signing.approve` adopt the
envelope.

Out of scope:

- **Reads** (balances, nonces, history, verified reads): module calls, for example to
  `eth_rpc_module`.
- **The signer manager and `logos.signer/1`** ([logos-signer-interface][signer]), below the
  provider.
- **Intents outside the envelope:** `wallets.unlock`, `evm.accounts.manage`,
  `keystore.accounts.open`, `evm.rpc.configure`, `evm.verified_routing.operate`. They move nothing;
  a requirement may name one as its remedy.
- **Smart accounts and multisig contracts as signers.** A Safe approval is typed data signed by an
  owner (below); executing it is a call.

## Encoding

As [ACTION-INTENTS](action-intents.md), with these values:

| Value | Encoding |
| --- | --- |
| Chain | [CAIP-2][caip-2] `eip155:<chainId>`. |
| Account | [CAIP-10][caip-10] `eip155:<chainId>:<address>`. |
| Address, bytes | `0x`-prefixed lowercase hex. Addresses are lowercase in effects, since the effect digest is taken over the string; a prompt shows them with their [EIP-55][eip-55] checksum. |
| Amount | Decimal digits, in wei or the token's base units. |
| Asset | `native`, or the token as a [CAIP-19][caip-19] asset id, `eip155:<chainId>/erc20:<address>`. |

## The intents

| Intent | Effect schemas | Materialization | Requester can know it beforehand |
| --- | --- | --- | --- |
| `evm.accounts.select` | `evm.accounts.v1` | none | — |
| `evm.transactions.send` | `evm.transfer.v1`, `evm.calls.v1` | the transaction hashes | no |
| `evm.typed_data.sign` | `evm.typed-data.v1` | the EIP-712 digest | yes, from the effect |
| `evm.messages.sign` | `evm.message.v1` | the EIP-191 digest | yes, from the effect |

### `evm.accounts.select`

The person chooses which of their accounts the requester may name. On an EVM chain the account is
also the address it is paid at, so this serves as address sharing too.

```cddl
evm-accounts = { schema: "evm.accounts.v1", chain: tstr, ? count: "one" / "many" }
```

The receipt adds `accounts: [{ account, ? label }]`. The provider MUST NOT return an account the
person did not pick, nor reveal how many they hold. An EVM account's whole history is public, so
the prompt SHOULD say that the requester can read everything the account has done.

Disclosure: no observer outside the request.

### `evm.transactions.send`

The wallet builds, prices, shows, signs and broadcasts one transaction, or several in order.

```cddl
evm-transfer = { schema: "evm.transfer.v1", chain: tstr, ? from: tstr,
                 asset: tstr, to: tstr, amount: tstr, ? feeCap: tstr }
evm-calls    = { schema: "evm.calls.v1", chain: tstr, ? from: tstr,
                 calls: [1*8 { to: tstr, ? value: tstr, ? data: tstr, ? gasLimit: tstr }],
                 ? tier: "slow" / "normal" / "fast", ? feeCap: tstr }
```

- A token transfer is built as the token's `transfer(to, amount)`.
- `calls` are sent in order. The chain does not make them atomic: an early call can land and a
  later one fail ([ACTION-INTENTS, Legs](action-intents.md#legs)).
- **Provider-filled:** the nonce (from one nonce ledger per account and chain), gas limits not
  given, the [EIP-1559][eip-1559] fee fields within `feeCap`, and signatures.
- **Materialization:** the transaction hashes. A requester cannot know them beforehand, since the
  nonce, the fees and the signature are the wallet's. It sends `expect.effect`, and checks each
  transaction it reads back by hash: chain id, sender, recipient, value and data.
- **Receipt:** adds `transactions: [{ hash?, state }]`, one per call, `from` and `fee`. `state` is
  `submitted` only when every call was broadcast.
- **The prompt** decodes each call: a token transfer as asset, amount and recipient, an approval as
  the allowance granted and to whom, and anything it cannot decode marked undecoded.

**Disclosure.** An EVM transaction has no private variant.

| Observer | Field | When |
| --- | --- | --- |
| `chain-observer` | `payer` (sender), `payee` (recipient or, for a token, the address in the calldata), `amount`, `args` (calldata), the nonce, the fee, the signature and so the public key, `timing` | once included; checkable on the ledger |
| `p2p-peer` | `transaction` | from broadcast, before inclusion, unless sent through a private relay (then a `service` row naming it) |
| `rpc-provider` | `transaction`, and the network address that sent it | at broadcast, unless through a proxy (the row's `name`) |
| `rpc-provider` | `payer`, `payee`, `amount`, `args` | **before the prompt**, when the wallet estimates gas or prices the transaction |

A wallet that estimates gas before showing the prompt has already told its endpoint what the
transaction does. Its prompt MUST say so, since declining does not undo it. With verified routing,
reads are checked against a light client, but a broadcast is still forwarded to an execution
endpoint on trust: a `service` row names it.

### `evm.typed_data.sign`

An [EIP-712][eip-712] signature: a Safe transaction approval, an attestation, a permit.

```cddl
evm-typed-data = { schema: "evm.typed-data.v1", chain: tstr, account: tstr,
                   typedData: { types: { * tstr => any }, primaryType: tstr,
                                domain: { * tstr => any }, message: { * tstr => any } } }
```

- **Materialization:** `keccak256(0x1901 ‖ domainSeparator ‖ hashStruct(message))`, which the
  requester computes from the effect and sends in `expect.materialization`.
- The provider shows the document field by field, with its domain. When the domain has a
  `chainId`, it MUST equal `chain`. When the domain has none, the prompt MUST say that the
  signature is valid on every chain; when it has no `verifyingContract`, that it is valid for any
  contract that accepts the domain.
- A typed approval of value (a Safe transaction, a permit) is decoded like a transaction:
  what it lets move, and to whom.
- An approval and the attestation that records it are two legs of one decision.
- **Receipt:** adds `signature` (65 bytes, `r ‖ s ‖ v`).

Disclosure: no observer outside the request. A Safe approval's signature becomes public when the
Safe transaction executes; that is the execution's row.

### `evm.messages.sign`

An [EIP-191][eip-191] `personal_sign` signature.

```cddl
evm-message = { schema: "evm.message.v1", chain: tstr, account: tstr,
                message: tstr, ? display: tstr .size (0..1000) }
```

`message` is the bytes signed, in hex; the provider shows them as text when they are UTF-8, and
otherwise the requester's `display`, labelled as the requester's words, beside the hex.

- **Materialization:** `keccak256("\x19Ethereum Signed Message:\n" ‖ len(message) ‖ message)`,
  computed by the requester.
- EIP-191 does not commit to a chain. The prompt MUST say that the signature is valid on every
  chain and for any verifier, and a requester that needs it bound puts the chain, a domain and a
  nonce in the message (as [EIP-4361][eip-4361] does).
- **Receipt:** adds `signature`.

Disclosure: no observer outside the request.

## The intents that ship today

**`evm.transactions.send`** is provided by the Ethereum wallet app (`eth_wallet_ui` 0.2.1), with
parameters `calls`, `purpose`, `chainId`, `from` and `tier`. It adopts the envelope additively:

- its parameters stay; `effect` (`evm.calls.v1`) is canonical when present, and a request whose
  parameters disagree with it is a `bad_request`;
- `chainId` is the number in `chain`;
- its answer `{ status, requestId, hash, hashes }` stays, and the receipt fields are added;
- **failure:** today its `failed` can follow a broadcast that may have gone out (the node accepted
  the transaction and returned no hash, or the connection failed after the bytes left), and its
  `stuck` likewise. Until it adopts the envelope's failure rule, requesters MUST treat its `failed`
  as indeterminate.

**`evm.signing.approve`** (`{ handle }`, provided by Basecamp's Signer) shows a request the
requester registered with `signer_manager_module` by module call (`request_approval`), and the
person approves or declines it there. It is a preparation step, not an envelope intent:

- the requester names a platform module, not a provider the person chose;
- the manager computes every digest itself and checks every signature before it returns it;
- it MAY adopt the envelope additively: the requester adds `effect` and `expect.materialization`
  (the digests it computed), and the Signer refuses when the manager's digests differ.

A request through the manager may carry an opaque `digest` leg, which the Signer shows as something
it cannot display. That is not an action under this profile: a provider never signs bytes in place
of an effect it can show.

## Rules for EVM wallet providers

Beyond the [provider rules](action-intents.md#rules-for-providers):

1. A provider MAY declare only some of these intents.
2. The prompt names the chain by name and id, the account it acts from, and for value: the asset,
   amount, recipient and fee cap.
3. A provider asks the person for every transaction and every signature.
4. A provider that serves accounts to any module without asking (the signer manager's `accounts`
   does today) undoes rule 8 of ACTION-INTENTS for every module beside it; it SHOULD say so.

## Coverage

What a coordinating app needs from a person's EVM wallet. Each row is something Muster does today.

| Need | Intent | Today |
| --- | --- | --- |
| Where a member is paid | `evm.accounts.select` | Muster reads the account from the keystore |
| Pay a share of a bill in ETH or a token; settle up; send to a member | `evm.transactions.send` | Muster calls `tx_sender_module` and refuses a prepared transaction that differs from what the room agreed |
| Execute a Safe transaction | `evm.transactions.send` | the same |
| A Safe approval and Muster's attestation of it, as one decision | `evm.typed_data.sign`, two legs | `request_approval` with a typed leg and an opaque digest leg, then `evm.signing.approve`; test chains only |
| An EIP-191 approval over binary bytes | `evm.messages.sign` | not possible through the manager, whose message leg takes text only |

## Open questions

1. **Two ways to sign.** Should signatures go through envelope intents a provider the person
   chooses answers, or through the signer manager by module call and `evm.signing.approve`? The
   second is what ships; the first lets a third-party wallet or a bridge to a phone wallet answer.
2. **`evm.signing.approve` approves Bitcoin PSBTs too.** Its name says EVM. Should it become a
   family-neutral platform intent?
3. **Call bundles.** [EIP-5792][eip-5792] (`wallet_sendCalls`) lets a wallet say whether it can
   make a bundle atomic. Should `evm.calls.v1` ask for atomicity, for wallets that can give it?
4. **Gas estimation before consent.** Should a provider be required to price a transaction without
   telling its endpoint the calldata before the person approves, for example with a local
   simulation?
5. **Purpose length.** The shipped wallet refuses a purpose over 256 characters; ACTION-INTENTS now
   takes the same limit.

## References

- [ACTION-INTENTS](action-intents.md), [LEZ-WALLET-INTENTS](lez-wallet-intents.md)
- [Logos Basecamp: app-to-app intents][intents]
- [logos-signer-interface][signer], [logos-signer-manager-module][signer-manager],
  [logos-eth-wallet-ui][eth-wallet-ui], [logos-evm-signer-ui][evm-signer-ui],
  [logos-evm-tx-sender-module][tx-sender]
- [CAIP-2][caip-2], [CAIP-10][caip-10], [CAIP-19][caip-19]
- [EIP-55][eip-55], [EIP-191][eip-191], [EIP-712][eip-712], [EIP-1559][eip-1559],
  [EIP-4361][eip-4361], [EIP-5792][eip-5792]
- [Muster][muster]

## Copyright

Copyright and related rights waived via [CC0](https://creativecommons.org/publicdomain/zero/1.0/).

[intents]: https://github.com/logos-co/logos-basecamp/blob/1bee480ba7a0bd30e7539f4e49df1d7efc69fc17/docs/app-to-app-intents.md
[signer]: https://github.com/logos-co/logos-signer-interface
[signer-manager]: https://github.com/logos-co/logos-signer-manager-module/blob/8ed1bd95/docs/specs.md
[eth-wallet-ui]: https://github.com/logos-co/logos-eth-wallet-ui/tree/f2c22af1
[evm-signer-ui]: https://github.com/logos-co/logos-evm-signer-ui/blob/56c343b7/docs/specs.md
[tx-sender]: https://github.com/logos-co/logos-evm-tx-sender-module/tree/37629bbe
[caip-2]: https://github.com/ChainAgnostic/CAIPs/blob/main/CAIPs/caip-2.md
[caip-10]: https://github.com/ChainAgnostic/CAIPs/blob/main/CAIPs/caip-10.md
[caip-19]: https://github.com/ChainAgnostic/CAIPs/blob/main/CAIPs/caip-19.md
[eip-55]: https://eips.ethereum.org/EIPS/eip-55
[eip-191]: https://eips.ethereum.org/EIPS/eip-191
[eip-712]: https://eips.ethereum.org/EIPS/eip-712
[eip-1559]: https://eips.ethereum.org/EIPS/eip-1559
[eip-4361]: https://eips.ethereum.org/EIPS/eip-4361
[eip-5792]: https://eips.ethereum.org/EIPS/eip-5792
[muster]: https://github.com/corpetty/muster
