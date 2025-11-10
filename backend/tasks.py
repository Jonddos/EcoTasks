from fastapi import APIRouter, HTTPException, Depends
from typing import List, Dict, Any
from bson import ObjectId
from datetime import datetime, date

from models import TaskCreate, TaskUpdate, TaskOut, StatsOut
from db import tasks_col
from deps import get_current_user

router = APIRouter(prefix="/tasks", tags=["tasks"])

def to_out(doc) -> TaskOut:
    return TaskOut(
        id=str(doc["_id"]),
        title=doc.get("title",""),
        description=doc.get("description"),
        done=doc.get("done", False),
        due_date=doc.get("due_date"),
        tags=doc.get("tags", []),
        owner_id=str(doc.get("owner_id")) if doc.get("owner_id") else "",
        created_at=doc.get("created_at",""),
        updated_at=doc.get("updated_at",""),
    )

@router.get("", response_model=List[TaskOut])
async def list_tasks(q: str | None = None, status: str | None = None, tag: str | None = None, user=Depends(get_current_user)):
    query: Dict[str, Any] = {"owner_id": ObjectId(user["_id"])}
    if q:
        query["title"] = {"$regex": q, "$options": "i"}
    if status in ("done", "pending"):
        query["done"] = (status == "done")
    if tag:
        query["tags"] = tag
    cursor = tasks_col.find(query).sort([("done", 1), ("due_date", 1), ("_id", -1)])
    return [to_out(doc) async for doc in cursor]

@router.post("", response_model=TaskOut, status_code=201)
async def create_task(payload: TaskCreate, user=Depends(get_current_user)):
    now = datetime.utcnow().isoformat()
    doc = {
        "title": payload.title,
        "description": payload.description,
        "done": False,
        "due_date": payload.due_date,
        "tags": payload.tags or [],
        "owner_id": ObjectId(user["_id"]),
        "created_at": now,
        "updated_at": now,
    }
    res = await tasks_col.insert_one(doc)
    saved = await tasks_col.find_one({"_id": res.inserted_id})
    return to_out(saved)

@router.put("/{task_id}", response_model=TaskOut)
async def update_task(task_id: str, payload: TaskUpdate, user=Depends(get_current_user)):
    try:
        oid = ObjectId(task_id)
    except:
        raise HTTPException(status_code=400, detail="Invalid task id")
    update_doc = {k: v for k, v in payload.dict(exclude_none=True).items()}
    if not update_doc:
        raise HTTPException(status_code=400, detail="Empty update")
    update_doc["updated_at"] = datetime.utcnow().isoformat()
    result = await tasks_col.update_one({"_id": oid, "owner_id": ObjectId(user["_id"])}, {"$set": update_doc})
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Task not found")
    saved = await tasks_col.find_one({"_id": oid})
    return to_out(saved)

@router.delete("/{task_id}", status_code=204)
async def delete_task(task_id: str, user=Depends(get_current_user)):
    try:
        oid = ObjectId(task_id)
    except:
        raise HTTPException(status_code=400, detail="Invalid task id")
    result = await tasks_col.delete_one({"_id": oid, "owner_id": ObjectId(user["_id"])})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Task not found")
    return None

@router.get("/stats", response_model=StatsOut)
async def stats(user=Depends(get_current_user)):
    owner_filter = {"owner_id": ObjectId(user["_id"])}
    total = await tasks_col.count_documents(owner_filter)
    completed = await tasks_col.count_documents({**owner_filter, "done": True})
    pending = await tasks_col.count_documents({**owner_filter, "done": False})

    pipeline = [
        {"$match": owner_filter},
        {"$unwind": {"path": "$tags", "preserveNullAndEmptyArrays": False}},
        {"$group": {"_id": "$tags", "count": {"$sum": 1}}},
        {"$project": {"_id": 0, "tag": "$_id", "count": 1}},
        {"$sort": {"count": -1, "tag": 1}},
    ]
    by_tag = [doc async for doc in tasks_col.aggregate(pipeline)]

    today = date.today()
    def _iso_to_date(s):
        try:
            return date.fromisoformat(s)
        except Exception:
            return None

    overdue = 0; due_today = 0; this_week = 0
    async for doc in tasks_col.find({**owner_filter, "due_date": {"$exists": True, "$ne": None}}):
        d = _iso_to_date(doc.get("due_date"))
        if not d: continue
        if not doc.get("done", False):
            delta = (d - today).days
            if delta < 0: overdue += 1
            elif delta == 0: due_today += 1
            elif 0 < delta <= 7: this_week += 1

    return StatsOut(total=total, completed=completed, pending=pending, by_tag=by_tag, overdue=overdue, due_today=due_today, this_week=this_week)