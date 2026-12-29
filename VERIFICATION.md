# Hardening verification

Base develop: ffcc3a99749a284320e8afbf4370dffbaea381fd. Work is local on dev/portfolio-todo-hardening. Remote branch creation via GitHub integration returned 403; main/develop were not altered.

- Actual startup check on original Django 4.2.6: exit 1, missing crispy_forms.
- Updated Django 5.2.20 with minimal pinned platform-independent dependencies (virtual environment only). Pip dependency check passed.
- Actual fresh migrations on synthetic SQLite: success. Old task/tag ownership is unknown, therefore forward and reverse migrations fail closed if rows exist.
- 52 automated Django tests passed, including 37 adapted existing tests and 15 new regressions; the suite exercises login/register, CRUD, filtered pagination, CSRF, foreign record IDs, forged tag IDs, atomic status updates and legacy safety. Only synthetic accounts/database used.
- Actual HTTP runserver smoke with a fresh synthetic DB and loopback HTTP/cookie/CSRF flow: 26/26 assertions passed. Local stylesheet served; foreign object 404; forged tag rejected; no CDN link in dashboard.
- Browser rendering not verified: installed Chromium wrapper references a missing executable; Playwright cached browser is absent. No additional browser was downloaded.
- Deployment check: only warnings W005/W021 (HSTS subdomain/preload). Enable only after reviewing the target domain and all subdomains. No hosted deployment tested. No production-readiness claim.
- Original repository tracked db.sqlite3 and a development key. Neither original database nor original key is included in this source package. Original database was not queried, opened, removed from disk, or migrated. Its index entry was removed in this branch only. Git history is NOT purged; key rotation/history remediation requires separate owner review.
- No project redistribution license is confirmed. No license was added. Owner review required before publication or commercial use.
