# Security

- `DJANGO_SECRET_KEY` is required at startup and must come from the environment or an untracked `.env` file. Use a unique, high-entropy value outside development.
- `DJANGO_DEBUG` defaults to false. Set `DJANGO_ALLOWED_HOSTS` explicitly for each deployment; it is a comma-separated list.
- `.gitignore` excludes environment files except `.env.example`, local databases, virtual environments, static build output, and uploaded/generated media. Keep `.env.example` limited to placeholders.
- CSRF, session, authentication, and clickjacking middleware remain enabled.
- Generated images are stored under `MEDIA_ROOT` but are not exposed through a public media URL, including in development. They are served only through an authenticated endpoint that filters by the owning user. Do not re-enable direct public media serving for generated user content.
- The health endpoint returns only a generic status and does not disclose settings or credentials.
- Eitaa login accepts only signed `initData` verified server-side using the official HMAC-SHA256 procedure; `initDataUnsafe` and browser-supplied identity fields are never trusted. The app token stays server-side, authentication data has a short `auth_date` lifetime, and a cache-backed replay key prevents reuse. Configure a shared atomic cache in multi-process production. See [Eitaa integration](EITAA_INTEGRATION.md).
- Eitaa IDs are unique nullable values on user profiles. Existing local accounts are not linked by matching names. New Eitaa-only accounts have unusable passwords; Django's regular login and admin login remain available.
- Session cookies are HttpOnly, SameSite=Lax, Secure outside DEBUG, and limited to seven days. Logout is POST-only and CSRF-protected; profile access requires authentication.
- AI provider credentials are read from environment variables only. Keep `.env` private, use only placeholders in `.env.example`, and do not configure a real provider before product/security approval.
- Image inputs are size-limited and decoded with Pillow to validate actual JPEG/PNG/WebP content and dimensions; client-provided filenames and MIME types are not trusted. Provider outputs receive similar format, pixel and byte-size checks.
- AvalAI requests are sent only from the backend. The API key comes from `AVALAI_API_KEY` and must never be included in browser assets, logs, responses, or commits. The UI requires per-request cost confirmation; model access and provider billing remain account-dependent.
- Requests require CSRF protection and are throttled to one per user per 60 seconds. The default local-memory cache is process-local; production deployments with multiple workers must configure a shared cache backend.
- Provider-returned image URLs are fetched only over HTTPS from exact hosts in `AVALAI_IMAGE_ALLOWED_HOSTS`, with redirects and environment proxy use disabled and a strict output-size cap. Do not add an output host until verified against provider documentation and deployment requirements.
- Generation history contains prompts and output references. Keep database backups and media storage private, and avoid placing personal or secret information in prompts.

For production, configure HTTPS, secure cookies, a strict host allowlist, logging, backups, and Django's deployment checks for the exact hosting environment.
