# Test plan and results

Referenced by `plan.md` §5 ("detailed EP/BVA/negative cases are in `docs/evidence/test-plan.md`") and by Gate 2 in §6. Written on 2026-11-29 from the implemented suite; every case below exists in the repository and the stated result is the one the suite produces.

## How the cases were chosen

`AGENTS.md` §10 sets the policy: **equivalence partitioning and boundary-value analysis only where a real boundary exists**, and no mechanically generated suites. A rule that says "end must be after start" has a genuine boundary at equality and is tested at three points; a rule that says "the display name is a string" has no boundary worth a case and gets none.

Two tiers, also from §10:

| Tier | Requirement | Scope |
| --- | --- | --- |
| **Tier 1** | Must exist and pass in continuous integration | Boundary checks, privacy, the accept races, expiry at commit time, startup wiring |
| **Tier 2** | One test *or* one documented manual run each | Provider failure, worker stopped, the retry policy, CSRF, the no-store header |

Totals: **927 test functions**, of which the Platform suite is 424. The suite runs against PostgreSQL, not SQLite, because three behaviours under test — the exclusion constraints, `FOR UPDATE SKIP LOCKED`, and deadlock detection — do not exist in SQLite.

## 1. Boundary-value analysis

Each row names the boundary, the values either side, and the result.

| ID | Boundary | Values tested | Expected | Result |
| --- | --- | --- | --- | --- |
| B-01 | Invitation expiry | 1 s before, exactly at, 1 s after `min(created + 24 h, start)` | Acceptable, expired, expired | Pass |
| B-02 | Confirmed games abutting | `end == next start`; 1 s overlap | Allowed; rejected | Pass |
| B-03 | Availability slot validity | `end < start`, `end == start`, `end > start` | Rejected, rejected, accepted | Pass |
| B-04 | Slot already ended | ends 1 s ago, exactly now, in 1 s | Expired, expired, active | Pass |
| B-05 | Own slots overlapping | abutting, 1 s overlap | Allowed; rejected | Pass |
| B-06 | Maximum distance filter | just inside and just outside each of 5, 10, 20, 50 km | Included; excluded | Pass |
| B-07 | Distance rounding vs filtering | a player at 10.4 km with a 10 km filter | Excluded — the filter uses the unrounded value even though the display would round to 10 | Pass |
| B-08 | Password length | 7, 8, 9 characters | Rejected, accepted, accepted | Pass |
| B-09 | Display name length | 1, 2, 40, 41 characters | Rejected, accepted, accepted, rejected | Pass |
| B-10 | Venue length | 1, 2, 100, 101 characters | Rejected, accepted, accepted, rejected | Pass |
| B-11 | Favorites cap | 49th, 50th, 51st | Accepted, accepted, rejected with a message | Pass |
| B-12 | Saved-search cap | 19th, 20th, 21st | Accepted, accepted, rejected with a message | Pass |
| B-13 | Compare cap | 1, 3, 4 players | Accepted, accepted, rejected by the server | Pass |
| B-14 | Saved search with a fixed date | yesterday, today, tomorrow | "Needs a new date", runs, runs | Pass |
| B-15 | Search results cap | a window matching more than 50 players | Exactly 50 returned, ranked | Pass |
| B-16 | Invitation start in the past | 1 s ago, now, 1 s ahead | Rejected, rejected, accepted | Pass |

**Note on B-07.** This case exists because rounding and filtering disagreeing is the kind of defect that produces a bug report nobody can reproduce: the player sees "10 km" next to a result and cannot understand why a different 10 km player is missing. Filtering on the unrounded value and rounding only for display is the resolution recorded as G-12.

## 2. Equivalence partitioning

| ID | Input | Partitions | Result |
| --- | --- | --- | --- |
| E-01 | Playing level | Valid (Beginner / Intermediate / Advanced); not in the list; empty | Pass |
| E-02 | Area code | In `areas.csv`; not in it; empty | Pass |
| E-03 | Email at registration | Well-formed and new; well-formed and already registered; malformed | Pass — note the already-registered case gives the same generic answer as a wrong password, so the form cannot be used to enumerate accounts |
| E-04 | Invitation recipient | Another eligible player; self; blocked either way; non-existent | Pass — blocked and non-existent are deliberately indistinguishable |
| E-05 | Invitation state on response | Pending; Accepted; Declined; Expired; Cancelled | Pass — only Pending is actionable; the rest give "no longer pending" |
| E-06 | Verification token | Valid and unused; already used; malformed; unknown | Pass |
| E-07 | Report category | Each of the four; one outside the list | Pass |
| E-08 | Day rule on a saved search | `today`; `tomorrow`; a weekday name; invalid | Pass — a weekday resolves to the next occurrence |
| E-09 | Viewer of a profile | Owner; another verified player; unauthenticated | Pass |
| E-10 | Viewer of an invitation | Sender; recipient; a third party | Pass — the third party receives not-found, never forbidden |

## 3. Negative and authorisation cases

| ID | Case | Expected | Result |
| --- | --- | --- | --- |
| N-01 | Edit another player's profile by direct request | Rejected | Pass |
| N-02 | Change another player's availability by direct request | Rejected | Pass |
| N-03 | Respond to an invitation addressed to someone else | Not found | Pass |
| N-04 | Cancel an invitation the player did not send | Rejected | Pass |
| N-05 | Cancel a confirmed game as a non-participant | Not found | Pass |
| N-06 | Cancel a confirmed game after its start time | Rejected | Pass |
| N-07 | Send an invitation while unverified | Rejected with a specific reason | Pass |
| N-08 | Read a report as the reporter | Rejected | Pass |
| N-09 | Respond twice to the same invitation | Second rejected | Pass |
| N-10 | Reuse a verification token | Rejected, no state change | Pass |
| N-11 | Any state change by GET | Not routed; GET never changes state | Pass |
| N-12 | POST without a CSRF token | HTTP 403 | Pass |

