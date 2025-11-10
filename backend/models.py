from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime

class TaskCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=120)
    description: Optional[str] = None
    due_date: Optional[str] = None  # ISO date string (YYYY-MM-DD)
    tags: Optional[List[str]] = []

class TaskUpdate(BaseModel):
    title: Optional[str] = Field(None, min_length=1, max_length=120)
    description: Optional[str] = None
    done: Optional[bool] = None
    due_date: Optional[str] = None
    tags: Optional[List[str]] = None

class TaskOut(BaseModel):
    id: str
    title: str
    description: Optional[str] = None
    done: bool = False
    due_date: Optional[str] = None
    tags: List[str] = []
    owner: str = "guest"
    created_at: str
    updated_at: str