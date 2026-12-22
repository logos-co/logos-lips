# [SUPERSEDED] Proposed amendment: remote admission (draft 4, CA-free and profile-extensible)

> [!NOTE]
> **Superseded on 2026-12-19 by `draft/logos-core-module-specs` commit `513c8faaeac02b35eb091ba41b5ee12f9cb6262e`** (*"feat: Define Open Admission and remote session renewal in Logos Core"*). Upstream `513c8faa` natively defines Open Admission (`logos.remote.open.tls-tcp` and `logos.remote.open.quic`), post-quantum TLS 1.3 (`X25519MLKEM768` + `ML-DSA-65`), `admission_scope`, `remote_use_scope`, `accepts_admission_reference`, and in-place `SessionRenewal`. **This proposed amendment is no longer needed and is retained only as historical discussion context.**

2026-12-11, planning. Asked by the owner: eliminate all out-of-band runtime communication, introduce no Certificate
Authority actor into permissionless P2P communication, and keep the specifications open for future permissionless,
privacy-preserving Sybil defenses such as RLN / LEZ-RLN without overspecifying the core protocol. Specs at `6cac8335`.
`l.N` is a line of the named file at that revision (`git show 6cac8335:docs/logos-core/raw/<file>`).

- **Drafts 1–3.1** explored an issuer-signed `COSE_Sign1` admission credential paired with an X.509 CA anchor. That
  still required an out-of-band issuance exchange at runtime and introduced a CA actor that the Core specs do not
  otherwise require.
- **Draft 4** replaces the mandatory issuer/CA model with **profile-parameterized in-band remote admission**:
  - defines one baseline profile, **`logos.runtime-admission.self-v1`**, using the caller's standard self-signed
    Runtime credential (the direct-anchor case of `TRANSPORT §8.4.1`) with zero out-of-band runtime communication and
    zero CA actors;
  - keeps the `logos.runtime_admission` contract generic (`{ profile, subject, ? proof }` → `{ status, ? expires_at }`)
    so future permissionless, privacy-preserving Sybil defenses — specifically **RLN / LEZ-RLN** zero-knowledge
    membership and rate-limiting nullifier proofs verified against local state/roots — plug in as new admission profiles
    without changing `TRANSPORT §8.4.3`, moving any contract root, or introducing an issuer.

## 0. In short

Today a Runtime can be reached over `logos.remote.tls-tcp` or `logos.remote.quic` only after the target already holds
the caller's enrollment from protected deployment input or an undefined "authorized provisioning operation". A public
provider therefore cannot serve consumers it has never met without inventing an out-of-band portal or a separate
non-Logos TLS daemon.

The amendment defines one optional, in-band provisioning operation: **remote admission**.
- **Opt-in per listener, parameterized by admission profile.** Protected deployment input on the target may enable one
  or more **admission entries** on a listener, each naming an **admission profile**, resource and rate bounds, optional
  enrollment lifetime/inactivity bounds, and any profile-specific local verification parameters.
- **Admission session.** A caller that already authenticates the target Runtime through its own protected trust input
  connects over mutual TLS. When its key matches no active enrollment and is not revoked, and its certificate satisfies
  an admission entry's certificate rule (in the baseline `self-v1` profile, a well-formed self-signed Runtime
  certificate), the listener grants a restricted **admission session** where the caller may invoke `admit_runtime` once.
- **Profile verification + policy decision.** The target verifies the request under the entry's admission profile (for
  `self-v1`, possession of the self-signed key proven by the TLS handshake itself; for future profiles such as
  RLN / LEZ-RLN, a zero-knowledge membership and rate-limiting nullifier `proof` bound to that key and `subject`),
  evaluates internal Runtime admission policy, durably creates an `active` enrollment record restricted to permitted
  `uses` (`provider-access` only for open/anonymous profiles), answers, and closes the session.
- **Ordinary from then on.** The caller reconnects over the same listener and is authenticated by the rules that exist
  today.

**What it is not.**
- It is not authorization material or a bearer capability: admission opens no provider route or Runtime Control session,
  and any `proof` is bound to the TLS-authenticated public key of that session.
