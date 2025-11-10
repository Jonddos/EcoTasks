# Arquitectura EcoTasks Plus

```mermaid
flowchart LR
  U[Usuario] -->|HTTP| FE[React (Vite)]
  FE -->|REST| API[FastAPI]
  API -->|Driver Motor| DB[(MongoDB)]
  API <-. WebSocket .-> FE
```