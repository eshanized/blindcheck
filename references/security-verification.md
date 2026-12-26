# Layer 3: Security & Trust Correctness

> **Critical Rule:** Every confirmed security finding must explain the **attacker capability**, **affected trust boundary**, **impact**, and **safe reproduction evidence**. Never run destructive exploits or test against external production systems without explicit authorization.

## 1. Threat Modeling First

Before scanning code, identify:

1. **Assets** (secrets, PII, integrity of state, compute/billing quota, host filesystem, execution privilege).
2. **Entry points & untrusted inputs** (HTTP/gRPC/WebSocket, CLI args, env vars, files, archives, DB rows read from untrusted writers, LLM tool outputs, external APIs, IPC).
3. **Trust boundaries** (anonymous ↔ authenticated, tenant A ↔ tenant B, user ↔ admin, sandbox ↔ host, prompt ↔ tool execution, build ↔ runtime).
4. **Attacker profiles** (unauthenticated network user, low-privilege tenant, malicious repo/document author, compromised dependency, local unprivileged user).

## 2. What to Examine

- **Authentication & sessions** (ASVS V6/V7/V9/V10): password hashing (Argon2/scrypt/bcrypt), MFA bypass, recovery flows, brute-force controls, cookie flags, session fixation/invalidation, JWT algorithm confusion (`none`, HS/RS swap), missing `iss`/`aud`/`exp`/`sub` checks, OAuth `state`/PKCE/redirect URI validation.
- **Authorization** (ASVS V8): missing function-level checks, BOLA/IDOR (object-level checks missing tenant/owner scoping), privilege escalation, mass assignment, fail-open defaults.
- **Encoding, sanitization & injection** (ASVS V1): SQL injection, command/OS injection (shell invocation with string interpolation), template/SSTI, LDAP/XPath, header/CRLF, HTML/DOM XSS, prompt injection crossing into tool execution.
- **File & path handling** (ASVS V5): path traversal (`../`, URL-encoded, backslash, symlink traversal, zip slip), unsafe temp files, unrestricted uploads, TOCTOU file checks.
- **Deserialization & parsing**: unsafe `pickle`/`yaml.load`/native deserialization, XML XXE, prototype pollution, catastrophic regex/JSON/YAML expansion (billion laughs).
- **Cryptography & randomness** (ASVS V11/V12): hardcoded keys, ECB/weak ciphers, static IV/nonce reuse, weak hashes (MD5/SHA-1 for passwords/signatures), non-CSPRNG for tokens/keys, timing side channels, disabled TLS certificate verification.
- **Network & browser security** (ASVS V3/V4/V12): SSRF (metadata IPs, DNS rebinding, redirect bypass), CSRF, overly permissive CORS (`*` with credentials), missing CSP/framing defenses, open redirects.
- **Secrets & information disclosure** (ASVS V13/V14/V16): hardcoded credentials, secrets in logs/errors/stack traces/URLs, overly verbose internal errors, debug modes enabled in production.
- **Supply chain & dependencies** (ASVS V15 / NIST IR 8397): known CVEs, unpinned/mutable dependencies, typosquatting risk, unsafe install/build scripts, excessive CI token permissions.
- **Sandbox & privilege boundaries**: container escape vectors, overly broad capabilities/sudo, arbitrary host bind mounts, unvalidated plugin loading.
- **AI / autonomous agent security**: indirect prompt injection in retrieved data/tool output, unvalidated tool arguments, excessive tool agency, missing human approval for destructive/irreversible actions, secret exfiltration via tool calls or markdown links.

## 3. OWASP ASVS 5.0 Applicability

Use OWASP ASVS 5.0 (`v5.0.0-<chapter>.<section>.<req>`, L1/L2/L3) selectively:

- Apply web/API/OAuth/WebRTC chapters (`V3`, `V4`, `V6`–`V10`, `V17`) only when those technologies exist.
- For non-web software (CLI, embedded, libraries, kernels), focus on relevant chapters (`V1` memory/injection safety, `V2` validation, `V5` files, `V11` crypto, `V13` config, `V14` data protection, `V15` secure coding/dependencies, `V16` logging/errors) plus domain-specific threat models.

## 4. Verification Techniques (NIST IR 8397 aligned)

- Threat modeling & attack-surface mapping.
- Static security analysis (Semgrep, CodeQL, compiler security flags, language linters).
- Dependency/SCA scanning (OSV-Scanner, Trivy, `cargo audit`, `pip-audit`, `govulncheck`, `npm audit` — read-only, with offline/authorization awareness).
- Secret scanning (Gitleaks, TruffleHog, or `scripts/redact.py` patterns).
- Negative/authorization boundary testing (cross-tenant, unauthenticated, downgraded role).
- Fuzzing of untrusted parsers/decoders (libFuzzer, Go fuzzing, AFL++, Atheris) with bounded time/corpus in temp dirs.
- Permission/sandbox/config review (Dockerfile, Kubernetes RBAC, Terraform IAM, systemd units, GitHub Actions permissions).

## 5. Safe Reproduction Rule

- Use synthetic dummy tokens/tenants/payloads in isolated local tests or temp dirs.
- Never hit external production endpoints or exploit third-party services.
- Never print real discovered secrets in the finding evidence — cite file/line and redacted fingerprint only.
