from contextlib import redirect_stderr
from fastapi import APIRouter, HTTPException, Depends, Path, status, Request
from ..database import SessionLocal
from sqlalchemy.orm import Session
from typing import Annotated
from pydantic import BaseModel, Field
from .. import models
from .auth import get_current_user
from fastapi.templating import Jinja2Templates
from starlette.responses import HTMLResponse, RedirectResponse



templates = Jinja2Templates(directory="TodoApp/templates")

router = APIRouter(
    prefix="/todos",
    tags=["todos"]
)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

db_dependency = Annotated[Session, Depends(get_db)]
user_dependency = Annotated[dict, Depends(get_current_user)]

class TodoRequest(BaseModel):
    title: str = Field(min_length=3)
    description: str = Field(min_length=3, max_length=100)
    priority: int = Field(gt=0, lt=6)
    complete: bool

def redirect_to_login():
    redirect_response = RedirectResponse(url="/auth/login-page", status_code=status.HTTP_302_FOUND)
    redirect_response.delete_cookie(key="access_token")
    return redirect_response


### PAGES ### 

# get all todos : 
@router.get("/todo-page", status_code=status.HTTP_200_OK)
async def render_todos_page(request: Request, db: db_dependency):
    try:    
        user = await get_current_user(request.cookies.get("access_token"))
        if user is None:
            return redirect_to_login()

        todos = db.query(models.Todos).filter(models.Todos.owner_id == user["id"]).all()
        # if not todos:
        #     return redirect_to_login()
   
        return templates.TemplateResponse(
            request=request,
            name="todo.html",
            context={"title": "Todoapp - todos", "user": user, "todos": todos}
        )
    except:
        return redirect_to_login()

# get add todo page : 
@router.get("/add-todo-page", status_code=status.HTTP_200_OK)
async def render_add_todo_page(request: Request, db: db_dependency):
    try:
        user = await get_current_user(request.cookies.get("access_token"))
        if user is None:
            return redirect_to_login()

        return templates.TemplateResponse(
            request=request,
            name="add-todo.html",
            context={"title": "Todoapp - add todo", "user": user}
        )
    except:
        return redirect_to_login()

# edit todo page : 
@router.get("/edit-todo-page/{todo_id}", status_code=status.HTTP_200_OK)
async def render_edit_todo_page(request: Request, db: db_dependency, todo_id: int):
    try:
        user = await get_current_user(request.cookies.get("access_token"))
        if user is None:
            return redirect_to_login()
            
        todo = db.query(models.Todos).filter(models.Todos.id == todo_id, models.Todos.owner_id == user["id"]).first()
        if todo is None:
            return redirect_to_login()
        return templates.TemplateResponse(
            request=request,
            name="edit-todo.html",
            context={"title": "Todoapp - edit todo", "user": user, "todo_id": todo_id, "todo": todo}
        )
    except:
        return redirect_to_login()


### API ###

# Đọc toàn bộ todos
@router.get("/")
def read_all(user: user_dependency, db: db_dependency):
    if user is None:
        raise HTTPException(status_code=401, detail="Unauthorized")
    return db.query(models.Todos).filter(models.Todos.owner_id == user["id"]).all()

# Đọc 1 todo theo id
@router.get("/todo/{todo_id}", status_code=status.HTTP_200_OK)
async def read_todo(
    user: user_dependency,
    db: db_dependency,
    todo_id: int = Path(gt=0, description="The ID of the todo to get")
):
    if user is None:
        raise HTTPException(status_code=401, detail="Unauthorized")
    todo_model = db.query(models.Todos).filter(
        models.Todos.id == todo_id,
        models.Todos.owner_id == user["id"]
    ).first()
    if todo_model is not None:
        return todo_model
    raise HTTPException(status_code=404, detail="Todo not found for user")

# Tạo mới 1 todo
@router.post("/todo", status_code=status.HTTP_201_CREATED)
async def create_todo(
    user: user_dependency,
    db: db_dependency,
    todo_request: TodoRequest
):
    if user is None:
        raise HTTPException(status_code=401, detail="Unauthorized")
    todo_model = models.Todos(**todo_request.model_dump(), owner_id=user["id"])
    db.add(todo_model)
    db.commit()
    db.refresh(todo_model)
    return todo_model

# Cập nhật 1 todo
@router.put("/todo/{todo_id}", status_code=status.HTTP_204_NO_CONTENT)
async def update_todo(
    user: user_dependency,
    db: db_dependency,
    todo_id: int = Path(gt=0, description="The ID of the todo to update"),
    todo_request: TodoRequest = ...
):
    if user is None:
        raise HTTPException(status_code=401, detail="Unauthorized")
    todo_model = db.query(models.Todos).filter(
        models.Todos.id == todo_id, 
        models.Todos.owner_id == user["id"]).first()
    if not todo_model:
        raise HTTPException(status_code=404, detail="Todo not found for user")
    todo_model.title = todo_request.title
    todo_model.description = todo_request.description
    todo_model.priority = todo_request.priority
    todo_model.complete = todo_request.complete
    db.commit()
    return

# Xóa 1 todo
@router.delete("/todo/{todo_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_todo(
    user: user_dependency,
    db: db_dependency,
    todo_id: int = Path(gt=0, description="The ID of the todo to delete"),
):
    if user is None:
        raise HTTPException(status_code=401, detail="Unauthorized")
            
    todo_model = db.query(models.Todos).filter(models.Todos.id == todo_id, models.Todos.owner_id == user["id"]).first()
    if not todo_model:
        raise HTTPException(status_code=404, detail="Todo not found for user")
    db.query(models.Todos).filter(models.Todos.id == todo_id).filter(models.Todos.owner_id == user.get('id')).delete()

    db.commit()

   