- It introduces no Certificate Authority actor: the baseline `self-v1` profile uses the same self-signed direct-anchor
  Runtime credential as ordinary P2P peers (`RUNTIME §9.3.7`, `TRANSPORT §8.4.1`).
- It is not asymmetric TOFU on the target's identity: the caller MUST still authenticate the target Runtime from its own
  protected trust input before sending anything.
- It is not NR-02's personal-device pairing exchange: it is one-directional, off by default, never makes an admitted
  peer a grant target or outbound route target, and for open/anonymous profiles never grants `runtime-control`.
- It does not overspecify Sybil defense: rate/prefix/retention bounds protect `self-v1` today, while `? proof`,
  `? expires_at`, and bounded nullifier/record retention let future RLN / LEZ-RLN profiles enforce cryptographic
  Sybil resistance and unlinkable cross-epoch key rotation without altering the transport or contract schema.

## 1. What the specs say today

| Where | Text | How this proposal handles it |
|---|---|---|
| RUNTIME l.1713 | "An authorized enrollment provisioning operation is supplied by the implementation or deployment and remains subject to protected input, authority, revision, conflict, and rollback rules." | Remote admission becomes one optional, spec-defined provisioning operation so separate consumer and provider deployments interoperate. |
| RUNTIME l.1714–1715 | "This specification defines no pairing exchange or general provisioning method. The authenticity of peer enrollment and trust input MUST be established independently of an unauthenticated connection." | Kept for outbound callers and all non-admission traffic; narrowed with an explicit exception for inbound callers admitted under a protected admission entry (§3.2), bounded to that entry's uses and policy. |
| RUNTIME l.2641–2643 | "An ordinary module, remote peer, package, catalog, or presented certificate MUST NOT create or alter an accepted enrollment. Runtime accepts enrollment changes only through protected deployment input or an authorized provisioning operation." | Kept as is: Runtime itself creates the record in an authorized provisioning operation enabled by protected input; a presented certificate alone never creates an enrollment without completing `logos_runtime_admission` checks and policy. |
| TRANSPORT l.1206–1209 | "A peer MUST NOT create or accept a trust anchor or Runtime enrollment solely because an unknown credential is presented during connection establishment. The applicable trust anchor and enrollment MUST be established through explicit policy or authorized provisioning before the connection is accepted." | Trust-anchor pinning stays mandatory for callers and ordinary sessions; §8.4.3 carves out the restricted admission session on listeners with a protected admission entry (§3.1). |
| TRANSPORT §8.4.1 l.1224, l.1235–1238 | "Each peer MUST validate the other peer's credential, trust anchor, and Runtime enrollment before sending or accepting a Transport Hello." "For an inbound caller whose Runtime identity is not known before TLS authentication, the accepted public key MUST match exactly one active enrollment under this profile. No match, … MUST fail authentication and close the connection." | Amended so an unknown, unrevoked key on an admission-enabled listener may enter a §8.4.3 admission session instead of closing before Hello (§3.1). |
| CA l.1461–1462 | "Logos Core defines no generic bearer capability, signed authority decision, or COSE authorization token. Package-signature and call-evidence COSE objects MUST NOT be accepted as authorization material." | Kept, with one sentence clarifying that a key-bound admission `proof` is enrollment input, never a route ticket, grant, or bearer capability (§3.4). |

## 2. Why it is needed, why no CA is introduced, and how it stays open for RLN / LEZ-RLN

**Two deployments, zero out-of-band runtime communication.** A public service provider and standalone consumer apps are
independent deployments that may run different implementations. Requiring an out-of-band runtime channel (such as an
HTTPS portal + offline CA tool, or a bespoke side-channel TLS daemon on a second port) either re-centralizes P2P apps
around web portals and new CA actors or forces every deployment to invent a proprietary enrollment protocol.

**No new actor in P2P communication.** The Core specs already operate without any Certificate Authority: baseline P2P
Runtimes use one self-signed Runtime credential each (`RUNTIME l.2661`, `TRANSPORT §8.4.1` direct-anchor validation).
Under `logos.runtime-admission.self-v1`, a consumer uses that exact same self-signed Runtime credential to self-enroll
in-band at a public provider. Neither side runs or trusts a CA.

