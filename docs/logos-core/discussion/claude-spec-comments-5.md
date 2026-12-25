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
- The findings of this document are `VF-01` to `VF-11`. Other identifiers name items of the earlier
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
| VF-10 | A continued provider session ends at a remote-use deadline that S has already replaced | unclear rule |
| VF-11 | Which remote-use decisions a route depends on is not stated when T is reached at more than one address | gap |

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

## 3. Remote-use authority

### VF-10 — A continued provider session ends at a remote-use deadline that S has already replaced
- **In one sentence:** a remote provider session that is continued takes the deadline of S's current
  remote-use decision into a fixed bound, so it ends at that deadline although S replaces the decision
  in time, and a session that was never continued does not.
- **Specs:** RUNTIME §9.3.8 l.2834-2835, l.2841, §9.3.11 l.3102-3103, §9.3.16 l.3612-3614, l.3636,
  l.3640-3642; CA §3.7 l.482; INTERFACE §5.2 l.3757-3764
- **Issue:** Remote-use authority is standing authority that S keeps current. S checks it at each use:
  "The source Runtime MUST verify current remote-use authority for the same module and exact binding input before each dependent operation or event delivery." (RUNTIME l.2834).
  "This includes forwarding Runtime Control requests and establishing or using provider sessions." (RUNTIME l.2835).
  S replaces a decision without C taking part:
  "The source Runtime may request a fresh decision for the same consumer and binding without a new consumer request." (CA l.482).
  A session ends when the authority is not replaced:
  "If continued use is denied, remote-use authority is withdrawn or it expires without replacement, the source Runtime MUST terminate dependent sessions and subscriptions." (RUNTIME l.2841).
  Session continuation puts the same deadline into the session's own bound:
  "The consumer's effective successor wall expiry is the earliest of the provider's reported expiry, local renewed route authority expiry and the remote-use deadlines in force at installation." (RUNTIME l.3614).
  That bound stays until the next continuation:
  "Until installation, the predecessor's verified bound remains the limit." (RUNTIME l.3636).
  A later replacement of the remote-use decision therefore does not move it. Three things follow.
  1. A continued session ends at a remote-use deadline that S replaced in time. A session that was never
     continued does not, by l.2841. Renewing a route shortens its session.
  2. The bound depends on where S's replacement of its decision stands at installation: anything between
     the full validity of a remote-use decision and almost nothing. C learns the result (l.3640) and
     cannot influence it.
  3. No rule states this bound for a session as first established. If the rule of l.3614 is meant there
     too, C cannot learn the bound: a route's `expires_at` is the end of the route's authorization
     (l.3102-3103), and `materialize_route` has no output for an expiry (INTERFACE l.3757-3764).
- **Impact:** Take remote-use decisions that are valid for 5 minutes and a route that is valid for 60. S
  replaces its decision shortly before each end. At minute 54 C renews the route and the session is
  continued. The result reports a validity of at most 5 minutes, and possibly of a few seconds. From then
  on C must renew the route within each such interval (l.3612, l.3642), or the session ends with the
  subscriptions on it, although the route is valid for another hour and S held current remote-use
  authority throughout. Before the renewal, the same session ran for 54 minutes under the same
  succession of decisions. Implementations can differ: one S ends a continued session at the fixed
  bound, another only checks the authority at each use.
- **Suggested resolution:** Remove "and the remote-use deadlines in force at installation" from l.3614,
  so that remote-use authority gates the use of a session (l.2834) and ends it only under l.2841; this is
  the smallest change and agrees with the other passages. Or state that the remote-use part of a
  session's bound follows the current decision, and what `expires_at` and `valid_for_ms` then report. Or
  keep the fixed value, state it for the first session as well, report it to C at establishment, and
  require S to obtain a fresh decision at installation.

### VF-11 — Which remote-use decisions a route depends on is not stated when T is reached at more than one address
- **Specs:** RUNTIME §9.3.8 l.2814, l.2818, l.2824, l.2834, l.2837, l.2839-2841, §9.3.13 l.3249-3250,
  l.3274-3276, l.3308-3311, §9.3.16 l.3614; CA §3.7 l.480, l.488-489
