from fastapi import FastAPI, Request, Form, HTTPException, Depends, status
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.security import HTTPBasic, HTTPBasicCredentials
import uvicorn
from pathlib import Path
import sqlite3
import hashlib
from datetime import datetime, timedelta
from typing import Optional, List, Dict

app = FastAPI()
security = HTTPBasic()

static_dir = Path(__file__).parent / "static"
static_dir.mkdir(exist_ok=True)
app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")

templates_dir = Path(__file__).parent / "templates"
templates_dir.mkdir(exist_ok=True)
templates = Jinja2Templates(directory=str(templates_dir))

db_path = Path(__file__).parent / "todos_advanced.db"
sessions = {}


def init_advanced_db():
    conn = sqlite3.connect(str(db_path))
    cursor = conn.cursor()

    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """
    )

    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS todos_advanced (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            text TEXT NOT NULL,
            done BOOLEAN DEFAULT 0,
            priority INTEGER DEFAULT 0,
            category TEXT,
            tags TEXT,
            due_date TIMESTAMP,
            recurring TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users (id)
        )
    """
    )

    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS activity_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            action TEXT NOT NULL,
            details TEXT,
            timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users (id)
        )
    """
    )

    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS categories (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            name TEXT NOT NULL,
            color TEXT DEFAULT '#667eea',
            icon TEXT DEFAULT '📁',
            UNIQUE(user_id, name),
            FOREIGN KEY (user_id) REFERENCES users (id)
        )
    """
    )

    conn.commit()
    conn.close()


def create_user(username: str, password: str) -> Optional[int]:
    conn = sqlite3.connect(str(db_path))
    cursor = conn.cursor()

    password_hash = hashlib.sha256(password.encode()).hexdigest()

    try:
        cursor.execute(
            "INSERT INTO users (username, password_hash) VALUES (?, ?)",
            (username, password_hash),
        )
        conn.commit()
        user_id = cursor.lastrowid

        default_categories = [
            ("Personal", "#667eea", "👤"),
            ("Work", "#ff6b6b", "💼"),
            ("Shopping", "#48dbfb", "🛒"),
            ("Health", "#00d2d3", "💪"),
            ("Learning", "#feca57", "📚"),
        ]

        for name, color, icon in default_categories:
            cursor.execute(
                "INSERT INTO categories (user_id, name, color, icon) VALUES (?, ?, ?, ?)",
                (user_id, name, color, icon),
            )

        conn.commit()
        conn.close()
        return user_id
    except sqlite3.IntegrityError:
        conn.close()
        return None


def authenticate_user(username: str, password: str) -> Optional[int]:
    conn = sqlite3.connect(str(db_path))
    cursor = conn.cursor()

    password_hash = hashlib.sha256(password.encode()).hexdigest()

    cursor.execute(
        "SELECT id FROM users WHERE username = ? AND password_hash = ?",
        (username, password_hash),
    )
    result = cursor.fetchone()
    conn.close()

    return result[0] if result else None


def get_current_user(credentials: HTTPBasicCredentials = Depends(security)) -> int:
    user_id = authenticate_user(credentials.username, credentials.password)
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials",
            headers={"WWW-Authenticate": "Basic"},
        )
    return user_id


def log_activity(user_id: int, action: str, details: str = None):
    conn = sqlite3.connect(str(db_path))
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO activity_log (user_id, action, details) VALUES (?, ?, ?)",
        (user_id, action, details),
    )
    conn.commit()
    conn.close()


def get_user_todos(user_id: int) -> List[Dict]:
    conn = sqlite3.connect(str(db_path))
    cursor = conn.cursor()
    cursor.execute(
        """SELECT id, text, done, priority, category, tags, due_date, recurring, created_at 
           FROM todos_advanced 
           WHERE user_id = ? 
           ORDER BY done ASC, priority DESC, due_date ASC NULLS LAST, id DESC""",
        (user_id,),
    )
    rows = cursor.fetchall()
    conn.close()

    todos = []
    for row in rows:
        todo = {
            "id": row[0],
            "text": row[1],
            "done": bool(row[2]),
            "priority": row[3],
            "category": row[4],
            "tags": row[5].split(",") if row[5] else [],
            "due_date": row[6],
            "recurring": row[7],
            "created_at": row[8],
        }

        if todo["due_date"]:
            due_dt = datetime.fromisoformat(todo["due_date"])
            todo["due_date_formatted"] = due_dt.strftime("%b %d, %Y")
            todo["is_overdue"] = due_dt < datetime.now() and not todo["done"]
        else:
            todo["due_date_formatted"] = None
            todo["is_overdue"] = False

        todos.append(todo)

    return todos


def get_user_categories(user_id: int) -> List[Dict]:
    conn = sqlite3.connect(str(db_path))
    cursor = conn.cursor()
    cursor.execute(
        "SELECT id, name, color, icon FROM categories WHERE user_id = ?", (user_id,)
    )
    rows = cursor.fetchall()
    conn.close()

    return [
        {"id": row[0], "name": row[1], "color": row[2], "icon": row[3]} for row in rows
    ]


