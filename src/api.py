"""
FastAPI application for PR Review Bot.
Serves the frontend and exposes diff review API.
"""

from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, field_validator

from .reviewer import review_diff

app = FastAPI(
    title="PR Review Bot API",
    description="AI PR reviewer — paste a git diff and get instant structured code review",
    version="1.0.0"
)

frontend_dir = Path(__file__).parent.parent / "frontend"
if frontend_dir.exists():
    app.mount("/static", StaticFiles(directory=str(frontend_dir)), name="static")


class ReviewRequest(BaseModel):
    diff: str
    context: str = ""

    @field_validator("diff")
    @classmethod
    def diff_must_not_be_empty(cls, v: str) -> str:
        if not v or len(v.strip()) < 20:
            raise ValueError("Diff must be at least 20 characters")
        return v.strip()


class Issue(BaseModel):
    file: str
    line_hint: str
    severity: str
    category: str
    title: str
    description: str
    suggested_fix: str


class ReviewResponse(BaseModel):
    summary: str
    overall_verdict: str
    changed_files: list[str]
    diff_truncated: bool
    issues: list[Issue]
    security_concerns: list[str]
    performance_notes: list[str]
    positive_observations: list[str]
    test_coverage_note: str


@app.get("/")
async def serve_frontend():
    index_path = frontend_dir / "index.html"
    if index_path.exists():
        return FileResponse(str(index_path))
    return {"message": "PR Review Bot API running. Frontend not found."}


@app.post("/api/review", response_model=ReviewResponse)
async def review_pr(request: ReviewRequest):
    """
    Review a git diff and return structured code review with severity-ranked issues.
    """
    try:
        result = review_diff(request.diff, request.context)
        return ReviewResponse(**result)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Review failed: {str(e)}")


@app.get("/health")
async def health_check():
    return {"status": "healthy", "service": "pr-review-bot"}