- **Issue:** Under Mutual Runtime Enrollment a route can rest on two remote-use decisions: one for the
  input of the Control binding (l.2834), and one for the invocation endpoint when its address differs.
  "Authority to contact a Runtime Control endpoint alone does not authorize contact with a different invocation endpoint." (RUNTIME l.3275).
  "Under Mutual Runtime Enrollment, contact with a different invocation address requires remote-use authority for the same consumer and target Runtime with that address in `binding.address`." (CA l.488).
  That two decisions are needed is clear. Three things about them are not stated.
  1. Which Control input a route depends on. T may publish several addresses (l.2814), and C may hold a
     binding over each. Each needs its own decision:
     "A remote-use scope contains another if and only if the Logos deterministic-CBOR encodings of their `binding` values are identical." (CA l.489).
     A route established through one binding can be returned through the other. The request key is
     "scoped to the verified consumer reference and Runtime instance" (l.3308), a replay returns the
     retained result (l.3311), and S resolves a route identifier "against that binding's target Runtime
     and verified consumer reference" (l.3250), not against its address. Whether the route then depends
     on the first input, the second, both or either is not stated. The question returns after a release:
     "Releasing the binding neither revokes remote-use authority nor removes this requirement for surviving routes." (RUNTIME l.2837).
     "The module can renew or close a route through the same binding that returned it." (RUNTIME l.3249).
     Whether a later binding with the same input, or a binding over another address of T, can renew or
     close the surviving route is left to inference; l.3250 suggests that it can.
  2. Whether the invocation address's decision is kept current like the other. S verifies it "Before
     resolving, contacting or reusing an invocation endpoint" (l.3274). The duties to block new
     operations and deliveries when a decision is invalidated (l.2839), and to end sessions and
     subscriptions when it is denied, withdrawn or not replaced (l.2841), stand in the paragraphs on the
     Control binding's input. That an open session over an invocation address depends on that address's
     decision in the same way is left to inference. The plural of "the remote-use deadlines in force at
     installation" (l.3614) suggests that it does.
  3. The scope is defined for a Control binding and reused for an invocation address. `address` "selects
     its Runtime Control listener and transport profile" (l.2818), the scope "covers acquisition and
     continued use of a remote Runtime Control binding and its dependent routes" (CA l.480), and
     `connect_remote` needs an allow for "the calling module and the exact `remote_binding_input`"
     (l.2824). An allow that lets C reach an invocation address is therefore also an allow for
     `connect_remote` to that address. This point is editorial.
- **Impact:** Low in each case, and implementations can differ. When the allow for one Control address is
  withdrawn, one S ends a route that C also holds through a binding over another address, and another S
  keeps it. When the allow for an invocation address is withdrawn, one S ends the open session, and
  another delivers events on it until the next contact. An operator cannot allow an invocation address
  without also allowing a Control connection to it.
- **Suggested resolution:** State which binding input a route depends on when more than one binding of C
  returns it, for example the input of the binding that returned it last, and that a binding with the
  same input can renew or close a route that outlived its binding. State that l.2839-2841 apply to every
  remote-use decision that a session depends on. Give the invocation address a scope of its own, or say
  that the shared scope is intended.

## 4. Package Manager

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

## 5. Editorial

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
- An end too far ahead to compute with has a stated consequence in one place only. A `timestamp` is
  any `uint64` of milliseconds (CA l.568, l.614), and a decision's `valid_until` only "MUST be later than
  `issued_at`" and not later than the expiry of a supporting grant (CA l.626-627). For a session's
  replacement, where each peer "MUST bound monotonic validity" (RUNTIME l.3618), the text says what
  follows when that cannot be computed: "an elapsed bound or arithmetic overflow forbids replacement"
  (l.3619), and S "MUST NOT install a successor whose remaining validity cannot be expressed as a
  positive `valid_for_ms`." (l.3641). A Runtime that keeps a monotonic bound for the other uses of a
  decision, so that it does not use one again "after a backward clock adjustment" (CA l.643), meets
  the same arithmetic for a cached decision, a route's `expires_at`, an Open Admission's deadline and
  an execution's authorization, and nothing is said there. Such a decision is not in the list of what
  "is malformed and MUST fail closed as an evaluation failure" (CA l.638). One Runtime uses it with a
  shorter monotonic bound; another refuses it. A longest accepted validity, or one sentence on an end
  a Runtime cannot represent, would settle it.
