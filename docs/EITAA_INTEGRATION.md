# Eitaa integration boundary

Phase 1 creates the `apps.eitaa` application as a future integration boundary only. It does not import an Eitaa SDK, read WebView globals, trust client-supplied identity, or implement an authentication flow.

Before integration, confirm the official and current Eitaa documentation for supported WebView APIs, identity verification, request signing, and deployment origins. Design server-side verification from that documentation; never accept an unverified user ID or authorization claim supplied by browser JavaScript. Keep secrets server-side and test the flow independently of local development.

The current dashboard works as a normal browser page and does not depend on undocumented host-app behavior.
