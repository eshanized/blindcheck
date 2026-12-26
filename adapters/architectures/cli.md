# Architecture Adapter: CLI Applications

- **Support status:** `explicitly_supported`
- **Signals:** `argparse`, `click`, `typer`, `clap`, `cobra`, `commander`, `yargs`, `main()` entry points, stdin/stdout/exit codes.
- **Primary risk focus:**
  - **Functional:** exit codes (0 success, non-zero failure), stdout (data) vs. stderr (diagnostics), `--dry-run`, `--help`, non-TTY/pipe behavior, spaces/Unicode/`-`-prefixed filenames.
  - **Security:** command/argument injection, path traversal on output/extract paths, secrets passed via CLI flags (visible in process table), unsafe config/plugin loading from current directory.
  - **Reliability:** atomic file writes (temp + fsync + rename), `SIGINT`/`SIGTERM` cleanup, partial-write recovery, locked state files, hanging prompts when stdin is closed.
  - **Architectural:** config precedence (flags > env > file > defaults), cross-platform path/line-ending handling, backward compatibility for scripting callers.
