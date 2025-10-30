# PR Review Bot

AI PR reviewer — paste a git diff and get instant code review with severity-ranked issues and fix suggestions.

## Problem

Code reviews are slow and inconsistent. Junior devs get minimal feedback; senior devs are bottlenecked. Teams need fast, structured, consistent code review at scale.

## Solution

Paste any git diff and get instant structured review:
- **Severity-ranked issues** — critical, high, medium, low
- **Security concerns** — vulnerabilities and risky patterns
- **Performance notes** — inefficiencies and optimization opportunities
- **Suggested fixes** — concrete code examples for each issue
- **File-by-file breakdown** — comments grouped by changed file

## Stack

- **Backend**: FastAPI + Anthropic Claude claude-opus-4-6
- **Frontend**: Single-file HTML/JS with Tailwind CSS

## Setup

```bash
pip install -r requirements.txt
cp .env.example .env
# Edit .env and add your ANTHROPIC_API_KEY
uvicorn src.api:app --reload
```

Then open http://localhost:8000

## API

`POST /api/review` — Review a git diff

```json
{
  "diff": "git diff output here...",
  "context": "Optional: describe what this PR does"
}
```

Returns structured review with issues grouped by file and severity.