## 4. Concurrency (Tier 1)

These are the cases the design exists for. Each runs two real transactions against PostgreSQL.

| ID | Race | Expected | Result |
| --- | --- | --- | --- |
| C-01 | Two simultaneous accepts of one invitation | Exactly one confirmed game; the loser is told "no longer pending" | Pass |
| C-02 | Two overlapping invitations to the same player, accepted simultaneously | Exactly one confirmed game; the second is refused | Pass |
| C-03 | Accept against cancel | One winner; the loser gets "no longer pending" | Pass |
| C-04 | Accept against expiry | Expiry wins if the deadline has passed at commit time | Pass |
| C-05 | Accept against a block cascade | Consistent state; no orphaned invitation or game | Pass |
| C-06 | Forced overlapping insert, bypassing the application check | Rejected by the database exclusion constraint | Pass |
| C-07 | Deadlock between two concurrent accepts (injected) | Retried once; the player sees no error — defect A-28 | Pass |
| C-08 | Any of the above | No partial invitation, game, participant or outbox record | Pass |

**C-06 is the one worth explaining.** It deliberately circumvents the application's own check to prove the constraint, not the code, is what makes double-booking impossible. If the application check were deleted tomorrow, the invariant would still hold.

## 5. Privacy (NFR-03, Tier 1)

| ID | Case | Expected | Result |
| --- | --- | --- | --- |
| P-01 | Every screen rendered | No email address or phone number anywhere in the markup | Pass |
| P-02 | Every screen rendered | No exact location; distance is rounded and labelled approximate | Pass |
| P-03 | `data-` attributes, hidden inputs, URLs, inline JavaScript | No private field | Pass |
| P-04 | Captured log output across the suite | No address | Pass |
| P-05 | Stored `outbox` and `notification` rows | No address | Pass |
| P-06 | Unauthenticated request to every route | Only register, sign in and verify-email answer | Pass |
| P-07 | Another player's profile | Public fields only; nothing new appears after acceptance | Pass |
| P-08 | Direct server request for a private resource | Rejected, not merely hidden from the page | Pass |
| P-09 | The deployed system, all twelve authenticated pages | No `@` anywhere in the markup | Pass |

P-06 walks the URL configuration rather than a hand-written list, so a route added later cannot quietly become anonymous.

## 6. Resilience (Tier 2)

| ID | Case | Expected | Result |
| --- | --- | --- | --- |
| R-01 | Email provider unreachable | Invitation operations still succeed and commit | Pass |
| R-02 | Worker stopped, invitation past its deadline | Accept still refused | Pass |
| R-03 | Send failure | Three attempts within fifteen minutes, then recorded as failed | Pass |
| R-04 | Worker run twice concurrently | No record dispatched twice — rows are claimed `FOR UPDATE SKIP LOCKED` | Pass |
| R-05 | Integrity error inside a collection write | The surrounding transaction survives via a savepoint | Pass |

## 7. Wiring (Tier 1)

| ID | Case | Expected | Result |
| --- | --- | --- | --- |
| W-01 | `OutboxAppender` registered at startup | Present | Pass |
| W-02 | `PendingInvitationCanceller` registered at startup | Present | Pass |
| W-03 | `safety` imports nothing | Contract kept | Pass |
| W-04 | Dependency graph | Acyclic; 9 modules, 13 edges | Pass |
| W-05 | All import contracts | 17 kept, 0 broken | Pass |

## 8. Performance (NFR-01)

Driven by `ops/load_test.py` against the production server configuration with 10,000 seeded profiles.

| Concurrent users | p95 | Throughput | Errors | NFR-01 (p95 ≤ 2 s) |
| --- | --- | --- | --- | --- |
| 20 | 0.864 s | 27.3 req/s | 0 | **Met** |
| 40 | 4.085 s | 14.8 req/s | 0 | Not met |
| 60 | 6.132 s | 14.4 req/s | 0 | Not met |
| 100 | 4.715 s | 21.6 req/s | 0 | **Not met** |

The query itself: **32 ms, p95 74 ms**, for a full page of 50 results over 10,011 profiles. Raising the server from 8 threads to 32 changed nothing. The limit is per-process throughput, not the database. Measured on one laptop also running PostgreSQL and the load generator; a dedicated host gives better absolute numbers and the same curve.

## 9. End-to-end

`manage.py demo_walk` registers three players and walks profile, availability, search, compare, favorites, saved searches, invitation, acceptance, the confirmed game, notifications, decline, cancellation, blocking and reporting — printing what the system answered at each stage and failing if any stage does not do what its slice promised. It passes.

The same path was exercised against the deployed system, including a real email through the live provider and a verification click: GET does not verify; POST without a token gives 403; POST with a token verifies; the token cannot be reused.

## 10. What is not tested, and why

| Gap | Reason |
| --- | --- |
| **NFR-02** — ten representative users completing the task in two minutes | Needs ten participants; never run. Declared as not done rather than estimated. The design response to ASR-13 (availability, distance and level on one card, with the invite action on it) is implemented and tested for rendering. |
| **NFR-04** — 99.5% success over 30 days | Needs a thirty-day window the project did not have. Structured operation-level logging is in place so the measurement can be taken later. |
| Browser-level JavaScript behaviour | HTMX is vendored and used for fragment swaps only; no automated browser tests exist. Checked by hand on each screen. |
| Email deliverability to each provider | One real send was verified end to end. Spam placement across providers is not something the project can measure. |
| Load above 100 concurrent users | Not useful until the process-count question is settled; the curve is already understood. |
