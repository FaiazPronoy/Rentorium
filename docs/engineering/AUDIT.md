# Audit

Checked against the code on 24 November 2026, on branch `complete-v3`.

| ID | Finding | Result | Fix | Test |
|---|---|---|---|---|
| R1 | "Papers checked" shown without any agent check | Confirmed | `papers_verified_at` and `papers_verified_by`, cleared when the paper changes | `test_integrity.PapersCheckedTests` |
| R2 | Any status could be approved, and agents could approve their own listing | Confirmed | `LISTING_TRANSITIONS`, `_refusal` in `agents/views.py` | `test_integrity.WorkflowTests` |
| R3 | Lifting a suspension republished listings the owner had hidden | Confirmed | `hidden_by_suspension` | `test_integrity.SuspensionTests` |
| R4 | An agent could not be demoted | Confirmed | `is_agent` derived from `role` | `test_integrity.RoleTests` |
| R5 | A cancelled slot could never be requested again | Confirmed | Constraint limited to open requests | `test_integrity.BookingTests` |
| R6 | Reviews without a visit, and on hidden listings | Confirmed | `Booking.has_visited`, live check | `test_integrity.ReviewRuleTests` |
| R7 | "Owner told" with no notification, decisions not atomic | Confirmed | Notification on withdrawal, `@transaction.atomic` | `test_integrity.WorkflowTests` |
| R8 | Visits page wrote to the database on GET | Confirmed | `status_label`, `close_past_visits` command | `test_integrity.BookingTests` |
| R9 | View counter could double count | Confirmed | Partial unique constraints, duplicates removed in migration | `test_integrity.ViewCounterTests` |
| R10 | Proxy header always trusted, deprecated settings, no CSP | Confirmed | `DJANGO_BEHIND_PROXY`, `condition=`, `pages/security.py` | `pages/test_security.py` |
| R11 | Docs named the wrong fonts, tests and accounts | Confirmed | README and `HOW-TO-RUN.md` updated | Read by hand |

## Found while working

- Four home page sections and most listing cards were invisible until scrolled. The browser check forced them visible, which hid the bug. Now nothing is hidden, and the check fails if anything is.
- The demo seed wrote duplicate view rows, which the new constraint refused. The seed now follows the same rule.
- The migration was run on a copy of the existing demo database: 11 live listings, none verified, so no badge appears until an agent checks the papers.

## Added in the second pass

- **Saved search alerts**: `python manage.py send_search_alerts [--email]` tells each person about new live listings that match a saved search, once per listing. Run it daily from the host's scheduler. Tests: `property/test_alerts.py`.

## Not built

Radius search: listing coordinates are spread around the area centre from a hash, not geocoded, so distances would be invented. Also not built: owner availability slots, reschedule, area price insights, a public API, WebP images, account deletion.
