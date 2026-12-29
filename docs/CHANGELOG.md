# Changelog

## Phase 1

- Added the `apps` package and registered six Django application configs.
- Configured required environment-based secret handling, debug and hosts, Persian locale, Tehran timezone, templates, static assets, local media, and a SQLite-first database.
- Added a Persian RTL mobile-first dashboard, studio placeholder, responsive navigation, and custom not-found page.
- Added a generic JSON health endpoint and homepage/health tests.
- Documented architecture, requirements, data configuration, security, deployment, testing, Eitaa integration boundaries, and the AI-engine boundary.
- No image generation, Eitaa authentication, account workflows, project persistence, or credits behavior was added.

## AI Engine foundation

- Added independent text-to-image and image-to-image provider contracts, a provider registry, and a Django-independent service layer.
- Added strict prompt, dimensions, strength, and uploaded-image validation plus timeout/error and in-memory processing-status handling.
- Added a clearly labeled, non-generative Demo Provider as the only registered provider. No paid service, real API integration, UI, or API key was activated.
- Added unit coverage for validation, provider selection, demo semantics, credentials, and timeout handling.

## AvalAI image generation

- Added a central, configurable catalog for the five requested AvalAI image models, with model-validated image/edit operations and documented size/quality options.
- Added the OpenAI SDK adapter for AvalAI's `/v1/images/generations` and `/v1/images/edits` APIs, including timeout/error mapping, bounded image decoding, and a strict output-host allowlist.
- Added authenticated, CSRF-protected, cost-confirmed generation routes, a minimal Persian model selector, a per-user request throttle, and user-owned generation history.
- Added private media output storage and an authenticated owner-checked image response; removed direct development media serving.
- Added mocked API, provider error, catalog, form, CSRF, rate-limit, persistence, and ownership tests. Tests make no real AvalAI requests.
- Availability of models and URL hosts remains dependent on the user's AvalAI account and provider responses. No paid request has been sent by this implementation.
