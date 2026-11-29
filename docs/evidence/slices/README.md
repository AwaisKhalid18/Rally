# Per-slice evidence

One record per slice, in the format plan.md §6 asks for. Each states the acceptance
criteria and whether they were met, the gates, the commits that delivered the slice, and
the reviewer's decision.

> **How this record was produced.** The gate decisions were taken during the slice; this file consolidates them into the format plan.md §6 asks for, and was written on 2026-11-29 from the commit history and the test results. It is a record, not a reconstruction of anything that did not happen: every commit hash, test name and figure below is checkable in the repository.

| Slice | Capability | Lead | Reviewer | Date | Decision |
| --- | --- | --- | --- | --- | --- |
| [S1](s01.md) | Register, sign in, sign out | Awais Khalid | Fazeel Mehdi | 2026-11-26 | Accepted |
| [S2](s02.md) | Verify email; worker and outbox | Ali Tahir | Awais Khalid | 2026-11-26 | Accepted |
| [S3](s03.md) | Profile | Fazeel Mehdi | Ali Tahir | 2026-11-26 | Accepted |
| [S4](s04.md) | Availability | Awais Khalid | Fazeel Mehdi | 2026-11-26 | Accepted |
| [S5](s05.md) | Search (core) | Awais Khalid | Ali Tahir | 2026-11-26 | Accepted |
| [S6](s06.md) | Search refinement | Awais Khalid | Fazeel Mehdi | 2026-11-27 | Accepted |
| [S7](s07.md) | Send invitation and invitations list | Fazeel Mehdi | Awais Khalid | 2026-11-27 | Accepted |
| [S8](s08.md) | Accept / decline → confirmed game | Fazeel Mehdi | Awais Khalid | 2026-11-27 | Accepted |
| [S9](s09.md) | Cancel invitation and expiry | Fazeel Mehdi | Ali Tahir | 2026-11-27 | Accepted |
| [S10](s10.md) | Notifications | Ali Tahir | Fazeel Mehdi | 2026-11-27 | Accepted |
| [S11](s11.md) | Confirmed games | Fazeel Mehdi | Ali Tahir | 2026-11-27 | Accepted |
| [S12](s12.md) | Block, unblock and report | Awais Khalid | Ali Tahir | 2026-11-27 | Accepted |
| [S13](s13.md) | Favorites | Ali Tahir | Awais Khalid | 2026-11-27 | Accepted |
| [S14](s14.md) | Compare up to three players | Ali Tahir | Fazeel Mehdi | 2026-11-27 | Accepted |
| [S15](s15.md) | Saved searches | Ali Tahir | Awais Khalid | 2026-11-28 | Accepted |
| [S16](s16.md) | Final validation and delivery | Ali Tahir | Awais Khalid | 2026-11-29 | Accepted |

## Reading these together

Three cross-slice facts are easier to see here than in any single record:

- **Four rule-2 boundary violations were caught by import-linter, not by a reviewer.** One of them has its own commit in S13.
- **Defect A-28 belongs to S8** but was found after the backlog closed, during repeated full runs. It is recorded against S8 rather than against the day it surfaced.
- **S5 created M6's table as an empty stub** so that search could exclude blocked pairs from the first day. That ordering decision is why S12 needed no change to search.
