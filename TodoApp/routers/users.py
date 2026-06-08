from fastapi import APIRouter, HTTPException, Depends, status
from ..database import SessionLocal
from sqlalchemy.orm import Session
from typing import Annotated
from pydantic import BaseModel, ConfigDict, Field
from .. import models
from .auth import get_current_user
from passlib.context import CryptContext

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

router = APIRouter(
    prefix="/user",
    tags=["user"]
)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

db_dependency = Annotated[Session, Depends(get_db)]
user_dependency = Annotated[dict, Depends(get_current_user)]

class ChangePasswordRequest(BaseModel):
    new_password: str = Field(min_length=2)
    confirm_new_password: str = Field(min_length=2)

class UserResponse(BaseModel):
    id: int
    username: str
    first_name: str
    last_name: str
    email: str
    is_active: bool
    role: str
    phone_number: str

    model_config = ConfigDict(from_attributes=True)

class UpdatePhoneNumberRequest(BaseModel):
    phone_number: str = Field(min_length=10, max_length=10)

@router.get("/", status_code=status.HTTP_200_OK)
def get_user(user: user_dependency, db: db_dependency):
    if user is None :
        raise HTTPException(status_code=401, detail="Unauthorized")
    return db.query(models.Users).filter(models.Users.id == user["id"]).first()

@router.get("/myaccount", response_model=UserResponse, status_code=status.HTTP_200_OK)
def get_myaccount(user: user_dependency, db: db_dependency):
    if user is None:
        raise HTTPException(status_code=401, detail="Unauthorized")
    user_model = db.query(models.Users).filter(models.Users.id == user["id"]).first()
    if not user_model:
        raise HTTPException(status_code=404, detail="User not found")
    return user_model

@router.put("/phone_number", status_code=status.HTTP_204_NO_CONTENT)
def update_phone_number(
    user: user_dependency,
    db: db_dependency,
    update_phone_number_request: UpdatePhoneNumberRequest
):
    if user is None:
        raise HTTPException(status_code=401, detail="Unauthorized")
    user_model = db.query(models.Users).filter(models.Users.id == user["id"]).first()
    if not user_model:
        raise HTTPException(status_code=404, detail="User not found")
    user_model.phone_number = update_phone_number_request.phone_number
    db.commit()
    return

@router.put("/change_password", status_code=status.HTTP_204_NO_CONTENT)
def change_password(user: user_dependency, db: db_dependency, change_password_request: ChangePasswordRequest):
    if user is None:
        raise HTTPException(status_code=401, detail="Unauthorized")
    user_model = db.query(models.Users).filter(models.Users.id == user["id"]).first()
    if not user_model:
        raise HTTPException(status_code=404, detail="User not found")
    if change_password_request.new_password != change_password_request.confirm_new_password:
        raise HTTPException(status_code=400, detail="Passwords do not match")
    user_model.hashed_password = pwd_context.hash(change_password_request.new_password)
    db.commit()
    db.refresh(user_model)
    return {"message": "Password changed successfully"}
