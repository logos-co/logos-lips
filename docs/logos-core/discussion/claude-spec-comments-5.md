# Logos Core module specs — findings in the text added at `513c8faa`

This document lists gaps in the text that revision `513c8faa` ("Define Open Admission and remote session
renewal in Logos Core") adds to the Logos Core module specs (`docs/logos-core/raw/spec-*.md`). It holds
one finding so far; further findings on that revision are added under later numbers. The open points of
the earlier audits are in `claude-spec-comments-3.md` and `claude-spec-comments-4.md`, which cite the
preceding revision `6cac8335`.

**Conventions.**
- Short names: RUNTIME, CA (Capability Authority). `l.N` is a line of the specification file at
  `513c8faa` (`git show 513c8faa:docs/logos-core/raw/<file>` gives the text, whatever revision a working
  tree holds).
- The findings of this document are numbered `VF-`. Other identifiers name items of the earlier
  documents.
- Roles are neutral: consumer C, provider P, source Runtime S (C's Runtime), target Runtime T (P's
  Runtime).
- Every quotation is exact and was checked by program against the line it cites.

## Summary

| Item | Subject | Kind |
|---|---|---|
| VF-01 | An Open Admission cannot be renewed or replaced before it ends, so C loses its routes and subscriptions at every deadline | gap |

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

## 2. What was checked

All thirteen specification files were read as annotated diffs from the preceding revision to `513c8faa`,
and the passages cited here were read again in the full text. The section numbers were checked by
program against the headings of the file they name.