**Why NR-02's rejection does not apply.**

| NR-02 asked for (`claude-spec-comments-2.md` l.968–970) | This proposal |
|---|---|
| A bidirectional pairing bundle (QR, NFC, link) making two personal devices mutually trusted peers. | One direction only: the caller already authenticates the target provider from protected trust input; the provider admits the caller solely as an untrusted public consumer. |
| An authority-gated Runtime Control provisioning method. | No Runtime Control method. A separate intrinsic endpoint (`logos_runtime_admission`), reachable only on an admission session, with one method (`admit_runtime`). |
| General peer trust eligible for Runtime Control, grants, and outbound routes. | Strictly bounded: open/anonymous admission entries permit `provider-access` only, never `runtime-control`, and admitted peers cannot be grant targets or outbound targets. |

**Why the spec must not overspecify Sybil defense (keeping RLN / LEZ-RLN first-class).**
- In an initial deployment (`logos.runtime-admission.self-v1`), a public provider relies on network-prefix caps,
  concurrent session caps, token-bucket request rates, bounded inactive-record retention, and live key revocation.
- Later deployments may add **permissionless, privacy-preserving Sybil resistance via RLN / LEZ-RLN** (Rate-Limiting
  Nullifiers backed by an on-chain Logos Execution Zone membership tree), where a consumer proves membership in zero
  knowledge and emits a per-epoch nullifier bound to its `(subject, key)` — preventing Sybil floods without any central
  issuer or identity disclosure, and allowing unlinkable key rotation across epochs.
- Three choices in §3.1–§3.2 guarantee RLN / LEZ-RLN needs no spec redesign later:
  1. **`? proof` is opaque per `admission_profile`**, bound to `(profile, subject, audience, remote_profile,
     leaf_spki_sha256)` — no hardcoded `COSE_Sign1` or `kid` in the contract;
  2. **Verification may read local consensus/membership state** (such as a locally tracked LEZ-RLN Merkle root window,
     consistent with `RUNTIME §9.3.7`), while forbidding network fetches to caller-named locations;
  3. **Optional `expires_at` and inactive/epoch eviction** let RLN admissions be scoped to an epoch and let
     non-revoked expired records and old epoch nullifiers be garbage-collected cleanly.

## 3. The proposal

The text below is for the spec owner. Wording follows the specs' style. New text is quoted in full; changed text shows
the old and the new sentence.

### 3.1 TRANSPORT

**Change §8.4, l.1206–1209.**

Old:
> A peer MUST NOT create or accept a trust anchor or Runtime enrollment solely because an unknown credential is presented
> during connection establishment. The applicable trust anchor and enrollment MUST be established through explicit policy or
> authorized provisioning before the connection is accepted.

New:
> A peer MUST NOT create or accept a trust anchor or Runtime enrollment solely because an unknown credential is presented
> during connection establishment. For an outbound connection, and for any inbound session other than an admission
> session under Section 8.4.3, the applicable trust anchor and enrollment MUST be established through explicit policy or
> authorized provisioning before the connection is accepted. On an admission session under Section 8.4.3, accepted only
> by a listener enabled for remote admission, the caller's credential is validated under that section so that the caller
> may invoke the intrinsic admission endpoint; presenting the credential during the handshake creates no enrollment or
> trust anchor by itself, and the admission session carries no Runtime Control or provider traffic.

**Change §8.4.1, l.1224.**

Old:
> Each peer MUST validate the other peer's credential, trust anchor, and Runtime enrollment before sending or accepting a
> Transport Hello.

New:
> Each peer MUST validate the other peer's credential, trust anchor, and Runtime enrollment before sending or accepting a
> Transport Hello. On an admission session under Section 8.4.3, the target validates the caller's credential under that
> section instead, because the caller's enrollment does not yet exist. The caller still validates the target's
> credential, trust anchor, and enrollment.

**Change §8.4.1, l.1235–1238.**

