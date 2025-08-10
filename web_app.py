from fastapi import FastAPI, Request, Form, Query, UploadFile, File
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
import uvicorn
from pathlib import Path
import json
import sqlite3

app = FastAPI()

static_dir = Path(__file__).parent / "static"
static_dir.mkdir(exist_ok=True)
app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")

templates_dir = Path(__file__).parent / "templates"
templates_dir.mkdir(exist_ok=True)
templates = Jinja2Templates(directory=str(templates_dir))

todos = []
todo_counter = 0
dark_mode = False

db_path = Path(__file__).parent / "todos.db"


def init_db():
    conn = sqlite3.connect(str(db_path))
    cursor = conn.cursor()
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS todos (
            id INTEGER PRIMARY KEY,
            text TEXT NOT NULL,
            done BOOLEAN DEFAULT 0,
            priority INTEGER DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """
    )
    conn.commit()
    conn.close()


def load_todos_from_db():
    global todos, todo_counter
    conn = sqlite3.connect(str(db_path))
    cursor = conn.cursor()
    cursor.execute(
        "SELECT id, text, done, priority FROM todos ORDER BY priority DESC, id DESC"
    )
    rows = cursor.fetchall()
    todos = [
        {"id": row[0], "text": row[1], "done": bool(row[2]), "priority": row[3]}
        for row in rows
    ]
    if todos:
        todo_counter = max(t["id"] for t in todos) + 1
    conn.close()


def save_todo_to_db(todo):
    conn = sqlite3.connect(str(db_path))
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO todos (id, text, done, priority) VALUES (?, ?, ?, ?)",
        (todo["id"], todo["text"], todo["done"], todo["priority"]),
    )
    conn.commit()
    conn.close()


def update_todo_in_db(todo):
    conn = sqlite3.connect(str(db_path))
    cursor = conn.cursor()
    cursor.execute(
        "UPDATE todos SET done = ?, priority = ? WHERE id = ?",
        (todo["done"], todo["priority"], todo["id"]),
    )
    conn.commit()
    conn.close()


def delete_todo_from_db(todo_id):
    conn = sqlite3.connect(str(db_path))
    cursor = conn.cursor()
    cursor.execute("DELETE FROM todos WHERE id = ?", (todo_id,))
    conn.commit()
    conn.close()


def filter_todos(todo_list, search_term):
    if not search_term:
        return todo_list
    search_lower = search_term.lower()
    return [t for t in todo_list if search_lower in t["text"].lower()]


init_db()
load_todos_from_db()


@app.get("/", response_class=HTMLResponse)
async def home(request: Request):
    return templates.TemplateResponse(
        "index.html", {"request": request, "todos": todos, "dark_mode": dark_mode}
    )


@app.post("/add-todo", response_class=HTMLResponse)
async def add_todo(request: Request, todo: str = Form(...), priority: int = Form(0)):
    global todo_counter
    new_todo = {"id": todo_counter, "text": todo, "done": False, "priority": priority}
    todo_counter += 1
    todos.insert(0, new_todo)
    save_todo_to_db(new_todo)
    return templates.TemplateResponse(
        "todo_item.html", {"request": request, "todo": new_todo}
    )


@app.delete("/todo/{todo_id}", response_class=HTMLResponse)
async def delete_todo(todo_id: int):
    global todos
    todos = [t for t in todos if t["id"] != todo_id]
    delete_todo_from_db(todo_id)
    return ""


@app.put("/todo/{todo_id}/toggle", response_class=HTMLResponse)
async def toggle_todo(request: Request, todo_id: int):
    for todo in todos:
        if todo["id"] == todo_id:
            todo["done"] = not todo["done"]
            update_todo_in_db(todo)
            return templates.TemplateResponse(
                "todo_item.html", {"request": request, "todo": todo}
            )
    return ""


@app.put("/todo/{todo_id}/priority", response_class=HTMLResponse)
async def update_priority(request: Request, todo_id: int, priority: int = Form(...)):
    for todo in todos:
        if todo["id"] == todo_id:
            todo["priority"] = priority
            update_todo_in_db(todo)
            todos.sort(key=lambda x: (-x["priority"], -x["id"]))
            return templates.TemplateResponse(
                "todo_item.html", {"request": request, "todo": todo}
            )
    return ""


@app.get("/stats", response_class=HTMLResponse)
async def get_stats():
    total = len(todos)
    done = sum(1 for t in todos if t["done"])
    high_priority = sum(1 for t in todos if t["priority"] == 2)
    return f"""<div>
        Total: {total} | 
        Completed: {done} | 
        Remaining: {total - done} | 
        High Priority: {high_priority}
    </div>"""


@app.get("/search", response_class=HTMLResponse)
async def search_todos(request: Request, q: str = Query("")):
    filtered = filter_todos(todos, q)
    return templates.TemplateResponse(
        "todo_list.html", {"request": request, "todos": filtered}
    )


@app.get("/export", response_class=JSONResponse)
async def export_todos():
    return JSONResponse(
        content=todos,
        headers={"Content-Disposition": "attachment; filename=todos.json"},
    )


@app.post("/import", response_class=HTMLResponse)
async def import_todos(file: UploadFile = File(...)):
    global todos, todo_counter
    content = await file.read()
    imported = json.loads(content)

    for item in imported:
        if "id" not in item:
            item["id"] = todo_counter
            todo_counter += 1
        if "priority" not in item:
            item["priority"] = 0
        save_todo_to_db(item)

    load_todos_from_db()
    return """<div hx-swap-oob="innerHTML:#todo-list">Import successful! Refreshing...</div>
              <script>setTimeout(() => location.reload(), 1000)</script>"""


@app.post("/toggle-dark-mode", response_class=HTMLResponse)
async def toggle_dark_mode():
    global dark_mode
    dark_mode = not dark_mode
    return f"""<body hx-swap-oob="true" class="{'dark' if dark_mode else ''}">"""


@app.delete("/clear-completed", response_class=HTMLResponse)
async def clear_completed():
    global todos
    completed_ids = [t["id"] for t in todos if t["done"]]
    for todo_id in completed_ids:
        delete_todo_from_db(todo_id)
    todos = [t for t in todos if not t["done"]]
    return """<div hx-swap-oob="innerHTML:#todo-list"></div>
              <script>location.reload()</script>"""


def run_server(host="127.0.0.1", port=8000):
    uvicorn.run(app, host=host, port=port)


if __name__ == "__main__":
    run_server()
