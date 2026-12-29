# Security

- `DJANGO_SECRET_KEY` is required at startup and must come from the environment or an untracked `.env` file. Use a unique, high-entropy value outside development.
- `DJANGO_DEBUG` defaults to false. Set `DJANGO_ALLOWED_HOSTS` explicitly for each deployment; it is a comma-separated list.
- `.gitignore` excludes environment files except `.env.example`, local databases, virtual environments, static build output, and uploaded/generated media. Keep `.env.example` limited to placeholders.
- CSRF, session, authentication, and clickjacking middleware remain enabled.
- The development server may serve local media only when `DEBUG` is enabled. Do not use it to serve uploads in production; validate uploads and use an appropriately configured production media service.
- The health endpoint returns only a generic status and does not disclose settings or credentials.
- Eitaa identity verification and real AI provider network calls are not implemented. The AI engine defaults to a non-generative demo provider. Do not trust client-provided identity or expose provider credentials when adding those features.
- AI provider credentials are read from environment variables only. Keep `.env` private, use only placeholders in `.env.example`, and do not configure a real provider before product/security approval.
- Image inputs are size-limited and decoded with Pillow to validate actual JPEG/PNG/WebP content and dimensions; client-provided filenames and MIME types are not trusted.

For production, configure HTTPS, secure cookies, a strict host allowlist, logging, backups, and Django's deployment checks for the exact hosting environment.