Old:
> For an inbound caller whose Runtime identity is not known before TLS authentication, the accepted public key MUST match
> exactly one active enrollment under this profile. No match, multiple Runtime identity matches, a stale or conflicting
> enrollment, or a revoked enrollment MUST fail authentication and close the connection.

New:
> For an inbound caller whose Runtime identity is not known before TLS authentication, the accepted public key MUST match
> exactly one active enrollment under this profile, except on an admission session under Section 8.4.3. Multiple Runtime
> identity matches, a stale or conflicting enrollment, or a revoked enrollment MUST fail authentication and close the
> connection. No match MUST fail authentication and close the connection, unless the listener is enabled for remote
> admission and the conditions of Section 8.4.3 hold.

**Change §3.1, the Hello checks, l.464–470.** After l.466 ("On a remote intrinsic Runtime Control endpoint, a well-formed
`module` that differs from the endpoint name is treated the same way."), add:
> On a remote intrinsic admission endpoint, a well-formed `module` that differs from the endpoint name is treated the
> same way.

After l.470 ("An ordinary protected provider route uses the route-ticket validation defined in Section 8.1."), add:
> A remote intrinsic admission endpoint requires an empty `token` (Section 8.4.3).

**New §8.4.3 Admission Sessions.**

> A listener is enabled for remote admission only by one or more protected admission entries for that listener, defined
> by LOGOS-MODULE-RUNTIME Section 9.3.7.1. The listener's `enabled` state also applies; `runtime_control_enabled` and
> provider exports have no effect on admission. A listener without an admission entry MUST NOT accept an admission
> session.
>
> Before certificate validation of a caller whose key matches no active enrollment, the target MUST apply the listener's
> bound on concurrent admission sessions. When that bound is reached, the target MUST close the connection before
> certificate validation. The target MUST then accept the connection as an admission session only when all of the
> following hold:
>
> - the TLS handshake completed with mutual authentication under the selected profile, so the caller proved possession of
>   the private key of its presented leaf certificate;
> - the caller's presented certificate satisfies the certificate policy of at least one admission entry of this listener:
>   either a well-formed self-signed end-entity certificate permitted for direct-anchor self-admission under that entry
>   (meeting the validity-time, Key Usage, and Extended Key Usage rules of Section 8.4.1), or a certificate path
>   validating under RFC 5280 Section 6.1 to a certificate anchor configured on that entry under Section 8.4.1;
> - the leaf certificate's `SubjectPublicKeyInfo` matches no active enrollment for this profile, and its SHA-256 is not
>   in the target's set of revoked keys (or, where the applicable entry forbids re-admitting an already-seen key, its
>   retained admitted-keys set) under LOGOS-MODULE-RUNTIME Section 9.3.7.1; and
> - the listener's and matching entry's bounds on concurrent admission sessions, including per-key bounds counted after
>   the handshake proves key possession and before the Hello is processed, permit another admission session. When a
>   bound is reached, the target MUST close the connection.
>
> Where Section 8.4.1 speaks of the caller's enrollment, the enrollment's trust anchor, or the enrollment SPKI match, an
> admission session uses the matching admission entry's certificate policy and requires no prior enrollment match. TLS
> proof of private-key possession remains mandatory.
>
> Any revocation or membership evidence consulted during an admission session MUST come from the target's protected
> policy or locally retained state. The target MUST NOT fetch evidence, certificates, proofs, or keys from a location
> that the caller's certificate or admission request names.
>
> On an admission session, the caller's Hello MUST select the `logos_runtime_admission` endpoint defined by
> LOGOS-MODULE-RUNTIME Section 9.3.7.1, with an empty `token`. The Hello checks of Section 3.1 apply. After the Hello
> exchange the caller MAY send exactly one Request, for `admit_runtime`. The target MUST reject a Request for any other
> method, or a second Request, with ProtocolError `NOT_AUTHORISED`, and close the connection. This differs from the
> `METHOD_NOT_FOUND` answer of an ordinary route on purpose: an admission session allows one exchange and nothing else.
> Cancel follows Section 6. After it sends the Response, the target MUST close the connection. The channel-binding value
> of Section 8.4.1 is not used on an admission session.
>
> An admission session MUST NOT establish a route, redeem a ticket, dispatch Runtime Control, disclose providers,
> listeners, exports, schemas, or enrollment state, or carry payloads marked `_sensitive`. It MUST NOT be reused after
> the Response. The caller authenticates as the admitted Runtime only on a new connection.
>
> Under `logos.remote.quic`, an admission session uses the connection's one stream, as any provider session does. Neither
> profile carries an admission Request in TLS early data or QUIC 0-RTT, which Sections 8.4.1 and 8.4.2 already exclude.
>
> The target MUST bound the time from connection to Request and the Request size. When either bound is exceeded, the
> target MUST close the connection without a Response. The resource limits of Section 8.6 apply.
>
> The caller MUST open an admission session only to a target Runtime whose identity it authenticates through its own
> protected trust input, under the rules for any remote connection. A caller that gets no Response, or a `CANCELLED`
> Response, MUST first try an ordinary connection before sending `admit_runtime` again, because the target may have
> created the enrollment before the answer was lost or the request was cancelled.

