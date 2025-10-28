<!-- Keep this document in sync with AGENTS.md -->

# Repository Guidelines

## Project Structure & Module Organization
- Core package resides in `awsbak/`: CLI entry-points live in `awsbak/cli.py`, configuration models in `awsbak/config.py`, export orchestration helpers will live in `awsbak/export/`, and service collectors will sit under `awsbak/services/`.
- Temporary or generated artefacts (e.g., export manifests, cache files) should be written under `.awsbak/` and ignored by version control.
- Packaging metadata is maintained in `pyproject.toml`. Keep dependency changes synchronized between `[project]` and extras.

## Workflow Process
- Before taking any action, read `NOW.md` to understand the current work item and outstanding notes.
- When starting new work, overwrite `NOW.md` with the active task description, key checkpoints, and any reminders.
- If you pause a task mid-way, leave actionable notes in `NOW.md` so it is easy to resume later.
- Once a task is finished, mark it as complete and briefly summarise the completed work (including testing results, if applicable) before moving on.

## MCP Helpers
- **prompt_understanding**: Use this when you need a quick AWS-focused summary (service behavior, best practices) while implementing or extending an exporter or refining the `init` CDK stack; it clarifies service context so you can pick the right configurations.

## Build, Test, and Development Commands
- Preferred workflow: execute commands through `uv run awsbak ...` (e.g., `uv run awsbak export --help`) to avoid local installation.
- If `uv run` is unavailable or a persistent shell is needed, create a virtualenv with `uv venv .venv`, activate it (`source .venv/bin/activate`), and optionally install extras via `uv pip install -e ".[dev]"`.
- Focus initial implementation on CloudFormation export logic under `awsbak/services/cloudformation.py`, with matching tests, before expanding to other services.
- Use temporary directories (`tempfile.TemporaryDirectory`) when writing archive fixtures in tests.
- Maintain the `init` command as the supported path for provisioning an S3 bucket optimised for storing exports; enhancements should keep parity with the export workflow.

## Coding Style & Naming Conventions
- Target Python 3.10+ and leverage type hints across the codebase.
- Follow PEP 8 (4-space indentation, snake_case identifiers, PascalCase for classes/CDK constructs).
- Use `ruff check .` before submitting; keep comments short and focused on non-obvious design reasoning.

## Testing Guidelines
- Write tests with `pytest`; mirror package structure (`tests/test_cli.py`, `tests/export/test_archive.py`, `tests/services/test_ec2.py`).
- Mock AWS services with `moto` or `botocore.stub`; avoid live AWS calls in CI.
- Ensure collectors produce deterministic output by sorting resource listings and stripping volatile fields (timestamps, IDs) when feasible.

## Commit & Pull Request Guidelines
- Use imperative, present-tense commit subjects (e.g., `Add backup storage lifecycle policy`).
- Keep commits focused; squash fixups before opening a PR.
- PR descriptions should summarise the change, list verification steps (`uv run awsbak init --help`, `pytest`), and reference issues. Add screenshots or command snippets for user-facing updates.

## Security & Configuration Tips
- Never commit credentials; rely on AWS profiles, SSO, or environment variables.
- Sanitize sensitive values (secrets, private keys) when serialising resource definitions into archives.
- Document required IAM permissions for exporters in `README.md` and ensure least-privilege policies accompany examples.
