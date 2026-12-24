# Logos Core module specs — findings in the text added at `513c8faa`

This document lists contradictions, gaps and unclear rules in the text that revision `513c8faa`
("Define Open Admission and remote session renewal in Logos Core") adds to the Logos Core module specs
(`docs/logos-core/raw/spec-*.md`). The open points of the earlier audits are in
`claude-spec-comments-3.md` and `claude-spec-comments-4.md`, which cite the preceding revision
`6cac8335`.

**Conventions.**
- Short names: RUNTIME, INTERFACE, TRANSPORT, LOADER, CA (Capability Authority), PM (Package Manager),
  CONFIG, COMMITMENT, HASH, cdCDDLe, SECURITY, BCP, CREDENTIAL (Credential Store). `l.N` is a line of the
  specification file at `513c8faa` (`git show 513c8faa:docs/logos-core/raw/<file>` gives the text,
  whatever revision a working tree holds).
- The findings of this document are `VF-01` to `VF-09`. Other identifiers name items of the earlier
  documents.
- Roles are neutral: consumer C, provider P, source Runtime S (C's Runtime), target Runtime T (P's
  Runtime).
- Every quotation is exact and was checked by program against the line it cites.

## Summary

| Item | Subject | Kind |
|---|---|---|
| VF-01 | An Open Admission cannot be renewed or replaced before it ends, so C loses its routes and subscriptions at every deadline | gap |
| VF-02 | The code for exhausted evaluation capacity depends on where T checks it | unclear rule |
| VF-03 | No evidence is defined for carrying a marked method on a remote route | gap |
| VF-04 | The remote transport profiles keep their identifiers across an incompatible change | contradiction |
| VF-05 | The manifest schema root changes and no earlier root is listed as accepted | contradiction |
| VF-06 | A connection that sends no Hello has no required time bound on an open listener | gap |
| VF-07 | How Capability Authority learns the export of an admission reference is not stated | gap |
| VF-08 | Editorial points | editorial |
| VF-09 | A Control association that stops answering stays live with no time bound, and C cannot leave it | gap |

VF-01, VF-03 and VF-05 most need an answer: each decides what an implementation or a deployment builds.
VF-01 in one sentence: a consumer cannot renew an Open Admission at the same provider without losing
its routes and subscriptions.

## 1. Open Admission

### VF-01 — An Open Admission cannot be renewed or replaced before it ends, so C loses its routes and subscriptions at every deadline
- **In one sentence:** a consumer cannot renew an Open Admission at the same provider, or obtain its
  successor in advance, so at every admission deadline it loses its routes and subscriptions there.
- **Specs:** RUNTIME §9.2 l.1849, §9.3.9.1 l.2959, §9.3.9.2 l.2985-2987, l.2992-3001, §9.3.9.3 l.3010;
  CA §3.6 l.474-476, §8 l.1029
- **Issue:** The admission deadline is fixed when the admission is established, and nothing extends it.
  "Re-evaluation under Section 8 cannot change the consumer or export or extend the original admission deadline." (CA l.476).
  "Route and provider session renewal cannot extend admission." (RUNTIME l.2994).
  A later decision can only shorten it (CA l.1029). When the deadline passes, the admission ends
  (RUNTIME l.2992), T revokes every route under it (l.2998), both Runtimes close the association and its
  sessions (l.2999), and
  "A fresh admission does not restore prior routes, handles or subscriptions." (RUNTIME l.3001).
  C cannot prepare the successor while the predecessor is live:
  "The source Runtime MUST share one live association across bindings for the same consumer initialization, target Runtime and export." (RUNTIME l.2985).
  A second `connect_remote` with the same input therefore returns a binding on the existing association,
  and one with a different input fails with `NOT_READY` (l.2986-2987). No operation on the association
  asks T for a new admission either: T permits only `establish_route`, `renew_route` and `close_route`
  there (l.3010).