def get_user_stats(user_id: int) -> Dict:
    conn = sqlite3.connect(str(db_path))
    cursor = conn.cursor()

    cursor.execute(
        """SELECT 
           COUNT(*) as total,
           SUM(CASE WHEN done = 1 THEN 1 ELSE 0 END) as completed,
           SUM(CASE WHEN priority = 2 THEN 1 ELSE 0 END) as high_priority,
           SUM(CASE WHEN due_date < datetime('now') AND done = 0 THEN 1 ELSE 0 END) as overdue
           FROM todos_advanced WHERE user_id = ?""",
        (user_id,),
    )
    row = cursor.fetchone()

    cursor.execute(
        "SELECT COUNT(DISTINCT category) FROM todos_advanced WHERE user_id = ? AND category IS NOT NULL",
        (user_id,),
    )
    categories_used = cursor.fetchone()[0]

    conn.close()

    return {
        "total": row[0] or 0,
        "completed": row[1] or 0,
        "high_priority": row[2] or 0,
        "overdue": row[3] or 0,
        "categories_used": categories_used or 0,
        "completion_rate": round((row[1] or 0) / (row[0] or 1) * 100, 1),
    }


def get_activity_history(user_id: int, limit: int = 20) -> List[Dict]:
    conn = sqlite3.connect(str(db_path))
    cursor = conn.cursor()
    cursor.execute(
        """SELECT action, details, timestamp 
           FROM activity_log 
           WHERE user_id = ? 
           ORDER BY timestamp DESC 
           LIMIT ?""",
        (user_id, limit),
    )
    rows = cursor.fetchall()
    conn.close()

    return [{"action": row[0], "details": row[1], "timestamp": row[2]} for row in rows]


def parse_due_date(date_str: str) -> Optional[datetime]:
    if not date_str:
        return None

    date_str_lower = date_str.lower()
    now = datetime.now()

    if date_str_lower == "today":
        return now.replace(hour=23, minute=59, second=59)
    elif date_str_lower == "tomorrow":
        return (now + timedelta(days=1)).replace(hour=23, minute=59, second=59)
    elif date_str_lower == "next week":
        return (now + timedelta(weeks=1)).replace(hour=23, minute=59, second=59)
    else:
        try:
            return datetime.strptime(date_str, "%Y-%m-%d")
        except ValueError:
            return None


