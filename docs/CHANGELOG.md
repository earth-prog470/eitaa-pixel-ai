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
