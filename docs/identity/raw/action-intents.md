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
return. The envelope states the action's effect, what it needs, what it touches, who will see what
(per class of observer), how it was agreed, and where each of its inputs came from. The provider
re-derives what it will do from the effect, refuses on any mismatch with what the requester
expects, shows the person the same five answers, and returns a receipt that commits to what it
did and to what it disclosed.

Profiles define the intents of one kind of provider on top of this envelope. The first is
[WALLET-INTENTS](wallet-intents.md).

## Motivation

Logos apps compose through Basecamp's app-to-app intents: a request names a capability, the
person chooses which installed app services it, and one result comes back
([Basecamp, app-to-app intents][intents]). That mechanism routes requests. It says nothing about
what a request means, and it cannot check that a provider shows the person what it actually does:
"A provider decides what you see" ([§6][intents]). Every provider today defines its own
parameters, and the only statement of what an action discloses, and to whom, is whatever its
prompt happens to say.

That is the gap this document fills, and it fills it with an object that already exists and is
already enforced. [Muster][muster] coordinates actions among people inside a conversation: payments,
multisig approvals and votes, bill splits, file shares, charters. It acts against wallets, signers,
chain RPCs, storage and arbitrary modules, so it has had to answer, for every action, the five
questions a person needs answered before agreeing to anything:

1. **What will it do?** The effect.
2. **What is needed?** Who must supply which key, address, asset, module or infrastructure.
3. **What will it touch?** What it reads and what it alters.
4. **What will happen?** Which piece of the action becomes visible to which observer: the other
   members, the relay that carries messages, the RPC provider, anyone reading the chain.
5. **How do we agree?** Who must approve, and what makes it final.

Muster answers them with an **action manifest**, declared per action by the code that performs it,
checked by a conformance suite so that a manifest cannot claim less than the code does, and shown
on every proposal ([Muster, the action manifest][manifest]). It also enforces, as invariants, that
what is signed is re-derived from what was reviewed and refused on mismatch, that a signature
commits to where it is valid, and that nothing is signed whose inputs cannot be accounted for
([Muster, invariants][invariants]).

None of that needs a conversation. A single-user app asking a wallet to pay, an app asking a
storage module to share a file, and a group asking each member's wallet to pay its share all need
the same five answers, and all benefit from the same checks. This document takes Muster's manifest
and checks, removes what is specific to its rooms, and makes them the envelope every action intent
carries, so that:

- a person sees the same five answers, in the same terms, whichever app asks and whichever
  provider acts;
- disclosure is a declared, checkable field, not prompt copy;
- a requester that hands off an action agreed elsewhere (by other people, or at an earlier step)
  can bind the provider to exactly that action;
- providers of one kind are interchangeable, because a profile fixes what their intents mean.

## Scope

In scope: the envelope's fields and encoding; the effect digest; the manifest vocabulary
(requirements, touches, disclosure, credibility); expectation, agreement, provenance, legs and
grants; the receipt; the rules for providers, requesters and profiles.

Out of scope:

- **Routing and choosing.** Basecamp's intents do that, and this document inherits their names,
  error codes, limits and deadlines.
- **What a specific provider does.** Profiles define it.
- **Reads that need no decision.** A read is a module call under Logos Core's grants, not an
  intent. A profile may define how a read is graded (verified or attested).
- **Authorizing module-to-module calls.** A host that refuses a module call unless it matches an
  agreed effect would use the same effect digest; that policy is not specified here.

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
  materializations and minimum disclosure.

## Relationship to the host

Intent names stay per capability: `lez.transactions.send`, `storage.files.share`. Basecamp finds
providers by name alone, so one generic name would put every provider in every chooser. Every
intent defined by a profile carries this envelope as its parameters, and declares in its `provides`
entry the same top-level parameters (Appendix A).

Everything the host imposes applies: plain JSON data, integers within ±(2⁵³−1), the result
`{ ok, data, error }` with `error` one of `not_declared`, `unavailable`, `bad_request`,
`cancelled`, `timeout`, `failed`, a 10-minute backstop on an accepted dispatch, and a request from
a module opening only after the person's click ([Basecamp, app-to-app intents §3–5, §9][intents]).

## The envelope

| Parameter | Type | Required | Meaning |
| --- | --- | --- | --- |
| `purpose` | string | yes | One line, in the requester's words, saying what this is for. At most 280 characters. |
| `effect` | object | yes | What to do: `{ "schema": <id>, … }`, fields as the profile's schema defines. |
| `manifest` | object | no | What the requester declares the action needs, touches and discloses (below). |
| `expect` | object | no | What the provider's re-derivation must match (below). |
| `exact` | bool | no | Default `false`. When `true`, the provider performs the effect as given or refuses. |
| `agreement` | object | no | How the action was agreed, as the requester claims it (below). |
| `provenance` | array | no | Where each input of the effect came from (below). |
| `legs` | array | no | Further effects decided together with this one (below). |
| `grant` | object | no | A scope beyond this one request, where the profile allows it (below). |
| `refs` | array | no | Opaque strings returned in the receipt and kept with the provider's record, at most 8 of at most 128 characters. |
| `expiresAt` | number | no | Seconds since the Unix epoch. After it, the provider MUST NOT act and MUST answer `cancelled`. |

