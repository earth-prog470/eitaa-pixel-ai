# Testing

Run the Django system checks and focused tests from the project root:

```powershell
python manage.py check
python manage.py test apps.studio
python manage.py test apps.ai_engine
```

The `apps.studio` tests assert the Persian homepage and its studio link, plus the health endpoint's JSON response and content type. The `apps.ai_engine` unit tests cover input and image validation, demo-only behavior, provider selection, environment-based API keys, and timeout/status handling. When database migrations are changed, also run `python manage.py migrate` and `python manage.py makemigrations --check`.
