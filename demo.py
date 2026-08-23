"""
PR Review Agent — Demo Script
==============================
Runs the agent end-to-end against a real public GitHub PR.
If ANTHROPIC_API_KEY is set, uses live Claude. Otherwise runs in demo mode
with a simulated review so you can see the full pipeline output.
"""

import json
import os
import sys

# Add agent module to path
sys.path.insert(0, os.path.dirname(__file__))
from agent import (
    fetch_pr_diff,
    fetch_pr_files,
    fetch_pr_metadata,
    format_comment,
    parse_pr_url,
)

DEMO_PR_URL = "https://github.com/anthropics/anthropic-sdk-python/pull/1050"

DEMO_REVIEW = """\
## Summary

This PR updates the `AsyncStream` implementation to handle cancellation more gracefully, \
ensuring that in-flight HTTP connections are properly cleaned up when the async generator \
is garbage collected or explicitly closed.

## What looks good

- The fix correctly implements `aclose()` on the underlying transport layer.
- Tests cover the cancellation path in both `asyncio` and `trio` backends.
- Docstring update clearly explains the new behavior.
- No new public API surface — purely an implementation fix.

## Issues & suggestions

🟡 **Important** — `_iter_events` in `_streaming.py:142`: the `except BaseException` \
swallows `KeyboardInterrupt`. Consider catching `Exception` unless intentional.

🔵 **Minor** — `tests/test_streaming.py:88`: test helper `_make_mock_stream` is duplicated \
from an earlier test module. Extract to `tests/conftest.py`.

🔵 **Minor** — Type annotation for `cancel_scope` uses `Optional[...]` where `X | None` \
(Python 3.10+ syntax) would be consistent with the rest of the file.

## Overall verdict

**APPROVE** — The cancellation fix is correct and well-tested. Minor cleanup items \
can be addressed in a follow-up.
"""


def run_demo(pr_url: str = DEMO_PR_URL):
    print(f"\n{'='*60}")
    print("  PR Review Agent — End-to-End Demo")
    print(f"{'='*60}\n")

    print(f"Target PR: {pr_url}\n")

    # Step 1: Parse URL
    owner, repo, pr_number = parse_pr_url(pr_url)
    print(f"[1/5] Parsed: {owner}/{repo}#{pr_number}")

    # Step 2: Fetch metadata
    print("[2/5] Fetching PR metadata from GitHub...")
    try:
        meta = fetch_pr_metadata(owner, repo, pr_number)
        print(f"      Title   : {meta['title']}")
        print(f"      Author  : {meta['user']['login']}")
        print(f"      Branch  : {meta['head']['ref']} → {meta['base']['ref']}")
        print(f"      State   : {meta['state']}")
    except Exception as e:  # noqa: BLE001 - demo intentionally degrades gracefully on any fetch failure
        print(f"      [warn] Could not fetch metadata: {e}")
        meta = {"title": "(unavailable)", "user": {"login": "unknown"},
                "head": {"ref": "feature"}, "base": {"ref": "main"}, "state": "open"}

    # Step 3: Fetch diff
    print("[3/5] Fetching PR diff...")
    try:
        diff = fetch_pr_diff(owner, repo, pr_number)
        print(f"      Diff size: {len(diff):,} chars")
    except Exception as e:  # noqa: BLE001 - demo intentionally degrades gracefully on any fetch failure
        print(f"      [warn] Could not fetch diff: {e}")
        diff = "--- unavailable ---"

    # Step 4: Fetch file list
    print("[4/5] Fetching changed file list...")
    try:
        files = fetch_pr_files(owner, repo, pr_number)
        for f in files[:5]:
            print(f"      {f['status']:8} {f['filename']}  (+{f['additions']}/-{f['deletions']})")
        if len(files) > 5:
            print(f"      ... and {len(files)-5} more files")
    except Exception as e:  # noqa: BLE001 - demo intentionally degrades gracefully on any fetch failure
        print(f"      [warn] Could not fetch files: {e}")
        files = []

    # Step 5: Review with Claude (or demo mode)
    print("[5/5] Reviewing with Claude...")
    anthropic_key = os.environ.get("ANTHROPIC_API_KEY")
    if anthropic_key:
        from agent import review_with_claude
        review = review_with_claude(meta, diff, files)
    else:
        print("      [demo mode] No ANTHROPIC_API_KEY — using simulated review output.")
        print("      In production: set ANTHROPIC_API_KEY=sk-ant-... to use live Claude.")
        review = DEMO_REVIEW

    # Output
    print(f"\n{'─'*60}")
    print("REVIEW OUTPUT")
    print(f"{'─'*60}")
    print(review)
    print(f"{'─'*60}\n")

    comment_body = format_comment(review, pr_url)
    output = {
        "pr_url": pr_url,
        "pr_title": meta["title"],
        "review": review,
        "github_comment_preview": comment_body,
        "would_post_to": f"https://github.com/{owner}/{repo}/pull/{pr_number}",
        "live_claude": bool(anthropic_key),
    }

    with open("demo_output.json", "w") as f:
        json.dump(output, f, indent=2)
    print("Full output saved to: demo_output.json")
    print("\nTo run with live Claude + auto-post to GitHub:")
    print(f"  ANTHROPIC_API_KEY=sk-ant-... GITHUB_TOKEN=ghp_... python agent.py {pr_url}")
    print()
    return output


if __name__ == "__main__":
    pr_url = sys.argv[1] if len(sys.argv) > 1 else DEMO_PR_URL
    run_demo(pr_url)
