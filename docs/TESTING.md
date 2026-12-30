# Testing

Run the Django system checks and test suite from the project root:

```powershell
python manage.py check
python manage.py test
python manage.py makemigrations --check
```

Tests cover the Persian homepage and health endpoint, catalog validation, image validation, the explicitly non-generative Demo provider, mocked AvalAI SDK calls and failures, private output persistence, Django password/admin login, Eitaa signature and expiry validation, account uniqueness, replay prevention, CSRF, secure sessions, profile access, logout, rate limiting, and ownership enforcement. Eitaa and AvalAI tests use synthetic credentials and must never contact either service.

When a schema migration is added, apply it locally with `python manage.py migrate`; this applies account identity and generation-history schema changes. Use a disposable/test database when validating deployment migrations.
