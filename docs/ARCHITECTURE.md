# Architecture

The project uses Django's server-rendered templates. `config/` owns project settings and root URL routing. `apps/` is the importable Python package containing the six independently registered Django apps. The `studio` app serves the landing page; `config.urls` exposes the health endpoint and the initial studio placeholder.

Shared templates live in the root `templates/` directory. Shared CSS, JavaScript, and image assets live in `static/`. During development, local user media is rooted at `media/`; it is not source code and is excluded from Git.

The app packages are boundaries for product capabilities. The AI engine now has a provider-independent service layer and text-to-image/image-to-image contracts; its only registered implementation is a clearly labeled, non-generative demo provider. No real AI service, Eitaa protocol assumption, persistent project data, or credit accounting is enabled.

SQLite is the default local database. `DJANGO_DB_ENGINE` and the `DJANGO_DB_*` variables make a database backend configurable without changing application code. Choose and install an appropriate database driver before selecting a non-SQLite backend.
