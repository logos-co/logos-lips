# Logos Core module specs — findings at `91b1e4cd`

Revision `91b1e4cd` ("Preserve remote session continuity across authorization refreshes") changes five of
the Logos Core module specs (`docs/logos-core/raw/spec-*.md`). It answers part of
`claude-spec-comments-5.md`, whose findings VF-01 to VF-11 cite the preceding revision `513c8faa`. This
document says where each of those findings stands at `91b1e4cd` and lists what the new text leaves open.
`claude-spec-comments-5.md` is unchanged. This document was amended after a review of it; Appendix C lists
what changed. VF-19 and VF-20 were added later and concern text that the revision does not change.

**Conventions.**
- Short names: RUNTIME, INTERFACE, TRANSPORT, CA (Capability Authority), PM (Package Manager), SECURITY,
  COMMITMENT (the commitment model), BCP (the system BCP). `l.N` is a line of the specification file at
  `91b1e4cd` (`git show 91b1e4cd:docs/logos-core/raw/<file>` gives the text, whatever revision a working
  tree holds). With "old" before the name it is a line at `513c8faa`.
- The new findings are `VF-12` to `VF-20`. They continue the numbering of the preceding document. `VF-12`
  to `VF-18` concern the same mechanism, and most of them follow from the answer to VF-01.
- Roles are neutral: consumer C, provider P, source Runtime S (C's Runtime), target Runtime T (P's
  Runtime).
- Every quotation is exact and was checked by program against the line it cites.

## Summary

**The findings of the preceding document.**

| Item | Subject | At `91b1e4cd` |
|---|---|---|
| VF-01 | An Open Admission cannot be renewed or replaced before it ends | answered (Appendix A) |
| VF-02 | The code for exhausted evaluation capacity depends on where T checks it | open, unchanged |
| VF-03 | No evidence is defined for carrying a marked method on a remote route | open, unchanged |
| VF-04 | The remote transport profiles keep their identifiers across an incompatible change | open, unchanged; a related point (Section 2) |
| VF-05 | The manifest schema root changes and no earlier root is listed as accepted | open, unchanged |
| VF-06 | A connection that sends no Hello has no required time bound on an open listener | open, unchanged |
| VF-07 | How Capability Authority learns the export of an admission reference is not stated | open, wider (Section 2) |
| VF-08 | Editorial points | of twelve, one half answered and one weighs more (Section 1) |
| VF-09 | A Control association that stops answering stays live with no time bound | open, worse (Section 2) |
| VF-10 | A continued provider session ends at a remote-use deadline that S has already replaced | answered (Appendix A) |
| VF-11 | Which remote-use decisions a route depends on is not stated | point 2 answered, point 1 weighs more (Section 1) |

**New findings.**

| Item | Subject | Kind |
|---|---|---|
| VF-12 | A refresh that comes a moment late is final, and no lead time or repetition is required | gap |
| VF-13 | What a refresh before a policy cutoff is answered, and when a Runtime may stop asking | unclear rule |
| VF-14 | Admission refreshes stand under the limits that unauthenticated Hellos fill | unclear rule |
| VF-15 | S cannot tell why an admission ended, and C has no date for its end | gap |
| VF-16 | Which bindings, routes and sessions need a fresh remote-use decision is not stated | unclear rule |
| VF-17 | What ends with a remote-use decision that got no replacement is not stated | unclear rule |
| VF-18 | Editorial points | editorial |
| VF-19 | Two points on a module instance across a package update | editorial, outside the revision |
| VF-20 | What a start answers that a later stop has ended | editorial, outside the revision |

VF-12, VF-14 and VF-09 most need an answer. The revision lets an admission last as long as T's policy
allows. These three decide how long it lasts otherwise: one slow evaluation ends it (VF-12), peers without
any authority can crowd out its refresh (VF-14), and when its peer is gone nothing ends it (VF-09).

## 1. Findings of the preceding document that the revision answers in part

### VF-11 — Point 1 remains, and a duty with a clock now depends on it
- **What is answered:** point 2 asked whether an open session depends on the decision for its invocation
  address as it does on the one for the Control address. The new text speaks of each decision:
  "Each required remote-use decision is a condition of continued use, not the authorization installed on the provider session." (RUNTIME l.2838).
  "For each continuing remote-use decision, the source Runtime MUST enforce `valid_until` and a monotonic bound no longer than the remaining wall interval at installation." (RUNTIME l.2841).
  The decision for the invocation address is a required one by RUNTIME l.3284.