- **Impact:** Every C that uses an export under Open Admission has a forced interruption at each deadline:
  its routes are revoked, its sessions close and its subscriptions end, and only then can it request the
  next admission. Events that P commits in between are not delivered. The length of an uninterrupted
  subscription is whatever `valid_until` T's policy gives. C cannot influence it: the request carries
  only the export (l.2959).
  The rule is per consumer initialization, target Runtime and export (l.1849, l.2985). A change-over
  before a deadline therefore needs a second export, or a second consumer initialization. In both cases
  the routes and subscriptions are established again, since none are carried over (l.3001), and a C
  that depends on one export of one provider has neither.
- **Suggested resolution:** Allow S to open one successor association for the same consumer
  initialization and export while the predecessor is live, bounded by T's limits; or state that the
  interruption is intended, so that contracts used under Open Admission are designed for it.

### VF-02 — The code for exhausted evaluation capacity depends on where T checks it
- **Specs:** TRANSPORT §3.1 l.551-553, l.559-564; RUNTIME §9.3.9.1 l.2964-2965
- **Issue:** T must limit the evaluation rate and the number of outstanding evaluations before it submits
  a request (RUNTIME l.2964). TRANSPORT lets T apply such a limit at either of two points:
  "For an Open Admission Control Hello, the callee may first check evaluation capacity independently of the requested export." (TRANSPORT l.551).
  A refusal at that point is `MODULE_ERROR` (l.559-562). After it,
  "Once export validation begins, every failure to establish admission produces the same refusal, including policy denial, evaluation failure and capacity exhaustion." (TRANSPORT l.553),
  and that refusal is `NOT_AUTHORISED` (l.554).
- **Impact:** For the same overload, one T answers `MODULE_ERROR` and another `NOT_AUTHORISED`. C cannot
  tell a refusal that a later attempt may cure from a policy denial. A consumer that treats
  `NOT_AUTHORISED` as final stops using a provider that was only busy.
- **Suggested resolution:** Require the export-independent check for the limits of RUNTIME l.2964, so
  that `NOT_AUTHORISED` covers only capacity that depends on the export; or state how S and C should
  treat `NOT_AUTHORISED` from an Open Admission Hello.

### VF-06 — A connection that sends no Hello has no required time bound on an open listener
- **Specs:** TRANSPORT §8.4.3 l.1480-1482, §8.6 l.1583-1591; RUNTIME §9.3.9.2 l.2990; SECURITY §10 l.402
- **Issue:** Under Open Admission the peer is unauthenticated when its handshake completes (TRANSPORT
  l.1480-1481). The limits that apply to it then are counts:
  "Implementations MUST enforce and document finite limits on connections (including incomplete Hello exchanges), outstanding calls, subscriptions, retained correlation and identifier-history state, and bytes retained for Transport input and output." (TRANSPORT l.1583).
  "Both Runtimes MUST bound resources for pending and live associations and their dependent sessions." (RUNTIME l.2990).
  No rule requires T to end a connection that has completed its handshake and sends no Hello, or an
  association that holds no route. The residual risk in SECURITY names evaluation and audit capacity
  only (l.402).
- **Impact:** A peer that completes handshakes and then stays silent holds the connection count at no
  further cost, and other callers are refused. Whether an open listener stays available depends on an
  implementation choice that the documentation duty of l.1583 does not name.
- **Suggested resolution:** Require a finite, documented time bound for an incomplete Hello on an Open
  Admission listener, and add the case to the residual risk.

### VF-07 — How Capability Authority learns the export of an admission reference is not stated
- **Specs:** CA §2 l.92-98, §3.6 l.469-471, §8 l.933-935, l.1026
- **Issue:** The initial evaluation carries the export in its one scope (l.470). Later evaluations for the
  same admitted consumer do not: "Subsequent evaluations of that consumer's authority under the same admission use the same reference." (CA l.94).
  For those, "When policy depends on the admitted export, Capability Authority MUST establish the exact export for that admission reference and Authority binding generation from authenticated context." (CA l.98).
  No text says what that context contains. The request schema has `consumer` and scopes, so the only
  defined source is the initial request, which the provider would have to retain for every reference,
  including one reserved for an attempt that was denied. No method tells the provider that an admission
  has ended, so it cannot know when to drop that state.