Values the profiles share: amounts are strings of decimal digits in base units; bytes are
lowercase hex with no prefix; chains are [CAIP-2][caip-2] and accounts [CAIP-10][caip-10].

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
spelling, and it is what `expect`, the receipt and any later authorization bind to.

## The manifest

```json
{
  "requires": [ { "kind": "authority", "name": "lez account", "party": "contributor" } ],
  "touches":  [ { "target": "lez:<ref>:<account>", "mode": "write" } ],
  "discloses": [
    { "field": "amount", "to": "chain-observer", "binding": "exposed" },
    { "field": "timing", "to": "relay", "binding": "motivational", "party": "relay operator" }
  ]
}
```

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

**Touches** name what the action reads (`read`) or alters (`write`): an account, a contract, a
file, a module.

**Disclosure rows** say which piece of the action becomes visible to which observer. `field` is a
name the profile defines (`effect`, `amount`, `payer`, `payee`, `account`, `content`, `timing`,
`topic`, `args`). `to` is one of:

| Observer | Who |
| --- | --- |
| `requester` | The app that asked. |
| `group` | The requester's group, when there is one. |
| `provider` | The provider and the module behind it. |
| `relay` | The infrastructure that carries or stores messages about the action (a Logos Delivery store node). |
| `rpc-provider` | The endpoint the provider submits or reads through. |
| `chain-observer` | Anyone reading the ledger. |
| `target-module` | A further module the action calls. |
| `storage-peer` | A storage node that serves or fetches the action's data. |
| `storage-dht` | Anyone reading the storage network's routing table. |
| `counterparty` | The other party to a transfer or exchange. |

A row MAY carry a **binding**, which classifies how the observer is kept to it. It never scores it:

| `binding` | Meaning |
| --- | --- |
| `imperative` | The observer cannot do otherwise; a structure removes the choice (encryption, a proof, re-derivation). |
| `motivational` | The observer can do otherwise and is relied on not to. `party` names who holds that discretion. |
| `exposed` | Nothing binds it: the information reaches an observer by design. |

A manifest is a description. It grants nothing.

## Expectation, agreement and provenance

**`expect`** binds the provider to what was decided before it was asked:

```json
{ "effect": "<effectDigest hex>", "materialization": "<hex>" }
```

- `effect`: the provider MUST compute the effect digest of the effect it received and refuse with
  `bad_request` if it differs.
- `materialization`: present only when the profile says the requester can compute the
  materialization (every input to it is in the effect). The provider MUST re-derive the
  materialization from the effect and refuse with `failed`, signing nothing, if it differs. This is
  the check that makes a substituted action fail on the provider's side, not only on the
  requester's.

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

## Grants

By default an approval covers one request. A profile MAY mark an intent **grantable**, and then a
request MAY carry `grant: { "until": <time>, "count": <n> }`, asking the person to let later
steps of the same kind, for the same requester and account, proceed without a prompt: authorship
signatures on every message, or the later rounds of a multi-round signing session. The provider
returns a `grantId` in the receipt. Later steps reach the provider through its module API under that
grant, as the profile says. The person MUST be able to see and revoke every grant in the provider.
An intent that moves value is never grantable here; a standing policy the person sets in the
provider itself is the only way past its prompt.

## The receipt

On `ok`, `data` is:

```json
{
  "state": "done",
  "effect": "<effectDigest hex>",
  "materialization": "<hex>",
  "disclosed": [ { "field": "amount", "to": "chain-observer", "binding": "exposed" } ],
  "legs": [],
  "refs": []
}
```

- `state` is `done` (complete), `submitted` (handed to a system that decides finality, such as a
  chain), or `accepted` (approved, still being carried out, with `job` naming it in the provider).
  `ok` never means final where finality is external.
- `materialization` is the digest or identifier the profile names (a transaction hash, a signature
  digest), so the requester can check what was done against what it expected.
- `disclosed` is what the provider made visible in performing the action, by its own account:
  every row it declared or showed, whether or not the requester declared it.
- Profiles add their own fields.

## Rules for providers

A provider of any intent defined on this envelope:

1. **Re-derives.** It computes the effect digest and, where the profile allows, the materialization,
   and refuses on any mismatch with `expect`. It builds what it signs or submits from the same
   parsed effect it shows, and never signs bytes or a digest a requester supplied in place of an
   effect it can show.