- **What remains:** point 1, which Control input a route depends on when C holds bindings over several
  addresses of T, or when the route has outlived its binding (RUNTIME l.2836, l.3259, l.3260). At
  `513c8faa` the answer decided what a withdrawal ends. Now it also decides for which input S must keep a
  decision current:
  "When a live binding, route or session needs remote-use authority beyond the current decision's validity," (RUNTIME l.2844)
  "the source Runtime MUST seek a fresh decision before expiry, even without traffic." (RUNTIME l.2845).
  The fresh allow must be "for the same consumer and binding" (RUNTIME l.2846). There the binding is the
  input that a decision's scope carries (CA l.487), so each decision has its own. The "live binding" of
  RUNTIME l.2844 is the handle that C holds. For a route whose handle was released, or which a second one
  reaches as well, the text does not say for which input S must keep a decision current.
- Point 3, that one scope serves a Control binding and an invocation address, is unchanged.

### VF-08 — Two of the twelve editorial points
- **An end too far ahead to compute with** is half answered. For an admission decision and for a
  continuing remote-use decision the consequence is now stated: the decision is not installed (CA l.1029,
  RUNTIME l.2843). It is still not stated for a cached decision, a route's `expires_at` or an execution's
  authorization.
- **An admission that T ends under its own limits has no cause of its own** weighs more. With refresh, T's
  own limit under RUNTIME l.2999 is the usual end of an admission that nothing uses (see VF-09), and the
  causes of RUNTIME l.3013 to l.3015 still do not name it.
- The ten other points are unchanged.

## 2. Findings of the preceding document that remain open

### VF-09 — The one bound that the finding named is gone
- **In one sentence:** a Control association whose peer has gone silent was bounded by the admission's
  deadline, and an admission no longer has one, so the association is now held, evaluated and audited
  without end.
- **Specs:** RUNTIME §9.3.9.1 l.2979, §9.3.9.2 l.2994, l.2999-3000, l.3002; CA §8 l.1026; TRANSPORT
  §8.4.3.1 l.1501, l.1504
- **What changed:** the finding said that C is held on a dead association until the admission's deadline,
  and that at T the association keeps its place for the same time. T now seeks fresh decisions for as long
  as the admission is live, whether anything uses it or not:
  "While an Open Admission is live, the target Runtime MUST seek a fresh admission decision locally before the current decision expires." (CA l.1026).
  Each is an evaluation under the limits, with an audit record (RUNTIME l.3000). S holds no date at all
  (RUNTIME l.2979) and must still share the one live association (RUNTIME l.2994). The rules on when an
  association counts as lost are as they were (RUNTIME l.3002, TRANSPORT l.1501, l.1504). They name an
  idle timeout and require none, under either profile.
- **Impact:** an association whose peer is gone stays live at T until policy refuses or an
  implementation's own limit ends it (RUNTIME l.2999). Capability Authority cannot see that nothing
  answers, so it has no reason to refuse a refresh. C gets the same dead association from every
  `connect_remote` for as long as its consumer initialization lasts.
- **Suggested resolution:** as in the finding: a documented time after which a Control connection that
  shows no sign of its peer counts as lost, under both profiles. At `513c8faa` that was one of two bounds.
  It is now the only one.

### VF-07 — A new task of Capability Authority needs what the finding asks for
- **What changed:** Capability Authority now ends an admission by policy on its own:
  "Capability Authority enforces any policy cutoff by limiting `valid_until` and refusing further admission when policy no longer permits it." (CA l.477).
  A cutoff that is counted from an admission's start needs that start for each admission reference. A
  refresh brings the same inputs as the first evaluation:
  "Every admission re-evaluation uses the same Authority binding generation, admission reference and export." (CA l.1036).
  No method tells Capability Authority that an admission has ended, so the state that it keeps for a
  reference has no end either. It also grows with every admission that is opened and dropped, and under
  Open Admission any peer may do that as fast as the limits on Hellos allow (RUNTIME l.2974).
- **What would remove that state:** the second resolution of the finding, with one addition. If every
  evaluation for an admitted consumer carries the export and the time at which the admission was
  established, supplied by T as the reference is (CA l.93), Capability Authority can apply such a cutoff
  and keep nothing for a reference.
- The sentence that the finding cites as CA l.1026 is CA l.1036 at `91b1e4cd`, and begins with "Every
  admission re-evaluation".