- **Impact:** A Capability Authority provider written against the contract alone cannot meet l.98 for a
  route request, or meets it with state that grows with the number of attempts.
- **Suggested resolution:** State that the export is the one of the initial evaluation under the same
  binding generation, and define how T tells the provider that a reference is no longer in use; or
  carry the export in every evaluation for an admitted consumer.

### VF-09 — A Control association that stops answering stays live with no time bound, and C cannot leave it
- **In one sentence:** when the Control connection of an Open Admission stops answering without an
  error, S must go on sharing it and C has no operation that gives it up, so C can be held on a dead
  association until the admission's deadline.
- **Specs:** RUNTIME §9.3.1 l.1905, §9.3.9.2 l.2985, l.2988-2989, l.2992, §9.3.16 l.3648; TRANSPORT §3.2
  l.605-608, §8.4.3.1 l.1501, l.1504
- **Issue:** S holds one association for a consumer initialization, target Runtime and export:
  "The source Runtime MUST share one live association across bindings for the same consumer initialization, target Runtime and export." (RUNTIME l.2985).
  The association lasts as long as something needs it:
  "Releasing one binding does not end an association still needed by another binding, a route or an operation in progress." (RUNTIME l.2988).
  "The source Runtime closes the association when none remain or when the consumer initialization ends." (RUNTIME l.2989).
  Its loss ends the admission (l.2992), but no rule says when a connection that carries nothing any more
  counts as lost. TRANSPORT names an idle timeout as one way to lose it, and asks for keepalives only to
  avoid that timeout, only from S, and only while a provider session depends on the association:
  "Loss of the Control stream or its connection, including through an idle timeout, ends admission and dependent access under LOGOS-MODULE-RUNTIME Section 9.3.9.2." (TRANSPORT l.1501).
  "While a provider session depends on the association, the source Runtime SHOULD use transport keepalives when needed to avoid an idle timeout on the Control connection." (TRANSPORT l.1504).
  Neither Runtime is required to find out that its peer is gone, and under the TLS/TCP profile there is
  no idle timeout unless an implementation adds one.
  C's own way to end the association is to release its bindings and close its routes. `close_route` is
  forwarded to T (RUNTIME l.1905), and its effect is stated for one outcome:
  "If successful for a route that is not in a terminal state, Runtime MUST set the route state to `closed` and prevent new ordinary calls through it." (RUNTIME l.3648).
  What S does with its record of the route when no Response arrives is not stated. The call then ends
  with an outcome that is unknown (TRANSPORT l.605-608), and the route can still count as one that
  needs the association.
- **Impact:** A C whose path to T has died silently gets the same association from every
  `connect_remote`: a device that changed network, or a T whose process has stopped while its system
  still acknowledges. Each operation on it waits for C's own time limit. This lasts until the
  admission's deadline, which T's policy sets, or until C starts a new consumer initialization. At T the
  association and its sessions keep their places for the same time (see VF-06). Implementations can
  differ: one S drops the route after an unanswered `close_route` and opens a fresh association, another
  keeps both.
- **Suggested resolution:** Require each Runtime to bound, by a documented time, how long a Control
  connection may show no sign of its peer before it counts as lost: keepalive probes or an idle limit
  under TLS/TCP, the idle timeout under QUIC. State that when a forwarded `close_route` ends without a
  Response, S treats its own record of the route as `closed`, so that l.2989 can apply.

## 2. Remote transport

