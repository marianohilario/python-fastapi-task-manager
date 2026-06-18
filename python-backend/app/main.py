from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Optional
from threading import RLock
import os
import logging
import time
import json
from pathlib import Path

DEFAULT_PORT = 8080


class User(BaseModel):
    id: int
    name: str
    email: str
    role: str


class Task(BaseModel):
    id: int
    title: str
    status: str
    userId: int


class UsersResponse(BaseModel):
    users: List[User]
    count: int


class TasksResponse(BaseModel):
    tasks: List[Task]
    count: int


class UsersStats(BaseModel):
    total: int


class TasksStats(BaseModel):
    total: int
    pending: int
    inProgress: int
    completed: int


class StatsResponse(BaseModel):
    users: UsersStats
    tasks: TasksStats


class HealthResponse(BaseModel):
    status: str
    message: str
    uptime_seconds: float
    users_count: int
    tasks_count: int


class UserCreate(BaseModel):
    name: str
    email: str
    role: str


class TaskCreate(BaseModel):
    title: str
    status: str
    userId: int


class TaskUpdate(BaseModel):
    title: Optional[str] = None
    status: Optional[str] = None
    userId: Optional[int] = None

VALID_STATUSES = {"pending", "in-progress", "completed"}

DATA_FILE = Path(__file__).parent.parent / "data.json"

class DataStore:
    def __init__(self) -> None:
        self._lock = RLock()
        self._users: List[User] = [
            User(id=1, name="John Doe", email="john@example.com", role="developer"),
            User(id=2, name="Jane Smith", email="jane@example.com", role="designer"),
            User(id=3, name="Bob Johnson", email="bob@example.com", role="manager"),
        ]
        self._tasks: List[Task] = [
            Task(id=1, title="Implement authentication", status="pending", userId=1),
            Task(id=2, title="Design user interface", status="in-progress", userId=2),
            Task(id=3, title="Review code changes", status="completed", userId=3),
        ]
        self._load()

    def get_users(self) -> List[User]:
        with self._lock:
            return list(self._users)

    def get_user_by_id(self, user_id: int) -> Optional[User]:
        with self._lock:
            for user in self._users:
                if user.id == user_id:
                    return user
        return None

    def get_tasks(self, status: str = "", user_id: str = "") -> List[Task]:
        with self._lock:
            filtered: List[Task] = []
            for task in self._tasks:
                match_status = not status or task.status == status
                match_user_id = True
                if user_id:
                    try:
                        uid = int(user_id)
                        match_user_id = task.userId == uid
                    except ValueError:
                        match_user_id = False
                if match_status and match_user_id:
                    filtered.append(task)
            return filtered

    def get_stats(self) -> StatsResponse:
        with self._lock:
            users_total = len(self._users)
            tasks_total = len(self._tasks)
            pending = in_progress = completed = 0
            for task in self._tasks:
                if task.status == "pending":
                    pending += 1
                elif task.status == "in-progress":
                    in_progress += 1
                elif task.status == "completed":
                    completed += 1

            return StatsResponse(
                users=UsersStats(total=users_total),
                tasks=TasksStats(
                    total=tasks_total,
                    pending=pending,
                    inProgress=in_progress,
                    completed=completed,
                ),
            )
    
    def _save(self) -> None:
        data = {
            "users": [u.model_dump() for u in self._users],
            "tasks": [t.model_dump() for t in self._tasks],
        }
        DATA_FILE.write_text(json.dumps(data, indent=2))
    
    def _load(self) -> None:
          if not DATA_FILE.exists():
              return
          data = json.loads(DATA_FILE.read_text())
          self._users = [User(**u) for u in data.get("users", [])]
          self._tasks = [Task(**t) for t in data.get("tasks", [])]
    
    def create_user(self, data: UserCreate) -> User:
        with self._lock:
            new_id = max((u.id for u in self._users), default=0) + 1
            user = User(id=new_id, name=data.name, email=data.email, role=data.role)
            self._users.append(user)
            self._save()
            return user
    
    def create_task(self, data: TaskCreate) -> Task:
        with self._lock:
            new_id = max((t.id for t in self._tasks), default=0) + 1
            task = Task(id=new_id, title=data.title, status=data.status, userId=data.userId)
            self._tasks.append(task)
            self._save()
            return task
    
    def update_task(self, task_id: int, data: TaskUpdate) -> Optional[Task]:
        with self._lock:
            for i, task in enumerate(self._tasks):
                if task.id == task_id:
                    updated = task.model_copy(update=data.model_dump(exclude_none=True))
                    self._tasks[i] = updated
                    self._save()
                    return updated
        return None


