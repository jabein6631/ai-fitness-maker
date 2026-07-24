"""
AI Fitness Maker Backend — FastAPI + MongoDB
============================================
Routes:
  GET    /                        — health check
  POST   /profiles                — upsert user profile (create or update)
  GET    /profiles/{name}         — fetch stored profile by name (case-insensitive)
  POST   /recommendations         — get fitness plan + upsert profile
  POST   /sessions                — create workout session
  PATCH  /sessions/{id}           — update session stats
  GET    /sessions/user/{name}    — fetch all sessions for a user (workout history)
  POST   /pose/analyze            — pose form feedback

MongoDB: fitness database
Collections: profiles, sessions
"""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, List
from pymongo import MongoClient, DESCENDING
from bson import ObjectId
from datetime import datetime
from dotenv import load_dotenv
import os
import re

load_dotenv()  # loads .env file in local dev; on Render env vars are set in the dashboard

# ── App ────────────────────────────────────────────────────────────────────────
app = FastAPI(title="AI Fitness Maker API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── MongoDB ────────────────────────────────────────────────────────────────────
MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017/")
client     = MongoClient(MONGO_URI)
db         = client["fitness"]        # database: fitness
profiles   = db["profiles"]           # collection: profiles
sessions   = db["sessions"]           # collection: sessions

# ── Schemas ────────────────────────────────────────────────────────────────────
class UserProfile(BaseModel):
    name:       str
    age:        int
    gender:     str
    height_cm:  float
    weight_kg:  float
    goal:       str

class SessionCreate(BaseModel):
    user_name:      str
    exercise_name:  str
    goal:           str

class SessionUpdate(BaseModel):
    reps_completed:     Optional[int] = 0
    correct_reps:       Optional[int] = 0
    wrong_pose_events:  Optional[int] = 0
    duration_seconds:   Optional[int] = 0

class PoseAnalyze(BaseModel):
    detector_id: str
    landmarks:   dict

# ── Helpers ────────────────────────────────────────────────────────────────────
def calc_bmi(w: float, h: float) -> float:
    return round(w / ((h / 100) ** 2), 1)

def bmi_cat(bmi: float) -> str:
    if bmi < 18.5: return "Underweight"
    if bmi < 25:   return "Healthy Weight"
    if bmi < 30:   return "Overweight"
    return "Obese"

RECS = {
    "lose": {
        "plan": "Calorie Deficit Plan",
        "daily_calories": 1600,
        "protein_g": 130,
        "cardio_minutes": 45,
        "tip": "Focus on HIIT cardio and reduce sugar intake."
    },
    "gain": {
        "plan": "Muscle Building Plan",
        "daily_calories": 2800,
        "protein_g": 180,
        "cardio_minutes": 20,
        "tip": "Progressive overload + 8hrs sleep = maximum gains."
    },
    "maintain": {
        "plan": "Maintenance & Toning Plan",
        "daily_calories": 2100,
        "protein_g": 150,
        "cardio_minutes": 30,
        "tip": "Mix strength training with cardio 5 days/week."
    }
}

# ── Routes ─────────────────────────────────────────────────────────────────────

@app.get("/")
def health():
    return {
        "status": "✅ AI Fitness Maker Backend Running",
        "database": "fitness",
        "collections": ["profiles", "sessions"],
        "port": 8000
    }

@app.post("/profiles")
def create_profile(data: UserProfile):
    bmi = calc_bmi(data.weight_kg, data.height_cm)
    # Always upsert by name (case-insensitive) so returning users update their profile
    profiles.update_one(
        {"name_lower": data.name.strip().lower()},
        {"$set": {
            "name":         data.name.strip(),
            "name_lower":   data.name.strip().lower(),
            "age":          data.age,
            "gender":       data.gender,
            "height_cm":    data.height_cm,
            "weight_kg":    data.weight_kg,
            "goal":         data.goal,
            "bmi":          bmi,
            "bmi_category": bmi_cat(bmi),
            "updated_at":   datetime.utcnow().isoformat()
        },
        "$setOnInsert": {
            "created_at": datetime.utcnow().isoformat()
        }},
        upsert=True
    )
    doc = profiles.find_one({"name_lower": data.name.strip().lower()})
    return {
        "profile_id":   str(doc["_id"]),
        "name":         data.name,
        "bmi":          bmi,
        "bmi_category": bmi_cat(bmi),
        "message":      f"Profile saved for {data.name}"
    }

@app.get("/profiles/{name}")
def get_profile(name: str):
    """Fetch a stored profile by name (case-insensitive). Returns 404 if not found."""
    doc = profiles.find_one({"name_lower": name.strip().lower()})
    if not doc:
        raise HTTPException(status_code=404, detail="Profile not found")
    doc["_id"] = str(doc["_id"])
    doc.pop("name_lower", None)
    return doc

@app.post("/recommendations")
def get_recommendations(data: UserProfile):
    bmi = calc_bmi(data.weight_kg, data.height_cm)
    rec = RECS.get(data.goal, RECS["maintain"])

    profiles.update_one(
        {"name_lower": data.name.strip().lower()},
        {"$set": {
            "last_recommendation": rec,
            "goal":       data.goal,
            "bmi":        bmi,
            "updated_at": datetime.utcnow().isoformat()
        }},
        upsert=True
    )

    return {
        "user":           data.name,
        "bmi":            bmi,
        "bmi_category":   bmi_cat(bmi),
        "goal":           data.goal,
        "recommendation": rec,
        "message":        "Recommendation generated"
    }

@app.post("/sessions")
def create_session(data: SessionCreate):
    doc = {
        "user_name":         data.user_name,
        "exercise_name":     data.exercise_name,
        "goal":              data.goal,
        "reps_completed":    0,
        "correct_reps":      0,
        "wrong_pose_events": 0,
        "duration_seconds":  0,
        "status":            "active",
        "started_at":        datetime.utcnow().isoformat(),
        "updated_at":        datetime.utcnow().isoformat()
    }
    result = sessions.insert_one(doc)
    return {
        "session_id":    str(result.inserted_id),
        "user_name":     data.user_name,
        "exercise_name": data.exercise_name,
        "message":       "Workout session started"
    }

@app.patch("/sessions/{session_id}")
def update_session(session_id: str, data: SessionUpdate):
    try:
        oid = ObjectId(session_id)
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid session ID")

    result = sessions.update_one(
        {"_id": oid},
        {"$set": {
            "reps_completed":    data.reps_completed,
            "correct_reps":      data.correct_reps,
            "wrong_pose_events": data.wrong_pose_events,
            "duration_seconds":  data.duration_seconds,
            "updated_at":        datetime.utcnow().isoformat()
        }}
    )
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Session not found")

    return {
        "message":    "Session updated",
        "session_id": session_id,
        "reps":       data.reps_completed
    }

@app.get("/sessions/user/{name}")
def get_user_sessions(name: str, limit: int = 100):
    """Fetch all workout sessions for a user, newest first."""
    docs = list(
        sessions.find(
            {"user_name": {"$regex": f"^{re.escape(name.strip())}$", "$options": "i"}},
            {"_id": 1, "exercise_name": 1, "reps_completed": 1, "correct_reps": 1,
             "wrong_pose_events": 1, "duration_seconds": 1, "goal": 1, "started_at": 1}
        ).sort("started_at", DESCENDING).limit(limit)
    )
    result = []
    for d in docs:
        result.append({
            "id":              str(d["_id"]),
            "exercise":        d.get("exercise_name", ""),
            "reps":            d.get("reps_completed", 0),
            "correct_reps":    d.get("correct_reps", 0),
            "wrong_poses":     d.get("wrong_pose_events", 0),
            "duration_sec":    d.get("duration_seconds", 0),
            "goal":            d.get("goal", ""),
            "date":            d.get("started_at", "")
        })
    return {"user": name, "sessions": result, "count": len(result)}

@app.post("/pose/analyze")
def analyze_pose(data: PoseAnalyze):
    angles = data.landmarks
    ex     = data.detector_id.lower()

    la = float(angles.get("left_arm",   angles.get("la", 160)))
    ra = float(angles.get("right_arm",  angles.get("ra", 160)))
    lk = float(angles.get("left_knee",  angles.get("lk", 160)))
    rk = float(angles.get("right_knee", angles.get("rk", 160)))

    feedback = "Good form!"
    is_wrong = False

    if ex == "pushup":
        avg = (la + ra) / 2
        if avg < 50:    feedback, is_wrong = "Go lower — arms not deep enough", True
        elif avg > 178: feedback, is_wrong = "Lock out arms fully at top",      True
        else:           feedback = "Perfect push-up form!"

    elif ex == "squat":
        avg = (lk + rk) / 2
        if avg > 120:   feedback, is_wrong = "Squat deeper — break 90°",  True
        elif avg < 60:  feedback, is_wrong = "Too deep — rise slightly",   True
        else:           feedback = "Great squat depth!"

    elif ex == "curl":
        avg = (la + ra) / 2
        if avg > 150:   feedback, is_wrong = "Curl the weight up more",   True
        elif avg < 30:  feedback = "Perfect curl — now lower slowly"
        else:           feedback = "Good curl form!"

    elif ex == "lunge":
        deep = min(lk, rk)
        if deep > 110:  feedback, is_wrong = "Lunge deeper — front knee at 90°", True
        else:           feedback = "Great lunge depth!"

    elif ex == "plank":
        feedback = "Hold steady — keep hips level!"

    elif ex in ("mclimber", "jumpjack"):
        feedback = "Keep the pace up — good form!"

    return {
        "feedback": feedback,
        "is_wrong": is_wrong,
        "exercise": ex,
        "angles":   {"left_arm": la, "right_arm": ra, "left_knee": lk, "right_knee": rk}
    }

if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv("PORT", 8000))
    uvicorn.run("main:app", host="0.0.0.0", port=port, reload=True)
