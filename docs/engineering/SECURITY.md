# Security

| STRIDE | Threat | Control |
|---|---|---|
| Spoofing | Password guessing | Tries counted before the check, on sign in, admin and password prompts. Optional two-step email code |
| Spoofing | Fake listings | Agent approval, papers check, risk signals in the queue |
| Tampering | Changing someone else's listing or visit | Ownership checks in every view, POST-only actions, CSRF |
| Tampering | Approving your own listing | `_refusal`, the bulk-approve filter, and the same rule for reports, featuring and edits |
| Tampering | A web page uploaded as a photo | `check_photo` looks at the name and the content |
| Repudiation | An agent denies a decision | `AgentAction` log, exported as CSV |
| Information disclosure | Ownership papers | Stored outside `MEDIA_ROOT`, served only to the owner and agents |
| Information disclosure | Phone numbers | An owner's number shows only to signed-in people, a renter's only to the owner after a visit is accepted |
| Information disclosure | The public demo agent | Reaches only the sample people's data |
| Denial of service | Upload and email abuse | Size and count limits, hourly limits on emails |
| Elevation of privilege | Becoming an agent | Role set only by code and the admin |

**Headers.** CSP, frame-ancestors none, Referrer-Policy and Permissions-Policy come from `pages/security.py`. HSTS and secure cookies are on when `DEBUG` is off.

**OWASP Top 10:2025.** A01 access control (ownership checks), A02 misconfiguration (settings refuse the dev key in production), A04 cryptographic failures (Django password hashing, hashed email codes), A05 injection (ORM, template auto-escaping), A07 authentication failures (lockout, two-step).

**Not covered.** The CSP still allows inline scripts because templates use inline handlers. Rate limits are per account, not per network. No penetration test has been done.
