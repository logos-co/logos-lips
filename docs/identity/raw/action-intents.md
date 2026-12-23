# ACTION-INTENTS

| Field | Value |
| --- | --- |
| Name | Action Intents |
| Status | raw |
| Type | RFC |
| Category | Standards Track |
| Tags | intents, app-to-app, disclosure, consent, provenance, basecamp |
| Editor | Corey Petty <corey@logos.co> |
| Contributors | |

## Abstract

This document defines the **action envelope**: what every app-to-app intent that asks a module to
act on the person's behalf carries, and what the module that performs it must check, show and
return. The envelope states the action's effect, what it needs and touches, how it was agreed,
and where each of its inputs came from. The provider re-derives what it will do from the effect,
refuses on any mismatch with what the requester expects, shows the person what will happen
(including what becomes visible to whom outside the request), and returns a receipt that commits
to what it did.

Profiles define the intents of one kind of provider on top of this envelope, one document per
chain family or provider class. The first is [LEZ-WALLET-INTENTS](lez-wallet-intents.md).

## Motivation

Logos apps compose through Basecamp's app-to-app intents: a request names a capability, the
person chooses which installed app services it, and one result comes back
([Basecamp, app-to-app intents][intents]). That mechanism routes requests. It says nothing about
what a request means, and it cannot check that a provider shows the person what it actually does:
"A provider decides what you see" ([§6][intents]). Every provider today defines its own
parameters.

[Muster][muster] coordinates actions among people inside a conversation: payments, multisig
approvals and votes, bill splits, file shares. It acts against wallets, signers, chain RPCs,
storage and other modules, so for every action it has had to answer the questions a person needs
answered before agreeing to anything: what will it do, what is needed, what will it touch, who
will see what, and how do we agree. It answers them with an action manifest declared by the code
that performs the action ([Muster, the action manifest][manifest]), and it enforces, as
invariants, that what is signed is re-derived from what was reviewed and refused on mismatch, and
that nothing is signed whose inputs cannot be accounted for ([Muster, invariants][invariants]).

None of that needs a conversation. This document takes the parts of that model that hold between
independent apps and providers, and makes them the envelope every action intent carries, so that:

- a person sees the same answers, in the same terms, whichever app asks and whichever provider
  acts;
- a requester that hands off an action decided elsewhere (by other people, or at an earlier step)
  can bind the provider to exactly that action;
- providers of one kind are interchangeable, because a profile fixes what their intents mean.

## Scope

In scope: the envelope's fields and encoding; the effect digest; requirements and touches;
disclosure rows and where they come from; expectation, agreement, provenance and legs; the
receipt; the rules for providers, requesters and profiles; what a conformance suite checks.

Out of scope:

- **Routing and choosing.** Basecamp's intents do that, and this document inherits their names,
  error codes, limits and deadlines.
- **What a specific provider does.** Profiles define it.
- **Reads that need no decision.** A read is a module call under Logos Core's grants, not an
  intent.
