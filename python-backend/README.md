# Python Backend Test Project

This is the **Python developer test project** backend. It mirrors the Python backend's API and behavior using **FastAPI**.

## Stack

- Python 3.13 (works with 3.9+)
- FastAPI
- Uvicorn

## Project Structure

```
python-backend/
├── app/
│   ├── __init__.py
│   └── main.py          # FastAPI application
├── requirements.txt      # Python dependencies
└── README.md
```

## API Overview

The Python backend exposes the same read-only endpoints as the Python backend:

- `GET /health` – Health check
- `GET /api/users` – Get all users
- `GET /api/users/{id}` – Get a single user by ID
- `GET /api/tasks` – Get tasks, supports filters:
  - `GET /api/tasks?status=pending`
  - `GET /api/tasks?userId=1`
  - `GET /api/tasks?status=pending&userId=1`
- `GET /api/stats` – Aggregate statistics for users and tasks

Data is stored **in-memory** with a thread-safe `DataStore`, matching the Python backend's sample data and behavior.

## Running the Python Backend

From the repository root:

```bash
cd python-backend
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\\Scripts\\activate
pip install -r requirements.txt
python -m app.main
```

The backend will start on:

- `http://localhost:8080`

You can override the port with the `PORT` environment variable:

```bash
PORT=8081 python -m app.main
```

## Endpoints (Details)

### `GET /health`

- **Response**:
  ```json
  { "status": "ok", "message": "Python backend is running" }
  ```

### `GET /api/users`

- **Response**:
  ```json
  {
    "users": [ { "id": 1, "name": "John Doe", ... } ],
    "count": 3
  }
  ```

### `GET /api/users/{id}`

- Returns `404` if user is not found.

### `GET /api/tasks`

- Query params:
  - `status`: `"pending" | "in-progress" | "completed"`
  - `userId`: integer user ID

### `GET /api/stats`

- **Response**:
  ```json
  {
    "users": { "total": 3 },
    "tasks": {
      "total": 3,
      "pending": 1,
      "inProgress": 1,
      "completed": 1
    }
  }
  ```

## For Python Candidates

As a Python developer, you will primarily work in the `python-backend/` folder.

Typical test tasks (analogous to the Python test) would be:

- Implement `POST /api/users` – create user
- Implement `POST /api/tasks` – create task
- Implement `PUT /api/tasks/{id}` – update task
- Add structured request logging
- (Optionally) add persistence, validation middleware, etc.

Focus on writing clean, idiomatic Python with FastAPI best practices.

## Implemented Features

### Phase 2: Core Requirements

#### `POST /api/users`

Creates a new user.

- Validates all fields are present and non-empty
- Validates email format (must contain `@` and `.`)
- Returns `201` with the created user
- Returns `400` for invalid input

**Request:** `{"name": "Alice", "email": "alice@example.com", "role": "developer"}`

**Response (201):** `{"id": 4, "name": "Alice", "email": "alice@example.com", "role": "developer"}`

#### `POST /api/tasks`

Creates a new task.

- Validates `status` is one of: `pending`, `in-progress`, `completed`
- Validates `userId` exists
- Returns `201` with the created task

#### `PUT /api/tasks/{id}`

Partially updates an existing task.

- Supports partial updates (only send fields you want to change)
- Returns `404` if task not found
- Returns `400` for invalid `status` or non-existent `userId`

#### Request Logging

All requests are logged to console with method, path, status code, and response time:

```
2026-06-18 14:12:37,291 [INFO] GET /api/users 200 1.1ms
```

### Phase 3: Advanced Features

#### JSON Persistence

Data is persisted to `data.json` on every write operation. On startup, the server loads existing data from this file (if present), falling back to default seed data.

#### Enhanced Health Check

`GET /health` now returns uptime and data counts:

```json
{
  "status": "ok",
  "message": "Python backend is running",
  "uptime_seconds": 42.5,
  "users_count": 4,
  "tasks_count": 3
}
```

## Design Decisions

- **JSON file over database**: chosen for simplicity and zero external dependencies. For production, SQLite or PostgreSQL would be more appropriate.
- **Separate request models** (`UserCreate`, `TaskCreate`, `TaskUpdate`): keeps the API contract clean — clients never send an `id` field, the server always generates it.
- **`TaskUpdate` with all-optional fields**: enables partial updates without requiring the client to send the full task object.
- **Thread-safe writes**: `DataStore` uses `RLock` on all operations to prevent race conditions under concurrent requests.
- **Logging via middleware**: centralizes request logging in one place instead of repeating it in every endpoint.