store = DataStore()
START_TIME = time.time()
logging.basicConfig(
      level=logging.INFO,
      format="%(asctime)s [%(levelname)s] %(message)s"
  )
logger = logging.getLogger("python_backend")
app = FastAPI(title="Python Backend Test Project")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def log_requests(request: Request, call_next):
    start = time.time()
    response = await call_next(request)
    duration = (time.time() - start) * 1000
    logger.info(f"{request.method} {request.url.path} {response.status_code} {duration:.1f}ms")
    return response


@app.get("/health", response_model=HealthResponse)
async def health() -> HealthResponse:
    return HealthResponse(
        status="ok",
        message="Python backend is running",
        uptime_seconds=round(time.time() - START_TIME, 2),
        users_count=len(store.get_users()),
        tasks_count=len(store.get_tasks()),
    )


@app.get("/api/users", response_model=UsersResponse)
async def get_users() -> UsersResponse:
    users = store.get_users()
    return UsersResponse(users=users, count=len(users))


@app.get("/api/users/{user_id}", response_model=User)
async def get_user_by_id(user_id: int) -> User:
    user = store.get_user_by_id(user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="User not found")
    return user


@app.get("/api/tasks", response_model=TasksResponse)
async def get_tasks(status: str = "", userId: str = "") -> TasksResponse:  # noqa: N803
    tasks = store.get_tasks(status=status, user_id=userId)
    return TasksResponse(tasks=tasks, count=len(tasks))


@app.get("/api/stats", response_model=StatsResponse)
async def get_stats() -> StatsResponse:
    return store.get_stats()


@app.post("/api/users", response_model=User, status_code=201)
async def post_user(data: UserCreate) -> User:
    if not data.name.strip() or not data.email.strip() or not data.role.strip():
        raise HTTPException(status_code=400, detail="name, email and role cannot be empty")
    if "@" not in data.email or "." not in data.email:
        raise HTTPException(status_code=400, detail="Invalid email format")
    return store.create_user(data)


@app.post("/api/tasks", response_model=Task, status_code=201)
async def post_task(data: TaskCreate) -> Task:
    if data.status not in VALID_STATUSES:
        raise HTTPException(
            status_code=400,
            detail=f"status must be one of: {', '.join(sorted(VALID_STATUSES))}"
        )
    if store.get_user_by_id(data.userId) is None:
        raise HTTPException(status_code=400, detail=f"userId {data.userId} does not exist")
    return store.create_task(data)


@app.put("/api/tasks/{task_id}", response_model=Task)
async def put_task(task_id: int, data: TaskUpdate) -> Task:
    if data.status is not None and data.status not in VALID_STATUSES:
        raise HTTPException(
            status_code=400,
            detail=f"status must be one of: {', '.join(sorted(VALID_STATUSES))}"
        )
    if data.userId is not None and store.get_user_by_id(data.userId) is None:
        raise HTTPException(status_code=400, detail=f"userId {data.userId} does not exist")
    task = store.update_task(task_id, data)
    if task is None:
        raise HTTPException(status_code=404, detail=f"Task {task_id} not found")
    return task


def get_port() -> int:
    
    port_str = os.getenv("PORT", str(DEFAULT_PORT))
    try:
        return int(port_str)
    except ValueError:
        return DEFAULT_PORT


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("app.main:app", host="0.0.0.0", port=get_port(), reload=False)
