from fastapi import FastAPI, Request, Form
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
import uvicorn
from pathlib import Path

app = FastAPI()

static_dir = Path(__file__).parent / "static"
static_dir.mkdir(exist_ok=True)
app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")

templates_dir = Path(__file__).parent / "templates"
templates_dir.mkdir(exist_ok=True)
templates = Jinja2Templates(directory=str(templates_dir))

todos = []


@app.get("/", response_class=HTMLResponse)
async def home(request: Request):
    return templates.TemplateResponse(
        "index.html", {"request": request, "todos": todos}
    )


@app.post("/add-todo", response_class=HTMLResponse)
async def add_todo(request: Request, todo: str = Form(...)):
    todos.append({"id": len(todos), "text": todo, "done": False})
    return templates.TemplateResponse(
        "todo_item.html", {"request": request, "todo": todos[-1]}
    )


@app.delete("/todo/{todo_id}", response_class=HTMLResponse)
async def delete_todo(todo_id: int):
    global todos
    todos = [t for t in todos if t["id"] != todo_id]
    return ""


@app.put("/todo/{todo_id}/toggle", response_class=HTMLResponse)
async def toggle_todo(request: Request, todo_id: int):
    for todo in todos:
        if todo["id"] == todo_id:
            todo["done"] = not todo["done"]
            return templates.TemplateResponse(
                "todo_item.html", {"request": request, "todo": todo}
            )
    return ""


@app.get("/stats", response_class=HTMLResponse)
async def get_stats():
    total = len(todos)
    done = sum(1 for t in todos if t["done"])
    return f"<div>Total: {total} | Completed: {done} | Remaining: {total - done}</div>"


def run_server(host="127.0.0.1", port=8000):
    uvicorn.run(app, host=host, port=port)


if __name__ == "__main__":
    run_server()