- **Intents that act only on the provider's own state** and move nothing: unlocking a wallet,
  configuring a node, opening a management screen ([below](#intents-outside-the-envelope)).
- **Standing approvals.** Actions a person lets an app take without a prompt each time (routine
  authorship signatures, a connector paying per request) are later steps under terms the person
  set once. They are module calls to a known module, not intents, and the host cannot route them
  past its consent step. The platform has no common home for them yet: the signer manager has its
  unlock terms (`request_unlock`, [logos-signer-manager-module][signer-manager]), and other
  providers have their own. Host grants created by an intent choice are proposed in
  [logos-basecamp#598][basecamp-598] and [logos-basecamp#667][basecamp-667]; that is where a common
  form for them is being decided. Nothing here specifies them.
- **Authorizing module-to-module calls.** A host that refuses a module call unless it matches an
  agreed effect could key on the effect digest; that policy is not specified here.

## Terminology

The key words "MUST", "MUST NOT", "REQUIRED", "SHALL", "SHALL NOT", "SHOULD", "SHOULD NOT",
"RECOMMENDED", "MAY", and "OPTIONAL" in this document are to be interpreted as described in
[RFC 2119](https://www.ietf.org/rfc/rfc2119.txt).

- **Requester:** the app that raises the intent.
- **Provider:** the app or module that declares the intent and performs the action.
- **Person:** the human who chooses the provider and approves or declines.
- **Group:** people the requester acts with or for, when there are any: the members of a
  conversation, the signers of a multisig. A single-user app has no group.
- **Attested requester:** the requester's identity as the host reports it to the provider. The
  only identity of the requester a provider may present as such; any name in a payload is a claim.
- **Effect:** what the action does, as typed data under a schema a profile defines.
- **Materialization:** the exact bytes the provider will sign or submit to carry out the effect,
  as a profile defines them.
- **Profile:** a document that defines a set of intents on this envelope: their effect schemas,
  materializations and disclosure.

## Relationship to the host

Intent names stay per capability: `lez.transactions.send`, `storage.files.share`. Basecamp finds
providers by name alone, so one generic name would put every provider in every chooser. Every
intent defined by a profile carries this envelope as its parameters, and declares in its
`provides` entry the same top-level parameters (Appendix A).

Everything the host imposes applies: plain JSON data, integers within ±(2⁵³−1), the result
`{ ok, data, error }` with `error` one of `not_declared`, `unavailable`, `bad_request`,
`cancelled`, `timeout`, `failed` (a provider can send `cancelled`, `timeout`, `failed` and
`bad_request`), a 10-minute backstop on an accepted dispatch, and a
request from a module opening only after the person's click
([Basecamp, app-to-app intents §3–5, §9][intents]). The envelope on `failed` carries no reason.

## The envelope

| Parameter | Type | Required | Meaning |
| --- | --- | --- | --- |
| `purpose` | string | yes | One line, in the requester's words, saying what this is for. At most 256 characters. |
| `effect` | object | yes | What to do: `{ "schema": <id>, … }`, fields as the profile's schema defines. |
| `manifest` | object | no | What the requester says the action needs and touches (below). |
| `expect` | object | no | What the provider's re-derivation must match (below). |
| `exact` | bool | no | Default `false`. When `true`, the provider performs the effect as given or refuses. |
| `agreement` | object | no | How the action was agreed, as the requester claims it (below). |
| `provenance` | array | no | Where each input of the effect came from (below). |
| `legs` | array | no | Further effects decided together with this one (below). |
| `refs` | array | no | Opaque strings returned in the receipt and kept with the provider's record, at most 8 of at most 128 characters. |
| `expiresAt` | number | no | Seconds since the Unix epoch. After it, the provider MUST NOT act and MUST answer `cancelled`. |

Values the profiles share: amounts are strings of decimal digits in base units; bytes are
lowercase hex with no prefix; chains are [CAIP-2][caip-2] and accounts [CAIP-10][caip-10]. CAIP-10
limits an address to 128 characters, so a profile whose addresses can be longer names them in a
plain `address` field beside `chain`. A profile MAY fix another encoding for its chain's own values
(`0x`-prefixed hex on EVM chains), and MUST fix exactly one, since the effect digest is taken over
the strings.

## The effect and its digest

The **effect digest** names an effect independently of how it travelled:

```text
effectDigest = SHA-256( dCBOR( [ "logos.action.effect.v1",
                                 { "intent": <intent name>, "effect": <effect> } ] ) )
```

`dCBOR` is the deterministic CBOR encoding of the Logos module boundary: map keys sorted bytewise
by their encoded form, shortest integer forms, definite lengths, no duplicate keys, no floats. The
effect's JSON maps onto it one to one: object to map with text keys, array to array, string to
text, `true` and `false` to booleans, `null` to null, and a number to an integer. A number that is
not an integer makes the request a `bad_request`. The outer `[domain, {fields}]` record is the
domain-separated hash input every digest in this document uses; another digest takes another
domain string.

The digest lets a requester, a group and a provider refer to one effect without agreeing on JSON
spelling, and it is what `expect` and the receipt bind to.

## Requirements and touches

```json
{
  "requires": [ { "kind": "authority", "name": "lez account", "party": "contributor" } ],
  "touches":  [ { "target": "lez:<ref>:<account>", "mode": "write" } ]
}
```

These are the requester's description, shown to the person as the requester's. A manifest grants
nothing.

**Requirements** say what must be in place and who supplies it.

| `kind` | Meaning |
| --- | --- |
| `module` | A module must be installed and running (`name` is the module). |
| `environment` | A chain or network must be reachable (`name` is its CAIP-2 id or the profile's id). |
| `authority` | A party must hold a key the action accepts. |
| `infra` | Infrastructure the person configures: an RPC endpoint, a relay, a node. |
| `capability` | A grant from the host. |
| `address` | A party must supply a place to be paid or reached. |
| `asset` | A party must hold an asset and amount. |

| `party` | Who supplies it |
| --- | --- |
| `instance` | The device performing the action, whoever its person is. |
| `requester` | The requester, written into the effect before it is sent. |
| `contributor` | Each person who approves, from their own holdings. |
| `counterparty` | A specific other person, before the action completes. |
| `payer` | Each person who pays their own part. |

A requirement MAY name a `remedy`: an intent outside the envelope that would meet it, such as the
intent that unlocks a wallet for an `authority` requirement.

**Touches** name what the action reads (`read`) or alters (`write`): an account, a contract, a
file, a module.

## Disclosure

A disclosure row says that one piece of the action becomes visible to one observer outside the
request: `{ "field": "amount", "to": "chain-observer" }`. The requester and the provider are not
observers here: the requester learns what the receipt tells it, and the provider performs the
action.

| Observer | Who |
| --- | --- |
| `group` | The requester's group, when there is one. |
| `counterparty` | The other party to a transfer or exchange. |
| `relay` | The infrastructure that carries or stores messages about the action (a Logos Delivery store node). |
| `rpc-provider` | The endpoint or node the provider submits or reads through. |
| `chain-observer` | Anyone reading the ledger. |
| `target-module` | A further module the action calls. |
| `p2p-peer` | The chain's peer-to-peer network, which learns of a transaction from the node that first gossips it. |
| `storage-peer` | A storage node that serves or fetches the action's data. |
| `storage-dht` | Anyone reading the storage network's routing table. |
| `service` | A remote service the provider uses, named in the row. |

`field` is a name the profile defines (`amount`, `payer`, `payee`, `account`, `content`, `timing`,
`transaction`, `address`).

Rows come from two places:

1. **The profile.** For each effect, and for each variant of it that changes what leaks (a
   public or a private payment, for example), the profile fixes the rows that hold for every
   correct implementation of the protocol. These describe the protocol, not a provider.
2. **The provider.** A provider adds rows for its own infrastructure and configuration: which
   endpoint or node it submits through, whether through Tor, any remote service it calls. These
   are the provider's account of itself.

The requester declares no disclosure rows. What it does with the receipt, and what it shows its
group, is its own.

### What disclosure rows give you, and what they don't

Nothing in this protocol enforces a disclosure row. What the rows give is narrower than a
guarantee, and differs by where the row came from:

- **Profile rows are checkable against the world.** They state what the protocol publishes. A
  `chain-observer` row can be compared with what the ledger shows for a test action, and a
  provider that implements the protocol correctly cannot disclose less to that observer, or
  avoid disclosing it.
- **Infrastructure rows are checkable from outside the provider.** Whether a provider talks only
  to the `rpc-provider`, `relay`, `storage-peer` and `service` endpoints it names can be checked by
  watching its network traffic during a test action. A conformance suite can do that today; the
  host cannot, since it does not limit a module's network access.
- **Anything else is the provider's word.** That a provider sends nothing beyond what it names can
  be audited only by reading the code of an open-source provider, and a build of it.

So for a closed or compromised provider, the rows are information for the person, and a clean
prompt proves nothing. Their value is that every provider describes the same action in the same
terms, that the part of it the protocol fixes is not a provider's to state, and that the rest is
a claim someone can test.

## Expectation, agreement and provenance

**`expect`** binds the provider to what was decided before it was asked:

```json
{ "effect": "<effectDigest hex>", "materialization": "<hex>" }
```

- `effect`: the provider MUST compute the effect digest of the effect it received and refuse with
  `bad_request` if it differs.
- `materialization`: present only when the profile says the requester can know the
  materialization before it raises the request. Either every input to it is in the effect, so the
  requester computes it, or the profile names a preparation step: a module call through which the
  requester has the provider's module build the action first, and which reports the
  materialization (a prepared send whose preview names its transaction ids). The provider MUST
  re-derive the materialization, from the effect or from its own record of the preparation, and
  refuse with `failed`, submitting nothing, if it differs. This is the check that makes a
  substituted action fail on the provider's side, not only on the requester's.

**`agreement`** says how the action was decided, as the requester claims it:

```json
{ "by": "group", "threshold": { "k": 2, "n": 3 }, "record": "<hex digest>" }
```

`by` is `self` (the person, in the requester) or `group`. `record` is a digest of the requester's
own record of the decision. A provider cannot check an agreement it was not part of, so it MUST
show this labelled as the requester's claim. The binding comes from `expect`, not from this field.

**`provenance`** says where each input of the effect came from:

```json
[ { "field": "to", "class": "group", "source": "member-3" },
  { "field": "amount", "class": "read", "source": "rpc", "grade": "attested" } ]
```

| `class` | The input came from |
| --- | --- |
| `person` | The person, in the requester. |
| `group` | Another member of the group; `source` is an opaque handle, never a name. |
| `read` | A read of outside state; `source` names its class (`rpc`, `chain`, `oracle`), and `grade` is `verified` (a proof was checked) or `attested` (the source's word). |
| `derived` | Computed by the requester from other inputs. |

A requester acting for a group MUST send provenance for every field of the effect. A provider
SHOULD show the class of each input beside it, and MUST show every `read` with its grade.

## Legs

`legs` lists further effects that are one decision with this one: an approval and the attestation
that records it, for example. Each leg is `{ "effect": {…}, "expect"?: {…} }` under the same
profile. The provider MUST show every leg in the same prompt, MUST perform all of them or none, and
returns one receipt entry per leg.

Legs are decisions the provider can make all at once, such as signatures it holds until every leg
is approved. An effect that a profile defines as several transactions sent in order (an EVM call
bundle) is one effect, not legs: the chain does not make it atomic, and an early transaction can
land while a later one fails. Its receipt lists each transaction with its state, and its `state` is
`submitted` only when every transaction was submitted; otherwise it is `indeterminate`.

## Secret values

Some values are bearer secrets: whoever holds one can spend it, such as an e-cash token, or a
payment preimage before the payment settles. A profile marks every effect field and receipt field
that can carry one as **secret**. For a secret value:

- the host and the provider never log it, and never put it in `refs` or a disclosure row;
- the provider shows it only to the person, and returns it only to the requester;
- a requester acting for a group shares the effect's digest, never an effect that carries a secret
  value: the digest names the action without handing the value on.

The effect digest of a secret value is safe to share when the value has enough entropy that it
cannot be guessed from its digest, as a token does. A profile with a low-entropy secret says how it
keeps the digest from revealing it.

## The receipt

On `ok`, `data` is:

```json
{
  "state": "done",
  "effect": "<effectDigest hex>",
  "materialization": "<hex>",
  "disclosed": [ { "field": "transaction", "to": "rpc-provider" } ],
  "legs": [],
  "refs": []
}
```

`state` is one of:

| `state` | Meaning |
| --- | --- |
| `done` | Complete. |
| `submitted` | Handed to a system that decides finality, such as a chain. Not final. |
| `accepted` | Approved and still being carried out (a proof, for example); `job` names it in the provider. Not final. |
| `handed-off` | The provider took the person to its own screen to finish there. Nothing is done yet, and the requester learns the outcome only from the world. |
| `indeterminate` | The provider may have submitted the action and cannot tell. The requester MUST find out from the world before acting again. |

- `materialization` is the digest or identifier the profile names (a transaction hash, a signature
  digest), so the requester can check what was done against what it expected.
- `disclosed` is the provider's own infrastructure rows for this action, and is its account of
  itself.
- Profiles add their own fields.

**Failure.** For an intent that moves value, a provider MUST answer `failed` only when nothing was
submitted and nothing will be. When it cannot tell, it answers `ok` with
`state: "indeterminate"`. A `timeout` is indeterminate too. A profile that cannot meet this, because
a provider it records predates it, says so, and its requesters treat its `failed` as indeterminate.

## Intents outside the envelope

Intents that move nothing and act only on the provider's own state (unlocking a wallet,
configuring a node or Tor, opening an account manager) are not action intents. They carry no
envelope. A requirement may name one as its `remedy`.

## Rules for providers

A provider of any intent defined on this envelope:

1. **Re-derives.** It computes the effect digest and, where the profile allows, the materialization,
   and refuses on any mismatch with `expect`. It builds what it signs or submits from the same
   parsed effect it shows, and never signs bytes or a digest a requester supplied in place of an
   effect it can show.
2. **Shows what will happen.** Before acting it shows the person the attested requester and
   `purpose`, labelled as the requester's words; the effect, decoded; the requester's requirements
   and touches, labelled as the requester's, and where it can tell, what is missing on this device;
   the profile's disclosure rows for this effect and its own infrastructure rows, grouped by
   observer; and the agreement and provenance, labelled as the requester's claims.
3. **Discloses as the profile says.** It shows every profile row for the effect, and its own
   infrastructure rows. It does not perform an action whose disclosure the profile does not
   state; it refuses with `failed`.
4. **Is exact when asked.** With `exact: true`, it changes nothing in the effect, adds nothing to
   it, and fills only what the profile lists as provider-filled (a nonce, the inputs and change, a
   fee within a cap, randomness, signatures, proofs). If it cannot, it answers `failed` and signs nothing. With `exact: false`
   it MAY let the person edit the effect, and the receipt describes what was actually done.
5. **Keeps to the requester's bounds:** `expiresAt`, and any cap the effect sets.
6. **Answers exactly once,** never `failed` for a value-moving action it may have submitted, and
   submits nothing after answering anything but `ok`. (Some providers sign while preparing; what
   they must not do is submit.)
7. **Keeps the request to itself.** It sends nothing about a request to any party but those its
   rows name, and never `refs` at all.
8. **Reveals nothing unasked.** An answer reveals no account, holding or other provider that the
   person did not choose to share.

## Rules for requesters

A requester raising an intent defined on this envelope:

1. Declares it in `uses` as an object with `"cardinality": "single"`, and raises it from the
   person's own action (the click that asks for it).
2. Sends `expect.effect`, and `expect.materialization` where the profile allows it, whenever the
   action was decided anywhere but in this prompt, and sets `exact: true` in that case.
3. Sends `provenance` for every input when it acts for a group.
4. Checks the receipt: the effect digest is its own, and the materialization matches what it
   expected or the fixed parts of the effect.
5. Treats `submitted`, `accepted` and `handed-off` as not final, and reads finality from where it
   is decided.
6. Treats `indeterminate` and `timeout` as "may have happened", and never acts again before finding
   out.
7. Treats `unavailable` as "nothing here can do this", not as an error to retry, and never tries
   to learn which providers exist.

## Rules for profiles

A profile:

1. covers one chain family or one provider class;
2. names its intents in the host's grammar, with the family or class as the first segment
   (`lez.*`, `storage.*`);
3. defines each intent's effect schemas, in CDDL, and their `schema` ids, versioned in the id
   (`lez.transfer.v1`);
4. defines each effect's materialization, which of its inputs the provider fills, and whether a
   requester can know it beforehand, from the effect or through a preparation the profile names
   (so whether `expect.materialization` applies);
5. fixes the disclosure rows for each effect and each variant of it, and says how each can be
   checked against the world;
6. says whether its providers meet the failure rule;
7. marks every effect and receipt field that can carry a [secret value](#secret-values);
8. adds observers or fields only by extending this document's lists, never by redefining them.

## Conformance

A conformance suite for a profile runs a provider against a test network and checks, for each
intent:

- refusals: an effect digest or materialization that does not match `expect`, a value it cannot
  parse, an `exact` request it cannot meet;
- that the prompt and the receipt carry every profile row for the effect variant;
- that the rows describe what the test network shows: for a `chain-observer` row, what the ledger
  holds afterwards;
- that the provider's network traffic during the action goes only to the endpoints its
  infrastructure rows name;
- that the receipt's `state` matches what happened, `failed` included.

## Compatibility

Within an intent name, parameters and receipt fields are only added, never removed or repurposed,
and an added parameter is optional. A schema id is never reused for another shape. Undeclared
parameters pass through the host, so a provider that predates a field ignores it. A requester that
depends on a provider honouring a field (`expect`, `exact`) checks the receipt rather than assuming
it; where that is impossible, the field belongs in a new intent name.

## Security and privacy considerations

- **Unsigned identities.** Module names are not signed yet. The attested requester is a name a
  package chose, and a provider must not present it as more.
- **The provider renders the prompt.** The host cannot check that a provider shows what it does.
  `expect`, the receipt and the requester's check of the receipt against the world are what make a
  substitution detectable, and `expect.materialization` is what lets the provider refuse one.
- **Disclosure is stated, not enforced.** See
  [what disclosure rows give you](#what-disclosure-rows-give-you-and-what-they-dont).
- **Provenance names classes, not people.** A `group` input's `source` is an opaque handle. The
  provider learns that another member supplied a field, never who.
- **`refs`** let a requester join the provider's record to its own. Meaningful strings in `refs`
  give that meaning to the provider.
- **No oracle.** A provider never answers in a way that reveals what else is installed or held.
- **A provider's own module API.** Many wallet backends answer reads (balances, history,
  addresses, other requesters' pending sends) to any module that asks, with no prompt. That is
  outside this document, but it undoes rule 8 for any module installed beside the wallet. A profile
  notes it where its providers do it.

## Open questions

1. **Readiness.** A group wants to know, before it commits, whether each member's device can carry
   out an action. An intent cannot answer that without a prompt, and a silent answer would be an
   oracle. Is there a host-mediated way, or does readiness stay each member's own report?
2. **Signed receipts.** A receipt is the provider's word. Signed by the key that acted, it would
   still not prove the provider truthful, but it would hold the provider to what it said, which a
   group could reconcile against the chain or the relay.
3. **Egress enforced by the host.** If Logos Core limited a module's network access to the
   endpoints it declares, infrastructure rows would be enforced rather than checked. Is that in
   scope for the capability work?
4. **Following jobs.** `accepted` names a `job`. Should every provider expose one status read for
   it, so requesters need no profile-specific call?
5. **Where well-known intents are published.** These documents, and RFP-030's `<module>.manage`
   intents, need one registry.

## Appendix A: CDDL

```cddl
hex       = tstr .regexp "([0-9a-f]{2})*"
digest    = hex .size 64
time      = uint

envelope = {
  purpose: tstr .size (1..256),
  effect: effect,
  ? manifest: manifest,
  ? expect: expectation,
  ? exact: bool,
  ? agreement: { by: "self" / "group", ? threshold: { k: uint, n: uint }, ? record: digest },
  ? provenance: [* input],
  ? legs: [* { effect: effect, ? expect: expectation }],
  ? refs: [* tstr .size (1..128)] .size (0..8),
  ? expiresAt: time,
}

effect      = { schema: tstr, * tstr => any }
expectation = { ? effect: digest, ? materialization: hex }

manifest = {
  ? requires: [* { kind: req-kind, name: tstr, party: party, ? target: tstr, ? remedy: tstr }],
  ? touches: [* { target: tstr, mode: "read" / "write" }],
}
req-kind = "module" / "environment" / "authority" / "infra" / "capability" / "address" / "asset"
party    = "instance" / "requester" / "contributor" / "counterparty" / "payer"

disclosure = { field: tstr, to: observer, ? name: tstr }
observer   = "group" / "counterparty" / "relay" / "rpc-provider" / "p2p-peer" /
             "chain-observer" / "target-module" / "storage-peer" / "storage-dht" / "service"

input = { field: tstr, class: "person" / "group" / "read" / "derived",
          ? source: tstr, ? grade: "verified" / "attested" }

receipt = {
  state: "done" / "submitted" / "accepted" / "handed-off" / "indeterminate",
  effect: digest,
  ? materialization: hex,
  ? job: tstr,
  disclosed: [* disclosure],
  ? legs: [* receipt],
  refs: [* tstr],
  * tstr => any,
}
```

`name` on a disclosure row names the endpoint or service, where the provider can say which.

The `provides` entry every intent on this envelope declares:

```json
{ "intent": "<profile intent>",
  "params": [
    { "name": "purpose",    "type": "string", "required": true },
    { "name": "effect",     "type": "object", "required": true },
    { "name": "manifest",   "type": "object", "required": false },
    { "name": "expect",     "type": "object", "required": false },
    { "name": "exact",      "type": "bool",   "required": false },
    { "name": "agreement",  "type": "object", "required": false },
    { "name": "provenance", "type": "array",  "required": false },
    { "name": "legs",       "type": "array",  "required": false },
    { "name": "refs",       "type": "array",  "required": false },
    { "name": "expiresAt",  "type": "number", "required": false } ],
  "result": [
    { "name": "state",     "type": "string", "required": true },
    { "name": "effect",    "type": "string", "required": true },
    { "name": "disclosed", "type": "array",  "required": true },
    { "name": "refs",      "type": "array",  "required": true } ] }
```

## Appendix B: the provider classes this is derived from

Muster acts against each class below today. One profile per chain family or class covers it.

| Provider class | What a group asks of it | Profile |
| --- | --- | --- |
| LEZ wallets | share accounts and addresses; pay; vote or call a program; sign a message a program verifies | [LEZ-WALLET-INTENTS](lez-wallet-intents.md) |
| EVM wallets and signers | share an account; pay; call a contract; sign typed data (a Safe approval) or a message | [EVM-WALLET-INTENTS](evm-wallet-intents.md) |
| Bitcoin wallets | share an address; pay; contribute a multisig key; sign a multisig spend | [BITCOIN-WALLET-INTENTS](bitcoin-wallet-intents.md) |
| Monero wallets | share a fresh subaddress; pay; review a prepared send | [MONERO-WALLET-INTENTS](monero-wallet-intents.md) |
| Zcash wallets | share a fresh address; pay; shield | [ZCASH-WALLET-INTENTS](zcash-wallet-intents.md) |
| Logos blockchain wallets | share an address; pay; deposit into a zone's channel | [LOGOS-BLOCKCHAIN-WALLET-INTENTS](logos-blockchain-wallet-intents.md) |
| Threshold signers | a FROST ceremony and its rounds; a Monero multisig's rounds; a key a group shares | a threshold profile, to come |
| Chain RPC and nodes | configure the endpoint a person reads and submits through | outside the envelope (`evm.rpc.configure` ships); reads are module calls |
| Storage | share a file with a group, fetch it, keep seeding it | a storage profile, to come |
| Messaging | the relay that carries a group's messages | no intent: it is the `relay` observer |
| Packages | install a module an action needs | outside the envelope (`packages.install` ships); a `module` requirement's remedy |
| Any module | call a method a module's contract declares, as a group decision | a generic invoke profile, to come |

## References

- [Logos Basecamp: app-to-app intents][intents]
- [LEZ-WALLET-INTENTS](lez-wallet-intents.md), the first profile
- [Muster: the action manifest][manifest], [Muster: invariants][invariants]
- [logos-signer-manager-module][signer-manager]
- [RFP-030: Core Module Standard API][rfp-030]
- [CAIP-2: Blockchain ID][caip-2], [CAIP-10: Account ID][caip-10]

## Copyright

Copyright and related rights waived via [CC0](https://creativecommons.org/publicdomain/zero/1.0/).

[intents]: https://github.com/logos-co/logos-basecamp/blob/1bee480ba7a0bd30e7539f4e49df1d7efc69fc17/docs/app-to-app-intents.md
[muster]: https://github.com/corpetty/muster
[manifest]: https://github.com/corpetty/muster/blob/main/docs/design/action-manifest.md
[invariants]: https://github.com/corpetty/muster/blob/main/CLAUDE.md
[signer-manager]: https://github.com/logos-co/logos-signer-manager-module/blob/main/docs/specs.md
[rfp-030]: https://github.com/logos-co/rfp/pull/310
[basecamp-598]: https://github.com/logos-co/logos-basecamp/issues/598
[basecamp-667]: https://github.com/logos-co/logos-basecamp/issues/667
[caip-2]: https://github.com/ChainAgnostic/CAIPs/blob/main/CAIPs/caip-2.md
[caip-10]: https://github.com/ChainAgnostic/CAIPs/blob/main/CAIPs/caip-10.md