### 3.2 RUNTIME §9: Remote Admission

**Change l.1714–1715.**

Old:
> This specification defines no pairing exchange or general provisioning method.
> The authenticity of peer enrollment and trust input MUST be established independently of an unauthenticated connection.

New:
> This specification defines no pairing exchange or general provisioning method. It defines one optional provisioning
> operation, remote admission (Section 9.3.7.1), in which a listener enabled by protected deployment input admits an
> inbound caller under a named admission profile. The authenticity of peer enrollment and trust input MUST be
> established independently of an unauthenticated connection, except for an inbound caller's enrollment created under a
> protected remote-admission entry whose profile and policy bound the resulting uses (Section 9.3.7.1).

**New section: Remote Admission (proposed as §9.3.7.1, a subsection of §9.3.7).**

> Remote admission lets a Runtime that is not enrolled at a target Runtime request enrollment over an admission session
> (LOGOS-MODULE-TRANSPORT Section 8.4.3) under an admission profile enabled on that listener. It is optional. A Runtime
> that does not implement it behaves as if no listener had an admission entry. Nothing advertises whether a Runtime
> implements it or which listeners or profiles accept it.
>
> **Admission entries.** A listener accepts remote admission only through one or more protected admission entries for
> that listener. An entry is protected deployment input. It is not a field of `remote_listener_record`, and Runtime
> Control MUST NOT create, change, or remove it. A listener has at most one entry for each `admission_profile` (or, for
> profiles parameterized by a certificate anchor, each pair of profile and anchor). Each entry names:
>
> - `admission_profile`: the identifier of the admission profile;
> - the certificate policy for the admission session: direct-anchor self-signed end-entity certificates, or a specific
>   certificate anchor and chain-length bound;
> - any profile-specific verification parameters in protected input or locally bound state (for example, a local
>   membership-tree root source and epoch bounds for a zero-knowledge rate-limiting profile, or an admission-issuer key
>   for a signed-credential profile, subject to the trust-root and checkpoint binding rules of Section 9.3.7);
> - the allowed `uses`: for any profile that accepts self-signed certificates without an authenticated external proof or
>   uses an anonymous membership proof, `uses` MUST contain `"provider-access"` only and MUST NOT contain
>   `"runtime-control"`;
> - the largest number of active Runtimes admitted under the entry, the highest admission rate, and the bounds on
>   concurrent admission sessions and Request size;
> - optional enrollment expiry (`max_lifetime`) and inactivity eviction (`idle_ttl`) bounds; and
> - optional policy labels attached to enrollments created under the entry.

```cddl
; The types of contract logos.runtime_admission. The full contract declaration, with its
; one method admit_runtime, follows in the form the specs use for Logos contracts.

logos.runtime_admission.runtime_instance_id = tstr .size (1..128)

logos.runtime_admission.admit_runtime_request = {
    profile: tstr .size (1..128),
    subject: logos.runtime_admission.runtime_instance_id,
    ? proof: bstr .size (1..65536),
}

logos.runtime_admission.admit_runtime_response = {
    status: "admitted",
    ? expires_at: uint,                           ; milliseconds since the Unix epoch
}
```

