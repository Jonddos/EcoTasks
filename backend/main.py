from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from bson import ObjectId
from typing import List, Dict, Any
from datetime import datetime
import os
import json

from models import TaskCreate, TaskUpdate, TaskOut
from db import tasks_col
from ws_manager import manager

app = FastAPI(title="EcoTasks Plus API", version="2.0")

# CORS
origins = [o.strip() for o in os.getenv("CORS_ORIGINS", "http://localhost:5173").split(",")]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

def to_task_out(doc) -> TaskOut:
    return TaskOut(
        id=str(doc["_id"]),
        title=doc.get("title", ""),
        description=doc.get("description"),
        done=doc.get("done", False),
        due_date=doc.get("due_date"),
        tags=doc.get("tags", []),
        owner=doc.get("owner", "guest"),
        created_at=doc.get("created_at", ""),
        updated_at=doc.get("updated_at", ""),
    )

@app.get("/health")
async def health():
    return {"status": "ok"}

@app.get("/tasks", response_model=List[TaskOut])
async def list_tasks(q: str | None = None, status: str | None = None, tag: str | None = None):
    query: Dict[str, Any] = {}
    if q:
        query["title"] = {"$regex": q, "$options": "i"}
    if status in ("done", "pending"):
        query["done"] = (status == "done")
    if tag:
        query["tags"] = tag

    cursor = tasks_col.find(query).sort([("done", 1), ("due_date", 1), ("_id", -1)])
    tasks = [to_task_out(doc) async for doc in cursor]
    return tasks

@app.post("/tasks", response_model=TaskOut, status_code=201)
async def create_task(payload: TaskCreate):
    now = datetime.utcnow().isoformat()
    doc = {
        "title": payload.title,
        "description": payload.description,
        "done": False,
        "due_date": payload.due_date,
        "tags": payload.tags or [],
        "owner": "guest",
        "created_at": now,
        "updated_at": now
    }
    result = await tasks_col.insert_one(doc)
    saved = await tasks_col.find_one({"_id": result.inserted_id})
    await manager.broadcast(json.dumps({"type":"task_created", "id": str(result.inserted_id)}))
    return to_task_out(saved)

@app.put("/tasks/{task_id}", response_model=TaskOut)
async def update_task(task_id: str, payload: TaskUpdate):
    try:
        oid = ObjectId(task_id)
    except:
        raise HTTPException(status_code=400, detail="Invalid task id")

    update_doc = {k: v for k, v in payload.dict(exclude_none=True).items()}
    if not update_doc:
        raise HTTPException(status_code=400, detail="Empty update")
    update_doc["updated_at"] = datetime.utcnow().isoformat()

    await tasks_col.update_one({"_id": oid}, {"$set": update_doc})
    saved = await tasks_col.find_one({"_id": oid})
    if not saved:
        raise HTTPException(status_code=404, detail="Task not found")
    await manager.broadcast(json.dumps({"type":"task_updated", "id": task_id}))
    return to_task_out(saved)

@app.delete("/tasks/{task_id}", status_code=204)
async def delete_task(task_id: str):
    try:
        oid = ObjectId(task_id)
    except:
        raise HTTPException(status_code=400, detail="Invalid task id")
    res = await tasks_col.delete_one({"_id": oid})
    if res.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Task not found")
    await manager.broadcast(json.dumps({"type":"task_deleted", "id": task_id}))
    return None

# WebSocket for realtime events
@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await manager.connect(websocket)
    try:
        while True:
            # We don't expect messages from client, but keep the socket alive
            await websocket.receive_text()
    except WebSocketDisconnect:
        manager.disconnect(websocket)