def process_recurring_todos(user_id: int):
    conn = sqlite3.connect(str(db_path))
    cursor = conn.cursor()

    cursor.execute(
        """SELECT id, text, priority, category, tags, due_date, recurring 
           FROM todos_advanced 
           WHERE user_id = ? AND done = 1 AND recurring IS NOT NULL""",
        (user_id,),
    )
    completed_recurring = cursor.fetchall()

    for todo in completed_recurring:
        if todo[6] == "daily":
            new_due = datetime.now() + timedelta(days=1)
        elif todo[6] == "weekly":
            new_due = datetime.now() + timedelta(weeks=1)
        elif todo[6] == "monthly":
            new_due = datetime.now() + timedelta(days=30)
        else:
            continue

        cursor.execute(
            """INSERT INTO todos_advanced (user_id, text, priority, category, tags, due_date, recurring)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (user_id, todo[1], todo[2], todo[3], todo[4], new_due.isoformat(), todo[6]),
        )

        cursor.execute("DELETE FROM todos_advanced WHERE id = ?", (todo[0],))

    conn.commit()
    conn.close()


init_advanced_db()


@app.on_event("startup")
async def startup_event():
    demo_id = create_user("demo", "demo123")
    if demo_id:
        conn = sqlite3.connect(str(db_path))
        cursor = conn.cursor()
        cursor.execute(
            """INSERT INTO todos_advanced (user_id, text, priority, category, due_date) 
               VALUES (?, ?, ?, ?, ?)""",
            (
                demo_id,
                "Try the drag and drop feature",
                2,
                "Personal",
                datetime.now().isoformat(),
            ),
        )
        cursor.execute(
            """INSERT INTO todos_advanced (user_id, text, priority, category, recurring) 
               VALUES (?, ?, ?, ?, ?)""",
            (demo_id, "Daily standup meeting", 1, "Work", "daily"),
        )
        conn.commit()
        conn.close()


@app.get("/", response_class=HTMLResponse)
async def home_advanced(request: Request):
    return templates.TemplateResponse("login.html", {"request": request})


@app.post("/signup", response_class=HTMLResponse)
async def signup(
    request: Request, username: str = Form(...), password: str = Form(...)
):
    user_id = create_user(username, password)

    if user_id:
        return RedirectResponse(url="/dashboard", status_code=303)
    else:
        return templates.TemplateResponse(
            "login.html", {"request": request, "error": "Username already exists"}
        )


@app.post("/login", response_class=HTMLResponse)
async def login(request: Request, username: str = Form(...), password: str = Form(...)):
    user_id = authenticate_user(username, password)

    if user_id:
        return RedirectResponse(url="/dashboard", status_code=303)
    else:
        return templates.TemplateResponse(
            "login.html", {"request": request, "error": "Invalid username or password"}
        )


@app.get("/dashboard", response_class=HTMLResponse)
async def dashboard(request: Request, user_id: int = Depends(get_current_user)):
    process_recurring_todos(user_id)
    todos = get_user_todos(user_id)
    categories = get_user_categories(user_id)
    stats = get_user_stats(user_id)

    return templates.TemplateResponse(
        "dashboard.html",
        {"request": request, "todos": todos, "categories": categories, "stats": stats},
    )


@app.post("/api/todo", response_class=JSONResponse)
async def create_todo_api(
    text: str = Form(...),
    priority: int = Form(0),
    category: Optional[str] = Form(None),
    tags: Optional[str] = Form(None),
    due_date: Optional[str] = Form(None),
    recurring: Optional[str] = Form(None),
    user_id: int = Depends(get_current_user),
):
    conn = sqlite3.connect(str(db_path))
    cursor = conn.cursor()

    due_dt = parse_due_date(due_date) if due_date else None

    cursor.execute(
        """INSERT INTO todos_advanced (user_id, text, priority, category, tags, due_date, recurring)
           VALUES (?, ?, ?, ?, ?, ?, ?)""",
        (
            user_id,
            text,
            priority,
            category,
            tags,
            due_dt.isoformat() if due_dt else None,
            recurring,
        ),
    )

    todo_id = cursor.lastrowid
    conn.commit()
    conn.close()

    log_activity(user_id, "created_todo", f"Created: {text}")

    return JSONResponse({"id": todo_id, "status": "created"})


@app.get("/api/todos", response_class=JSONResponse)
async def get_todos_api(user_id: int = Depends(get_current_user)):
    todos = get_user_todos(user_id)
    return JSONResponse(todos)


@app.get("/api/stats", response_class=JSONResponse)
async def get_stats_api(user_id: int = Depends(get_current_user)):
    stats = get_user_stats(user_id)
    return JSONResponse(stats)


@app.get("/api/activity", response_class=HTMLResponse)
async def get_activity(user_id: int = Depends(get_current_user)):
    activities = get_activity_history(user_id)
    html = "<ul>"
    for activity in activities[:10]:
        html += f"<li>{activity['action']}: {activity['details'] or ''}</li>"
    html += "</ul>"
    return HTMLResponse(html)


@app.get("/api/analytics", response_class=JSONResponse)
async def get_analytics(user_id: int = Depends(get_current_user)):
    conn = sqlite3.connect(str(db_path))
    cursor = conn.cursor()

    cursor.execute(
        """SELECT DATE(created_at) as date, COUNT(*) as count
           FROM todos_advanced
           WHERE user_id = ? AND created_at >= date('now', '-30 days')
           GROUP BY DATE(created_at)
           ORDER BY date""",
        (user_id,),
    )
    daily_created = cursor.fetchall()

    cursor.execute(
        """SELECT DATE(updated_at) as date, COUNT(*) as count
           FROM todos_advanced
           WHERE user_id = ? AND done = 1 AND updated_at >= date('now', '-30 days')
           GROUP BY DATE(updated_at)
           ORDER BY date""",
        (user_id,),
    )
    daily_completed = cursor.fetchall()

    cursor.execute(
        """SELECT category, COUNT(*) as count
           FROM todos_advanced
           WHERE user_id = ? AND category IS NOT NULL
           GROUP BY category
           ORDER BY count DESC""",
        (user_id,),
    )
    category_distribution = cursor.fetchall()

    cursor.execute(
        """SELECT priority, COUNT(*) as count
           FROM todos_advanced
           WHERE user_id = ?
           GROUP BY priority""",
        (user_id,),
    )
    priority_distribution = cursor.fetchall()

    conn.close()

    return JSONResponse(
        {
            "daily_created": [
                {"date": row[0], "count": row[1]} for row in daily_created
            ],
            "daily_completed": [
                {"date": row[0], "count": row[1]} for row in daily_completed
            ],
            "category_distribution": [
                {"category": row[0], "count": row[1]} for row in category_distribution
            ],
            "priority_distribution": [
                {"priority": row[0], "count": row[1]} for row in priority_distribution
            ],
        }
    )


@app.put("/api/todo/{todo_id}/reorder")
async def reorder_todo(
    todo_id: int,
    new_position: int = Form(...),
    user_id: int = Depends(get_current_user),
):
    conn = sqlite3.connect(str(db_path))
    cursor = conn.cursor()

    cursor.execute(
        "UPDATE todos_advanced SET priority = ? WHERE id = ? AND user_id = ?",
        (new_position, todo_id, user_id),
    )

    conn.commit()
    conn.close()

    return JSONResponse({"status": "reordered"})


def run_advanced_server(host="127.0.0.1", port=8001):
    uvicorn.run(app, host=host, port=port)


if __name__ == "__main__":
    run_advanced_server()
