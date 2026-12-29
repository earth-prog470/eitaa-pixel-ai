# Requirements

## Phase 1 scope

- Django 5.2.20 and Python 3.10 or newer.
- Django Templates, semantic HTML, CSS, and vanilla JavaScript; no client-side framework.
- A Persian, right-to-left, mobile-first dashboard and an initial studio placeholder.
- Six registered Django app packages under `apps/`.
- Environment-based secret, debug, and host configuration; SQLite by default.
- A JSON health endpoint and focused homepage/health tests.

Image generation, image editing, user accounts, billing, and Eitaa authentication are intentionally not implemented in Phase 1.

## Runtime dependencies

See `requirements.txt`: Django and python-dotenv. SQLite is provided by Python; no PostgreSQL driver or AI SDK is needed for this phase.
