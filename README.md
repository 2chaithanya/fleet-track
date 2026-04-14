# FleetTrack — Face Attendance System (Upgraded)

## What's New in This Version

| Feature | Details |
|---------|---------|
| ⏰ **24hr clock with AM/PM** | Times shown as `21:37:45 PM` — always correct IST |
| 🌙 **Night shift detection** | Login between 22:00–05:59 = auto Night Shift badge |
| 👤 **One login per day** | Each driver can only clock in once per day |
| 💾 **Driver data forever** | Never auto-deleted, manual delete only |
| 📅 **3-month attendance purge** | Old attendance auto-deleted after 90 days daily |
| 🎭 **Better face recognition** | SSD MobileNet handles beard, glasses, cap |
| ☁️ **Render-ready** | `render.yaml` included for persistent disk deployment |

## Quick Start (Local)

```bash
cd backend
npm install
node server.js
# Open http://localhost:3001
```

## Deploy to Render

1. Push this project to GitHub
2. Go to https://render.com → New Web Service
3. Connect your repo
4. Render auto-detects `render.yaml` — click Deploy
5. A **1GB persistent disk** is mounted at `/data` — data survives every redeploy

## Time Format

All times are stored and displayed as **24-hour with AM/PM**:
- `08:43:42 AM` → morning
- `14:48:36 PM` → afternoon  
- `21:37:45 PM` → night

## Night Shift Rules

A shift is marked 🌙 **Night Shift** when:
- Login time is between **22:00 and 05:59**
- OR the shift crosses midnight (logout date ≠ login date)

## One Login Per Day

- Each driver can clock in **once per day** only
- If they try to clock in again, they get a clear error message
- Admin can delete a record manually if correction is needed

## Face Recognition Tips

For best recognition (especially with beard/glasses/cap):
- Register photo **without** accessories first (most accurate)
- System uses **SSD MobileNet** — handles appearance changes well
- Ensure good lighting when scanning
- Look directly at camera

## Admin Login

- **Employee ID:** `ADMIN-001`
- **Password:** `admin123`
