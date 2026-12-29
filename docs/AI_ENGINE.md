# AI engine

`apps.ai_engine` is an empty application boundary for future provider and job orchestration code. Phase 1 does not generate, edit, upload, or send images to an AI service, and it includes no provider SDK or API key.

Before adding an integration, define allowed inputs, image retention and deletion, provider data handling, size and format limits, timeouts, retry policy, cost controls, and user-facing failure behavior. Load provider credentials from deployment environment or a dedicated secret manager; never commit them.
