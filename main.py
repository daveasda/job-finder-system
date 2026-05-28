import os
from datetime import datetime

import requests
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from sqlalchemy import text

from db import SessionLocal, init_db
from engine import calculate_trust_score
from models import Activity, ExperienceLevel, Skill, User, UserRole


app = FastAPI()

GITHUB_EVENTS_URL = "https://api.github.com/users/{username}/events"


class GithubAnalyzeRequest(BaseModel):
    username: str
    skill_name: str
    base_score: int = 40
    experience_level: ExperienceLevel = ExperienceLevel.BEGINNER


@app.on_event("startup")
def on_startup():
    init_db()


@app.get("/")
def hello_world():
    return {"message": "Hello World"}


@app.get("/health/db")
def db_health():
    db = SessionLocal()
    try:
        db.execute(text("SELECT 1"))
        return {"database": "connected"}
    finally:
        db.close()


@app.post("/analyze/github")
def analyze_github(payload: GithubAnalyzeRequest):
    token = os.getenv("GITHUB_TOKEN")
    headers = {
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"

    try:
        response = requests.get(
            GITHUB_EVENTS_URL.format(username=payload.username),
            headers=headers,
            timeout=15,
        )
    except requests.RequestException as exc:
        raise HTTPException(
            status_code=502, detail=f"GitHub API request failed: {exc}"
        ) from exc

    if response.status_code == 404:
        raise HTTPException(status_code=404, detail="GitHub username not found")

    if response.status_code == 403:
        remaining = response.headers.get("X-RateLimit-Remaining")
        if remaining == "0":
            raise HTTPException(
                status_code=429,
                detail="GitHub rate limit exceeded. Add GITHUB_TOKEN and retry.",
            )
        raise HTTPException(status_code=403, detail="GitHub API access forbidden")

    if response.status_code >= 400:
        raise HTTPException(
            status_code=502,
            detail=f"GitHub API returned status {response.status_code}",
        )

    events = response.json()
    push_event = next((event for event in events if event.get("type") == "PushEvent"), None)
    if not push_event:
        raise HTTPException(
            status_code=404,
            detail="No PushEvent found for this user in recent events",
        )

    created_at_raw = push_event.get("created_at")
    if not created_at_raw:
        raise HTTPException(
            status_code=502,
            detail="PushEvent missing created_at field",
        )

    try:
        commit_datetime = datetime.fromisoformat(created_at_raw.replace("Z", "+00:00"))
    except ValueError as exc:
        raise HTTPException(
            status_code=502,
            detail=f"Invalid timestamp format from GitHub: {created_at_raw}",
        ) from exc

    trust_score = calculate_trust_score(
        base_score=payload.base_score,
        last_activity_date=commit_datetime,
    )

    db = SessionLocal()
    try:
        # This keeps schema constraints intact by creating a local user record per GitHub username.
        synthetic_email = f"{payload.username}@github.local"
        user = db.query(User).filter(User.email == synthetic_email).first()
        if not user:
            user = User(
                email=synthetic_email,
                password_hash="github-oauth-placeholder",
                role=UserRole.DEV,
            )
            db.add(user)
            db.flush()

        skill = (
            db.query(Skill)
            .filter(Skill.user_id == user.id, Skill.name == payload.skill_name)
            .first()
        )
        if not skill:
            skill = Skill(
                user_id=user.id,
                name=payload.skill_name,
                experience_level=payload.experience_level,
                base_score=payload.base_score,
            )
            db.add(skill)
            db.flush()
        else:
            # Persist latest analyzed score in base_score for now.
            skill.base_score = int(round(trust_score))
            skill.experience_level = payload.experience_level

        activity = Activity(
            skill_id=skill.id,
            timestamp=commit_datetime.replace(tzinfo=None),
            activity_type="github_commit",
        )
        db.add(activity)
        db.commit()

        return {
            "username": payload.username,
            "skill_name": payload.skill_name,
            "last_push_event_at": created_at_raw,
            "trust_score": trust_score,
        }
    finally:
        db.close()
