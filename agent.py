"""
PR Review Agent — Proof of Concept
===================================
An AI agent that reviews GitHub Pull Requests end-to-end:
  1. Fetches the PR diff and metadata from GitHub
  2. Uses Claude to analyze the code changes
  3. Posts a structured review comment back to the PR

Usage:
    python agent.py <pr_url>
    python agent.py https://github.com/owner/repo/pull/123

Requirements:
    pip install anthropic requests python-dotenv

Environment variables:
    ANTHROPIC_API_KEY   — Claude API key
    GITHUB_TOKEN        — GitHub personal access token (with repo read + PR write)
"""

import json
import os
import re
import sys

import requests
from dotenv import load_dotenv

load_dotenv()

ANTHROPIC_API_KEY = os.environ.get("ANTHROPIC_API_KEY")
GITHUB_TOKEN = os.environ.get("GITHUB_TOKEN")

CLAUDE_MODEL = "claude-sonnet-4-6"
MAX_DIFF_CHARS = 60_000  # Truncate very large diffs to stay within context


# ---------------------------------------------------------------------------
# GitHub helpers
# ---------------------------------------------------------------------------

def github_headers():
    headers = {"Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28"}
    if GITHUB_TOKEN:
        headers["Authorization"] = f"Bearer {GITHUB_TOKEN}"
    return headers


def parse_pr_url(url: str) -> tuple[str, str, int]:
    """Return (owner, repo, pr_number) from a GitHub PR URL."""
    m = re.match(r"https?://github\.com/([^/]+)/([^/]+)/pull/(\d+)", url.strip())
    if not m:
        raise ValueError(f"Not a valid GitHub PR URL: {url}")
    return m.group(1), m.group(2), int(m.group(3))


def fetch_pr_metadata(owner: str, repo: str, pr_number: int) -> dict:
    url = f"https://api.github.com/repos/{owner}/{repo}/pulls/{pr_number}"
    resp = requests.get(url, headers=github_headers())
    resp.raise_for_status()
    return resp.json()


def fetch_pr_diff(owner: str, repo: str, pr_number: int) -> str:
    url = f"https://api.github.com/repos/{owner}/{repo}/pulls/{pr_number}"
    headers = {**github_headers(), "Accept": "application/vnd.github.diff"}
    resp = requests.get(url, headers=headers)
    resp.raise_for_status()
    return resp.text


def fetch_pr_files(owner: str, repo: str, pr_number: int) -> list[dict]:
    url = f"https://api.github.com/repos/{owner}/{repo}/pulls/{pr_number}/files"
    resp = requests.get(url, headers=github_headers())
    resp.raise_for_status()
    return resp.json()


def post_pr_comment(owner: str, repo: str, pr_number: int, body: str) -> dict:
    url = f"https://api.github.com/repos/{owner}/{repo}/issues/{pr_number}/comments"
    resp = requests.post(url, headers=github_headers(), json={"body": body})
    resp.raise_for_status()
    return resp.json()


# ---------------------------------------------------------------------------
# Claude review
# ---------------------------------------------------------------------------

REVIEW_SYSTEM_PROMPT = """\
You are an expert software engineer performing a thorough code review.
Your job is to analyze a GitHub Pull Request diff and provide a concise, actionable review.

Structure your review as follows:
1. **Summary** — What does this PR do? (2-3 sentences)
2. **What looks good** — Positive observations (bullet list)
3. **Issues & suggestions** — Concrete problems or improvements, ordered by severity:
   - 🔴 Critical (must fix before merge)
   - 🟡 Important (should fix)
   - 🔵 Minor (nice to have)
4. **Overall verdict** — APPROVE / REQUEST CHANGES / COMMENT (one line)

Be direct and specific. Reference file names and line numbers where relevant.
If the diff is too large to review fully, note that and focus on the most important changes.
"""