### VF-04 — Unchanged, with a correction and a point on the Hello result
- **Correction.** An earlier version of this document counted the changed Hello result as one more case of
  this finding. It is not one. The result that a Hello of the Open Admission profiles returns loses its
  field `valid_until` (RUNTIME l.1973-1977, against old RUNTIME l.1973-1978), and an S of the preceding
  revision requires the field (old RUNTIME l.2976). But the two do not get that far. The result is
  declared in the Runtime Control contract, and a schema's identity covers every declaration of that kind:
  "The whole-schema identity commits to the schema namespace and the identities of the top-level named schema nodes." (COMMITMENT l.473).
  So the Runtime Control schema root differs between the two revisions. T checks it before it validates
  the export (RUNTIME l.2970), `schema_root` is part of the comparison (TRANSPORT l.543), and a difference
  is answered with `VERSION_MISMATCH` (TRANSPORT l.547). The Hello tells the two revisions apart, which is
  what the finding asks of a profile identifier (TRANSPORT l.1638).
- **What the case shows instead.** No method or event of Runtime Control uses the result. It is the token
  of one Hello response (RUNTIME l.2978, TRANSPORT l.578). Because it is declared in that contract, a
  change that concerns the Open Admission profiles alone changes the root of Runtime Control for every use
  of it: the Hello of every profile, the root that C passes to `connect_remote` (INTERFACE l.3930), and
  the contract that a `runtime_control_scope` names (CA l.340). TRANSPORT declares the provider token of
  the same profiles outside any contract (TRANSPORT l.1544).
- **Suggested resolution:** Declare the result where the provider token is declared, while such a move
  costs nothing.
- **If compatibility between draft revisions is not a goal** before a first publication, this finding and
  VF-05 need no new identifier and no list of earlier roots now. One sentence in each place would do: from
  which revision the rule on profile identifiers applies, and that no earlier manifest root is accepted.
  Both are the second resolutions that the findings suggest.

### VF-02, VF-03, VF-05, VF-06 — Unchanged
- The revision does not touch the passages that these findings cite. For VF-02: the evaluation limits now
  apply to refreshes too (RUNTIME l.3000), which need no code; see VF-14.

## 3. New findings

### VF-12 — A refresh that comes a moment late is final, and no lead time or repetition is required
- **In one sentence:** T and S must seek a fresh decision before the current one expires, with no required
  lead and no required repetition, and a fresh allow that arrives after the end restores nothing.
- **Specs:** CA §8 l.1026, l.1031-1032, l.1035, l.1037, l.1039; RUNTIME §9.3.8 l.2845, l.2849-2852,
  §9.3.9.2 l.3010-3011
- **Issue:** The duty names a point in time and nothing more:
  "While an Open Admission is live, the target Runtime MUST seek a fresh admission decision locally before the current decision expires." (CA l.1026).
  "the source Runtime MUST seek a fresh decision before expiry, even without traffic." (RUNTIME l.2845).
  How long before is not said, nor whether a failed attempt is repeated. A failure extends nothing:
  "A temporary evaluation failure does not by itself withdraw the admission or extend a decision's validity." (CA l.1037).
  The fresh allow counts only in time:
  "A fresh allow maintains continuous admission only if installed before either decision expires on either clock." (CA l.1031).
  After that the loss is whole:
  "Expiry without replacement ends admission." (CA l.1032).
  "Re-evaluation cannot revive an ended admission or replace independent authorization checks." (CA l.1039).
  "A fresh admission does not restore prior routes, handles or subscriptions." (RUNTIME l.3011).
  At S the sessions and subscriptions are terminated (RUNTIME l.2851). A policy change, by contrast, only
  blocks until a fresh allow arrives (CA l.1035, RUNTIME l.2849).
- **Impact:** One evaluation that takes a moment too long costs C what VF-01 described: its routes are
  revoked, its subscriptions end, and events that P commits in between do not reach it. C has no date for
  it (VF-15). How often it happens depends on the lead and the repetitions that an implementation chooses,
  and the text does not ask to document them. A Runtime that asks one millisecond before the end conforms.
  With a short validity the margin is small whatever the implementation does: a decision that is valid for
  ten seconds, with an evaluation that may take five, leaves room for one attempt.
- **What is covered:** work under way.
  "The rules for work already admitted and events already committed still apply." (RUNTIME l.2852).
  RUNTIME l.3010 says the same for an admission that ends. What is missing is the lead and a way back.
- **Suggested resolution:** Require a documented lead and at least one repetition within it. Or let an
  expiry that meets an outstanding evaluation block as a policy change does, for a bounded and documented
  time, before the end takes effect. Nothing is admitted in that time, so it is not a grace interval of
  authority.

