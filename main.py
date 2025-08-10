from typing import Annotated
from fastapi import FastAPI, Request, Form, Depends, status
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates


class AppState:
    def __init__(self):
        self.items = []
        self.next_id = 1

    def add_item(self, name: str, description: str = ""):
        item = {"id": self.next_id, "name": name, "description": description}
        self.items.append(item)
        self.next_id += 1
        return item


app_state = AppState()

app = FastAPI()
app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")


def get_app_state() -> AppState:
    return app_state


@app.get("/", response_class=HTMLResponse)
async def root(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})


@app.get("/items", response_class=HTMLResponse)
async def list_items(request: Request):
    if request.headers.get("HX-Request"):
        return HTMLResponse("<div>HTMX Items List</div>")
    return templates.TemplateResponse(request, "items.html")


@app.post("/items", response_class=HTMLResponse)
async def create_item(
    request: Request,
    name: Annotated[str, Form()],
    state: Annotated[AppState, Depends(get_app_state)],
    description: Annotated[str, Form()] = "",
):
    item = state.add_item(name, description)
    if request.headers.get("HX-Request"):
        return HTMLResponse(f"<div>Created: {item['name']}</div>")
    return RedirectResponse(url="/", status_code=status.HTTP_303_SEE_OTHER)


@app.get("/health")
async def health_check():
    return {"status": "healthy"}


def main():
    print("Hello from test-tdd-cc!")


if __name__ == "__main__":
    main()