2. **Shows the five answers.** Before acting it shows the person: the attested requester and
   `purpose`, labelled as the requester's words; the effect, decoded; what is needed and, where it
   can tell, what is missing on this device; what will be touched; every disclosure row, grouped
   by observer, with its binding; and the agreement, labelled as the requester's claim.
3. **Discloses at least what it does.** The profile fixes a minimum set of disclosure rows for
   each intent. The provider shows the union of those, the requester's rows, and anything else it
   knows it will disclose. A row the requester did not declare is marked as such. A provider MUST
   NOT drop a row the requester declared, and MUST NOT perform an action whose disclosure it cannot
   state: it shows that row as `undeclared` and the person decides.
4. **Is exact when asked.** With `exact: true`, it changes nothing in the effect, adds nothing to
   it, and fills only what the profile lists as provider-filled (a nonce, a fee within a cap,
   signatures, proofs). If it cannot, it answers `failed` and signs nothing. With `exact: false`
   it MAY let the person edit the effect, and the receipt describes what was actually done.
5. **Keeps to the requester's bounds:** `expiresAt`, and any cap the effect sets.
6. **Answers exactly once,** and signs or submits nothing after answering anything but `ok`.
7. **Keeps the request to itself.** It sends nothing about a request (the effect, `refs`, the
   requester) to any party but those the disclosure rows name, and never `refs` at all.
8. **Reveals nothing unasked.** An answer reveals no account, holding or other provider that the
   person did not choose to share.

## Rules for requesters

A requester raising an intent defined on this envelope:

1. Declares it in `uses` as an object with `"cardinality": "single"`, and raises it from the
   person's own action (the click that asks for it).
2. Sends a manifest that is true of the action as far as it knows, and never one that claims less
   than it knows.
3. Sends `expect.effect`, and `expect.materialization` where the profile allows it, whenever the
   action was decided anywhere but in this prompt. It sets `exact: true` in that case.
4. Sends `provenance` for every input when it acts for a group.
5. Checks the receipt: the effect digest is its own, the materialization matches what it expected
   or the fixed parts of the effect, and the `disclosed` rows are the ones it declared. A row it
   did not declare is something to tell the person and, for a group, the group.
6. Treats `submitted` and `accepted` as not final, and reads finality from where it is decided.
7. Never retries a `failed` action blindly: a provider that lost contact after submitting may not
   know whether it went out.
8. Treats `unavailable` as "nothing here can do this", not as an error to retry, and never tries
   to learn which providers exist.

## Rules for profiles

A profile:

1. names its intents in the host's grammar, with the provider class as the first segment
   (`lez.*`, `storage.*`);
2. defines each intent's effect schemas, in CDDL, and their `schema` ids, versioned in the id
   (`lez.transfer.v1`);
3. defines each effect's materialization, which of its inputs the provider fills, and whether a
   requester can compute it (so whether `expect.materialization` applies);
4. defines each intent's minimum disclosure rows;
5. says which intents are grantable, if any, and what a later step under a grant is;
6. adds observers or fields only by extending this document's lists, never by redefining them.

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
  `expect`, the receipt and the requester's check of the receipt against the outside world (the
  chain, the storage network) are what make a substitution detectable, and `expect.materialization`
  is what lets the provider refuse one.
- **Disclosure is stated, not proven.** A manifest says what the provider believes it discloses. A
  provider that lies is caught only by an observer who sees more than was declared. Bindings are
  classified so that the trust that remains stays visible: a `motivational` row names who is
  trusted.
- **Provenance names classes, not people.** A `group` input's `source` is an opaque handle. The
  provider learns that another member supplied a field, never who.
- **`refs`** let a requester join the provider's record to its own. Meaningful strings in `refs`
  give that meaning to the provider.
- **No oracle.** Requirements are graded for the person's own device only. A provider never answers
  in a way that reveals what else is installed or held.

## Open questions

1. **Readiness.** A group wants to know, before it commits, whether each member's device can carry
   out an action. An intent cannot answer that without a prompt, and a silent answer would be an
   oracle. Is there a host-mediated way, or does readiness stay each member's own report?
2. **Signed receipts.** A receipt is the provider's word. Should a profile sign it with the key
   that acted, so a group can verify a member's report?
3. **Following jobs.** `accepted` names a `job`. Should every provider expose one status read for
   it, so requesters need no profile-specific call?
4. **Authorizing module calls.** The effect digest could key a host policy that refuses a module
   call unless it matches an agreed effect. Where would such a policy live?
5. **Where well-known intents are published.** This document and its profiles, and RFP-030's
   `<module>.manage` intents, need one registry.