### VF-13 — What a refresh before a policy cutoff is answered, and when a Runtime may stop asking
- **In one sentence:** when policy ends an admission at a fixed time, the text does not say whether an
  earlier refresh is allowed up to that time or denied, and the two answers end the admission at different
  moments and with different causes.
- **Specs:** CA §3.6 l.477, §5 l.628, §8 l.1026, l.1040; RUNTIME §9.3.8 l.2845, l.2851, §9.3.9.1 l.2974,
  §9.3.9.2 l.3000, l.3013, l.3015
- **Issue:** Policy ends an admission through the decisions:
  "Capability Authority enforces any policy cutoff by limiting `valid_until` and refusing further admission when policy no longer permits it." (CA l.477).
  T must ask before the current decision's end (CA l.1026). What Capability Authority answers to a refresh
  that is asked before a cutoff can be read in two ways.
  1. It allows, with the cutoff as `valid_until`. T then holds a fresh decision with the same end and must
     seek again before that end. Nothing says that it may stop when a refresh brings no later end.
  2. It denies, because no further admission is permitted. Then the admission ends when T asked, earlier
     than the cutoff by T's own lead:
  "If re-evaluation denies admission, Runtime MUST withdraw it under LOGOS-MODULE-RUNTIME Section 9.3.9.2." (CA l.1040).
- **Impact:** Under the second reading C is cut off earlier the more careful T is, and its routes record
  `authority-revoked` where the first reading gives `authority-expired` (RUNTIME l.3013, l.3015). Under
  the first reading a T that asks whenever less than its lead is left asks without pause until the cutoff,
  and each request is an evaluation under the limits of RUNTIME l.2974 and an audit record (RUNTIME
  l.3000). That series also has no clean end: an allow needs a `valid_until` later than its `issued_at`
  (CA l.628), so a request that is evaluated at the cutoff or after it gets no allow. Which cause T
  records then depends on what reaches it first, the end of the decision that it holds or a deny. The same
  holds at S for a remote-use decision (RUNTIME l.2845, l.2851). Implementations can differ in both.
- **Suggested resolution:** State that a Capability Authority which ends an admission at a time answers an
  earlier refresh with an allow limited to that time. State whether a deny to a refresh takes effect at
  once or at the current decision's end. State that a Runtime need not ask again when a fresh decision
  does not extend validity, or let a decision say that its end is final.

### VF-14 — Admission refreshes stand under the limits that unauthenticated Hellos fill
- **In one sentence:** T must refresh every live admission and must also limit evaluations before it
  submits one, the text does not say which duty yields, and so peers without any authority can end the
  admissions of others.
- **Specs:** RUNTIME §9.3.9.1 l.2974-2975, §9.3.9.2 l.2999-3000; CA §5.1 l.649, l.656, l.666, §8 l.1026,
  l.1032, §9 l.1294, l.1305-1306; SECURITY §10 l.402
- **Issue:** Two duties meet. T must seek the refresh (CA l.1026). T must also limit evaluations before it
  submits one:
  "Before submitting an Open Admission request for evaluation, the target Runtime MUST enforce finite limits on the evaluation rate and the number of outstanding evaluations." (RUNTIME l.2974).
  "Both limits apply per receiving listener and in aggregate." (RUNTIME l.2975).
  "The evaluation limits and audit requirements of Section 9.3.9.1 also apply to admission refreshes." (RUNTIME l.3000).
  Whether refreshes and Hellos share one budget is not said, nor which duty yields when a limit is
  reached.
- **Impact:** If they share it, Hellos from peers that hold no authority use up the budget, a refresh is
  not submitted in time, and the admission ends (CA l.1032, VF-12). At `513c8faa` a live admission needed
  no evaluation before its deadline unless policy changed. Now its life depends on one in every validity
  interval. The continuity that the revision adds therefore holds only while strangers leave room in the
  limits. SECURITY l.402 names the pressure and its effect on "unrelated operations that share those
  resources", not the end of live admissions.
  The audit requirement is a second dependency of the same kind. Each refresh that is evaluated needs an
  audit record (CA l.1294), and Capability Authority returns no decision before the record's retention is
  acknowledged (CA l.1305), at a point that deployment policy defines (CA l.1306). Where that point waits
  for the store, a slow audit store delays refreshes as a full limit does.
  The limits also have to be sized for the refreshes of all live admissions, which the text does not
  relate to the bound of RUNTIME l.2999.
