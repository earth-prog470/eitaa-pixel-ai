# Testing

Run the Django system checks and test suite from the project root:

```powershell
python manage.py check
python manage.py test
python manage.py makemigrations --check
```

Tests cover the Persian homepage and health endpoint, catalog validation, image validation, the explicitly non-generative Demo provider, mocked AvalAI SDK calls and failures, private output persistence, authentication, CSRF, rate limiting, and ownership enforcement. AvalAI SDK tests use an in-process HTTP mock and must never require a real key or call the paid service.

When a schema migration is added, apply it locally with `python manage.py migrate`; this adds the generation-history tables. Use a disposable/test database when validating deployment migrations.
