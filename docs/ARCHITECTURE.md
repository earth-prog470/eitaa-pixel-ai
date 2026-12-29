# Architecture

The project uses Django's server-rendered templates. `config/` owns project settings and root URL routing. `apps/` is the importable Python package containing the six independently registered Django apps. The `studio` app serves the landing page; `config.urls` exposes the health endpoint and the initial studio placeholder.

Shared templates live in the root `templates/` directory. Shared CSS, JavaScript, and image assets live in `static/`. During development, local user media is rooted at `media/`; it is not source code and is excluded from Git.

The app packages are boundaries for future work, not a claim that those future capabilities exist. Keep Eitaa protocol assumptions, AI provider integrations, persistent project data, and credit accounting out of the Phase 1 UI and configuration until their requirements are established.

SQLite is the default local database. `DJANGO_DB_ENGINE` and the `DJANGO_DB_*` variables make a database backend configurable without changing application code. Choose and install an appropriate database driver before selecting a non-SQLite backend.