- **What the specs already have:** the same need is met for the renewal of an execution's authorization.
  Runtime marks such a request (CA l.649), and capacity is kept for it:
  "When deployment policy requires protected execution renewal, Capability Authority MUST reserve finite, nonzero admission capacity for execution-renewal requests that ordinary requests cannot consume." (CA l.656).
  The protection reaches back to what lies before Capability Authority on the path (CA l.666). The
  refreshes of an admission and of a remote-use decision are renewals of the same kind, and the mark does
  not cover them.
- **Suggested resolution:** State that the refreshes of live admissions have capacity of their own, or
  precedence over Hellos: their number is already bounded by the live associations. Widening the rule of
  CA §5.1 to these refreshes would do it. Or add the case to SECURITY §10.

### VF-15 — S cannot tell why an admission ended, and C has no date for its end
- **In one sentence:** only T now holds an admission's end and its cause, so every end reaches S as the
  same refusal and closure, and what S records for the route and reports to C is not stated.
- **Specs:** RUNTIME §9.3.9.1 l.2979, §9.3.9.2 l.3007, l.3009, l.3013-3016, §9.3.11 l.3113, l.3115;
  TRANSPORT §3.1 l.553, l.564, §8.1 l.1073-1074; INTERFACE §5.2 l.3947; CA §3.6 l.477
- **Issue:** At `513c8faa` S verified the admission's deadline (old RUNTIME l.2976) and C received it from
  `connect_remote` (old INTERFACE l.3948). Now only T holds a date:
  "The result carries the admission reference and exact requested export." (RUNTIME l.2979).
  "A local refresh of admission authority requires no action by the consumer." (INTERFACE l.3947).
  Both Runtimes must act on the end:
  "When admission ends, both Runtimes MUST stop admitting operations and committing events under that admission." (RUNTIME l.3007).
  S can do so only "Once a Runtime knows the admission has ended" (RUNTIME l.3016). What tells it is the
  closure that T starts (RUNTIME l.3009) and the `NOT_AUTHORISED` on its sessions (TRANSPORT l.1073), and
  that says little:
  "The diagnostic MUST NOT disclose the underlying authorization condition beyond the permitted observation scope." (TRANSPORT l.1074).
  The causes of RUNTIME l.3013 to l.3015 are those that "the target Runtime records". What S records for
  the route, and what it reports to C, is not stated.
- **Impact:** C cannot tell an end that it cures by connecting again, such as a refresh that came late
  (VF-12) or T's own limit, from one that it cannot cure, such as a policy that denies it. One S records
  `authority-expired`, another `authority-revoked`, a third a transport failure. C also cannot learn in
  advance of an end that T's policy has fixed (VF-13), for instance to finish a transfer: its route's
  `expires_at` may lie after that end, since the route is subject to the admission "independently of their
  own expiry" (RUNTIME l.3115). A person in front of an application is told that it is not authorised,
  with no reason and nothing to do about it.
- **Suggested resolution:** State which failure code S records, and what it reports to C, when it learns
  of the end through the refusal or the closure alone. That needs no new message. Beyond it, T could name
  the class of the end to S before it closes the association: expired without replacement, withdrawn,
  listener or export disabled, T's own limit. Whether a peer that T has not authenticated may see that
  much needs a decision of its own: where an admission is refused at its start, the text gives one refusal
  for every cause (TRANSPORT l.553), without message or detail (TRANSPORT l.564).
- **On the date:** the end of a single decision would tell C nothing, since a refresh replaces it. Only an
  end that policy has fixed is worth telling, and it needs no field of its own. If Capability Authority
  also limits to that end the decisions that it gives for routes under the admission, each route's
  `expires_at` shows it, being the end of the route's authorization (RUNTIME l.3113). CA l.477 speaks of
  the admission decision alone.

### VF-16 — Which bindings, routes and sessions need a fresh remote-use decision is not stated
- **In one sentence:** S must seek a fresh remote-use decision when a live binding, route or session
  "needs" authority beyond the current decision, and the text does not say whether one that nothing uses
  needs it.
- **Specs:** RUNTIME §9.3.8 l.2836, l.2844-2845, l.2851; CA §3.7 l.483-484, §9 l.1294
- **Issue:** The duty depends on a need:
  "When a live binding, route or session needs remote-use authority beyond the current decision's validity," (RUNTIME l.2844)
  "the source Runtime MUST seek a fresh decision before expiry, even without traffic." (RUNTIME l.2845).
  "even without traffic" covers a session that is open and silent. It does not settle a binding that C
  holds and does not use, a route with no session, or a route that has outlived its binding (RUNTIME
  l.2836). S is allowed to ask for any of them:
  "The source Runtime may request a fresh decision for the same consumer and binding without a new consumer request." (CA l.483).
  When it must is left to the sentence above (CA l.484). Two readings follow.
  1. Every live binding, route and session needs it for as long as it is live.
  2. Only what would otherwise be terminated needs it, that is, a session and its subscriptions (RUNTIME
     l.2851). For the rest S evaluates at the next use.
