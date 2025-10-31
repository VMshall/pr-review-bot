"""
PR diff reviewer powered by Claude.
Parses git diffs, extracts changed files, and produces structured code review.
"""

import json
import os
import re
from typing import Any

import anthropic
from dotenv import load_dotenv

load_dotenv()

client = anthropic.Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))

REVIEWER_SYSTEM_PROMPT = """You are a senior staff engineer conducting a thorough code review.
You have 15+ years of experience across multiple languages and paradigms.

Your reviews are:
- Specific: Reference exact line numbers and code patterns
- Actionable: Every issue includes a concrete fix
- Prioritized: Severity levels reflect actual risk to production
- Constructive: Balance critique with recognition of good patterns
- Security-conscious: Always flag injection risks, auth issues, data exposure
- Performance-aware: Identify O(n²) loops, N+1 queries, unnecessary allocations

Severity levels:
- critical: Security vulnerabilities, data loss risks, crashes in production
- high: Logic bugs, significant performance issues, broken error handling
- medium: Code quality, maintainability, non-idiomatic patterns
- low: Style, naming, minor improvements"""


def extract_changed_files(diff: str) -> list[str]:
    """Extract list of changed files from git diff output."""
    files = []
    for line in diff.split("\n"):
        if line.startswith("diff --git"):
            # Extract filename: "diff --git a/foo.py b/foo.py"
            match = re.search(r"b/(.+)$", line)
            if match:
                files.append(match.group(1))
    return files


def review_diff(diff: str, context: str = "") -> dict[str, Any]:
    """
    Review a git diff and return structured code review.

    Args:
        diff: Raw git diff output
        context: Optional description of what the PR does

    Returns:
        Structured review with issues grouped by severity and file
    """
    if not diff or len(diff.strip()) < 20:
        raise ValueError("Diff is too short or empty for meaningful review")

    changed_files = extract_changed_files(diff)

    # Truncate very large diffs
    max_chars = 12000
    diff_truncated = False
    if len(diff) > max_chars:
        diff = diff[:max_chars] + "\n\n[... diff truncated for length ...]"
        diff_truncated = True

    context_section = f"\nPR Context: {context}" if context else ""
    files_section = f"\nChanged files: {', '.join(changed_files)}" if changed_files else ""

    prompt = f"""Review this git diff and provide a structured code review.
{context_section}{files_section}

GIT DIFF:
{diff}

Return ONLY valid JSON with this exact structure:
{{
  "summary": "string - 2-3 sentence overall assessment of the diff quality and main concerns",
  "overall_verdict": "string - one of: approve, approve_with_suggestions, request_changes, block",
  "issues": [
    {{
      "file": "string - filename (use 'general' if not file-specific)",
      "line_hint": "string - approximate location like 'line 42' or 'function foo()' or 'general'",
      "severity": "string - one of: critical, high, medium, low",
      "category": "string - one of: security, performance, correctness, maintainability, style",
      "title": "string - short issue title",
      "description": "string - specific explanation of the problem",
      "suggested_fix": "string - concrete fix description or code snippet"
    }}
  ],
  "security_concerns": ["string - list of specific security observations"],
  "performance_notes": ["string - list of performance observations"],
  "positive_observations": ["string - things done well in this diff"],
  "test_coverage_note": "string - assessment of test coverage in the diff"
}}

Sort issues by severity (critical first). Be specific and reference actual code from the diff."""

    message = client.messages.create(
        model="claude-opus-4-6",
        max_tokens=3500,
        system=REVIEWER_SYSTEM_PROMPT,
        messages=[{"role": "user", "content": prompt}]
    )

    response_text = message.content[0].text.strip()
    if response_text.startswith("```"):
        lines = response_text.split("\n")
        response_text = "\n".join(lines[1:-1])

    result = json.loads(response_text)

    # Normalize issues
    issues = []
    for issue in result.get("issues", []):
        issues.append({
            "file": issue.get("file", "general"),
            "line_hint": issue.get("line_hint", "general"),
            "severity": issue.get("severity", "medium"),
            "category": issue.get("category", "correctness"),
            "title": issue.get("title", ""),
            "description": issue.get("description", ""),
            "suggested_fix": issue.get("suggested_fix", "")
        })

    # Sort by severity
    severity_order = {"critical": 0, "high": 1, "medium": 2, "low": 3}
    issues.sort(key=lambda x: severity_order.get(x["severity"], 99))

    return {
        "summary": result.get("summary", ""),
        "overall_verdict": result.get("overall_verdict", "approve_with_suggestions"),
        "changed_files": changed_files,
        "diff_truncated": diff_truncated,
        "issues": issues,
        "security_concerns": result.get("security_concerns", []),
        "performance_notes": result.get("performance_notes", []),
        "positive_observations": result.get("positive_observations", []),
        "test_coverage_note": result.get("test_coverage_note", "")
    }