### VF-03 — No evidence is defined for carrying a marked method on a remote route
- **Specs:** RUNTIME §9.3.1 l.1877, §9.3.12 l.3149-3153; TRANSPORT §8.4 l.1315-1318
- **Issue:** A remote route may now permit a method whose request or response is marked `_sensitive`, if T
  can establish that every participant on the invocation path supports the handling requirements
  (RUNTIME l.3149-3150). "Neither Mutual Runtime Enrollment nor Open Admission establishes that support by itself." (RUNTIME l.3151).
  "The target Runtime MUST verify evidence of support for the selected implementations independently of the admission decision." (RUNTIME l.3152).
  "Transport profile selection, peer authentication and unverified claims of conformance do not establish that support." (TRANSPORT l.1318).
  No specification defines that evidence: who issues it, how it reaches T and S, or how it is bound to
  the participants of one path. Under Open Admission S is a participant, and T does not identify it.
- **Impact:** Two conforming Runtimes disagree on whether such a route can be established: one answers
  `INVALID_PARAMS` (l.1877), the other establishes it. A contract with a marked method is usable across
  Runtimes only inside one deployment's private arrangement.
- **Suggested resolution:** Define the evidence, or require a named deployment profile to define it and
  add it to the BCP documentation list. State whether Open Admission can ever satisfy the rule.

### VF-04 — The remote transport profiles keep their identifiers across an incompatible change
- **Specs:** TRANSPORT §1.1 l.96-97, §8.4 l.1295-1303, §10 l.1635-1638; RUNTIME §9.3.7 l.2713-2714
- **Issue:** "An incompatible change requires a separately named transport profile whose specification defines its complete framing and message maps." (TRANSPORT l.1638).
  This revision adds message kinds 10 and 11 (l.96-97), and a peer must reject a kind it does not know:
  "Peers MUST reject unknown fields and unknown or unallocated message-kind values with ProtocolError `INVALID_PARAMS` when possible and then close." (TRANSPORT l.1637).
  It also makes one key-exchange group and one signature algorithm mandatory (l.1295, l.1303), where the
  earlier text admitted other credentials. The identifiers `logos.remote.tls-tcp` and `logos.remote.quic`
  are unchanged.
- **Impact:** The identifier no longer says which protocol a peer speaks. A trust record provisioned for
  one of these profiles with a key of another algorithm stays well formed and active (RUNTIME
  l.2713-2714) and can never authenticate; nothing rejects it at provisioning.
- **Suggested resolution:** Rename the two profiles, or state in §10 from which revision the rule applies.
  Require Runtime to reject a trust record whose keys the named profile cannot use.

## 3. Package Manager

### VF-05 — The manifest schema root changes and no earlier root is listed as accepted
- **Specs:** PM §4 l.367-372, §11 l.1219-1221, §14 l.1511
- **Issue:** The assigned manifest schema root at l.367 differs from the one of the preceding revision,
  while the `logos.package_manifest.manifest` subtree root at l.368 is the same value as before.
  "A Package Manager conforming to this revision MUST support the manifest schema identified by the roots above and MUST NOT accept a manifest under any other pair of roots." (PM l.371).
  "A later revision that changes the manifest schema lists the earlier manifest schema roots that remain accepted and defines how their manifests are presented through the Package Manager contract." (PM l.372).
  This revision lists none. An installed package is affected as well:
  "An installed record whose retained manifest commitment names such a schema is ineligible in the same way and is not an artifact-integrity failure." (PM l.1220).
  The meaning given for the error points the wrong way for an older package: "a Package Manager implementing a later revision may accept the package." (PM l.1511).
- **Impact:** Every package signed under the earlier root, and every installed record made from one, is
  ineligible after an upgrade, although its manifest has the same shape. A consumer that receives
  `unsupported-manifest` is told to expect a later Package Manager to accept it.
- **Suggested resolution:** List the earlier root as accepted, since the manifest subtree root is the
  same; or state that this revision accepts no earlier root, and widen the wording of l.1511.

## 4. Editorial

