# FleetTrack — Complete Deployment Guide

## Database Info

| Mode | Database | When |
|------|----------|------|
| Local (your PC) | SQLite (auto, zero setup) | No DATABASE_URL set |
| Online (Render/cloud) | PostgreSQL (free) | DATABASE_URL env var set |

The app **auto-detects** which to use. No code changes needed.

---

## Option A — Host on Render.com (FREE, Recommended) ☁️

### Step 1: Push to GitHub
1. Create a free account at github.com
2. Create a new repository called `fleettrack`
3. Upload all files from this zip

### Step 2: Create Free PostgreSQL on Neon (free forever)
1. Go to https://neon.tech → Sign up free
2. Create a new project → name it `fleettrack`
3. Copy the **Connection String** (looks like `postgresql://...`)

### Step 3: Deploy on Render
1. Go to https://render.com → Sign up free
2. New → Web Service → Connect your GitHub repo
3. Settings:
   - **Build Command:** `cd backend && npm install`
   - **Start Command:** `node backend/server.js`
4. Add Environment Variable:
   - Key: `DATABASE_URL`
   - Value: paste the Neon connection string
5. Click **Deploy**
6. Your app is live at `https://fleettrack.onrender.com` 🎉

**Data persists forever** — PostgreSQL on Neon never deletes your data.

---

## Option B — Run Locally (Your Office PC) 💾

```bash
cd backend
npm install
node server.js
```
Open http://localhost:3001

SQLite database saved at `backend/data/fleettrack.db`
Data persists forever — only deleted manually.

---

## Face Recognition Tips

For best results (beard/glasses/cap):
- Register photo in **good lighting**, face clearly visible
- System uses SSD MobileNet — handles appearance changes well
- Threshold: 0.46 (lower = stricter, raise to 0.52 if too strict)

## Time Format
All times: **12-hour with AM/PM** e.g. `9:37:45 PM`  
Timezone: **IST (Asia/Kolkata)** automatically

## Night Shift
Login between **10:00 PM – 5:59 AM** = auto 🌙 Night Shift badge

## Admin Login
- Employee ID: `ADMIN-001`
- Password: `admin123`
