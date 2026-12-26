# Language Adapter: JavaScript

- **Support status:** `explicitly_supported`
- **Identification:** `package.json`, `jsconfig.json`, `*.js`, `*.jsx`, `*.mjs`, `*.cjs`
- **Common failure modes:**
  - Loose equality (`==`), implicit coercion (`"0"`, `[]`, `null == undefined`), `typeof null === "object"`.
  - Prototype pollution, `eval`/`new Function`, dynamic property indexing (`obj[userKey]`) into inherited prototype properties.
  - Unsafe integer/float arithmetic (> 2^53 - 1, currency rounding).
  - Unhandled Promise rejections, `forEach(async ...)`, swallowed `catch {}`, event-loop blocking.
  - XSS, command injection (`child_process.exec`), path traversal, ReDoS, insecure randomness (`Math.random()`).
  - Supply-chain risk from lifecycle scripts (`postinstall`) and transitive npm dependencies.
- **Static & dynamic tools:** `eslint`, `node --check`, `node --test`, `fast-check`, `stryker`, `semgrep`, `osv-scanner`, local `npm audit`.
- **Recommended commands:**
  - `node --check <file>` (syntax only — never executes module code!)
  - `./node_modules/.bin/eslint .`
  - `node --test` (only after inspecting test files for safety)
- **Layer focus:** Same five-layer priorities as `adapters/languages/typescript.md`, with heightened attention to runtime type/input validation because no static type checker guarantees shapes.
- **Known limitations:** Dynamic dispatch, `Proxy`, and runtime mutation can hide control flow from static analysis.