> **The endpoint.** A remote admission surface is exposed as the `logos_runtime_admission` Logos endpoint over
> LOGOS-MODULE-TRANSPORT. The Transport Hello `module` field identifies that endpoint as `logos_runtime_admission`. The
> Transport Hello `schema` field carries the structural schema identity of the `logos.runtime_admission` contract. The
> endpoint is not Runtime Control: the Runtime Control contract does not include it, Runtime Control introspection does
> not return it, and it is reachable only on an admission session under LOGOS-MODULE-TRANSPORT Section 8.4.3.
>
> **Baseline profile: `logos.runtime-admission.self-v1`.** Conformant implementations of remote admission SHOULD support
> `logos.runtime-admission.self-v1` for permissionless public provider deployments:
>
> - the entry's certificate policy accepts a self-signed end-entity certificate meeting LOGOS-MODULE-TRANSPORT Section
>   8.4.1; no Certificate Authority or external issuer is used;
> - `proof` MUST be absent in `admit_runtime_request`;
> - TLS proof of private-key possession on the admission session authenticates the caller's possession of the leaf
>   `SubjectPublicKeyInfo` to be bound to `subject`; and
> - allowed `uses` is `["provider-access"]` only.
>
> **Requirements on proof-carrying admission profiles.** Additional admission profiles (for example, zero-knowledge
> membership and rate-limiting nullifier profiles such as RLN / LEZ-RLN, or signed-credential profiles) MAY be defined
> without changing `logos.runtime_admission`. Every proof-carrying profile MUST:
>
> - require `proof` to be present and within the profile's byte bound (at most 65 536 bytes);
> - cryptographically bind `proof` to the UTF-8 profile name, `subject`, the target's own Runtime identity, the session's
>   remote transport profile, and the SHA-256 digest of the session's authenticated leaf `SubjectPublicKeyInfo`, so that
>   a proof cannot be replayed for another key, Runtime identity, target, or transport profile;
> - verify `proof` exclusively against protected deployment input or locally verified Runtime/module state (Section
>   9.3.7), without fetching from caller-named locations; and
> - specify any replay key, nullifier, or epoch validity window that Group B must enforce and retain.
>
> **The checks.** On `admit_runtime`, Runtime MUST perform the checks of group A, then the checks of group B. Group A
> depends only on the caller's input, the session's authenticated certificate, and the matching entry's verification
> parameters (including any read-only local root checkpoint). It MUST complete before any check of group B reads
> per-peer enrollment, revocation, or nullifier state.
>
> Group A:
>
> - A1. The request matches `admit_runtime_request`, `subject` is a lowercase canonical UUID version 4 string (Section
>   9.3.7), `profile` selects an enabled admission entry of this listener whose certificate policy the session's
>   certificate satisfied, and `? proof` obeys that profile's presence and size rules.
> - A2. Profile verification succeeds under the selected entry (for `self-v1`, `proof` is absent; for a proof-carrying
>   profile, `proof` verifies and binds `(profile, subject, target, session_profile, SHA-256(leaf SPKI))` within the
>   entry's accepted time or epoch window).
>
> Group B:
>
> - B1. `subject` is not the target's own Runtime identity.
> - B2. No active or revoked enrollment record exists for `subject` under any profile, and no currently retained
>   admission names `subject`.
> - B3. The leaf key's SHA-256 is not in the target's revoked-keys set, and no active enrollment record holds the key.
> - B4. Any profile-defined single-use identifier or epoch nullifier has not already been consumed within its retention
>   window.
> - B5. The entry's active admitted-record count and admission rate permit another admission.
> - B6. Internal Runtime admission policy allows the change under LOGOS-MODULE-CAPABILITY-AUTHORITY Section 3.4, and
>   denies any `subject` that a grant or authority policy already names as a consumer's Runtime or as a grant target.
>
> Checks B1 to B6 and the durable writes below MUST be one atomic step with respect to any concurrent admission or
> enrollment change for the same `subject`, the same key, or the same profile nullifier.
>
> **The record and retention.** When every check passes, Runtime MUST durably create an `active` enrollment record
> (`runtime_instance_id` = `subject`, `profile` = session profile, `revision` = 1, `trust_anchor` = the caller's
> direct-anchor certificate or the entry's certificate anchor, `subject_public_keys` = `[leaf SPKI]`) together with its
> retained admission metadata (`admission_profile`, allowed `uses`, entry policy labels, optional `expires_at`, and any
> profile nullifier) and audit record before sending `admit_runtime_response` and closing the session.
>
> A failed request creates no enrollment record or nullifier entry; bounds, rate counters, and audit records are updated
> as for any refused operation. Every failed check MUST answer `NOT_AUTHORISED` without detail, except malformed CBOR or
> schema-validation failure, which MAY answer `INVALID_PARAMS`.
>
> **What admission makes eligible.** An admitted enrollment makes the Runtime eligible under Section 9 only for the
> `uses` retained in its admission, and never as a grant target or outbound connection target. Every route still requires
> its own allow decision; policy MAY use the retained admission profile and entry labels as inputs.
>
> **Expiry, eviction, and revocation.** If an admitted enrollment carries `expires_at` or exceeds the entry's configured
> `idle_ttl` without active sessions, Runtime ceases to treat the enrollment as active (closing open sessions on
> `expires_at`). Deployment retention policy MAY evict expired or idle *non-revoked* admitted records and expired epoch
> nullifiers so storage remains bounded and privacy-preserving profiles can rotate identities across epochs. Revoking an
> admitted Runtime marks its record `revoked` (closing affected connections) and retains its key's SHA-256 in the
> revoked-keys set so that key cannot re-admit itself while the revocation is retained.
>
> **Loss of state.** Admitted records, nullifiers, and runtime-added revocations exist in retained state. After a loss of
> retained state, Runtime re-establishes protected deployment input (including protected revocations and admission
> entries) and does not restore lost admitted records; previously admitted peers re-enroll on reconnect. A revocation
> that must outlive a total loss of retained state belongs in protected input.

### 3.3 CA: position on admission proofs, and internal policy decision

**Add after CA l.1462:**
> A remote admission `proof` (LOGOS-MODULE-RUNTIME Section 9.3.7.1), such as a zero-knowledge membership and
> rate-limiting nullifier proof or key-bound admission credential, is enrollment input bound to the caller's
> TLS-authenticated public key. It MUST NOT be accepted as a route ticket, a grant, or an authority decision.

**Add to CA §3.4:**
> An enrollment created through remote admission (LOGOS-MODULE-RUNTIME Section 9.3.7.1) has no module consumer. It is
> decided by internal Runtime policy under `remote_enrollment_scope`: `remote_runtime` equal to `subject`, `actions`
> equal to `["enroll"]`, and `uses` equal to the entry's allowed `uses`. The caller MUST NOT be represented as a module
> instance.

### 3.4 SECURITY

**§6.1, paragraph on remote admission:**
> A listener enabled for remote admission accepts restricted admission sessions from callers without a prior enrollment.
> Pre-validation concurrency bounds protect certificate checking, and post-handshake per-key bounds apply only after TLS
> proves private-key possession so copied public certificates cannot exhaust a peer's slot. Under the baseline
> `logos.runtime-admission.self-v1` profile, key possession binds session continuity, per-key rate buckets, and key
> revocation, but provides no Sybil cost against generating new keys; deployments rely on network-prefix bounds, request
> rate limits, and bounded inactive-record retention, or select a proof-carrying admission profile (such as a
> zero-knowledge rate-limiting nullifier profile) when cryptographic Sybil resistance is required.

**§10, residual risks:**
> - Under `logos.runtime-admission.self-v1`, revoking an admitted Runtime blocks that Runtime identity and public key,
>   not the underlying party, who can generate a new key and Runtime identity subject to network-prefix, rate, and
>   capacity limits (or proof requirements under stronger admission profiles).
> - Revocations and admitted records kept only in retained state do not survive a total loss of retained state unless
>   recorded in protected deployment input.

**§13, safe deployment defaults:** add "keep remote admission disabled unless a protected admission entry explicitly
enables it on a listener, and restrict open or anonymous admission entries to `provider-access` only".

## 4. Threats

| Threat | What stops it |
|---|---|
| Replaying another peer's `proof` (e.g., future RLN proof) | Every proof-carrying profile binds `(profile, subject, target, remote_profile, SHA-256(leaf SPKI))`; handshake proves possession of that leaf private key (A2). |
| Taking an enrolled or policy-named Runtime's id | `B1`, `B2`, and `B6` refuse the target's own id, any active/revoked id, and any id named in grants or authority policy. |
| A revoked key re-admitting itself under a new id | Retained revoked-keys set checked both at session acceptance (§8.4.3) and atomically in `B3`. |
| Sybil key floods under `self-v1` | Pre-validation admission cap, per-prefix admission/connection rates, active record cap (`B5`), 4-bucket request rates, and `idle_ttl` eviction of inactive non-revoked records; upgradable to RLN / LEZ-RLN via `? proof` without protocol break. |
| Sybil double-registration within an epoch under future RLN / LEZ-RLN | Epoch nullifier check (`B4`) rejects or slashes duplicate epoch registrations while keeping cross-epoch key rotation unlinkable once old epoch records expire. |
| Gaining Runtime Control or grant-target status | Entry caps open/anonymous profiles to `provider-access` only; admitted Runtimes never resolve as grant or outbound targets. |
| Holding a peer's per-key slot with a copy of its public cert | Per-key session bound is counted only after TLS `CertificateVerify` proves private-key possession (§8.4.3). |
| Probing existing Runtime ids or keys | Group A finishes before any Group B state read; uniform `NOT_AUTHORISED` on all Group B failures. |
| SSRF via caller-supplied proof/cert URLs | All verification uses protected input or local Runtime/module state; caller-named network fetches are forbidden (§8.4.3). |
| Man-in-the-middle on the provider | Caller authenticates the target provider's pinned enrollment before sending Hello (§8.4.1, §8.4.3). |
| Lost response or `CANCELLED` | Caller tries an ordinary connection first before retrying `admit_runtime` (§8.4.3). |

## 5. One sequence, end to end (`self-v1` today, `lez-rln` tomorrow)

1. The provider operator enables a protected admission entry on its public `tls-tcp` listener (`admission_profile =
   "logos.runtime-admission.self-v1"`, `uses = ["provider-access"]`, session/rate/count caps, `idle_ttl = 90d`).
2. The consumer app ships with the provider's direct-anchor enrollment in its protected trust input, and generates its
   own standard self-signed P-256 Runtime credential and UUIDv4 locally at first launch — **zero out-of-band network
   calls**.
3. On first connect, TLS 1.3 completes mutually: the consumer verifies the provider's pinned certificate, and the
   provider verifies the consumer's self-signed certificate shape, sees an unknown unrevoked key, and opens an admission
   session.
4. The consumer sends Hello to `logos_runtime_admission` (empty `token`) and one Request:
   `admit_runtime({ profile: "logos.runtime-admission.self-v1", subject })` (or, under a future `lez-rln` entry,
   includes `proof: <zk_rln_proof>`).
5. The provider runs Group A and atomic Group B, durably writes the `active` enrollment record (revision 1), replies
   `{ status: "admitted" }`, and closes the admission session.
6. The consumer reconnects on the same port as an ordinary enrolled Runtime and establishes its `provider-access` routes.

## 6. Open questions for the spec owner

- **Q1. Section numbering.** We propose `§9.3.7.1` under `RUNTIME §9.3.7` to avoid renumbering later sections; another
  number works equally well.
- **Q2. Internal Runtime policy for `remote_enrollment_scope`.** Confirming the `CA §3.4` reading (matching `CA §12`
  l.1477's "Capability Authority or internal Runtime policy") that in-band remote admission is decided by internal
  Runtime policy with no module consumer.
- **Q3. Policy matching a class of admitted Runtimes.** Confirming that provider-access policy may match Runtimes by
  their retained admission profile or entry policy labels rather than enumerating every Runtime UUID in advance.