- **Impact:** Under the first reading S evaluates for every binding and route that C holds, once in each
  validity interval and without end, and each evaluation is an audit record (CA l.1294). Under the second,
  the first call on a route after a pause waits for an evaluation, and whether that route still exists
  then depends on VF-17. Implementations can differ, and a C that keeps a route for occasional use sees
  the difference.
- **Suggested resolution:** State the need: while the binding, route or session is live, or only while a
  session or a subscription depends on the decision. If the second, state that S evaluates at the next use
  and that the route and the binding last until then.

### VF-17 — What ends with a remote-use decision that got no replacement is not stated
- **In one sentence:** when a remote-use decision ends without a replacement, S must terminate "dependent
  sessions and subscriptions", and the text does not say whether the route, the binding and the Control
  association of an Open Admission are among them, nor whether a later allow restores use.
- **Specs:** RUNTIME §9.3.8 l.2833, l.2849-2851, §9.3.9.2 l.2993-2994, l.3002, l.3011, §9.3.13 l.3286; CA
  §8 l.1039, l.1043
- **Issue:** The rule names two things:
  "If continued use is denied, remote-use authority is withdrawn or it expires without replacement, the source Runtime MUST terminate dependent sessions and subscriptions." (RUNTIME l.2851).
  1. **The route and the binding are not named.** Nothing passes without authority: each use is checked
     (RUNTIME l.2833), and the use of an invocation endpoint without it is refused with `NOT_AUTHORISED`
     (RUNTIME l.3286). Whether the route then fails, and with which code, or stays `ready` and is usable
     again once a later evaluation allows, is not said. For an admission the text is explicit that there
     is no way back (CA l.1039, RUNTIME l.3011). For remote-use authority there is no such sentence.
  2. **The Control association of an Open Admission** is a session:
  "The Control association is the Runtime Control session established by the Open Admission Hello." (RUNTIME l.2993).
  If it is a dependent session, S closes it, and that ends the admission (RUNTIME l.3002) with every route
  under it, including those of the other bindings that share the association (RUNTIME l.2994). If it is
  not, the admission stays live at T, and C goes on when S's authority is back. The general rule of
  Capability Authority names less:
  "It MUST terminate dependent provider sessions and subscriptions when their continued use would exceed current authority." (CA l.1043).
  A Control association is not a provider session.
  3. **A moment without an answer is enough.** A policy change only blocks until a fresh allow arrives
     (RUNTIME l.2849). An evaluation that fails at the wrong moment extends nothing (RUNTIME l.2850), so
     the decision expires without replacement and the rule above applies. That is VF-12 at S.
- **Impact:** One S treats a moment in which its Capability Authority gives no answer as a pause: the
  sessions end, the route stays, and the next call asks again. Another closes the association, and C loses
  the admission and every route under it. From outside, both report `NOT_AUTHORISED`. Under Mutual Runtime
  Enrollment the same holds for the route: one S fails it, another keeps it.
- **Suggested resolution:** State what the dependent sessions are: provider sessions only, as in CA
  l.1043, or the Runtime Control session of the binding as well. State whether a route and a binding whose
  remote-use decision ended are failed, and with which code, or only blocked, and whether a later allow
  restores them.

## 4. Editorial

### VF-18 — Editorial points
- RUNTIME l.3013 says "for admission expiry" where RUNTIME l.3002 now says "expiry of admission authority
  without replacement". The second is the event that the first records.
- INTERFACE l.3947 speaks of "A local refresh". The refresh is local to T. In the text of the consumer's
  interface it reads as S's.
- "before either decision expires on either clock" (CA l.1031, RUNTIME l.2846): the two decisions are
  presumably the one in force and the fresh one. Then a fresh allow whose own end has passed when it
  arrives is not installed. Naming the two would remove the doubt.
- A decision whose bounds cannot be established is not installed (CA l.1029, RUNTIME l.2843). When that is
  the first admission decision, T answers the Hello with the uniform refusal, since "every failure to
  establish admission produces the same refusal" (TRANSPORT l.553). A reference from CA l.1029 to that
  rule would spare a reader the search.
