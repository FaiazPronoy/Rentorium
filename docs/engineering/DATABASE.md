# Database

SQLite through the Django ORM.

```mermaid
erDiagram
  USER ||--|| USERPROFILE : has
  USERPROFILE ||--o{ ALLPROPERTY : owns
  ALLPROPERTY ||--o| RESIDENTIAL : "is a"
  ALLPROPERTY ||--o| COMMERCIAL : "is a"
  ALLPROPERTY ||--o| LAND : "is a"
  ALLPROPERTY ||--o{ PROPERTYIMAGE : has
  ALLPROPERTY ||--o{ BOOKING : receives
  USERPROFILE ||--o{ BOOKING : requests
  ALLPROPERTY ||--o{ PROPERTYREVIEW : has
  ALLPROPERTY ||--o{ CONVERSATION : about
  CONVERSATION ||--o{ MESSAGE : holds
  ALLPROPERTY ||--o{ PROPERTYREPORT : gets
  USERPROFILE ||--o{ AGENTACTION : decides
```

**Inheritance.** Multi-table inheritance: shared columns live in `AllProperty`, and type-specific columns live in their own tables. Each table is in third normal form for its own facts.

**Deliberate duplication.** `view_count` is kept for fast sorting; `PropertyView` holds the rows behind it. `Approval_by_Agent` is a legacy display field. `AgentAction` is the source of truth for decisions.

**Constraints the database enforces:**

- price not negative
- one favourite, one review and one open report per person per listing
- one accepted visit per slot
- one open request per person per slot
- one view per person, or per session, per day

**Transactions.** Agent decisions run in one transaction. Duplicate race conditions are caught by the unique constraints and handled with `IntegrityError`.

**Indexes** are on status with date, type with purpose, area with city, price, slug, and every foreign key used in lists.