def review_with_claude(pr_metadata: dict, diff: str, files: list[dict]) -> str:
    import anthropic
    client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)

    # Build context for Claude
    title = pr_metadata.get("title", "")
    body = pr_metadata.get("body") or "(no description)"
    base = pr_metadata["base"]["ref"]
    head = pr_metadata["head"]["ref"]
    author = pr_metadata["user"]["login"]
    changed_files = [f["filename"] for f in files]

    if len(diff) > MAX_DIFF_CHARS:
        diff = diff[:MAX_DIFF_CHARS] + f"\n\n... [diff truncated at {MAX_DIFF_CHARS} chars] ..."

    user_message = f"""\
## Pull Request: {title}
**Author**: {author}
**Branch**: `{head}` → `{base}`

**Description**:
{body}

**Changed files** ({len(changed_files)}):
{chr(10).join(f"  - {f}" for f in changed_files[:30])}
{"  - ... and more" if len(changed_files) > 30 else ""}

---

## Diff

```diff
{diff}
```
"""

    message = client.messages.create(
        model=CLAUDE_MODEL,
        max_tokens=2048,
        system=REVIEW_SYSTEM_PROMPT,
        messages=[{"role": "user", "content": user_message}],
    )

    return message.content[0].text


# ---------------------------------------------------------------------------
# Main agent loop
# ---------------------------------------------------------------------------

def format_comment(review_text: str, pr_url: str) -> str:
    return f"""\
## 🤖 AI Code Review

{review_text}

---
*Generated by [PR Review Agent](https://github.com) — a Paperclip AI agent demo.*
*Reviewed PR: {pr_url}*
"""


def run_agent(pr_url: str, post_comment: bool = True) -> dict:
    """
    Main agent entrypoint.
    Returns a dict with keys: review, comment_url (if posted), pr_metadata.
    """
    print(f"[agent] Parsing PR URL: {pr_url}")
    owner, repo, pr_number = parse_pr_url(pr_url)
    print(f"[agent] Target: {owner}/{repo}#{pr_number}")

    print("[agent] Fetching PR metadata...")
    pr_metadata = fetch_pr_metadata(owner, repo, pr_number)
    print(f"[agent] PR title: {pr_metadata['title']}")

    print("[agent] Fetching PR diff...")
    diff = fetch_pr_diff(owner, repo, pr_number)
    print(f"[agent] Diff size: {len(diff):,} chars")

    print("[agent] Fetching changed files list...")
    files = fetch_pr_files(owner, repo, pr_number)
    print(f"[agent] Changed files: {len(files)}")

    print("[agent] Sending to Claude for review...")
    review = review_with_claude(pr_metadata, diff, files)
    print("[agent] Review complete.")
    print("\n" + "=" * 60)
    print(review)
    print("=" * 60 + "\n")

    result = {"review": review, "pr_metadata": pr_metadata, "comment_url": None}

    if post_comment and GITHUB_TOKEN:
        print("[agent] Posting review comment to GitHub PR...")
        comment_body = format_comment(review, pr_url)
        comment = post_pr_comment(owner, repo, pr_number, comment_body)
        result["comment_url"] = comment.get("html_url")
        print(f"[agent] Comment posted: {result['comment_url']}")
    elif not GITHUB_TOKEN:
        print("[agent] No GITHUB_TOKEN set — skipping comment post. Review printed above.")

    return result


# ---------------------------------------------------------------------------
# CLI entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python agent.py <github_pr_url> [--no-post]")
        print("Example: python agent.py https://github.com/anthropics/anthropic-sdk-python/pull/1")
        sys.exit(1)

    pr_url = sys.argv[1]
    should_post = "--no-post" not in sys.argv

    if not ANTHROPIC_API_KEY:
        print("ERROR: ANTHROPIC_API_KEY environment variable not set.")
        sys.exit(1)

    result = run_agent(pr_url, post_comment=should_post)

    output_file = "review_output.json"
    with open(output_file, "w") as f:
        json.dump({"review": result["review"], "comment_url": result["comment_url"]}, f, indent=2)
    print(f"[agent] Output saved to {output_file}")
