# Viva guide: Rentorium

## 60 second explanation

Rentorium is a property site for Bangladesh. Owners list homes, offices and land. An agent checks each listing and its ownership paper before it goes live. Renters search, see listings on a map, book a viewing, message the owner and review a place they visited. It is a server-rendered Django app with SQLite. Business rules such as the listing lifecycle and "who may review" live in the models, and the database itself enforces the important constraints.

## 5 minute demo

1. Open the home page and search Gulshan. Open a listing and point at the price, photos and "Book a viewing".
2. Sign in with the **Renter** key and book a slot. Try booking the same slot twice.
3. Sign in with the **Owner** key. Under **Visits**, accept the request. Under **My listings**, mark a listing rented.
4. Sign in with the **Agent** key. Open the queue, read the risk notes, then approve one listing and send one back with a reason.
5. Open **Platform stats** and the **Decision log**.
6. On your profile, press **Download my data**.

## Critical flow: approving a listing

1. `approve_property` in `agents/views.py` loads the listing.
2. `_refusal` refuses your own listing and any move not in `LISTING_TRANSITIONS`.
3. `_decide` runs in one transaction: it sets the status, records an `AgentAction` and notifies the owner.
4. `AllProperty.save` sets `approved_at`.
5. `PropertyQuerySet.live()` now includes the listing in search.

## Knowledge map

| Concept | Where | Show it by |
|---|---|---|
| Finite state machine | `LISTING_TRANSITIONS`, visit rules in `booking_action` | Approve a rented listing and see the refusal |
| Normalisation and inheritance | `AllProperty` and its subtype models | `DATABASE.md` |
| Integrity constraints | `UniqueConstraint` with conditions | Book the same slot twice |
| Transactions and races | `@transaction.atomic`, `IntegrityError` handling | `test_integrity.py` |
| Statistics | Median price per square foot in `property/risk.py` | Risk note in the queue |
| Separation of duties | `_refusal` | Agent approving their own listing |
| Web security | CSRF, CSP, private media | `SECURITY.md` |
| Software engineering | Tests, migrations, docs | `docs/engineering` |

## Questions and answers

1. **Why Django?** Forms, the ORM, authentication and the admin come built in, and the security defaults are good.
2. **Why server-rendered pages?** They are fast on slow phones and work without a JavaScript build.
3. **Why SQLite?** The free host supports it, and the load is small. Postgres would be next.
4. **What is a migration?** A versioned change to the schema, applied in order.
5. **Why a data migration in 0005?** To remove old duplicate view rows before the new constraint is added.
6. **What does `live()` mean?** Approved and not archived. It is defined once.
7. **How do you stop double booking?** A partial unique constraint on property, date and time for accepted visits.
8. **Why a partial constraint for requests?** So a cancelled request does not block asking again.
9. **Who can review?** Someone with a completed visit, or an accepted visit whose date has passed.
10. **Why not let anyone review?** Reviews from strangers would be worthless and easy to fake.
11. **What does "Papers checked" mean?** An agent read the paper. It is cleared if the paper changes.
12. **Why can an agent not approve their own listing?** Separation of duties, a basic control against fraud.
13. **What happens when an owner is suspended?** Their live listings are hidden and flagged, so lifting the suspension restores only those.
14. **Why is `is_agent` derived?** Two fields for one fact drift apart, as the demotion bug showed.
15. **How are papers kept private?** They are stored outside the public media folder and served through a view that checks permission.
16. **What is CSRF and how is it handled?** A forged form post from another site. Django's token is on every form.
17. **What does the CSP do here?** Limits scripts, styles and frames to known hosts and blocks framing.
18. **Why does the visits page not update rows any more?** A GET must not change data. The display is derived, and a command closes old visits.
19. **How is the view count kept honest?** One row per person or session per day, enforced by the database.
20. **What is `select_related`?** It joins related rows in one query, avoiding N+1 queries.
21. **Where are indexes?** On fields used to filter and sort. See `DATABASE.md`.
22. **How does two-step sign in work?** A 6 digit code is sent by email and stored only as a hash, with expiry and a try limit.
23. **How is a price outlier found?** Price per square foot compared with the median of similar live listings, with at least 3 to compare.
24. **Why the median, not the mean?** One extreme listing would pull the mean.
25. **Does the risk check reject listings?** No. It only tells the agent to look twice.
26. **How do you prevent duplicate reports?** One open report per person per listing, as a database constraint.
27. **How is the map built?** Leaflet with OpenStreetMap. Coordinates are spread around the area centre, so they are approximate.
28. **Why no radius search?** The coordinates are not real, so distances would be invented.
29. **Where is the EMI tool?** On the detail page of a sale listing. Read its code in `static/js/app.js` before the viva, and be ready to explain the formula it uses.
30. **What do the tests cover?** Search, roles, visits, reviews, papers, the lifecycle, headers and export.
31. **How is the UI tested?** `tools/browser_checks.py` visits every page as every role, in both themes, and checks contrast, phone width and hidden content.
32. **What did the browser check get wrong before?** It forced hidden content visible, so it never caught the scroll reveal bug.
33. **How would you scale it?** Postgres, image storage on a CDN, and caching for search.
34. **What is in the decision log?** Every approval, rejection, withdrawal, verification, feature, report outcome and suspension.
35. **How is personal data exported?** `export_my_data` returns only the signed-in person's rows, never passwords or codes.
36. **What about deleting an account?** Not built. Bookings and messages involve other people, so it needs a retention policy first.
37. **How do settings stay safe?** Secrets come from the environment, and production refuses the development key.
38. **Why trust the proxy header only behind a proxy?** Anywhere else, a client could fake HTTPS.
39. **What is the hardest bug you fixed?** Lifting a suspension republished listings the owner had hidden on purpose.
40. **What would you build next?** Real geocoding for radius search, and owner availability slots.

## Honest limits

- Listings and people are demo data, and map positions are approximate.
- The CSP allows inline scripts.
- Mail goes to the console unless SMTP is set.

## Contribution

From the README. Faiaz Abrar Zaman Pronoy led the project and built the data model, search, map, agent queue, permissions, tests and deploy. Sinthia Khandoker built bookings, the owner dashboard, reviews, saved properties and compare. Md. Jahirul Islam Zishan built messages, notifications and the home, about and contact pages.
