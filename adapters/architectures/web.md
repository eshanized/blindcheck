# Architecture Adapter: Web Applications

- **Support status:** `explicitly_supported`
- **Signals:** HTML/CSS/SPA frameworks (React, Vue, Svelte, Next.js, Angular), server-side templates, cookies, sessions, browsers.
- **Primary risk focus:**
  - **Security (OWASP ASVS 5.0 V3/V6/V7/V8):** XSS (DOM/reflected/stored), CSRF, clickjacking (`frame-ancestors`), CSP, cookie attributes (`HttpOnly`, `Secure`, `SameSite`), open redirects, client-bundle secret leaks, source-map exposure.
  - **Functional:** client vs. server validation drift, form resubmission/double-submit, accessibility/keyboard errors breaking critical workflows, browser back/cache state.
  - **Reliability:** stale client caches, optimistic-update rollback, network failure/offline recovery, timer/listener leaks.
  - **Architectural:** SSR/CSR hydration mismatch, auth gating enforced only in UI routes instead of backend APIs, CORS misconfiguration.
- **Verification techniques:** route-to-API authz matrix, negative input tests, static CSP/header checks, bundle secret scan, local E2E checks (never production).
