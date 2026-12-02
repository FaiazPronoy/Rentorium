# Architecture

```mermaid
flowchart LR
  B[Browser] -->|HTML forms, session cookie, CSRF token| D[Django views]
  D --> M[Models and querysets]
  M --> S[(SQLite)]
  D --> F[Private media for ownership papers]
  D --> T[Templates and app.js]
  C[close_past_visits command] --> M
```

**Apps.** `property` covers listings, search, visits, reviews and messages. `authentication` covers people, roles and two-step sign in. `agents` covers decisions, reports and stats. `pages` covers static pages and security headers.

**Rules in the model layer.** "Live", the lifecycle and "has visited" are in `property/models.py`, so every view uses the same definition.

## Listing lifecycle

```mermaid
stateDiagram-v2
  [*] --> draft
  draft --> pending: owner submits
  pending --> approved: another agent approves
  pending --> rejected: agent sends back
  approved --> pending: approval withdrawn
  approved --> rented: owner marks taken
  approved --> rejected: report upheld
  rejected --> pending: owner edits
  rented --> pending: owner relists
```

## Visit lifecycle

```mermaid
stateDiagram-v2
  [*] --> pending
  pending --> accepted: owner, date not passed
  pending --> declined: owner, or the date passes
  pending --> cancelled: renter
  accepted --> cancelled: renter
  accepted --> completed: owner, or the date passes
```