## Appendix A: CDDL

```cddl
hex       = tstr .regexp "([0-9a-f]{2})*"
digest    = hex .size 64
time      = uint

envelope = {
  purpose: tstr .size (1..280),
  effect: effect,
  ? manifest: manifest,
  ? expect: { ? effect: digest, ? materialization: hex },
  ? exact: bool,
  ? agreement: { by: "self" / "group", ? threshold: { k: uint, n: uint }, ? record: digest },
  ? provenance: [* input],
  ? legs: [* { effect: effect, ? expect: { ? effect: digest, ? materialization: hex } }],
  ? grant: { ? until: time, ? count: uint },
  ? refs: [* tstr .size (1..128)] .size (0..8),
  ? expiresAt: time,
}

effect = { schema: tstr, * tstr => any }

manifest = {
  ? requires: [* { kind: req-kind, name: tstr, party: party, ? target: tstr }],
  ? touches: [* { target: tstr, mode: "read" / "write" }],
  ? discloses: [* disclosure],
}
req-kind = "module" / "environment" / "authority" / "infra" / "capability" / "address" / "asset"
party    = "instance" / "requester" / "contributor" / "counterparty" / "payer"

disclosure = { field: tstr, to: observer, ? binding: binding, ? party: tstr }
observer   = "requester" / "group" / "provider" / "relay" / "rpc-provider" / "chain-observer" /
             "target-module" / "storage-peer" / "storage-dht" / "counterparty" / "undeclared"
binding    = "imperative" / "motivational" / "exposed"

input = { field: tstr, class: "person" / "group" / "read" / "derived",
          ? source: tstr, ? grade: "verified" / "attested" }

receipt = {
  state: "done" / "submitted" / "accepted",
  effect: digest,
  ? materialization: hex,
  ? job: tstr,
  ? grantId: tstr,
  disclosed: [* disclosure],
  ? legs: [* receipt],
  refs: [* tstr],
  * tstr => any,
}
```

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
    { "name": "grant",      "type": "object", "required": false },
    { "name": "refs",       "type": "array",  "required": false },
    { "name": "expiresAt",  "type": "number", "required": false } ],
  "result": [
    { "name": "state",     "type": "string", "required": true },
    { "name": "effect",    "type": "string", "required": true },
    { "name": "disclosed", "type": "array",  "required": true },
    { "name": "refs",      "type": "array",  "required": true } ] }
```

## Appendix B: the provider classes this is derived from

Muster acts against each class below today, and each class's actions carry the manifest this
document generalizes. The table says which profile covers each class.

| Provider class | What a group asks of it | Profile |
| --- | --- | --- |
| Wallets and signers | share accounts and addresses; pay; vote or call a program; approve a multisig transaction; sign a PSBT; authorship signatures | [WALLET-INTENTS](wallet-intents.md) |
| Threshold signers | a FROST ceremony and its rounds; a Monero multisig's rounds; a key a group shares | reserved: a threshold profile |
| Chain RPC and nodes | configure the endpoint a person reads and submits through | ships as `evm.rpc.configure`; a profile would add the envelope. Reads are module calls, graded `verified` or `attested` |
| Storage | share a file with a group, fetch it, keep seeding it | a storage profile, to come |
| Messaging | the relay that carries a group's messages | no intent: it appears as the `relay` observer in every manifest |
| Packages | install a module an action needs | ships as `packages.install`; a `module` requirement names the package |
| Any module | call a method a module's contract declares, as a group decision | a generic invoke profile, to come: its effect names the module, method and arguments, and its manifest comes from the module's own declarations |

## References

- [Logos Basecamp: app-to-app intents][intents]
- [WALLET-INTENTS](wallet-intents.md), the first profile
- [Muster: the action manifest][manifest], [Muster: invariants][invariants]
- [RFP-030: Core Module Standard API][rfp-030]
- [CAIP-2: Blockchain ID][caip-2], [CAIP-10: Account ID][caip-10]

## Copyright

Copyright and related rights waived via [CC0](https://creativecommons.org/publicdomain/zero/1.0/).

[intents]: https://github.com/logos-co/logos-basecamp/blob/1bee480ba7a0bd30e7539f4e49df1d7efc69fc17/docs/app-to-app-intents.md
[muster]: https://github.com/corpetty/muster
[manifest]: https://github.com/corpetty/muster/blob/main/docs/design/action-manifest.md
[invariants]: https://github.com/corpetty/muster/blob/main/CLAUDE.md
[rfp-030]: https://github.com/logos-co/rfp/pull/310
[caip-2]: https://github.com/ChainAgnostic/CAIPs/blob/main/CAIPs/caip-2.md
[caip-10]: https://github.com/ChainAgnostic/CAIPs/blob/main/CAIPs/caip-10.md
