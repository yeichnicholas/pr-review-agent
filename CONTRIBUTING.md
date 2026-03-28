# Contributing to PR Review Agent

Thanks for contributing! This guide covers the workflow for making changes.

## Prerequisites

- Python 3.11+
- A GitHub personal access token with `pull_requests:write` scope
- An Anthropic API key

## Local setup

```bash
git clone https://github.com/<org>/pr-review-agent.git
cd pr-review-agent
pip install -r requirements.txt
cp .env.example .env
# Fill in .env with your keys
```

## Making changes

1. **Branch from `main`** — use a short descriptive name: `feat/inline-comments`, `fix/diff-truncation`.
2. **Write tests** — add or update tests in `tests/` for any logic you change.
3. **Lint before pushing** — `ruff check .` must pass with zero errors.
4. **Open a PR against `main`** — CI runs automatically on every PR.

## Running tests

```bash
python -m pytest tests/ -v
```

## Running the linter

```bash
pip install ruff
ruff check .
```

## PR checklist

- [ ] Tests added / updated
- [ ] `ruff check .` passes
- [ ] `pytest tests/` passes
- [ ] PR description explains the *why*, not just the *what*

## Branch protection

`main` is protected:
- At least one approval required before merge
- CI (lint + tests) must pass
- Direct pushes to `main` are blocked

## Environment separation

| Env | Purpose |
|-----|---------|
| local | Development on your machine — use `.env` |
| staging | Auto-deployed from `main` — mirrors production config |
| production | Manual promotion from staging |

See `.env.example` (local) and `.env.staging.example` (staging) for required variables.
