# EcoTasks Plus (React + FastAPI + MongoDB + WebSocket)

Mejoras incluidas:
- Filtros y búsqueda por texto/estado/etiqueta
- Contadores (total, pendientes, completadas)
- Confirmación al eliminar
- Modo oscuro/claro
- Campos: `due_date`, `tags`, `owner`, `created_at`, `updated_at`
- WebSocket para notificaciones y refresco en tiempo real

## Requisitos
- Docker y Docker Compose

## Ejecutar
```bash
docker compose up --build
```
- Frontend: http://localhost:5173
- API y Swagger: http://localhost:8000/docs
- WebSocket: ws://localhost:8000/ws

## Endpoints principales
- `GET /tasks` (query params opcionales: `q`, `status=done|pending`, `tag`)
- `POST /tasks`
- `PUT /tasks/{id}`
- `DELETE /tasks/{id}`

## Variables de entorno (backend)
`backend/.env`
```
MONGO_URI=mongodb://mongo:27017
MONGO_DB=ecotasks_plus
CORS_ORIGINS=http://localhost:5173
```

## Notas de Pub/Sub
Para la demo, el canal de eventos se maneja con **WebSocket** integrado en FastAPI.
En producción se podría reemplazar por Redis/NATS/Kafka.