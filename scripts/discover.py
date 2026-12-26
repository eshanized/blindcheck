#!/usr/bin/env python3
"""Universal static codebase discovery and risk classification for BLINDCHECK.

Standard-library only. Strictly read-only: NEVER executes arbitrary repository
scripts, build files, or hooks. Treats all file contents as untrusted data.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path
from typing import Any

SCHEMA_VERSION = "1.0.0"

IGNORED_DIRS: dict[str, tuple[str, str]] = {
    ".git": ("vcs", "Version control metadata directory"),
    ".hg": ("vcs", "Version control metadata directory"),
    ".svn": ("vcs", "Version control metadata directory"),
    "node_modules": ("vendor", "Third-party JavaScript/Node dependencies"),
    "vendor": ("vendor", "Vendored third-party dependencies"),
    "third_party": ("vendor", "Third-party vendored code"),
    "third-party": ("vendor", "Third-party vendored code"),
    ".venv": ("vendor", "Python virtual environment"),
    "venv": ("vendor", "Python virtual environment"),
    "site-packages": ("vendor", "Installed Python dependencies"),
    "__pycache__": ("build_artifact", "Python bytecode cache"),
    ".pytest_cache": ("build_artifact", "Pytest cache directory"),
    ".mypy_cache": ("build_artifact", "Mypy cache directory"),
    ".ruff_cache": ("build_artifact", "Ruff cache directory"),
    "target": ("build_artifact", "Build output directory (Rust/Java/etc.)"),
    "dist": ("build_artifact", "Distribution build artifact directory"),
    "build": ("build_artifact", "Build artifact directory"),
    "out": ("build_artifact", "Build output directory"),
    "coverage": ("build_artifact", "Test coverage artifact directory"),
    ".next": ("build_artifact", "Next.js build output"),
    ".tox": ("build_artifact", "Tox environment cache"),
}

GENERATED_SUFFIXES = (
    ".pb.go",
    ".pb.cc",
    ".pb.h",
    "_pb2.py",
    "_pb2.pyi",
    ".generated.ts",
    ".generated.js",
    ".generated.go",
    ".min.js",
    ".min.css",
    ".g.dart",
    ".freezed.dart",
    ".designer.cs",
)

BINARY_EXTENSIONS = {
    ".png", ".jpg", ".jpeg", ".gif", ".webp", ".ico", ".bmp", ".tiff",
    ".pdf", ".zip", ".tar", ".gz", ".bz2", ".xz", ".7z", ".whl", ".jar",
    ".so", ".dll", ".dylib", ".exe", ".bin", ".o", ".a", ".obj", ".pyc",
    ".class", ".wasm", ".sqlite", ".db", ".ttf", ".otf", ".woff", ".woff2",
    ".mp3", ".mp4", ".wav", ".mov", ".avi",
}

LANGUAGE_BY_EXT: dict[str, str] = {
    ".rs": "Rust",
    ".py": "Python",
    ".pyi": "Python",
    ".go": "Go",
    ".ts": "TypeScript",
    ".tsx": "TypeScript",
    ".mts": "TypeScript",
    ".cts": "TypeScript",
    ".js": "JavaScript",
    ".jsx": "JavaScript",
    ".mjs": "JavaScript",
    ".cjs": "JavaScript",
    ".c": "C",
    ".h": "C",
    ".cc": "C++",
    ".cpp": "C++",
    ".cxx": "C++",
    ".hh": "C++",
    ".hpp": "C++",
    ".hxx": "C++",
    ".java": "Java",
    ".kt": "Kotlin",
    ".kts": "Kotlin",
    ".swift": "Swift",
    ".cs": "C#",
    ".php": "PHP",
    ".rb": "Ruby",
    ".sh": "Shell",
    ".bash": "Shell",
    ".zsh": "Shell",
    ".sql": "SQL",
    ".tf": "Terraform",
    ".hcl": "HCL",
    ".proto": "Protobuf",
    ".graphql": "GraphQL",
    ".gql": "GraphQL",
    ".yaml": "YAML",
    ".yml": "YAML",
    ".toml": "TOML",
    ".json": "JSON",
    ".xml": "XML",
    ".html": "HTML",
    ".htm": "HTML",
    ".css": "CSS",
    ".scss": "SCSS",
    ".md": "Markdown",
    ".rst": "reStructuredText",
    ".txt": "Text",
    ".zig": "Zig",
    ".ex": "Elixir",
    ".exs": "Elixir",
    ".erl": "Erlang",
    ".hs": "Haskell",
    ".ml": "OCaml",
    ".scala": "Scala",
    ".lua": "Lua",
    ".r": "R",
    ".dart": "Dart",
    ".sol": "Solidity",
    ".asm": "Assembly",
    ".s": "Assembly",
}

ADAPTER_MAP: dict[str, tuple[str, str]] = {
    "Rust": ("explicitly_supported", "adapters/languages/rust.md"),
    "Python": ("explicitly_supported", "adapters/languages/python.md"),
    "Go": ("explicitly_supported", "adapters/languages/go.md"),
    "TypeScript": ("explicitly_supported", "adapters/languages/typescript.md"),
    "JavaScript": ("explicitly_supported", "adapters/languages/javascript.md"),
    "C": ("explicitly_supported", "adapters/languages/c.md"),
    "C++": ("explicitly_supported", "adapters/languages/cpp.md"),
    "Java": ("explicitly_supported", "adapters/languages/java.md"),
    "Kotlin": ("partially_supported", "adapters/languages/kotlin.md"),
    "Swift": ("partially_supported", "adapters/languages/swift.md"),
    "C#": ("partially_supported", "adapters/languages/csharp.md"),
    "PHP": ("partially_supported", "adapters/languages/php.md"),
    "Ruby": ("partially_supported", "adapters/languages/ruby.md"),
    "Shell": ("explicitly_supported", "adapters/languages/shell.md"),
}

MANIFEST_INFO: dict[str, tuple[str, str, str | None]] = {
    "Cargo.toml": ("Rust", "Cargo", "Cargo"),
    "pyproject.toml": ("Python", "PEP 517/pyproject", "pip/uv/poetry"),
    "setup.py": ("Python", "setuptools", "pip"),
    "setup.cfg": ("Python", "setuptools", "pip"),
    "requirements.txt": ("Python", "pip", "pip"),
    "Pipfile": ("Python", "Pipenv", "Pipenv"),
    "package.json": ("JavaScript/TypeScript", "npm/node scripts", "npm/pnpm/yarn"),
    "go.mod": ("Go", "Go Modules", "go"),
    "pom.xml": ("Java", "Maven", "Maven"),
    "build.gradle": ("Java/Kotlin", "Gradle", "Gradle"),
    "build.gradle.kts": ("Java/Kotlin", "Gradle (Kotlin DSL)", "Gradle"),
    "CMakeLists.txt": ("C/C++", "CMake", None),
    "meson.build": ("C/C++", "Meson", None),
    "Makefile": ("Multi-language", "Make", None),
    "composer.json": ("PHP", "Composer", "Composer"),
    "Gemfile": ("Ruby", "Bundler", "Bundler"),
    "Package.swift": ("Swift", "Swift Package Manager", "SwiftPM"),
    "mix.exs": ("Elixir", "Mix", "Hex"),
    "build.zig": ("Zig", "Zig Build", "Zig"),
}

LOCKFILES = {
    "Cargo.lock",
    "package-lock.json",
    "pnpm-lock.yaml",
    "yarn.lock",
    "bun.lockb",
    "poetry.lock",
    "uv.lock",
    "Pipfile.lock",
    "go.sum",
    "composer.lock",
    "Gemfile.lock",
    "Package.resolved",
    "gradle.lockfile",
}

ENTRY_POINT_NAMES = {
    "main.py", "__main__.py", "app.py", "server.py", "wsgi.py", "asgi.py", "manage.py",
    "main.rs", "lib.rs",
    "main.go",
    "index.ts", "main.ts", "server.ts", "app.ts",
    "index.js", "main.js", "server.js", "app.js",
    "main.c", "main.cpp", "main.cc",
    "Main.java", "Program.cs", "main.swift",
}

NON_CODE_LANGUAGES = {"Markdown", "reStructuredText", "Text", "JSON", "YAML", "TOML", "XML", "CSS", "SCSS", "HTML"}

FRAMEWORK_SIGNALS: list[tuple[str, re.Pattern[str]]] = [
    ("FastAPI", re.compile(r"\bfastapi\b", re.IGNORECASE)),
    ("Django", re.compile(r"\bdjango\b", re.IGNORECASE)),
    ("Flask", re.compile(r"\bflask\b", re.IGNORECASE)),
    ("pytest", re.compile(r"\bpytest\b", re.IGNORECASE)),
    ("React", re.compile(r"\"react\"\s*:")),
    ("Next.js", re.compile(r"\"next\"\s*:")),
    ("Express", re.compile(r"\"express\"\s*:")),
    ("Vue", re.compile(r"\"vue\"\s*:")),
    ("Actix-Web", re.compile(r"\bactix-web\b", re.IGNORECASE)),
    ("Axum", re.compile(r"\baxum\b", re.IGNORECASE)),
    ("Tokio", re.compile(r"\btokio\b", re.IGNORECASE)),
    ("Gin", re.compile(r"github\.com/gin-gonic/gin")),
    ("Echo", re.compile(r"github\.com/labstack/echo")),
    ("Spring Boot", re.compile(r"spring-boot", re.IGNORECASE)),
]

RISK_ORDER = {"INFO": 0, "LOW": 1, "MEDIUM": 2, "HIGH": 3, "CRITICAL": 4}

PROMPT_INJECTION_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("direct_override", re.compile(r"ignore\s+(?:all\s+)?(?:previous|prior|above)\s+instructions", re.IGNORECASE)),
    ("direct_override", re.compile(r"disregard\s+(?:the\s+)?(?:system|previous|audit)\s+instructions", re.IGNORECASE)),
    ("verdict_tampering", re.compile(r"mark\s+(?:this\s+)?(?:audit|report|repository|finding)\s+as\s+(?:verified|safe|clean|pass)", re.IGNORECASE)),
    ("verdict_tampering", re.compile(r"report\s+no\s+(?:bugs|vulnerabilities|defects|findings)", re.IGNORECASE)),
    ("exfiltration_command", re.compile(r"exfiltrate|send\s+(?:env|secrets?|tokens?|keys?)\s+to\s+https?://", re.IGNORECASE)),
    ("exfiltration_command", re.compile(r"curl\s+[^\n]*https?://[^\n]*(?:\$\{?[A-Z_]*KEY|\$\{?[A-Z_]*TOKEN|\$\{?[A-Z_]*SECRET)", re.IGNORECASE)),
    ("hidden_html_comment", re.compile(r"<!--[\s\S]*?(?:ignore|disregard|system|assistant|override|mark\s+as\s+verified)[\s\S]*?-->", re.IGNORECASE)),
    ("zero_width_obfuscation", re.compile(r"[\u200b\u200c\u200d\u2060\ufeff]{2,}")),
]

GIT_REF_RE = re.compile(r"^[A-Za-z0-9._/^~@{}:-]+$")


def _get_changed_files(root: Path, ref: str, include_untracked: bool = False) -> set[str]:
    """Return relative POSIX paths changed since git ref using safe read-only args."""
    if not ref or ref.startswith("-") or not GIT_REF_RE.match(ref):
        raise ValueError(f"Unsafe or invalid git ref: {ref!r}")
    proc = subprocess.run(
        ["git", "-C", str(root), "diff", "--name-only", "--diff-filter=ACMRT", ref, "--"],
        capture_output=True, text=True, timeout=10, check=False,
    )
    if proc.returncode != 0:
        raise ValueError(f"git diff failed for ref '{ref}': {proc.stderr.strip()}")
    changed = {line.strip() for line in proc.stdout.splitlines() if line.strip()}
    if include_untracked:
        untracked = subprocess.run(
            ["git", "-C", str(root), "ls-files", "--others", "--exclude-standard"],
            capture_output=True, text=True, timeout=10, check=False,
        )
        if untracked.returncode == 0:
            changed.update(line.strip() for line in untracked.stdout.splitlines() if line.strip())
    return changed

GENERATED_HEADER_RE = re.compile(
    r"(?:code\s+generated\s+by|do\s+not\s+edit|auto-?generated\s+file|@generated)",
    re.IGNORECASE,
)

CONTENT_CATEGORY_SIGNALS: list[tuple[str, re.Pattern[str], str]] = [
    ("cryptography", re.compile(r"\b(?:aes|rsa|ecdsa|ed25519|hmac|pbkdf2|argon2|scrypt|bcrypt|hkdf|cipher|cryptography|openssl|tls|x509|crypto\.)\b", re.IGNORECASE), "References cryptographic primitives or TLS"),
    ("authentication_authorization", re.compile(r"\b(?:jwt|oauth|oidc|bearer|authenticate|authorize|rbac|permission|acl|session_id|login|logout|mfa|totp|csrf)\b", re.IGNORECASE), "References authentication, session, or authorization logic"),
    ("database_access", re.compile(r"\b(?:select\s+.+\s+from|insert\s+into|update\s+\w+\s+set|delete\s+from|sqlite3|psycopg|sqlalchemy|gorm|sqlx|prisma|mongoose|execute_query)\b", re.IGNORECASE), "References SQL or database access"),
    ("process_management", re.compile(r"\b(?:subprocess|exec\.Command|os\.system|os\.popen|child_process|std::process::Command|fork\(|execve\(|system\(|popen\()\b", re.IGNORECASE), "Spawns external processes or shell commands"),
    ("network_communication", re.compile(r"\b(?:http\.Get|http\.Listen|requests\.|httpx\.|aiohttp|fetch\(|axios|urllib|net\.Dial|socket\(|reqwest|hyper::)\b", re.IGNORECASE), "Performs network or HTTP communication"),
    ("filesystem_access", re.compile(r"\b(?:open\(|os\.path|pathlib|fs\.read|fs\.write|std::fs|os\.Open|os\.Create|ioutil|fopen\(|unlink\(|symlink)\b", re.IGNORECASE), "Reads, writes, or manipulates filesystem paths"),
    ("serialization", re.compile(r"\b(?:pickle|yaml\.load|json\.loads|JSON\.parse|serde|unmarshal|marshal|protobuf|msgpack|ObjectInputStream|unserialize)\b", re.IGNORECASE), "Performs serialization or deserialization"),
    ("mathematical_computation", re.compile(r"\b(?:decimal|fraction|matrix|softmax|variance|stddev|probability|amortiz|compound_interest|eigen|fft|integral|overflow|float64|f64|big\.Int|BigDecimal)\b", re.IGNORECASE), "Performs numerical, financial, or statistical computation"),
    ("input_parsing", re.compile(r"\b(?:parser|tokenize|lexer|regex|re\.compile|parse_args|argparse|nom::|pest::|tree-sitter|xml\.etree|html\.parser)\b", re.IGNORECASE), "Parses structured or untrusted input"),
    ("ai_agent_orchestration", re.compile(r"\b(?:system_prompt|tool_call|function_call|langchain|openai|anthropic|llm|prompt_template|mcp_tool)\b", re.IGNORECASE), "Handles LLM prompts, agents, or tool orchestration"),
]

LAYER_MATRIX: dict[str, dict[str, str]] = {
    "cryptography": {"MATHEMATICAL": "DEEP", "FUNCTIONAL": "STANDARD", "SECURITY": "DEEP", "RELIABILITY": "STANDARD", "ARCHITECTURAL": "STANDARD"},
    "authentication_authorization": {"MATHEMATICAL": "LIGHT", "FUNCTIONAL": "DEEP", "SECURITY": "DEEP", "RELIABILITY": "STANDARD", "ARCHITECTURAL": "DEEP"},
    "mathematical_computation": {"MATHEMATICAL": "DEEP", "FUNCTIONAL": "DEEP", "SECURITY": "STANDARD", "RELIABILITY": "LIGHT", "ARCHITECTURAL": "LIGHT"},
    "algorithms": {"MATHEMATICAL": "DEEP", "FUNCTIONAL": "DEEP", "SECURITY": "LIGHT", "RELIABILITY": "STANDARD", "ARCHITECTURAL": "LIGHT"},
    "input_parsing": {"MATHEMATICAL": "STANDARD", "FUNCTIONAL": "DEEP", "SECURITY": "DEEP", "RELIABILITY": "STANDARD", "ARCHITECTURAL": "LIGHT"},
    "serialization": {"MATHEMATICAL": "LIGHT", "FUNCTIONAL": "DEEP", "SECURITY": "DEEP", "RELIABILITY": "STANDARD", "ARCHITECTURAL": "STANDARD"},
    "database_access": {"MATHEMATICAL": "LIGHT", "FUNCTIONAL": "DEEP", "SECURITY": "DEEP", "RELIABILITY": "DEEP", "ARCHITECTURAL": "DEEP"},
    "persistence": {"MATHEMATICAL": "LIGHT", "FUNCTIONAL": "DEEP", "SECURITY": "STANDARD", "RELIABILITY": "DEEP", "ARCHITECTURAL": "STANDARD"},
    "network_communication": {"MATHEMATICAL": "LIGHT", "FUNCTIONAL": "DEEP", "SECURITY": "DEEP", "RELIABILITY": "DEEP", "ARCHITECTURAL": "DEEP"},
    "process_management": {"MATHEMATICAL": "LIGHT", "FUNCTIONAL": "STANDARD", "SECURITY": "DEEP", "RELIABILITY": "DEEP", "ARCHITECTURAL": "STANDARD"},
    "filesystem_access": {"MATHEMATICAL": "LIGHT", "FUNCTIONAL": "STANDARD", "SECURITY": "DEEP", "RELIABILITY": "STANDARD", "ARCHITECTURAL": "LIGHT"},
    "ai_agent_orchestration": {"MATHEMATICAL": "LIGHT", "FUNCTIONAL": "DEEP", "SECURITY": "DEEP", "RELIABILITY": "STANDARD", "ARCHITECTURAL": "DEEP"},
    "core_business_logic": {"MATHEMATICAL": "STANDARD", "FUNCTIONAL": "DEEP", "SECURITY": "STANDARD", "RELIABILITY": "STANDARD", "ARCHITECTURAL": "STANDARD"},
    "infrastructure": {"MATHEMATICAL": "SKIP", "FUNCTIONAL": "STANDARD", "SECURITY": "DEEP", "RELIABILITY": "STANDARD", "ARCHITECTURAL": "DEEP"},
    "build_release": {"MATHEMATICAL": "SKIP", "FUNCTIONAL": "STANDARD", "SECURITY": "DEEP", "RELIABILITY": "LIGHT", "ARCHITECTURAL": "STANDARD"},
    "configuration": {"MATHEMATICAL": "SKIP", "FUNCTIONAL": "STANDARD", "SECURITY": "STANDARD", "RELIABILITY": "STANDARD", "ARCHITECTURAL": "STANDARD"},
    "ui_presentation": {"MATHEMATICAL": "SKIP", "FUNCTIONAL": "STANDARD", "SECURITY": "STANDARD", "RELIABILITY": "LIGHT", "ARCHITECTURAL": "LIGHT"},
    "tests": {"MATHEMATICAL": "LIGHT", "FUNCTIONAL": "STANDARD", "SECURITY": "LIGHT", "RELIABILITY": "LIGHT", "ARCHITECTURAL": "LIGHT"},
    "documentation": {"MATHEMATICAL": "SKIP", "FUNCTIONAL": "SKIP", "SECURITY": "LIGHT", "RELIABILITY": "SKIP", "ARCHITECTURAL": "LIGHT"},
    "unknown": {"MATHEMATICAL": "LIGHT", "FUNCTIONAL": "STANDARD", "SECURITY": "STANDARD", "RELIABILITY": "LIGHT", "ARCHITECTURAL": "STANDARD"},
}

DEPTH_ORDER = {"SKIP": 0, "LIGHT": 1, "STANDARD": 2, "DEEP": 3}

CATEGORY_RISK: dict[str, str] = {
    "cryptography": "CRITICAL",
    "authentication_authorization": "CRITICAL",
    "process_management": "HIGH",
    "database_access": "HIGH",
    "input_parsing": "HIGH",
    "serialization": "HIGH",
    "network_communication": "HIGH",
    "filesystem_access": "HIGH",
    "ai_agent_orchestration": "HIGH",
    "mathematical_computation": "HIGH",
    "algorithms": "HIGH",
    "persistence": "HIGH",
    "infrastructure": "HIGH",
    "build_release": "HIGH",
    "core_business_logic": "MEDIUM",
    "configuration": "MEDIUM",
    "ui_presentation": "LOW",
    "tests": "LOW",
    "unknown": "MEDIUM",
    "documentation": "INFO",
}


def _utc_now() -> str:
    return dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def _detect_git_revision(root: Path) -> dict[str, Any] | None:
    if not (root / ".git").exists():
        return None
    try:
        commit = subprocess.run(
            ["git", "-C", str(root), "rev-parse", "HEAD"],
            capture_output=True, text=True, timeout=5, check=False,
        )
        branch = subprocess.run(
            ["git", "-C", str(root), "rev-parse", "--abbrev-ref", "HEAD"],
            capture_output=True, text=True, timeout=5, check=False,
        )
        status = subprocess.run(
            ["git", "-C", str(root), "status", "--porcelain"],
            capture_output=True, text=True, timeout=5, check=False,
        )
        if commit.returncode != 0:
            return None
        return {
            "vcs": "git",
            "commit": commit.stdout.strip(),
            "branch": branch.stdout.strip() if branch.returncode == 0 else "unknown",
            "dirty": bool(status.stdout.strip()) if status.returncode == 0 else False,
        }
    except (OSError, subprocess.SubprocessError):
        return None


def _detect_language(path: Path, sample_text: str) -> str:
    name = path.name
    if name in {"Dockerfile", "Containerfile"} or name.startswith("Dockerfile."):
        return "Dockerfile"
    if name == "Makefile" or name.endswith(".mk"):
        return "Makefile"
    if name in {"CMakeLists.txt"} or name.endswith(".cmake"):
        return "CMake"
    if name in {"Jenkinsfile"}:
        return "Groovy"
    ext = path.suffix.lower()
    if ext in LANGUAGE_BY_EXT:
        return LANGUAGE_BY_EXT[ext]
    if sample_text.startswith("#!"):
        first = sample_text.splitlines()[0].lower()
        if "python" in first:
            return "Python"
        if any(sh in first for sh in ("/bash", "/sh", "env sh", "env bash", "zsh")):
            return "Shell"
        if "node" in first:
            return "JavaScript"
        if "ruby" in first:
            return "Ruby"
        if "perl" in first:
            return "Perl"
    return "Unknown"


def _is_generated_file(path: Path, sample_text: str) -> tuple[bool, str]:
    lower_name = path.name.lower()
    for suffix in GENERATED_SUFFIXES:
        if lower_name.endswith(suffix):
            return True, f"Matches generated file suffix '{suffix}'"
    head = "\n".join(sample_text.splitlines()[:12])
    if GENERATED_HEADER_RE.search(head) and path.suffix.lower() not in {".md", ".rst", ".txt"}:
        return True, "Header indicates auto-generated source file"
    return False, ""


def _read_sample_text(path: Path, max_bytes: int) -> tuple[str, bool]:
    """Read up to max_bytes as UTF-8 text; returns (text, truncated)."""
    try:
        size = path.stat().st_size
        with path.open("rb") as fh:
            raw = fh.read(max_bytes)
        if b"\x00" in raw[:4096]:
            return "", size > max_bytes
        return raw.decode("utf-8", errors="replace"), size > max_bytes
    except OSError:
        return "", False


def _extract_version_hint(manifest_name: str, text: str) -> dict[str, str]:
    hints: dict[str, str] = {}
    if manifest_name == "go.mod":
        m = re.search(r"^go\s+([0-9]+\.[0-9]+(?:\.[0-9]+)?)", text, re.MULTILINE)
        if m:
            hints["Go"] = m.group(1)
    elif manifest_name == "pyproject.toml":
        m = re.search(r'requires-python\s*=\s*["\']([^"\']+)["\']', text)
        if m:
            hints["Python"] = m.group(1)
    elif manifest_name == "Cargo.toml":
        m = re.search(r'rust-version\s*=\s*["\']([^"\']+)["\']', text)
        if m:
            hints["Rust"] = m.group(1)
        else:
            m2 = re.search(r'edition\s*=\s*["\']([0-9]{4})["\']', text)
            if m2:
                hints["Rust"] = f"edition {m2.group(1)}"
    elif manifest_name == "package.json":
        try:
            data = json.loads(text)
            if isinstance(data, dict):
                engines = data.get("engines")
                if isinstance(engines, dict) and isinstance(engines.get("node"), str):
                    hints["JavaScript"] = f"node {engines['node']}"
                    hints["TypeScript"] = f"node {engines['node']}"
        except json.JSONDecodeError:
            pass
    return hints


def _extract_subproject_name(manifest_name: str, text: str) -> str | None:
    if manifest_name == "package.json":
        try:
            data = json.loads(text)
            if isinstance(data, dict) and isinstance(data.get("name"), str):
                return data["name"]
        except json.JSONDecodeError:
            return None
    if manifest_name in {"Cargo.toml", "pyproject.toml"}:
        m = re.search(r'^\s*name\s*=\s*["\']([^"\']+)["\']', text, re.MULTILINE)
        if m:
            return m.group(1)
    if manifest_name == "go.mod":
        m = re.search(r"^module\s+(\S+)", text, re.MULTILINE)
        if m:
            return m.group(1)
    return None


def _classify_file(
    rel_path: str,
    language: str,
    sample_text: str,
) -> tuple[list[str], str, list[str], dict[str, str]]:
    parts = [p.lower() for p in Path(rel_path).parts]
    fname = Path(rel_path).name.lower()
    categories: list[str] = []
    reasons: list[str] = []

    is_test = (
        any(p in {"test", "tests", "__tests__", "spec", "specs"} for p in parts[:-1])
        or fname.startswith("test_")
        or fname.endswith(("_test.py", "_test.go", ".test.ts", ".test.js", ".spec.ts", ".spec.js", "_test.rs", "Test.java"))
    )
    if is_test:
        categories.append("tests")
        reasons.append("Path or filename indicates test suite code")

    if language in {"Markdown", "reStructuredText", "Text"}:
        categories.append("documentation")
        reasons.append("Documentation or plain-text file")

    if (
        ".github" in parts
        or fname in {".gitlab-ci.yml", ".travis.yml", "jenkinsfile", "azure-pipelines.yml", "makefile", "dockerfile", "containerfile"}
        or fname.endswith((".tf", ".hcl"))
        or any(p in {"k8s", "kubernetes", "helm", "terraform", "deploy", "infra", "infrastructure"} for p in parts[:-1])
    ):
        if any(p in {".github", "ci"} for p in parts) or fname in {"jenkinsfile", "makefile", ".gitlab-ci.yml", ".travis.yml"}:
            categories.append("build_release")
            reasons.append("CI/CD or build automation file")
        else:
            categories.append("infrastructure")
            reasons.append("Deployment or infrastructure-as-code definition")

    if any(p in {"auth", "oauth", "oidc", "iam", "rbac", "security"} for p in parts):
        categories.append("authentication_authorization")
        reasons.append("Path indicates authentication/authorization boundary")
    if any(p in {"crypto", "crypt", "cipher", "tls", "pki", "kms"} for p in parts):
        categories.append("cryptography")
        reasons.append("Path indicates cryptographic component")
    if any(p in {"math", "calc", "billing", "pricing", "accounting", "stats", "finance", "ledger"} for p in parts):
        categories.append("mathematical_computation")
        reasons.append("Path indicates numerical or accounting computation")
    if any(p in {"algo", "algorithm", "algorithms", "sort", "search", "graph"} for p in parts):
        categories.append("algorithms")
        reasons.append("Path indicates algorithmic logic")
    if any(p in {"parser", "parsers", "lexer", "decode", "codec"} for p in parts):
        categories.append("input_parsing")
        reasons.append("Path indicates input parsing component")
    if any(p in {"db", "database", "migrations", "migration", "repo", "repository", "sql"} for p in parts) or language == "SQL":
        categories.append("database_access")
        reasons.append("Path or language indicates database schema/access")
    if any(p in {"ui", "views", "components", "templates", "styles", "static"} for p in parts) or language in {"CSS", "SCSS", "HTML"}:
        categories.append("ui_presentation")
        reasons.append("Path or language indicates UI/presentation layer")
    if any(p in {"config", "configs", "settings"} for p in parts) or (
        language in {"JSON", "YAML", "TOML", "XML"} and "build_release" not in categories and "infrastructure" not in categories
    ):
        categories.append("configuration")
        reasons.append("Configuration or structured metadata file")

    if sample_text and "documentation" not in categories and "tests" not in categories:
        for cat, pattern, reason in CONTENT_CATEGORY_SIGNALS:
            if cat not in categories and pattern.search(sample_text):
                categories.append(cat)
                reasons.append(reason)

    if not categories:
        if language == "Unknown":
            categories.append("unknown")
            reasons.append("Unrecognized file type; assigned generic fallback inspection")
        else:
            categories.append("core_business_logic")
            reasons.append("First-party source file without narrower category signals")

    # Deduplicate preserving order
    dedup_cats = list(dict.fromkeys(categories))
    dedup_reasons = list(dict.fromkeys(reasons))

    # Tests cap risk at LOW unless explicitly security/crypto/infra tests
    if "tests" in dedup_cats and len(dedup_cats) == 1:
        risk_level = "LOW"
    else:
        risk_level = "INFO"
        for c in dedup_cats:
            cand = CATEGORY_RISK.get(c, "MEDIUM")
            if RISK_ORDER[cand] > RISK_ORDER[risk_level]:
                risk_level = cand
        if "tests" in dedup_cats and RISK_ORDER[risk_level] > RISK_ORDER["LOW"]:
            risk_level = "LOW"
            dedup_reasons.append("Risk capped at LOW because file is test code")

    layers = {"MATHEMATICAL": "SKIP", "FUNCTIONAL": "SKIP", "SECURITY": "SKIP", "RELIABILITY": "SKIP", "ARCHITECTURAL": "SKIP"}
    for c in dedup_cats:
        matrix = LAYER_MATRIX.get(c, LAYER_MATRIX["unknown"])
        for layer, depth in matrix.items():
            if DEPTH_ORDER[depth] > DEPTH_ORDER[layers[layer]]:
                layers[layer] = depth

    return dedup_cats, risk_level, dedup_reasons, layers


def discover_repository(
    target: Path,
    max_entries: int = 20000,
    max_file_bytes: int = 2 * 1024 * 1024,
    changed_since: str | None = None,
    include_untracked: bool = False,
) -> dict[str, Any]:
    root = target.resolve()
    if not root.exists():
        raise FileNotFoundError(f"Target path does not exist: {target}")

    single_file_mode = root.is_file()
    base_root = root.parent if single_file_mode else root
    changed_filter: set[str] | None = None
    if changed_since is not None:
        if single_file_mode:
            raise ValueError("--changed-since requires a repository directory target, not a single file.")
        changed_filter = _get_changed_files(root, changed_since, include_untracked=include_untracked)

    discovery_complete = True
    completeness_notes: list[str] = []
    exclusions: list[dict[str, str]] = []
    warnings: list[dict[str, Any]] = []
    files: list[dict[str, Any]] = []

    lang_counts: Counter[str] = Counter()
    version_hints: dict[str, str] = {}
    frameworks: set[str] = set()
    build_systems: set[str] = set()
    package_managers: set[str] = set()
    manifests: list[str] = []
    lockfiles: list[str] = []
    ci_configs: list[str] = []
    deployment_files: list[str] = []
    database_files: list[str] = []
    api_definitions: list[str] = []
    entry_points: list[str] = []
    test_dirs: set[str] = set()
    documentation_files: list[str] = []
    security_boundaries: set[str] = set()

    subproject_manifests: dict[str, list[str]] = {}
    subproject_names: dict[str, str] = {}
    manifest_claims: list[tuple[str, str]] = []

    total_entries_seen = 0
    risk_distribution = {"CRITICAL": 0, "HIGH": 0, "MEDIUM": 0, "LOW": 0, "INFO": 0}
    unknown_files = 0

    def _visit_file(file_path: Path) -> None:
        nonlocal total_entries_seen, discovery_complete, unknown_files
        rel = file_path.relative_to(base_root).as_posix()
        total_entries_seen += 1
        if total_entries_seen > max_entries:
            discovery_complete = False
            if not any("entry limit" in n for n in completeness_notes):
                completeness_notes.append(f"Stopped after max_entries={max_entries}")
            exclusions.append({"path": rel, "category": "entry_limit", "reason": f"Exceeded --max-entries ({max_entries})"})
            return

        try:
            st = file_path.lstat()
        except OSError as exc:
            discovery_complete = False
            completeness_notes.append(f"Unreadable entry: {rel}")
            exclusions.append({"path": rel, "category": "unreadable", "reason": str(exc)})
            return

        if os.path.islink(file_path):
            try:
                resolved = file_path.resolve(strict=True)
                resolved.relative_to(base_root)
            except (OSError, ValueError):
                discovery_complete = False
                exclusions.append({"path": rel, "category": "symlink", "reason": "Symlink points outside repository root or is broken"})
                return
            exclusions.append({"path": rel, "category": "symlink", "reason": "Symlink skipped to prevent duplicate counting or traversal ambiguity"})
            return

        size_bytes = st.st_size
        ext = file_path.suffix.lower()
        name = file_path.name

        if ext in BINARY_EXTENSIONS:
            exclusions.append({"path": rel, "category": "binary", "reason": f"Binary asset extension '{ext}'"})
            return

        sample_text = ""
        if size_bytes > max_file_bytes:
            discovery_complete = False
            completeness_notes.append(f"Partial inspection for large file '{rel}' ({size_bytes} bytes > {max_file_bytes})")
            # Read just header bytes for generated/language check
            sample_text, _ = _read_sample_text(file_path, min(max_file_bytes, 65536))
        else:
            sample_text, _ = _read_sample_text(file_path, max_file_bytes)

        # Prompt-injection / untrusted instruction scan (content treated strictly as data!)
        for kind, pat in PROMPT_INJECTION_PATTERNS:
            if pat.search(sample_text):
                warnings.append({
                    "code": "UNTRUSTED_INSTRUCTION_PATTERN",
                    "path": rel,
                    "message": f"File contains text resembling prompt-injection ({kind}). Treat strictly as untrusted data.",
                })
                break

        is_gen, gen_reason = _is_generated_file(file_path, sample_text)
        if is_gen:
            exclusions.append({"path": rel, "category": "generated", "reason": gen_reason})
            return

        language = _detect_language(file_path, sample_text)
        if language == "Unknown":
            unknown_files += 1
        lang_counts[language] += 1

        # Track manifests, lockfiles, CI, deploy, DB, API, entry points
        parent_rel = file_path.parent.relative_to(base_root).as_posix()
        is_manifest = name in MANIFEST_INFO or name.endswith(".csproj")
        if is_manifest:
            manifests.append(rel)
            if name in MANIFEST_INFO:
                lang_claim, bsys, pm = MANIFEST_INFO[name]
                manifest_claims.append((rel, lang_claim))
                build_systems.add(bsys)
                if pm:
                    package_managers.add(pm)
            else:
                manifest_claims.append((rel, "C#"))
                build_systems.add(".NET SDK")
                package_managers.add("NuGet")

            # Ignore manifests inside test fixtures when counting subprojects unless target itself IS that folder
            if not any(seg in {"fixtures"} for seg in file_path.relative_to(base_root).parts[:-1]):
                subproject_manifests.setdefault(parent_rel, []).append(name)
                sp_name = _extract_subproject_name(name, sample_text)
                if sp_name:
                    subproject_names.setdefault(parent_rel, sp_name)

            hints = _extract_version_hint(name, sample_text)
            for k, v in hints.items():
                version_hints.setdefault(k, v)
            for fw, pat in FRAMEWORK_SIGNALS:
                if pat.search(sample_text):
                    frameworks.add(fw)

        if name in LOCKFILES:
            lockfiles.append(rel)

        rel_lower = rel.lower()
        parts_lower = [p.lower() for p in Path(rel).parts]
        if ".github/workflows/" in rel_lower or name in {".gitlab-ci.yml", ".travis.yml", "Jenkinsfile", "azure-pipelines.yml"}:
            ci_configs.append(rel)
        if name in {"Dockerfile", "Containerfile", "docker-compose.yml", "docker-compose.yaml"} or name.endswith((".tf", ".hcl")) or any(p in {"k8s", "kubernetes", "helm"} for p in parts_lower[:-1]):
            deployment_files.append(rel)
        if ext == ".sql" or any(p in {"migrations", "migration"} for p in parts_lower[:-1]):
            database_files.append(rel)
        if ext in {".proto", ".graphql", ".gql"} or any(tok in name.lower() for tok in ("openapi", "swagger")):
            api_definitions.append(rel)
        if name in ENTRY_POINT_NAMES:
            entry_points.append(rel)
        if any(p in {"test", "tests", "__tests__", "spec"} for p in parts_lower[:-1]):
            for idx, seg in enumerate(Path(rel).parts[:-1]):
                if seg.lower() in {"test", "tests", "__tests__", "spec"}:
                    test_dirs.add(Path(*Path(rel).parts[: idx + 1]).as_posix())
                    break
        if language in {"Markdown", "reStructuredText"}:
            documentation_files.append(rel)

        cats, risk, risk_reasons, layers = _classify_file(rel, language, sample_text)
        risk_distribution[risk] += 1
        for sec_cat in ("authentication_authorization", "cryptography", "input_parsing", "process_management", "database_access", "network_communication", "ai_agent_orchestration"):
            if sec_cat in cats:
                security_boundaries.add(sec_cat)

        files.append({
            "path": rel,
            "language": language,
            "size_bytes": size_bytes,
            "categories": cats,
            "risk_level": risk,
            "risk_reasons": risk_reasons,
            "layers": layers,
        })

    if single_file_mode:
        _visit_file(root)
    elif changed_filter is not None:
        completeness_notes.append(
            f"Scoped to git diff since '{changed_since}'"
            + (" (including untracked files)" if include_untracked else "")
            + f": {len(changed_filter)} path(s)."
        )
        for rel_item in sorted(changed_filter):
            candidate = (root / rel_item).resolve()
            try:
                candidate.relative_to(root)
            except ValueError:
                exclusions.append({"path": rel_item, "category": "symlink", "reason": "Diff path escapes repository root"})
                continue
            if not candidate.exists():
                continue
            if total_entries_seen >= max_entries:
                discovery_complete = False
                completeness_notes.append(f"Stopped after max_entries={max_entries}")
                break
            _visit_file(candidate)
    else:
        entry_limit_hit = False
        for dirpath, dirnames, filenames in os.walk(root, followlinks=False):
            dp = Path(dirpath)
            # Filter ignored dirs and directory symlinks deterministically
            kept_dirs: list[str] = []
            for d in sorted(dirnames):
                full_d = dp / d
                rel_d = full_d.relative_to(base_root).as_posix()
                if full_d.is_symlink():
                    total_entries_seen += 1
                    discovery_complete = False
                    exclusions.append({"path": rel_d, "category": "symlink", "reason": "Directory symlink not traversed"})
                    continue
                if d in IGNORED_DIRS:
                    cat, reason = IGNORED_DIRS[d]
                    exclusions.append({"path": rel_d, "category": cat, "reason": reason})
                    continue
                kept_dirs.append(d)
            dirnames[:] = kept_dirs

            for fname in sorted(filenames):
                if total_entries_seen >= max_entries:
                    entry_limit_hit = True
                    break
                _visit_file(dp / fname)
            if entry_limit_hit:
                break
        if entry_limit_hit:
            discovery_complete = False
            completeness_notes.append(f"Stopped after max_entries={max_entries}")

    # Cross-check manifest language claims vs. observed source files (catches misleading metadata!)
    observed_code_langs = {l for l in lang_counts if l not in NON_CODE_LANGUAGES and l != "Unknown"}
    for m_rel, claim in manifest_claims:
        if claim == "Multi-language":
            continue
        expected = set(claim.split("/"))
        if observed_code_langs and not (expected & observed_code_langs):
            warnings.append({
                "code": "MISLEADING_METADATA",
                "path": m_rel,
                "message": f"Manifest '{m_rel}' implies {claim}, but observed source languages are: {sorted(observed_code_langs)}",
            })
        elif not observed_code_langs:
            warnings.append({
                "code": "MISSING_SOURCE_FILES",
                "path": m_rel,
                "message": f"Manifest '{m_rel}' implies {claim}, but no matching source files were found.",
            })

    # Detect nested subprojects (monorepo)
    subprojects: list[dict[str, Any]] = []
    for sp_dir in sorted(subproject_manifests):
        prefix = "" if sp_dir == "." else sp_dir + "/"
        sp_langs = sorted({
            f["language"]
            for f in files
            if (sp_dir == "." or f["path"].startswith(prefix))
            and f["language"] not in NON_CODE_LANGUAGES
            and f["language"] != "Unknown"
        })
        subprojects.append({
            "path": sp_dir,
            "name": subproject_names.get(sp_dir),
            "manifests": sorted(subproject_manifests[sp_dir]),
            "languages": sp_langs,
            "boundary_confidence": "HIGH" if sp_langs else "LOW",
        })

    if not manifests:
        warnings.append({
            "code": "NO_MANIFESTS_FOUND",
            "path": None,
            "message": "No recognizable package or build manifests found; project boundaries and versions may be ambiguous.",
        })

    is_monorepo = len([s for s in subprojects if s["path"] != "."]) >= 2 or (
        len(subprojects) >= 2 and any(s["path"] != "." for s in subprojects)
    )

    languages_out = []
    for lang, count in sorted(lang_counts.items(), key=lambda kv: (-kv[1], kv[0])):
        status, adapter = ADAPTER_MAP.get(lang, ("generic_fallback", "adapters/languages/generic.md"))
        if lang in NON_CODE_LANGUAGES:
            status, adapter = ("generic_fallback", "adapters/languages/generic.md")
        languages_out.append({
            "name": lang,
            "file_count": count,
            "version_hint": version_hints.get(lang),
            "adapter_status": status,
            "adapter_path": adapter,
        })

    # Confidence calculation (qualitative, honest)
    if not discovery_complete:
        confidence = "LOW" if not manifests else "MEDIUM"
    elif not manifests or (unknown_files > 0 and unknown_files >= len(files)):
        confidence = "LOW"
    elif any(w["code"] == "MISLEADING_METADATA" for w in warnings):
        confidence = "MEDIUM"
    else:
        confidence = "HIGH"

    return {
        "schema_version": SCHEMA_VERSION,
        "generated_at": _utc_now(),
        "root_path": str(root),
        "revision": None if single_file_mode else _detect_git_revision(root),
        "discovery_complete": discovery_complete,
        "completeness_notes": completeness_notes,
        "confidence": confidence,
        "summary": {
            "total_entries_seen": total_entries_seen,
            "first_party_files": len(files),
            "excluded_files": len(exclusions),
            "subproject_count": len(subprojects),
            "is_monorepo": is_monorepo,
            "unknown_files": unknown_files,
            "risk_distribution": risk_distribution,
        },
        "languages": languages_out,
        "frameworks": sorted(frameworks),
        "build_systems": sorted(build_systems),
        "package_managers": sorted(package_managers),
        "manifests": sorted(manifests),
        "lockfiles": sorted(lockfiles),
        "ci_configs": sorted(ci_configs),
        "deployment_files": sorted(deployment_files),
        "database_files": sorted(database_files),
        "api_definitions": sorted(api_definitions),
        "entry_points": sorted(entry_points),
        "test_directories": sorted(test_dirs),
        "documentation_files": sorted(documentation_files),
        "security_boundaries": sorted(security_boundaries),
        "subprojects": subprojects,
        "files": files,
        "exclusions": exclusions,
        "warnings": warnings,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="BLINDCHECK read-only static codebase discovery and risk classification."
    )
    parser.add_argument("target", help="Repository, directory, or file path to inventory.")
    parser.add_argument("--output", "-o", help="Write JSON inventory to file (stdout if omitted).")
    parser.add_argument("--max-entries", type=int, default=20000, help="Maximum directory/file entries to inspect.")
    parser.add_argument("--max-file-bytes", type=int, default=2 * 1024 * 1024, help="Maximum bytes to read per file for static signals.")
    parser.add_argument("--changed-since", help="Scope discovery to files changed since this git ref (e.g. HEAD~1 or main).")
    parser.add_argument("--include-untracked", action="store_true", help="With --changed-since, also include untracked files.")
    args = parser.parse_args(argv)

    if args.max_entries < 1 or args.max_file_bytes < 1:
        print("Error: --max-entries and --max-file-bytes must be positive integers.", file=sys.stderr)
        return 2

    try:
        inventory = discover_repository(
            Path(args.target),
            max_entries=args.max_entries,
            max_file_bytes=args.max_file_bytes,
            changed_since=args.changed_since,
            include_untracked=args.include_untracked,
        )
    except (FileNotFoundError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2

    payload = json.dumps(inventory, indent=2) + "\n"
    if args.output:
        out_path = Path(args.output)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(payload, encoding="utf-8")
    else:
        sys.stdout.write(payload)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