### VF-08 — Editorial points
- `renew_route` reports two different situations with one value. The table at RUNTIME l.3627-3632 has two
  rows for `not-continued`; they differ only in whether `route.invocation` is present, and the first row
  allows it to be absent. A module that receives `not-continued` without a descriptor cannot tell whether
  no exchange was attempted or one was refused.
- After a renewal whose session was not continued, the session of C's next handle is not stated. S
  "MUST use at most one live provider session for all handles" of a remote route (RUNTIME l.742) and
  returns a new handle on it if it "satisfies current authorization" (l.743). A session without the
  renewal "remains subject to its previous decision and expiry", and "a newly returned invocation
  descriptor establishes a replacement session using its fresh ticket." (l.3590-3591). Whether a
  session under its previous decision satisfies current authorization is left to inference. If it
  does, the descriptor cannot be used before the old session ends, and the new handle ends at the old
  expiry. If it does not, the replacement ends the old session and every other handle on it (l.744).
  One S returns a handle on the old session; another replaces the session. `materialize_route` has no
  output for an expiry (INTERFACE l.3757-3764), so C cannot tell which it got.
- A keyed `start_module` has no stated key scope. "A retained `request_key` is reused within its specified scope for different request fields or a different operation." (RUNTIME l.1876)
  gives `INVALID_PARAMS`. The scope is specified for `create_module` (l.3795) and for route operations
  (l.3308), and not for `start_module` (l.3816-3820). The caller must use a fresh key for each keyed
  start (l.3817); what Runtime answers when the same key arrives for another instance is left to
  inference.
- CA l.420-422 names three trust actions. A same-revision conflict is resolved by "authorized
  provisioning" (RUNTIME l.2736-2737); whether the resolving record needs `provision` or `refresh` depends
  on whether a conflicting record counts as "an active record", which no text says.
- A differing binding input on a live association fails with `NOT_READY` (RUNTIME l.2986-2987). The
  condition lasts until C releases its other bindings, and `NOT_READY` is also the code for a state that
  passes by itself. C cannot tell which of the two it has.
- RUNTIME l.3266 requires S to verify each returned route "against the request". The sentences that
  follow name the consumer reference, the Runtime of the provider, the descriptor and, under Open
  Admission, the admitted provider and listener (l.3267-3271). None names a field of the request
  (l.2075-2081). Whether a route with another `expected_contract` than the requested `contract`, with
  another provider than the one the request named (l.3279), or with more access than was requested, is
  an "inconsistent result" (l.3272) is left to inference. One S refuses it with `TRANSPORT_ERROR`;
  another gives C a route it did not ask for.
- An admission that T ends under its own limits has no cause of its own. T must bound the resources of
  live associations (RUNTIME l.2990), so it may end one that nothing uses. For the routes that go with an
  admission, l.3003-3004 name its expiry, a disabled listener and a disabled export, and then:
  "Otherwise it records `authority-revoked`." (l.3005). That cause means "The route authority has been
  explicitly withdrawn." (l.2510), and nothing was withdrawn here. An idle-time policy has a cause,
  `route-timeout` (l.2522), but l.3182 applies it when the policy "ends the route", not the admission.
  One T records `authority-revoked` for an idle admission; another times out its routes first and
  records `route-timeout`. C cannot tell from the first that it may simply connect again.
- TRANSPORT l.1560 fixes a TLS exporter label that begins with `EXPERIMENTAL`, and l.1303 takes a
  normative code point from a reference listed as work in progress (l.1667). Both are worth a note on
  what happens when the label is registered or the draft changes.

## 5. What was checked

All thirteen specification files were read as annotated diffs from the preceding revision to `513c8faa`,
and the passages cited here were read again in the full text. Section references in the added lines were
checked by program against the section headings of the file they name; all resolve. The references to
external documents (RFC and FIPS numbers, the draft, the code points `0x11EC` and `0x0905`) were not
checked against their sources.
