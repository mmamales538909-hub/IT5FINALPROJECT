# Study Session & Focus Tracker (IT5 Final Project)

A FastAPI CRUD web API with SQLite persistence and Python data processing for tracking study sessions, duration, and focus ratings.

## Project Files

- `main.py` — FastAPI application with CRUD endpoints and the JSON report endpoint.
- `database.py` — SQLite connection (`study_sessions.db`) and `init_db()` table setup.
- `models.py` — SQLAlchemy `StudySession` database model.
- `schemas.py` — Pydantic request/response schemas and validation rules.
- `reports.py` — Python data processing logic for summary statistics.
- `sample_data.json` — Sample study session records for Thunder Client testing.
- `seed_data.py` — Optional helper script to load `sample_data.json` into SQLite.
- `test_app.py` — Automated API tests covering CRUD, validation, persistence, and reports.

---

## 1. Setup & Installation

Clone the repository and enter the project folder:

```powershell
git clone https://github.com/mmamales538909-hub/IT5FINALPROJECT.git
cd IT5FINALPROJECT
```

Create a virtual environment and install dependencies:

```powershell
# Create virtual environment
python -m venv .venv

# Activate virtual environment (Windows PowerShell)
.\.venv\Scripts\Activate.ps1

# Install dependencies
pip install -r requirements.txt
```

> **Note for Windows:** If PowerShell blocks `Activate.ps1`, you can run commands directly with `.\.venv\Scripts\python.exe -m ...` (for example, `.\.venv\Scripts\python.exe -m pip install -r requirements.txt` and `.\.venv\Scripts\python.exe -m uvicorn main:app --reload`).

---

## 2. Database Setup

The app uses **SQLite** (`study_sessions.db`), so records persist across server restarts.

You can initialize the database table manually before running the server:

```powershell
python database.py
```

*(Tables are also created automatically whenever the FastAPI app starts.)*

### Optional: Load Sample Records

To populate the database with the 5 sample records from `sample_data.json`:

```powershell
python seed_data.py
```

---

## 3. Run the Application

```powershell
uvicorn main:app --reload
```

- API base URL: `http://127.0.0.1:8000`
- Interactive Swagger docs: `http://127.0.0.1:8000/docs`

---

## 4. API Endpoints

### CRUD Endpoints (`/sessions`)

| Operation | Method | Endpoint | Description |
| --- | --- | --- | --- |
| Create | `POST` | `/sessions` | Add a new study session record |
| Read all | `GET` | `/sessions` | List all records (optional `?subject=IT5`) |
| Read by ID | `GET` | `/sessions/{id}` | Retrieve one record by ID |
| Update | `PUT` | `/sessions/{id}` | Edit an existing record by ID |
| Delete | `DELETE` | `/sessions/{id}` | Remove a record by ID |

### Data Processing Report Endpoint

- `GET /reports/study-summary` — Calculates statistics from saved records in SQLite and returns JSON.
  - Optional query filters: `?subject=IT5`, `?start_date=2026-12-01`, `?end_date=2026-12-31`
  - **Calculated metrics:**
    - `total_sessions`
    - `total_minutes` and `total_hours`
    - `average_duration_minutes`
    - `average_focus_rating`
    - `longest_session_minutes` and `shortest_session_minutes`
    - `high_focus_count` (sessions with `focus_rating >= 4`)
    - `by_subject` breakdown (count, total minutes, averages, longest session, high focus count per subject)

---

## 5. Testing Guide in Thunder Client

### A. Test CRUD Operations
1. **Create (`POST http://127.0.0.1:8000/sessions`)**
   Send JSON body:
   ```json
   {
     "subject": "IT5",
     "topic": "FastAPI CRUD Endpoints",
     "duration_minutes": 60,
     "focus_rating": 4,
     "study_date": "2026-12-10"
   }
   ```
   Expected: `201 Created` with the created record and assigned `id`.

2. **List all (`GET http://127.0.0.1:8000/sessions`)**
   Expected: `200 OK` returning a JSON list of saved sessions.

3. **Get by ID (`GET http://127.0.0.1:8000/sessions/1`)**
   Expected: `200 OK` returning record `1`.

4. **Update (`PUT http://127.0.0.1:8000/sessions/1`)**
   Send updated JSON body:
   ```json
   {
     "subject": "IT5",
     "topic": "FastAPI CRUD & Reports",
     "duration_minutes": 90,
     "focus_rating": 5,
     "study_date": "2026-12-10"
   }
   ```
   Expected: `200 OK` with updated values.

5. **Delete (`DELETE http://127.0.0.1:8000/sessions/1`)**
   Expected: `204 No Content`.

### B. Check Validation & Error Responses
1. **Invalid focus rating (`POST /sessions`)**: Send `"focus_rating": 6` (valid range is `1–5`).
   Expected: `422 Unprocessable Entity` validation error.
2. **Invalid duration (`POST /sessions`)**: Send `"duration_minutes": 0` (valid range is `1–720`).
   Expected: `422 Unprocessable Entity` validation error.
3. **Missing record ID (`GET /sessions/9999`)**:
   Expected: `404 Not Found` with `"Study session with id 9999 was not found."`.

### C. Run Report, Update a Record, and Rerun Report
1. Add 3 records for `IT5` (for example, durations `60`, `90`, `45` and focus ratings `4`, `5`, `3`).
2. Call `GET http://127.0.0.1:8000/reports/study-summary?subject=IT5`.
   - `total_sessions`: `3`, `total_minutes`: `195`, `average_duration_minutes`: `65.0`, `average_focus_rating`: `4.0`, `high_focus_count`: `2`.
3. Update the third record using `PUT /sessions/{id}`: change `duration_minutes` from `45` to `75` and `focus_rating` from `3` to `5`.
4. Rerun `GET http://127.0.0.1:8000/reports/study-summary?subject=IT5`.
   - `total_minutes` updates to `225`, `average_duration_minutes` updates to `75.0`, `average_focus_rating` updates to `4.67`, and `high_focus_count` updates to `3`.

---

## 6. Run Automated Tests

```powershell
pytest -v
```
