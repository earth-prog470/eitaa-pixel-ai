# Database

The development default is SQLite at `db.sqlite3` in the project root. Django's built-in auth, sessions, and admin migrations are available. No PixelAI domain models or migrations are introduced in Phase 1.

Set `DJANGO_DB_ENGINE` to a Django backend import path to select another backend. For PostgreSQL, also set `DJANGO_DB_NAME`, `DJANGO_DB_USER`, `DJANGO_DB_PASSWORD`, `DJANGO_DB_HOST`, and `DJANGO_DB_PORT`, and install a compatible PostgreSQL driver in the deployment environment. Do not place database credentials in source control.

Run `python manage.py migrate` to initialize the selected database. Back up persistent database files before operational changes; never treat a local SQLite file as a production backup strategy.
