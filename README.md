# 💪 AI Fitness Maker

A full-stack AI-powered fitness app with:
- **Personalized meal + workout plans** based on BMI & goal
- **AI Pose Detection** using MediaPipe (rep counting, form feedback)
- **Workout Tracker** with history, weekly charts, and session stats
- **Returning user recognition** — auto-fills profile on next visit
- **Google Sign-In** support
- **FastAPI backend** + **MongoDB** for persistent data

---

## 🚀 Deploy on Render (One Click)

[![Deploy to Render](https://render.com/images/deploy-to-render-button.svg)](https://render.com/deploy)

### Manual deploy steps:

1. Fork this repo on GitHub
2. Go to [render.com](https://render.com) → New → **Blueprint**
3. Connect your forked repo
4. Render will detect `render.yaml` and create both services automatically
5. In the **ai-fitness-maker-api** service → Environment → add:
   - `MONGO_URI` = your MongoDB Atlas connection string

---

## 🏃 Run Locally

### Backend
```bash
cd ai-fitness-maker
pip install -r requirements.txt
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

### Frontend
```bash
python -m http.server 5500
```

Open: `http://localhost:5500/ai_fitness_maker.html`

---

## ⚙️ Environment Variables

| Variable | Description | Example |
|----------|-------------|---------|
| `MONGO_URI` | MongoDB connection string | `mongodb+srv://user:pass@cluster.mongodb.net/fitness` |
| `PORT` | Port (auto-set by Render) | `8000` |

Copy `.env.example` to `.env` for local development.

---

## 🗂️ Project Structure

```
ai-fitness-maker/
├── main.py              # FastAPI backend
├── requirements.txt     # Python dependencies
├── render.yaml          # Render deployment config
├── ai_fitness_maker.html  # Full frontend (single file)
├── .env.example         # Environment variable template
└── README.md
```

---

## 📡 API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/` | Health check |
| POST | `/profiles` | Create/update user profile |
| GET | `/profiles/{name}` | Get stored profile (returning user) |
| POST | `/recommendations` | Get personalized fitness plan |
| POST | `/sessions` | Start workout session |
| PATCH | `/sessions/{id}` | Update session stats |
| GET | `/sessions/user/{name}` | Get full workout history |
| POST | `/pose/analyze` | AI form feedback |

---

## 🔑 Google Sign-In Setup

1. Go to [console.cloud.google.com](https://console.cloud.google.com)
2. Create a project → APIs & Services → Credentials
3. Create OAuth 2.0 Client ID → Web application
4. Add your frontend URL to **Authorized JavaScript origins**
5. Paste the Client ID in `ai_fitness_maker.html`:
   ```js
   const GOOGLE_CLIENT_ID = 'your-client-id.apps.googleusercontent.com';
   ```

---

## 🛠️ Tech Stack

- **Frontend:** Vanilla HTML/CSS/JS, MediaPipe Pose
- **Backend:** FastAPI (Python)
- **Database:** MongoDB
- **Deployment:** Render (free tier)
- **Auth:** Google Identity Services (optional)
