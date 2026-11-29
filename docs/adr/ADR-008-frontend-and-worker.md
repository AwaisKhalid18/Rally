# ADR-008 — Frontend Delivery and the Background Worker

- **Status:** Accepted for implementation by Ali Tahir; adopted throughout the system. **Written up as a record on 2026-11-29.** As with ADR-007, these decisions were taken before the frontend work began and were carried in `AGENTS.md` §11 while the screens were built. This file consolidates them into the decision-record format. It amends none of ADR-001 to ADR-007: it adds a layer, and changes no module, table, view, port, dependency edge or binding rule.
- **Decision owner:** Ali Tahir, recording the team's decision; pending sign-off by Awais Khalid and Fazeel Mehdi
- **Drivers:** CON-01, ASR-03, ASR-05, ASR-13; FR-14; NFR-01, NFR-03
- **Source:** `AGENTS.md` v5 §11 (S-01 to S-08, FE-1 to FE-10)

## Context

Every requirement to this point described the system behind the request. Two things still had no decision: how a player's browser is served, and what process does the work that cannot happen inside a request — sending email and refreshing the status of expired invitations.

Both decisions were constrained before they were taken. CON-01 allows exactly one external service, which rules out a content delivery network, a web font service, an analytics script and a message broker. FR-14 and the privacy rules mean the page is the last place a private field could leak, so whatever renders it must not be able to reach a domain entity. ASR-13 requires that a player can judge a search result — availability, distance and level — without a further request.

## Alternatives considered

| Alternative | Advantage | Why not chosen |
| --- | --- | --- |
| A single-page application with a JSON API | A familiar structure; a clean client/server split | A second project, a second runtime and a build step. Every public view model would have to be re-expressed as an API contract, and the privacy rules would then have two places to hold rather than one. |
| Server-rendered templates with a CSS framework and a CDN | Faster to style | A CDN is a second external service, breaking CON-01, and it leaks the viewer's address to a third party on every page. |
| Celery with Redis for background work | The standard answer for asynchronous work in this stack | A broker and a datastore the system does not otherwise need. ADR-005's outbox already provides durability; a broker would add a second source of truth for what is pending. |
| A thread inside the web process | No second process to run | Work would stop whenever the web process restarted, and a free hosting tier stops the process when idle. |
| **Server-rendered Django templates with vendored HTMX; the worker as a management command polling the outbox** | No second runtime, no build step, no broker; one external service total | Partial updates are more limited than a client framework; the worker needs a scheduler, and a late worker makes a display stale. |

## Decision

**S-01 — Server-rendered Django templates.** No single-page application, no separate frontend project, no second deployable.

**S-02 — HTMX for partial updates** (search results, accept and decline, favorites). One vendored, version-pinned file committed to the repository. No other JavaScript framework; a little plain JavaScript is permitted for presentation only.

**S-03 — One hand-written stylesheet** with design tokens, mobile-first, system font stack. No CSS framework, no web fonts, no build step.

**S-04 — Templates are fed only public view models** produced by Platform's response shapers.

**S-05 — Session cookie plus Django CSRF**, with the cookie HttpOnly, Secure and SameSite=Lax. No token and no player data in any storage JavaScript can read.

**S-06 — No optimistic interface behaviour.** The page shows success only after the server confirms the commit.

**S-07 — Same-origin only.** Every script, style and font is served by the application.

**S-08 — The worker is a Django management command** that polls the outbox and runs the expiry sweep. No Celery, Redis or broker. It remains the only caller of the email provider.

The ten frontend rules FE-1 to FE-10 in `AGENTS.md` §11.2 follow from these and are numbered separately so that the fifteen binding rules stay stable. The most consequential is **FE-9**: state-changing requests are POST with a CSRF token, including those issued by HTMX, and nothing changes state on a GET.

## Rationale

S-04 is the decision that makes the privacy rules hold at the edge. Because a template can only be handed a public view model, a private field cannot reach a page by accident — somebody would have to add it to a view model deliberately, which is visible in review.

FE-9 is not ceremony. Email verification is the case that proves it: mail clients, link scanners and security products fetch URLs before any person clicks them. A design in which the emailed link verifies on GET would verify accounts nobody ever opened. The link therefore shows a confirmation page, and the POST from that page does the work.

S-08 is sound only because of ADR-005. Expiry is authoritative at commit time, so the worker's schedule cannot affect whether an expired invitation can be accepted. That property is what later allowed the worker to run on a ten-minute schedule in production without weakening any invariant.

## Trade-offs and consequences

- Every interaction costs a round trip or an HTMX fragment; there is no client-side state to make the interface feel instant. S-06 makes this explicit rather than hiding it behind an optimistic update that may later be contradicted.
- A hand-written stylesheet is more work than a framework and must be maintained by the team. It is also the reason the page carries no third-party request at all.
- Vendoring HTMX means updating it is a deliberate commit rather than a version range.
- The worker must actually be running, and nothing is emailed without it. In production it runs on a schedule, so a player can wait up to the interval for a verification message. This is stated to the user rather than concealed.
- Static assets are served without a session. They carry no player data and are not counted as routes under the three-public-routes rule.

## Consistency and verification

- Privacy: no contact data or exact location in any rendered page or fragment, checked for every screen, and repeated against the deployed system.
- Anonymous access: only the three public pages and the static assets answer without a session, checked by walking the URL configuration.
- CSRF: a state-changing request without a token is rejected; verified as HTTP 403 on the deployed system.
- `Cache-Control: no-store` on authenticated pages, checked across all twelve.
- Rendering: an absent field shows its reason rather than a blank, a zero or a placeholder distance.
- Cookie flags are asserted in production configuration. A defect here was found before release: two settings blocks both set the flags and the later silently overwrote the first, leaving the session cookie without `Secure`. It is fixed, and the framework's deployment check is now part of the release routine.