- INTERFACE l.171 can be read as widening a route, which RUNTIME and TRANSPORT exclude.
  "`_implements` makes the referenced interface's methods and events part of the concrete module's exposed callable surface." (INTERFACE l.171)
  does not say through which route, and the primary contract and the implemented interfaces share one
  space of bare method names (l.722-724). Read alone, this says that a route which C selects through
  P's primary contract also carries the methods and events of the interfaces P implements. The other
  specs say that it does not. Such a route "exposes only methods and events defined by that primary
  contract" (RUNTIME l.878); each contract view "uses its own exact-contract route rather than one
  multi-contract route" (l.418); and for a name outside the selected contract the provider-side
  boundary "MUST NOT resolve against the backing provider's other contracts." (TRANSPORT l.1057). The
  whole surface is what a module-selected call binding presents, by one route for each view
  (RUNTIME l.882). One implementation read l.171 the wide way and served the interfaces' methods on a
  route selected through the primary contract, under that route's one decision. A clause in l.171, such
  as "each through a route that selects that contract", or a pointer to RUNTIME Section 4.2, would
  settle it. This text is older than `513c8faa`, as is that of the next point.
- A question on `discover` and `logos.schema`. Before Runtime discloses P's complete call surface
  through a module-selected call binding it needs "one `discover` allow decision for the selected
  provider and each exact primary or interface contract in its validated call surface" (CA l.297), and
  one refusal fails the request (l.298-300). These decisions "authorize metadata visibility only."
  (l.301). A route through P's primary contract needs no `discover` (l.304-305), and `logos.schema` on
  it returns "all and only the interface documents selected by its `_implements` entries" (INTERFACE
  l.3252), which route access may not filter (CA l.313). So a C that is refused `discover` for an
  interface P implements reads that interface's document all the same, once it holds a route through
  P's primary contract. Is that intended? If it is, a sentence saying that a `discover` refusal does
  not keep an implemented interface's document from a consumer of the primary contract would close
  the question. If it is not, the text does not say what `logos.schema` answers in that case.
- What the end of a peer's enrollment does to a route is not stated. At a trust update each verifier
  rechecks its connections: the peer's enrollment "must remain active" (TRANSPORT l.1353), and when
  authentication no longer holds the verifier closes the connection "and its dependent sessions"
  (l.1357). A `revoked` record "permits no new or existing authenticated session for that key"
  (RUNTIME l.2738). For Open Admission the text goes on to the routes: loss of the Control association
  "ends the admission and all dependent access" (l.2773), T "revokes its dependent routes" (l.2998)
  under a failure code the text names (l.3003-3005), and "A fresh admission does not restore prior
  routes, handles or subscriptions." (l.3001). Under Mutual Runtime Enrollment the text names nothing
  beyond the sessions. Whether the route between C and P then ends, at S when T's enrollment ends and
  at T when S's does, or stays `ready` without a session, can be read both ways. If a remote Runtime
  "is not enrolled or otherwise accepted by authority policy", the local one "MUST NOT use it for
  remote-module facades or remote routes." (l.1701-1702), and Runtime "MUST revoke or fail routes
  whose selected provider is no longer usable" (l.3360). But "Provider session loss alone need not end
  the logical route" (l.3584), and where a remote-use decision is invalidated S only blocks, "until a
  fresh allow covers the same consumer and binding" (l.2839). The reading decides whether C can renew
  the route once the peer is enrolled again, which failure code the route records, and whether C's
  handle reports withdrawn authority or a transport failure (l.1271, l.1274). One implementation left
  such a route `ready` and reported a transport failure. A sentence for Mutual Runtime Enrollment like
  l.3001 and l.3003-3005 would settle it.
- TRANSPORT l.1560 fixes a TLS exporter label that begins with `EXPERIMENTAL`, and l.1303 takes a
  normative code point from a reference listed as work in progress (l.1667). Both are worth a note on
  what happens when the label is registered or the draft changes.

## 6. What was checked

All thirteen specification files were read as annotated diffs from the preceding revision to `513c8faa`,
and the passages cited here were read again in the full text. Section references in the added lines were
checked by program against the section headings of the file they name; all resolve. The references to
external documents (RFC and FIPS numbers, the draft, the code points `0x11EC` and `0x0905`) were not
checked against their sources.
