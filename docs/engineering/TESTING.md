# Testing

```bash
cd Rentorium
python manage.py test
python manage.py makemigrations --check --dry-run
cd ..
RT_BASE=http://127.0.0.1:8000 python -X utf8 tools/browser_checks.py
```

Run the tests serially. With `--parallel`, a failure cannot be passed back between processes on this Python version, and the run crashes instead of reporting it.

| Measured 24 November 2026 | On `main` | On `complete-v3` |
|---|---|---|
| `manage.py test` | 199 passed | 232 passed |
| `tools/browser_checks.py` | Not recorded | 18 passed |

Measured 23 December 2026, after the security review: 324 tests passed, `tools/browser_checks.py` 17 passed and 1 failed. The failure is the contrast of the review stars on the light testimonial page, 4.28 against 4.5.

| Level | Where | Covers |
|---|---|---|
| Model and view | `*/tests.py` | Search, roles, visits, messages, two-step sign in |
| Rules | `property/test_integrity.py` | Lifecycle, papers, suspension, roles, visits, reviews, view counter |
| Features | `property/test_risk.py` | Risk signals, data export |
| Security review | `*/test_*_safety.py` | Uploads, demo accounts, password tries, agent limits, exports |
| Headers | `pages/test_security.py` | CSP and policies |
| Browser | `tools/browser_checks.py` | Every role and theme, contrast, phone width, hidden content, main flows |

**Partitions for reviews:** no visit, future visit, past accepted visit, completed visit, hidden listing.

**Boundaries for risk signals:** fewer than 3 comparable listings, inside and outside half and double the median.

**Migration check:** `0005` was applied to a copy of the existing demo database with `DJANGO_DB_PATH`.

**Not measured:** line coverage.
