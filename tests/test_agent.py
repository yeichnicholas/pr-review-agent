"""Unit tests for pr-review-agent."""

import pytest

from agent import format_comment, parse_pr_url


class TestParsePrUrl:
    def test_valid_url(self):
        owner, repo, number = parse_pr_url("https://github.com/anthropics/anthropic-sdk-python/pull/42")
        assert owner == "anthropics"
        assert repo == "anthropic-sdk-python"
        assert number == 42

    def test_valid_url_with_trailing_slash(self):
        owner, repo, number = parse_pr_url("https://github.com/owner/repo/pull/1  ")
        assert owner == "owner"
        assert repo == "repo"
        assert number == 1

    def test_http_url(self):
        _owner, _repo, number = parse_pr_url("http://github.com/owner/repo/pull/99")
        assert number == 99

    def test_invalid_url_raises(self):
        with pytest.raises(ValueError):
            parse_pr_url("https://github.com/owner/repo")

    def test_non_github_url_raises(self):
        with pytest.raises(ValueError):
            parse_pr_url("https://gitlab.com/owner/repo/merge_requests/1")


class TestFormatComment:
    def test_contains_review_text(self):
        comment = format_comment("Great PR!", "https://github.com/o/r/pull/1")
        assert "Great PR!" in comment

    def test_contains_pr_url(self):
        url = "https://github.com/o/r/pull/1"
        comment = format_comment("review text", url)
        assert url in comment

    def test_contains_header(self):
        comment = format_comment("review", "https://github.com/o/r/pull/1")
        assert "AI Code Review" in comment
