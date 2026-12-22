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

## Security review, December 2026

The code was read against the OWASP Top 10:2025. Each row has a test that failed before the fix.

| ID | Severity | Finding | Fix |
|---|---|---|---|
| S1 | High | A web page could be uploaded as a gallery photo, because only the browser's content type was checked. Photos are served from disk without our headers, so it would have run as part of the site | `check_photo` in `pages/uploads.py`: the name and the content must both be a photo |
| S2 | High | The demo agent's password is public, and that account reached real people's phones, emails, papers, exports and suspensions | `can_moderate`, `in_reach`, `not_on_demo` and `phone_for` limit it to the sample people |
| S3 | Medium | A visitor could change a demo account's password or email, or delete it | `not_on_demo` |
| S4 | Medium | The email could be changed without the password, and the email can reset the password | Password asked, old address told |
| S5 | Medium | Unlimited password guesses inside a session, and Django's admin sign in had no lock or two-step code | `confirm_password`, `admin_door` |
| S6 | Medium | Photos added after approval were never reviewed | The listing goes back to the queue |
| S7 | Medium | An agent could settle a report on, feature, or keep live an edit to their own listing, and changes to other people's listings were not logged | Own listings refused, new log actions |
| S8 | Medium | Text starting with `=` ran as a formula in the exported CSV | `_plain` in `agents/views.py` |
| S9 | Low | A demo profile showed other visitors' addresses | Hidden on demo accounts |
| S10 | Low | A hidden listing could be saved, and then read, by its number | Visibility checked |
| S11 | Low | The contact form and password reset could be used to send someone many emails | Hourly limits, copy only to your own address |
| S12 | Medium | Tries were counted after the check, so parallel guesses passed the limit, and the locked page still showed whether the password was right | `LoginAttempt.claim` counts first, the locked page checks nothing |
| S13 | Low | Anyone who typed a suspended person's email could read the reason | Shown only with the right password |

Also fixed: common passwords at sign up, replaced papers and profile pictures left on disk, and a paper preview that our own policy blocked.

Tests: `authentication/test_account_safety.py`, `agents/test_agent_safety.py`, `property/test_listing_safety.py`, `pages/tests.py`.

**Known and left:** a demo owner can still edit or delete the sample listings, messages sent to a demo account can be read by anyone who opens it, and the address in the sign in history comes from a header the visitor can influence.

## Found while working

- Four home page sections and most listing cards were invisible until scrolled. The browser check forced them visible, which hid the bug. Now nothing is hidden, and the check fails if anything is.
- The demo seed wrote duplicate view rows, which the new constraint refused. The seed now follows the same rule.
- The migration was run on a copy of the existing demo database: 11 live listings, none verified, so no badge appears until an agent checks the papers.

## Added in the second pass

- **Saved search alerts**: `python manage.py send_search_alerts [--email]` tells each person about new live listings that match a saved search, once per listing. Run it daily from the host's scheduler. Tests: `property/test_alerts.py`.

## Not built

Radius search: listing coordinates are spread around the area centre from a hash, not geocoded, so distances would be invented. Also not built: owner availability slots, reschedule, area price insights, a public API, WebP images, account deletion.
