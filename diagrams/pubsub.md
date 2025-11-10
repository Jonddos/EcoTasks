# Esquema Pub/Sub (simulado)

```mermaid
sequenceDiagram
  participant FE as Frontend
  participant API as FastAPI
  participant BUS as (Simulado) Event Bus
  participant DB as MongoDB

  FE->>API: POST /tasks
  API->>DB: insertOne(task)
  API-->>BUS: publish("task_created", id)
  FE->>API: GET /tasks
  API->>DB: find({})
  API-->>FE: tasks[]
```

> En esta demo, el "BUS" se simula con una corrutina asíncrona. En producción se usaría Redis, NATS, Kafka, etc.