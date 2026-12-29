# Deployment

Phase 1 is suitable for local development. Do not deploy Django's development server or use SQLite as a substitute for a production data and backup plan.

1. Install a supported Python runtime and install exactly the dependencies in `requirements.txt`.
2. Provide `DJANGO_SECRET_KEY`, `DJANGO_DEBUG=False`, and a comma-separated `DJANGO_ALLOWED_HOSTS` through the deployment platform's secret/configuration facility.
3. Configure a persistent database. For PostgreSQL, set `DJANGO_DB_ENGINE=django.db.backends.postgresql` and the `DJANGO_DB_*` connection variables, and install a compatible driver.
4. Configure HTTPS, secure cookies, static asset collection/serving, and production media storage for the chosen platform.
5. Run `python manage.py check --deploy` with production settings and `python manage.py migrate` as part of a controlled release process.

The repository does not select a hosting provider or include a production server, static-file middleware, or database driver. Those choices depend on the target environment.
