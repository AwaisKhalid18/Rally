# PRD Amendment 1 — FR-16, FR-17, FR-18 (player collections and comparison)

- **Status:** Proposed. **NOT client-validated.** Resolves open item A-00 in `plan.md` §3.
- **Date:** 2026-11-29
- **Author:** Awais Khalid, recording the team's position
- **Relates to:** `docs/context/PRD.md` (Final Validated PRD), `architecture.md` §16 (Amendment 1), ADR-006, slices S13, S14, S15

## Why this document exists

The Final Validated PRD contains FR-01 to FR-15. Three further requirements — FR-16, FR-17 and FR-18 — arrived **after** the PRD had been validated with the client. They are real requirements from the team's own backlog, and they were implemented, but they have never been through validation.

Leaving that unrecorded would be the dishonest option. A reader comparing the running system against the PRD would find three capabilities with no requirement behind them, and would have no way to tell whether they were agreed, assumed or invented. This amendment states exactly which capabilities are in that position and on what authority they were built.

It does **not** claim the client approved them. It records that they were not asked.

## The three requirements

### FR-16 — Favorites

A player may mark other players as favorites and see them in one list, so that a partner found once can be found again without repeating a search.

- Add, list and remove; owner-only.
- A maximum of 50 favorites per player, enforced by the server.
- The list shows display name, playing level, general area and future availability. A favorite with no future availability is shown with "no availability" rather than hidden; an account that is no longer usable is shown as "no longer available" and can be removed.
- Blocked pairs are hidden from each other's favorites in both directions.
- Favoriting is silent: the favorited player is not told, and no notification or outbox record is produced.
- Only a reference is stored. No profile field, availability value, contact detail or coordinate is copied.

### FR-17 — Compare players

A player may compare up to three players side by side on playing level, general area, available times and approximate distance.

- The limit of three is enforced by the server, not by the page.
- A value that cannot be resolved is shown with its reason — never blank, zero, or a placeholder distance.
- A blocked player and a non-existent account are treated identically, so comparison cannot be used to discover that someone has blocked you.
- Nothing is stored. A comparison is a read.

### FR-18 — Saved searches

A player may save a set of search criteria under a name and run it again later.

- A saved search holds the time window, the area, and optionally a playing level and a maximum distance.
- For the date it holds **either** a fixed date **or** a day rule (`today`, `tomorrow`, or a weekday meaning its next occurrence).
- A maximum of 20 saved searches per player, enforced by the server.
- A saved search whose fixed date has passed is reported as "needs a new date" and is not run, rather than silently returning nothing.
- Owner-only. No coordinates and no copied profile data are stored.

## Privacy position

These three add no new exposure. They store references, not copies, so no contact detail, exact location or profile field is duplicated into a collection, and the existing privacy rules apply unchanged to everything they display. Blocking continues to take precedence: a blocked player is absent from favorites and indistinguishable from a non-existent account in comparison.

## What is not claimed

1. **The client has not seen these.** They were not part of the validated requirement set and no validation session covered them.
2. **No non-functional requirement is extended to cover them.** NFR-01's two-second target was measured for search, not for comparison or for a saved-search run.
3. **The caps of 50 and 20 are a team judgement**, not a client figure. They are configuration values and can change without an architecture change.

## How the implementation is marked

Every place a reader might mistake these for validated scope says otherwise:

- The repository `README.md` lists them as ahead of the Final Validated PRD.
- Module M8's `README.md` names the requirement identifiers and their status.
- The Final Project Report, §2.3, lists them with their origin and status.
- `plan.md` marks S13 to S15 as P2 under the scope-cut rule, which would have removed them had the P1 slices slipped.

## Recommended action

Put FR-16 to FR-18 to the client. One of three outcomes follows:

| Outcome | Action |
| --- | --- |
| Accepted | Fold them into the PRD proper; this amendment is superseded. |
| Accepted with changes | Amend here first, then change the implementation; the caps are the most likely thing to move. |
| Rejected | Remove S13 to S15. M8 is a leaf — nothing imports it and it imports nothing but published views — so removal touches no other module. |

The third column is the point. These were built as a leaf module deliberately, so that an unvalidated requirement could be removed without disturbing the validated system.

## A separate, larger gap

In-app messaging (module M9) and the fixed venue list are **also** outside the Final Validated PRD, and messaging is in a worse position than FR-16 to FR-18: the PRD lists in-app chat under explicitly excluded scope, so it is a contradiction rather than an addition. It was built on an explicit instruction after the slice backlog had closed.

That is **not** covered by this amendment. It needs its own decision — either the PRD's exclusion is amended, or the module is removed. Module M9's `README.md` records the conflict and names the documents that would have to change. The Final Project Report states it in §2.3 and §7.4.
