from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker
from ..database import Base
from ..main import app
from ..routers.todos import get_db
from ..routers.auth import get_current_user
from fastapi.testclient import TestClient
from fastapi import status
import pytest
from ..models import Todos

SQLALCHEMY_DATABASE_URL = "sqlite:///./test.db"

engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args={"check_same_thread": False},
)

TestSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base.metadata.create_all(bind=engine)

TODO_SEED = {
    "title": "Test Todo",
    "description": "Test Description",
    "priority": 1,
    "complete": False,
    "owner_id": 1,
}

NOT_FOUND_DETAIL = {"detail": "Todo not found for user"}


def todo_payload(**overrides):
    payload = {
        "title": "New Todo",
        "description": "New todo description",
        "priority": 1,
        "complete": False,
    }
    payload.update(overrides)
    return payload


def override_get_db():
    db = TestSessionLocal()
    try:
        yield db
    finally:
        db.close()


def override_get_current_user():
    return {"username": "testuser", "id": 1, "role": "admin"}


app.dependency_overrides[get_db] = override_get_db
app.dependency_overrides[get_current_user] = override_get_current_user

client = TestClient(app)


@pytest.fixture
def test_todo():
    todo = Todos(**TODO_SEED)
    db = TestSessionLocal()
    db.add(todo)
    db.commit()
    db.refresh(todo)
    yield todo
    with engine.connect() as connection:
        connection.execute(text("DELETE FROM todos;"))
        connection.commit()
    db.close()


def test_read_all_authenticated(test_todo):
    response = client.get("/todos/")
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert len(data) == 1
    assert data[0]["title"] == TODO_SEED["title"]
    assert data[0]["description"] == TODO_SEED["description"]
    assert data[0]["priority"] == TODO_SEED["priority"]
    assert data[0]["complete"] == TODO_SEED["complete"]
    assert data[0]["id"] == test_todo.id
    assert data[0]["owner_id"] == TODO_SEED["owner_id"]


def test_read_one_authenticated(test_todo):
    response = client.get(f"/todos/todo/{test_todo.id}")
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert data["title"] == TODO_SEED["title"]
    assert data["description"] == TODO_SEED["description"]
    assert data["priority"] == TODO_SEED["priority"]
    assert data["complete"] == TODO_SEED["complete"]
    assert data["id"] == test_todo.id
    assert data["owner_id"] == TODO_SEED["owner_id"]


def test_read_one_not_found(test_todo):
    response = client.get("/todos/todo/999")
    assert response.status_code == status.HTTP_404_NOT_FOUND
    assert response.json() == NOT_FOUND_DETAIL


def test_read_one_unauthorized(test_todo):
    app.dependency_overrides[get_current_user] = lambda: None
    try:
        response = client.get(f"/todos/todo/{test_todo.id}")
        assert response.status_code == status.HTTP_401_UNAUTHORIZED
        assert response.json() == {"detail": "Unauthorized"}
    finally:
        app.dependency_overrides[get_current_user] = override_get_current_user


def test_create_todo(test_todo):
    request_data = todo_payload(
        title="Test Todo 2",
        description="Test Description 2",
    )
    response = client.post("/todos/todo", json=request_data)
    assert response.status_code == status.HTTP_201_CREATED

    response_data = response.json()
    assert response_data["title"] == request_data["title"]
    assert response_data["description"] == request_data["description"]
    assert response_data["priority"] == request_data["priority"]
    assert response_data["complete"] == request_data["complete"]
    assert response_data["owner_id"] == 1
    assert "id" in response_data

    db = TestSessionLocal()
    try:
        model = db.query(Todos).filter(Todos.id == response_data["id"]).first()
        assert model is not None
        assert model.title == request_data["title"]
        assert model.description == request_data["description"]
        assert model.priority == request_data["priority"]
        assert bool(model.complete) is request_data["complete"]
        assert model.owner_id == 1
    finally:
        db.close()


def test_update_todo(test_todo):
    request_data = todo_payload(
        title="Updated Todo Title",
        description="Updated description",
        priority=2,
        complete=True,
    )
    response = client.put(f"/todos/todo/{test_todo.id}", json=request_data)
    assert response.status_code == status.HTTP_204_NO_CONTENT

    db = TestSessionLocal()
    try:
        model = db.query(Todos).filter(Todos.id == test_todo.id).first()
        assert model is not None
        assert model.title == request_data["title"]
        assert model.description == request_data["description"]
        assert model.priority == request_data["priority"]
        assert bool(model.complete) is request_data["complete"]
    finally:
        db.close()


def test_update_todo_not_found(test_todo):
    request_data = todo_payload(title="Will not update")
    response = client.put("/todos/todo/999", json=request_data)
    assert response.status_code == status.HTTP_404_NOT_FOUND
    assert response.json() == NOT_FOUND_DETAIL


def test_delete_todo(test_todo):
    response = client.delete(f"/todos/todo/{test_todo.id}")
    assert response.status_code == status.HTTP_204_NO_CONTENT

    db = TestSessionLocal()
    try:
        model = db.query(Todos).filter(Todos.id == test_todo.id).first()
        assert model is None
    finally:
        db.close()


def test_delete_todo_not_found():
    response = client.delete("/todos/todo/999")
    assert response.status_code == status.HTTP_404_NOT_FOUND
    assert response.json() == NOT_FOUND_DETAIL