- "binding" has two senses in two neighbouring sentences: the handle that C holds (RUNTIME l.2844), and
  the input that a decision's scope carries (RUNTIME l.2846, CA l.487). RUNTIME l.2833 says "binding
  input" for the second. That wording in RUNTIME l.2846 would separate them (see VF-11).
- The new section of the system BCP says that "Typed native invocation can avoid serialization of method
  arguments and results." (BCP l.207). That holds for a caller that owns the provider binding (RUNTIME
  l.1024). A module that calls through a route handle hands over deterministic CBOR in direct mode as well
  (RUNTIME l.1025, l.1264). The section can be read as a promise of calls between modules in one process
  without serialization. One sentence there would prevent that.

### VF-19 — Two points on a module instance across a package update

The two points concern text that the revision does not change. They came up in reading what the specs say
on bringing a module instance's persistent state to the next version of its package.

- **An instance whose package version an update replaced.** The update replaces the installed record:
  "On success, replacement of the current root record with the updated root record MUST be atomic." (PM
  l.1734). The instance keeps what it had:
  "Installing or updating a package MUST NOT replace an existing instance's retained implementation selection."
  (RUNTIME l.3721), and a later start "MUST use its retained accepted declaration and MUST NOT select a
  replacement declaration." (RUNTIME l.3816). A handoff is defined "For an installed package" (PM l.1386).
  So after the update no handoff exists for the declaration that the instance retains, and the instance
  cannot be realized again unless that version is installed once more. No sentence draws this conclusion.
  For removal, PM says what it does not do to instances (PM l.1714); `update_package` has no such
  sentence. For a static binding RUNTIME names the same condition and its classification,
  `static-binding-mismatch` (RUNTIME l.1335, l.1336). For an instance that came from a package no
  classification is assigned to it: `prerequisite-unavailable` is in the list (RUNTIME l.3925), and the
  rule that follows speaks of "a prerequisite instance that is not ready" (RUNTIME l.3933). Two sentences
  would close it: what an update leaves of the instances of the replaced version, and the classification
  that such an instance reports.
- **Whether a state assignment can pass to another instance.**
  "Retained grants, permission settings, configuration, state assignments and execution intent MUST remain attributed to their original module-instance addresses."
  (RUNTIME l.2644).
  "The replacement receives a fresh state assignment unless an explicit authorized state-reassignment or sharing policy applies."
  (RUNTIME l.3724). Under a state-reassignment policy, is it the assignment itself that becomes the
  replacement's, so that its module record shows the old `state_assignment` (RUNTIME l.2009)? Then RUNTIME
  l.2644 has an exception that it does not name. Or does the replacement get a new assignment for the old
  storage? An implementer has to choose, and an observer sees the difference. Saying in RUNTIME l.3724
  what is reassigned would settle it.

### VF-20 — What a start answers that a later stop has ended

The point concerns text that the revision does not change. It came up in reading what the caller of
`start_module` is told when another module stops the instance before it is `ready`.

Two modules hold authority over one local module instance. The first calls `start_module` while the
instance is `unloaded`, and the request is accepted. Before the instance is `ready`, the second calls
`stop_module`. The specs say what the stop does to the attempt:
"If `stop_module` is ordered after an incomplete start or recovery,"
"Runtime MUST prevent that attempt from later making the instance `ready`." (RUNTIME l.1756, l.1757).
What the first module's invocation returns has to be gathered from three sentences.

- "For a local module implementation, success means Runtime has performed the lifecycle work needed to move the selected module instance toward `ready`, including native artifact loading and lifecycle initialization where applicable."
  (RUNTIME l.3837). Read alone, a success tells the caller that the instance is on its way to `ready`.
- "The response reports the resulting local runtime lifecycle state." (RUNTIME l.3841). By this the caller
  receives a success that reports `stopping` or `unloaded`. The sentence follows the lines on a facade
  provider (RUNTIME l.3838-3840), so it can be taken for a rule on facades alone. For `recover_module`
  the same rule stands in a paragraph that is on a local instance only:
  "The response reports the resulting local lifecycle state." (RUNTIME l.3719).
- "**Typed error outcomes.** An outcome that a correct caller must expect is reported in the response `error` arm, not through the shared invocation-error channel."
  (RUNTIME l.1887). A stop by another module is such an outcome. The `error` arm has three codes (RUNTIME
  l.2040-2042), and each belongs to another case (RUNTIME l.1888, l.1890, l.1891).

