# ADR-007 — Implementation Stack and the Resolution of the Open Architecture Questions

- **Status:** Accepted for implementation by Ali Tahir; adopted throughout the system. **Written up as a record on 2026-11-29.** The decisions below were taken before S1 and were carried in `AGENTS.md` §1, §3 and §4 while the system was built; this file consolidates them into the decision-record format they always should have had. Nothing here was decided after the fact — every resolution is observable in the code and was in force from the slice that first needed it.
- **Decision owner:** Ali Tahir, recording the team's decision; pending sign-off by Awais Khalid and Fazeel Mehdi
- **Amends:** ADR-001 to ADR-006
- **Drivers:** CON-01 (exactly one external service), CON-03, CON-06, ASR-01 to ASR-13
- **Source:** `AGENTS.md` v5 §1, §3, §4; `architecture.md` §18 (Amendment 3)

## Context

ADR-001 to ADR-006 fixed the shape of the system — a modular monolith, one relational database, published read views, a transactional outbox — but left two classes of question open.

The first was the implementation stack. A modular monolith whose boundaries are enforced only by review will not stay modular; whatever language and tooling were chosen had to make the declared dependency graph *checkable*.

The second was a set of concrete questions the earlier records had deferred: how blocking cancels a pending invitation without `safety` depending on `invitations`; how a cross-module call that would invert a dependency is permitted at all; and what the Platform layer may legitimately do without becoming a home for business rules.

## Alternatives considered

| Alternative | Advantage | Why not chosen |
| --- | --- | --- |
| A second service for notifications or search | Independent deployment and scaling | Breaks CON-01's single-deployable assumption and adds an operational boundary the MVP cannot justify. ADR-001 already rejected this. |
| Enforce module boundaries by code review alone | No tooling to build or maintain | Boundaries maintained by discipline decay silently. This was tested in practice: four violations later reached review unnoticed by three people and were caught only by the tooling. |
| Let `safety` import `invitations` to cancel invitations directly | The shortest path to the behaviour | Creates a cycle. `safety` is consulted by search, invitations and collections; a cycle there makes the whole graph unverifiable. |
| Put the cancellation logic in the Platform layer | Avoids the cycle without a port | Platform would then hold a business rule, violating rule 14 and hiding a safety invariant away from the module that owns it. |
| **Python 3 + Django + PostgreSQL, with `import-linter` and a graph checker, and dependency inversion through declared ports** | Boundaries are machine-verified; the cycle is broken without a reverse import | The team must keep the contracts current, and a port adds one level of indirection at each inverted call. |

## Decision

**R-01 — Stack.** Python 3 with Django, PostgreSQL, and `import-linter` for boundary tests. No second framework, database or external service may be added without a further record.

**R-02 — The block cascade.** `safety` declares the port `PendingInvitationCanceller`. `invitations` implements it. Platform's startup wiring registers the implementation. `M6.block()` opens its own transaction, calls the port inside it, and appends the outbox records. The source dependency runs one way, from `invitations` to `safety`; the call crosses back only at run time.

**R-03 to R-10 — Module boundaries and data ownership.** Each module owns its tables exclusively. The published read views are the only way another module may read them, and the permitted consumers are named. No module reads or writes another module's tables directly.

**R-11 — Areas** come from a fixed list in `ops/seed/areas.csv`; no geocoding, because geocoding would be a second external service.

**R-12 — Distance** is derived per request from area centroids, rounded for display and labelled approximate. The filter uses the unrounded value. No exact location is stored anywhere.

**R-13 — No account deletion** in the MVP.

**R-14 — FR-18 date handling:** a saved search stores either a fixed date or a day rule.

**R-15 — Collection caps** of 50 favorites and 20 saved searches, enforced server-side, adjustable as configuration without an architecture change.

**Rules 14 and 15 of `AGENTS.md` §4 are introduced by this record.** Rule 14 states what Platform may do: wire, mechanise transactions, and orchestrate read-only facade calls — never start a transaction for a business module and never branch on business data. Rule 15 states that any call which would invert a dependency goes through a port declared by the called-from module or by Platform and registered at startup; a reverse import is never acceptable.

## Rationale

Django was chosen for what it makes cheap rather than for familiarity: a migration system that can express a PostgreSQL exclusion constraint, a session and authentication layer that need not be written by hand, and a template layer that renders on the server, so no second runtime appears. PostgreSQL was chosen for one specific capability — an exclusion constraint over a time range with `btree_gist` — which turns "no double-booking" from an application check that can be wrong into an invariant the database will not permit to be violated.

`import-linter` matters more than it appears to. The architecture's value rests entirely on the dependency graph being true; a graph that is true only on the day it is drawn is documentation, not architecture.

The port in R-02 is the one piece of indirection the design genuinely needs. It is justified because the alternative is a cycle, and a cycle in this particular place would make the safety rules — the ones protecting a harassed player — the hardest part of the system to reason about.

## Trade-offs and consequences

- One Python process is throughput-bound by the interpreter's global lock. This later proved to be the reason NFR-01 is not met at 100 concurrent users: roughly 15–27 requests per second regardless of thread count. The remedy is several processes behind a balancer, which is a deployment decision rather than a change to this record.
- The seventeen import contracts must be updated whenever a legitimate new edge is added, which is deliberate friction: adding an edge should require a decision.
- A port is harder to follow when reading the code than a direct call, because the implementation is bound at startup rather than at the call site.
- Fixed areas with centroid distances are coarse. A player's distance can be wrong by the radius of their area. This is accepted as the price of storing no exact location.

## Consistency and verification

- `tools/check_module_graph.py` rebuilds the graph from the source and asserts it is acyclic and matches the permitted edges — currently 9 modules and 13 edges.
- `import-linter` holds 17 contracts; all are kept.
- A wiring test asserts that both `OutboxAppender` and `PendingInvitationCanceller` are registered at startup, so a missing registration fails a test rather than a request.
- A contract asserts specifically that `safety` imports nothing, which is what keeps R-02 honest.
