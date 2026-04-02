# 🩸 BloodLink

A web platform that connects hospitals with nearby registered blood donors during emergencies — automatically, instantly, and without manual intervention.

---

## The Problem

Hospitals spend up to **1 hour** finding blood during emergencies by calling banks one by one. No automated system exists to locate the nearest willing donor by real-time GPS.

---

## How It Works

1. Hospital raises a blood request with blood type and GPS location
2. System finds the nearest matching donor using the **Haversine formula**
3. Donor receives an instant **email notification** with Accept / Decline links
4. Donor can also respond directly from their **dashboard**
5. If no response in **5 minutes**, system automatically contacts the next nearest donor
6. Hospital sees live match status and donor location on a map

---

## Tech Stack

| | |
|---|---|
| Backend | FastAPI + Python |
| Database | SQLite + SQLAlchemy |
| Frontend | HTML + CSS + JavaScript |
| Maps | Leaflet.js + OpenStreetMap |
| Notifications | Gmail SMTP |
| Algorithm | Haversine Formula |

---

## Setup

```bash
# Install dependencies
pip install fastapi uvicorn sqlalchemy pydantic aiofiles python-dotenv

# Add credentials — create backend/.env
EMAIL_ADDRESS=your_gmail@gmail.com
EMAIL_PASSWORD=your_app_password

# Run
cd backend
uvicorn main:app --reload
```

Open `http://localhost:8000/home`

---

## Pages

| Page | URL |
|---|---|
| Home | `/home` |
| Donor Registration | `/donor` |
| Donor Dashboard | `/dashboard` |
| Hospital Portal | `/hospital` |
| API Docs | `/docs` |

---


