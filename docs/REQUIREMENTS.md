# Requirements

## Current scope

- Django 5.2.20 and Python 3.10 or newer.
- Django Templates, semantic HTML, CSS, and vanilla JavaScript; no client-side framework.
- A Persian, right-to-left, mobile-first dashboard and an initial studio placeholder.
- Six registered Django app packages under `apps/`.
- Environment-based secret, debug, host, and AI provider selection; SQLite by default.
- Provider-independent image-generation contracts, bounded image validation, timeout/status handling, and a non-generative demo provider.
- A JSON health endpoint and focused homepage/health tests.

Real image generation/editing, user accounts, billing, and Eitaa authentication are not enabled in this phase. The AI engine demo never produces an image or calls a service.

## Runtime dependencies

See `requirements.txt`: Django, Pillow for safe image validation, and python-dotenv. SQLite is provided by Python; no PostgreSQL driver, network client, or AI SDK is needed for this phase.
