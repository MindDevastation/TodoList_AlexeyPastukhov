# Todo List — Django portfolio demo

An individual task manager with private accounts, editable tasks, optional deadlines, status toggles, user-owned tags, filtering and pagination. The local interface does not load external stylesheets. Original project by Alexey Pastukhov; this hardening branch is a portfolio candidate, not a deployed commercial product.

## Run locally

Python 3.12, SQLite, Django 5.2 LTS. Download the owner-approved source package or, once the branch has been published by the owner, clone its exact approved ref:

```sh
git clone https://github.com/MindDevastation/TodoList_AlexeyPastukhov.git
cd TodoList_AlexeyPastukhov
git switch dev/portfolio-todo-hardening
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
export DJANGO_DEBUG=1
export DJANGO_SECRET_KEY="$(python -c 'import secrets; print(secrets.token_urlsafe(48))')"
python manage.py migrate
python manage.py runserver 127.0.0.1:8000
```

For Windows PowerShell, activate with `.\.venv\Scripts\Activate.ps1`, and use:
```powershell
$env:DJANGO_DEBUG = "1"
$env:DJANGO_SECRET_KEY = (python -c "import secrets; print(secrets.token_urlsafe(48))")
```

Keep the secret private and persist a unique value securely for local development if sessions need to survive a restart. Visit http://127.0.0.1:8000/ and register a new account. Make a tag, create tasks, edit deadlines and toggle completion. Register a second account to check that its tasks and tags are independent.

The default new database is `todo-local.sqlite3`, not the legacy database. It is excluded from version control. Do not copy or publish any existing database. Earlier task rows have no identifiable owner; the ownership migration intentionally refuses to proceed when those rows or tags exist. A separate, approved and backed-up mapping is required to migrate legacy data. Reversing ownership migration with records is also blocked.

## Verification

In the development environment above:

```sh
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test
```

Tests use synthetic accounts and an isolated in-memory database. They cover authentication, task CRUD, status updates, tag uniqueness, ownership isolation, invalid cross-account relationships, CSRF, GET-mutation prevention, pagination and guarded legacy migration.

## Security and deployment boundaries

Public demonstrations should use synthetic accounts only and be separately approved. The repository previously tracked a development secret and database: if either was used for a service, treat the key as exposed and rotate it; branch removal does not erase Git history. Never place keys, database files or user data in Git. No existing database was read or used for this hardening run.

Production requires a private `DJANGO_SECRET_KEY`, explicit `DJANGO_ALLOWED_HOSTS`, DEBUG disabled, HTTPS and a production WSGI/ASGI server. Configure static delivery, reverse proxy, rate limits, backups, logging, data retention, account recovery and deployment security separately. Do not use Django's development server on the public internet. This demo does not implement email verification or password reset delivery. Do not treat ORM-level ownership checks as database-level isolation against privileged operators or direct SQL.

The source had no confirmed license file. No redistribution or commercialization rights are newly granted by this candidate. Third-party dependencies retain their own licenses. Obtain owner approval and rights review before public release or sale.

Django's supported release and deployment guides:
- https://www.djangoproject.com/download/
- https://docs.djangoproject.com/en/5.2/howto/deployment/checklist/