Together they leave one reading: the invocation succeeds and reports the state that the stop left. No
sentence says so, and RUNTIME l.3837 reads against it. The same holds for a start whose attempt fails:
"A subsequent startup denial or failure MUST NOT cancel that intent or change its origin." (RUNTIME
l.3824) says what remains of the intent, and not what the invocation returns. The opposite order is
ruled: a start that is ordered while the instance is `stopping`
"MUST fail and MUST NOT schedule an implicit restart." (RUNTIME l.1759).

A caller that takes a success for a start under way waits for a `ready` that does not come, and a Runtime
that fails the invocation instead is not excluded by any sentence. Two additions would settle it: in
RUNTIME l.3837, that a successful response may report `error`, `stopping` or `unloaded` when the attempt
failed or a later stop ended it; and RUNTIME l.3841 placed so that it plainly covers a local instance.

## Appendix A. Findings of the preceding document that the revision resolves

### VF-01 — Answered
- T keeps an admission alive by refreshing its decision (CA l.1026), and a refresh makes no new admission:
  "Refreshing the decision does not establish a new admission." (CA l.476).
  So the routes, handles and subscriptions under the admission stay.
- The two sentences that excluded it are gone. Old CA l.476 said that re-evaluation cannot "extend the
  original admission deadline". Old RUNTIME l.2994 said "Route and provider session renewal cannot extend
  admission."; RUNTIME l.3004 now says that renewal "cannot substitute for continued admission authority".
- This is neither of the two resolutions that the finding suggested, and it is better for C than both:
  there is no change-over at all. What the mechanism leaves open is VF-12 to VF-15.

### VF-10 — Answered
- In the way that the finding suggested first: a remote-use deadline is no part of a session's end. S
  verifies each decision "At establishment and continuation" (RUNTIME l.2839) and "MUST NOT use its
  deadline to set the session's wall or monotonic expiry." (RUNTIME l.2840).
- The successor's expiry no longer names remote-use deadlines (RUNTIME l.3624), and the text says it once
  more:
  "Remote-use and admission decision deadlines apply independently under Sections 9.3.8 and 9.3.9.2, not as limits on that interval." (RUNTIME l.3629).
- All three points of the finding are answered. The third, that no rule stated the bound for a session as
  first established, is answered by RUNTIME l.2839.

### VF-11, point 2 — Answered
- See Section 1.

## Appendix B. What was checked

The difference between `513c8faa` and `91b1e4cd` was read whole: five specification files, 61 lines added
and 28 removed (RUNTIME, CA, INTERFACE, one line of SECURITY, and an informative section of the system
BCP). The changed passages were read again in the full text of `91b1e4cd`, together with the passages of
TRANSPORT and SECURITY on admission. A program compared the quotations of the preceding document with the
new text: three quoted sentences are no longer in the specs (old CA l.476, old RUNTIME l.2994, old RUNTIME
l.3614), and VF-01, VF-07, VF-09, VF-10 and VF-11 cite a line that changed. After the review, the rule of
COMMITMENT on what a schema's identity covers was read, with the Hello rules of TRANSPORT and the section
of CA on execution renewal, and the new section of the system BCP was compared with RUNTIME §5.2 and §6.6.
For VF-19, the rules of PM on installing, removing and updating a package were read, and those of RUNTIME
on instance identity, state assignment, replacement instances and failure classifications. For VF-20,
the rules of RUNTIME on concurrent lifecycle requests were read, with its paragraphs on `start_module`,
`recover_module` and `stop_module` and the definitions of their responses and of the typed errors.
Not checked: the eight specification files that the revision does not touch, beyond those passages and the
passages of TRANSPORT on admission.

## Appendix C. Changes after review

A review of this document led to the changes below. Each stands on the specification lines that it cites.
- **Corrected:** the changed Hello result is not a further case of VF-04 (Section 2). The sentence of
  VF-14 on audit retention now says who defines the point of acknowledgement. The fourth point of VF-18
  said that the answer to a Hello was not stated; TRANSPORT states it.
- **Added:** to VF-04, where the Hello result is declared and what follows from it, and what the finding
  and VF-05 need if draft revisions need not be compatible. To VF-07, that the state grows with admissions
  that are opened and dropped, and what would remove it. To VF-09, that neither profile is required to
  have an idle timeout. To VF-13, how a series of refreshes before a cutoff ends. To VF-14, the reserved
  capacity that the specs already give to execution renewal. To VF-15, the limit on naming a cause to a
  peer that is not authenticated, and a way to show a fixed end. To VF-17, the narrower wording of
  Capability Authority. To VF-18, two points. In VF-11, the two senses of a binding.
- **Reordered:** in VF-15 the resolution that needs no new message now comes first.
