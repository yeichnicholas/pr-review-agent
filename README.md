![PR review agent · A second look at code changes](./cover.svg)

# PR Review Agent

[![CI](https://github.com/yeichnicholas/pr-review-agent/actions/workflows/ci.yml/badge.svg)](https://github.com/yeichnicholas/pr-review-agent/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

A working AI agent that reviews GitHub Pull Requests end-to-end.

## What it does

1. **Fetches** PR metadata, diff, and changed file list from GitHub
2. **Sends** the diff to Claude (claude-sonnet-4-6) with a structured review prompt
3. **Posts** the review as a comment back to the GitHub PR

## Demo

```bash
# Quick demo (no keys needed for public repos, no comment posted)
python demo.py https://github.com/owner/repo/pull/123

# Full run (live Claude review + post comment to GitHub)
ANTHROPIC_API_KEY=sk-ant-... GITHUB_TOKEN=ghp_... python agent.py https://github.com/owner/repo/pull/123

# Skip posting the comment
ANTHROPIC_API_KEY=sk-ant-... python agent.py https://github.com/owner/repo/pull/123 --no-post
```

## Example output

```markdown
## 🤖 AI Code Review

## Summary
This PR updates the AsyncStream implementation to handle cancellation more gracefully...

## What looks good
- The fix correctly implements `aclose()` on the underlying transport layer.
- Tests cover the cancellation path in both asyncio and trio backends.

## Issues & suggestions
🟡 Important — `_iter_events` in `_streaming.py:142`: `except BaseException` swallows KeyboardInterrupt.
🔵 Minor — test helper `_make_mock_stream` is duplicated from an earlier test module.

## Overall verdict
**APPROVE** — The cancellation fix is correct and well-tested.
```

## Setup

```bash
pip install -r requirements.txt
cp .env.example .env
# Fill in .env with your keys
```

## Testing

```bash
pip install -r requirements.txt pytest ruff
pytest tests/ -v
ruff check .
```

## What tools it uses

| Tool | Purpose |
|------|---------|
| GitHub REST API | Fetch PR diff, metadata, changed files |
| Anthropic Claude API | Analyze the diff and write the review |
| GitHub Issues API | Post review comment back to the PR |

## Limitations

- Very large PRs (>60k chars of diff) are truncated before sending to Claude
- Does not support inline review comments (only top-level PR comments)
- GitHub token needs `pull_requests:write` scope to post comments
- Rate limited by GitHub API (60 req/hr unauthenticated, 5000 req/hr authenticated)

## Architecture

```
agent.py
  ├── parse_pr_url()          Parse GitHub PR URL
  ├── fetch_pr_metadata()     GET /repos/:owner/:repo/pulls/:number
  ├── fetch_pr_diff()         GET with Accept: application/vnd.github.diff
  ├── fetch_pr_files()        GET /repos/:owner/:repo/pulls/:number/files
  ├── review_with_claude()    Call claude-sonnet-4-6 with structured prompt
  ├── post_pr_comment()       POST /repos/:owner/:repo/issues/:number/comments
  └── run_agent()             Orchestrates the full pipeline
```

## Next steps

- Add inline comment support (post on specific diff lines)
- Add auto-approve for trivial PRs (docs-only, version bumps)
- Add webhook server to trigger on new PR events automatically
- Add support for batching multiple PRs (backlog mode)

## License

MIT — see [LICENSE](LICENSE).
